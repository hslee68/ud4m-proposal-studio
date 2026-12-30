@echo off
setlocal
cd /d "%~dp0" || exit /b 1
if not exist ".agents\plugins\marketplace.json" goto error
if not exist "plugins\ud4m-proposal-studio\.codex-plugin\plugin.json" goto error
where codex >nul 2>&1
if errorlevel 1 (
 echo Codex CLI not found. See README.md.
 goto error
)
echo Installing UD4M Proposal Studio v14 from %CD%
echo Keep this directory in place after installation.
call codex plugin marketplace add "%CD%"
if errorlevel 1 goto error
call codex plugin add ud4m-proposal-studio@ud4m-team
if errorlevel 1 goto error
echo Installed. Restart Codex and open a new chat.
if not defined UD4M_TEST pause
exit /b 0
:error
echo Installation stopped. See README.md.
if not defined UD4M_TEST pause
exit /b 1
