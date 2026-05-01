#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
功能模块

报告模块重构说明：
原有的 ReportGenerator 已拆分为：
- ReportCalculator: 数据统计计算
- ChartRenderer: 图表渲染
- TextRenderer: 文本报告生成
- ReportGenerator: Facade模式，协调各子系统

所有硬编码配置已提取到 config.py
"""

from modules.ocr.ocr_engine import ocr_engine, OCREngine, OCRResult, ReceiptItem
from modules.camera.camera_capture import camera_capture, CameraCapture, CameraResult
from modules.shelf_life.calculator import shelf_life_calculator, ShelfLifeCalculator, ShelfLifeResult, StorageRule
from modules.notification.alert_manager import alert_manager, AlertManager, AlertLevel, AlertConfig
from modules.recipe.recommender import recipe_recommender, RecipeRecommender, Recipe, CuisineType, DifficultyLevel

from modules.report.generator import report_generator, ReportGenerator, ReportData, ReportGenerationError
from modules.report.config import report_config, ReportModuleConfig
from modules.report.calculator import report_calculator, ReportCalculator, ReportCalculationError
from modules.report.chart_renderer import chart_renderer, ChartRenderer, ChartDependencyError, ChartRenderError
from modules.report.text_renderer import text_renderer, TextRenderer, ReportTextError

__all__ = [
    'ocr_engine', 'OCREngine', 'OCRResult', 'ReceiptItem',
    'camera_capture', 'CameraCapture', 'CameraResult',
    'shelf_life_calculator', 'ShelfLifeCalculator', 'ShelfLifeResult', 'StorageRule',
    'alert_manager', 'AlertManager', 'AlertLevel', 'AlertConfig',
    'recipe_recommender', 'RecipeRecommender', 'Recipe', 'CuisineType', 'DifficultyLevel',
    
    'report_generator', 'ReportGenerator', 'ReportData', 'ReportGenerationError',
    'report_config', 'ReportModuleConfig',
    'report_calculator', 'ReportCalculator', 'ReportCalculationError',
    'chart_renderer', 'ChartRenderer', 'ChartDependencyError', 'ChartRenderError',
    'text_renderer', 'TextRenderer', 'ReportTextError',
]
