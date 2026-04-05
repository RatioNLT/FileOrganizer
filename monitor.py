# -*- coding: utf-8 -*-
"""文件监控模块"""

import os
import time
import threading
import logging
from datetime import datetime, timedelta
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from typing import List, Callable

class FileMonitor:
    """文件监控器"""
    
    def __init__(self, organizer, snapshot_manager, config_manager, cses_parser):
        self.organizer = organizer
        self.snapshot_manager = snapshot_manager
        self.config_manager = config_manager
        self.cses_parser = cses_parser
        self.observer = None
        self.is_monitoring = False
        self.pending_files = []  # 待处理文件队列
        self.last_organize_time = None
        self.organize_thread = None
        self.stop_thread = False
    
    def start(self):
        """开始监控"""
        if self.is_monitoring:
            return
        
        watch_folders = self.config_manager.get_watch_folders()
        if not watch_folders:
            logging.warning("没有配置监控文件夹")
            return
        
        # 启动文件系统监控
        event_handler = FileEventHandler(self)
        self.observer = Observer()
        
        for folder_info in watch_folders:
            folder_path = folder_info.get('path')
            recursive = folder_info.get('recursive', False)
            
            if os.path.exists(folder_path):
                self.observer.schedule(event_handler, folder_path, recursive=recursive)
                logging.info(f"监控文件夹: {folder_path} (递归: {recursive})")
            else:
                logging.warning(f"监控文件夹不存在: {folder_path}")
        
        self.observer.start()
        self.is_monitoring = True
        
        # 启动定时整理线程
        self.stop_thread = False
        self.organize_thread = threading.Thread(target=self._organize_loop, daemon=True)
        self.organize_thread.start()
        
        logging.info("文件监控服务已启动")
    
    def stop(self):
        """停止监控"""
        self.is_monitoring = False
        self.stop_thread = True
        
        if self.observer:
            self.observer.stop()
            self.observer.join()
        
        if self.organize_thread:
            self.organize_thread.join(timeout=5)
        
        logging.info("文件监控服务已停止")
    
    def on_file_created(self, file_path: str):
        """文件创建事件"""
        ext = os.path.splitext(file_path)[1].lower()
        supported = self.config_manager.get_supported_extensions()
        
        if ext in supported:
            logging.info(f"检测到新文件: {file_path}")
            self.add_pending_file(file_path)
    
    def add_pending_file(self, file_path: str):
        """添加待处理文件"""
        if file_path not in self.pending_files:
            self.pending_files.append(file_path)
    
    def _organize_loop(self):
        """定时整理循环"""
        while not self.stop_thread:
            try:
                # 检查是否需要整理
                if self.should_organize():
                    self.organize_pending_files()
                    self.last_organize_time = datetime.now()
                
                # 每秒检查一次
                time.sleep(1)
            except Exception as e:
                logging.error(f"整理循环异常: {e}")
    
    def should_organize(self) -> bool:
        """判断是否应该整理"""
        # 1. 检查CSES课程表时间窗口
        if self.cses_parser.should_organize_now():
            return True
        
        # 2. 检查自定义时间窗口
        custom_windows = self.config_manager.get_organize_windows()
        now = datetime.now()
        
        for window in custom_windows:
            try:
                start_str, end_str = window.split('-')
                start = datetime.strptime(start_str.strip(), '%H:%M').time()
                end = datetime.strptime(end_str.strip(), '%H:%M').time()
                
                if start <= now.time() <= end:
                    return True
            except:
                continue
        
        return False
    
    def organize_pending_files(self):
        """整理待处理文件"""
        if not self.pending_files:
            return
        
        # 等待文件写入完成
        time.sleep(2)
        
        files_to_process = self.pending_files.copy()
        self.pending_files.clear()
        
        logging.info(f"开始整理 {len(files_to_process)} 个文件")
        
        for file_path in files_to_process:
            # 检查文件是否还存在
            if not os.path.exists(file_path):
                continue
            
            # 整理文件
            self.organizer.organize_file(file_path)
    
    def scan_existing_files(self):
        """扫描已存在的文件（首次运行时）"""
        watch_folders = self.config_manager.get_watch_folders()
        
        for folder_info in watch_folders:
            folder_path = folder_info.get('path')
            recursive = folder_info.get('recursive', False)
            
            if not os.path.exists(folder_path):
                continue
            
            # 扫描文件
            files = self.snapshot_manager.scan_folder(folder_path, recursive)
            
            # 添加到待处理队列
            for file_path in files.keys():
                ext = os.path.splitext(file_path)[1].lower()
                supported = self.config_manager.get_supported_extensions()
                
                if ext in supported:
                    self.add_pending_file(file_path)
            
            # 更新快照
            self.snapshot_manager.update_snapshot(folder_path, recursive)
        
        logging.info(f"扫描完成，发现 {len(self.pending_files)} 个待处理文件")

class FileEventHandler(FileSystemEventHandler):
    """文件系统事件处理器"""
    
    def __init__(self, monitor: FileMonitor):
        self.monitor = monitor
    
    def on_created(self, event):
        if not event.is_directory:
            self.monitor.on_file_created(event.src_path)
    
    def on_modified(self, event):
        # 也处理修改事件（文件写入完成）
        if not event.is_directory:
            self.monitor.on_file_created(event.src_path)