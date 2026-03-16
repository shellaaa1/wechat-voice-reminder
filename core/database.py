# -*- coding: utf-8 -*-
"""
数据库存储模块
存储收款记录和统计数据
"""

import sqlite3
import json
import logging
from datetime import datetime, date, timedelta
from typing import List, Optional, Dict, Any
from dataclasses import dataclass, asdict
from pathlib import Path
import threading


logger = logging.getLogger(__name__)


@dataclass
class PaymentRecord:
    """收款记录数据类"""
    id: Optional[int] = None
    amount: float = 0.0
    payer: str = ""
    payment_type: str = ""
    raw_text: str = ""
    transaction_id: str = ""
    created_at: datetime = None
    
    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.now()


class Database:
    """数据库管理类"""
    
    def __init__(self, db_path: str = None):
        """
        初始化数据库
        
        Args:
            db_path: 数据库文件路径，默认为用户数据目录
        """
        if db_path is None:
            db_path = self._get_default_db_path()
        
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        
        self._lock = threading.Lock()
        self._conn: Optional[sqlite3.Connection] = None
        
        self._init_database()
    
    def _get_default_db_path(self) -> str:
        """获取默认数据库路径"""
        import os
        if os.name == 'nt':
            base = os.environ.get('APPDATA', os.path.expanduser('~'))
            return os.path.join(base, 'WechatVoiceReminder', 'payments.db')
        else:
            return os.path.join(os.path.expanduser('~'), '.wechat-voice-reminder', 'payments.db')
    
    def _init_database(self):
        """初始化数据库表"""
        with self._lock:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            # 收款记录表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS payments (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    amount REAL NOT NULL,
                    payer TEXT DEFAULT '',
                    payment_type TEXT DEFAULT '',
                    raw_text TEXT DEFAULT '',
                    transaction_id TEXT DEFAULT '',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # 创建索引
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_payments_created_at 
                ON payments(created_at)
            ''')
            
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_payments_amount 
                ON payments(amount)
            ''')
            
            # 统计缓存表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS stats_cache (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date TEXT NOT NULL UNIQUE,
                    total_amount REAL DEFAULT 0,
                    count INTEGER DEFAULT 0,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            conn.commit()
            logger.info(f"数据库初始化完成: {self.db_path}")
    
    def _get_connection(self) -> sqlite3.Connection:
        """获取数据库连接"""
        if self._conn is None:
            self._conn = sqlite3.connect(
                str(self.db_path),
                check_same_thread=False
            )
            self._conn.row_factory = sqlite3.Row
        return self._conn
    
    def add_payment(self, record: PaymentRecord) -> int:
        """
        添加收款记录
        
        Args:
            record: 收款记录
            
        Returns:
            记录ID
        """
        with self._lock:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO payments (amount, payer, payment_type, raw_text, transaction_id, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (
                record.amount,
                record.payer,
                record.payment_type,
                record.raw_text,
                record.transaction_id,
                record.created_at or datetime.now()
            ))
            
            conn.commit()
            record_id = cursor.lastrowid
            
            logger.info(f"添加收款记录: ID={record_id}, 金额={record.amount}元")
            return record_id
    
    def get_payments(
        self,
        start_date: date = None,
        end_date: date = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[PaymentRecord]:
        """
        获取收款记录列表
        
        Args:
            start_date: 开始日期
            end_date: 结束日期
            limit: 返回数量限制
            offset: 偏移量
            
        Returns:
            收款记录列表
        """
        with self._lock:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            query = "SELECT * FROM payments WHERE 1=1"
            params = []
            
            if start_date:
                query += " AND date(created_at) >= ?"
                params.append(start_date.isoformat())
            
            if end_date:
                query += " AND date(created_at) <= ?"
                params.append(end_date.isoformat())
            
            query += " ORDER BY created_at DESC LIMIT ? OFFSET ?"
            params.extend([limit, offset])
            
            cursor.execute(query, params)
            rows = cursor.fetchall()
            
            records = []
            for row in rows:
                records.append(PaymentRecord(
                    id=row['id'],
                    amount=row['amount'],
                    payer=row['payer'],
                    payment_type=row['payment_type'],
                    raw_text=row['raw_text'],
                    transaction_id=row['transaction_id'],
                    created_at=datetime.fromisoformat(row['created_at']) if row['created_at'] else None
                ))
            
            return records
    
    def get_today_stats(self) -> Dict[str, Any]:
        """
        获取今日统计
        
        Returns:
            统计数据字典
        """
        return self.get_stats(date.today(), date.today())
    
    def get_stats(
        self,
        start_date: date,
        end_date: date = None
    ) -> Dict[str, Any]:
        """
        获取统计数据
        
        Args:
            start_date: 开始日期
            end_date: 结束日期，默认与开始日期相同
            
        Returns:
            统计数据字典
        """
        if end_date is None:
            end_date = start_date
        
        with self._lock:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT 
                    COUNT(*) as count,
                    COALESCE(SUM(amount), 0) as total_amount,
                    COALESCE(MAX(amount), 0) as max_amount,
                    COALESCE(MIN(amount), 0) as min_amount,
                    COALESCE(AVG(amount), 0) as avg_amount
                FROM payments
                WHERE date(created_at) >= ? AND date(created_at) <= ?
            ''', (start_date.isoformat(), end_date.isoformat()))
            
            row = cursor.fetchone()
            
            return {
                'start_date': start_date.isoformat(),
                'end_date': end_date.isoformat(),
                'count': row['count'],
                'total_amount': round(row['total_amount'], 2),
                'max_amount': round(row['max_amount'], 2),
                'min_amount': round(row['min_amount'], 2),
                'avg_amount': round(row['avg_amount'], 2)
            }
    
    def get_week_stats(self) -> Dict[str, Any]:
        """获取本周统计"""
        today = date.today()
        start_of_week = today - timedelta(days=today.weekday())
        return self.get_stats(start_of_week, today)
    
    def get_month_stats(self) -> Dict[str, Any]:
        """获取本月统计"""
        today = date.today()
        start_of_month = today.replace(day=1)
        return self.get_stats(start_of_month, today)
    
    def get_hourly_distribution(self, target_date: date = None) -> Dict[int, int]:
        """
        获取小时分布统计
        
        Args:
            target_date: 目标日期，默认今天
            
        Returns:
            小时->数量的映射
        """
        if target_date is None:
            target_date = date.today()
        
        with self._lock:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT strftime('%H', created_at) as hour, COUNT(*) as count
                FROM payments
                WHERE date(created_at) = ?
                GROUP BY hour
                ORDER BY hour
            ''', (target_date.isoformat(),))
            
            distribution = {i: 0 for i in range(24)}
            for row in cursor.fetchall():
                hour = int(row['hour'])
                distribution[hour] = row['count']
            
            return distribution
    
    def get_payment_type_stats(self, target_date: date = None) -> Dict[str, Dict[str, float]]:
        """
        获取支付类型统计
        
        Args:
            target_date: 目标日期
            
        Returns:
            支付类型统计
        """
        if target_date is None:
            target_date = date.today()
        
        with self._lock:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT payment_type, COUNT(*) as count, SUM(amount) as total
                FROM payments
                WHERE date(created_at) = ? AND payment_type != ''
                GROUP BY payment_type
            ''', (target_date.isoformat(),))
            
            stats = {}
            for row in cursor.fetchall():
                stats[row['payment_type']] = {
                    'count': row['count'],
                    'total': round(row['total'], 2)
                }
            
            return stats
    
    def delete_payment(self, payment_id: int) -> bool:
        """
        删除收款记录
        
        Args:
            payment_id: 记录ID
            
        Returns:
            是否成功
        """
        with self._lock:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            cursor.execute("DELETE FROM payments WHERE id = ?", (payment_id,))
            conn.commit()
            
            return cursor.rowcount > 0
    
    def clear_old_records(self, days: int = 90) -> int:
        """
        清理旧记录
        
        Args:
            days: 保留天数
            
        Returns:
            删除的记录数
        """
        cutoff_date = date.today() - timedelta(days=days)
        
        with self._lock:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            cursor.execute(
                "DELETE FROM payments WHERE date(created_at) < ?",
                (cutoff_date.isoformat(),)
            )
            conn.commit()
            
            deleted = cursor.rowcount
            logger.info(f"清理了 {deleted} 条旧记录")
            return deleted
    
    def export_to_csv(self, output_path: str, start_date: date = None, end_date: date = None) -> int:
        """
        导出记录到CSV
        
        Args:
            output_path: 输出文件路径
            start_date: 开始日期
            end_date: 结束日期
            
        Returns:
            导出的记录数
        """
        import csv
        
        records = self.get_payments(start_date, end_date, limit=10000)
        
        with open(output_path, 'w', newline='', encoding='utf-8-sig') as f:
            writer = csv.writer(f)
            writer.writerow(['ID', '金额', '付款人', '支付类型', '时间', '原始文本'])
            
            for record in records:
                writer.writerow([
                    record.id,
                    record.amount,
                    record.payer,
                    record.payment_type,
                    record.created_at.strftime('%Y-%m-%d %H:%M:%S') if record.created_at else '',
                    record.raw_text
                ])
        
        logger.info(f"导出 {len(records)} 条记录到 {output_path}")
        return len(records)
    
    def close(self):
        """关闭数据库连接"""
        if self._conn:
            self._conn.close()
            self._conn = None


# 全局数据库实例
_db_instance: Optional[Database] = None


def get_database() -> Database:
    """获取全局数据库实例"""
    global _db_instance
    if _db_instance is None:
        _db_instance = Database()
    return _db_instance
