"""
IT Task Manager — Gerenciador de Tarefas para TI
Stack: CustomTkinter + SQLite + plyer
Autor: Atlas ⚡
"""

import customtkinter as ctk
import sqlite3
import threading
import time
import os
import sys
from datetime import datetime, timedelta
from tkinter import messagebox, ttk
import tkinter as tk

# ─────────────────────────────────────────────
# Configuração de caminho portátil (junto ao .exe)
# ─────────────────────────────────────────────
def obter_caminho_base():
    """Retorna a pasta onde o executável (ou script) está localizado."""
    if getattr(sys, "frozen", False):
        # Rodando como .exe gerado pelo PyInstaller
        return os.path.dirname(sys.executable)
    else:
        # Rodando como script .py
        return os.path.dirname(os.path.abspath(__file__))

CAMINHO_BASE = obter_caminho_base()
CAMINHO_DB   = os.path.join(CAMINHO_BASE, "tarefas.db")

# ─────────────────────────────────────────────
# Banco de dados SQLite
# ─────────────────────────────────────────────
def inicializar_banco():
    """Cria o banco e a tabela de tarefas se não existirem."""
    conn = sqlite3.connect(CAMINHO_DB)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS tarefas (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            titulo      TEXT    NOT NULL,
            descricao   TEXT,
            prioridade  TEXT    NOT NULL CHECK(prioridade IN ('Crítico','Urgente','Normal')),
            prazo       TEXT    NOT NULL,
            concluida   INTEGER NOT NULL DEFAULT 0,
            notificado  INTEGER NOT NULL DEFAULT 0,
            criada_em   TEXT    NOT NULL
        )
    """)
    conn.commit()
    conn.close()


def conn_nova():
    """Abre e retorna uma nova conexão SQLite (thread-safe: uma por thread)."""
    return sqlite3.connect(CAMINHO_DB)


# ─── CRUD ─────────────────────────────────────

def adicionar_tarefa(titulo, descricao, prioridade, prazo):
    conn = conn_nova()
    conn.execute(
        "INSERT INTO tarefas (titulo, descricao, prioridade, prazo, criada_em) VALUES (?,?,?,?,?)",
        (titulo, descricao, prioridade, prazo, datetime.now().strftime("%Y-%m-%d %H:%M"))
    )
    conn.commit()
    conn.close()


def listar_tarefas(filtro_prioridade="Todas", filtro_status="Todas"):
    """Retorna lista de tarefas conforme filtros selecionados."""
    conn = conn_nova()
    query  = "SELECT id, titulo, descricao, prioridade, prazo, concluida FROM tarefas WHERE 1=1"
    params = []

    if filtro_prioridade != "Todas":
        query  += " AND prioridade = ?"
        params.append(filtro_prioridade)

    if filtro_status == "Pendentes":
        query += " AND concluida = 0"
    elif filtro_status == "Concluídas":
        query += " AND concluida = 1"

    query += " ORDER BY concluida ASC, prazo ASC"
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return rows


def marcar_concluida(tarefa_id):
    conn = conn_nova()
    conn.execute("UPDATE tarefas SET concluida = 1 WHERE id = ?", (tarefa_id,))
    conn.commit()
    conn.close()


def atualizar_tarefa(tarefa_id, titulo, descricao, prioridade, prazo):
    conn = conn_nova()
    conn.execute(
        "UPDATE tarefas SET titulo=?, descricao=?, prioridade=?, prazo=?, notificado=0 WHERE id=?",
        (titulo, descricao, prioridade, prazo, tarefa_id)
    )
    conn.commit()
    conn.close()


def excluir_tarefa(tarefa_id):
    conn = conn_nova()
    conn.execute("DELETE FROM tarefas WHERE id = ?", (tarefa_id,))
    conn.commit()
    conn.close()


def buscar_tarefa_por_id(tarefa_id):
    conn = conn_nova()
    row = conn.execute(
        "SELECT id, titulo, descricao, prioridade, prazo FROM tarefas WHERE id = ?",
        (tarefa_id,)
    ).fetchone()
    conn.close()
    return row


def tarefas_vencendo():
    """Retorna tarefas pendentes cujo prazo está dentro dos próximos 30 minutos e ainda não notificadas."""
    conn = conn_nova()
    agora   = datetime.now()
    limite  = agora + timedelta(minutes=30)
    agora_s = agora.strftime("%Y-%m-%d %H:%M")
    lim_s   = limite.strftime("%Y-%m-%d %H:%M")
    rows = conn.execute(
        "SELECT id, titulo, prioridade, prazo FROM tarefas WHERE concluida=0 AND notificado=0 AND prazo BETWEEN ? AND ?",
        (agora_s, lim_s)
    ).fetchall()
    conn.close()
    return rows


def marcar_notificada(tarefa_id):
    conn = conn_nova()
    conn.execute("UPDATE tarefas SET notificado = 1 WHERE id = ?", (tarefa_id,))
    conn.commit()
    conn.close()


# ─────────────────────────────────────────────
# Thread de notificações em background
# ─────────────────────────────────────────────
def thread_notificacoes(parar_evento):
    """
    Verifica a cada 60 segundos se há tarefas vencendo e
    exibe notificação pop-up do Windows via plyer.
    """
    # Importação lazy — plyer pode não estar disponível em ambientes de teste
    try:
        from plyer import notification as plyer_notif
        plyer_disponivel = True
    except ImportError:
        plyer_disponivel = False

    while not parar_evento.is_set():
        try:
            pendentes = tarefas_vencendo()
            for tarefa in pendentes:
                tid, titulo, prioridade, prazo = tarefa
                mensagem = f"[{prioridade}] Prazo: {prazo}"

                if plyer_disponivel:
                    plyer_notif.notify(
                        title    = f"⚠️ Tarefa vencendo: {titulo}",
                        message  = mensagem,
                        app_name = "IT Task Manager",
                        timeout  = 8,
                    )
                else:
                    # Fallback: messagebox do tkinter (aparece na tela)
                    messagebox.showwarning(
                        "Tarefa vencendo!",
                        f"Tarefa: {titulo}\n{mensagem}"
                    )

                marcar_notificada(tid)
        except Exception as e:
            # Loga o erro silenciosamente para não travar a thread
            print(f"[Thread Notif] Erro: {e}")

        # Aguarda 60 segundos ou até o evento de parada
        parar_evento.wait(timeout=60)


# ─────────────────────────────────────────────
# Cores por prioridade
# ─────────────────────────────────────────────
CORES_PRIORIDADE = {
    "Crítico": "#FF4444",   # Vermelho
    "Urgente": "#FF8C00",   # Laranja
    "Normal" : "#2ECC71",   # Verde
}

COR_CONCLUIDA = "#555555"   # Cinza para tarefas concluídas


# ─────────────────────────────────────────────
# Janela: Adicionar / Editar Tarefa
# ─────────────────────────────────────────────
class JanelaTarefa(ctk.CTkToplevel):
    """
    Janela modal para adicionar ou editar uma tarefa.
    Se `tarefa_id` for informado, entra em modo de edição.
    """

    def __init__(self, master, callback_salvar, tarefa_id=None):
        super().__init__(master)
        self.callback_salvar = callback_salvar
        self.tarefa_id       = tarefa_id

        self.title("Editar Tarefa" if tarefa_id else "Nova Tarefa")
        self.geometry("500x460")
        self.resizable(False, False)
        self.grab_set()  # Modal

        self._construir_ui()

        # Se editando, preenche os campos com os dados atuais
        if tarefa_id:
            dados = buscar_tarefa_por_id(tarefa_id)
            if dados:
                _, titulo, descricao, prioridade, prazo = dados
                self.entry_titulo.insert(0, titulo)
                self.text_descricao.insert("1.0", descricao or "")
                self.combo_prioridade.set(prioridade)
                # Separa data e hora
                partes = prazo.split(" ")
                if len(partes) == 2:
                    self.entry_data.insert(0, partes[0])
                    self.entry_hora.insert(0, partes[1])
                else:
                    self.entry_data.insert(0, prazo)

    def _construir_ui(self):
        """Constrói os widgets do formulário."""
        pad = {"padx": 20, "pady": 6}

        # Título
        ctk.CTkLabel(self, text="Título *", anchor="w").pack(fill="x", **pad)
        self.entry_titulo = ctk.CTkEntry(self, placeholder_text="Ex.: Instalar antivírus nos PCs da recepção")
        self.entry_titulo.pack(fill="x", **pad)

        # Descrição
        ctk.CTkLabel(self, text="Descrição", anchor="w").pack(fill="x", **pad)
        self.text_descricao = ctk.CTkTextbox(self, height=90)
        self.text_descricao.pack(fill="x", **pad)

        # Prioridade
        ctk.CTkLabel(self, text="Prioridade *", anchor="w").pack(fill="x", **pad)
        self.combo_prioridade = ctk.CTkComboBox(
            self,
            values=["Normal", "Urgente", "Crítico"],
            state="readonly"
        )
        self.combo_prioridade.set("Normal")
        self.combo_prioridade.pack(fill="x", **pad)

        # Data e hora lado a lado
        frame_prazo = ctk.CTkFrame(self, fg_color="transparent")
        frame_prazo.pack(fill="x", **pad)

        ctk.CTkLabel(frame_prazo, text="Data (AAAA-MM-DD) *").pack(side="left")
        self.entry_data = ctk.CTkEntry(frame_prazo, placeholder_text="2026-04-10", width=160)
        self.entry_data.pack(side="left", padx=(8, 20))

        ctk.CTkLabel(frame_prazo, text="Hora (HH:MM) *").pack(side="left")
        self.entry_hora = ctk.CTkEntry(frame_prazo, placeholder_text="14:30", width=90)
        self.entry_hora.pack(side="left", padx=(8, 0))

        # Botões
        frame_btns = ctk.CTkFrame(self, fg_color="transparent")
        frame_btns.pack(fill="x", padx=20, pady=(16, 10))

        ctk.CTkButton(frame_btns, text="💾 Salvar",   command=self._salvar,   width=120).pack(side="left")
        ctk.CTkButton(frame_btns, text="✖ Cancelar", command=self.destroy,   width=120,
                      fg_color="#555555", hover_color="#444444").pack(side="left", padx=12)

    def _salvar(self):
        """Valida e salva a tarefa (criação ou edição)."""
        titulo     = self.entry_titulo.get().strip()
        descricao  = self.text_descricao.get("1.0", "end").strip()
        prioridade = self.combo_prioridade.get()
        data_str   = self.entry_data.get().strip()
        hora_str   = self.entry_hora.get().strip()

        # Validações básicas
        if not titulo:
            messagebox.showerror("Campo obrigatório", "O título não pode estar vazio.", parent=self)
            return

        if not data_str or not hora_str:
            messagebox.showerror("Campo obrigatório", "Informe a data e a hora do prazo.", parent=self)
            return

        prazo = f"{data_str} {hora_str}"
        try:
            datetime.strptime(prazo, "%Y-%m-%d %H:%M")
        except ValueError:
            messagebox.showerror(
                "Formato inválido",
                "Data deve ser AAAA-MM-DD e hora HH:MM.\nEx.: 2026-04-10 14:30",
                parent=self
            )
            return

        self.callback_salvar(self.tarefa_id, titulo, descricao, prioridade, prazo)
        self.destroy()


# ─────────────────────────────────────────────
# Janela Principal
# ─────────────────────────────────────────────
class AppITTaskManager(ctk.CTk):
    """Janela principal do IT Task Manager."""

    def __init__(self):
        super().__init__()
        self.title("IT Task Manager ⚡")
        self.geometry("1050x650")
        self.minsize(800, 500)

        # Tema dark
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        # Construção da interface
        self._construir_ui()
        self._carregar_tarefas()

        # Inicia thread de notificações
        self._parar_notif = threading.Event()
        self._thread_notif = threading.Thread(
            target=thread_notificacoes,
            args=(self._parar_notif,),
            daemon=True  # Termina junto com o app
        )
        self._thread_notif.start()

    # ── Interface ─────────────────────────────

    def _construir_ui(self):
        """Monta todos os widgets da janela principal."""

        # ─ Cabeçalho ─
        frame_header = ctk.CTkFrame(self, height=60, corner_radius=0)
        frame_header.pack(fill="x")
        frame_header.pack_propagate(False)

        ctk.CTkLabel(
            frame_header,
            text="⚡ IT Task Manager",
            font=ctk.CTkFont(size=22, weight="bold"),
        ).pack(side="left", padx=20, pady=10)

        ctk.CTkButton(
            frame_header,
            text="＋ Nova Tarefa",
            command=self._abrir_nova_tarefa,
            width=140,
            fg_color="#1f6aa5",
            hover_color="#144e78",
        ).pack(side="right", padx=20, pady=10)

        # ─ Filtros ─
        frame_filtros = ctk.CTkFrame(self, height=50, fg_color="#1e1e1e", corner_radius=0)
        frame_filtros.pack(fill="x")
        frame_filtros.pack_propagate(False)

        ctk.CTkLabel(frame_filtros, text="Prioridade:").pack(side="left", padx=(16, 4), pady=12)
        self.combo_filtro_prio = ctk.CTkComboBox(
            frame_filtros,
            values=["Todas", "Crítico", "Urgente", "Normal"],
            command=lambda _: self._carregar_tarefas(),
            width=120,
            state="readonly",
        )
        self.combo_filtro_prio.set("Todas")
        self.combo_filtro_prio.pack(side="left", padx=(0, 20), pady=12)

        ctk.CTkLabel(frame_filtros, text="Status:").pack(side="left", padx=(0, 4))
        self.combo_filtro_status = ctk.CTkComboBox(
            frame_filtros,
            values=["Todas", "Pendentes", "Concluídas"],
            command=lambda _: self._carregar_tarefas(),
            width=130,
            state="readonly",
        )
        self.combo_filtro_status.set("Pendentes")
        self.combo_filtro_status.pack(side="left", padx=(0, 20), pady=12)

        ctk.CTkButton(
            frame_filtros,
            text="🔄 Atualizar",
            command=self._carregar_tarefas,
            width=110,
            fg_color="#333333",
            hover_color="#444444",
        ).pack(side="left")

        # ─ Tabela de tarefas (Treeview do tkinter com estilo dark) ─
        frame_tabela = ctk.CTkFrame(self)
        frame_tabela.pack(fill="both", expand=True, padx=16, pady=(12, 0))

        # Estilo escuro para o Treeview
        estilo = ttk.Style()
        estilo.theme_use("default")
        estilo.configure("Dark.Treeview",
            background="#2b2b2b",
            foreground="#ffffff",
            rowheight=30,
            fieldbackground="#2b2b2b",
            borderwidth=0,
            font=("Segoe UI", 10),
        )
        estilo.configure("Dark.Treeview.Heading",
            background="#1a1a1a",
            foreground="#aaaaaa",
            relief="flat",
            font=("Segoe UI", 10, "bold"),
        )
        estilo.map("Dark.Treeview",
            background=[("selected", "#1f6aa5")],
            foreground=[("selected", "#ffffff")],
        )

        colunas = ("id", "titulo", "prioridade", "prazo", "status")
        self.tree = ttk.Treeview(
            frame_tabela,
            columns=colunas,
            show="headings",
            style="Dark.Treeview",
            selectmode="browse",
        )

        # Cabeçalhos e larguras
        self.tree.heading("id",         text="ID",         anchor="center")
        self.tree.heading("titulo",     text="Título",     anchor="w")
        self.tree.heading("prioridade", text="Prioridade", anchor="center")
        self.tree.heading("prazo",      text="Prazo",      anchor="center")
        self.tree.heading("status",     text="Status",     anchor="center")

        self.tree.column("id",         width=50,  anchor="center", stretch=False)
        self.tree.column("titulo",     width=400, anchor="w",      stretch=True)
        self.tree.column("prioridade", width=100, anchor="center", stretch=False)
        self.tree.column("prazo",      width=140, anchor="center", stretch=False)
        self.tree.column("status",     width=100, anchor="center", stretch=False)

        # Scrollbar vertical
        scroll_y = ttk.Scrollbar(frame_tabela, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll_y.set)

        self.tree.pack(side="left", fill="both", expand=True)
        scroll_y.pack(side="right", fill="y")

        # Tags de cor por prioridade
        self.tree.tag_configure("Crítico",   foreground=CORES_PRIORIDADE["Crítico"])
        self.tree.tag_configure("Urgente",   foreground=CORES_PRIORIDADE["Urgente"])
        self.tree.tag_configure("Normal",    foreground=CORES_PRIORIDADE["Normal"])
        self.tree.tag_configure("Concluída", foreground=COR_CONCLUIDA)

        # ─ Painel de botões de ação ─
        frame_acoes = ctk.CTkFrame(self, height=55, fg_color="#1e1e1e", corner_radius=0)
        frame_acoes.pack(fill="x", pady=(8, 0))
        frame_acoes.pack_propagate(False)

        btn_cfg = {"width": 140, "height": 36}

        ctk.CTkButton(
            frame_acoes,
            text="✅ Concluir",
            command=self._concluir_tarefa,
            fg_color="#1a7a3a",
            hover_color="#155e2d",
            **btn_cfg,
        ).pack(side="left", padx=(16, 8), pady=9)

        ctk.CTkButton(
            frame_acoes,
            text="✏️ Editar",
            command=self._editar_tarefa,
            fg_color="#1f6aa5",
            hover_color="#144e78",
            **btn_cfg,
        ).pack(side="left", padx=8, pady=9)

        ctk.CTkButton(
            frame_acoes,
            text="🗑️ Excluir",
            command=self._excluir_tarefa,
            fg_color="#8b0000",
            hover_color="#6b0000",
            **btn_cfg,
        ).pack(side="left", padx=8, pady=9)

        # Contador de tarefas no rodapé
        self.label_contador = ctk.CTkLabel(
            frame_acoes,
            text="",
            text_color="#888888",
            font=ctk.CTkFont(size=12),
        )
        self.label_contador.pack(side="right", padx=20)

    # ── Lógica de dados ────────────────────────

    def _carregar_tarefas(self):
        """Limpa a tabela e recarrega as tarefas conforme filtros."""
        for item in self.tree.get_children():
            self.tree.delete(item)

        filtro_prio   = self.combo_filtro_prio.get()
        filtro_status = self.combo_filtro_status.get()
        tarefas = listar_tarefas(filtro_prio, filtro_status)

        for t in tarefas:
            tid, titulo, _desc, prioridade, prazo, concluida = t
            status = "Concluída" if concluida else "Pendente"
            tag    = "Concluída" if concluida else prioridade

            self.tree.insert(
                "",
                "end",
                iid=str(tid),
                values=(tid, titulo, prioridade, prazo, status),
                tags=(tag,),
            )

        self.label_contador.configure(text=f"{len(tarefas)} tarefa(s) exibida(s)")

    def _tarefa_selecionada_id(self):
        """Retorna o ID da tarefa selecionada na tabela, ou None."""
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Nenhuma seleção", "Selecione uma tarefa na lista.")
            return None
        return int(sel[0])

    # ── Ações ─────────────────────────────────

    def _abrir_nova_tarefa(self):
        """Abre janela para criar nova tarefa."""
        JanelaTarefa(self, callback_salvar=self._salvar_tarefa)

    def _salvar_tarefa(self, tarefa_id, titulo, descricao, prioridade, prazo):
        """Callback chamado pela JanelaTarefa ao salvar."""
        if tarefa_id:
            atualizar_tarefa(tarefa_id, titulo, descricao, prioridade, prazo)
        else:
            adicionar_tarefa(titulo, descricao, prioridade, prazo)
        self._carregar_tarefas()

    def _editar_tarefa(self):
        """Abre janela de edição para a tarefa selecionada."""
        tid = self._tarefa_selecionada_id()
        if tid:
            JanelaTarefa(self, callback_salvar=self._salvar_tarefa, tarefa_id=tid)

    def _concluir_tarefa(self):
        """Marca a tarefa selecionada como concluída."""
        tid = self._tarefa_selecionada_id()
        if tid:
            marcar_concluida(tid)
            self._carregar_tarefas()

    def _excluir_tarefa(self):
        """Exclui a tarefa selecionada após confirmação."""
        tid = self._tarefa_selecionada_id()
        if tid:
            confirmar = messagebox.askyesno(
                "Confirmar exclusão",
                f"Deseja realmente excluir a tarefa ID {tid}?\nEsta ação não pode ser desfeita.",
            )
            if confirmar:
                excluir_tarefa(tid)
                self._carregar_tarefas()

    # ── Encerramento ──────────────────────────

    def on_closing(self):
        """Para a thread de notificações e fecha o app."""
        self._parar_notif.set()
        self.destroy()


# ─────────────────────────────────────────────
# Ponto de entrada
# ─────────────────────────────────────────────
if __name__ == "__main__":
    inicializar_banco()

    app = AppITTaskManager()
    app.protocol("WM_DELETE_WINDOW", app.on_closing)
    app.mainloop()
