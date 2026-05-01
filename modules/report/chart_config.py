#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
图表渲染配置模块 - 策略模式配置
完全解耦配置与逻辑，支持新增图表类型无需修改核心渲染逻辑
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional, Callable, Tuple
from enum import Enum


class ChartType(Enum):
    """图表类型枚举"""
    CATEGORY = 'category'
    EXPIRATION = 'expiration'
    WASTE = 'waste'
    CUSTOM = 'custom'


@dataclass
class ChartDimensions:
    """图表尺寸配置"""
    figure_width: float = 8.0
    figure_height: float = 6.0
    dpi: int = 100
    
    @property
    def figure_size(self) -> Tuple[float, float]:
        return (self.figure_width, self.figure_height)


@dataclass
class ChartTextConfig:
    """图表文本配置"""
    title: str = ""
    xlabel: str = ""
    ylabel: str = ""
    title_fontsize: int = 13
    axis_label_fontsize: int = 11
    annotation_fontsize: int = 10
    tick_label_fontsize: int = 10
    title_fontweight: str = 'bold'
    title_pad: int = 15


@dataclass
class ChartStyleConfig:
    """图表样式配置"""
    colors: List[str] = field(default_factory=lambda: ['#1f77b4', '#ff7f0e', '#2ca02c'])
    edge_color: str = 'white'
    edge_linewidth: int = 1
    show_spines: Dict[str, bool] = field(
        default_factory=lambda: {'top': False, 'right': False, 'left': True, 'bottom': True}
    )
    alpha: float = 1.0
    bar_width: float = 0.8
    pie_startangle: int = 90
    pie_autopct: str = '%1.1f%%'
    legend_position: str = 'best'


@dataclass
class ChartFileConfig:
    """图表文件配置"""
    file_extension: str = '.png'
    file_name_template: str = '{chart_type}_chart'
    facecolor: str = 'white'
    bbox_inches: str = 'tight'
    pad_inches: float = 0.1
    save_kwargs: Dict[str, Any] = field(default_factory=dict)
    
    def generate_filename(self, chart_type: str, **kwargs) -> str:
        """
        生成文件名
        
        Args:
            chart_type: 图表类型
            **kwargs: 额外参数
        
        Returns:
            str: 生成的文件名（不含扩展名）
        """
        filename = self.file_name_template.format(chart_type=chart_type, **kwargs)
        return f"{filename}{self.file_extension}"


@dataclass
class ChartRenderConfig:
    """
    完整的图表渲染配置
    所有配置集中管理，新增图表类型只需创建新的配置实例
    """
    chart_type: ChartType = ChartType.CUSTOM
    chart_name: str = "Custom Chart"
    
    dimensions: ChartDimensions = field(default_factory=ChartDimensions)
    text: ChartTextConfig = field(default_factory=ChartTextConfig)
    style: ChartStyleConfig = field(default_factory=ChartStyleConfig)
    file: ChartFileConfig = field(default_factory=ChartFileConfig)
    
    data_transformer: Optional[Callable[[Any], Dict[str, Any]]] = None
    validate_data: Optional[Callable[[Any], Tuple[bool, str]]] = None
    
    def transform_data(self, data: Any) -> Dict[str, Any]:
        """
        转换数据为渲染所需格式
        
        Args:
            data: 原始数据
        
        Returns:
            Dict[str, Any]: 转换后的数据
        """
        if self.data_transformer:
            return self.data_transformer(data)
        return data if isinstance(data, dict) else {'data': data}
    
    def validate(self, data: Any) -> Tuple[bool, str]:
        """
        验证数据是否有效
        
        Args:
            data: 待验证的数据
        
        Returns:
            Tuple[bool, str]: (是否有效, 错误信息)
        """
        if self.validate_data:
            return self.validate_data(data)
        
        if data is None:
            return False, "数据为空"
        
        if isinstance(data, dict) and not data:
            return False, "数据字典为空"
        
        if isinstance(data, list) and not data:
            return False, "数据列表为空"
        
        return True, ""


