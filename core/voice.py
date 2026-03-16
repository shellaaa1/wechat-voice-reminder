# -*- coding: utf-8 -*-
"""
语音播报模块
使用TTS引擎进行收款语音播报
"""

import threading
import logging
from typing import Optional, List
from dataclasses import dataclass
from datetime import datetime
import random

try:
    import pyttsx3
    PYTTSX3_AVAILABLE = True
except ImportError:
    PYTTSX3_AVAILABLE = False

try:
    import winsound
    WINSOUND_AVAILABLE = True
except ImportError:
    WINSOUND_AVAILABLE = False


logger = logging.getLogger(__name__)


@dataclass
class VoiceSettings:
    """语音设置"""
    enabled: bool = True
    volume: float = 1.0  # 0.0 - 1.0
    rate: int = 200  # 语速 (100-300)
    voice_id: int = 0  # 语音ID


class VoiceEngine:
    """语音播报引擎"""
    
    # 收款播报模板
    TEMPLATES = [
        "收到{amount}元，来自{payer}",
        "{payer}付款{amount}元",
        "收款成功，{amount}元",
        "微信收款{amount}元",
    ]
    
    # 大额收款播报模板
    LARGE_AMOUNT_TEMPLATES = [
        "恭喜！收到{amount}元！来自{payer}！",
        "大额收款！{amount}元！{payer}付款！",
    ]
    
    # 目标达成播报
    TARGET_TEMPLATES = [
        "恭喜！今日收款目标已达成！累计{total}元！",
        "太棒了！今日目标已完成！共收款{total}元！",
    ]
    
    def __init__(self, settings: VoiceSettings = None):
        """
        初始化语音引擎
        
        Args:
            settings: 语音设置
        """
        self.settings = settings or VoiceSettings()
        self._engine = None
        self._voices: List = []
        self._lock = threading.Lock()
        self._speaking = False
        self._queue: List[str] = []
        self._worker_thread: Optional[threading.Thread] = None
        
        self._init_engine()
    
    def _init_engine(self):
        """初始化TTS引擎"""
        if not PYTTSX3_AVAILABLE:
            logger.warning("pyttsx3未安装，语音功能不可用")
            return
        
        try:
            self._engine = pyttsx3.init()
            self._voices = self._engine.getProperty('voices')
            
            # 设置默认属性
            self._engine.setProperty('volume', self.settings.volume)
            self._engine.setProperty('rate', self.settings.rate)
            
            # 设置中文语音
            self._set_chinese_voice()
            
            logger.info(f"语音引擎初始化成功，可用语音数: {len(self._voices)}")
            
        except Exception as e:
            logger.error(f"语音引擎初始化失败: {e}")
            self._engine = None
    
    def _set_chinese_voice(self):
        """设置中文语音"""
        if not self._engine or not self._voices:
            return
        
        # 查找中文语音
        for i, voice in enumerate(self._voices):
            voice_name = voice.name.lower()
            voice_id = voice.id.lower()
            
            # 检查是否是中文语音
            if any(keyword in voice_name or keyword in voice_id 
                   for keyword in ['chinese', '中文', 'zh', 'huihui', 'kangkang']):
                self._engine.setProperty('voice', voice.id)
                self.settings.voice_id = i
                logger.info(f"已选择中文语音: {voice.name}")
                return
        
        # 如果没有中文语音，使用默认语音
        if self._voices:
            self._engine.setProperty('voice', self._voices[0].id)
            logger.info("未找到中文语音，使用默认语音")
    
    def get_available_voices(self) -> List[dict]:
        """
        获取可用语音列表
        
        Returns:
            语音信息列表
        """
        voices = []
        for i, voice in enumerate(self._voices):
            voices.append({
                'id': i,
                'name': voice.name,
                'id_str': voice.id,
                'languages': getattr(voice, 'languages', [])
            })
        return voices
    
    def set_voice(self, voice_id: int):
        """
        设置语音
        
        Args:
            voice_id: 语音ID
        """
        if self._engine and 0 <= voice_id < len(self._voices):
            self._engine.setProperty('voice', self._voices[voice_id].id)
            self.settings.voice_id = voice_id
    
    def set_volume(self, volume: float):
        """
        设置音量
        
        Args:
            volume: 音量 (0.0 - 1.0)
        """
        self.settings.volume = max(0.0, min(1.0, volume))
        if self._engine:
            self._engine.setProperty('volume', self.settings.volume)
    
    def set_rate(self, rate: int):
        """
        设置语速
        
        Args:
            rate: 语速 (100-300)
        """
        self.settings.rate = max(100, min(300, rate))
        if self._engine:
            self._engine.setProperty('rate', self.settings.rate)
    
    def speak(self, text: str, blocking: bool = False):
        """
        播报文本
        
        Args:
            text: 要播报的文本
            blocking: 是否阻塞等待播报完成
        """
        if not self.settings.enabled:
            logger.debug("语音已禁用")
            return
        
        if not self._engine:
            logger.warning("语音引擎不可用")
            return
        
        def _speak():
            with self._lock:
                try:
                    self._speaking = True
                    self._engine.say(text)
                    self._engine.runAndWait()
                except Exception as e:
                    logger.error(f"语音播报失败: {e}")
                finally:
                    self._speaking = False
        
        if blocking:
            _speak()
        else:
            thread = threading.Thread(target=_speak, daemon=True)
            thread.start()
    
    def announce_payment(self, amount: float, payer: str = "微信用户"):
        """
        播报收款信息
        
        Args:
            amount: 收款金额
            payer: 付款人
        """
        # 选择播报模板
        if amount >= 100:
            template = random.choice(self.LARGE_AMOUNT_TEMPLATES)
        else:
            template = random.choice(self.TEMPLATES)
        
        text = template.format(
            amount=self._format_amount(amount),
            payer=payer
        )
        
        self.speak(text)
        logger.info(f"播报收款: {text}")
    
    def announce_target_achieved(self, total: float):
        """
        播报目标达成
        
        Args:
            total: 累计金额
        """
        template = random.choice(self.TARGET_TEMPLATES)
        text = template.format(total=self._format_amount(total))
        self.speak(text)
        logger.info(f"播报目标达成: {text}")
    
    def _format_amount(self, amount: float) -> str:
        """
        格式化金额为中文播报格式
        
        Args:
            amount: 金额
            
        Returns:
            格式化后的金额字符串
        """
        if amount == int(amount):
            return f"{int(amount)}"
        
        # 保留两位小数
        return f"{amount:.2f}".rstrip('0').rstrip('.')
    
    def play_sound(self, sound_file: str = None):
        """
        播放提示音
        
        Args:
            sound_file: 声音文件路径，默认播放系统提示音
        """
        if WINSOUND_AVAILABLE:
            try:
                if sound_file:
                    winsound.PlaySound(sound_file, winsound.SND_FILENAME)
                else:
                    # 播放系统默认提示音
                    winsound.MessageBeep(winsound.MB_OK)
            except Exception as e:
                logger.error(f"播放声音失败: {e}")
    
    def is_speaking(self) -> bool:
        """检查是否正在播报"""
        return self._speaking
    
    def stop(self):
        """停止播报"""
        if self._engine:
            try:
                self._engine.stop()
            except Exception:
                pass
        self._speaking = False
    
    def test_voice(self):
        """测试语音"""
        self.speak("语音测试成功，收款提醒已准备就绪")


# 便捷函数
def create_voice_engine(
    enabled: bool = True,
    volume: float = 1.0,
    rate: int = 200
) -> VoiceEngine:
    """
    创建语音引擎
    
    Args:
        enabled: 是否启用
        volume: 音量
        rate: 语速
        
    Returns:
        VoiceEngine实例
    """
    settings = VoiceSettings(
        enabled=enabled,
        volume=volume,
        rate=rate
    )
    return VoiceEngine(settings)
