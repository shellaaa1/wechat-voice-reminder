# -*- coding: utf-8 -*-
"""
通知推送模块
支持Server酱、Telegram等多种推送方式
"""

import json
import logging
import threading
from typing import Optional, Dict, Any, List
from dataclasses import dataclass
from datetime import datetime
import urllib.request
import urllib.error


logger = logging.getLogger(__name__)


@dataclass
class NotifyConfig:
    """通知配置"""
    enabled: bool = True
    serverchan_key: str = ""
    telegram_token: str = ""
    telegram_chat_id: str = ""
    bark_url: str = ""  # Bark推送
    webhook_url: str = ""  # 自定义Webhook


class NotifyChannel:
    """通知渠道基类"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
    
    def send(self, title: str, content: str) -> bool:
        """发送通知"""
        raise NotImplementedError
    
    def is_configured(self) -> bool:
        """检查是否已配置"""
        raise NotImplementedError


class ServerChanNotifier(NotifyChannel):
    """Server酱推送"""
    
    API_URL = "https://sctapi.ftqq.com/{key}.send"
    
    def is_configured(self) -> bool:
        return bool(self.config.get('serverchan_key'))
    
    def send(self, title: str, content: str) -> bool:
        key = self.config.get('serverchan_key')
        if not key:
            return False
        
        url = self.API_URL.format(key=key)
        data = urllib.parse.urlencode({
            'title': title,
            'desp': content
        }).encode('utf-8')
        
        try:
            req = urllib.request.Request(url, data=data)
            with urllib.request.urlopen(req, timeout=10) as response:
                result = json.loads(response.read().decode('utf-8'))
                if result.get('code') == 0:
                    logger.info("Server酱推送成功")
                    return True
                else:
                    logger.error(f"Server酱推送失败: {result.get('message')}")
                    return False
        except Exception as e:
            logger.error(f"Server酱推送异常: {e}")
            return False


class TelegramNotifier(NotifyChannel):
    """Telegram推送"""
    
    API_URL = "https://api.telegram.org/bot{token}/sendMessage"
    
    def is_configured(self) -> bool:
        return bool(self.config.get('telegram_token') and self.config.get('telegram_chat_id'))
    
    def send(self, title: str, content: str) -> bool:
        token = self.config.get('telegram_token')
        chat_id = self.config.get('telegram_chat_id')
        
        if not token or not chat_id:
            return False
        
        url = self.API_URL.format(token=token)
        text = f"*{title}*\n\n{content}"
        
        data = urllib.parse.urlencode({
            'chat_id': chat_id,
            'text': text,
            'parse_mode': 'Markdown'
        }).encode('utf-8')
        
        try:
            req = urllib.request.Request(url, data=data)
            with urllib.request.urlopen(req, timeout=10) as response:
                result = json.loads(response.read().decode('utf-8'))
                if result.get('ok'):
                    logger.info("Telegram推送成功")
                    return True
                else:
                    logger.error(f"Telegram推送失败: {result.get('description')}")
                    return False
        except Exception as e:
            logger.error(f"Telegram推送异常: {e}")
            return False


class BarkNotifier(NotifyChannel):
    """Bark推送 (iOS)"""
    
    def is_configured(self) -> bool:
        return bool(self.config.get('bark_url'))
    
    def send(self, title: str, content: str) -> bool:
        bark_url = self.config.get('bark_url', '').rstrip('/')
        if not bark_url:
            return False
        
        # Bark URL格式: https://api.day.app/YOUR_KEY
        url = f"{bark_url}/{urllib.parse.quote(title)}/{urllib.parse.quote(content)}"
        
        try:
            req = urllib.request.Request(url)
            with urllib.request.urlopen(req, timeout=10) as response:
                result = json.loads(response.read().decode('utf-8'))
                if result.get('code') == 200:
                    logger.info("Bark推送成功")
                    return True
                else:
                    logger.error(f"Bark推送失败: {result.get('message')}")
                    return False
        except Exception as e:
            logger.error(f"Bark推送异常: {e}")
            return False


class WebhookNotifier(NotifyChannel):
    """自定义Webhook推送"""
    
    def is_configured(self) -> bool:
        return bool(self.config.get('webhook_url'))
    
    def send(self, title: str, content: str) -> bool:
        url = self.config.get('webhook_url')
        if not url:
            return False
        
        payload = json.dumps({
            'title': title,
            'content': content,
            'timestamp': datetime.now().isoformat()
        }).encode('utf-8')
        
        try:
            req = urllib.request.Request(
                url,
                data=payload,
                headers={'Content-Type': 'application/json'}
            )
            with urllib.request.urlopen(req, timeout=10) as response:
                if response.status == 200:
                    logger.info("Webhook推送成功")
                    return True
                else:
                    logger.error(f"Webhook推送失败: HTTP {response.status}")
                    return False
        except Exception as e:
            logger.error(f"Webhook推送异常: {e}")
            return False


import urllib.parse


class Notifier:
    """统一通知管理器"""
    
    def __init__(self, config: NotifyConfig = None):
        """
        初始化通知管理器
        
        Args:
            config: 通知配置
        """
        self.config = config or NotifyConfig()
        self._channels: List[NotifyChannel] = []
        self._init_channels()
    
    def _init_channels(self):
        """初始化所有通知渠道"""
        config_dict = {
            'serverchan_key': self.config.serverchan_key,
            'telegram_token': self.config.telegram_token,
            'telegram_chat_id': self.config.telegram_chat_id,
            'bark_url': self.config.bark_url,
            'webhook_url': self.config.webhook_url
        }
        
        self._channels = [
            ServerChanNotifier(config_dict),
            TelegramNotifier(config_dict),
            BarkNotifier(config_dict),
            WebhookNotifier(config_dict)
        ]
    
    def update_config(self, config: NotifyConfig):
        """更新配置"""
        self.config = config
        self._init_channels()
    
    def send(
        self,
        title: str,
        content: str,
        channels: List[str] = None
    ) -> Dict[str, bool]:
        """
        发送通知
        
        Args:
            title: 标题
            content: 内容
            channels: 指定渠道列表，默认发送到所有已配置的渠道
            
        Returns:
            各渠道发送结果
        """
        if not self.config.enabled:
            logger.debug("通知功能已禁用")
            return {}
        
        results = {}
        
        channel_map = {
            'serverchan': ServerChanNotifier,
            'telegram': TelegramNotifier,
            'bark': BarkNotifier,
            'webhook': WebhookNotifier
        }
        
        for channel in self._channels:
            # 如果指定了渠道列表，只发送到指定渠道
            if channels:
                channel_name = None
                for name, cls in channel_map.items():
                    if isinstance(channel, cls):
                        channel_name = name
                        break
                if channel_name not in channels:
                    continue
            
            if channel.is_configured():
                try:
                    success = channel.send(title, content)
                    results[channel.__class__.__name__] = success
                except Exception as e:
                    logger.error(f"发送通知失败 [{channel.__class__.__name__}]: {e}")
                    results[channel.__class__.__name__] = False
        
        return results
    
    def send_payment_notify(
        self,
        amount: float,
        payer: str,
        payment_type: str
    ) -> bool:
        """
        发送收款通知
        
        Args:
            amount: 金额
            payer: 付款人
            payment_type: 支付类型
            
        Returns:
            是否至少有一个渠道发送成功
        """
        title = f"微信收款提醒"
        content = f"""
