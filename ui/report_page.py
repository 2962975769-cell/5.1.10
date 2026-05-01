#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据分析页面
"""

from datetime import date, datetime, timedelta
from typing import List, Optional
import os
import tempfile

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QComboBox, QGroupBox, QMessageBox, QFrame, QScrollArea,
    QGridLayout, QTextEdit, QSplitter, QSpinBox, QFileDialog
)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QFont, QColor, QBrush, QPixmap

from models.database import db
from models.food_item import FoodItem, FoodStatus
from modules.report.generator import report_generator, ReportData


class ReportPage(QWidget):
    """数据分析页面"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_report: Optional[ReportData] = None
        self._chart_paths: dict = {}
        self._init_ui()
    
    def _init_ui(self):
        """初始化界面"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)
        
        title_label = QLabel("📊 数据分析")
        title_label.setFont(QFont("Microsoft YaHei", 18, QFont.Bold))
        title_label.setStyleSheet("color: #333333;")
        layout.addWidget(title_label)
        
        filter_group = QGroupBox("报告设置")
        filter_layout = QHBoxLayout(filter_group)
        filter_layout.setSpacing(15)
        
        filter_layout.addWidget(QLabel("统计周期:"))
        self._period_combo = QComboBox()
        self._period_combo.addItem("近7天", 7)
        self._period_combo.addItem("近30天", 30)
        self._period_combo.addItem("近90天", 90)
        self._period_combo.addItem("近180天", 180)
        self._period_combo.addItem("近1年", 365)
        self._period_combo.setCurrentIndex(1)
        filter_layout.addWidget(self._period_combo)
        
        filter_layout.addStretch()
        
        generate_btn = QPushButton("📊 生成报告")
        generate_btn.setMinimumWidth(100)
        generate_btn.setStyleSheet("""
            QPushButton {
                background-color: #4A90D9;
                color: white;
                border: none;
                border-radius: 5px;
                padding: 8px 16px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #5BA0E9;
            }
        """)
        generate_btn.clicked.connect(self._generate_report)
        filter_layout.addWidget(generate_btn)
        
        export_btn = QPushButton("💾 导出报告")
        export_btn.setMinimumWidth(100)
        export_btn.clicked.connect(self._export_report)
        filter_layout.addWidget(export_btn)
        
        layout.addWidget(filter_group)
        
        self._stats_widget = QWidget()
        stats_layout = QHBoxLayout(self._stats_widget)
        stats_layout.setSpacing(15)
        
        self._stat_cards = {}
        stat_items = [
            ('total', '总库存', '📦', '#4A90D9'),
            ('active', '正常库存', '✅', '#00AA00'),
            ('expired', '已过期', '🚨', '#FF4444'),
            ('waste', '浪费率', '📉', '#FFA500'),
        ]
        
        for key, name, icon, color in stat_items:
            frame = QFrame()
            frame.setStyleSheet(f"""
                QFrame {{
                    background-color: {color}10;
                    border: 2px solid {color}30;
                    border-radius: 10px;
                    padding: 15px;
                    min-width: 140px;
                }}
            """)
            frame_layout = QVBoxLayout(frame)
            frame_layout.setSpacing(8)
            
            icon_label = QLabel(icon)
            icon_label.setFont(QFont("Microsoft YaHei", 24))
            frame_layout.addWidget(icon_label, 0, Qt.AlignCenter)
            
            self._stat_cards[key] = QLabel("--")
            self._stat_cards[key].setFont(QFont("Microsoft YaHei", 22, QFont.Bold))
            self._stat_cards[key].setStyleSheet(f"color: {color};")
            frame_layout.addWidget(self._stat_cards[key], 0, Qt.AlignCenter)
            
            name_label = QLabel(name)
            name_label.setFont(QFont("Microsoft YaHei", 10))
            name_label.setStyleSheet("color: #666666;")
            frame_layout.addWidget(name_label, 0, Qt.AlignCenter)
            
            stats_layout.addWidget(frame)
        
        stats_layout.addStretch()
        layout.addWidget(self._stats_widget)
        
        splitter = QSplitter(Qt.Horizontal)
        
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 0, 0)
        
        chart_group = QGroupBox("图表分析")
        chart_layout = QVBoxLayout(chart_group)
        
        self._chart_tabs = QComboBox()
        self._chart_tabs.addItem("📊 类别分布", 'category')
        self._chart_tabs.addItem("📈 保质期分布", 'expiration')
        self._chart_tabs.addItem("📉 浪费统计", 'waste')
        self._chart_tabs.currentIndexChanged.connect(self._switch_chart)
        chart_layout.addWidget(self._chart_tabs)
        
        self._chart_label = QLabel("生成报告后将显示图表...")
        self._chart_label.setMinimumHeight(300)
        self._chart_label.setAlignment(Qt.AlignCenter)
        self._chart_label.setStyleSheet("""
            QLabel {
                background-color: #F8FAFC;
                border: 2px dashed #D0D7E3;
                border-radius: 10px;
                color: #999999;
            }
        """)
        chart_layout.addWidget(self._chart_label)
        
        left_layout.addWidget(chart_group)
        splitter.addWidget(left_widget)
        
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(0, 0, 0, 0)
        
        detail_group = QGroupBox("详细报告")
        detail_layout = QVBoxLayout(detail_group)
        
        self._report_text = QTextEdit()
        self._report_text.setReadOnly(True)
        self._report_text.setPlaceholderText("点击"生成报告"按钮查看详细分析...")
        self._report_text.setStyleSheet("""
            QTextEdit {
                background-color: #FAFAFA;
                border: 1px solid #E0E0E0;
                border-radius: 5px;
                padding: 10px;
                font-family: Consolas, Microsoft YaHei;
                font-size: 12px;
                line-height: 1.6;
            }
        """)
        detail_layout.addWidget(self._report_text)
        
        right_layout.addWidget(detail_group)
        splitter.addWidget(right_widget)
        
        splitter.setSizes([400, 400])
        layout.addWidget(splitter, 1)
        
        recommend_group = QGroupBox("💡 智能建议")
        recommend_layout = QVBoxLayout(recommend_group)
        
        self._recommend_text = QLabel("生成报告后将显示优化建议...")
        self._recommend_text.setWordWrap(True)
        self._recommend_text.setStyleSheet("""
            QLabel {
                background-color: #E8F4FD;
                color: #3170B7;
                padding: 15px;
                border-radius: 8px;
                border: 1px solid #BCE0FD;
                font-size: 13px;
            }
        """)
        recommend_layout.addWidget(self._recommend_text)
        
        layout.addWidget(recommend_group)
        
        info_label = QLabel(
            "📝 说明：数据分析报告基于您的库存历史数据生成，包括库存统计、浪费分析、消费趋势等，帮助您优化采购计划，减少食品浪费。"
        )
        info_label.setStyleSheet("""
            QLabel {
                background-color: #FFF3CD;
                color: #856404;
                padding: 10px;
                border-radius: 5px;
                border: 1px solid #FFEEBA;
            }
        """)
        info_label.setWordWrap(True)
        layout.addWidget(info_label)
    
    def _generate_report(self):
        """生成报告"""
        try:
            period_days = self._period_combo.currentData()
            if period_days is None:
                period_days = 30
            
            food_items = db.get_all_food_items(include_inactive=True)
            
            if not food_items:
                QMessageBox.information(self, "提示", "暂无数据可分析，请先添加一些食品。")
                return
            
            report = report_generator.generate_report(food_items, period_days)
            self._current_report = report
            
            self._update_stat_cards(report)
            self._update_report_text(report)
            self._update_recommendations(report)
            self._generate_charts(report)
            
            QMessageBox.information(self, "成功", "报告生成完成！")
            
        except Exception as e:
            QMessageBox.warning(self, "错误", f"生成报告失败: {str(e)}")
    
    def _update_stat_cards(self, report: ReportData):
        """更新统计卡片"""
        self._stat_cards['total'].setText(str(report.total_items))
        self._stat_cards['active'].setText(str(report.active_items))
        self._stat_cards['expired'].setText(str(report.expired_items))
        
        waste_percent = report.waste_statistics.get('wasted_percentage', 0)
        self._stat_cards['waste'].setText(f"{waste_percent}%")
    
    def _update_report_text(self, report: ReportData):
        """更新报告文本"""
        text = report_generator.export_report_text(report)
        self._report_text.setText(text)
    
    def _update_recommendations(self, report: ReportData):
        """更新建议"""
        recommendations = report.recommendations
        
        if recommendations:
            html = "<div style='font-weight: bold; margin-bottom: 10px;'>基于您的消费习惯，我们建议：</div>"
            html += "<ol style='margin: 0; padding-left: 20px;'>"
            for rec in recommendations:
                html += f"<li style='margin-bottom: 8px;'>{rec}</li>"
            html += "</ol>"
            self._recommend_text.setText(html)
        else:
            self._recommend_text.setText("您的食品管理状况良好，继续保持！")
    
    def _generate_charts(self, report: ReportData):
        """生成图表"""
        try:
            self._chart_paths = report_generator.generate_charts(report)
            self._switch_chart()
        except Exception as e:
            self._chart_label.setText(f"图表生成失败: {str(e)}")
    
    def _switch_chart(self):
        """切换图表"""
        if not self._chart_paths:
            self._chart_label.setText("暂无图表，请先生成报告")
            return
        
        chart_type = self._chart_tabs.currentData()
        chart_path = self._chart_paths.get(chart_type)
        
        if chart_path and os.path.exists(chart_path):
            try:
                pixmap = QPixmap(chart_path)
                if not pixmap.isNull():
                    scaled = pixmap.scaled(
                        self._chart_label.size() - self._chart_label.contentsMargins().size(),
                        Qt.KeepAspectRatio,
                        Qt.SmoothTransformation
                    )
                    self._chart_label.setPixmap(scaled)
                    self._chart_label.setStyleSheet("")
                    return
            except Exception:
                pass
        
        self._chart_label.setText("图表加载失败")
        self._chart_label.setStyleSheet("""
            QLabel {
                background-color: #FFF0F0;
                border: 2px solid #FFCCCC;
                border-radius: 10px;
                color: #CC0000;
            }
        """)
    
    def _export_report(self):
        """导出报告"""
        if not self._current_report:
            QMessageBox.information(self, "提示", "请先生成报告")
            return
        
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "保存报告",
            f"食品消费报告_{date.today().isoformat()}.txt",
            "文本文件 (*.txt);;所有文件 (*.*)"
        )
        
        if file_path:
            try:
                text = report_generator.export_report_text(self._current_report)
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(text)
                QMessageBox.information(self, "成功", f"报告已保存到:\n{file_path}")
            except Exception as e:
                QMessageBox.warning(self, "错误", f"保存失败: {str(e)}")
    
    def refresh_data(self):
        """刷新数据"""
        if self._current_report:
            self._generate_report()
