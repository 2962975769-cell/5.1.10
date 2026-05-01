#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据库管理模块
"""

import sqlite3
from datetime import date, datetime
from typing import List, Optional, Dict, Any
from contextlib import contextmanager

from config.config import config
from models.food_item import FoodItem, FoodStatus, Alert


class DatabaseManager:
    """数据库管理类"""
    
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        
        self._db_path = config.db_path
        self._init_database()
        self._initialized = True
    
    def _init_database(self):
        """初始化数据库表"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS food_items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    category TEXT DEFAULT '其他',
                    quantity REAL DEFAULT 1.0,
                    unit TEXT DEFAULT '个',
                    purchase_date DATE NOT NULL,
                    expiry_date DATE NOT NULL,
                    storage_condition TEXT DEFAULT 'room_temp',
                    status TEXT DEFAULT '正常',
                    notes TEXT,
                    barcode TEXT,
                    brand TEXT,
                    price REAL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS alerts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    food_id INTEGER NOT NULL,
                    food_name TEXT NOT NULL,
                    alert_level TEXT NOT NULL,
                    days_remaining INTEGER NOT NULL,
                    is_read BOOLEAN DEFAULT 0,
                    is_dismissed BOOLEAN DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    dismissed_at TIMESTAMP,
                    FOREIGN KEY (food_id) REFERENCES food_items(id)
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS consumption_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    food_id INTEGER NOT NULL,
                    food_name TEXT NOT NULL,
                    action TEXT NOT NULL,
                    quantity REAL DEFAULT 1.0,
                    action_date DATE NOT NULL,
                    notes TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (food_id) REFERENCES food_items(id)
                )
            ''')
            
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_food_expiry ON food_items(expiry_date)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_food_status ON food_items(status)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_alerts_food ON alerts(food_id)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_alerts_read ON alerts(is_read, is_dismissed)')
            
            conn.commit()
    
    @contextmanager
    def _get_connection(self):
        """获取数据库连接"""
        conn = sqlite3.connect(self._db_path, detect_types=sqlite3.PARSE_DECLTYPES | sqlite3.PARSE_COLNAMES)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()
    
    def add_food_item(self, item: FoodItem) -> int:
        """添加食品项"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO food_items 
                (name, category, quantity, unit, purchase_date, expiry_date,
                 storage_condition, status, notes, barcode, brand, price)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                item.name, item.category.value, item.quantity, item.unit,
                item.purchase_date.isoformat(), item.expiry_date.isoformat(),
                item.storage_condition, item.status.value, item.notes,
                item.barcode, item.brand, item.price
            ))
            conn.commit()
            return cursor.lastrowid
    
    def update_food_item(self, item: FoodItem) -> bool:
        """更新食品项"""
        if not item.id:
            return False
        
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE food_items SET
                    name = ?, category = ?, quantity = ?, unit = ?,
                    purchase_date = ?, expiry_date = ?, storage_condition = ?,
                    status = ?, notes = ?, barcode = ?, brand = ?, price = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            ''', (
                item.name, item.category.value, item.quantity, item.unit,
                item.purchase_date.isoformat(), item.expiry_date.isoformat(),
                item.storage_condition, item.status.value, item.notes,
                item.barcode, item.brand, item.price, item.id
            ))
            conn.commit()
            return cursor.rowcount > 0
    
    def delete_food_item(self, item_id: int) -> bool:
        """删除食品项"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('DELETE FROM food_items WHERE id = ?', (item_id,))
            conn.commit()
            return cursor.rowcount > 0
    
    def get_food_item(self, item_id: int) -> Optional[FoodItem]:
        """获取食品项"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM food_items WHERE id = ?', (item_id,))
            row = cursor.fetchone()
            if row:
                return self._row_to_food_item(row)
            return None
    
    def get_all_food_items(self, include_inactive: bool = False) -> List[FoodItem]:
        """获取所有食品项"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            if include_inactive:
                cursor.execute('SELECT * FROM food_items ORDER BY expiry_date')
            else:
                cursor.execute('''
                    SELECT * FROM food_items WHERE status = ? ORDER BY expiry_date
                ''', (FoodStatus.ACTIVE.value,))
            return [self._row_to_food_item(row) for row in cursor.fetchall()]
    
    def get_food_items_by_category(self, category: str) -> List[FoodItem]:
        """按类别获取食品项"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT * FROM food_items 
                WHERE status = ? AND category = ?
                ORDER BY expiry_date
            ''', (FoodStatus.ACTIVE.value, category))
            return [self._row_to_food_item(row) for row in cursor.fetchall()]
    
    def get_about_to_expire_items(self, days: int = 7) -> List[FoodItem]:
        """获取即将过期的食品项"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            today = date.today().isoformat()
            cursor.execute('''
                SELECT * FROM food_items 
                WHERE status = ? AND expiry_date >= ?
                ORDER BY expiry_date
            ''', (FoodStatus.ACTIVE.value, today))
            
            items = [self._row_to_food_item(row) for row in cursor.fetchall()]
            return [item for item in items if 0 <= item.days_remaining <= days]
    
    def get_expired_items(self) -> List[FoodItem]:
        """获取已过期的食品项"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT * FROM food_items 
                WHERE status = ? AND expiry_date < date('now')
                ORDER BY expiry_date DESC
            ''', (FoodStatus.ACTIVE.value,))
            return [self._row_to_food_item(row) for row in cursor.fetchall()]
    
    def add_alert(self, alert: Alert) -> int:
        """添加预警"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO alerts (food_id, food_name, alert_level, days_remaining)
                VALUES (?, ?, ?, ?)
            ''', (alert.food_id, alert.food_name, alert.alert_level, alert.days_remaining))
            conn.commit()
            return cursor.lastrowid
    
    def get_unread_alerts(self) -> List[Dict[str, Any]]:
        """获取未读预警"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT * FROM alerts 
                WHERE is_read = 0 AND is_dismissed = 0
                ORDER BY created_at DESC
            ''')
            return [dict(row) for row in cursor.fetchall()]
    
    def mark_alert_read(self, alert_id: int) -> bool:
        """标记预警为已读"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('UPDATE alerts SET is_read = 1 WHERE id = ?', (alert_id,))
            conn.commit()
            return cursor.rowcount > 0
    
    def dismiss_alert(self, alert_id: int) -> bool:
        """忽略预警"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE alerts SET is_dismissed = 1, dismissed_at = CURRENT_TIMESTAMP 
                WHERE id = ?
            ''', (alert_id,))
            conn.commit()
            return cursor.rowcount > 0
    
    def add_consumption_record(self, food_id: int, action: str, quantity: float = 1.0, notes: str = ""):
        """添加消费记录"""
        food_item = self.get_food_item(food_id)
        if not food_item:
            return
        
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO consumption_history 
                (food_id, food_name, action, quantity, action_date, notes)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (food_id, food_item.name, action, quantity, date.today().isoformat(), notes))
            conn.commit()
    
    def get_statistics(self) -> Dict[str, Any]:
        """获取统计数据"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT COUNT(*) as total FROM food_items WHERE status = ?
            ''', (FoodStatus.ACTIVE.value,))
            total = cursor.fetchone()['total'] or 0
            
            cursor.execute('''
                SELECT COUNT(*) as expired FROM food_items 
                WHERE status = ? AND expiry_date < date('now')
            ''', (FoodStatus.ACTIVE.value,))
            expired = cursor.fetchone()['expired'] or 0
            
            cursor.execute('''
                SELECT COUNT(*) as about FROM food_items 
                WHERE status = ? AND expiry_date >= date('now') AND expiry_date <= date('now', '+7 days')
            ''', (FoodStatus.ACTIVE.value,))
            about_to_expire = cursor.fetchone()['about'] or 0
            
            cursor.execute('''
                SELECT category, COUNT(*) as count 
                FROM food_items 
                WHERE status = ?
                GROUP BY category
            ''', (FoodStatus.ACTIVE.value,))
            category_counts = {row['category']: row['count'] for row in cursor.fetchall()}
            
            return {
                'total_items': total,
                'expired_items': expired,
                'about_to_expire_items': about_to_expire,
                'category_distribution': category_counts,
            }
    
    def _row_to_food_item(self, row) -> FoodItem:
        """将数据库行转换为FoodItem对象"""
        return FoodItem.from_dict({
            'id': row['id'],
            'name': row['name'],
            'category': row['category'],
            'quantity': row['quantity'],
            'unit': row['unit'],
            'purchase_date': row['purchase_date'],
            'expiry_date': row['expiry_date'],
            'storage_condition': row['storage_condition'],
            'status': row['status'],
            'notes': row['notes'],
            'barcode': row['barcode'],
            'brand': row['brand'],
            'price': row['price'],
            'created_at': row['created_at'],
            'updated_at': row['updated_at'],
        })


db = DatabaseManager()
