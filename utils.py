# -*- coding: utf-8 -*-
"""工具函数"""

import os
import hashlib
import zlib
from datetime import datetime

def calculate_file_hash(file_path: str, method: str = 'crc32') -> str:
    """计算文件哈希值"""
    try:
        if method == 'crc32':
            with open(file_path, 'rb') as f:
                return str(zlib.crc32(f.read()))
        elif method == 'md5':
            hash_md5 = hashlib.md5()
            with open(file_path, 'rb') as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    hash_md5.update(chunk)
            return hash_md5.hexdigest()
    except:
        return ""

def get_file_size_mb(file_path: str) -> float:
    """获取文件大小(MB)"""
    try:
        return os.path.getsize(file_path) / (1024 * 1024)
    except:
        return 0

def ensure_dir(dir_path: str) -> bool:
    """确保目录存在"""
    try:
        os.makedirs(dir_path, exist_ok=True)
        return True
    except:
        return False

def get_disk_free_space(path: str) -> float:
    """获取磁盘剩余空间(MB)"""
    try:
        import shutil
        usage = shutil.disk_usage(path)
        return usage.free / (1024 * 1024)
    except:
        return 0