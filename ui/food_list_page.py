#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
食品列表页面
"""

from datetime import date, datetime
from typing import List, Optional

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QComboBox,
    QLineEdit, QGroupBox, QMessageBox, QMenu, QAction,
    QSplitter, QFrame, QScrollArea, QGridLayout, QSpinBox
)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QFont, QColor, QBrush

from models.database import db
from models.food_item import FoodItem, FoodStatus, FoodCategory
from modules.shelf_life.calculator import shelf_life_calculator
from modules.notification.alert_manager import alert_manager, AlertLevel


class FoodListPage(QWidget):
    """食品列表页面"""
    
    data_changed = pyqtSignal()
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_items: List[FoodItem] = []
        self._init_ui()
    
    def _init_ui(self):
        """初始化界面"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)
        
        header_layout = QHBoxLayout()
        
        title_label = QLabel("📋 食品库存")
        title_label.setFont(QFont("Microsoft YaHei", 18, QFont.Bold))
        title_label.setStyleSheet("color: #333333;")
        header_layout.addWidget(title_label)
        
        header_layout.addStretch()
        
        refresh_btn = QPushButton("🔄 刷新")
        refresh_btn.setMinimumWidth(80)
        refresh_btn.clicked.connect(self.refresh_data)
        header_layout.addWidget(refresh_btn)
        
        layout.addLayout(header_layout)
        
        filter_group = QGroupBox("筛选条件")
        filter_layout = QHBoxLayout(filter_group)
        filter_layout.setSpacing(15)
        
        filter_layout.addWidget(QLabel("类别:"))
        self._category_combo = QComboBox()
        self._category_combo.addItem("全部类别")
        for cat in FoodCategory:
            self._category_combo.addItem(cat.value, cat.value)
        self._category_combo.currentIndexChanged.connect(self._apply_filters)
        filter_layout.addWidget(self._category_combo)
        
        filter_layout.addWidget(QLabel("状态:"))
        self._status_combo = QComboBox()
        self._status_combo.addItem("全部状态")
        self._status_combo.addItem("正常库存", "active")
        self._status_combo.addItem("即将过期", "about")
        self._status_combo.addItem("已过期", "expired")
        self._status_combo.addItem("已食用", "consumed")
        self._status_combo.addItem("已丢弃", "discarded")
        self._status_combo.currentIndexChanged.connect(self._apply_filters)
        filter_layout.addWidget(self._status_combo)
        
        filter_layout.addWidget(QLabel("搜索:"))
        self._search_edit = QLineEdit()
        self._search_edit.setPlaceholderText("输入食品名称搜索...")
        self._search_edit.setMinimumWidth(200)
        self._search_edit.textChanged.connect(self._apply_filters)
        filter_layout.addWidget(self._search_edit)
        
        filter_layout.addStretch()
        
        layout.addWidget(filter_group)
        
        stats_group = QGroupBox("库存概览")
        stats_layout = QHBoxLayout(stats_group)
        stats_layout.setSpacing(30)
        
        self._stats_labels = {}
        stats_items = [
            ('total', '总库存', '📦'),
            ('active', '正常', '✅'),
            ('about', '即将过期', '⚠️'),
            ('expired', '已过期', '🚨'),
        ]
        
        for key, name, icon in stats_items:
            frame = QFrame()
            frame.setStyleSheet("""
                QFrame {
                    background-color: #F8FAFC;
                    border-radius: 8px;
                    padding: 10px;
                }
            """)
            frame_layout = QVBoxLayout(frame)
            frame_layout.setSpacing(5)
            
            icon_label = QLabel(icon)
            icon_label.setFont(QFont("Microsoft YaHei", 20))
            frame_layout.addWidget(icon_label, 0, Qt.AlignCenter)
            
            self._stats_labels[key] = QLabel("0")
            self._stats_labels[key].setFont(QFont("Microsoft YaHei", 24, QFont.Bold))
            self._stats_labels[key].setStyleSheet("color: #4A90D9;")
            frame_layout.addWidget(self._stats_labels[key], 0, Qt.AlignCenter)
            
            name_label = QLabel(name)
            name_label.setFont(QFont("Microsoft YaHei", 10))
            name_label.setStyleSheet("color: #666666;")
            frame_layout.addWidget(name_label, 0, Qt.AlignCenter)
            
            stats_layout.addWidget(frame)
        
        stats_layout.addStretch()
        layout.addWidget(stats_group)
        
        self._food_table = QTableWidget()
        self._food_table.setColumnCount(9)
        self._food_table.setHorizontalHeaderLabels([
            "ID", "食品名称", "类别", "数量", "购买日期", "保质期", "剩余天数", "储存条件", "状态"
        ])
        self._food_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self._food_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Fixed)
        self._food_table.setColumnWidth(0, 50)
        self._food_table.setSelectionBehavior(QTableWidget.SelectRows)
        self._food_table.setSelectionMode(QTableWidget.SingleSelection)
        self._food_table.setAlternatingRowColors(True)
        self._food_table.setContextMenuPolicy(Qt.CustomContextMenu)
        self._food_table.customContextMenuRequested.connect(self._show_context_menu)
        self._food_table.itemDoubleClicked.connect(self._on_item_double_clicked)
        
        layout.addWidget(self._food_table, 1)
        
        self.refresh_data()
    
    def refresh_data(self):
        """刷新数据"""
        try:
            all_items = db.get_all_food_items(include_inactive=True)
            self._current_items = all_items
            self._update_statistics(all_items)
            self._apply_filters()
        except Exception as e:
            QMessageBox.warning(self, "错误", f"加载数据失败: {str(e)}")
    
    def _update_statistics(self, items: List[FoodItem]):
        """更新统计数据"""
        active_items = [item for item in items if item.status == FoodStatus.ACTIVE]
        
        total = len(active_items)
        about = sum(1 for item in active_items if 0 <= item.days_remaining <= 7)
        expired = sum(1 for item in active_items if item.is_expired)
        
        self._stats_labels['total'].setText(str(total))
        self._stats_labels['active'].setText(str(total - about - expired))
        self._stats_labels['about'].setText(str(about))
        self._stats_labels['expired'].setText(str(expired))
        
        if expired > 0:
            self._stats_labels['expired'].setStyleSheet("color: #FF4444;")
        else:
            self._stats_labels['expired'].setStyleSheet("color: #4A90D9;")
        
        if about > 0:
            self._stats_labels['about'].setStyleSheet("color: #FFA500;")
        else:
            self._stats_labels['about'].setStyleSheet("color: #4A90D9;")
    
    def _apply_filters(self):
        """应用筛选条件"""
        filtered = self._current_items.copy()
        
        category_data = self._category_combo.currentData()
        if category_data and category_data != "全部类别":
            filtered = [item for item in filtered if item.category.value == category_data]
        
        status_data = self._status_combo.currentData()
        if status_data:
            if status_data == "active":
                filtered = [item for item in filtered if item.status == FoodStatus.ACTIVE and not item.is_expired and item.days_remaining > 7]
            elif status_data == "about":
                filtered = [item for item in filtered if item.status == FoodStatus.ACTIVE and 0 <= item.days_remaining <= 7]
            elif status_data == "expired":
                filtered = [item for item in filtered if item.is_expired]
            elif status_data == "consumed":
                filtered = [item for item in filtered if item.status == FoodStatus.CONSUMED]
            elif status_data == "discarded":
                filtered = [item for item in filtered if item.status == FoodStatus.DISCARDED]
        
        search_text = self._search_edit.text().strip().lower()
        if search_text:
            filtered = [
                item for item in filtered
                if search_text in item.name.lower()
            ]
        
        self._display_items(filtered)
    
    def _display_items(self, items: List[FoodItem]):
        """显示食品列表"""
        self._food_table.setRowCount(len(items))
        
        storage_names = {
            'room_temp': '常温',
            'refrigerated': '冷藏',
            'frozen': '冷冻',
            'cool_dry': '阴凉干燥',
        }
        
        for row, item in enumerate(items):
            self._food_table.setItem(row, 0, QTableWidgetItem(str(item.id or 0)))
            self._food_table.setItem(row, 1, QTableWidgetItem(item.name))
            self._food_table.setItem(row, 2, QTableWidgetItem(item.category.value))
            self._food_table.setItem(row, 3, QTableWidgetItem(f"{item.quantity} {item.unit}"))
            self._food_table.setItem(row, 4, QTableWidgetItem(item.purchase_date.isoformat() if item.purchase_date else ""))
            self._food_table.setItem(row, 5, QTableWidgetItem(item.expiry_date.isoformat() if item.expiry_date else ""))
            
            days_item = QTableWidgetItem()
            if item.is_expired:
                days_item.setText(f"已过期 {abs(item.days_remaining)} 天")
                days_item.setForeground(QBrush(QColor("#FF4444")))
            elif item.days_remaining <= 1:
                days_item.setText(f"{item.days_remaining} 天")
                days_item.setForeground(QBrush(QColor("#FF4444")))
            elif item.days_remaining <= 3:
                days_item.setText(f"{item.days_remaining} 天")
                days_item.setForeground(QBrush(QColor("#FFA500")))
            elif item.days_remaining <= 7:
                days_item.setText(f"{item.days_remaining} 天")
                days_item.setForeground(QBrush(QColor("#FFD700")))
            else:
                days_item.setText(f"{item.days_remaining} 天")
                days_item.setForeground(QBrush(QColor("#00AA00")))
            self._food_table.setItem(row, 6, days_item)
            
            storage_name = storage_names.get(item.storage_condition, item.storage_condition)
            self._food_table.setItem(row, 7, QTableWidgetItem(storage_name))
            
            status_item = QTableWidgetItem()
            if item.status == FoodStatus.ACTIVE:
                if item.is_expired:
                    status_item.setText("已过期")
                    status_item.setForeground(QBrush(QColor("#FF4444")))
                elif item.days_remaining <= 7:
                    status_item.setText("即将过期")
                    status_item.setForeground(QBrush(QColor("#FFA500")))
                else:
                    status_item.setText("正常")
                    status_item.setForeground(QBrush(QColor("#00AA00")))
            elif item.status == FoodStatus.CONSUMED:
                status_item.setText("已食用")
                status_item.setForeground(QBrush(QColor("#4A90D9")))
            elif item.status == FoodStatus.DISCARDED:
                status_item.setText("已丢弃")
                status_item.setForeground(QBrush(QColor("#999999")))
            elif item.status == FoodStatus.EXPIRED:
                status_item.setText("已过期")
                status_item.setForeground(QBrush(QColor("#FF4444")))
            self._food_table.setItem(row, 8, status_item)
            
            for col in range(self._food_table.columnCount()):
                item = self._food_table.item(row, col)
                if item:
                    item.setData(Qt.UserRole, item.id if hasattr(item, 'id') else row)
    
    def _show_context_menu(self, position):
        """显示右键菜单"""
        indexes = self._food_table.selectedIndexes()
        if not indexes:
            return
        
        row = indexes[0].row()
        item_id = self._get_item_id_at_row(row)
        if item_id is None:
            return
        
        food_item = db.get_food_item(item_id)
        if not food_item:
            return
        
        menu = QMenu(self)
        
        view_action = QAction("👁️ 查看详情", self)
        view_action.triggered.connect(lambda: self._view_item_details(food_item))
        menu.addAction(view_action)
        
        if food_item.status == FoodStatus.ACTIVE:
            consume_action = QAction("✅ 标记为已食用", self)
            consume_action.triggered.connect(lambda: self._mark_as_consumed(food_item))
            menu.addAction(consume_action)
            
            discard_action = QAction("🗑️ 标记为已丢弃", self)
            discard_action.triggered.connect(lambda: self._mark_as_discarded(food_item))
            menu.addAction(discard_action)
            
            menu.addSeparator()
            edit_action = QAction("✏️ 编辑", self)
            edit_action.triggered.connect(lambda: self._edit_item(food_item))
            menu.addAction(edit_action)
        
        delete_action = QAction("❌ 删除", self)
        delete_action.triggered.connect(lambda: self._delete_item(food_item))
        menu.addAction(delete_action)
        
        menu.exec_(self._food_table.viewport().mapToGlobal(position))
    
    def _get_item_id_at_row(self, row: int) -> Optional[int]:
        """获取指定行的食品ID"""
        id_item = self._food_table.item(row, 0)
        if id_item:
            try:
                return int(id_item.text())
            except (ValueError, TypeError):
                pass
        return None
    
    def _on_item_double_clicked(self, item: QTableWidgetItem):
        """双击查看详情"""
        row = item.row()
        item_id = self._get_item_id_at_row(row)
        if item_id:
            food_item = db.get_food_item(item_id)
            if food_item:
                self._view_item_details(food_item)
    
    def _view_item_details(self, food_item: FoodItem):
        """查看食品详情"""
        msg = QMessageBox(self)
        msg.setWindowTitle("食品详情")
        
        days_remaining = food_item.days_remaining
        if days_remaining < 0:
            status_text = f"已过期 {abs(days_remaining)} 天"
        elif days_remaining == 0:
            status_text = "今天到期"
        else:
            status_text = f"剩余 {days_remaining} 天"
        
        storage_names = {
            'room_temp': '常温',
            'refrigerated': '冷藏',
            'frozen': '冷冻',
            'cool_dry': '阴凉干燥',
        }
        
        details = f"""
<b>食品名称:</b> {food_item.name}<br>
<b>类别:</b> {food_item.category.value}<br>
<b>数量:</b> {food_item.quantity} {food_item.unit}<br>
<b>购买日期:</b> {food_item.purchase_date.isoformat()}<br>
<b>保质期:</b> {food_item.expiry_date.isoformat()}<br>
<b>状态:</b> {status_text}<br>
<b>储存条件:</b> {storage_names.get(food_item.storage_condition, food_item.storage_condition)}<br>
"""
        if food_item.brand:
            details += f"<b>品牌:</b> {food_item.brand}<br>"
        if food_item.price:
            details += f"<b>价格:</b> ¥{food_item.price}<br>"
        if food_item.notes:
            details += f"<b>备注:</b> {food_item.notes}<br>"
        
        msg.setText(details)
        msg.setIcon(QMessageBox.Information)
        msg.exec_()
    
    def _mark_as_consumed(self, food_item: FoodItem):
        """标记为已食用"""
        reply = QMessageBox.question(
            self,
            "确认",
            f"确定要将【{food_item.name}】标记为已食用吗？",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            food_item.status = FoodStatus.CONSUMED
            db.update_food_item(food_item)
            db.add_consumption_record(food_item.id, 'consumed', food_item.quantity)
            self.refresh_data()
            self.data_changed.emit()
            QMessageBox.information(self, "成功", "已标记为已食用")
    
    def _mark_as_discarded(self, food_item: FoodItem):
        """标记为已丢弃"""
        reply = QMessageBox.question(
            self,
            "确认",
            f"确定要将【{food_item.name}】标记为已丢弃吗？这可能意味着食品浪费。",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            food_item.status = FoodStatus.DISCARDED
            db.update_food_item(food_item)
            db.add_consumption_record(food_item.id, 'discarded', food_item.quantity)
            self.refresh_data()
            self.data_changed.emit()
            QMessageBox.information(self, "成功", "已标记为已丢弃")
    
    def _delete_item(self, food_item: FoodItem):
        """删除食品"""
        reply = QMessageBox.question(
            self,
            "确认删除",
            f"确定要删除【{food_item.name}】吗？此操作不可恢复。",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            if food_item.id and db.delete_food_item(food_item.id):
                self.refresh_data()
                self.data_changed.emit()
                QMessageBox.information(self, "成功", "已删除")
            else:
                QMessageBox.warning(self, "错误", "删除失败")
    
    def _edit_item(self, food_item: FoodItem):
        """编辑食品"""
        QMessageBox.information(self, "提示", "编辑功能将在未来版本中实现\n\n您可以先删除后重新添加")