**收款到账通知**

- 金额: ¥{amount:.2f}
- 付款人: {payer}
- 支付类型: {payment_type}
- 时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
"""
        
        results = self.send(title, content)
        return any(results.values())
    
    def send_target_notify(self, total: float, target: float) -> bool:
        """
        发送目标达成通知
        
        Args:
            total: 累计金额
            target: 目标金额
            
        Returns:
            是否发送成功
        """
        title = "收款目标达成！"
        content = f"""
**恭喜！今日收款目标已达成！**

- 目标金额: ¥{target:.2f}
- 实际金额: ¥{total:.2f}
- 完成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

继续加油！
"""
        results = self.send(title, content)
        return any(results.values())
    
    def send_daily_summary(
        self,
        total: float,
        count: int,
        max_amount: float
    ) -> bool:
        """
        发送每日汇总
        
        Args:
            total: 总金额
            count: 收款笔数
            max_amount: 最大单笔
            
        Returns:
            是否发送成功
        """
        title = "今日收款汇总"
        content = f"""
**{datetime.now().strftime('%Y-%m-%d')} 收款汇总**

- 收款总额: ¥{total:.2f}
- 收款笔数: {count}笔
- 最大单笔: ¥{max_amount:.2f}

祝生意兴隆！
"""
        results = self.send(title, content)
        return any(results.values())
    
    def test_notify(self) -> Dict[str, bool]:
        """测试通知"""
        return self.send(
            "微信收款提醒 - 测试通知",
            "这是一条测试通知，如果收到说明配置成功！"
        )
    
    def get_configured_channels(self) -> List[str]:
        """获取已配置的渠道列表"""
        configured = []
        channel_map = {
            'Server酱': ServerChanNotifier,
            'Telegram': TelegramNotifier,
            'Bark': BarkNotifier,
            'Webhook': WebhookNotifier
        }
        
        for name, cls in channel_map.items():
            for channel in self._channels:
                if isinstance(channel, cls) and channel.is_configured():
                    configured.append(name)
        
        return configured
