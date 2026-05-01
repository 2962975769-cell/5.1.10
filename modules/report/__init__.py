#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
报告生成模块
重构说明：
1. config.py - 配置常量模块（所有硬编码配置提取到此）
2. calculator.py - ReportCalculator（数据统计计算）
3. chart_renderer.py - ChartRenderer（图表渲染）
4. text_renderer.py - TextRenderer（文本报告生成）
5. generator.py - ReportGenerator（Facade模式，协调各子系统）

设计原则：
- 单一职责：每个类只负责一个功能
- 开放封闭：通过子系统扩展功能
- 依赖倒置：依赖抽象，通过依赖注入可替换实现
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
    ChartType,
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
    
    'report_calculator',
    'ReportCalculator',
    'WasteStatistics',
    'SpendingSummary',
    'TimelineItem',
    'ReportCalculationError',
    
    'chart_renderer',
    'ChartRenderer',
    'ChartType',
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
