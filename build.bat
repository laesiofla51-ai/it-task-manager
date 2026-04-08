@echo off
REM ============================================================
REM  IT Task Manager — Script de Build (Windows)
REM  Gera um executável .exe portátil com PyInstaller
REM ============================================================

echo.
echo ========================================
echo   IT Task Manager — Build .EXE
echo ========================================
echo.

REM Verifica se Python está disponível
python --version >nul 2>&1
IF ERRORLEVEL 1 (
    echo [ERRO] Python nao encontrado no PATH.
    echo        Instale o Python e marque "Add Python to PATH".
    pause
    exit /b 1
)

REM Instala dependências incluindo PyInstaller
echo [1/3] Instalando dependencias...
pip install customtkinter plyer pyinstaller --quiet
IF ERRORLEVEL 1 (
    echo [ERRO] Falha ao instalar dependencias.
    pause
    exit /b 1
)

REM Gera o executável usando python -m pyinstaller (mais confiável no Windows)
echo [2/3] Gerando executavel com PyInstaller...
python -m PyInstaller ^
    --onedir ^
    --windowed ^
    --name "ITTaskManager" ^
    --clean ^
    --noconfirm ^
    it_task_manager.py

IF ERRORLEVEL 1 (
    echo [ERRO] Falha ao gerar o executavel.
    pause
    exit /b 1
)

echo [3/3] Build concluido com sucesso!
echo.
echo Executavel gerado em: dist\ITTaskManager\ITTaskManager.exe
echo.
echo Copie toda a pasta dist\ITTaskManager\ para o PC destino.
echo O banco de dados sera criado automaticamente na mesma pasta.
echo.
pause
