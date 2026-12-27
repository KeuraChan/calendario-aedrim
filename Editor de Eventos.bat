@echo off
rem Abre o editor de eventos do calendario (ferramentas\editor-eventos).
cd /d "%~dp0"
set "EDITOR=ferramentas\editor-eventos\editor.pyw"
where pyw >nul 2>nul && start "" pyw -3 "%EDITOR%" && exit /b
where pythonw >nul 2>nul && start "" pythonw "%EDITOR%" && exit /b
echo.
echo  O Python nao esta instalado neste computador.
echo  Baixe em https://www.python.org/downloads/ e marque
echo  a opcao "Add python.exe to PATH" durante a instalacao.
echo.
pause
