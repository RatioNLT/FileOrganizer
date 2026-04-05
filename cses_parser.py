# -*- coding: utf-8 -*-
"""
CSES (通用课程表交换格式) 解析器
用于读取课程表配置，判断整理时间窗口
"""

import yaml
import json
import logging
from datetime import datetime, time
from typing import List, Tuple, Optional, Dict, Any

class CSESParser:
    """CSES格式解析器"""
    
    def __init__(self, cses_path: str = None):
        self.cses_path = cses_path
        self.config = None
        self.subjects = []
        self.schedules = []
        self.time_windows = []  # 整理时间窗口列表
        
        if cses_path and os.path.exists(cses_path):
            self.load(cses_path)
    
    def load(self, cses_path: str) -> bool:
        """加载CSES文件"""
        try:
            with open(cses_path, 'r', encoding='utf-8') as f:
                if cses_path.endswith(('.yaml', '.yml')):
                    self.config = yaml.safe_load(f)
                else:
                    self.config = json.load(f)
            
            # 验证CSES格式
            if not self.validate():
                logging.error("CSES文件格式无效")
                return False
            
            # 解析课程表
            self.subjects = self.config.get('subjects', [])
            self.schedules = self.config.get('schedules', [])
            
            # 生成整理时间窗口
            self.generate_time_windows()
            
            logging.info(f"成功加载CSES文件: {cses_path}")
            return True
            
        except Exception as e:
            logging.error(f"加载CSES文件失败: {e}")
            return False
    
    def validate(self) -> bool:
        """验证CSES格式"""
        required_fields = ['version', 'configuration', 'subjects', 'schedules']
        for field in required_fields:
            if field not in self.config:
                logging.error(f"CSES文件缺少必要字段: {field}")
                return False
        
        # 验证版本
        if self.config.get('version') != 2:
            logging.warning(f"CSES版本不匹配: {self.config.get('version')}")
        
        return True
    
    def generate_time_windows(self):
        """根据课程表生成整理时间窗口"""
        self.time_windows = []
        
        # 从schedules中提取所有课程的结束时间
        end_times = set()
        for schedule in self.schedules:
            for cls in schedule.get('classes', []):
                end_time_str = cls.get('end_time')
                if end_time_str:
                    try:
                        end_time = datetime.strptime(end_time_str, '%H:%M:%S').time()
                        end_times.add(end_time)
                    except:
                        pass
        
        # 添加默认时间窗口（课程结束后15分钟）
        for end_time in sorted(end_times):
            # 计算结束时间后15分钟
            from datetime import timedelta
            end_dt = datetime.combine(datetime.today(), end_time)
            window_start = end_time
            window_end = (end_dt + timedelta(minutes=15)).time()
            self.time_windows.append((window_start, window_end))
        
        # 添加一天结束的整理窗口（默认18:00-19:00）
        if not self.time_windows:
            self.time_windows.append((time(18, 0, 0), time(19, 0, 0)))
        
        logging.info(f"生成了 {len(self.time_windows)} 个整理时间窗口")
    
    def should_organize_now(self) -> bool:
        """判断当前时间是否应该整理文件"""
        now = datetime.now().time()
        
        for start, end in self.time_windows:
            if start <= now <= end:
                return True
        
        return False
    
    def get_next_organize_time(self) -> Optional[datetime]:
        """获取下一个整理时间"""
        now = datetime.now()
        
        # 查找今天内下一个整理窗口
        for start, end in self.time_windows:
            start_dt = datetime.combine(now.date(), start)
            if start_dt > now:
                return start_dt
        
        # 如果今天没有，返回明天第一个窗口
        tomorrow = now.date() + timedelta(days=1)
        if self.time_windows:
            return datetime.combine(tomorrow, self.time_windows[0][0])
        
        return None
    
    def get_subject_by_name(self, name: str) -> Optional[Dict]:
        """根据名称获取科目信息"""
        for subject in self.subjects:
            if subject.get('name') == name:
                return subject
        return None
    
    def get_all_subject_names(self) -> List[str]:
        """获取所有科目名称"""
        names = [subject.get('name') for subject in self.subjects]
        names.append('其他')  # 添加默认分类
        return names
    
    def set_cses_path(self, path: str):
        """设置CSES文件路径"""
        self.cses_path = path
        if path and os.path.exists(path):
            self.load(path)