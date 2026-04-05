# -*- coding: utf-8 -*-
"""配置管理模块"""

import json
import os
import shutil
from typing import List, Dict, Any
import logging

class ConfigManager:
    """配置管理器"""
    
    DEFAULT_CONFIG = {
        "watch_folders": [],  # 监控的文件夹列表，每个元素为 {"path": "", "recursive": False}
        "extensions": [".ppt", ".pptx", ".docx", ".txt", ".jpg", ".jpeg", ".png", ".pdf", ".xlsx", ".mp4"],
        "api": {
            "base_url": "https://api.siliconflow.cn/v1",
            "api_key": "",
            "model": "Qwen/Qwen2-7B-Instruct"
        },
        "subject_folders": {},  # 科目到文件夹的映射
        "cses_path": "",  # CSES课程表文件路径
        "organize_schedule": {
            "enabled": True,
            "custom_windows": []  # 自定义整理时间窗口，格式 ["09:00-10:00", "14:00-15:00"]
        },
        "auto_startup": False,  # 开机自启动
        "log_level": "INFO",
        "cache_dir": "cache"
    }
    
    def __init__(self, config_path: str):
        self.config_path = config_path
        self.config = self.load()
    
    def load(self) -> Dict:
        """加载配置"""
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    # 合并默认配置
                    for key, value in self.DEFAULT_CONFIG.items():
                        if key not in config:
                            config[key] = value
                    return config
            except Exception as e:
                logging.error(f"加载配置失败: {e}")
        
        # 创建默认配置
        config = self.DEFAULT_CONFIG.copy()
        self.save(config)
        return config
    
    def save(self, config: Dict = None):
        """保存配置"""
        if config is None:
            config = self.config
        
        try:
            # 备份原配置
            if os.path.exists(self.config_path):
                backup_path = f"{self.config_path}.bak"
                shutil.copy(self.config_path, backup_path)
            
            with open(self.config_path, 'w', encoding='utf-8') as f:
                json.dump(config, f, ensure_ascii=False, indent=2)
            
            logging.info("配置已保存")
        except Exception as e:
            logging.error(f"保存配置失败: {e}")
    
    def get_watch_folders(self) -> List[Dict]:
        """获取监控文件夹列表"""
        return self.config.get('watch_folders', [])
    
    def add_watch_folder(self, path: str, recursive: bool = False):
        """添加监控文件夹"""
        folders = self.get_watch_folders()
        if not any(f['path'] == path for f in folders):
            folders.append({'path': path, 'recursive': recursive})
            self.config['watch_folders'] = folders
            self.save()
    
    def remove_watch_folder(self, path: str):
        """删除监控文件夹"""
        folders = self.get_watch_folders()
        self.config['watch_folders'] = [f for f in folders if f['path'] != path]
        self.save()
    
    def get_supported_extensions(self) -> List[str]:
        """获取支持的文件扩展名"""
        return self.config.get('extensions', [])
    
    def get_api_config(self) -> Dict:
        """获取API配置"""
        return self.config.get('api', {})
    
    def get_subject_folders(self) -> Dict[str, str]:
        """获取科目文件夹映射"""
        return self.config.get('subject_folders', {})
    
    def set_subject_folder(self, subject: str, folder_path: str):
        """设置科目文件夹"""
        if 'subject_folders' not in self.config:
            self.config['subject_folders'] = {}
        self.config['subject_folders'][subject] = folder_path
        self.save()
    
    def get_cses_path(self) -> str:
        """获取CSES文件路径"""
        return self.config.get('cses_path', '')
    
    def set_cses_path(self, path: str):
        """设置CSES文件路径"""
        self.config['cses_path'] = path
        self.save()
    
    def get_organize_windows(self) -> List[str]:
        """获取整理时间窗口"""
        custom_windows = self.config.get('organize_schedule', {}).get('custom_windows', [])
        return custom_windows
    
    def set_organize_windows(self, windows: List[str]):
        """设置整理时间窗口"""
        if 'organize_schedule' not in self.config:
            self.config['organize_schedule'] = {}
        self.config['organize_schedule']['custom_windows'] = windows
        self.save()
    
    def set_auto_startup(self, enabled: bool):
        """设置开机自启动"""
        self.config['auto_startup'] = enabled
        self.save()
        
        if enabled:
            self.enable_auto_startup()
        else:
            self.disable_auto_startup()
    
    def enable_auto_startup(self):
        """启用开机自启动（Windows）"""
        if os.name == 'nt':
            try:
                import winreg
                key = winreg.OpenKey(
                    winreg.HKEY_CURRENT_USER,
                    r"Software\Microsoft\Windows\CurrentVersion\Run",
                    0, winreg.KEY_SET_VALUE
                )
                winreg.SetValueEx(key, "FileOrganizer", 0, winreg.REG_SZ, 
                                 f'"{sys.executable}" "{__file__}"')
                winreg.CloseKey(key)
                logging.info("已启用开机自启动")
            except Exception as e:
                logging.error(f"启用开机自启动失败: {e}")
    
    def disable_auto_startup(self):
        """禁用开机自启动（Windows）"""
        if os.name == 'nt':
            try:
                import winreg
                key = winreg.OpenKey(
                    winreg.HKEY_CURRENT_USER,
                    r"Software\Microsoft\Windows\CurrentVersion\Run",
                    0, winreg.KEY_SET_VALUE
                )
                winreg.DeleteValue(key, "FileOrganizer")
                winreg.CloseKey(key)
                logging.info("已禁用开机自启动")
            except:
                pass