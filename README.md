# 微信语音收款提醒

一个轻量级的微信收款语音播报工具，支持收款提醒、统计分析、远程推送等功能。

## 功能特性

- **收款监控** - 自动监控微信收款消息
- **语音播报** - 收款到账自动语音提醒
- **统计分析** - 日/周/月收款统计
- **远程推送** - Server酱、Telegram通知
- **系统托盘** - 后台运行，托盘操作

## 系统要求

- Windows 10/11
- Python 3.8+ (开发环境)
- 微信PC客户端

## 安装使用

### 方式一：直接运行exe (推荐)

1. 下载 `WeChatVoiceReminder.exe`
2. 双击运行
3. 微信收到收款消息后自动播报

### 方式二：从源码运行

```bash
# 1. 克隆项目
git clone <repository-url>
cd wechat-voice-reminder

# 2. 安装依赖
pip install -r requirements.txt

# 3. 运行
python main.py
```

### 方式三：打包exe

```bash
# 安装打包工具
pip install pyinstaller

# 打包
pyinstaller build.spec

# 生成的exe在dist目录
```

## 使用方法

### 基本使用

1. 启动程序，系统托盘出现绿色图标
2. 打开微信PC客户端
3. 收到收款消息时自动语音播报

### 监控模式

程序支持两种监控模式：

1. **窗口监控** (推荐)
   - 自动监控微信窗口消息
   - 需要微信窗口可见
   - 自动识别收款消息

2. **剪贴板监控** (备用)
   - 监控剪贴板内容
   - 需要手动复制收款消息
   - 当窗口监控不可用时自动切换

### 设置配置

右键托盘图标 -> 设置：

- **语音设置**：音量、语速、语音选择
- **监控设置**：监控间隔、开机自启
- **通知推送**：Server酱、Telegram配置
- **统计设置**：每日收款目标

### 推送配置

#### Server酱

1. 访问 [Server酱](https://sct.ftqq.com/) 注册
2. 获取 SendKey
3. 在设置中填入 SendKey

#### Telegram

1. 创建Bot获取Token
2. 获取Chat ID
3. 在设置中填入Token和Chat ID

## 项目结构

```
wechat-voice-reminder/
├── main.py              # 主程序入口
├── config.py            # 配置管理
├── requirements.txt     # 依赖列表
├── build.spec           # 打包配置
├── core/                # 核心模块
│   ├── monitor.py       # 微信监控
│   ├── voice.py         # 语音播报
│   ├── database.py      # 数据存储
│   └── notify.py        # 通知推送
├── ui/                  # 界面模块
│   ├── tray.py          # 系统托盘
│   └── settings.py      # 设置界面
└── assets/              # 资源文件
```

## 注意事项

1. 需要保持微信PC客户端运行
2. 首次运行可能需要允许防火墙权限
3. 语音播报依赖Windows TTS引擎
4. 数据存储在 `%APPDATA%/WechatVoiceReminder/`

## 常见问题

**Q: 无法监控到收款消息？**
- 确保微信窗口没有被最小化
- 检查是否使用了剪贴板监控模式
- 查看日志文件 `wechat_reminder.log`

**Q: 语音播报不工作？**
- 检查系统音量设置
- 确认安装了中文TTS语音包
- Windows设置 -> 时间和语言 -> 语音 -> 管理语音

**Q: 如何开机自启？**
- 右键托盘图标 -> 设置 -> 监控设置 -> 开机自动启动
- 或手动添加exe到启动文件夹

## 开发说明

### 运行测试

```bash
# 测试语音
python main.py --test-voice

# 调试模式
python main.py --log-level DEBUG
```

### 命令行参数

```
--headless     无界面模式运行
--log-level    日志级别 (DEBUG/INFO/WARNING/ERROR)
--test-voice   测试语音并退出
```

## 许可证

MIT License

## 免责声明

本工具仅供个人学习和研究使用，请勿用于任何商业或非法用途。使用本工具所产生的一切后果由使用者自行承担。
