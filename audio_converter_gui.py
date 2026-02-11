#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
音频转换工具 - 图形界面版
将SILK和AMR格式转换为MP3
支持拖放文件，批量转换
"""

import os
import sys
import subprocess
import tempfile
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
from pathlib import Path


class AudioConverterGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("音频转换器 - SILK/AMR 转 MP3")
        self.root.geometry("700x550")
        self.root.resizable(True, True)
        
        # 设置图标（如果有的话）
        try:
            self.root.iconbitmap("icon.ico")
        except:
            pass
        
        self.files_to_convert = []
        self.is_converting = False
        
        self.setup_ui()
        self.check_ffmpeg()
    
    def setup_ui(self):
        """设置用户界面"""
        # 主框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 标题
        title_label = ttk.Label(main_frame, text="🎵 音频转换器", font=("微软雅黑", 16, "bold"))
        title_label.pack(pady=(0, 5))
        
        subtitle_label = ttk.Label(main_frame, text="支持 SILK、AMR 格式转换为 MP3", font=("微软雅黑", 10))
        subtitle_label.pack(pady=(0, 10))
        
        # 文件列表框架
        list_frame = ttk.LabelFrame(main_frame, text="待转换文件", padding="5")
        list_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        # 文件列表
        self.file_listbox = tk.Listbox(list_frame, selectmode=tk.EXTENDED, font=("Consolas", 10))
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.file_listbox.yview)
        self.file_listbox.configure(yscrollcommand=scrollbar.set)
        
        self.file_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 按钮框架
        btn_frame = ttk.Frame(main_frame)
        btn_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Button(btn_frame, text="📁 添加文件", command=self.add_files, width=15).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(btn_frame, text="📂 添加文件夹", command=self.add_folder, width=15).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(btn_frame, text="🗑️ 移除选中", command=self.remove_selected, width=15).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(btn_frame, text="🧹 清空列表", command=self.clear_list, width=15).pack(side=tk.LEFT)
        
        # 设置框架
        settings_frame = ttk.LabelFrame(main_frame, text="设置", padding="5")
        settings_frame.pack(fill=tk.X, pady=(0, 10))
        
        # 输出目录
        output_frame = ttk.Frame(settings_frame)
        output_frame.pack(fill=tk.X, pady=(0, 5))
        
        ttk.Label(output_frame, text="输出目录:").pack(side=tk.LEFT)
        self.output_var = tk.StringVar(value="与源文件相同目录")
        self.output_entry = ttk.Entry(output_frame, textvariable=self.output_var, state='readonly', width=50)
        self.output_entry.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        ttk.Button(output_frame, text="选择", command=self.select_output_dir, width=8).pack(side=tk.LEFT)
        ttk.Button(output_frame, text="重置", command=self.reset_output_dir, width=8).pack(side=tk.LEFT, padx=(5, 0))
        
        # 比特率
        bitrate_frame = ttk.Frame(settings_frame)
        bitrate_frame.pack(fill=tk.X)
        
        ttk.Label(bitrate_frame, text="MP3比特率:").pack(side=tk.LEFT)
        self.bitrate_var = tk.StringVar(value="128k")
        bitrate_combo = ttk.Combobox(bitrate_frame, textvariable=self.bitrate_var, 
                                     values=["64k", "96k", "128k", "192k", "256k", "320k"],
                                     state='readonly', width=10)
        bitrate_combo.pack(side=tk.LEFT, padx=5)
        
        # 转换按钮
        self.convert_btn = ttk.Button(main_frame, text="🚀 开始转换", command=self.start_conversion, 
                                      style='Accent.TButton')
        self.convert_btn.pack(pady=(0, 10))
        
        # 进度条
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(main_frame, variable=self.progress_var, maximum=100)
        self.progress_bar.pack(fill=tk.X, pady=(0, 5))
        
        self.status_var = tk.StringVar(value="就绪")
        status_label = ttk.Label(main_frame, textvariable=self.status_var, font=("微软雅黑", 9))
        status_label.pack()
        
        # 日志框架
        log_frame = ttk.LabelFrame(main_frame, text="转换日志", padding="5")
        log_frame.pack(fill=tk.BOTH, expand=True, pady=(10, 0))
        
        self.log_text = scrolledtext.ScrolledText(log_frame, height=8, font=("Consolas", 9))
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
            self.log("下载地址: https://ffmpeg.org/download.html")
            messagebox.showwarning("警告", 
                "未找到 FFmpeg!\n\n"
                "请下载 FFmpeg 并将其添加到系统环境变量中。\n\n"
                "下载地址: https://ffmpeg.org/download.html")
            return False
    
    def add_files(self):
        """添加文件"""
        files = filedialog.askopenfilenames(
            title="选择音频文件",
            filetypes=[
                ("支持的音频文件", "*.silk;*.slk;*.amr"),
                ("SILK文件", "*.silk;*.slk"),
                ("AMR文件", "*.amr"),
                ("所有文件", "*.*")
            ]
        )
        
        for f in files:
            if f not in self.files_to_convert:
                self.files_to_convert.append(f)
                self.file_listbox.insert(tk.END, f)
        
        self.update_status()
    
    def add_folder(self):
        """添加文件夹中的所有音频文件"""
        folder = filedialog.askdirectory(title="选择文件夹")
        if folder:
            folder_path = Path(folder)
            patterns = ['*.silk', '*.slk', '*.amr', '*.SILK', '*.SLK', '*.AMR']
            
            added = 0
            for pattern in patterns:
                for f in folder_path.rglob(pattern):
                    file_str = str(f)
                    if file_str not in self.files_to_convert:
                        self.files_to_convert.append(file_str)
                        self.file_listbox.insert(tk.END, file_str)
                        added += 1
            
            self.log(f"从文件夹添加了 {added} 个文件")
            self.update_status()
    
    def remove_selected(self):
        """移除选中的文件"""
        selected = list(self.file_listbox.curselection())
        selected.reverse()  # 从后往前删除
        
        for i in selected:
            self.files_to_convert.pop(i)
            self.file_listbox.delete(i)
        
        self.update_status()
    
    def clear_list(self):
        """清空文件列表"""
        self.files_to_convert.clear()
        self.file_listbox.delete(0, tk.END)
        self.update_status()
    
    def select_output_dir(self):
        """选择输出目录"""
        folder = filedialog.askdirectory(title="选择输出目录")
        if folder:
            self.output_var.set(folder)
    
    def reset_output_dir(self):
        """重置输出目录"""
        self.output_var.set("与源文件相同目录")
    
    def update_status(self):
        """更新状态"""
        count = len(self.files_to_convert)
        self.status_var.set(f"已添加 {count} 个文件")
    
    def start_conversion(self):
        """开始转换"""
        if self.is_converting:
            return
        
        if not self.files_to_convert:
            messagebox.showinfo("提示", "请先添加要转换的文件!")
            return
        
        self.is_converting = True
        self.convert_btn.configure(state='disabled')
        
        # 在新线程中执行转换
        thread = threading.Thread(target=self.do_conversion)
        thread.daemon = True
        thread.start()
    
    def do_conversion(self):
        """执行转换"""
        total = len(self.files_to_convert)
        success = 0
        failed = 0
        
        self.log(f"\n{'='*50}")
        self.log(f"开始转换 {total} 个文件...")
        self.log(f"{'='*50}\n")
        
        output_dir = self.output_var.get()
        if output_dir == "与源文件相同目录":
            output_dir = None
        
        bitrate = self.bitrate_var.get()
        
        for i, input_file in enumerate(self.files_to_convert):
            progress = (i / total) * 100
            self.progress_var.set(progress)
            self.status_var.set(f"转换中 ({i+1}/{total}): {Path(input_file).name}")
            
            self.log(f"[{i+1}/{total}] 转换: {Path(input_file).name}")
            
            try:
                result = self.convert_file(input_file, output_dir, bitrate)
                if result:
                    success += 1
                    self.log(f"  ✓ 成功")
                else:
                    failed += 1
                    self.log(f"  ✗ 失败")
            except Exception as e:
                failed += 1
                self.log(f"  ✗ 错误: {str(e)}")
        
        self.progress_var.set(100)
        self.log(f"\n{'='*50}")
        self.log(f"转换完成! 成功: {success}, 失败: {failed}")
        self.log(f"{'='*50}\n")
        
        self.status_var.set(f"完成! 成功: {success}, 失败: {failed}")
        self.is_converting = False
        self.convert_btn.configure(state='normal')
        
        # 显示完成消息
        self.root.after(0, lambda: messagebox.showinfo("完成", 
            f"转换完成!\n\n成功: {success} 个\n失败: {failed} 个"))
    
    def detect_file_format(self, file_path):
        """检测文件格式"""
        try:
            with open(file_path, 'rb') as f:
                header = f.read(100)
            
            if header.startswith(b'#!AMR\n') or header.startswith(b'#!AMR-WB\n'):
                return 'amr_standard'
            
            if header.startswith(b'#!SILK_V3'):
                return 'silk_standard'
            
            if b'#!SILK_V3' in header:
                return 'silk_wechat'
            
            if len(header) >= 10:
                if header[0] == 0x02 and b'SILK' in header[:30]:
                    return 'silk_wechat'
                if header[0:3] == b'\x02#!':
                    return 'silk_wechat'
            
            return 'unknown'
        except:
            return 'unknown'
    
    def convert_wechat_silk_to_standard(self, wechat_file, output_file):
        """将微信SILK转换为标准SILK"""
        try:
            with open(wechat_file, 'rb') as f:
                data = f.read()
            
            silk_marker = b'#!SILK_V3'
            marker_pos = data.find(silk_marker)
            
            if marker_pos >= 0:
                silk_data = data[marker_pos:]
                with open(output_file, 'wb') as f:
                    f.write(silk_data)
                return True
            return False
        except:
            return False
    
    def convert_file(self, input_file, output_dir, bitrate):
        """转换单个文件"""
        input_path = Path(input_file)
        
        if output_dir:
            output_file = Path(output_dir) / input_path.with_suffix('.mp3').name
        else:
            output_file = input_path.with_suffix('.mp3')
        
        file_format = self.detect_file_format(input_file)
        self.log(f"  检测格式: {file_format}")
        
        creationflags = subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0
        
        with tempfile.TemporaryDirectory() as tmpdir:
            if file_format in ['silk_standard', 'silk_wechat']:
                # SILK -> WAV -> MP3
                wav_file = os.path.join(tmpdir, 'temp.wav')
                silk_file = input_file
                
                if file_format == 'silk_wechat':
                    standard_silk = os.path.join(tmpdir, 'standard.silk')
                    if self.convert_wechat_silk_to_standard(input_file, standard_silk):
                        silk_file = standard_silk
                
                # 使用pilk转换
                try:
                    import pilk
                    pilk.silk_to_wav(silk_file, wav_file)
                except ImportError:
                    self.log("  未安装pilk库，请运行: pip install pilk")
                    return False
                except Exception as e:
                    self.log(f"  pilk解码失败: {e}")
                    return False
                
                # WAV -> MP3
                try:
                    cmd = ['ffmpeg', '-i', wav_file, '-codec:a', 'libmp3lame',
                           '-b:a', bitrate, '-y', str(output_file)]
                    subprocess.run(cmd, check=True, stdout=subprocess.PIPE, 
                                   stderr=subprocess.PIPE, creationflags=creationflags)
                    return True
                except subprocess.CalledProcessError:
                    return False
                    
            elif file_format == 'amr_standard':
                # AMR -> MP3
                try:
                    cmd = ['ffmpeg', '-i', input_file, '-codec:a', 'libmp3lame',
                           '-b:a', bitrate, '-y', str(output_file)]
                    subprocess.run(cmd, check=True, stdout=subprocess.PIPE, 
                                   stderr=subprocess.PIPE, creationflags=creationflags)
                    return True
                except subprocess.CalledProcessError:
                    return False
            else:
                # 尝试根据扩展名处理
                ext = input_path.suffix.lower()
                if ext in ['.amr']:
                    # 尝试添加AMR头
                    fixed_amr = os.path.join(tmpdir, 'fixed.amr')
                    try:
                        with open(input_file, 'rb') as f:
                            data = f.read()
                        with open(fixed_amr, 'wb') as f:
                            f.write(b'#!AMR\n')
                            f.write(data)
                        
                        cmd = ['ffmpeg', '-i', fixed_amr, '-codec:a', 'libmp3lame',
                               '-b:a', bitrate, '-y', str(output_file)]
                        subprocess.run(cmd, check=True, stdout=subprocess.PIPE, 
                                       stderr=subprocess.PIPE, creationflags=creationflags)
                        return True
                    except:
                        pass
                
                elif ext in ['.silk', '.slk']:
                    # 尝试用pilk
                    wav_file = os.path.join(tmpdir, 'temp.wav')
                    try:
                        import pilk
                        pilk.silk_to_wav(input_file, wav_file)
                        cmd = ['ffmpeg', '-i', wav_file, '-codec:a', 'libmp3lame',
                               '-b:a', bitrate, '-y', str(output_file)]
                        subprocess.run(cmd, check=True, stdout=subprocess.PIPE, 
                                       stderr=subprocess.PIPE, creationflags=creationflags)
                        return True
                    except:
                        pass
                
                return False


def main():
    root = tk.Tk()
    app = AudioConverterGUI(root)
    root.mainloop()


if __name__ == '__main__':
    main()
