@echo off
setlocal EnableExtensions
title KOJI DDL // Local Build Pipeline

echo.
echo ========================================================
echo   KOJI DDL - WINDOWS x64 BUILD PIPELINE
echo ========================================================
echo.

echo [1/4] Verificando ambiente virtual (.venv)...
if not exist ".venv\Scripts\python.exe" (
    echo [ERRO] Ambiente virtual .venv nao encontrado.
    echo        Crie com: python -m venv .venv ^&^& .venv\Scripts\pip install -r requirements.txt
    echo.
    pause
    exit /b 1
)
if not exist ".venv\Scripts\pyinstaller.exe" (
    echo [INFO] PyInstaller nao encontrado na .venv. Instalando dependencias...
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt pyinstaller
    if errorlevel 1 (
        echo [ERRO] Falha ao instalar dependencias.
        pause
        exit /b 1
    )
)
echo       OK - Ambiente .venv validado.
echo.

echo [2/4] Limpando diretorios build/ e dist/...
if exist "build" rmdir /s /q "build"
if exist "dist" rmdir /s /q "dist"
if exist "KOJI-DDL-Windows-x64.zip" del /f /q "KOJI-DDL-Windows-x64.zip"
echo       OK - Cache de build limpo.
echo.

echo [3/4] Compilando executavel via PyInstaller (kojiDld.spec)...
".venv\Scripts\pyinstaller.exe" kojiDld.spec --clean -y
if errorlevel 1 (
    echo.
    echo [ERRO] Falha na compilacao do PyInstaller. Verifique o log acima.
    pause
    exit /b 1
)
echo       OK - Compilacao concluida.
echo.

echo [4/4] Gerando pacote de distribuicao KOJI-DDL-Windows-x64.zip...
if exist "dist\kojiDld.exe" (
    powershell -NoProfile -Command "Compress-Archive -Path 'dist\kojiDld.exe' -DestinationPath 'dist\KOJI-DDL-Windows-x64.zip' -Force"
) else if exist "dist\kojiDld" (
    powershell -NoProfile -Command "Compress-Archive -Path 'dist\kojiDld\*' -DestinationPath 'dist\KOJI-DDL-Windows-x64.zip' -Force"
) else (
    echo [ERRO] Saida de compilacao nao encontrada em dist\.
    pause
    exit /b 1
)

if errorlevel 1 (
    echo [ERRO] Falha ao gerar o arquivo ZIP.
    pause
    exit /b 1
)

echo.
echo ========================================================
echo   BUILD FINALIZADA COM SUCESSO!
echo ========================================================
echo   Executavel : %~dp0dist\kojiDld.exe
echo   Pacote ZIP : %~dp0dist\KOJI-DDL-Windows-x64.zip
echo ========================================================
echo.
pause
endlocal
