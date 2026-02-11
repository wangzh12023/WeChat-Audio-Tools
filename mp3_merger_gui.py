#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MP3合并工具 - 图形界面版
将多个MP3文件合并成一个MP3文件
支持拖放文件，调整顺序
"""

import os
import sys
import subprocess
import tempfile
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
from pathlib import Path


class MP3MergerGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("MP3合并工具")
        self.root.geometry("700x600")
        self.root.resizable(True, True)
        
        # 设置图标
        try:
            self.root.iconbitmap("icon.ico")
        except:
            pass
        
        self.files_to_merge = []
        self.is_merging = False
        
        self.setup_ui()
        self.check_ffmpeg()
    
    def setup_ui(self):
        """设置用户界面"""
        # 主框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 标题
        title_label = ttk.Label(main_frame, text="🎶 MP3合并工具", font=("微软雅黑", 16, "bold"))
        title_label.pack(pady=(0, 5))
        
        subtitle_label = ttk.Label(main_frame, text="将多个MP3文件合并成一个文件", font=("微软雅黑", 10))
        subtitle_label.pack(pady=(0, 10))
        
        # 文件列表框架
        list_frame = ttk.LabelFrame(main_frame, text="待合并文件（按顺序排列）", padding="5")
        list_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        # 左側: 文件列表
        list_container = ttk.Frame(list_frame)
        list_container.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        self.file_listbox = tk.Listbox(list_container, selectmode=tk.SINGLE, font=("Consolas", 10))
        scrollbar = ttk.Scrollbar(list_container, orient=tk.VERTICAL, command=self.file_listbox.yview)
        self.file_listbox.configure(yscrollcommand=scrollbar.set)
        
        self.file_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 右侧: 排序按钮
        order_frame = ttk.Frame(list_frame)
        order_frame.pack(side=tk.RIGHT, fill=tk.Y, padx=(10, 0))
        
        ttk.Label(order_frame, text="调整顺序", font=("微软雅黑", 9)).pack(pady=(0, 5))
        ttk.Button(order_frame, text="⬆️ 上移", command=self.move_up, width=10).pack(pady=2)
        ttk.Button(order_frame, text="⬇️ 下移", command=self.move_down, width=10).pack(pady=2)
        ttk.Button(order_frame, text="⏫ 置顶", command=self.move_top, width=10).pack(pady=2)
        ttk.Button(order_frame, text="⏬ 置底", command=self.move_bottom, width=10).pack(pady=2)
        
        # 文件操作按钮框架
        btn_frame = ttk.Frame(main_frame)
        btn_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Button(btn_frame, text="📁 添加文件", command=self.add_files, width=15).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(btn_frame, text="📂 添加文件夹", command=self.add_folder, width=15).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(btn_frame, text="🗑️ 移除选中", command=self.remove_selected, width=15).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(btn_frame, text="🧹 清空列表", command=self.clear_list, width=15).pack(side=tk.LEFT)
        
        # 设置框架
        settings_frame = ttk.LabelFrame(main_frame, text="输出设置", padding="5")
        settings_frame.pack(fill=tk.X, pady=(0, 10))
        
        # 输出文件名
        output_frame = ttk.Frame(settings_frame)
        output_frame.pack(fill=tk.X, pady=(0, 5))
        
        ttk.Label(output_frame, text="输出文件:").pack(side=tk.LEFT)
        self.output_var = tk.StringVar(value="")
        self.output_entry = ttk.Entry(output_frame, textvariable=self.output_var, width=50)
        self.output_entry.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        ttk.Button(output_frame, text="浏览...", command=self.select_output_file, width=10).pack(side=tk.LEFT)
        
        # 比特率和质量设置
        quality_frame = ttk.Frame(settings_frame)
        quality_frame.pack(fill=tk.X)
        
        ttk.Label(quality_frame, text="输出比特率:").pack(side=tk.LEFT)
        self.bitrate_var = tk.StringVar(value="192k")
        bitrate_combo = ttk.Combobox(quality_frame, textvariable=self.bitrate_var, 
                                     values=["64k", "96k", "128k", "192k", "256k", "320k"],
                                     state='readonly', width=10)
        bitrate_combo.pack(side=tk.LEFT, padx=5)
        
        ttk.Label(quality_frame, text="  ").pack(side=tk.LEFT)
        
        # 是否保留间隔
        self.add_silence_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(quality_frame, text="文件之间添加0.5秒静音", 
                        variable=self.add_silence_var).pack(side=tk.LEFT, padx=10)
        
        # 合并按钮
        self.merge_btn = ttk.Button(main_frame, text="🔗 开始合并", command=self.start_merge, 
                                    style='Accent.TButton')
        self.merge_btn.pack(pady=(0, 10))
        
        # 进度条
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(main_frame, variable=self.progress_var, maximum=100)
        self.progress_bar.pack(fill=tk.X, pady=(0, 5))
        
        self.status_var = tk.StringVar(value="就绪")
        status_label = ttk.Label(main_frame, textvariable=self.status_var, font=("微软雅黑", 9))
        status_label.pack()
        
        # 日志框架
        log_frame = ttk.LabelFrame(main_frame, text="处理日志", padding="5")
        log_frame.pack(fill=tk.BOTH, expand=True, pady=(10, 0))
        
        self.log_text = scrolledtext.ScrolledText(log_frame, height=6, font=("Consolas", 9))
        self.log_text.pack(fill=tk.BOTH, expand=True)
        
        # 配置样式
        style = ttk.Style()
        style.configure('Accent.TButton', font=("微软雅黑", 11, "bold"))
    
    def log(self, message):
        """添加日志消息"""
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)
        self.root.update_idletasks()
    
    def check_ffmpeg(self):
        """检查ffmpeg是否安装"""
        try:
            subprocess.run(['ffmpeg', '-version'], 
                          stdout=subprocess.PIPE, 
                          stderr=subprocess.PIPE,
                          check=True,
                          creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0)
            self.log("✓ FFmpeg 已就绪")
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            self.log("⚠️ 警告: 未找到 FFmpeg!")
            self.log("请确保 FFmpeg 已安装并添加到系统 PATH")
            messagebox.showwarning("警告", 
                "未找到 FFmpeg!\n\n"
                "请下载 FFmpeg 并将其添加到系统环境变量中。\n\n"
                "下载地址: https://ffmpeg.org/download.html")
            return False
    
    def add_files(self):
        """添加文件"""
        files = filedialog.askopenfilenames(
            title="选择MP3文件",
            filetypes=[
                ("MP3文件", "*.mp3"),
                ("所有音频文件", "*.mp3;*.wav;*.m4a;*.aac;*.ogg;*.flac"),
                ("所有文件", "*.*")
            ]
        )
        
        for f in files:
            if f not in self.files_to_merge:
                self.files_to_merge.append(f)
                self.file_listbox.insert(tk.END, Path(f).name)
        
        self.update_status()
    
    def add_folder(self):
        """添加文件夹中的所有MP3文件"""
        folder = filedialog.askdirectory(title="选择文件夹")
        if folder:
            folder_path = Path(folder)
            
            # 收集并排序文件
            mp3_files = sorted(folder_path.glob('*.mp3'))
            
            added = 0
            for f in mp3_files:
                file_str = str(f)
                if file_str not in self.files_to_merge:
                    self.files_to_merge.append(file_str)
                    self.file_listbox.insert(tk.END, f.name)
                    added += 1
            
            self.log(f"从文件夹添加了 {added} 个MP3文件")
            self.update_status()
    
    def remove_selected(self):
        """移除选中的文件"""
        selected = self.file_listbox.curselection()
        if selected:
            idx = selected[0]
            self.files_to_merge.pop(idx)
            self.file_listbox.delete(idx)
            
            # 重新选中附近的项
            if self.file_listbox.size() > 0:
                new_idx = min(idx, self.file_listbox.size() - 1)
                self.file_listbox.selection_set(new_idx)
        
        self.update_status()
    
    def clear_list(self):
        """清空文件列表"""
        self.files_to_merge.clear()
        self.file_listbox.delete(0, tk.END)
        self.update_status()
    
    def move_up(self):
        """上移选中项"""
        selected = self.file_listbox.curselection()
        if selected and selected[0] > 0:
            idx = selected[0]
            # 交换文件列表
            self.files_to_merge[idx], self.files_to_merge[idx-1] = \
                self.files_to_merge[idx-1], self.files_to_merge[idx]
            # 更新显示
            text = self.file_listbox.get(idx)
            self.file_listbox.delete(idx)
            self.file_listbox.insert(idx-1, text)
            self.file_listbox.selection_set(idx-1)
    
    def move_down(self):
        """下移选中项"""
        selected = self.file_listbox.curselection()
        if selected and selected[0] < self.file_listbox.size() - 1:
            idx = selected[0]
            # 交换文件列表
            self.files_to_merge[idx], self.files_to_merge[idx+1] = \
                self.files_to_merge[idx+1], self.files_to_merge[idx]
            # 更新显示
            text = self.file_listbox.get(idx)
            self.file_listbox.delete(idx)
            self.file_listbox.insert(idx+1, text)
            self.file_listbox.selection_set(idx+1)
    
    def move_top(self):
        """置顶选中项"""
        selected = self.file_listbox.curselection()
        if selected and selected[0] > 0:
            idx = selected[0]
            file = self.files_to_merge.pop(idx)
            self.files_to_merge.insert(0, file)
            text = self.file_listbox.get(idx)
            self.file_listbox.delete(idx)
            self.file_listbox.insert(0, text)
            self.file_listbox.selection_set(0)
    
    def move_bottom(self):
        """置底选中项"""
        selected = self.file_listbox.curselection()
        if selected and selected[0] < self.file_listbox.size() - 1:
            idx = selected[0]
            file = self.files_to_merge.pop(idx)
            self.files_to_merge.append(file)
            text = self.file_listbox.get(idx)
            self.file_listbox.delete(idx)
            self.file_listbox.insert(tk.END, text)
            self.file_listbox.selection_set(self.file_listbox.size() - 1)
    
    def select_output_file(self):
        """选择输出文件"""
        file = filedialog.asksaveasfilename(
            title="保存合并后的MP3",
            defaultextension=".mp3",
            filetypes=[("MP3文件", "*.mp3")]
        )
        if file:
            self.output_var.set(file)
    
    def update_status(self):
        """更新状态"""
        count = len(self.files_to_merge)
        self.status_var.set(f"已添加 {count} 个文件")
    
    def start_merge(self):
        """开始合并"""
        if self.is_merging:
            return
        
        if len(self.files_to_merge) < 2:
            messagebox.showinfo("提示", "请至少添加2个文件进行合并!")
            return
        
        output_file = self.output_var.get().strip()
        if not output_file:
            messagebox.showinfo("提示", "请选择输出文件保存位置!")
            return
        
        self.is_merging = True
        self.merge_btn.configure(state='disabled')
        
        # 在新线程中执行合并
        thread = threading.Thread(target=self.do_merge)
        thread.daemon = True
        thread.start()
    
    def do_merge(self):
        """执行合并"""
        output_file = self.output_var.get().strip()
        bitrate = self.bitrate_var.get()
        add_silence = self.add_silence_var.get()
        
        self.log(f"\n{'='*50}")
        self.log(f"开始合并 {len(self.files_to_merge)} 个文件...")
        self.log(f"输出文件: {output_file}")
        self.log(f"比特率: {bitrate}")
        self.log(f"{'='*50}\n")
        
        self.progress_var.set(10)
        self.status_var.set("正在准备合并...")
        
        creationflags = subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0
        
        try:
            with tempfile.TemporaryDirectory() as tmpdir:
                # 创建文件列表
                list_file = os.path.join(tmpdir, 'filelist.txt')
                
                self.progress_var.set(20)
                
                if add_silence:
                    # 创建静音文件
                    silence_file = os.path.join(tmpdir, 'silence.mp3')
                    self.log("创建静音分隔...")
                    cmd = ['ffmpeg', '-f', 'lavfi', '-i', 'anullsrc=r=44100:cl=stereo',
                           '-t', '0.5', '-b:a', bitrate, '-y', silence_file]
                    subprocess.run(cmd, check=True, stdout=subprocess.PIPE, 
                                   stderr=subprocess.PIPE, creationflags=creationflags)
                    
                    # 写入文件列表（带静音）
                    with open(list_file, 'w', encoding='utf-8') as f:
                        for i, audio_file in enumerate(self.files_to_merge):
                            f.write(f"file '{audio_file}'\n")
                            if i < len(self.files_to_merge) - 1:
                                f.write(f"file '{silence_file}'\n")
                else:
                    # 写入文件列表（不带静音）
                    with open(list_file, 'w', encoding='utf-8') as f:
                        for audio_file in self.files_to_merge:
                            f.write(f"file '{audio_file}'\n")
                
                self.progress_var.set(40)
                self.status_var.set("正在合并音频...")
                
                # 列出要合并的文件
                for i, f in enumerate(self.files_to_merge):
                    self.log(f"  {i+1}. {Path(f).name}")
                
                self.log("\n正在合并...")
                
                # 使用ffmpeg concat协议合并
                cmd = [
                    'ffmpeg',
                    '-f', 'concat',
                    '-safe', '0',
                    '-i', list_file,
                    '-codec:a', 'libmp3lame',
                    '-b:a', bitrate,
                    '-y',
                    output_file
                ]
                
                self.progress_var.set(60)
                
                result = subprocess.run(cmd, check=True, stdout=subprocess.PIPE, 
                                        stderr=subprocess.PIPE, creationflags=creationflags)
                
                self.progress_var.set(100)
                self.log(f"\n✓ 合并成功!")
                self.log(f"输出文件: {output_file}")
                
                # 获取文件大小
                output_size = os.path.getsize(output_file) / (1024 * 1024)
                self.log(f"文件大小: {output_size:.2f} MB")
                
                self.status_var.set("合并完成!")
                
                # 显示完成消息
                self.root.after(0, lambda: messagebox.showinfo("完成", 
                    f"MP3合并成功!\n\n"
                    f"输出文件: {Path(output_file).name}\n"
                    f"文件大小: {output_size:.2f} MB"))
                
        except subprocess.CalledProcessError as e:
            self.log(f"\n✗ 合并失败!")
            error_msg = e.stderr.decode('utf-8', errors='ignore') if e.stderr else str(e)
            self.log(f"错误: {error_msg}")
            self.status_var.set("合并失败")
            self.root.after(0, lambda: messagebox.showerror("错误", f"合并失败!\n\n{error_msg[:200]}"))
            
        except Exception as e:
            self.log(f"\n✗ 发生错误: {str(e)}")
            self.status_var.set("发生错误")
            self.root.after(0, lambda: messagebox.showerror("错误", f"发生错误!\n\n{str(e)}"))
        
        finally:
            self.is_merging = False
            self.merge_btn.configure(state='normal')


def main():
    root = tk.Tk()
    app = MP3MergerGUI(root)
    root.mainloop()


if __name__ == '__main__':
    main()
