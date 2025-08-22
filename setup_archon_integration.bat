@echo off
echo ========================================
echo Universal Archon Integration Setup
echo ========================================
echo.
echo Docker Agents: http://localhost:8052
echo MCP Server: http://localhost:8051  
echo Main Server: http://localhost:8181
echo UI Dashboard: http://localhost:3737
echo.

echo Choose setup method:
echo 1. Auto-detect current projects
echo 2. Manual project paths
echo 3. Copy files manually
echo.

set /p choice="Enter choice (1-3): "

if "%choice%"=="1" goto autodetect
if "%choice%"=="2" goto manual
if "%choice%"=="3" goto manual_copy
goto end

:autodetect
echo.
echo Auto-detecting projects in C:\Jarvis\AI Workspace...
for /d %%i in ("C:\Jarvis\AI Workspace\*") do (
    if exist "%%i\src" (
        echo Found project: %%i
        call :setup_project "%%i"
    )
)
goto end

:manual
echo.
echo Enter project paths (full path, press Enter after each):
echo Type 'done' when finished
echo.

:input_loop
set /p project_path="Project path: "
if /i "%project_path%"=="done" goto end
if exist "%project_path%" (
    call :setup_project "%project_path%"
    echo Added: %project_path%
) else (
    echo Path not found: %project_path%
)
goto input_loop

:manual_copy
echo.
echo Manual Setup Instructions:
echo.
echo For EACH of your 3 projects, copy these files:
echo.
echo 1. Copy to .cursor\commands\ folder:
echo    archon_universal_integration.md
echo.
echo 2. Copy to project root:
echo    trigger_docker_agents.py
echo.
echo 3. Test connection:
echo    python trigger_docker_agents.py health
echo.
echo 4. Use in Claude Code:
echo    @.cursor/commands/archon_universal_integration.md
echo.
goto end

:setup_project
set project=%~1
echo Setting up: %project%

REM Create .cursor/commands directory
if not exist "%project%\.cursor\commands" mkdir "%project%\.cursor\commands"

REM Copy integration file
copy /y "archon_universal_integration.md" "%project%\.cursor\commands\archon_integration.md" >nul

REM Copy trigger script
copy /y "trigger_docker_agents.py" "%project%\trigger_docker_agents.py" >nul

REM Create quick access script
echo import sys > "%project%\archon.py"
echo sys.path.append(r"C:\Jarvis\AI Workspace\Archon") >> "%project%\archon.py"
echo from trigger_docker_agents import AgentOrchestratorClient >> "%project%\archon.py"
echo client = AgentOrchestratorClient() >> "%project%\archon.py"
echo print("Archon connection ready - use trigger_docker_agents.py") >> "%project%\archon.py"

echo   - Created .cursor/commands/archon_integration.md
echo   - Created trigger_docker_agents.py
echo   - Created archon.py quick access
echo.
goto :eof

:end
echo.
echo ========================================
echo Setup Complete!
echo ========================================
echo.
echo Next steps for each project:
echo 1. Restart Claude Code/Cursor instances  
echo 2. Test: python trigger_docker_agents.py health
echo 3. Use: @.cursor/commands/archon_integration.md
echo 4. Access UI: http://localhost:3737
echo.
pause