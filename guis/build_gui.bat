@echo off
chcp 65001 > nul
echo ==============================================
echo           ai 专家 一键打包脚本
echo ==============================================
echo 正在激活 Conda 环境...
call conda activate rag_agent

if errorlevel 1 (
    echo 错误：Conda 环境 rag_agent 激活失败，请检查环境是否存在！
    pause
    exit /b 1
)

echo 环境激活成功，开始打包程序...
pyinstaller -D -w -n "水利AI专家" -i "D:\Muhammad202510\百度网盘\大模型\AI大模型RAG与智能体开发_Agent项目\guis\people.ico" ^
--upx-dir . ^
--distpath "D:\Muhammad202510\水利AI\distributed_version" ^
--workpath "temp_build" ^
--specpath "temp_spec" ^
--paths "%cd%" ^
--paths "%cd%\.." ^
--exclude-module tkinter ^
--exclude-module matplotlib.tests ^
--hidden-import PySide6.QtXml ^
--add-data "%cd%\..\config;config" ^
--add-data "%cd%\..\prompts;prompts" ^
--add-data "%cd%\..\data;data" ^
--collect-submodules services ^
--collect-submodules views ^
--collect-submodules components ^
--collect-submodules agent ^
--collect-submodules rag ^
--collect-submodules model ^
--collect-submodules utils ^
--optimize=2 main.py

if errorlevel 1 (
    echo 错误：程序打包失败，请检查命令或文件路径！
    pause
    exit /b 1
)

echo 打包成功，开始清理临时文件...
rd /s /q temp_build
rd /s /q temp_spec
del /q "水利AI专家.spec"

echo ==============================================
echo 操作完成！
echo 打包后的程序位于：D:\Muhammad202510\水利AI\distributed_version\水利AI专家
echo ==============================================
pause
