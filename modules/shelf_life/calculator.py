#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
保质期计算器模块
根据储存条件动态计算剩余安全食用期
"""

from datetime import date, timedelta
from typing import Dict, Optional, List
from dataclasses import dataclass
from enum import Enum


class StorageCondition(Enum):
    """储存条件类型"""
    ROOM_TEMP = "room_temp"
    REFRIGERATED = "refrigerated"
    FROZEN = "frozen"
    COOL_DRY = "cool_dry"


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
    FROZEN_FOOD = "冷冻食品"
    CANNED = "罐头食品"
    OTHER = "其他"


@dataclass
class StorageRule:
    """储存规则"""
    condition: str
    min_temp: float
    max_temp: float
    humidity_low: float
    humidity_high: float
    shelf_life_factor: float
    description: str


@dataclass
class ShelfLifeResult:
    """保质期计算结果"""
    original_expiry_date: date
    adjusted_expiry_date: date
    days_remaining: int
    adjusted_days_remaining: int
    storage_condition: str
    is_safe: bool
    risk_level: str
    recommendations: List[str]


class ShelfLifeCalculator:
    """保质期计算器"""
    
    def __init__(self):
        self._storage_rules = self._init_storage_rules()
        self._category_defaults = self._init_category_defaults()
        self._risk_factors = self._init_risk_factors()
    
    def _init_storage_rules(self) -> Dict[str, StorageRule]:
        """初始化储存规则"""
        return {
            'room_temp': StorageRule(
                condition='room_temp',
                min_temp=15.0,
                max_temp=25.0,
                humidity_low=40.0,
                humidity_high=70.0,
                shelf_life_factor=1.0,
                description='常温储存（15-25°C）'
            ),
            'refrigerated': StorageRule(
                condition='refrigerated',
                min_temp=0.0,
                max_temp=8.0,
                humidity_low=60.0,
                humidity_high=90.0,
                shelf_life_factor=1.5,
                description='冷藏储存（0-8°C）'
            ),
            'frozen': StorageRule(
                condition='frozen',
                min_temp=-18.0,
                max_temp=-10.0,
                humidity_low=30.0,
                humidity_high=50.0,
                shelf_life_factor=3.0,
                description='冷冻储存（-18至-10°C）'
            ),
            'cool_dry': StorageRule(
                condition='cool_dry',
                min_temp=10.0,
                max_temp=20.0,
                humidity_low=30.0,
                humidity_high=50.0,
                shelf_life_factor=1.2,
                description='阴凉干燥储存（10-20°C）'
            ),
        }
    
    def _init_category_defaults(self) -> Dict[str, Dict]:
        """初始化类别默认配置"""
        return {
            '水果': {
                'default_shelf_life': 7,
                'best_storage': 'refrigerated',
                'room_temp_days': 3,
                'refrigerated_days': 7,
                'risky_after': 10,
            },
            '蔬菜': {
                'default_shelf_life': 5,
                'best_storage': 'refrigerated',
                'room_temp_days': 2,
                'refrigerated_days': 7,
                'risky_after': 8,
            },
            '肉类': {
                'default_shelf_life': 3,
                'best_storage': 'frozen',
                'room_temp_days': 0,
                'refrigerated_days': 3,
                'frozen_days': 90,
                'risky_after': 5,
            },
            '海鲜': {
                'default_shelf_life': 2,
                'best_storage': 'frozen',
                'room_temp_days': 0,
                'refrigerated_days': 2,
                'frozen_days': 180,
                'risky_after': 4,
            },
            '乳制品': {
                'default_shelf_life': 14,
                'best_storage': 'refrigerated',
                'room_temp_days': 1,
                'refrigerated_days': 14,
                'risky_after': 21,
            },
            '谷物': {
                'default_shelf_life': 90,
                'best_storage': 'cool_dry',
                'room_temp_days': 60,
                'cool_dry_days': 180,
                'risky_after': 365,
            },
            '烘焙食品': {
                'default_shelf_life': 5,
                'best_storage': 'room_temp',
                'room_temp_days': 5,
                'refrigerated_days': 7,
                'risky_after': 10,
            },
            '零食': {
                'default_shelf_life': 180,
                'best_storage': 'cool_dry',
                'room_temp_days': 180,
                'cool_dry_days': 270,
                'risky_after': 365,
            },
            '饮料': {
                'default_shelf_life': 180,
                'best_storage': 'room_temp',
                'room_temp_days': 180,
                'refrigerated_days': 270,
                'risky_after': 365,
            },
            '调料': {
                'default_shelf_life': 365,
                'best_storage': 'cool_dry',
                'room_temp_days': 365,
                'cool_dry_days': 730,
                'risky_after': 1095,
            },
            '冷冻食品': {
                'default_shelf_life': 180,
                'best_storage': 'frozen',
                'frozen_days': 180,
                'refrigerated_days': 2,
                'risky_after': 270,
            },
            '罐头食品': {
                'default_shelf_life': 730,
                'best_storage': 'cool_dry',
                'room_temp_days': 730,
                'cool_dry_days': 1095,
                'risky_after': 1460,
            },
            '其他': {
                'default_shelf_life': 30,
                'best_storage': 'room_temp',
                'room_temp_days': 30,
                'risky_after': 60,
            },
        }
    
    def _init_risk_factors(self) -> Dict[str, Dict]:
        """初始化风险因素"""
        return {
            'high_risk_categories': ['肉类', '海鲜', '乳制品'],
            'perishable_categories': ['水果', '蔬菜', '烘焙食品'],
            'stable_categories': ['谷物', '零食', '饮料', '调料', '罐头食品'],
        }
    
    def calculate(
        self,
        original_expiry_date: date,
        purchase_date: date,
        storage_condition: str,
        category: str = '其他',
        actual_temperature: Optional[float] = None,
        actual_humidity: Optional[float] = None,
    ) -> ShelfLifeResult:
        """
        计算调整后的保质期
        
        Args:
            original_expiry_date: 原始保质期
            purchase_date: 购买日期
            storage_condition: 储存条件
            category: 食品类别
            actual_temperature: 实际温度（可选）
            actual_humidity: 实际湿度（可选）
        
        Returns:
            ShelfLifeResult: 计算结果
        """
        original_days = (original_expiry_date - purchase_date).days
        today = date.today()
        days_since_purchase = (today - purchase_date).days
        original_remaining = (original_expiry_date - today).days
        
        rule = self._storage_rules.get(storage_condition, self._storage_rules['room_temp'])
        category_config = self._category_defaults.get(category, self._category_defaults['其他'])
        
        adjustment_factor = rule.shelf_life_factor
        
        if actual_temperature is not None:
            temp_factor = self._calculate_temperature_factor(
                actual_temperature, 
                rule.min_temp, 
                rule.max_temp,
                category
            )
            adjustment_factor *= temp_factor
        
        if actual_humidity is not None:
            humidity_factor = self._calculate_humidity_factor(
                actual_humidity,
                rule.humidity_low,
                rule.humidity_high
            )
            adjustment_factor *= humidity_factor
        
        adjusted_total_days = max(1, int(original_days * adjustment_factor))
        adjusted_expiry_date = purchase_date + timedelta(days=adjusted_total_days)
        
        adjusted_remaining = (adjusted_expiry_date - today).days
        
        risk_level, is_safe, recommendations = self._assess_risk(
            adjusted_remaining,
            category,
            storage_condition,
            actual_temperature,
            actual_humidity
        )
        
        return ShelfLifeResult(
            original_expiry_date=original_expiry_date,
            adjusted_expiry_date=adjusted_expiry_date,
            days_remaining=original_remaining,
            adjusted_days_remaining=adjusted_remaining,
            storage_condition=storage_condition,
            is_safe=is_safe,
            risk_level=risk_level,
            recommendations=recommendations,
        )
    
    def _calculate_temperature_factor(
        self,
        actual_temp: float,
        min_temp: float,
        max_temp: float,
        category: str
    ) -> float:
        """计算温度影响因子"""
        if min_temp <= actual_temp <= max_temp:
            return 1.0
        
        if actual_temp < min_temp:
            if category in ['肉类', '海鲜', '乳制品']:
                return 1.1
            return 1.05
        
        temp_diff = actual_temp - max_temp
        
        if category in ['肉类', '海鲜', '乳制品']:
            return max(0.3, 1.0 - temp_diff * 0.1)
        elif category in ['水果', '蔬菜', '烘焙食品']:
            return max(0.5, 1.0 - temp_diff * 0.08)
        else:
            return max(0.7, 1.0 - temp_diff * 0.05)
    
    def _calculate_humidity_factor(
        self,
        actual_humidity: float,
        min_humidity: float,
        max_humidity: float
    ) -> float:
        """计算湿度影响因子"""
        if min_humidity <= actual_humidity <= max_humidity:
            return 1.0
        
        if actual_humidity < min_humidity:
            return 0.95
        
        humidity_diff = actual_humidity - max_humidity
        return max(0.8, 1.0 - humidity_diff * 0.03)
    
    def _assess_risk(
        self,
        days_remaining: int,
        category: str,
        storage_condition: str,
        actual_temp: Optional[float],
        actual_humidity: Optional[float]
    ) -> tuple:
        """评估风险等级"""
        recommendations = []
        
        if days_remaining < 0:
            risk_level = 'danger'
            is_safe = False
            recommendations = [
                '食品已过期，建议立即丢弃',
                '过期食品可能滋生有害细菌',
                '请勿食用过期食品'
            ]
        elif days_remaining <= 1:
            risk_level = 'critical'
            is_safe = True
            recommendations = [
                '食品即将过期，请尽快食用',
                '建议在1天内食用完毕',
                '检查食品外观和气味是否正常'
            ]
        elif days_remaining <= 3:
            risk_level = 'warning'
            is_safe = True
            recommendations = [
                '食品即将过期，建议近期食用',
                '可考虑使用该食材烹饪',
                '检查储存条件是否合适'
            ]
        elif days_remaining <= 7:
            risk_level = 'notice'
            is_safe = True
            recommendations = [
                '食品保质期剩余一周左右',
                '建议制定食用计划',
                '定期检查食品状态'
            ]
        else:
            risk_level = 'normal'
            is_safe = True
            recommendations = [
                '食品保质期充足',
                '请保持当前储存条件',
                '定期检查保质期'
            ]
        
        category_config = self._category_defaults.get(category, self._category_defaults['其他'])
        best_storage = category_config.get('best_storage', 'room_temp')
        
        if storage_condition != best_storage:
            storage_names = {
                'room_temp': '常温',
                'refrigerated': '冷藏',
                'frozen': '冷冻',
                'cool_dry': '阴凉干燥',
            }
            recommendations.append(
                f'建议将{category}储存在{storage_names.get(best_storage, "合适")}条件下'
            )
        
        if actual_temp is not None:
            if category in ['肉类', '海鲜', '乳制品'] and actual_temp > 10:
                recommendations.append('高风险食品建议冷藏或冷冻保存')
        
        return risk_level, is_safe, recommendations
    
    def get_recommended_storage(self, category: str) -> str:
        """获取推荐的储存条件"""
        category_config = self._category_defaults.get(category, self._category_defaults['其他'])
        return category_config.get('best_storage', 'room_temp')
    
    def get_storage_conditions(self) -> Dict[str, StorageRule]:
        """获取所有储存条件"""
        return self._storage_rules.copy()
    
    def get_category_config(self, category: str) -> Dict:
        """获取类别配置"""
        return self._category_defaults.get(category, self._category_defaults['其他']).copy()
    
    def estimate_expiry_date(
        self,
        purchase_date: date,
        category: str,
        storage_condition: str
    ) -> date:
        """根据类别和储存条件估算保质期"""
        category_config = self._category_defaults.get(category, self._category_defaults['其他'])
        
        days_key = f'{storage_condition}_days'
        if days_key in category_config:
            days = category_config[days_key]
        else:
            days = category_config.get('default_shelf_life', 30)
        
        rule = self._storage_rules.get(storage_condition, self._storage_rules['room_temp'])
        days = int(days * rule.shelf_life_factor)
        
        return purchase_date + timedelta(days=days)


shelf_life_calculator = ShelfLifeCalculator()
