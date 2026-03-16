# -*- coding: utf-8 -*-
"""
微信窗口监控模块
通过UI自动化监控微信收款消息
"""

import re
import time
import threading
from typing import Callable, Optional, List
from dataclasses import dataclass
from datetime import datetime
import logging

# Windows平台专用库
try:
    import pywinauto
    from pywinauto import Application, findwindows
    from pywinauto.keyboard import send_keys
    PYWINAUTO_AVAILABLE = True
except ImportError:
    PYWINAUTO_AVAILABLE = False

try:
    import pyautogui
    import pytesseract
    from PIL import Image
    PYAUTOGUI_AVAILABLE = True
except ImportError:
    PYAUTOGUI_AVAILABLE = False


logger = logging.getLogger(__name__)


@dataclass
class PaymentInfo:
    """收款信息数据类"""
    amount: float  # 金额
    payer: str  # 付款人
    payment_type: str  # 支付类型: '微信转账', '微信红包', '二维码收款'
    time: datetime  # 收款时间
    raw_text: str  # 原始文本
    transaction_id: str = ""  # 交易单号


class WeChatMonitor:
    """微信窗口监控器"""
    
    # 收款消息正则表达式
    PATTERNS = {
        # 微信转账收款
        'transfer': re.compile(
            r'(微信转账|转账).*?收款到账.*?(\d+\.?\d*)\s*元',
            re.DOTALL
        ),
        # 微信红包收款
        'redpacket': re.compile(
            r'(微信红包|红包).*?(\d+\.?\d*)\s*元',
            re.DOTALL
        ),
        # 二维码收款
        'qrcode': re.compile(
            r'(收款到账|二维码收款).*?(\d+\.?\d*)\s*元',
            re.DOTALL
        ),
        # 通用金额提取
        'amount': re.compile(
            r'(?:收款|到账|转账|红包).*?(\d+\.?\d*)\s*元',
            re.DOTALL
        ),
    }
    
    def __init__(
        self,
        on_payment: Callable[[PaymentInfo], None],
        interval: float = 0.5,
        use_ocr: bool = True
    ):
        """
        初始化微信监控器
        
        Args:
            on_payment: 收款回调函数
            interval: 监控间隔(秒)
            use_ocr: 是否使用OCR辅助识别
        """
        if not PYWINAUTO_AVAILABLE:
            raise RuntimeError("pywinauto未安装，无法使用UI自动化功能")
        
        self.on_payment = on_payment
        self.interval = interval
        self.use_ocr = use_ocr and PYAUTOGUI_AVAILABLE
        
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._wechat_app: Optional[Application] = None
        self._wechat_window = None
        self._last_messages: List[str] = []
        self._max_history = 100
        
    def find_wechat(self) -> bool:
        """
        查找微信窗口
        
        Returns:
            是否找到微信窗口
        """
        try:
            # 尝试连接已运行的微信
            self._wechat_app = Application(backend='uia').connect(
                title_re='.*微信.*',
                class_name='WeChatMainWndForPC'
            )
            self._wechat_window = self._wechat_app.window(
                class_name='WeChatMainWndForPC'
            )
            return True
        except Exception as e:
            logger.error(f"查找微信窗口失败: {e}")
            return False
    
    def get_chat_messages(self) -> List[str]:
        """
        获取当前聊天窗口的消息列表
        
        Returns:
            消息文本列表
        """
        messages = []
        try:
            if not self._wechat_window:
                if not self.find_wechat():
                    return messages
            
            # 获取消息列表控件
            # 微信的消息列表通常是一个List控件
            try:
                msg_list = self._wechat_window.child_window(
                    control_type='List',
                    class_name='WeChatMainWndForPC'
                )
                
                # 获取所有消息项
                for item in msg_list.children():
                    try:
                        text = item.window_text()
                        if text:
                            messages.append(text)
                    except Exception:
                        continue
                        
            except Exception as e:
                logger.debug(f"获取消息列表失败: {e}")
                
        except Exception as e:
            logger.error(f"获取聊天消息失败: {e}")
            
        return messages
    
    def get_wechat_window_rect(self) -> Optional[tuple]:
        """
        获取微信窗口位置和大小
        
        Returns:
            (left, top, width, height) 或 None
        """
        try:
            if self._wechat_window:
                rect = self._wechat_window.rectangle()
                return (rect.left, rect.top, rect.width(), rect.height())
        except Exception:
            pass
        return None
    
    def parse_payment(self, text: str) -> Optional[PaymentInfo]:
        """
        解析收款消息
        
        Args:
            text: 消息文本
            
        Returns:
            PaymentInfo 或 None
        """
        text = text.strip()
        if not text:
            return None
        
        # 检查是否是收款消息
        is_payment = False
        payment_type = ""
        amount = 0.0
        
        # 匹配转账收款
        match = self.PATTERNS['transfer'].search(text)
        if match:
            is_payment = True
            payment_type = '微信转账'
            amount = float(match.group(2))
        
        # 匹配红包收款
        if not is_payment:
            match = self.PATTERNS['redpacket'].search(text)
            if match:
                is_payment = True
                payment_type = '微信红包'
                amount = float(match.group(2))
        
        # 匹配二维码收款
        if not is_payment:
            match = self.PATTERNS['qrcode'].search(text)
            if match:
                is_payment = True
                payment_type = '二维码收款'
                amount = float(match.group(2))
        
        if not is_payment:
            return None
        
        # 提取付款人（如果有的话）
        payer = "微信用户"
        payer_match = re.search(r'["""](.+?)["""].*?收款', text)
        if payer_match:
            payer = payer_match.group(1)
        
        return PaymentInfo(
            amount=amount,
            payer=payer,
            payment_type=payment_type,
            time=datetime.now(),
            raw_text=text
        )
    
    def _check_new_messages(self):
        """检查新消息"""
        current_messages = self.get_chat_messages()
        
        # 找出新消息
        new_messages = []
        for msg in current_messages:
            if msg not in self._last_messages:
                new_messages.append(msg)
        
        # 更新历史记录
        self._last_messages = current_messages[-self._max_history:]
        
        # 处理新消息
        for msg in new_messages:
            payment = self.parse_payment(msg)
            if payment:
                logger.info(f"检测到收款: {payment.amount}元 - {payment.payer}")
                try:
                    self.on_payment(payment)
                except Exception as e:
                    logger.error(f"收款回调执行错误: {e}")
    
    def _monitor_loop(self):
        """监控循环"""
        logger.info("微信监控线程启动")
        
        while self._running:
            try:
                self._check_new_messages()
            except Exception as e:
                logger.error(f"监控循环错误: {e}")
            
            time.sleep(self.interval)
        
        logger.info("微信监控线程停止")
    
    def start(self):
        """启动监控"""
        if self._running:
            return
        
        if not self.find_wechat():
            raise RuntimeError("未找到微信窗口，请确保微信已启动")
        
        self._running = True
        self._thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self._thread.start()
        logger.info("微信收款监控已启动")
    
    def stop(self):
        """停止监控"""
        self._running = False
        if self._thread:
            self._thread.join(timeout=2)
            self._thread = None
        logger.info("微信收款监控已停止")
    
    def is_running(self) -> bool:
        """检查监控是否在运行"""
        return self._running
    
    def is_wechat_available(self) -> bool:
        """检查微信是否可用"""
        return self.find_wechat()


class ClipboardMonitor:
    """剪贴板监控器（备用方案）
    
    监控剪贴板内容，当复制收款消息时触发提醒
    """
    
    def __init__(self, on_payment: Callable[[PaymentInfo], None]):
        """
        初始化剪贴板监控器
        
        Args:
            on_payment: 收款回调函数
        """
        self.on_payment = on_payment
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._last_clipboard = ""
    
    def _monitor_loop(self):
        """监控剪贴板"""
        import pyperclip
        
        while self._running:
            try:
                current = pyperclip.paste()
                if current != self._last_clipboard:
                    self._last_clipboard = current
                    # 尝试解析收款信息
                    parser = WeChatMonitor(lambda x: None)
                    payment = parser.parse_payment(current)
                    if payment:
                        self.on_payment(payment)
            except Exception:
                pass
            
            time.sleep(0.3)
    
    def start(self):
        """启动监控"""
        if self._running:
            return
        
        self._running = True
        self._thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self._thread.start()
    
    def stop(self):
        """停止监控"""
        self._running = False
        if self._thread:
            self._thread.join(timeout=1)
