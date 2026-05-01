#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
功能模块
"""

from modules.ocr.ocr_engine import ocr_engine, OCREngine, OCRResult, ReceiptItem
from modules.camera.camera_capture import camera_capture, CameraCapture, CameraResult
from modules.shelf_life.calculator import shelf_life_calculator, ShelfLifeCalculator, ShelfLifeResult, StorageRule
from modules.notification.alert_manager import alert_manager, AlertManager, AlertLevel, AlertConfig
from modules.recipe.recommender import recipe_recommender, RecipeRecommender, Recipe, CuisineType, DifficultyLevel
from modules.report.generator import report_generator, ReportGenerator, ReportData

__all__ = [
    'ocr_engine', 'OCREngine', 'OCRResult', 'ReceiptItem',
    'camera_capture', 'CameraCapture', 'CameraResult',
    'shelf_life_calculator', 'ShelfLifeCalculator', 'ShelfLifeResult', 'StorageRule',
    'alert_manager', 'AlertManager', 'AlertLevel', 'AlertConfig',
    'recipe_recommender', 'RecipeRecommender', 'Recipe', 'CuisineType', 'DifficultyLevel',
    'report_generator', 'ReportGenerator', 'ReportData',
]