class IChartRenderStrategy(ABC):
    """
    图表渲染策略接口
    策略模式：定义渲染算法的接口
    
    设计原则：
    1. 开闭原则：对扩展开放，对修改关闭
    2. 单一职责：每个策略只负责一种图表的渲染
    3. 依赖倒置：依赖抽象，不依赖具体实现
    """
    
    @property
    @abstractmethod
    def config(self) -> ChartRenderConfig:
        """获取图表配置"""
        pass
    
    @abstractmethod
    def render(
        self,
        data: Any,
        figure,
        ax,
        config: Optional[ChartRenderConfig] = None,
    ) -> bool:
        """
        渲染图表
        
        Args:
            data: 图表数据
            figure: matplotlib Figure对象
            ax: matplotlib Axes对象（或Axes列表）
            config: 可选的配置覆盖
        
        Returns:
            bool: 渲染是否成功
        """
        pass
    
    @abstractmethod
    def validate_data(self, data: Any) -> Tuple[bool, str]:
        """
        验证数据是否适合此策略
        
        Args:
            data: 待验证的数据
        
        Returns:
            Tuple[bool, str]: (是否有效, 错误信息)
        """
        pass
    
    def prepare_axes(self, figure, config: Optional[ChartRenderConfig] = None):
        """
        准备Axes对象
        单图表默认创建一个Axes，多图表可重写此方法
        
        Args:
            figure: matplotlib Figure对象
            config: 配置
        
        Returns:
            Axes或Axes列表
        """
        cfg = config or self.config
        return figure.add_subplot(111)


class CategoryChartStrategy(IChartRenderStrategy):
    """
    类别分布图渲染策略
    水平柱状图展示各类别数量
    """
    
    def __init__(self):
        self._config = ChartRenderConfig(
            chart_type=ChartType.CATEGORY,
            chart_name="食品类别分布",
            dimensions=ChartDimensions(figure_width=8.0, figure_height=6.0),
            text=ChartTextConfig(
                title="食品类别分布",
                xlabel="数量",
                ylabel="类别",
            ),
            style=ChartStyleConfig(
                colors=['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd', 
                        '#8c564b', '#e377c2', '#7f7f7f', '#bcbd22', '#17becf'],
            ),
            file=ChartFileConfig(
                file_name_template='{chart_type}_chart',
            ),
        )
    
    @property
    def config(self) -> ChartRenderConfig:
        return self._config
    
    def validate_data(self, data: Any) -> Tuple[bool, str]:
        if data is None:
            return False, "类别分布数据为空"
        
        if not isinstance(data, dict):
            return False, f"类别分布数据类型错误，期望dict，实际{type(data)}"
        
        if not data:
            return False, "类别分布数据为空字典"
        
        return True, ""
    
    def render(
        self,
        data: Any,
        figure,
        ax,
        config: Optional[ChartRenderConfig] = None,
    ) -> bool:
        """
        渲染类别分布水平柱状图
        
        Args:
            data: 类别分布字典 {类别名称: 数量}
            figure: matplotlib Figure
            ax: matplotlib Axes
            config: 可选配置覆盖
        """
        import matplotlib.pyplot as plt
        import matplotlib as mpl
        
        cfg = config or self._config
        text_cfg = cfg.text
        style_cfg = cfg.style
        
        categories = list(data.keys())
        counts = list(data.values())
        
        colors = plt.cm.Set3(range(len(categories))) if len(categories) > len(style_cfg.colors) else style_cfg.colors
        
        bars = ax.barh(
            categories,
            counts,
            color=colors[:len(categories)],
            edgecolor=style_cfg.edge_color,
            linewidth=style_cfg.edge_linewidth,
        )
        
        for bar in bars:
            width = bar.get_width()
            ax.text(
                width + 0.1,
                bar.get_y() + bar.get_height() / 2,
                f'{int(width)}',
                va='center',
                fontsize=text_cfg.annotation_fontsize,
            )
        
        ax.set_xlabel(text_cfg.xlabel, fontsize=text_cfg.axis_label_fontsize)
        ax.set_ylabel(text_cfg.ylabel, fontsize=text_cfg.axis_label_fontsize)
        ax.set_title(
            text_cfg.title,
            fontsize=text_cfg.title_fontsize,
            fontweight=text_cfg.title_fontweight,
            pad=text_cfg.title_pad,
        )
        
        for spine_name, visible in style_cfg.show_spines.items():
            if spine_name in ax.spines:
                ax.spines[spine_name].set_visible(visible)
        
        return True


