# -*- coding: utf-8 -*-
"""图形化界面"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog, scrolledtext
import threading
import logging
import os
from datetime import datetime

class FileOrganizerGUI:
    """主界面"""
    
    def __init__(self, config_manager, history_manager, snapshot_manager, cses_parser):
        self.config_manager = config_manager
        self.history_manager = history_manager
        self.snapshot_manager = snapshot_manager
        self.cses_parser = cses_parser
        
        self.root = tk.Tk()
        self.root.title("智能文件整理助手 v2.0")
        self.root.geometry("1100x750")
        
        self.monitor = None
        self.organizer = None
        self.log_queue = []
        
        self.setup_logging()
        self.create_widgets()
        self.load_config_to_ui()
        self.update_log_display()
    
    def setup_logging(self):
        """设置日志"""
        class QueueHandler(logging.Handler):
            def __init__(self, queue):
                super().__init__()
                self.queue = queue
            
            def emit(self, record):
                self.queue.append(self.format(record))
        
        handler = QueueHandler(self.log_queue)
        handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))
        logging.getLogger().addHandler(handler)
    
    def create_widgets(self):
        """创建界面组件"""
        # 菜单栏
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="文件", menu=file_menu)
        file_menu.add_command(label="导入配置", command=self.import_config)
        file_menu.add_command(label="导出配置", command=self.export_config)
        file_menu.add_separator()
        file_menu.add_command(label="退出", command=self.on_closing)
        
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="帮助", menu=help_menu)
        help_menu.add_command(label="使用说明", command=self.show_help)
        help_menu.add_command(label="关于", command=self.show_about)
        
        # 标签页
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        self.create_monitor_tab()
        self.create_config_tab()
        self.create_history_tab()
        self.create_cses_tab()
    
    def create_monitor_tab(self):
        """创建监控标签页"""
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text="文件监控")
        
        # 控制面板
        control_frame = ttk.LabelFrame(frame, text="控制面板", padding=10)
        control_frame.pack(fill=tk.X, padx=10, pady=5)
        
        self.status_var = tk.StringVar(value="● 未启动")
        status_label = ttk.Label(control_frame, textvariable=self.status_var, 
                                  font=("Arial", 10, "bold"))
        status_label.pack(side=tk.LEFT, padx=5)
        
        self.start_btn = ttk.Button(control_frame, text="启动监控", command=self.start_monitoring)
        self.start_btn.pack(side=tk.LEFT, padx=5)
        
        self.stop_btn = ttk.Button(control_frame, text="停止监控", command=self.stop_monitoring, state=tk.DISABLED)
        self.stop_btn.pack(side=tk.LEFT, padx=5)
        
        ttk.Button(control_frame, text="立即整理", command=self.organize_now).pack(side=tk.LEFT, padx=5)
        
        # 监控文件夹列表
        folders_frame = ttk.LabelFrame(frame, text="监控中的文件夹", padding=10)
        folders_frame.pack(fill=tk.X, padx=10, pady=5)
        
        self.folders_listbox = tk.Listbox(folders_frame, height=4)
        self.folders_listbox.pack(fill=tk.X, padx=5, pady=5)
        
        # 日志显示
        log_frame = ttk.LabelFrame(frame, text="实时日志", padding=10)
        log_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        self.log_text = scrolledtext.ScrolledText(log_frame, height=15, wrap=tk.WORD)
        self.log_text.pack(fill=tk.BOTH, expand=True)
        
        self.log_text.tag_config("INFO", foreground="black")
        self.log_text.tag_config("WARNING", foreground="orange")
        self.log_text.tag_config("ERROR", foreground="red")
        
        ttk.Button(log_frame, text="清空日志", command=self.clear_log).pack(pady=5)
    
    def create_config_tab(self):
        """创建配置标签页"""
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text="配置管理")
        
        # 使用Canvas实现滚动
        canvas = tk.Canvas(frame)
        scrollbar = ttk.Scrollbar(frame, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)
        
        scrollable_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # API配置
        api_frame = ttk.LabelFrame(scrollable_frame, text="API配置", padding=10)
        api_frame.pack(fill=tk.X, padx=10, pady=5)
        
        ttk.Label(api_frame, text="API地址:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.api_url_var = tk.StringVar()
        ttk.Entry(api_frame, textvariable=self.api_url_var, width=50).grid(row=0, column=1, padx=5)
        
        ttk.Label(api_frame, text="API密钥:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.api_key_var = tk.StringVar()
        ttk.Entry(api_frame, textvariable=self.api_key_var, width=50, show="*").grid(row=1, column=1, padx=5)
        
        ttk.Label(api_frame, text="模型名称:").grid(row=2, column=0, sticky=tk.W, pady=5)
        self.api_model_var = tk.StringVar()
        ttk.Entry(api_frame, textvariable=self.api_model_var, width=50).grid(row=2, column=1, padx=5)
        
        # 监控文件夹配置
        watch_frame = ttk.LabelFrame(scrollable_frame, text="监控文件夹", padding=10)
        watch_frame.pack(fill=tk.X, padx=10, pady=5)
        
        self.watch_listbox = tk.Listbox(watch_frame, height=5)
        self.watch_listbox.pack(fill=tk.X, pady=5)
        
        btn_frame = ttk.Frame(watch_frame)
        btn_frame.pack()
        ttk.Button(btn_frame, text="添加文件夹", command=self.add_watch_folder).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="删除选中", command=self.remove_watch_folder).pack(side=tk.LEFT, padx=5)
        
        # 递归监控选项
        self.recursive_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(watch_frame, text="递归监控子文件夹", variable=self.recursive_var).pack(pady=5)
        
        # 文件扩展名
        ext_frame = ttk.LabelFrame(scrollable_frame, text="文件扩展名", padding=10)
        ext_frame.pack(fill=tk.X, padx=10, pady=5)
        
        self.extensions_var = tk.StringVar()
        ttk.Entry(ext_frame, textvariable=self.extensions_var, width=60).pack(fill=tk.X, pady=5)
        ttk.Label(ext_frame, text="用逗号分隔，如: .ppt, .docx, .pdf").pack()
        
        # 科目文件夹
        subject_frame = ttk.LabelFrame(scrollable_frame, text="科目文件夹", padding=10)
        subject_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        columns = ('科目', '目标文件夹')
        self.subject_tree = ttk.Treeview(subject_frame, columns=columns, show='headings', height=8)
        self.subject_tree.heading('科目', text='科目')
        self.subject_tree.heading('目标文件夹', text='目标文件夹')
        self.subject_tree.pack(fill=tk.BOTH, expand=True)
        
        subject_btn_frame = ttk.Frame(subject_frame)
        subject_btn_frame.pack(pady=5)
        ttk.Button(subject_btn_frame, text="添加", command=self.add_subject).pack(side=tk.LEFT, padx=5)
        ttk.Button(subject_btn_frame, text="编辑", command=self.edit_subject).pack(side=tk.LEFT, padx=5)
        ttk.Button(subject_btn_frame, text="删除", command=self.delete_subject).pack(side=tk.LEFT, padx=5)
        
        # 其他配置
        other_frame = ttk.LabelFrame(scrollable_frame, text="其他配置", padding=10)
        other_frame.pack(fill=tk.X, padx=10, pady=5)
        
        self.auto_startup_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(other_frame, text="开机自启动", variable=self.auto_startup_var,
                       command=self.toggle_auto_startup).pack(anchor=tk.W, pady=5)
        
        # 整理时间窗口
        ttk.Label(other_frame, text="整理时间窗口 (每行一个，格式 HH:MM-HH:MM):").pack(anchor=tk.W)
        self.time_windows_text = tk.Text(other_frame, height=4, width=40)
        self.time_windows_text.pack(fill=tk.X, pady=5)
        
        # 保存按钮
        ttk.Button(scrollable_frame, text="保存配置", command=self.save_config).pack(pady=10)
    
    def create_history_tab(self):
        """创建历史记录标签页"""
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text="移动历史")
        
        # 历史表格
        columns = ('时间', '文件名', '原位置', '目标位置', '科目', '状态')
        self.history_tree = ttk.Treeview(frame, columns=columns, show='headings', height=20)
        
        for col in columns:
            self.history_tree.heading(col, text=col)
            self.history_tree.column(col, width=120)
        
        self.history_tree.column('文件名', width=150)
        self.history_tree.column('原位置', width=200)
        self.history_tree.column('目标位置', width=200)
        
        self.history_tree.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # 滚动条
        scrollbar = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=self.history_tree.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.history_tree.configure(yscrollcommand=scrollbar.set)
        
        # 按钮
        btn_frame = ttk.Frame(frame)
        btn_frame.pack(pady=5)
        
        ttk.Button(btn_frame, text="撤销选中", command=self.undo_selected).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="批量撤销", command=self.undo_batch).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="刷新", command=self.load_history).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="导出CSV", command=self.export_history).pack(side=tk.LEFT, padx=5)
        
        # 加载历史
        self.load_history()
    
    def create_cses_tab(self):
        """创建CSES课程表标签页"""
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text="课程表(CSES)")
        
        # CSES文件选择
        file_frame = ttk.LabelFrame(frame, text="CSES文件", padding=10)
        file_frame.pack(fill=tk.X, padx=10, pady=5)
        
        self.cses_path_var = tk.StringVar()
        ttk.Entry(file_frame, textvariable=self.cses_path_var, width=60).pack(side=tk.LEFT, padx=5)
        ttk.Button(file_frame, text="浏览", command=self.select_cses_file).pack(side=tk.LEFT, padx=5)
        ttk.Button(file_frame, text="加载", command=self.load_cses_file).pack(side=tk.LEFT, padx=5)
        
        # CSES信息显示
        info_frame = ttk.LabelFrame(frame, text="课程表信息", padding=10)
        info_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        self.cses_info_text = scrolledtext.ScrolledText(info_frame, height=15, wrap=tk.WORD)
        self.cses_info_text.pack(fill=tk.BOTH, expand=True)
    
    def load_config_to_ui(self):
        """加载配置到UI"""
        config = self.config_manager.config
        
        # API配置
        self.api_url_var.set(config.get('api', {}).get('base_url', ''))
        self.api_key_var.set(config.get('api', {}).get('api_key', ''))
        self.api_model_var.set(config.get('api', {}).get('model', ''))
        
        # 监控文件夹
        for folder_info in config.get('watch_folders', []):
            folder_path = folder_info.get('path', '')
            self.watch_listbox.insert(tk.END, folder_path)
            self.folders_listbox.insert(tk.END, folder_path)
        
        # 扩展名
        self.extensions_var.set(', '.join(config.get('extensions', [])))
        
        # 科目文件夹
        for subject, folder in config.get('subject_folders', {}).items():
            self.subject_tree.insert('', tk.END, values=(subject, folder))
        
        # 开机自启动
        self.auto_startup_var.set(config.get('auto_startup', False))
        
        # 时间窗口
        windows = config.get('organize_schedule', {}).get('custom_windows', [])
        self.time_windows_text.delete(1.0, tk.END)
        self.time_windows_text.insert(1.0, '\n'.join(windows))
        
        # CSES路径
        self.cses_path_var.set(config.get('cses_path', ''))
    
    def save_config(self):
        """保存配置"""
        # 更新配置
        self.config_manager.config['api']['base_url'] = self.api_url_var.get()
        self.config_manager.config['api']['api_key'] = self.api_key_var.get()
        self.config_manager.config['api']['model'] = self.api_model_var.get()
        
        # 监控文件夹
        watch_folders = []
        for i in range(self.watch_listbox.size()):
            watch_folders.append({
                'path': self.watch_listbox.get(i),
                'recursive': self.recursive_var.get()
            })
        self.config_manager.config['watch_folders'] = watch_folders
        
        # 扩展名
        ext_str = self.extensions_var.get()
        extensions = [e.strip() for e in ext_str.split(',') if e.strip()]
        self.config_manager.config['extensions'] = extensions
        
        # 科目文件夹
        subject_folders = {}
        for item in self.subject_tree.get_children():
            values = self.subject_tree.item(item)['values']
            subject_folders[values[0]] = values[1]
        self.config_manager.config['subject_folders'] = subject_folders
        
        # 开机自启动
        self.config_manager.config['auto_startup'] = self.auto_startup_var.get()
        
        # 时间窗口
        windows_text = self.time_windows_text.get(1.0, tk.END).strip()
        windows = [w.strip() for w in windows_text.split('\n') if w.strip()]
        if 'organize_schedule' not in self.config_manager.config:
            self.config_manager.config['organize_schedule'] = {}
        self.config_manager.config['organize_schedule']['custom_windows'] = windows
        
        # CSES路径
        self.config_manager.config['cses_path'] = self.cses_path_var.get()
        
        # 保存
        self.config_manager.save()
        messagebox.showinfo("成功", "配置已保存")
    
    def start_monitoring(self):
        """启动监控"""
        from monitor import FileMonitor
        from organizer import FileOrganizer
        
        # 保存配置
        self.save_config()
        
        # 初始化整理器
        self.organizer = FileOrganizer(
            self.config_manager, 
            self.history_manager, 
            self.cses_parser
        )
        
        # 初始化监控器
        self.monitor = FileMonitor(
            self.organizer,
            self.snapshot_manager,
            self.config_manager,
            self.cses_parser
        )
        
        # 启动监控
        self.monitor.start()
        
        # 扫描已存在的文件
        threading.Thread(target=self.monitor.scan_existing_files, daemon=True).start()
        
        # 更新UI
        self.status_var.set("● 监控中")
        self.start_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.NORMAL)
        
        logging.info("文件整理服务已启动")
    
    def stop_monitoring(self):
        """停止监控"""
        if self.monitor:
            self.monitor.stop()
        
        self.status_var.set("● 已停止")
        self.start_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.DISABLED)
        
        logging.info("文件整理服务已停止")
    
    def organize_now(self):
        """立即整理"""
        if self.organizer and self.monitor:
            threading.Thread(target=self.monitor.organize_pending_files, daemon=True).start()
    
    def add_watch_folder(self):
        """添加监控文件夹"""
        folder = filedialog.askdirectory(title="选择要监控的文件夹")
        if folder:
            self.watch_listbox.insert(tk.END, folder)
            self.folders_listbox.insert(tk.END, folder)
    
    def remove_watch_folder(self):
        """删除监控文件夹"""
        selection = self.watch_listbox.curselection()
        if selection:
            index = selection[0]
            path = self.watch_listbox.get(index)
            self.watch_listbox.delete(index)
            
            # 从显示列表也删除
            for i in range(self.folders_listbox.size()):
                if self.folders_listbox.get(i) == path:
                    self.folders_listbox.delete(i)
                    break
    
    def add_subject(self):
        """添加科目"""
        dialog = tk.Toplevel(self.root)
        dialog.title("添加科目")
        dialog.geometry("400x150")
        
        ttk.Label(dialog, text="科目名称:").pack(pady=5)
        subject_var = tk.StringVar()
        ttk.Entry(dialog, textvariable=subject_var, width=30).pack()
        
        ttk.Label(dialog, text="目标文件夹:").pack(pady=5)
        folder_var = tk.StringVar()
        folder_frame = ttk.Frame(dialog)
        folder_frame.pack()
        ttk.Entry(folder_frame, textvariable=folder_var, width=30).pack(side=tk.LEFT)
        ttk.Button(folder_frame, text="浏览", 
                  command=lambda: folder_var.set(filedialog.askdirectory())).pack(side=tk.LEFT, padx=5)
        
        def save():
            subject = subject_var.get()
            folder = folder_var.get()
            if subject and folder:
                self.subject_tree.insert('', tk.END, values=(subject, folder))
                dialog.destroy()
        
        ttk.Button(dialog, text="保存", command=save).pack(pady=10)
    
    def edit_subject(self):
        """编辑科目"""
        selection = self.subject_tree.selection()
        if not selection:
            return
        
        item = self.subject_tree.item(selection[0])
        current_subject, current_folder = item['values']
        
        dialog = tk.Toplevel(self.root)
        dialog.title("编辑科目")
        dialog.geometry("400x150")
        
        ttk.Label(dialog, text="科目名称:").pack(pady=5)
        subject_var = tk.StringVar(value=current_subject)
        ttk.Entry(dialog, textvariable=subject_var, width=30).pack()
        
        ttk.Label(dialog, text="目标文件夹:").pack(pady=5)
        folder_var = tk.StringVar(value=current_folder)
        folder_frame = ttk.Frame(dialog)
        folder_frame.pack()
        ttk.Entry(folder_frame, textvariable=folder_var, width=30).pack(side=tk.LEFT)
        ttk.Button(folder_frame, text="浏览", 
                  command=lambda: folder_var.set(filedialog.askdirectory())).pack(side=tk.LEFT, padx=5)
        
        def save():
            subject = subject_var.get()
            folder = folder_var.get()
            if subject and folder:
                self.subject_tree.item(selection[0], values=(subject, folder))
                dialog.destroy()
        
        ttk.Button(dialog, text="保存", command=save).pack(pady=10)
    
    def delete_subject(self):
        """删除科目"""
        selection = self.subject_tree.selection()
        if selection:
            self.subject_tree.delete(selection[0])
    
    def toggle_auto_startup(self):
        """切换开机自启动"""
        self.config_manager.set_auto_startup(self.auto_startup_var.get())
    
    def select_cses_file(self):
        """选择CSES文件"""
        file_path = filedialog.askopenfilename(
            title="选择CSES文件",
            filetypes=[("YAML文件", "*.yaml *.yml"), ("JSON文件", "*.json"), ("所有文件", "*.*")]
        )
        if file_path:
            self.cses_path_var.set(file_path)
    
    def load_cses_file(self):
        """加载CSES文件"""
        path = self.cses_path_var.get()
        if path and os.path.exists(path):
            if self.cses_parser.load(path):
                # 显示信息
                info = f"课程表: {self.cses_parser.config.get('configuration', {}).get('name', '未知')}\n"
                info += f"科目数: {len(self.cses_parser.subjects)}\n"
                info += f"课程表数: {len(self.cses_parser.schedules)}\n\n"
                info += "科目列表:\n"
                for subject in self.cses_parser.subjects:
                    info += f"  - {subject.get('name')}\n"
                info += "\n整理时间窗口:\n"
                for start, end in self.cses_parser.time_windows:
                    info += f"  - {start} ~ {end}\n"
                
                self.cses_info_text.delete(1.0, tk.END)
                self.cses_info_text.insert(1.0, info)
                
                messagebox.showinfo("成功", "CSES文件加载成功")
            else:
                messagebox.showerror("错误", "CSES文件加载失败")
        else:
            messagebox.showwarning("警告", "请先选择CSES文件")
    
    def load_history(self):
        """加载历史记录"""
        for item in self.history_tree.get_children():
            self.history_tree.delete(item)
        
        records = self.history_manager.get_records(limit=100)
        for record in records:
            self.history_tree.insert('', 0, values=(
                record.get('timestamp', '')[:19],
                record.get('filename', ''),
                record.get('source', ''),
                record.get('destination', ''),
                record.get('subject', ''),
                record.get('status', '')
            ), tags=(record.get('id', ''),))
    
    def undo_selected(self):
        """撤销选中的记录"""
        selection = self.history_tree.selection()
        if not selection:
            messagebox.showwarning("提示", "请先选择要撤销的记录")
            return
        
        item = self.history_tree.item(selection[0])
        record_id = item.get('tags', [''])[0]
        
        if record_id:
            if messagebox.askyesno("确认", "确定要撤销这次移动吗？"):
                if self.history_manager.undo_record(record_id):
                    messagebox.showinfo("成功", "文件已移回原位置")
                    self.load_history()
                else:
                    messagebox.showerror("错误", "撤销失败")
    
    def undo_batch(self):
        """批量撤销"""
        selection = self.history_tree.selection()
        if not selection:
            messagebox.showwarning("提示", "请先选择要撤销的记录")
            return
        
        if messagebox.askyesno("确认", f"确定要撤销选中的 {len(selection)} 条记录吗？"):
            record_ids = []
            for item in selection:
                record_id = self.history_tree.item(item).get('tags', [''])[0]
                if record_id:
                    record_ids.append(record_id)
            
            results = self.history_manager.undo_batch(record_ids)
            messagebox.showinfo("完成", f"成功撤销 {results['success']} 条，失败 {results['failed']} 条")
            self.load_history()
    
    def export_history(self):
        """导出历史记录"""
        file_path = filedialog.asksaveasfilename(
            title="导出历史记录",
            defaultextension=".csv",
            filetypes=[("CSV文件", "*.csv"), ("JSON文件", "*.json")]
        )
        if file_path:
            if file_path.endswith('.csv'):
                self.history_manager.export_to_csv(file_path)
            else:
                import json
                with open(file_path, 'w', encoding='utf-8') as f:
                    json.dump(self.history_manager.history, f, ensure_ascii=False, indent=2)
            messagebox.showinfo("成功", f"历史记录已导出到 {file_path}")
    
    def import_config(self):
        """导入配置"""
        file_path = filedialog.askopenfilename(
            title="导入配置",
            filetypes=[("JSON文件", "*.json")]
        )
        if file_path:
            import shutil
            shutil.copy(file_path, self.config_manager.config_path)
            self.config_manager.load()
            self.load_config_to_ui()
            messagebox.showinfo("成功", "配置已导入")
    
    def export_config(self):
        """导出配置"""
        file_path = filedialog.asksaveasfilename(
            title="导出配置",
            defaultextension=".json",
            filetypes=[("JSON文件", "*.json")]
        )
        if file_path:
            import shutil
            shutil.copy(self.config_manager.config_path, file_path)
            messagebox.showinfo("成功", f"配置已导出到 {file_path}")
    
    def clear_log(self):
        """清空日志"""
        self.log_text.delete(1.0, tk.END)
    
    def update_log_display(self):
        """更新日志显示"""
        while self.log_queue:
            log_entry = self.log_queue.pop(0)
            if "ERROR" in log_entry:
                self.log_text.insert(tk.END, log_entry + "\n", "ERROR")
            elif "WARNING" in log_entry:
                self.log_text.insert(tk.END, log_entry + "\n", "WARNING")
            else:
                self.log_text.insert(tk.END, log_entry + "\n", "INFO")
            self.log_text.see(tk.END)
        
        self.root.after(100, self.update_log_display)
    
    def show_help(self):
        """显示帮助"""
        help_text = """智能文件整理助手 v2.0 使用说明

