#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
界面模块
"""

from ui.main_window import MainWindow, NavigationButton
from ui.food_list_page import FoodListPage
from ui.add_food_page import AddFoodPage
from ui.alert_page import AlertPage
from ui.recipe_page import RecipePage
from ui.report_page import ReportPage

__all__ = [
    'MainWindow', 'NavigationButton',
    'FoodListPage', 'AddFoodPage', 'AlertPage', 'RecipePage', 'ReportPage',
]
