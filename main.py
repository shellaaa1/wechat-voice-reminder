# -*- coding: utf-8 -*-
"""
微信语音收款提醒应用
主程序入口
"""

import sys
import os
import logging
import argparse
from datetime import datetime, date
from typing import Optional

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import ConfigManager, get_config
from core.monitor import WeChatMonitor, ClipboardMonitor, PaymentInfo
from core.voice import VoiceEngine, VoiceSettings
from core.database import Database, get_database, PaymentRecord
from core.notify import Notifier, NotifyConfig


def setup_logging(level: str = 'INFO'):
    """配置日志"""
    logging.basicConfig(
        level=getattr(logging, level.upper()),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler(
                os.path.join(
                    os.path.dirname(__file__),
                    'wechat_reminder.log'
                ),
                encoding='utf-8'
            )
        ]
    )


class WeChatReminder:
    """微信收款提醒应用主类"""
    
    def __init__(self, headless: bool = False):
        """
        初始化应用
        
        Args:
            headless: 无头模式（无GUI）
        """
        self.headless = headless
        self.logger = logging.getLogger(__name__)
        
        # 初始化各模块
        self.config_manager = get_config()
        self.config = self.config_manager.config
        
        self.db = get_database()
        
        # 初始化语音引擎
        self.voice_engine = VoiceEngine(VoiceSettings(
            enabled=self.config.voice_enabled,
            volume=self.config.voice_volume,
            rate=self.config.voice_rate
        ))
        
        # 初始化通知器
        self.notifier = Notifier(NotifyConfig(
            enabled=self.config.notification_enabled,
            serverchan_key=self.config.serverchan_key,
            telegram_token=self.config.telegram_token,
            telegram_chat_id=self.config.telegram_chat_id
        ))
        
        # 初始化监控器
        self.monitor: Optional[WeChatMonitor] = None
        self.clipboard_monitor: Optional[ClipboardMonitor] = None
        
        # UI组件
        self.tray = None
        self.settings_window = None
        self.stats_window = None
        
        # 状态
        self._is_running = False
        self._today_notified = False
    
    def on_payment(self, payment: PaymentInfo):
        """
        收款回调处理
        
        Args:
            payment: 收款信息
        """
        try:
            # 1. 保存到数据库
            record = PaymentRecord(
                amount=payment.amount,
                payer=payment.payer,
                payment_type=payment.payment_type,
                raw_text=payment.raw_text,
                transaction_id=payment.transaction_id,
                created_at=payment.time
            )
            self.db.add_payment(record)
            
            # 2. 语音播报
            self.voice_engine.announce_payment(payment.amount, payment.payer)
            
            # 3. 系统托盘通知
            if self.tray:
                self.tray.show_payment_notification(payment.amount, payment.payer)
                self._update_tray_stats()
            
            # 4. 发送推送通知
            self.notifier.send_payment_notify(
                payment.amount,
                payment.payer,
                payment.payment_type
            )
            
            # 5. 检查目标达成
            self._check_daily_target()
            
            self.logger.info(f"处理收款: ¥{payment.amount} - {payment.payer}")
            
        except Exception as e:
            self.logger.error(f"处理收款失败: {e}")
    
    def _update_tray_stats(self):
        """更新托盘统计"""
        if self.tray:
            stats = self.db.get_today_stats()
            self.tray.update_stats(stats['total_amount'], stats['count'])
    
    def _check_daily_target(self):
        """检查每日目标"""
        if not self.config.target_notify or self._today_notified:
            return
        
        if self.config.daily_target <= 0:
            return
        
        stats = self.db.get_today_stats()
        if stats['total_amount'] >= self.config.daily_target:
            # 目标达成
            self.voice_engine.announce_target_achieved(stats['total_amount'])
            self.notifier.send_target_notify(
                stats['total_amount'],
                self.config.daily_target
            )
            self._today_notified = True
    
    def start_monitoring(self):
        """启动监控"""
        if self._is_running:
            return
        
        try:
            # 尝试使用UI自动化监控
            self.monitor = WeChatMonitor(
                on_payment=self.on_payment,
                interval=self.config.monitor_interval
            )
            self.monitor.start()
            self._is_running = True
            self.logger.info("微信窗口监控已启动")
            
        except RuntimeError:
            # UI自动化失败，使用剪贴板监控
            self.logger.warning("无法启动窗口监控，切换到剪贴板监控模式")
            self.clipboard_monitor = ClipboardMonitor(
                on_payment=self.on_payment
            )
            self.clipboard_monitor.start()
            self._is_running = True
        
        if self.tray:
            self.tray.set_monitoring_status(True)
    
    def stop_monitoring(self):
        """停止监控"""
        if self.monitor:
            self.monitor.stop()
            self.monitor = None
        
        if self.clipboard_monitor:
            self.clipboard_monitor.stop()
            self.clipboard_monitor = None
        
        self._is_running = False
        
        if self.tray:
            self.tray.set_monitoring_status(False)
        
        self.logger.info("监控已停止")
    
    def toggle_monitoring(self):
        """切换监控状态"""
        if self._is_running:
            self.stop_monitoring()
        else:
            self.start_monitoring()
    
    def show_settings(self):
        """显示设置窗口"""
        try:
            from ui.settings import SettingsWindow
            
            if self.settings_window is None:
                self.settings_window = SettingsWindow(
                    self.config,
                    on_save=self._on_settings_saved
                )
            
            # 更新语音列表
            voices = self.voice_engine.get_available_voices()
            self.settings_window.update_voice_list(voices)
            
            self.settings_window.show()
            self.settings_window.activateWindow()
            
        except ImportError:
            self.logger.error("PyQt5未安装，无法显示设置界面")
    
    def _on_settings_saved(self, config_dict: dict):
        """设置保存回调"""
        self.config_manager.update(config_dict)
        
        # 更新各模块配置
        self.voice_engine.settings.enabled = self.config.voice_enabled
        self.voice_engine.set_volume(self.config.voice_volume)
        self.voice_engine.set_rate(self.config.voice_rate)
        
        self.notifier.update_config(NotifyConfig(
            enabled=self.config.notification_enabled,
            serverchan_key=self.config.serverchan_key,
            telegram_token=self.config.telegram_token,
            telegram_chat_id=self.config.telegram_chat_id
        ))
    
    def show_stats(self):
        """显示统计窗口"""
        try:
            from ui.settings import StatsWindow
            
            if self.stats_window is None:
                self.stats_window = StatsWindow(self.db)
            
            self.stats_window.show()
            self.stats_window.activateWindow()
            
        except ImportError:
            self.logger.error("PyQt5未安装，无法显示统计界面")
    
    def run(self):
        """运行应用"""
        # 创建系统托盘
        if not self.headless:
            try:
                from ui.tray import SystemTray
                
                self.tray = SystemTray(
                    on_show=None,  # 无主窗口
                    on_settings=self.show_settings,
                    on_stats=self.show_stats,
                    on_start_stop=self.toggle_monitoring,
                    on_exit=self.quit,
                    title="微信收款提醒"
                )
                self.tray.start()
                
                # 初始化统计
                self._update_tray_stats()
                
            except ImportError:
                self.logger.warning("pystray未安装，无法创建系统托盘")
        
        # 自动启动监控
        if self.config.auto_start:
            self.start_monitoring()
        
        # 进入主循环
        self.logger.info("应用已启动，按Ctrl+C退出")
        
        if self.headless:
            # 无头模式，保持运行
            try:
                import time
                while self._is_running:
                    time.sleep(1)
            except KeyboardInterrupt:
                self.quit()
        else:
            # GUI模式，使用Qt事件循环
            try:
                from PyQt5.QtWidgets import QApplication
                from PyQt5.QtCore import QTimer
                
                app = QApplication.instance()
                if app is None:
                    app = QApplication(sys.argv)
                    app.setQuitOnLastWindowClosed(False)
                
                # 保持应用运行
                timer = QTimer()
                timer.timeout.connect(lambda: None)
                timer.start(1000)
                
                app.exec_()
                
            except ImportError:
                # 无Qt，使用简单循环
                import time
                try:
                    while True:
                        time.sleep(1)
                except KeyboardInterrupt:
                    self.quit()
    
    def quit(self):
        """退出应用"""
        self.logger.info("正在退出应用...")
        
        # 停止监控
        self.stop_monitoring()
        
        # 关闭数据库
        self.db.close()
        
        # 停止托盘
        if self.tray:
            self.tray.stop()
        
        # 退出Qt应用
        try:
            from PyQt5.QtWidgets import QApplication
            app = QApplication.instance()
            if app:
                app.quit()
        except ImportError:
            pass
        
        self.logger.info("应用已退出")
        sys.exit(0)


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description='微信语音收款提醒应用'
    )
    parser.add_argument(
        '--headless',
        action='store_true',
        help='无头模式运行（无GUI）'
    )
    parser.add_argument(
        '--log-level',
        default='INFO',
        choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
        help='日志级别'
    )
    parser.add_argument(
        '--test-voice',
        action='store_true',
        help='测试语音并退出'
    )
    
    args = parser.parse_args()
    
    # 配置日志
    setup_logging(args.log_level)
    
    # 测试语音模式
    if args.test_voice:
        engine = VoiceEngine()
        engine.test_voice()
        return
    
    # 创建并运行应用
    app = WeChatReminder(headless=args.headless)
    
    try:
        app.run()
    except KeyboardInterrupt:
        app.quit()


if __name__ == '__main__':
    main()
