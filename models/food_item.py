#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
食品数据模型
"""

from dataclasses import dataclass, field
from datetime import datetime, date
from typing import Optional
from enum import Enum


class FoodCategory(Enum):
    """食品类别"""
    FRUITS = "水果"
    VEGETABLES = "蔬菜"
    MEAT = "肉类"
    SEAFOOD = "海鲜"
    DAIRY = "乳制品"
    GRAINS = "谷物"
    BAKED = "烘焙食品"
    SNACKS = "零食"
    BEVERAGES = "饮料"
    SEASONINGS = "调料"
    FROZEN = "冷冻食品"
    CANNED = "罐头食品"
    OTHER = "其他"


class FoodStatus(Enum):
    """食品状态"""
    ACTIVE = "正常"
    CONSUMED = "已食用"
    DISCARDED = "已丢弃"
    EXPIRED = "已过期"


@dataclass
class FoodItem:
    """食品数据模型"""
    
    id: Optional[int] = None
    name: str = ""
    category: FoodCategory = FoodCategory.OTHER
    quantity: float = 1.0
    unit: str = "个"
    purchase_date: date = field(default_factory=date.today)
    expiry_date: date = field(default_factory=date.today)
    storage_condition: str = "room_temp"
    status: FoodStatus = FoodStatus.ACTIVE
    notes: str = ""
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    
    barcode: Optional[str] = None
    brand: Optional[str] = None
    price: Optional[float] = None
    
    @property
    def days_remaining(self) -> int:
        """计算剩余天数"""
        today = date.today()
        delta = self.expiry_date - today
        return delta.days
    
    @property
    def is_expired(self) -> bool:
        """判断是否过期"""
        return self.days_remaining < 0
    
    @property
    def is_about_to_expire(self) -> bool:
        """判断是否即将过期（7天内）"""
        return 0 <= self.days_remaining <= 7
    
    @property
    def days_since_purchase(self) -> int:
        """计算购买后天数"""
        today = date.today()
        delta = today - self.purchase_date
        return delta.days
    
    @property
    def shelf_life_days(self) -> int:
        """计算保质期总天数"""
        delta = self.expiry_date - self.purchase_date
        return max(0, delta.days)
    
    @property
    def usage_ratio(self) -> float:
        """计算已使用比例"""
        if self.shelf_life_days == 0:
            return 1.0
        return min(1.0, self.days_since_purchase / self.shelf_life_days)
    
    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            'id': self.id,
            'name': self.name,
            'category': self.category.value,
            'quantity': self.quantity,
            'unit': self.unit,
            'purchase_date': self.purchase_date.isoformat() if self.purchase_date else None,
            'expiry_date': self.expiry_date.isoformat() if self.expiry_date else None,
            'storage_condition': self.storage_condition,
            'status': self.status.value,
            'notes': self.notes,
            'barcode': self.barcode,
            'brand': self.brand,
            'price': self.price,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> 'FoodItem':
        """从字典创建实例"""
        purchase_date = None
        if data.get('purchase_date'):
            if isinstance(data['purchase_date'], str):
                purchase_date = date.fromisoformat(data['purchase_date'])
            else:
                purchase_date = data['purchase_date']
        
        expiry_date = None
        if data.get('expiry_date'):
            if isinstance(data['expiry_date'], str):
                expiry_date = date.fromisoformat(data['expiry_date'])
            else:
                expiry_date = data['expiry_date']
        
        created_at = None
        if data.get('created_at'):
            if isinstance(data['created_at'], str):
                created_at = datetime.fromisoformat(data['created_at'])
            else:
                created_at = data['created_at']
        
        updated_at = None
        if data.get('updated_at'):
            if isinstance(data['updated_at'], str):
                updated_at = datetime.fromisoformat(data['updated_at'])
            else:
                updated_at = data['updated_at']
        
        category = FoodCategory.OTHER
        if data.get('category'):
            try:
                category = FoodCategory(data['category'])
            except ValueError:
                pass
        
        status = FoodStatus.ACTIVE
        if data.get('status'):
            try:
                status = FoodStatus(data['status'])
            except ValueError:
                pass
        
        return cls(
            id=data.get('id'),
            name=data.get('name', ''),
            category=category,
            quantity=data.get('quantity', 1.0),
            unit=data.get('unit', '个'),
            purchase_date=purchase_date or date.today(),
            expiry_date=expiry_date or date.today(),
            storage_condition=data.get('storage_condition', 'room_temp'),
            status=status,
            notes=data.get('notes', ''),
            barcode=data.get('barcode'),
            brand=data.get('brand'),
            price=data.get('price'),
            created_at=created_at or datetime.now(),
            updated_at=updated_at or datetime.now(),
        )


@dataclass
class Alert:
    """预警数据模型"""
    
    id: Optional[int] = None
    food_id: int = 0
    food_name: str = ""
    alert_level: str = "warning"
    days_remaining: int = 0
    is_read: bool = False
    is_dismissed: bool = False
    created_at: datetime = field(default_factory=datetime.now)
    dismissed_at: Optional[datetime] = None
    
    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            'id': self.id,
            'food_id': self.food_id,
            'food_name': self.food_name,
            'alert_level': self.alert_level,
            'days_remaining': self.days_remaining,
            'is_read': self.is_read,
            'is_dismissed': self.is_dismissed,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'dismissed_at': self.dismissed_at.isoformat() if self.dismissed_at else None,
        }
