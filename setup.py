# -*- coding: utf-8 -*-
"""PyInstaller打包配置"""

import sys
import os
from PyInstaller.__main__ import run

if __name__ == '__main__':
    # 打包参数
    opts = [
        'main.py',                          # 主程序文件
        '--name=FileOrganizer',             # 程序名称
        '--icon=icon.ico',                  # 图标
        '--onefile',                        # 打包成单个exe文件
        '--windowed',                       # 不显示控制台窗口
        '--noconfirm',                      # 覆盖输出目录
        '--clean',                          # 清理临时文件
        
        # 添加数据文件
        '--add-data=config.json;.',         # 配置文件模板
        '--add-data=example.yaml;.',        # CSES示例文件
        
        # 隐藏导入（确保所有依赖都被包含）
        '--hidden-import=watchdog',
        '--hidden-import=watchdog.observers',
        '--hidden-import=watchdog.events',
        '--hidden-import=openai',
        '--hidden-import=yaml',
        '--hidden-import=tkinter',
        '--hidden-import=tkinter.ttk',
        
        # 排除不必要的模块（减小体积）
        '--exclude-module=matplotlib',
        '--exclude-module=numpy',
        '--exclude-module=pandas',
        '--exclude-module=scipy',
        
        # 输出目录
        '--distpath=dist',
        '--workpath=build',
        '--specpath=spec',
    ]
    
    # 运行打包
    run(opts)
    
    print("\n打包完成！")
    print("输出文件: dist/FileOrganizer.exe")