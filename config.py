# -*- coding: utf-8 -*-
"""
配置管理模块
管理应用程序的所有配置项
"""

import json
import os
from pathlib import Path
from typing import Any, Dict
from dataclasses import dataclass, asdict
from datetime import datetime


@dataclass
class AppConfig:
    """应用配置数据类"""
    # 语音设置
    voice_enabled: bool = True
    voice_volume: float = 1.0  # 0.0 - 1.0
    voice_rate: int = 200  # 语速
    voice_id: int = 0  # 语音引擎ID
    
    # 监控设置
    monitor_interval: float = 0.5  # 监控间隔(秒)
    auto_start: bool = True  # 开机自启
    min_to_tray: bool = True  # 最小化到托盘
    
    # 通知设置
    notification_enabled: bool = True
    serverchan_key: str = ""  # Server酱推送key
    telegram_token: str = ""  # Telegram bot token
    telegram_chat_id: str = ""  # Telegram chat id
    
    # 统计设置
    daily_target: float = 0.0  # 每日目标金额
    target_notify: bool = True  # 达成目标通知
    
    # 界面设置
    theme: str = "light"  # light/dark
    language: str = "zh_CN"


class ConfigManager:
    """配置管理器"""
    
    DEFAULT_CONFIG = AppConfig()
    
    def __init__(self, config_dir: str = None):
        """
        初始化配置管理器
        
        Args:
            config_dir: 配置文件目录，默认为用户数据目录
        """
        if config_dir is None:
            config_dir = self._get_config_dir()
        
        self.config_dir = Path(config_dir)
        self.config_file = self.config_dir / "config.json"
        self.config: AppConfig = None
        
        self._ensure_config_dir()
        self.load()
    
    def _get_config_dir(self) -> str:
        """获取配置目录路径"""
        # Windows: %APPDATA%/WechatVoiceReminder
        # 其他平台: ~/.wechat-voice-reminder
        if os.name == 'nt':
            base = os.environ.get('APPDATA', os.path.expanduser('~'))
            return os.path.join(base, 'WechatVoiceReminder')
        else:
            return os.path.join(os.path.expanduser('~'), '.wechat-voice-reminder')
    
    def _ensure_config_dir(self):
        """确保配置目录存在"""
        self.config_dir.mkdir(parents=True, exist_ok=True)
    
    def load(self) -> AppConfig:
        """
        从文件加载配置
        
        Returns:
            AppConfig: 配置对象
        """
        if self.config_file.exists():
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                self.config = AppConfig(**data)
            except (json.JSONDecodeError, TypeError) as e:
                print(f"配置文件损坏，使用默认配置: {e}")
                self.config = AppConfig()
                self.save()
        else:
            self.config = AppConfig()
            self.save()
        
        return self.config
    
    def save(self):
        """保存配置到文件"""
        with open(self.config_file, 'w', encoding='utf-8') as f:
            json.dump(asdict(self.config), f, indent=2, ensure_ascii=False)
    
    def get(self, key: str, default: Any = None) -> Any:
        """
        获取配置项
        
        Args:
            key: 配置项名称
            default: 默认值
            
        Returns:
            配置值
        """
        if hasattr(self.config, key):
            return getattr(self.config, key)
        return default
    
    def set(self, key: str, value: Any):
        """
        设置配置项
        
        Args:
            key: 配置项名称
            value: 配置值
        """
        if hasattr(self.config, key):
            setattr(self.config, key, value)
            self.save()
    
    def update(self, updates: Dict[str, Any]):
        """
        批量更新配置
        
        Args:
            updates: 配置更新字典
        """
        for key, value in updates.items():
            if hasattr(self.config, key):
                setattr(self.config, key, value)
        self.save()
    
    def reset(self):
        """重置为默认配置"""
        self.config = AppConfig()
        self.save()


# 全局配置实例
_config_instance = None


def get_config() -> ConfigManager:
    """获取全局配置管理器实例"""
    global _config_instance
    if _config_instance is None:
        _config_instance = ConfigManager()
    return _config_instance
