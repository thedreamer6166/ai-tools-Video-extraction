@echo off
echo ====================================
echo  启动 FastAPI 后端 (端口 8000)
echo ====================================

cd /d "%~dp0fastapi_backend"

:: 检查虚拟环境
if not exist ".venv" (
    echo [INFO] 创建虚拟环境...
    python -m venv .venv
)

:: 激活虚拟环境
call .venv\Scripts\activate.bat

:: 安装依赖
echo [INFO] 安装/更新依赖...
pip install -r requirements.txt -q

:: 复制 .env 示例（首次运行）
if not exist ".env" (
    echo [WARN] 未找到 .env 文件，正在从 .env.example 复制...
    copy .env.example .env
    echo [WARN] 请编辑 .env 填入真实的 API Key 后重新运行！
    pause
    exit /b 1
)

echo [OK] 正在启动 uvicorn...
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
