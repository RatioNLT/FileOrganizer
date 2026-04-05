# -*- coding: utf-8 -*-
"""目录快照管理模块"""

import json
import os
import hashlib
from datetime import datetime
from typing import Dict, List, Optional
import logging

class SnapshotManager:
    """快照管理器 - 用于跟踪文件变化"""
    
    def __init__(self, snapshot_path: str):
        self.snapshot_path = snapshot_path
        self.snapshot = self.load()
    
    def load(self) -> Dict:
        """加载快照"""
        if os.path.exists(self.snapshot_path):
            try:
                with open(self.snapshot_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                logging.error(f"加载快照失败: {e}")
        
        return {"folders": {}, "last_scan": None}
    
    def save(self):
        """保存快照"""
        try:
            with open(self.snapshot_path, 'w', encoding='utf-8') as f:
                json.dump(self.snapshot, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logging.error(f"保存快照失败: {e}")
    
    def scan_folder(self, folder_path: str, recursive: bool = False) -> Dict:
        """扫描文件夹，返回文件列表"""
        files = {}
        
        if not os.path.exists(folder_path):
            return files
        
        if recursive:
            for root, dirs, filenames in os.walk(folder_path):
                for filename in filenames:
                    file_path = os.path.join(root, filename)
                    try:
                        stat = os.stat(file_path)
                        files[file_path] = {
                            "size": stat.st_size,
                            "mtime": stat.st_mtime,
                            "hash": self.calculate_hash(file_path)
                        }
                    except Exception as e:
                        logging.warning(f"无法读取文件 {file_path}: {e}")
        else:
            for item in os.listdir(folder_path):
                file_path = os.path.join(folder_path, item)
                if os.path.isfile(file_path):
                    try:
                        stat = os.stat(file_path)
                        files[file_path] = {
                            "size": stat.st_size,
                            "mtime": stat.st_mtime,
                            "hash": self.calculate_hash(file_path)
                        }
                    except Exception as e:
                        logging.warning(f"无法读取文件 {file_path}: {e}")
        
        return files
    
    def calculate_hash(self, file_path: str) -> str:
        """计算文件哈希（用于快速比较）"""
        try:
            # 使用文件大小+修改时间作为快速哈希
            stat = os.stat(file_path)
            return hashlib.md5(f"{stat.st_size}_{stat.st_mtime}".encode()).hexdigest()
        except:
            return ""
    
    def update_snapshot(self, folder_path: str, recursive: bool = False):
        """更新快照"""
        self.snapshot["folders"][folder_path] = {
            "recursive": recursive,
            "files": self.scan_folder(folder_path, recursive),
            "last_update": datetime.now().isoformat()
        }
        self.snapshot["last_scan"] = datetime.now().isoformat()
        self.save()
    
    def get_new_files(self, folder_path: str, recursive: bool = False) -> List[str]:
        """获取新增的文件"""
        current_files = self.scan_folder(folder_path, recursive)
        old_files = self.snapshot.get("folders", {}).get(folder_path, {}).get("files", {})
        
        new_files = []
        for file_path, info in current_files.items():
            if file_path not in old_files:
                new_files.append(file_path)
            elif old_files[file_path].get("hash") != info.get("hash"):
                # 文件已修改
                new_files.append(file_path)
        
        return new_files
    
    def get_deleted_files(self, folder_path: str, recursive: bool = False) -> List[str]:
        """获取已删除的文件"""
        current_files = self.scan_folder(folder_path, recursive)
        old_files = self.snapshot.get("folders", {}).get(folder_path, {}).get("files", {})
        
        deleted_files = []
        for file_path in old_files:
            if file_path not in current_files:
                deleted_files.append(file_path)
        
        return deleted_files
    
    def cleanup_deleted(self):
        """清理快照中已删除的文件记录"""
        for folder_path, folder_info in self.snapshot.get("folders", {}).items():
            if os.path.exists(folder_path):
                current_files = self.scan_folder(folder_path, folder_info.get("recursive", False))
                old_files = folder_info.get("files", {})
                
                # 删除不存在的文件记录
                for file_path in list(old_files.keys()):
                    if file_path not in current_files:
                        del folder_info["files"][file_path]
        
        self.save()
    
    def get_pending_files(self, watch_folders: List[Dict]) -> List[str]:
        """获取所有待处理的文件"""
        pending_files = []
        
        for folder_info in watch_folders:
            folder_path = folder_info.get('path')
            recursive = folder_info.get('recursive', False)
            
            if not os.path.exists(folder_path):
                continue
            
            # 获取新增和修改的文件
            new_files = self.get_new_files(folder_path, recursive)
            pending_files.extend(new_files)
            
            # 更新快照
            self.update_snapshot(folder_path, recursive)
        
        # 清理已删除的记录
        self.cleanup_deleted()
        
        return pending_files