#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
报告生成模块（高级重构版）

架构设计：
1. 配置层（策略模式）:
   - config.py - 基础配置常量
   - chart_config.py - 图表渲染策略配置

2. 策略层（策略模式）:
   - IChartRenderStrategy - 渲染策略接口
   - CategoryChartStrategy - 类别分布图表
   - ExpirationChartStrategy - 过期时间线图表
   - WasteChartStrategy - 浪费统计图表

3. 资源管理层（上下文管理器模式）:
   - chart_resources.py - Matplotlib资源和临时文件管理

4. 后端层（抽象工厂模式）:
   - chart_backends.py - 渲染后端抽象和具体实现

5. 核心层（Facade模式）:
   - calculator.py - ReportCalculator（数据统计）
   - chart_renderer.py - ChartRenderer（图表渲染Facade）
   - text_renderer.py - TextRenderer（文本报告）
   - generator.py - ReportGenerator（总Facade）

设计原则：
- 开闭原则：通过策略/后端扩展，无需修改核心逻辑
- 单一职责：每个模块只负责一个功能
- 依赖倒置：依赖抽象接口，不依赖具体实现
- 资源管理：使用上下文管理器确保资源释放
"""

from modules.report.config import (
    report_config,
    ReportModuleConfig,
    ExpirationInterval,
    ChartConfig,
    ColorConfig,
    FontConfig,
    ReportConfig,
    RecommendationConfig,
    CalculationConfig,
    ChartTypeConfig,
)

from modules.report.chart_config import (
    ChartType,
    ChartDimensions,
    ChartTextConfig,
    ChartStyleConfig,
    ChartFileConfig,
    ChartRenderConfig,
    IChartRenderStrategy,
    CategoryChartStrategy,
    ExpirationChartStrategy,
    WasteChartStrategy,
    ChartStrategyFactory,
    chart_strategy_factory,
)

from modules.report.chart_resources import (
    BackendType,
    FigureResource,
    TemporaryFile,
    MatplotlibResourceManager,
    resource_manager,
    ResourceGuard,
)

from modules.report.chart_backends import (
    BackendCapability,
    BackendInfo,
    IRenderBackend,
    MatplotlibBackendBase,
    AggBackend,
    SvglBackend,
    PdfBackend,
    PsBackend,
    NullBackend,
    BackendFactory,
    backend_factory,
    get_render_backend,
    is_matplotlib_available,
)

from modules.report.calculator import (
    report_calculator,
    ReportCalculator,
    WasteStatistics,
    SpendingSummary,
    TimelineItem,
    ReportCalculationError,
)

from modules.report.chart_renderer import (
    chart_renderer,
    ChartRenderer,
    ChartRenderResult,
    DependencyStatus,
    ChartDependencyError,
    ChartRenderError,
)

from modules.report.text_renderer import (
    text_renderer,
    TextRenderer,
    ReportSection,
    TextRenderResult,
    ReportTextError,
)

from modules.report.generator import (
    report_generator,
    ReportGenerator,
    ReportData,
    ReportGenerationError,
)

__all__ = [
    'report_config',
    'ReportModuleConfig',
    'ExpirationInterval',
    'ChartConfig',
    'ColorConfig',
    'FontConfig',
    'ReportConfig',
    'RecommendationConfig',
    'CalculationConfig',
    'ChartTypeConfig',
    
    'ChartType',
    'ChartDimensions',
    'ChartTextConfig',
    'ChartStyleConfig',
    'ChartFileConfig',
    'ChartRenderConfig',
    'IChartRenderStrategy',
    'CategoryChartStrategy',
    'ExpirationChartStrategy',
    'WasteChartStrategy',
    'ChartStrategyFactory',
    'chart_strategy_factory',
    
    'BackendType',
    'FigureResource',
    'TemporaryFile',
    'MatplotlibResourceManager',
    'resource_manager',
    'ResourceGuard',
    
    'BackendCapability',
    'BackendInfo',
    'IRenderBackend',
    'MatplotlibBackendBase',
    'AggBackend',
    'SvglBackend',
    'PdfBackend',
    'PsBackend',
    'NullBackend',
    'BackendFactory',
    'backend_factory',
    'get_render_backend',
    'is_matplotlib_available',
    
    'report_calculator',
    'ReportCalculator',
    'WasteStatistics',
    'SpendingSummary',
    'TimelineItem',
    'ReportCalculationError',
    
    'chart_renderer',
    'ChartRenderer',
    'ChartRenderResult',
    'DependencyStatus',
    'ChartDependencyError',
    'ChartRenderError',
    
    'text_renderer',
    'TextRenderer',
    'ReportSection',
    'TextRenderResult',
    'ReportTextError',
    
    'report_generator',
    'ReportGenerator',
    'ReportData',
    'ReportGenerationError',
]
