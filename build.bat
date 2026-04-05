@echo off
chcp 65001 >nul
title 智能文件整理助手 - 打包工具

echo ========================================
echo    智能文件整理助手 - 打包工具
echo ========================================
echo.

:: 检查Python环境
echo [1/6] 检查Python环境...
python --version >nul 2>&1
if errorlevel 1 (
    echo 错误: 未找到Python，请先安装Python 3.7+
    pause
    exit /b 1
)
echo 完成！
echo.

:: 安装依赖
echo [2/6] 安装Python依赖...
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
if errorlevel 1 (
    echo 警告: 依赖安装可能失败，继续打包...
)
echo 完成！
echo.

:: 安装PyInstaller
echo [3/6] 安装PyInstaller...
pip install pyinstaller -i https://pypi.tuna.tsinghua.edu.cn/simple
echo 完成！
echo.

:: 清理旧文件
echo [4/6] 清理旧打包文件...
if exist "dist" rmdir /s /q "dist"
if exist "build" rmdir /s /q "build"
if exist "spec" rmdir /s /q "spec"
if exist "FileOrganizer_Setup.exe" del "FileOrganizer_Setup.exe"
echo 完成！
echo.

:: 打包成exe
echo [5/6] 打包成exe文件（这可能需要几分钟）...
pyinstaller --onefile --windowed --name=FileOrganizer --icon=icon.ico --add-data="config.json;." --add-data="example.yaml;." --hidden-import=watchdog --hidden-import=openai --hidden-import=yaml --exclude-module=matplotlib --exclude-module=numpy --exclude-module=pandas main.py

if errorlevel 1 (
    echo 错误: 打包失败！
    pause
    exit /b 1
)
echo 完成！
echo.

:: 检查NSIS
echo [6/6] 创建安装程序...
where makensis >nul 2>&1
if errorlevel 1 (
    echo 警告: 未找到NSIS编译器，跳过安装程序创建
    echo 请安装NSIS: https://nsis.sourceforge.io/Download
    echo.
    echo 已生成: dist/FileOrganizer.exe
    pause
    exit /b 0
)

:: 创建安装程序
makensis installer.nsi
if errorlevel 1 (
    echo 警告: 安装程序创建失败
    echo 已生成: dist/FileOrganizer.exe
) else (
    echo 完成！
    echo.
    echo ========================================
    echo    打包完成！
    echo ========================================
    echo.
    echo 输出文件:
    echo   - dist\FileOrganizer.exe  (主程序)
    echo   - FileOrganizer_Setup.exe (安装程序)
    echo.
)

pause