class ExpirationChartStrategy(IChartRenderStrategy):
    """
    保质期时间线图渲染策略
    柱状图展示各时间段的食品数量
    """
    
    def __init__(self):
        self._config = ChartRenderConfig(
            chart_type=ChartType.EXPIRATION,
            chart_name="保质期时间分布",
            dimensions=ChartDimensions(figure_width=10.0, figure_height=6.0),
            text=ChartTextConfig(
                title="保质期时间分布",
                ylabel="数量",
            ),
            style=ChartStyleConfig(
                colors=['#FF4444', '#FF6B6B', '#FFA500', '#FFD700', 
                        '#90EE90', '#87CEEB', '#9370DB'],
            ),
            file=ChartFileConfig(
                file_name_template='{chart_type}_chart',
            ),
        )
    
    @property
    def config(self) -> ChartRenderConfig:
        return self._config
    
    def validate_data(self, data: Any) -> Tuple[bool, str]:
        if data is None:
            return False, "过期时间线数据为空"
        
        if not isinstance(data, list):
            return False, f"过期时间线数据类型错误，期望list，实际{type(data)}"
        
        return True, ""
    
    def render(
        self,
        data: Any,
        figure,
        ax,
        config: Optional[ChartRenderConfig] = None,
    ) -> bool:
        """
        渲染保质期时间线柱状图
        
        Args:
            data: 时间线列表 [{'label': ..., 'count': ...}, ...]
            figure: matplotlib Figure
            ax: matplotlib Axes
            config: 可选配置覆盖
        """
        cfg = config or self._config
        text_cfg = cfg.text
        style_cfg = cfg.style
        
        labels = [item.get('label', f'区间{i}') for i, item in enumerate(data)]
        counts = [item.get('count', 0) for item in data]
        
        colors = style_cfg.colors[:len(labels)] if len(labels) <= len(style_cfg.colors) else style_cfg.colors
        
        bars = ax.bar(
            labels,
            counts,
            color=colors,
            edgecolor=style_cfg.edge_color,
            linewidth=style_cfg.edge_linewidth,
        )
        
        for i, bar in enumerate(bars):
            height = bar.get_height()
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                height + 0.2,
                f'{int(height)}',
                ha='center',
                fontsize=text_cfg.annotation_fontsize,
            )
        
        ax.set_ylabel(text_cfg.ylabel, fontsize=text_cfg.axis_label_fontsize)
        ax.set_title(
            text_cfg.title,
            fontsize=text_cfg.title_fontsize,
            fontweight=text_cfg.title_fontweight,
            pad=text_cfg.title_pad,
        )
        
        for spine_name, visible in style_cfg.show_spines.items():
            if spine_name in ax.spines:
                ax.spines[spine_name].set_visible(visible)
        
        for label in ax.get_xticklabels():
            label.set_rotation(45)
            label.set_ha('right')
        
        return True


class WasteChartStrategy(IChartRenderStrategy):
    """
    浪费统计图渲染策略
    双饼图展示数量和价值分布
    """
    
    def __init__(self):
        self._config = ChartRenderConfig(
            chart_type=ChartType.WASTE,
            chart_name="食品消耗分布",
            dimensions=ChartDimensions(figure_width=12.0, figure_height=5.0),
            text=ChartTextConfig(
                title="食品消耗分布",
                title_fontsize=12,
            ),
            style=ChartStyleConfig(
                colors=['#4CAF50', '#FF6B6B'],
            ),
            file=ChartFileConfig(
                file_name_template='{chart_type}_chart',
            ),
        )
        
        self._count_colors = ['#4CAF50', '#FF6B6B']
        self._value_colors = ['#2196F3', '#FF9800']
        self._count_labels = ['已食用', '浪费']
        self._value_labels = ['已食用价值', '浪费价值']
        self._count_title = '食品消耗分布（按数量）'
        self._value_title = '食品消耗分布（按价值）'
    
    @property
    def config(self) -> ChartRenderConfig:
        return self._config
    
    def validate_data(self, data: Any) -> Tuple[bool, str]:
        if data is None:
            return False, "浪费统计数据为空"
        
        if not isinstance(data, dict):
            return False, f"浪费统计数据类型错误，期望dict，实际{type(data)}"
        
        required_keys = ['total_count', 'wasted_count', 'total_value', 'wasted_value']
        for key in required_keys:
            if key not in data:
                return False, f"浪费统计数据缺少必需字段: {key}"
        
        return True, ""
    
    def prepare_axes(self, figure, config: Optional[ChartRenderConfig] = None):
        """
        双饼图需要创建两个Axes
        """
        ax1 = figure.add_subplot(121)
        ax2 = figure.add_subplot(122)
        return [ax1, ax2]
    
    def render(
        self,
        data: Any,
        figure,
        ax,
        config: Optional[ChartRenderConfig] = None,
    ) -> bool:
        """
        渲染双饼图
        
        Args:
            data: 浪费统计字典
            figure: matplotlib Figure
            ax: Axes列表 [ax1, ax2]
            config: 可选配置覆盖
        """
        cfg = config or self._config
        text_cfg = cfg.text
        style_cfg = cfg.style
        
        if not isinstance(ax, list) or len(ax) < 2:
            raise ValueError("浪费统计图需要两个Axes对象")
        
        ax1, ax2 = ax
        
        total_count = data['total_count']
        wasted_count = data['wasted_count']
        consumed_count = total_count - wasted_count
        
        total_value = data['total_value']
        wasted_value = data['wasted_value']
        consumed_value = total_value - wasted_value
        
        sizes1 = [consumed_count, wasted_count]
        wedges1, texts1, autotexts1 = ax1.pie(
            sizes1,
            labels=self._count_labels,
            colors=self._count_colors,
            autopct=style_cfg.pie_autopct,
            startangle=style_cfg.pie_startangle,
            textprops={'fontsize': text_cfg.annotation_fontsize},
        )
        ax1.set_title(
            self._count_title,
            fontsize=text_cfg.title_fontsize,
            fontweight=text_cfg.title_fontweight,
            pad=text_cfg.title_pad,
        )
        ax1.axis('equal')
        
        sizes2 = [consumed_value, wasted_value]
        wedges2, texts2, autotexts2 = ax2.pie(
            sizes2,
            labels=self._value_labels,
            colors=self._value_colors,
            autopct=style_cfg.pie_autopct,
            startangle=style_cfg.pie_startangle,
            textprops={'fontsize': text_cfg.annotation_fontsize},
        )
        ax2.set_title(
            self._value_title,
            fontsize=text_cfg.title_fontsize,
            fontweight=text_cfg.title_fontweight,
            pad=text_cfg.title_pad,
        )
        ax2.axis('equal')
        
        return True


