#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
配置管理模块
"""

import os
from dataclasses import dataclass
from typing import Dict, List


@dataclass
class StorageCondition:
    """储存条件配置"""
    name: str
    description: str
    temperature_range: tuple
    shelf_life_factor: float
    humidity_range: tuple = (40, 70)


@dataclass
class AlertLevel:
    """预警级别配置"""
    level: str
    days_before: int
    priority: int
    color: str
    description: str


class AppConfig:
    """应用程序配置管理"""
    
    APP_NAME = "智能临期食品管家"
    APP_VERSION = "1.0.0"
    
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        
        self._base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self._data_dir = os.path.join(self._base_dir, 'data')
        self._config_dir = os.path.join(self._base_dir, 'config')
        
        self._init_directories()
        self._init_storage_conditions()
        self._init_alert_levels()
        self._init_ocr_config()
        self._init_recipe_config()
        
        self._initialized = True
    
    def _init_directories(self):
        """初始化必要的目录"""
        dirs_to_create = [
            self._data_dir,
            os.path.join(self._base_dir, 'logs'),
            os.path.join(self._base_dir, 'temp'),
        ]
        for directory in dirs_to_create:
            os.makedirs(directory, exist_ok=True)
    
    def _init_storage_conditions(self):
        """初始化储存条件配置"""
        self._storage_conditions: Dict[str, StorageCondition] = {
            'room_temp': StorageCondition(
                name='常温',
                description='一般室温储存',
                temperature_range=(15, 25),
                shelf_life_factor=1.0,
            ),
            'refrigerated': StorageCondition(
                name='冷藏',
                description='冰箱冷藏室',
                temperature_range=(0, 8),
                shelf_life_factor=1.5,
            ),
            'frozen': StorageCondition(
                name='冷冻',
                description='冰箱冷冻室',
                temperature_range=(-18, -10),
                shelf_life_factor=3.0,
            ),
            'cool_dry': StorageCondition(
                name='阴凉干燥',
                description='阴凉干燥处',
                temperature_range=(10, 20),
                humidity_range=(30, 50),
                shelf_life_factor=1.2,
            ),
        }
    
    def _init_alert_levels(self):
        """初始化预警级别配置"""
        self._alert_levels: List[AlertLevel] = [
            AlertLevel(
                level='expired',
                days_before=-1,
                priority=1,
                color='#FF0000',
                description='已过期',
            ),
            AlertLevel(
                level='critical',
                days_before=1,
                priority=2,
                color='#FF4444',
                description='即将过期（1天内）',
            ),
            AlertLevel(
                level='warning',
                days_before=3,
                priority=3,
                color='#FFA500',
                description='即将过期（3天内）',
            ),
            AlertLevel(
                level='notice',
                days_before=7,
                priority=4,
                color='#FFD700',
                description='即将过期（7天内）',
            ),
        ]
    
    def _init_ocr_config(self):
        """初始化OCR配置"""
        self._ocr_config = {
            'language': 'chi_sim+eng',
            'dpi': 300,
            'image_format': 'PNG',
            'min_confidence': 60,
        }
    
    def _init_recipe_config(self):
        """初始化食谱配置"""
        self._recipe_config = {
            'max_recommendations': 5,
            'min_ingredient_match': 2,
            'default_cuisine': '中式',
        }
    
    @property
    def base_dir(self):
        return self._base_dir
    
    @property
    def data_dir(self):
        return self._data_dir
    
    @property
    def db_path(self):
        return os.path.join(self._data_dir, 'food_manager.db')
    
    @property
    def storage_conditions(self):
        return self._storage_conditions
    
    @property
    def alert_levels(self):
        return sorted(self._alert_levels, key=lambda x: x.priority)
    
    @property
    def ocr_config(self):
        return self._ocr_config.copy()
    
    @property
    def recipe_config(self):
        return self._recipe_config.copy()
    
    def get_storage_condition(self, key: str) -> StorageCondition:
        """获取指定的储存条件"""
        return self._storage_conditions.get(key, self._storage_conditions['room_temp'])
    
    def get_alert_level(self, days_remaining: int) -> AlertLevel:
        """根据剩余天数获取预警级别"""
        if days_remaining < 0:
            return self._alert_levels[0]
        
        for level in self._alert_levels[1:]:
            if days_remaining <= level.days_before:
                return level
        
        return AlertLevel(
            level='normal',
            days_before=30,
            priority=5,
            color='#00AA00',
            description='正常',
        )


config = AppConfig()
