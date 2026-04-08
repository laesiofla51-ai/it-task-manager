@echo off
title IT Task Manager - Instalador
color 0A
echo.
echo  ============================================
echo   IT Task Manager - Instalacao Automatica
echo  ============================================
echo.

REM Verificar se Python está instalado
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo  [ERRO] Python nao encontrado!
    echo.
    echo  Acesse https://www.python.org/downloads/
    echo  Baixe Python 3.11 ou superior e instale.
    echo  IMPORTANTE: Marque "Add Python to PATH" na instalacao!
    echo.
    pause
    exit /b 1
)

echo  [OK] Python encontrado.
echo.
echo  Instalando dependencias...
echo.

pip install customtkinter plyer pyinstaller --quiet

if %errorlevel% neq 0 (
    echo  [ERRO] Falha ao instalar dependencias.
    pause
    exit /b 1
)

echo.
echo  [OK] Dependencias instaladas com sucesso!
echo.
echo  Iniciando IT Task Manager...
echo.

python it_task_manager.py

pause
