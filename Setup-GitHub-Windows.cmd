@echo off
setlocal
where codex >nul 2>&1 || goto error
where git >nul 2>&1 || goto error
call codex plugin marketplace list | findstr /B /C:"ud4m-team " >nul
if errorlevel 1 goto fresh
call codex plugin marketplace list --json | findstr /I /C:"github.com/hslee68/ud4m-proposal-studio" >nul
if errorlevel 1 goto conflict
call codex plugin marketplace upgrade ud4m-team
if errorlevel 1 goto error
goto install
:fresh
call codex plugin marketplace add https://github.com/hslee68/ud4m-proposal-studio.git
if errorlevel 1 goto error
:install
call codex plugin add ud4m-proposal-studio@ud4m-team
if errorlevel 1 goto error
call codex plugin list --marketplace ud4m-team
if errorlevel 1 goto error
echo Check version 15.3.0 or newer. Restart Codex and open a new chat.
if not defined UD4M_TEST pause
exit /b 0
:conflict
echo Existing marketplace has a different source. See README.md.
exit /b 1
:error
echo Setup stopped. Check Codex CLI, Git and network. See README.md.
if not defined UD4M_TEST pause
exit /b 1
