#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
预警中心页面
"""

from datetime import date, datetime
from typing import List

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QGroupBox,
    QMessageBox, QFrame, QScrollArea, QGridLayout
)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QFont, QColor, QBrush

from models.database import db
from models.food_item import FoodItem, FoodStatus
from modules.notification.alert_manager import alert_manager, AlertLevel


class AlertPage(QWidget):
    """预警中心页面"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_alerts: List = []
        self._init_ui()
    
    def _init_ui(self):
        """初始化界面"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)
        
        title_label = QLabel("🔔 预警中心")
        title_label.setFont(QFont("Microsoft YaHei", 18, QFont.Bold))
        title_label.setStyleSheet("color: #333333;")
        layout.addWidget(title_label)
        
        stats_group = QGroupBox("预警概览")
        stats_layout = QHBoxLayout(stats_group)
        stats_layout.setSpacing(20)
        
        self._alert_stats = {}
        alert_items = [
            ('expired', '已过期', '#FF4444', '🚨'),
            ('critical', '1天内', '#FF6B6B', '🔴'),
            ('warning', '3天内', '#FFA500', '🟠'),
            ('notice', '7天内', '#FFD700', '🟡'),
        ]
        
        for key, name, color, icon in alert_items:
            frame = QFrame()
            frame.setStyleSheet(f"""
                QFrame {{
                    background-color: {color}15;
                    border: 2px solid {color}40;
                    border-radius: 8px;
                    padding: 10px;
                }}
            """)
            frame_layout = QVBoxLayout(frame)
            frame_layout.setSpacing(5)
            
            icon_label = QLabel(icon)
            icon_label.setFont(QFont("Microsoft YaHei", 20))
            frame_layout.addWidget(icon_label, 0, Qt.AlignCenter)
            
            self._alert_stats[key] = QLabel("0")
            self._alert_stats[key].setFont(QFont("Microsoft YaHei", 24, QFont.Bold))
            self._alert_stats[key].setStyleSheet(f"color: {color};")
            frame_layout.addWidget(self._alert_stats[key], 0, Qt.AlignCenter)
            
            name_label = QLabel(name)
            name_label.setFont(QFont("Microsoft YaHei", 10))
            name_label.setStyleSheet("color: #666666;")
            frame_layout.addWidget(name_label, 0, Qt.AlignCenter)
            
            stats_layout.addWidget(frame)
        
        stats_layout.addStretch()
        layout.addWidget(stats_group)
        
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        
        refresh_btn = QPushButton("🔄 刷新预警")
        refresh_btn.setMinimumWidth(100)
        refresh_btn.clicked.connect(self.refresh_data)
        btn_layout.addWidget(refresh_btn)
        
        dismiss_all_btn = QPushButton("🗑️ 忽略所有预警")
        dismiss_all_btn.setMinimumWidth(120)
        dismiss_all_btn.clicked.connect(self._dismiss_all_alerts)
        btn_layout.addWidget(dismiss_all_btn)
        
        layout.addLayout(btn_layout)
        
        table_group = QGroupBox("预警列表")
        table_layout = QVBoxLayout(table_group)
        
        self._alert_table = QTableWidget()
        self._alert_table.setColumnCount(7)
        self._alert_table.setHorizontalHeaderLabels([
            "级别", "食品名称", "剩余天数", "保质期", "购买日期", "状态", "操作"
        ])
        self._alert_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self._alert_table.setSelectionBehavior(QTableWidget.SelectRows)
        self._alert_table.setAlternatingRowColors(True)
        
        table_layout.addWidget(self._alert_table)
        layout.addWidget(table_group, 1)
        
        info_label = QLabel(
            "💡 提示：双击预警项可以查看食品详情。红色预警表示食品即将在1天内过期或已过期，建议优先处理。"
        )
        info_label.setStyleSheet("""
            QLabel {
                background-color: #E8F4FD;
                color: #3170B7;
                padding: 10px;
                border-radius: 5px;
                border: 1px solid #BCE0FD;
            }
        """)
        info_label.setWordWrap(True)
        layout.addWidget(info_label)
        
        self.refresh_data()
    
    def refresh_data(self):
        """刷新数据"""
        try:
            food_items = db.get_all_food_items()
            active_items = [item for item in food_items if item.status == FoodStatus.ACTIVE]
            
            stats = alert_manager.get_statistics(active_items)
            
            by_level = stats.get('by_level', {})
            self._alert_stats['expired'].setText(str(by_level.get('expired', 0)))
            self._alert_stats['critical'].setText(str(by_level.get('critical', 0)))
            self._alert_stats['warning'].setText(str(by_level.get('warning', 0)))
            self._alert_stats['notice'].setText(str(by_level.get('notice', 0)))
            
            alert_items = []
            for item in active_items:
                level = alert_manager.get_alert_level(item.days_remaining)
                if level != AlertLevel.NORMAL:
                    alert_items.append((item, level))
            
            alert_items.sort(key=lambda x: alert_manager.get_alert_config(x[1]).priority)
            self._current_alerts = alert_items
            self._display_alerts(alert_items)
            
        except Exception as e:
            QMessageBox.warning(self, "错误", f"加载预警失败: {str(e)}")
    
    def _display_alerts(self, alert_items):
        """显示预警列表"""
        self._alert_table.setRowCount(len(alert_items))
        
        level_info = {
            AlertLevel.EXPIRED: ('🚨 已过期', '#FF4444'),
            AlertLevel.CRITICAL: ('🔴 紧急', '#FF6B6B'),
            AlertLevel.WARNING: ('🟠 警告', '#FFA500'),
            AlertLevel.NOTICE: ('🟡 提醒', '#FFD700'),
        }
        
        for row, (item, level) in enumerate(alert_items):
            config = alert_manager.get_alert_config(level)
            level_text, level_color = level_info.get(level, ('❓ 未知', '#999999'))
            
            level_item = QTableWidgetItem(level_text)
            level_item.setForeground(QBrush(QColor(level_color)))
            level_item.setFont(QFont("Microsoft YaHei", 10, QFont.Bold))
            self._alert_table.setItem(row, 0, level_item)
            
            self._alert_table.setItem(row, 1, QTableWidgetItem(item.name))
            
            days_item = QTableWidgetItem()
            if item.is_expired:
                days_item.setText(f"已过期 {abs(item.days_remaining)} 天")
            else:
                days_item.setText(f"{item.days_remaining} 天")
            days_item.setForeground(QBrush(QColor(level_color)))
            self._alert_table.setItem(row, 2, days_item)
            
            self._alert_table.setItem(row, 3, QTableWidgetItem(item.expiry_date.isoformat()))
            self._alert_table.setItem(row, 4, QTableWidgetItem(item.purchase_date.isoformat()))
            
            status_item = QTableWidgetItem()
            if item.is_expired:
                status_item.setText("已过期")
                status_item.setForeground(QBrush(QColor("#FF4444")))
            elif item.days_remaining <= 1:
                status_item.setText("紧急")
                status_item.setForeground(QBrush(QColor("#FF6B6B")))
            elif item.days_remaining <= 3:
                status_item.setText("即将过期")
                status_item.setForeground(QBrush(QColor("#FFA500")))
            else:
                status_item.setText("需关注")
            self._alert_table.setItem(row, 5, status_item)
            
            action_widget = QWidget()
            action_layout = QHBoxLayout(action_widget)
            action_layout.setContentsMargins(5, 2, 5, 2)
            action_layout.setSpacing(5)
            
            view_btn = QPushButton("查看")
            view_btn.setMinimumWidth(50)
            view_btn.setStyleSheet("""
                QPushButton {
                    background-color: #4A90D9;
                    color: white;
                    border: none;
                    border-radius: 3px;
                    padding: 3px 8px;
                }
                QPushButton:hover {
                    background-color: #5BA0E9;
                }
            """)
            view_btn.clicked.connect(lambda checked, r=row: self._view_alert_detail(r))
            action_layout.addWidget(view_btn)
            
            dismiss_btn = QPushButton("忽略")
            dismiss_btn.setMinimumWidth(50)
            dismiss_btn.setStyleSheet("""
                QPushButton {
                    background-color: #999999;
                    color: white;
                    border: none;
                    border-radius: 3px;
                    padding: 3px 8px;
                }
                QPushButton:hover {
                    background-color: #AAAAAA;
                }
            """)
            dismiss_btn.clicked.connect(lambda checked, r=row: self._dismiss_alert(r))
            action_layout.addWidget(dismiss_btn)
            
            action_layout.addStretch()
            self._alert_table.setCellWidget(row, 6, action_widget)
            
            for col in range(6):
                table_item = self._alert_table.item(row, col)
                if table_item:
                    table_item.setData(Qt.UserRole, item.id)
    
    def _view_alert_detail(self, row: int):
        """查看预警详情"""
        if row < 0 or row >= len(self._current_alerts):
            return
        
        item, level = self._current_alerts[row]
        
        level_names = {
            AlertLevel.EXPIRED: "已过期",
            AlertLevel.CRITICAL: "紧急（1天内）",
            AlertLevel.WARNING: "警告（3天内）",
            AlertLevel.NOTICE: "提醒（7天内）",
        }
        
        storage_names = {
            'room_temp': '常温',
            'refrigerated': '冷藏',
            'frozen': '冷冻',
            'cool_dry': '阴凉干燥',
        }
        
        days_remaining = item.days_remaining
        if days_remaining < 0:
            status_text = f"已过期 {abs(days_remaining)} 天"
        elif days_remaining == 0:
            status_text = "今天到期"
        else:
            status_text = f"剩余 {days_remaining} 天"
        
        details = f"""