1. 基本功能
   - 自动监控指定文件夹
   - 根据文件名使用AI判断科目
   - 将文件移动到对应的科目文件夹

2. 配置步骤
   a. 在"配置管理"标签页填写API密钥
   b. 添加要监控的文件夹
   c. 配置科目及对应的目标文件夹
   d. 设置整理时间窗口或使用CSES课程表
   e. 点击"保存配置"

3. 启动监控
   - 点击"启动监控"按钮开始自动整理
   - 首次启动会扫描已存在的文件

4. 撤销操作
   - 在"移动历史"标签页可以查看和撤销移动

5. CSES课程表
   - 支持CSES格式的课程表文件
   - 可根据课程时间自动安排整理

如有问题，请查看日志文件 organizer.log
"""
        messagebox.showinfo("使用说明", help_text)
    
    def show_about(self):
        """显示关于"""
        about_text = """智能文件整理助手 v2.0

基于CSES课程表格式
使用AI智能分类文件

功能特点：
- 实时监控文件夹
- AI文件名分类
- 定时自动整理
- 历史记录与撤销
- 支持CSES课程表

© 2024
"""
        messagebox.showinfo("关于", about_text)
    
    def on_closing(self):
        """关闭窗口"""
        if self.monitor and self.monitor.is_monitoring:
            if messagebox.askyesno("确认", "监控正在运行，确定要退出吗？"):
                self.stop_monitoring()
                self.root.destroy()
        else:
            self.root.destroy()
    
    def run(self):
        """运行GUI"""
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        self.root.mainloop()