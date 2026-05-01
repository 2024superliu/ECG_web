@echo off
chcp 65001 >nul
echo ===================================
echo   ECG自动诊断系统 - 启动脚本
echo ===================================
echo.

:: Check Python
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [错误] 未找到Python，请先安装Python 3.9+
    pause
    exit /b 1
)

:: Check Node
node --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [错误] 未找到Node.js，请先安装Node.js 18+
    pause
    exit /b 1
)

:: Install backend dependencies
echo [1/4] 安装后端依赖...
cd backend
pip install -r requirements.txt -q 2>nul
if %errorlevel% neq 0 (
    echo [警告] pip安装部分失败，尝试继续...
)
cd ..

:: Install frontend dependencies
echo [2/4] 安装前端依赖...
cd frontend
call npm install --silent 2>nul
cd ..

:: Start backend
echo [3/4] 启动后端服务 (端口 8001)...
start "ECG Backend" cmd /c "cd backend && python main.py"
timeout /t 3 /nobreak >nul

:: Start frontend
echo [4/4] 启动前端服务 (端口 5173)...
start "ECG Frontend" cmd /c "cd frontend && npm run dev"

echo.
echo ===================================
echo   系统启动完成！
echo   前端地址: http://localhost:5173
echo   后端地址: http://localhost:8001
echo ===================================
echo.
echo 按任意键退出此窗口...
pause >nul
