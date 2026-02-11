#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
音频转换工具：将SILK和AMR格式转换为MP3
支持批量转换和单文件转换
"""

import os
import sys
import subprocess
import argparse
from pathlib import Path
import tempfile
import struct


def detect_file_format(file_path):
    """检测文件的实际格式"""
    with open(file_path, 'rb') as f:
        header = f.read(100)  # 读更多字节以便更好地检测
    
    # 标准AMR格式
    if header.startswith(b'#!AMR\n') or header.startswith(b'#!AMR-WB\n'):
        return 'amr_standard'
    
    # SILK V3格式（标准）
    if header.startswith(b'#!SILK_V3'):
        return 'silk_standard'
    
    # 微信SILK格式 - 检查SILK_V3标记在前100字节内
    if b'#!SILK_V3' in header:
        return 'silk_wechat'
    
    # 微信SILK格式 (通常以 0x02 开头)
    if len(header) >= 10:
        if header[0] == 0x02 and b'SILK' in header[:30]:
            return 'silk_wechat'
        # 或者检查更简单的模式  
        if header[0:3] == b'\x02#!':
            return 'silk_wechat'
    
    # 尝试检测是否可能是加密或特殊编码的音频
    return 'unknown'


def convert_wechat_silk_to_standard(wechat_file, output_file):
    """将微信SILK格式转换为标准SILK V3格式"""
    try:
        with open(wechat_file, 'rb') as f:
            data = f.read()
        
        # 查找SILK_V3标记
        silk_marker = b'#!SILK_V3'
        marker_pos = data.find(silk_marker)
        
        if marker_pos >= 0:
            # 找到标记，从这里开始是标准SILK数据
            silk_data = data[marker_pos:]
            with open(output_file, 'wb') as f:
                f.write(silk_data)
            return True
        
        # 如果没找到SILK标记，可能是加密或特殊格式
        print(f"    警告: 文件中未找到SILK_V3标记")
        print(f"    文件头: {data[:20].hex()}")
        return False
    except Exception as e:
        print(f"  转换微信SILK格式时出错: {e}")
        return False


def remove_file_header(input_file, output_file, skip_bytes):
    """移除文件头的指定字节数"""
    try:
        with open(input_file, 'rb') as f:
            data = f.read()
        
        if len(data) <= skip_bytes:
            return False
        
        with open(output_file, 'wb') as f:
            f.write(data[skip_bytes:])
        
        return True
    except Exception as e:
        print(f"  移除文件头时出错: {e}")
        return False


def check_ffmpeg():
    """检查ffmpeg是否已安装"""
    try:
        subprocess.run(['ffmpeg', '-version'], 
                      stdout=subprocess.PIPE, 
                      stderr=subprocess.PIPE,
                      check=True)
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("错误: 未找到ffmpeg。请先安装ffmpeg。")
        print("下载地址: https://ffmpeg.org/download.html")
        return False


def decode_silk_to_pcm(silk_file, pcm_file):
    """
    将SILK文件解码为PCM格式
    使用pilk库（Python实现）或silk_v3_decoder工具
    """
    # 首先尝试使用pilk库（Python实现，更可靠）
    try:
        import pilk
        
        # pilk可以直接转为WAV，我们再从WAV提取PCM
        # 或者使用SilkDecoder
        with open(silk_file, 'rb') as f:
            silk_data = f.read()
        
        decoder = pilk.SilkDecoder()
        pcm_data = decoder.decode(silk_data)
        
        with open(pcm_file, 'wb') as f:
            f.write(pcm_data)
        
        return True
    except ImportError:
        print(f"  提示: 未安装pilk库，尝试使用silk_v3_decoder...")
    except Exception as e:
        print(f"  pilk解码失败: {e}，尝试其他方法...")
    
    # 尝试使用silk_v3_decoder命令行工具
    try:
        subprocess.run(['silk_v3_decoder', silk_file, pcm_file],
                      check=True,
                      stdout=subprocess.PIPE,
                      stderr=subprocess.PIPE)
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        print(f"  silk_v3_decoder未找到...")
    
    # 尝试使用ffmpeg直接转换（某些版本支持）
    try:
        subprocess.run(['ffmpeg', '-i', silk_file, '-f', 's16le', 
                      '-ar', '24000', '-ac', '1', pcm_file],
                      check=True,
                      stdout=subprocess.PIPE,
                      stderr=subprocess.PIPE)
        return True
    except subprocess.CalledProcessError:
        pass
    
    return False




def convert_amr_to_mp3(amr_file, mp3_file, bitrate='128k'):
    """将AMR文件转换为MP3"""
    with tempfile.TemporaryDirectory() as tmpdir:
        # 检测文件格式
        file_format = detect_file_format(amr_file)
        print(f"  检测到格式: {file_format}")
        
        amr_to_convert = amr_file
        
        # 如果不是标准AMR，尝试添加AMR头或进行其他处理
        if file_format != 'amr_standard':
            print(f"  警告: 文件可能不是标准AMR格式，尝试修复...")
            
            # 尝试添加AMR文件头
            fixed_amr = os.path.join(tmpdir, 'fixed.amr')
            try:
                with open(amr_file, 'rb') as f:
                    data = f.read()
                
                # 尝试添加AMR-NB头
                with open(fixed_amr, 'wb') as f:
                    f.write(b'#!AMR\n')
                    f.write(data)
                
                amr_to_convert = fixed_amr
                print(f"  尝试添加AMR文件头...")
            except Exception as e:
                print(f"  无法修复文件格式: {e}")
                # 继续使用原文件尝试
        
        try:
            cmd = [
                'ffmpeg',
                '-i', amr_to_convert,
                '-codec:a', 'libmp3lame',
                '-b:a', bitrate,
                '-y',  # 覆盖输出文件
                mp3_file
            ]
            
            result = subprocess.run(cmd,
                                  stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE,
                                  check=True)
            return True
        except subprocess.CalledProcessError as e:
            # 如果失败且还没尝试过修复，尝试其他方法
            if file_format == 'amr_standard':
                print(f"转换失败: {e.stderr.decode('utf-8', errors='ignore')}")
                return False
            
            # 尝试使用原始文件（如果之前使用了修复版本）
            if amr_to_convert != amr_file:
                print(f"  使用修复版本失败，尝试原始文件...")
                try:
                    cmd[2] = amr_file  # 替换输入文件
                    subprocess.run(cmd,
                                  stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE,
                                  check=True)
                    return True
                except subprocess.CalledProcessError:
                    pass
            
            print(f"转换失败: {e.stderr.decode('utf-8', errors='ignore')}")
            return False



def convert_silk_to_mp3(silk_file, mp3_file, bitrate='128k'):
    """将SILK文件转换为MP3"""
    with tempfile.TemporaryDirectory() as tmpdir:
        standard_silk = os.path.join(tmpdir, 'standard.silk')
        wav_file = os.path.join(tmpdir, 'temp.wav')
        
        # 检测文件格式
        file_format = detect_file_format(silk_file)
        print(f"  检测到格式: {file_format}")
        
        # 如果是微信SILK，先转换为标准SILK
        if file_format == 'silk_wechat':
            print(f"  转换微信SILK格式为标准格式...")
            if convert_wechat_silk_to_standard(silk_file, standard_silk):
                silk_to_decode = standard_silk
            else:
                print(f"  警告: 无法转换微信格式，尝试直接解码...")
                silk_to_decode = silk_file
        else:
            silk_to_decode = silk_file
        
        # 首先尝试使用pilk库直接转换为WAV
        use_pilk = False
        try:
            import pilk
            print(f"  使用pilk解码SILK...")
            
            # pilk.silk_to_wav 直接转换为WAV文件
            pilk.silk_to_wav(silk_to_decode, wav_file)
            use_pilk = True
            
        except ImportError:
            print(f"  提示: 未安装pilk库，尝试使用其他方法...")
        except Exception as e:
            print(f"  pilk解码失败: {e}，尝试其他方法...")
        
        # 如果pilk失败，尝试传统方法：SILK -> PCM -> WAV
        if not use_pilk:
            pcm_file = os.path.join(tmpdir, 'temp.pcm')
            
            # 步骤1: SILK -> PCM
            print(f"  解码SILK文件...")
            if not decode_silk_to_pcm(silk_to_decode, pcm_file):
                print(f"  错误: 无法解码SILK文件")
                return False
            
            # 步骤2: PCM -> WAV
            print(f"  转换为WAV...")
            try:
                cmd = [
                    'ffmpeg',
                    '-f', 's16le',
                    '-ar', '24000',
                    '-ac', '1',
                    '-i', pcm_file,
                    '-y',
                    wav_file
                ]
                subprocess.run(cmd,
                              check=True,
                              stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE)
            except subprocess.CalledProcessError as e:
                print(f"  错误: PCM转WAV失败")
                return False
        
        # WAV -> MP3
        print(f"  转换为MP3...")
        try:
            cmd = [
                'ffmpeg',
                '-i', wav_file,
                '-codec:a', 'libmp3lame',
                '-b:a', bitrate,
                '-y',
                mp3_file
            ]
            subprocess.run(cmd,
                          check=True,
                          stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE)
            return True
        except subprocess.CalledProcessError:
            print(f"  错误: WAV转MP3失败")
            return False




def convert_file(input_file, output_file=None, bitrate='128k'):
    """
    转换单个文件
    
    Args:
        input_file: 输入文件路径
        output_file: 输出文件路径（可选，默认为同名.mp3）
        bitrate: MP3比特率，默认128k
    """
    input_path = Path(input_file)
    
    if not input_path.exists():
        print(f"错误: 文件不存在: {input_file}")
        return False
    
    # 确定输出文件名
    if output_file is None:
        output_file = input_path.with_suffix('.mp3')
    else:
        output_file = Path(output_file)
    
    print(f"转换: {input_path.name} -> {output_file.name}")
    
    # 使用内容检测而不是扩展名来确定文件类型
    file_format = detect_file_format(str(input_path))
    
    # 根据检测到的格式选择转换方法
    if file_format == 'amr_standard':
        success = convert_amr_to_mp3(str(input_path), str(output_file), bitrate)
    elif file_format in ['silk_standard', 'silk_wechat']:
        success = convert_silk_to_mp3(str(input_path), str(output_file), bitrate)
    elif file_format == 'unknown':
        # 如果无法识别，根据扩展名尝试
        ext = input_path.suffix.lower()
        print(f"  无法自动识别格式，根据扩展名 {ext} 尝试...")
        
        # 显示文件头信息帮助诊断
        try:
            with open(str(input_path), 'rb') as f:
                header = f.read(20)
            print(f"  文件头(hex): {header.hex()}")
        except:
            pass
        
        if ext in ['.amr', '.amr-nb', '.amr-wb']:
            success = convert_amr_to_mp3(str(input_path), str(output_file), bitrate)
        elif ext in ['.silk', '.slk']:
            success = convert_silk_to_mp3(str(input_path), str(output_file), bitrate)
        else:
            print(f"  错误: 未识别的文件格式和扩展名")
            print(f"  ")
            print(f"  可能原因:")
            print(f"    - 文件可能已损坏")
            print(f"    - 文件可能使用了特殊加密")
            print(f"    - 文件可能不是SILK或AMR格式")
            print(f"  ")
            print(f"  建议:")
            print(f"    - 使用MediaInfo等工具检查文件")
            print(f"    - 确认文件来源和实际格式")
            print(f"    - 如果来自微信，尝试重新导出")
            success = False
    else:
        print(f"  错误: 不支持的格式")
        success = False
    
    if success:
        print(f"✓ 转换成功: {output_file}")
        return True
    else:
        print(f"✗ 转换失败: {input_file}")
        return False



def convert_directory(input_dir, output_dir=None, bitrate='128k', recursive=False):
    """
    批量转换目录中的文件
    
    Args:
        input_dir: 输入目录
        output_dir: 输出目录（可选，默认为输入目录）
        bitrate: MP3比特率
        recursive: 是否递归处理子目录
    """
    input_path = Path(input_dir)
    
    if not input_path.is_dir():
        print(f"错误: 不是有效的目录: {input_dir}")
        return
    
    if output_dir is None:
        output_path = input_path
    else:
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
    
    # 查找所有音频文件
    patterns = ['*.silk', '*.slk', '*.amr', '*.amr-nb', '*.amr-wb']
    files = []
    
    for pattern in patterns:
        if recursive:
            files.extend(input_path.rglob(pattern))
        else:
            files.extend(input_path.glob(pattern))
    
    if not files:
        print(f"未找到任何SILK或AMR文件在: {input_dir}")
        return
    
    print(f"找到 {len(files)} 个文件待转换\n")
    
    success_count = 0
    fail_count = 0
    
    for i, file in enumerate(files, 1):
        print(f"\n[{i}/{len(files)}]")
        
        # 保持相对目录结构
        rel_path = file.relative_to(input_path)
        output_file = output_path / rel_path.with_suffix('.mp3')
        output_file.parent.mkdir(parents=True, exist_ok=True)
        
        if convert_file(file, output_file, bitrate):
            success_count += 1
        else:
            fail_count += 1
    
    print(f"\n" + "="*50)
    print(f"转换完成!")
    print(f"成功: {success_count} 个文件")
    print(f"失败: {fail_count} 个文件")


def main():
    parser = argparse.ArgumentParser(
        description='将SILK和AMR音频文件转换为MP3格式',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
使用示例:
  转换单个文件:
    python audio_converter.py input.silk
    python audio_converter.py input.amr -o output.mp3
    
  批量转换目录:
    python audio_converter.py -d ./audio_folder
    python audio_converter.py -d ./input -o ./output -r
    
  指定比特率:
    python audio_converter.py input.silk -b 192k
        '''
    )
    
    parser.add_argument('input', nargs='?', 
                       help='输入文件路径')
    parser.add_argument('-o', '--output', 
                       help='输出文件/目录路径')
    parser.add_argument('-d', '--directory', 
                       help='批量处理目录')
    parser.add_argument('-r', '--recursive', 
                       action='store_true',
                       help='递归处理子目录')
    parser.add_argument('-b', '--bitrate', 
                       default='128k',
                       help='MP3比特率 (默认: 128k)')
    
    args = parser.parse_args()
    
    # 检查ffmpeg
    if not check_ffmpeg():
        return 1
    
    # 处理目录模式
    if args.directory:
        convert_directory(args.directory, args.output, args.bitrate, args.recursive)
    # 处理单文件模式
    elif args.input:
        if not convert_file(args.input, args.output, args.bitrate):
            return 1
    else:
        parser.print_help()
        return 1
    
    return 0


if __name__ == '__main__':
    sys.exit(main())
