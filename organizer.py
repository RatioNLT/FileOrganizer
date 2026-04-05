# -*- coding: utf-8 -*-
"""文件整理核心逻辑"""

import os
import shutil
import time
import logging
from pathlib import Path
from typing import Optional, Tuple
import openai

class FileOrganizer:
    """文件整理器"""
    
    def __init__(self, config_manager, history_manager, cses_parser):
        self.config_manager = config_manager
        self.history_manager = history_manager
        self.cses_parser = cses_parser
        self.ai_client = None
        self.init_ai_client()
    
    def init_ai_client(self):
        """初始化AI客户端"""
        api_config = self.config_manager.get_api_config()
        if api_config.get('api_key'):
            try:
                self.ai_client = openai.OpenAI(
                    base_url=api_config.get('base_url'),
                    api_key=api_config.get('api_key'),
                )
                logging.info("AI客户端初始化成功")
            except Exception as e:
                logging.error(f"AI客户端初始化失败: {e}")
    
    def classify_file(self, filename: str) -> str:
        """使用AI分类文件"""
        if not self.ai_client:
            logging.warning("AI客户端未初始化，返回'其他'")
            return "其他"
        
        subjects = self.cses_parser.get_all_subject_names()
        
        prompt = f"""你是一个文件分类助手。请根据文件名判断它属于以下哪个科目：
{', '.join(subjects)}

文件名：{filename}

规则：
1. 只输出科目名称，不要输出任何其他文字
2. 如果无法判断，输出"其他"

输出："""
        
        try:
            api_config = self.config_manager.get_api_config()
            response = self.ai_client.chat.completions.create(
                model=api_config.get('model'),
                messages=[
                    {"role": "system", "content": "你是一个准确的文件分类器。"},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,
                max_tokens=10,
                timeout=10
            )
            
            subject = response.choices[0].message.content.strip()
            
            if subject not in subjects:
                subject = "其他"
            
            logging.info(f"AI分类: {filename} -> {subject}")
            return subject
            
        except Exception as e:
            logging.error(f"AI调用失败: {e}")
            return "其他"  # 失败时返回"其他"，下次重试
    
    def get_target_path(self, subject: str, filename: str) -> Optional[str]:
        """获取目标路径，处理磁盘空间问题"""
        subject_folders = self.config_manager.get_subject_folders()
        
        # 获取科目对应的目标文件夹
        target_dir = subject_folders.get(subject)
        if not target_dir:
            logging.warning(f"科目 '{subject}' 没有配置目标文件夹")
            return None
        
        # 确保目标文件夹存在
        try:
            os.makedirs(target_dir, exist_ok=True)
        except Exception as e:
            logging.error(f"创建目标文件夹失败: {e}")
            return self.get_fallback_path(filename)
        
        # 检查磁盘空间
        if not self.check_disk_space(target_dir):
            logging.warning(f"磁盘空间不足: {target_dir}")
            return self.get_fallback_path(filename)
        
        # 处理文件名冲突
        target_path = os.path.join(target_dir, filename)
        if os.path.exists(target_path):
            base, ext = os.path.splitext(filename)
            counter = 1
            while True:
                new_name = f"{base}_{counter}{ext}"
                new_path = os.path.join(target_dir, new_name)
                if not os.path.exists(new_path):
                    target_path = new_path
                    break
                counter += 1
        
        return target_path
    
    def check_disk_space(self, path: str, required_mb: int = 100) -> bool:
        """检查磁盘空间是否充足"""
        try:
            import shutil
            usage = shutil.disk_usage(path)
            free_mb = usage.free / (1024 * 1024)
            return free_mb > required_mb
        except:
            return False
    
    def get_fallback_path(self, filename: str) -> Optional[str]:
        """获取备用路径（磁盘空间不足时）"""
        # 尝试顺序：D盘 -> C盘 -> E盘 -> 缓存目录
        drives = ['D:', 'C:', 'E:']
        
        for drive in drives:
            fallback_dir = os.path.join(drive, 'temp', 'file_organizer_cache')
            try:
                os.makedirs(fallback_dir, exist_ok=True)
                if self.check_disk_space(fallback_dir, 50):
                    target_path = os.path.join(fallback_dir, filename)
                    # 处理重名
                    if os.path.exists(target_path):
                        base, ext = os.path.splitext(filename)
                        counter = 1
                        while True:
                            new_name = f"{base}_{counter}{ext}"
                            new_path = os.path.join(fallback_dir, new_name)
                            if not os.path.exists(new_path):
                                target_path = new_path
                                break
                            counter += 1
                    logging.warning(f"使用备用目录: {target_path}")
                    return target_path
            except:
                continue
        
        # 最后尝试使用系统临时目录
        import tempfile
        temp_dir = tempfile.gettempdir()
        target_path = os.path.join(temp_dir, filename)
        logging.warning(f"使用临时目录: {target_path}")
        return target_path
    
    def move_file(self, source_path: str, subject: str) -> Tuple[bool, Optional[str]]:
        """移动文件到目标文件夹"""
        filename = os.path.basename(source_path)
        target_path = self.get_target_path(subject, filename)
        
        if not target_path:
            return False, None
        
        # 如果目标路径和源路径相同，跳过
        if os.path.abspath(source_path) == os.path.abspath(target_path):
            logging.info(f"文件已在目标位置: {source_path}")
            return False, None
        
        # 重试机制
        max_retries = 3
        retry_delay = 2
        
        for attempt in range(max_retries):
            try:
                # 检查文件是否被占用
                if self.is_file_locked(source_path):
                    if attempt < max_retries - 1:
                        logging.warning(f"文件被占用，{retry_delay}秒后重试: {source_path}")
                        time.sleep(retry_delay)
                        continue
                    else:
                        logging.error(f"文件被占用，移动失败: {source_path}")
                        return False, None
                
                # 移动文件
                shutil.move(source_path, target_path)
                logging.info(f"移动文件: {source_path} -> {target_path}")
                
                # 记录历史
                self.history_manager.add_record(
                    source=source_path,
                    destination=target_path,
                    subject=subject,
                    filename=filename
                )
                
                return True, target_path
                
            except Exception as e:
                logging.error(f"移动文件失败 (尝试 {attempt + 1}/{max_retries}): {e}")
                if attempt < max_retries - 1:
                    time.sleep(retry_delay)
        
        return False, None
    
    def is_file_locked(self, file_path: str) -> bool:
        """检查文件是否被占用"""
        try:
            with open(file_path, 'rb') as f:
                return False
        except (PermissionError, OSError):
            return True
    
    def organize_file(self, file_path: str) -> bool:
        """整理单个文件"""
        # 检查扩展名
        ext = os.path.splitext(file_path)[1].lower()
        supported_extensions = self.config_manager.get_supported_extensions()
        
        if ext not in supported_extensions:
            logging.debug(f"不支持的文件类型，跳过: {file_path}")
            return False
        
        # AI分类
        filename = os.path.basename(file_path)
        subject = self.classify_file(filename)
        
        # 移动文件
        success, target_path = self.move_file(file_path, subject)
        
        return success
    
    def organize_batch(self, file_paths: list) -> Dict:
        """批量整理文件"""
        results = {"success": 0, "failed": 0, "skipped": 0}
        
        for file_path in file_paths:
            if self.organize_file(file_path):
                results["success"] += 1
            else:
                results["failed"] += 1
        
        return results