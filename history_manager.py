# -*- coding: utf-8 -*-
"""历史记录管理模块"""

import json
import os
import shutil
import hashlib
from datetime import datetime
from typing import List, Dict, Optional
import logging

class HistoryManager:
    """历史记录管理器"""
    
    def __init__(self, history_path: str):
        self.history_path = history_path
        self.history = self.load()
    
    def load(self) -> List[Dict]:
        """加载历史记录"""
        if os.path.exists(self.history_path):
            try:
                with open(self.history_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                logging.error(f"加载历史记录失败: {e}")
        return []
    
    def save(self):
        """保存历史记录"""
        try:
            with open(self.history_path, 'w', encoding='utf-8') as f:
                json.dump(self.history, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logging.error(f"保存历史记录失败: {e}")
    
    def add_record(self, source: str, destination: str, subject: str, 
                   status: str = "success", filename: str = None):
        """添加移动记录"""
        record = {
            "id": hashlib.md5(f"{source}{datetime.now().isoformat()}".encode()).hexdigest()[:8],
            "timestamp": datetime.now().isoformat(),
            "source": source,
            "destination": destination,
            "subject": subject,
            "status": status,
            "filename": filename or os.path.basename(source),
            "file_size": os.path.getsize(source) if os.path.exists(source) else 0,
            "file_hash": self.calculate_hash(source) if os.path.exists(source) else ""
        }
        
        self.history.insert(0, record)  # 最新记录放在前面
        self.save()
        return record
    
    def calculate_hash(self, file_path: str) -> str:
        """计算文件CRC32"""
        try:
            with open(file_path, 'rb') as f:
                return str(zlib.crc32(f.read()))
        except:
            return ""
    
    def get_records(self, limit: int = None) -> List[Dict]:
        """获取历史记录"""
        if limit:
            return self.history[:limit]
        return self.history
    
    def get_record_by_id(self, record_id: str) -> Optional[Dict]:
        """根据ID获取记录"""
        for record in self.history:
            if record.get('id') == record_id:
                return record
        return None
    
    def get_records_by_date(self, date: str) -> List[Dict]:
        """根据日期获取记录（格式：YYYY-MM-DD）"""
        return [r for r in self.history if r['timestamp'].startswith(date)]
    
    def undo_record(self, record_id: str) -> bool:
        """撤销单条记录"""
        record = self.get_record_by_id(record_id)
        if not record:
            logging.error(f"未找到记录: {record_id}")
            return False
        
        source = record['source']
        destination = record['destination']
        
        # 检查目标文件是否存在
        if not os.path.exists(destination):
            logging.error(f"目标文件不存在: {destination}")
            return False
        
        # 检查原位置
        source_dir = os.path.dirname(source)
        if not os.path.exists(source_dir):
            os.makedirs(source_dir, exist_ok=True)
        
        # 处理文件名冲突
        final_dest = source
        if os.path.exists(source):
            # 计算文件哈希比较
            old_hash = record.get('file_hash', '')
            current_hash = self.calculate_hash(source) if os.path.exists(source) else ""
            
            if old_hash == current_hash:
                # 相同文件，直接覆盖
                pass
            else:
                # 不同文件，移动到临时目录
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                backup_name = f"{os.path.basename(source)}.conflict_{timestamp}"
                backup_path = os.path.join(source_dir, backup_name)
                shutil.move(source, backup_path)
                logging.info(f"冲突文件已备份: {backup_path}")
        
        try:
            # 移动文件回原位置
            shutil.move(destination, final_dest)
            
            # 更新记录状态
            record['status'] = "undone"
            record['undo_time'] = datetime.now().isoformat()
            self.save()
            
            logging.info(f"撤销移动: {destination} -> {final_dest}")
            return True
            
        except Exception as e:
            logging.error(f"撤销移动失败: {e}")
            return False
    
    def undo_batch(self, record_ids: List[str]) -> Dict:
        """批量撤销"""
        results = {"success": 0, "failed": 0, "failed_ids": []}
        
        for record_id in record_ids:
            if self.undo_record(record_id):
                results["success"] += 1
            else:
                results["failed"] += 1
                results["failed_ids"].append(record_id)
        
        return results
    
    def clear_history(self):
        """清空历史记录"""
        self.history = []
        self.save()
    
    def export_to_csv(self, csv_path: str):
        """导出为CSV"""
        import csv
        try:
            with open(csv_path, 'w', newline='', encoding='utf-8-sig') as f:
                if not self.history:
                    return
                
                fieldnames = ['timestamp', 'filename', 'source', 'destination', 'subject', 'status']
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                
                for record in self.history:
                    writer.writerow({
                        'timestamp': record.get('timestamp', ''),
                        'filename': record.get('filename', ''),
                        'source': record.get('source', ''),
                        'destination': record.get('destination', ''),
                        'subject': record.get('subject', ''),
                        'status': record.get('status', '')
                    })
            
            logging.info(f"历史记录已导出到: {csv_path}")
        except Exception as e:
            logging.error(f"导出历史记录失败: {e}")