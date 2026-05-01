#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
主窗口模块
"""

import sys
from datetime import date, datetime
from typing import Optional, List

from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QTabWidget, QStatusBar,
    QMessageBox, QSplitter, QFrame, QSizePolicy
)
from PyQt5.QtCore import Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QFont, QPixmap, QIcon

from config.config import config
from models.database import db
from models.food_item import FoodItem, FoodStatus, FoodCategory
from modules.notification.alert_manager import alert_manager, AlertLevel
from ui.food_list_page import FoodListPage
from ui.add_food_page import AddFoodPage
from ui.alert_page import AlertPage
from ui.recipe_page import RecipePage
from ui.report_page import ReportPage


class NavigationButton(QPushButton):
    """导航按钮"""
    
    def __init__(self, text: str, icon_text: str = "", parent=None):
        super().__init__(text, parent)
        self._icon_text = icon_text
        self._is_active = False
        self._setup_style()
    
    def _setup_style(self):
        """设置样式"""
        self.setMinimumHeight(50)
        self.setMaximumHeight(50)
        self.setFont(QFont("Microsoft YaHei", 11))
        self.setCursor(Qt.PointingHandCursor)
        self._update_style()
    
    def _update_style(self):
        """更新样式"""
        if self._is_active:
            self.setStyleSheet("""
                NavigationButton {
                    background-color: #4A90D9;
                    color: white;
                    border: none;
                    border-left: 4px solid #2E6BA8;
                    padding-left: 16px;
                    text-align: left;
                }
                NavigationButton:hover {
                    background-color: #5BA0E9;
                }
            """)
        else:
            self.setStyleSheet("""
                NavigationButton {
                    background-color: #F5F7FA;
                    color: #333333;
                    border: none;
                    border-left: 4px solid transparent;
                    padding-left: 20px;
                    text-align: left;
                }
                NavigationButton:hover {
                    background-color: #E8EEF4;
                    color: #4A90D9;
                }
            """)
    
    def set_active(self, active: bool):
        """设置激活状态"""
        self._is_active = active
        self._update_style()


class MainWindow(QMainWindow):
    """主窗口"""
    
    def __init__(self):
        super().__init__()
        
        self._current_page_index = 0
        self._navigation_buttons: List[NavigationButton] = []
        
        self._init_ui()
        self._init_timer()
        self._check_alerts()
        
        self.setWindowTitle(f"{config.APP_NAME} v{config.APP_VERSION}")
        self.setMinimumSize(1200, 800)
        self.resize(1280, 850)
        
        self._center_window()
    
    def _init_ui(self):
        """初始化界面"""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        left_panel = self._create_navigation_panel()
        main_layout.addWidget(left_panel, 0)
        
        self._stacked_pages = QTabWidget()
        self._stacked_pages.setTabPosition(QTabWidget.West)
        self._stacked_pages.tabBar().hide()
        
        self._food_list_page = FoodListPage()
        self._add_food_page = AddFoodPage()
        self._alert_page = AlertPage()
        self._recipe_page = RecipePage()
        self._report_page = ReportPage()
        
        self._stacked_pages.addTab(self._food_list_page, "食品列表")
        self._stacked_pages.addTab(self._add_food_page, "添加食品")
        self._stacked_pages.addTab(self._alert_page, "预警中心")
        self._stacked_pages.addTab(self._recipe_page, "食谱推荐")
        self._stacked_pages.addTab(self._report_page, "数据分析")
        
        main_layout.addWidget(self._stacked_pages, 1)
        
        self._status_bar = QStatusBar()
        self.setStatusBar(self._status_bar)
        self._update_status_bar()
        
        self._add_food_page.food_added.connect(self._on_food_added)
        self._food_list_page.data_changed.connect(self._on_data_changed)
    
    def _create_navigation_panel(self) -> QFrame:
        """创建导航面板"""
        frame = QFrame()
        frame.setMinimumWidth(200)
        frame.setMaximumWidth(200)
        frame.setStyleSheet("""
            QFrame {
                background-color: #F5F7FA;
                border-right: 1px solid #D0D7E3;
            }
        """)
        
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        header = self._create_header()
        layout.addWidget(header)
        
        separator = QFrame()
        separator.setFrameShape(QFrame.HLine)
        separator.setStyleSheet("background-color: #D0D7E3;")
        separator.setFixedHeight(1)
        layout.addWidget(separator)
        
        nav_items = [
            ("📋 食品列表", "list"),
            ("➕ 添加食品", "add"),
            ("🔔 预警中心", "alert"),
            ("🍳 食谱推荐", "recipe"),
            ("📊 数据分析", "report"),
        ]
        
        for i, (text, name) in enumerate(nav_items):
            btn = NavigationButton(text)
            btn.clicked.connect(lambda checked, idx=i: self._switch_page(idx))
            self._navigation_buttons.append(btn)
            layout.addWidget(btn)
        
        layout.addStretch()
        
        self._alert_badge = QLabel("0")
        self._alert_badge.setStyleSheet("""
            QLabel {
                background-color: #FF4444;
                color: white;
                border-radius: 10px;
                padding: 2px 8px;
                font-weight: bold;
                font-size: 12px;
            }
        """)
        self._alert_badge.setAlignment(Qt.AlignCenter)
        self._alert_badge.hide()
        
        self._update_navigation_active(0)
        
        return frame
    
    def _create_header(self) -> QFrame:
        """创建头部"""
        header = QFrame()
        header.setMinimumHeight(80)
        header.setStyleSheet("background-color: #4A90D9;")
        
        layout = QVBoxLayout(header)
        layout.setContentsMargins(20, 15, 20, 15)
        
        title_label = QLabel("智能临期食品管家")
        title_label.setStyleSheet("""
            QLabel {
                color: white;
                font-size: 18px;
                font-weight: bold;
            }
        """)
        title_label.setFont(QFont("Microsoft YaHei", 18, QFont.Bold))
        layout.addWidget(title_label)
        
        subtitle_label = QLabel("Smart Expiring Food Manager")
        subtitle_label.setStyleSheet("""
            QLabel {
                color: rgba(255, 255, 255, 0.8);
                font-size: 11px;
            }
        """)
        subtitle_label.setFont(QFont("Microsoft YaHei", 10))
        layout.addWidget(subtitle_label)
        
        return header
    
    def _switch_page(self, index: int):
        """切换页面"""
        self._stacked_pages.setCurrentIndex(index)
        self._update_navigation_active(index)
        self._current_page_index = index
        
        if index == 0:
            self._food_list_page.refresh_data()
        elif index == 2:
            self._alert_page.refresh_data()
        elif index == 3:
            self._recipe_page.refresh_data()
        elif index == 4:
            self._report_page.refresh_data()
    
    def _update_navigation_active(self, active_index: int):
        """更新导航按钮激活状态"""
        for i, btn in enumerate(self._navigation_buttons):
            btn.set_active(i == active_index)
    
    def _init_timer(self):
        """初始化定时器"""
        self._alert_timer = QTimer(self)
        self._alert_timer.timeout.connect(self._check_alerts)
        self._alert_timer.start(60000)
    
    def _check_alerts(self):
        """检查预警"""
        try:
            food_items = db.get_all_food_items()
            active_items = [item for item in food_items if item.status == FoodStatus.ACTIVE]
            
            stats = alert_manager.get_statistics(active_items)
            urgent_count = stats.get('urgent_count', 0)
            
            if urgent_count > 0:
                self._alert_badge.setText(str(urgent_count))
                self._alert_badge.show()
            else:
                self._alert_badge.hide()
            
            unread_alerts = db.get_unread_alerts()
            if unread_alerts:
                self._status_bar.showMessage(
                    f"有 {len(unread_alerts)} 条新的预警通知", 
                    5000
                )
        except Exception:
            pass
    
    def _update_status_bar(self):
        """更新状态栏"""
        try:
            food_items = db.get_all_food_items()
            active_items = [item for item in food_items if item.status == FoodStatus.ACTIVE]
            expired_count = sum(1 for item in active_items if item.is_expired)
            about_count = sum(1 for item in active_items if 0 <= item.days_remaining <= 7)
            
            status_text = (
                f"当前库存: {len(active_items)} 件 | "
                f"已过期: {expired_count} 件 | "
                f"即将过期: {about_count} 件 | "
                f"最后更新: {datetime.now().strftime('%H:%M:%S')}"
            )
            self._status_bar.showMessage(status_text)
        except Exception:
            self._status_bar.showMessage("就绪")
    
    def _on_food_added(self, food_item: FoodItem):
        """食品添加完成"""
        self._update_status_bar()
        self._check_alerts()
        self._switch_page(0)
    
    def _on_data_changed(self):
        """数据变更"""
        self._update_status_bar()
        self._check_alerts()
    
    def _center_window(self):
        """居中窗口"""
        from PyQt5.QtWidgets import QApplication
        screen = QApplication.primaryScreen().geometry()
        window = self.geometry()
        x = (screen.width() - window.width()) // 2
        y = (screen.height() - window.height()) // 2
        self.move(x, y)
    
    def closeEvent(self, event):
        """关闭事件"""
        reply = QMessageBox.question(
            self,
            '确认退出',
            '确定要退出智能临期食品管家吗？',
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            alert_manager.stop_monitor()
            event.accept()
        else:
            event.ignore()
