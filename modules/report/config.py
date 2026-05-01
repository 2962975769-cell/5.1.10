#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
报告模块配置常量
集中管理所有硬编码的配置项，提高可维护性
"""

from typing import List, Dict, Any, Tuple
from dataclasses import dataclass, field


@dataclass
class ExpirationInterval:
    """过期时间间隔配置"""
    label: str
    min_days: int
    max_days: int


@dataclass
class ChartConfig:
    """图表配置"""
    dpi: int = 100
    figure_size: Tuple[float, float] = (8, 6)
    bar_figure_size: Tuple[float, float] = (10, 6)
    pie_figure_size: Tuple[float, float] = (12, 5)
    font_size: int = 10
    title_font_size: int = 13
    axis_label_font_size: int = 11
    annotation_font_size: int = 10
    edge_color: str = 'white'
    edge_linewidth: int = 1


@dataclass
class ColorConfig:
    """颜色配置"""
    
    expiration_colors: List[str] = field(default_factory=lambda: [
        '#FF4444',
        '#FF6B6B',
        '#FFA500',
        '#FFD700',
        '#90EE90',
        '#87CEEB',
        '#9370DB',
    ])
    
    waste_colors: Dict[str, List[str]] = field(default_factory=lambda: {
        'count': ['#4CAF50', '#FF6B6B'],
        'value': ['#2196F3', '#FF9800'],
    })
    
    status_colors: Dict[str, str] = field(default_factory=lambda: {
        'success': '#00AA00',
        'warning': '#FFA500',
        'error': '#FF4444',
        'info': '#4A90D9',
        'normal': '#333333',
    })
    
    chart_facecolor: str = 'white'


@dataclass
class FontConfig:
    """字体配置"""
    
    font_families: List[str] = field(default_factory=lambda: [
        'SimHei',
        'Microsoft YaHei',
        'Arial Unicode MS',
    ])
    
    title_font_weight: str = 'bold'
    axes_unicode_minus: bool = False
    
    text_report_font: str = 'Consolas'
    text_report_encoding: str = 'utf-8'


@dataclass
class ReportConfig:
    """报告格式配置"""
    
    section_separator: str = '-' * 60
    title_separator: str = '=' * 60
    indent: str = '  '
    
    report_title: str = '智能临期食品管家 - 消费分析报告'
    period_label: str = '统计周期'
    
    sections: Dict[str, str] = field(default_factory=lambda: {
        'inventory': '一、库存概览',
        'category': '二、类别分布',
        'expiration': '三、保质期时间分布',
        'waste': '四、浪费统计',
        'spending': '五、消费分析',
        'recommendations': '六、建议',
    })
    
    inventory_labels: Dict[str, str] = field(default_factory=lambda: {
        'total': '总食品数量',
        'active': '当前库存',
        'expired': '已过期',
        'consumed': '已食用',
        'discarded': '已丢弃',
    })
    
    waste_labels: Dict[str, str] = field(default_factory=lambda: {
        'total': '期间购入',
        'wasted_count': '浪费数量',
        'wasted_value': '浪费价值',
    })
    
    spending_labels: Dict[str, str] = field(default_factory=lambda: {
        'total': '期间总支出',
        'count': '购买商品数',
        'avg_price': '平均单价',
        'weekly': '本周支出',
    })
    
    generated_at_label: str = '报告生成时间'
    time_format: str = '%Y-%m-%d %H:%M:%S'
    date_format: str = '%Y-%m-%d'


@dataclass
class RecommendationConfig:
    """建议生成配置"""
    
    high_risk_categories: List[str] = field(default_factory=lambda: [
        '肉类',
        '海鲜',
        '乳制品',
    ])
    
    high_risk_threshold: int = 3
    large_inventory_threshold: int = 20
    urgent_days_threshold: int = 3
    urgent_display_count: int = 3
    
    messages: Dict[str, str] = field(default_factory=lambda: {
        'expired': '当前有 {count} 件食品已过期，建议及时清理并检查储存条件。',
        'urgent': '有 {count} 件食品即将过期（{names}等），建议优先食用或用于烹饪。',
        'high_risk': '{category}类食品库存较多（{count}件），请注意冷藏/冷冻储存，避免变质浪费。',
        'large_inventory': '当前库存较多（{count}件），建议减少采购频率，按需购买以避免浪费。',
        'good_status': '当前食品管理状况良好，继续保持定期检查和合理储存的习惯。',
    })


@dataclass
class CalculationConfig:
    """计算配置"""
    
    rounding_decimals: int = 4
    percentage_decimals: int = 1
    value_rounding_decimals: int = 2
    
    weeks_in_period: int = 7
    
    default_period_days: int = 30


@dataclass
class ChartTypeConfig:
    """图表类型配置"""
    
    chart_types: Dict[str, str] = field(default_factory=lambda: {
        'category': 'category_chart.png',
        'expiration': 'expiration_chart.png',
        'waste': 'waste_chart.png',
    })
    
    chart_titles: Dict[str, str] = field(default_factory=lambda: {
        'category': '食品类别分布',
        'expiration': '保质期时间分布',
        'waste_count': '食品消耗分布（按数量）',
        'waste_value': '食品消耗分布（按价值）',
    })
    
    chart_labels: Dict[str, Dict[str, str]] = field(default_factory=lambda: {
        'category': {'x': '数量', 'y': '类别'},
        'expiration': {'y': '数量'},
        'waste': {
            'count_labels': ['已食用', '浪费'],
            'value_labels': ['已食用价值', '浪费价值'],
        },
    })


class ReportModuleConfig:
    """报告模块配置管理器"""
    
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        
        self._expiration_intervals = self._create_expiration_intervals()
        self._chart_config = ChartConfig()
        self._color_config = ColorConfig()
        self._font_config = FontConfig()
        self._report_config = ReportConfig()
        self._recommendation_config = RecommendationConfig()
        self._calculation_config = CalculationConfig()
        self._chart_type_config = ChartTypeConfig()
        
        self._initialized = True
    
    def _create_expiration_intervals(self) -> List[ExpirationInterval]:
        """创建过期时间间隔配置"""
        return [
            ExpirationInterval(label='已过期', min_days=-999, max_days=-1),
            ExpirationInterval(label='1天内', min_days=0, max_days=1),
            ExpirationInterval(label='2-3天', min_days=2, max_days=3),
            ExpirationInterval(label='4-7天', min_days=4, max_days=7),
            ExpirationInterval(label='8-14天', min_days=8, max_days=14),
            ExpirationInterval(label='15-30天', min_days=15, max_days=30),
            ExpirationInterval(label='30天以上', min_days=31, max_days=999),
        ]
    
    @property
    def expiration_intervals(self) -> List[ExpirationInterval]:
        return self._expiration_intervals
    
    @property
    def chart(self) -> ChartConfig:
        return self._chart_config
    
    @property
    def colors(self) -> ColorConfig:
        return self._color_config
    
    @property
    def fonts(self) -> FontConfig:
        return self._font_config
    
    @property
    def report(self) -> ReportConfig:
        return self._report_config
    
    @property
    def recommendations(self) -> RecommendationConfig:
        return self._recommendation_config
    
    @property
    def calculation(self) -> CalculationConfig:
        return self._calculation_config
    
    @property
    def chart_types(self) -> ChartTypeConfig:
        return self._chart_type_config


report_config = ReportModuleConfig()