<b>⚠️ 预警详情</b><br><br>
<b>食品名称:</b> {item.name}<br>
<b>预警级别:</b> {level_names.get(level, '未知')}<br>
<b>当前状态:</b> {status_text}<br>
<br>
<b>类别:</b> {item.category.value}<br>
<b>数量:</b> {item.quantity} {item.unit}<br>
<b>购买日期:</b> {item.purchase_date.isoformat()}<br>
<b>保质期:</b> {item.expiry_date.isoformat()}<br>
<b>储存条件:</b> {storage_names.get(item.storage_condition, item.storage_condition)}<br>
"""
        if item.brand:
            details += f"<b>品牌:</b> {item.brand}<br>"
        if item.price:
            details += f"<b>价格:</b> ¥{item.price}<br>"
        if item.notes:
            details += f"<b>备注:</b> {item.notes}<br>"
        
        details += """
<br>
<b>💡 建议:</b><br>
"""
        if level == AlertLevel.EXPIRED:
            details += """
• 食品已过期，建议立即丢弃<br>
• 过期食品可能滋生有害细菌，请勿食用<br>
• 检查储存条件，避免类似情况再次发生
"""
        elif level == AlertLevel.CRITICAL:
            details += """
• 食品即将在1天内过期，请尽快食用<br>
• 可以考虑使用该食材烹饪<br>
• 检查食品外观和气味是否正常
"""
        elif level == AlertLevel.WARNING:
            details += """
