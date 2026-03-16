# -*- coding: utf-8 -*-
"""
系统托盘模块
创建系统托盘图标和菜单
"""

import logging
import threading
from typing import Callable, Optional
from datetime import datetime

try:
    import pystray
    from PIL import Image, ImageDraw
    PYSTRAY_AVAILABLE = True
except ImportError:
    PYSTRAY_AVAILABLE = False


logger = logging.getLogger(__name__)


class SystemTray:
    """系统托盘管理器"""
    
    def __init__(
        self,
        on_show: Callable = None,
        on_settings: Callable = None,
        on_stats: Callable = None,
        on_start_stop: Callable = None,
        on_exit: Callable = None,
        title: str = "微信收款提醒"
    ):
        """
        初始化系统托盘
        
        Args:
            on_show: 显示主窗口回调
            on_settings: 打开设置回调
            on_stats: 查看统计回调
            on_start_stop: 开始/停止监控回调
            on_exit: 退出程序回调
            title: 托盘标题
        """
        if not PYSTRAY_AVAILABLE:
            raise RuntimeError("pystray未安装，无法创建系统托盘")
        
        self.on_show = on_show
        self.on_settings = on_settings
        self.on_stats = on_stats
        self.on_start_stop = on_start_stop
        self.on_exit = on_exit
        self.title = title
        
        self._icon: Optional[pystray.Icon] = None
        self._is_monitoring = False
        self._today_total = 0.0
        self._today_count = 0
    
    def _create_icon_image(self, size: int = 64, color: str = '#07C160') -> Image.Image:
        """
        创建托盘图标
        
        Args:
            size: 图标大小
            color: 主色调
            
        Returns:
            PIL Image对象
        """
        # 创建透明背景
        image = Image.new('RGBA', (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(image)
        
        # 绘制微信风格的图标
        # 绿色圆形背景
        margin = size // 8
        draw.ellipse(
            [margin, margin, size - margin, size - margin],
            fill=color
        )
        
        # 绘制简单的钱袋/收款图标
        center = size // 2
        # ¥符号
        symbol_size = size // 3
        draw.text(
            (center - symbol_size // 3, center - symbol_size // 2),
            "¥",
            fill='white',
            # 使用默认字体
        )
        
        return image
    
    def _create_menu(self) -> pystray.Menu:
        """创建托盘菜单"""
        return pystray.Menu(
            # 监控状态
            pystray.MenuItem(
                lambda: "✓ 监控中" if self._is_monitoring else "○ 监控已停止",
                self._toggle_monitoring,
                default=True
            ),
            pystray.Menu.SEPARATOR,
            # 今日统计
            pystray.MenuItem(
                lambda: f"今日: ¥{self._today_total:.2f} ({self._today_count}笔)",
                None,
                enabled=False
            ),
            pystray.Menu.SEPARATOR,
            # 显示主窗口
            pystray.MenuItem("显示主窗口", self._on_show, visible=bool(self.on_show)),
            # 查看统计
            pystray.MenuItem("查看统计", self._on_stats, visible=bool(self.on_stats)),
            # 设置
            pystray.MenuItem("设置", self._on_settings, visible=bool(self.on_settings)),
            pystray.Menu.SEPARATOR,
            # 退出
            pystray.MenuItem("退出", self._on_exit)
        )
    
    def _toggle_monitoring(self):
        """切换监控状态"""
        if self.on_start_stop:
            self.on_start_stop()
    
    def _on_show(self):
        """显示主窗口"""
        if self.on_show:
            self.on_show()
    
    def _on_settings(self):
        """打开设置"""
        if self.on_settings:
            self.on_settings()
    
    def _on_stats(self):
        """查看统计"""
        if self.on_stats:
            self.on_stats()
    
    def _on_exit(self):
        """退出程序"""
        if self.on_exit:
            self.on_exit()
        else:
            self.stop()
    
    def set_monitoring_status(self, is_monitoring: bool):
        """设置监控状态"""
        self._is_monitoring = is_monitoring
        self._update_icon()
    
    def update_stats(self, total: float, count: int):
        """更新统计数据"""
        self._today_total = total
        self._today_count = count
        self._update_icon()
    
    def _update_icon(self):
        """更新托盘图标"""
        if self._icon:
            # 更新标题
            status = "监控中" if self._is_monitoring else "已停止"
            self._icon.title = f"{self.title} - {status}\n今日: ¥{self._today_total:.2f}"
            
            # 更新图标颜色
            color = '#07C160' if self._is_monitoring else '#999999'
            self._icon.icon = self._create_icon_image(color=color)
    
    def start(self):
        """启动系统托盘"""
        if self._icon:
            return
        
        self._icon = pystray.Icon(
            "wechat_voice_reminder",
            self._create_icon_image(),
            self.title,
            menu=self._create_menu()
        )
        
        # 在单独线程中运行
        thread = threading.Thread(target=self._icon.run, daemon=True)
        thread.start()
        
        logger.info("系统托盘已启动")
    
    def stop(self):
        """停止系统托盘"""
        if self._icon:
            self._icon.stop()
            self._icon = None
            logger.info("系统托盘已停止")
    
    def show_notification(self, title: str, message: str, duration: int = 5):
        """
        显示系统通知
        
        Args:
            title: 通知标题
            message: 通知内容
            duration: 显示时长(秒)
        """
        if self._icon:
            try:
                self._icon.notify(message, title)
            except Exception as e:
                logger.error(f"显示通知失败: {e}")
    
    def show_payment_notification(self, amount: float, payer: str):
        """显示收款通知"""
        self.show_notification(
            "微信收款到账",
            f"收到 ¥{amount:.2f} 来自 {payer}"
        )
    
    def is_running(self) -> bool:
        """检查托盘是否运行中"""
        return self._icon is not None
