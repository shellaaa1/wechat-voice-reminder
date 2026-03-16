# -*- coding: utf-8 -*-
"""
设置界面模块
使用PyQt5创建设置窗口
"""

import logging
from typing import Optional, Callable, Dict, Any
from dataclasses import asdict

try:
    from PyQt5.QtWidgets import (
        QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
        QTabWidget, QLabel, QLineEdit, QPushButton, QSpinBox,
        QDoubleSpinBox, QCheckBox, QSlider, QComboBox, QGroupBox,
        QFormLayout, QMessageBox, QDialog, QTextEdit, QTableWidget,
        QTableWidgetItem, QHeaderView, QDateEdit, QPushButton
    )
    from PyQt5.QtCore import Qt, QDate, pyqtSignal
    from PyQt5.QtGui import QFont, QIcon
    PYQT5_AVAILABLE = True
except ImportError:
    PYQT5_AVAILABLE = False
    # 创建占位类以避免导入错误
    class QMainWindow:
        pass
    class QWidget:
        pass


logger = logging.getLogger(__name__)


if PYQT5_AVAILABLE:
    class SettingsWindow(QMainWindow):
        """设置窗口"""
        
        # 配置变更信号
        config_changed = pyqtSignal(dict)
        
        def __init__(self, config, on_save: Callable = None):
            """
            初始化设置窗口
            
            Args:
                config: AppConfig配置对象
                on_save: 保存回调
            """
            super().__init__()
            self.config = config
            self.on_save = on_save
            
            self.setWindowTitle("微信收款提醒 - 设置")
            self.setMinimumSize(500, 600)
            
            self._init_ui()
            self._load_config()
        
        def _init_ui(self):
            """初始化UI"""
            central_widget = QWidget()
            self.setCentralWidget(central_widget)
            
            layout = QVBoxLayout(central_widget)
            layout.setContentsMargins(20, 20, 20, 20)
            
            # 创建标签页
            tab_widget = QTabWidget()
            layout.addWidget(tab_widget)
            
            # 语音设置页
            voice_tab = self._create_voice_tab()
            tab_widget.addTab(voice_tab, "语音设置")
            
            # 监控设置页
            monitor_tab = self._create_monitor_tab()
            tab_widget.addTab(monitor_tab, "监控设置")
            
            # 通知设置页
            notify_tab = self._create_notify_tab()
            tab_widget.addTab(notify_tab, "通知推送")
            
            # 统计设置页
            stats_tab = self._create_stats_tab()
            tab_widget.addTab(stats_tab, "统计设置")
            
            # 底部按钮
            button_layout = QHBoxLayout()
            button_layout.addStretch()
            
            save_btn = QPushButton("保存")
            save_btn.clicked.connect(self._save_config)
            save_btn.setMinimumWidth(100)
            button_layout.addWidget(save_btn)
            
            cancel_btn = QPushButton("取消")
            cancel_btn.clicked.connect(self.close)
            cancel_btn.setMinimumWidth(100)
            button_layout.addWidget(cancel_btn)
            
            layout.addLayout(button_layout)
        
        def _create_voice_tab(self) -> QWidget:
            """创建语音设置标签页"""
            widget = QWidget()
            layout = QVBoxLayout(widget)
            
            # 语音开关
            voice_group = QGroupBox("语音播报")
            voice_layout = QFormLayout(voice_group)
            
            self.voice_enabled_cb = QCheckBox("启用语音播报")
            voice_layout.addRow(self.voice_enabled_cb)
            
            # 音量
            volume_layout = QHBoxLayout()
            self.volume_slider = QSlider(Qt.Horizontal)
            self.volume_slider.setRange(0, 100)
            self.volume_slider.setValue(100)
            self.volume_label = QLabel("100%")
            self.volume_slider.valueChanged.connect(
                lambda v: self.volume_label.setText(f"{v}%")
            )
            volume_layout.addWidget(self.volume_slider)
            volume_layout.addWidget(self.volume_label)
            voice_layout.addRow("音量:", volume_layout)
            
            # 语速
            self.rate_spin = QSpinBox()
            self.rate_spin.setRange(100, 300)
            self.rate_spin.setValue(200)
            self.rate_spin.setSuffix(" wpm")
            voice_layout.addRow("语速:", self.rate_spin)
            
            # 语音选择
            self.voice_combo = QComboBox()
            self.voice_combo.addItem("默认语音", 0)
            voice_layout.addRow("语音:", self.voice_combo)
            
            # 测试按钮
            test_btn = QPushButton("测试语音")
            test_btn.clicked.connect(self._test_voice)
            voice_layout.addRow(test_btn)
            
            layout.addWidget(voice_group)
            layout.addStretch()
            
            return widget
        
        def _create_monitor_tab(self) -> QWidget:
            """创建监控设置标签页"""
            widget = QWidget()
            layout = QVBoxLayout(widget)
            
            # 监控设置
            monitor_group = QGroupBox("监控设置")
            monitor_layout = QFormLayout(monitor_group)
            
            # 监控间隔
            self.interval_spin = QDoubleSpinBox()
            self.interval_spin.setRange(0.1, 5.0)
            self.interval_spin.setValue(0.5)
            self.interval_spin.setSingleStep(0.1)
            self.interval_spin.setSuffix(" 秒")
            monitor_layout.addRow("监控间隔:", self.interval_spin)
            
            # 开机自启
            self.auto_start_cb = QCheckBox("开机自动启动")
            monitor_layout.addRow(self.auto_start_cb)
            
            # 最小化到托盘
            self.min_to_tray_cb = QCheckBox("最小化到系统托盘")
            monitor_layout.addRow(self.min_to_tray_cb)
            
            layout.addWidget(monitor_group)
            layout.addStretch()
            
            return widget
        
        def _create_notify_tab(self) -> QWidget:
            """创建通知设置标签页"""
            widget = QWidget()
            layout = QVBoxLayout(widget)
            
            # 通知开关
            self.notify_enabled_cb = QCheckBox("启用通知推送")
            layout.addWidget(self.notify_enabled_cb)
            
            # Server酱设置
            serverchan_group = QGroupBox("Server酱推送")
            serverchan_layout = QFormLayout(serverchan_group)
            
            self.serverchan_key_edit = QLineEdit()
            self.serverchan_key_edit.setPlaceholderText("输入Server酱SendKey")
            self.serverchan_key_edit.setEchoMode(QLineEdit.Password)
            serverchan_layout.addRow("SendKey:", self.serverchan_key_edit)
            
            serverchan_test_btn = QPushButton("测试")
            serverchan_test_btn.clicked.connect(lambda: self._test_notify('serverchan'))
            serverchan_layout.addRow(serverchan_test_btn)
            
            layout.addWidget(serverchan_group)
            
            # Telegram设置
            telegram_group = QGroupBox("Telegram推送")
            telegram_layout = QFormLayout(telegram_group)
            
            self.telegram_token_edit = QLineEdit()
            self.telegram_token_edit.setPlaceholderText("Bot Token")
            self.telegram_token_edit.setEchoMode(QLineEdit.Password)
            telegram_layout.addRow("Token:", self.telegram_token_edit)
            
            self.telegram_chat_id_edit = QLineEdit()
            self.telegram_chat_id_edit.setPlaceholderText("Chat ID")
            telegram_layout.addRow("Chat ID:", self.telegram_chat_id_edit)
            
            telegram_test_btn = QPushButton("测试")
            telegram_test_btn.clicked.connect(lambda: self._test_notify('telegram'))
            telegram_layout.addRow(telegram_test_btn)
            
            layout.addWidget(telegram_group)
            
            # 自定义Webhook
            webhook_group = QGroupBox("自定义Webhook")
            webhook_layout = QFormLayout(webhook_group)
            
            self.webhook_url_edit = QLineEdit()
            self.webhook_url_edit.setPlaceholderText("https://your-webhook-url")
            webhook_layout.addRow("URL:", self.webhook_url_edit)
            
            layout.addWidget(webhook_group)
            layout.addStretch()
            
            return widget
        
        def _create_stats_tab(self) -> QWidget:
            """创建统计设置标签页"""
            widget = QWidget()
            layout = QVBoxLayout(widget)
            
            # 目标设置
            target_group = QGroupBox("收款目标")
            target_layout = QFormLayout(target_group)
            
            self.daily_target_spin = QDoubleSpinBox()
            self.daily_target_spin.setRange(0, 1000000)
            self.daily_target_spin.setValue(0)
            self.daily_target_spin.setPrefix("¥ ")
            target_layout.addRow("每日目标:", self.daily_target_spin)
            
            self.target_notify_cb = QCheckBox("达成目标时通知")
            target_layout.addRow(self.target_notify_cb)
            
            layout.addWidget(target_group)
            layout.addStretch()
            
            return widget
        
        def _load_config(self):
            """加载配置到界面"""
            # 语音设置
            self.voice_enabled_cb.setChecked(self.config.voice_enabled)
            self.volume_slider.setValue(int(self.config.voice_volume * 100))
            self.rate_spin.setValue(self.config.voice_rate)
            
            # 监控设置
            self.interval_spin.setValue(self.config.monitor_interval)
            self.auto_start_cb.setChecked(self.config.auto_start)
            self.min_to_tray_cb.setChecked(self.config.min_to_tray)
            
            # 通知设置
            self.notify_enabled_cb.setChecked(self.config.notification_enabled)
            self.serverchan_key_edit.setText(self.config.serverchan_key)
            self.telegram_token_edit.setText(self.config.telegram_token)
            self.telegram_chat_id_edit.setText(self.config.telegram_chat_id)
            
            # 统计设置
            self.daily_target_spin.setValue(self.config.daily_target)
            self.target_notify_cb.setChecked(self.config.target_notify)
        
        def _save_config(self):
            """保存配置"""
            config_dict = {
                'voice_enabled': self.voice_enabled_cb.isChecked(),
                'voice_volume': self.volume_slider.value() / 100,
                'voice_rate': self.rate_spin.value(),
                'monitor_interval': self.interval_spin.value(),
                'auto_start': self.auto_start_cb.isChecked(),
                'min_to_tray': self.min_to_tray_cb.isChecked(),
                'notification_enabled': self.notify_enabled_cb.isChecked(),
                'serverchan_key': self.serverchan_key_edit.text(),
                'telegram_token': self.telegram_token_edit.text(),
                'telegram_chat_id': self.telegram_chat_id_edit.text(),
                'daily_target': self.daily_target_spin.value(),
                'target_notify': self.target_notify_cb.isChecked()
            }
            
            self.config_changed.emit(config_dict)
            
            if self.on_save:
                self.on_save(config_dict)
            
            QMessageBox.information(self, "提示", "设置已保存")
            self.close()
        
        def _test_voice(self):
            """测试语音"""
            try:
                from ..core.voice import VoiceEngine, VoiceSettings
                
                settings = VoiceSettings(
                    enabled=True,
                    volume=self.volume_slider.value() / 100,
                    rate=self.rate_spin.value()
                )
                engine = VoiceEngine(settings)
                engine.test_voice()
                
            except Exception as e:
                QMessageBox.warning(self, "错误", f"语音测试失败: {e}")
        
        def _test_notify(self, channel: str):
            """测试通知"""
            try:
                from ..core.notify import Notifier, NotifyConfig
                
                config = NotifyConfig(
                    serverchan_key=self.serverchan_key_edit.text(),
                    telegram_token=self.telegram_token_edit.text(),
                    telegram_chat_id=self.telegram_chat_id_edit.text()
                )
                
                notifier = Notifier(config)
                results = notifier.test_notify()
                
                if any(results.values()):
                    QMessageBox.information(self, "成功", "测试通知已发送")
                else:
                    QMessageBox.warning(self, "失败", "通知发送失败，请检查配置")
                    
            except Exception as e:
                QMessageBox.warning(self, "错误", f"通知测试失败: {e}")
        
        def update_voice_list(self, voices: list):
            """更新语音列表"""
            self.voice_combo.clear()
            for voice in voices:
                self.voice_combo.addItem(voice['name'], voice['id'])


    class StatsWindow(QMainWindow):
        """统计窗口"""
        
        def __init__(self, db):
            super().__init__()
            self.db = db
            
            self.setWindowTitle("微信收款提醒 - 统计")
            self.setMinimumSize(700, 500)
            
            self._init_ui()
            self._refresh_stats()
        
        def _init_ui(self):
            """初始化UI"""
            central_widget = QWidget()
            self.setCentralWidget(central_widget)
            
            layout = QVBoxLayout(central_widget)
            
            # 日期选择
            date_layout = QHBoxLayout()
            
            date_layout.addWidget(QLabel("日期:"))
            
            self.date_edit = QDateEdit()
            self.date_edit.setDate(QDate.currentDate())
            self.date_edit.setCalendarPopup(True)
            self.date_edit.dateChanged.connect(self._refresh_stats)
            date_layout.addWidget(self.date_edit)
            
            date_layout.addStretch()
            
            # 刷新按钮
            refresh_btn = QPushButton("刷新")
            refresh_btn.clicked.connect(self._refresh_stats)
            date_layout.addWidget(refresh_btn)
            
            # 导出按钮
            export_btn = QPushButton("导出CSV")
            export_btn.clicked.connect(self._export_csv)
            date_layout.addWidget(export_btn)
            
            layout.addLayout(date_layout)
            
            # 统计卡片
            stats_layout = QHBoxLayout()
            
            # 今日总额
            total_group = QGroupBox("收款总额")
            total_layout = QVBoxLayout(total_group)
            self.total_label = QLabel("¥0.00")
            self.total_label.setStyleSheet("font-size: 24px; font-weight: bold; color: #07C160;")
            total_layout.addWidget(self.total_label, alignment=Qt.AlignCenter)
            stats_layout.addWidget(total_group)
            
            # 收款笔数
            count_group = QGroupBox("收款笔数")
            count_layout = QVBoxLayout(count_group)
            self.count_label = QLabel("0")
            self.count_label.setStyleSheet("font-size: 24px; font-weight: bold;")
            count_layout.addWidget(self.count_label, alignment=Qt.AlignCenter)
            stats_layout.addWidget(count_group)
            
            # 最大单笔
            max_group = QGroupBox("最大单笔")
            max_layout = QVBoxLayout(max_group)
            self.max_label = QLabel("¥0.00")
            self.max_label.setStyleSheet("font-size: 24px; font-weight: bold;")
            max_layout.addWidget(self.max_label, alignment=Qt.AlignCenter)
            stats_layout.addWidget(max_group)
            
            layout.addLayout(stats_layout)
            
            # 收款记录表格
            table_group = QGroupBox("收款记录")
            table_layout = QVBoxLayout(table_group)
            
            self.table = QTableWidget()
            self.table.setColumnCount(5)
            self.table.setHorizontalHeaderLabels(['时间', '金额', '付款人', '类型', '备注'])
            self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
            table_layout.addWidget(self.table)
            
            layout.addWidget(table_group)
        
        def _refresh_stats(self):
            """刷新统计数据"""
            target_date = self.date_edit.date().toPyDate()
            
            # 获取统计
            stats = self.db.get_stats(target_date)
            
            self.total_label.setText(f"¥{stats['total_amount']:.2f}")
            self.count_label.setText(str(stats['count']))
            self.max_label.setText(f"¥{stats['max_amount']:.2f}")
            
            # 获取记录列表
            records = self.db.get_payments(target_date, target_date, limit=100)
            
            self.table.setRowCount(len(records))
            for i, record in enumerate(records):
                self.table.setItem(i, 0, QTableWidgetItem(
                    record.created_at.strftime('%H:%M:%S') if record.created_at else ''
                ))
                self.table.setItem(i, 1, QTableWidgetItem(f"¥{record.amount:.2f}"))
                self.table.setItem(i, 2, QTableWidgetItem(record.payer))
                self.table.setItem(i, 3, QTableWidgetItem(record.payment_type))
                self.table.setItem(i, 4, QTableWidgetItem(record.raw_text[:30] if record.raw_text else ''))
        
        def _export_csv(self):
            """导出CSV"""
            from PyQt5.QtWidgets import QFileDialog
            
            target_date = self.date_edit.date().toPyDate()
            default_name = f"收款记录_{target_date.isoformat()}.csv"
            
            file_path, _ = QFileDialog.getSaveFileName(
                self, "导出CSV", default_name, "CSV文件 (*.csv)"
            )
            
            if file_path:
                count = self.db.export_to_csv(file_path, target_date, target_date)
                QMessageBox.information(self, "成功", f"已导出 {count} 条记录")

else:
    # PyQt5不可用时的占位类
    class SettingsWindow:
        def __init__(self, *args, **kwargs):
            raise RuntimeError("PyQt5未安装，无法使用设置界面")
    
    class StatsWindow:
        def __init__(self, *args, **kwargs):
            raise RuntimeError("PyQt5未安装，无法使用统计界面")
