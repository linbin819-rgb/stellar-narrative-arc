@echo off
REM 启动 ReNovel-AI — 小说改写工具（星穹叙事弧子模块）
cd /d D:\星穹叙事弧\renovel-ai
call venv\Scripts\activate
echo.
echo ==============================
echo   ReNovel-AI 小说改写工具
echo   http://localhost:8080
echo ==============================
echo.
python main_sandbox.py
pause