class ChartStrategyFactory:
    """
    图表渲染策略工厂
    工厂模式：创建和管理图表渲染策略
    
    设计原则：
    1. 单一职责：只负责策略的创建和注册
    2. 开闭原则：通过注册新策略扩展功能，无需修改工厂
    3. 依赖倒置：依赖策略接口，不依赖具体实现
    """
    
    _instance = None
    _strategies: Dict[ChartType, IChartRenderStrategy] = {}
    _custom_strategies: Dict[str, IChartRenderStrategy] = {}
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        
        self._register_default_strategies()
        self._initialized = True
    
    def _register_default_strategies(self):
        """注册默认策略"""
        self._strategies[ChartType.CATEGORY] = CategoryChartStrategy()
        self._strategies[ChartType.EXPIRATION] = ExpirationChartStrategy()
        self._strategies[ChartType.WASTE] = WasteChartStrategy()
    
    def get_strategy(self, chart_type: ChartType) -> Optional[IChartRenderStrategy]:
        """
        获取图表渲染策略
        
        Args:
            chart_type: 图表类型
        
        Returns:
            Optional[IChartRenderStrategy]: 策略实例，找不到返回None
        """
        return self._strategies.get(chart_type)
    
    def get_strategy_by_name(self, name: str) -> Optional[IChartRenderStrategy]:
        """
        通过名称获取策略
        
        Args:
            name: 策略名称或图表类型字符串
        
        Returns:
            Optional[IChartRenderStrategy]: 策略实例
        """
        try:
            chart_type = ChartType(name)
            return self.get_strategy(chart_type)
        except ValueError:
            return self._custom_strategies.get(name)
    
    def register_strategy(
        self,
        chart_type: ChartType,
        strategy: IChartRenderStrategy,
    ) -> bool:
        """
        注册新策略（覆盖默认）
        
        Args:
            chart_type: 图表类型
            strategy: 策略实例
        
        Returns:
            bool: 是否注册成功
        """
        if not isinstance(strategy, IChartRenderStrategy):
            return False
        
        self._strategies[chart_type] = strategy
        return True
    
    def register_custom_strategy(
        self,
        name: str,
        strategy: IChartRenderStrategy,
    ) -> bool:
        """
        注册自定义策略
        
        Args:
            name: 策略名称
            strategy: 策略实例
        
        Returns:
            bool: 是否注册成功
        """
        if not isinstance(strategy, IChartRenderStrategy):
            return False
        
        self._custom_strategies[name] = strategy
        return True
    
    def get_all_strategy_types(self) -> List[ChartType]:
        """获取所有已注册的图表类型"""
        return list(self._strategies.keys())
    
    def get_all_custom_strategies(self) -> List[str]:
        """获取所有自定义策略名称"""
        return list(self._custom_strategies.keys())


chart_strategy_factory = ChartStrategyFactory()
