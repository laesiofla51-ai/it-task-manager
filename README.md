# ⚡ IT Task Manager

Gerenciador de tarefas para equipes de TI.  
Interface dark/moderna, banco local SQLite, notificações automáticas de prazos.

---

## 📋 Funcionalidades

| Funcionalidade | Detalhe |
|---|---|
| Adicionar tarefa | Título, descrição, prioridade, prazo (data + hora) |
| Cores por prioridade | 🔴 Crítico · 🟠 Urgente · 🟢 Normal |
| Marcar como concluída | Um clique na tarefa selecionada |
| Editar tarefa | Alterar qualquer campo |
| Excluir tarefa | Com confirmação |
| Notificações pop-up | Alerta automático 30 min antes do prazo (Windows) |
| Filtros | Por prioridade e por status (pendente/concluída) |

---

## 🚀 Como instalar e rodar (Python)

### 1. Pré-requisitos
- Python 3.10 ou superior instalado: https://www.python.org/downloads/
- Marque **"Add Python to PATH"** durante a instalação

### 2. Instalar dependências

Abra o Prompt de Comando (cmd) na pasta do projeto e rode:

```
pip install -r requirements.txt
```

### 3. Rodar o app

```
python it_task_manager.py
```

O banco de dados `tarefas.db` será criado automaticamente na mesma pasta.

---

## 📦 Gerar o executável .exe (Windows)

Execute o script de build incluído:

```
build.bat
```

O arquivo `.exe` portátil será gerado em:

```
dist\ITTaskManager\ITTaskManager.exe
```

> Você pode copiar toda a pasta `dist\ITTaskManager\` para qualquer PC Windows e rodar sem precisar instalar Python.

---

## 🗂️ Estrutura do projeto

```
it-task-manager/
├── it_task_manager.py   # Código principal
├── requirements.txt     # Dependências Python
├── build.bat            # Script para gerar o .exe no Windows
├── README.md            # Esta documentação
└── tarefas.db           # Banco de dados (criado automaticamente)
```

---

## ⚙️ Detalhes técnicos

- **Banco de dados:** SQLite local (`tarefas.db`), salvo junto ao executável
- **Notificações:** Thread em background verifica prazos a cada 60 segundos
- **Alerta:** Tarefas com prazo nos próximos 30 minutos geram pop-up do Windows
- **Portabilidade:** Nenhum servidor ou instalação adicional necessária

---

## 🐛 Solução de problemas

| Problema | Solução |
|---|---|
| `ModuleNotFoundError: customtkinter` | Rode `pip install -r requirements.txt` |
| Notificações não aparecem | Verifique se `plyer` está instalado e as notificações do Windows estão ativas |
| Erro de permissão no banco | Execute como administrador ou mova a pasta para um local com permissão de escrita |
