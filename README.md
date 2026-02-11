# 🎵 WeChat Audio Tools / 微信音频工具

一套用于处理微信语音的音频工具，支持 SILK/AMR 格式转换为 MP3，以及 MP3 文件合并。

A set of audio tools for processing WeChat voice messages. Supports converting SILK/AMR format to MP3 and merging MP3 files.

## ✨ 功能特性 / Features

### 🔄 音频转换器 / Audio Converter
- 支持 SILK 格式转 MP3（微信 iOS 语音）
- 支持 AMR 格式转 MP3（微信 Android 语音）
- 图形界面（GUI）和命令行（CLI）两种使用方式
- 批量转换支持
- 可自定义 MP3 比特率

### 🔗 MP3 合并工具 / MP3 Merger
- 将多个 MP3 文件合并为一个
- 可调整文件顺序
- 可选添加静音间隔
- 图形界面操作，简单易用

## 📋 系统要求 / Requirements

- **Python 3.7+**
- **FFmpeg** (必需)

### 安装 FFmpeg / Install FFmpeg

#### Windows
1. 下载 FFmpeg: https://www.gyan.dev/ffmpeg/builds/
2. 解压到固定位置（如 `C:\ffmpeg`）
3. 将 `C:\ffmpeg\bin` 添加到系统 PATH 环境变量
4. 打开命令提示符，运行 `ffmpeg -version` 验证安装

#### macOS
```bash
brew install ffmpeg
```

#### Linux
```bash
# Ubuntu/Debian
sudo apt update && sudo apt install ffmpeg

# CentOS/RHEL
sudo yum install ffmpeg
```

## 🚀 快速开始 / Quick Start

### 安装依赖 / Install Dependencies

```bash
pip install -r requirements.txt
```

### 图形界面使用 / GUI Usage

```bash
# 音频转换器
python audio_converter_gui.py

# MP3合并工具
python mp3_merger_gui.py
```

### 命令行使用 / CLI Usage

```bash
# 转换单个文件
python audio_converter.py input.silk
python audio_converter.py input.amr -o output.mp3

# 批量转换目录
python audio_converter.py -d ./audio_folder

# 递归处理子目录
python audio_converter.py -d ./audio_folder -r

# 指定比特率
python audio_converter.py input.silk -b 192k
```

### 命令行参数 / CLI Options

| 参数 | 说明 |
|------|------|
| `input` | 输入文件路径 |
| `-o, --output` | 输出文件/目录路径 |
| `-d, --directory` | 批量处理目录模式 |
| `-r, --recursive` | 递归处理子目录 |
| `-b, --bitrate` | MP3 比特率（默认 128k） |

## 📦 支持的格式 / Supported Formats

| 格式 | 扩展名 | 说明 |
|------|--------|------|
| SILK | `.silk`, `.slk` | 微信 iOS 语音格式 |
| AMR | `.amr` | 微信 Android 语音格式 |
| MP3 | `.mp3` | 输出格式 |

## 🔧 打包为可执行文件 / Build Executable

使用 PyInstaller 打包为独立可执行文件：

```bash
# 安装 PyInstaller
pip install pyinstaller

# 打包音频转换器
pyinstaller 音频转换器.spec

# 打包 MP3 合并工具
pyinstaller MP3合并工具.spec
```

打包后的 exe 文件位于 `dist/` 目录。

## 📁 项目结构 / Project Structure

```
weichat/
├── audio_converter.py      # 命令行音频转换工具
├── audio_converter_gui.py  # GUI 音频转换工具
├── mp3_merger_gui.py       # GUI MP3 合并工具
├── 音频转换器.spec          # PyInstaller 配置
├── MP3合并工具.spec         # PyInstaller 配置
├── requirements.txt        # Python 依赖
├── README.md               # 项目说明
├── README_audio_converter.md  # 命令行工具详细说明
├── 使用说明.md              # GUI 工具使用说明（中文）
└── LICENSE                 # 开源协议
```

## ❓ 常见问题 / FAQ

### Q: 提示"未找到 FFmpeg"？
确保 FFmpeg 已正确安装并添加到系统 PATH。运行 `ffmpeg -version` 测试。

### Q: SILK 文件转换失败？
可选安装 pilk 库以获得更好的 SILK 支持：
```bash
pip install pilk
```

### Q: 转换后的 MP3 没有声音？
- 检查原始文件是否有效
- 尝试不同的比特率参数
- 使用专业音频播放器测试

## 📄 许可证 / License

MIT License - 详见 [LICENSE](LICENSE) 文件

## 🤝 贡献 / Contributing

欢迎提交 Issue 和 Pull Request！

1. Fork 本仓库
2. 创建功能分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 提交 Pull Request