• 食品即将在3天内过期，建议近期食用<br>
• 可以查看食谱推荐，寻找合适的菜谱<br>
• 确认储存条件是否合适
"""
        else:
            details += """
• 食品还有一周左右保质期<br>
• 建议制定食用计划<br>
• 定期检查保质期
"""
        
        msg = QMessageBox(self)
        msg.setWindowTitle("预警详情")
        msg.setText(details)
        msg.setIcon(QMessageBox.Information)
        
        if level == AlertLevel.EXPIRED:
            msg.addButton("标记为已丢弃", QMessageBox.AcceptRole)
        else:
            msg.addButton("标记为已食用", QMessageBox.AcceptRole)
        
        msg.addButton("关闭", QMessageBox.RejectRole)
        
        reply = msg.exec_()
        
        if reply == QMessageBox.AcceptRole:
            if level == AlertLevel.EXPIRED:
                item.status = FoodStatus.DISCARDED
                db.update_food_item(item)
                db.add_consumption_record(item.id, 'discarded', item.quantity)
            else:
                item.status = FoodStatus.CONSUMED
                db.update_food_item(item)
                db.add_consumption_record(item.id, 'consumed', item.quantity)
            
            self.refresh_data()
    
    def _dismiss_alert(self, row: int):
        """忽略预警"""
        if row < 0 or row >= len(self._current_alerts):
            return
        
        item, level = self._current_alerts[row]
        
        reply = QMessageBox.question(
            self,
            "确认忽略",
            f"确定要忽略【{item.name}】的预警吗？\n\n该预警将不再显示，但食品仍在库存中。",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            if item.id:
                pass
            
            self.refresh_data()
    
    def _dismiss_all_alerts(self):
        """忽略所有预警"""
        if not self._current_alerts:
            QMessageBox.information(self, "提示", "当前没有预警需要忽略")
            return
        
        reply = QMessageBox.question(
            self,
            "确认",
            f"确定要忽略所有 {len(self._current_alerts)} 条预警吗？",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            self.refresh_data()
            QMessageBox.information(self, "成功", "已刷新预警列表")
