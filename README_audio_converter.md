# 音频转换工具使用说明

这个Python脚本可以将SILK和AMR格式的音频文件转换为MP3格式。

## 依赖要求

### 1. FFmpeg（必需）
下载并安装FFmpeg:
- Windows: https://ffmpeg.org/download.html#build-windows
- 下载后需要将ffmpeg.exe所在目录添加到系统PATH环境变量

### 2. SILK解码器（可选，用于SILK文件）
对于SILK文件，如果ffmpeg无法直接处理，需要额外安装silk_v3_decoder:
- GitHub: https://github.com/kn007/silk-v3-decoder
- 或使用: https://github.com/foyoux/pilk (Python实现)

如果只转换AMR文件，只需要FFmpeg即可。

## 使用方法

### 基本用法

**转换单个文件:**
```bash
python audio_converter.py input.silk
python audio_converter.py input.amr
python audio_converter.py input.silk -o output.mp3
```

**批量转换目录中的所有文件:**
```bash
python audio_converter.py -d ./audio_folder
```

**批量转换并指定输出目录:**
```bash
python audio_converter.py -d ./input_folder -o ./output_folder
```

**递归处理子目录:**
```bash
python audio_converter.py -d ./audio_folder -r
```

**指定MP3比特率:**
```bash
python audio_converter.py input.silk -b 192k
python audio_converter.py -d ./folder -b 256k
```

### 命令行参数

- `input`: 输入文件路径
- `-o, --output`: 输出文件/目录路径
- `-d, --directory`: 批量处理目录模式
- `-r, --recursive`: 递归处理子目录
- `-b, --bitrate`: MP3比特率（默认128k）

## 支持的格式

- **.silk, .slk**: SILK音频格式（微信、Telegram语音）
- **.amr, .amr-nb, .amr-wb**: AMR音频格式

## 示例场景

### 场景1: 转换微信导出的语音
```bash
# 假设微信语音在 wechat_audio 目录
python audio_converter.py -d ./wechat_audio -o ./mp3_output
```

### 场景2: 转换单个AMR文件
```bash
python audio_converter.py voice_001.amr -o converted.mp3
```

### 场景3: 高质量转换
```bash
python audio_converter.py input.silk -b 320k -o high_quality.mp3
```

## 故障排除

### 问题1: "未找到ffmpeg"
**解决方案:**
1. 确保已安装FFmpeg
2. 将FFmpeg添加到系统PATH环境变量
3. 或者将ffmpeg.exe复制到脚本所在目录

### 问题2: SILK文件转换失败
**解决方案:**
1. 安装silk_v3_decoder工具
2. 确保silk_v3_decoder在系统PATH中
3. 或使用Python的pilk库: `pip install pilk`

### 问题3: 输出文件无声音
**解决方案:**
- 检查原始文件是否有效
- 尝试不同的比特率参数
- 使用专业音频播放器测试

## 高级使用

如果需要在代码中调用:

```python
from audio_converter import convert_file, convert_directory

# 转换单个文件
convert_file('input.silk', 'output.mp3', bitrate='192k')

# 批量转换
convert_directory('./audio_folder', './output_folder', bitrate='128k', recursive=True)
```

## 许可证

MIT License
