#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
添加食品页面
"""

from datetime import date, timedelta
from typing import Optional

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QComboBox, QDateEdit, QDoubleSpinBox, QTextEdit,
    QGroupBox, QMessageBox, QTabWidget, QStackedWidget, QFrame,
    QFileDialog, QScrollArea, QSpinBox
)
from PyQt5.QtCore import Qt, pyqtSignal, QDate
from PyQt5.QtGui import QFont, QPixmap

from models.database import db
from models.food_item import FoodItem, FoodCategory, FoodStatus
from modules.ocr.ocr_engine import ocr_engine
from modules.camera.camera_capture import camera_capture
from modules.shelf_life.calculator import shelf_life_calculator


class AddFoodPage(QWidget):
    """添加食品页面"""
    
    food_added = pyqtSignal(FoodItem)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._captured_image_path: Optional[str] = None
        self._init_ui()
    
    def _init_ui(self):
        """初始化界面"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)
        
        title_label = QLabel("➕ 添加食品")
        title_label.setFont(QFont("Microsoft YaHei", 18, QFont.Bold))
        title_label.setStyleSheet("color: #333333;")
        layout.addWidget(title_label)
        
        self._tab_widget = QTabWidget()
        
        manual_tab = self._create_manual_tab()
        self._tab_widget.addTab(manual_tab, "📝 手动添加")
        
        ocr_tab = self._create_ocr_tab()
        self._tab_widget.addTab(ocr_tab, "📷 OCR识别")
        
        layout.addWidget(self._tab_widget, 1)
    
    def _create_manual_tab(self) -> QWidget:
        """创建手动添加标签页"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setSpacing(20)
        
        form_group = QGroupBox("食品信息")
        form_layout = QVBoxLayout(form_group)
        
        grid = QVBoxLayout()
        
        row1 = QHBoxLayout()
        row1.addWidget(QLabel("食品名称:"))
        self._name_edit = QLineEdit()
        self._name_edit.setPlaceholderText("请输入食品名称")
        self._name_edit.setMinimumWidth(300)
        row1.addWidget(self._name_edit)
        row1.addStretch()
        grid.addLayout(row1)
        
        row2 = QHBoxLayout()
        row2.addWidget(QLabel("类别:"))
        self._category_combo = QComboBox()
        for cat in FoodCategory:
            self._category_combo.addItem(cat.value, cat)
        self._category_combo.setMinimumWidth(200)
        row2.addWidget(self._category_combo)
        
        row2.addWidget(QLabel("数量:"))
        self._quantity_spin = QDoubleSpinBox()
        self._quantity_spin.setRange(0.01, 9999)
        self._quantity_spin.setValue(1.0)
        self._quantity_spin.setDecimals(2)
        self._quantity_spin.setMinimumWidth(100)
        row2.addWidget(self._quantity_spin)
        
        row2.addWidget(QLabel("单位:"))
        self._unit_combo = QComboBox()
        units = ['个', '袋', '包', '盒', '瓶', '罐', 'kg', 'g', 'ml', 'l', '斤', '两']
        for unit in units:
            self._unit_combo.addItem(unit)
        self._unit_combo.setMinimumWidth(80)
        row2.addWidget(self._unit_combo)
        row2.addStretch()
        grid.addLayout(row2)
        
        row3 = QHBoxLayout()
        row3.addWidget(QLabel("购买日期:"))
        self._purchase_date = QDateEdit()
        self._purchase_date.setCalendarPopup(True)
        self._purchase_date.setDate(QDate.currentDate())
        self._purchase_date.setDisplayFormat("yyyy-MM-dd")
        self._purchase_date.setMinimumWidth(150)
        row3.addWidget(self._purchase_date)
        
        row3.addWidget(QLabel("保质期:"))
        self._expiry_date = QDateEdit()
        self._expiry_date.setCalendarPopup(True)
        self._expiry_date.setDate(QDate.currentDate().addDays(7))
        self._expiry_date.setDisplayFormat("yyyy-MM-dd")
        self._expiry_date.setMinimumWidth(150)
        row3.addWidget(self._expiry_date)
        
        self._days_label = QLabel("(剩余 7 天)")
        self._days_label.setStyleSheet("color: #666666;")
        row3.addWidget(self._days_label)
        
        self._expiry_date.dateChanged.connect(self._update_days_label)
        self._purchase_date.dateChanged.connect(self._update_days_label)
        
        row3.addStretch()
        grid.addLayout(row3)
        
        row4 = QHBoxLayout()
        row4.addWidget(QLabel("储存条件:"))
        self._storage_combo = QComboBox()
        storage_options = [
            ('常温', 'room_temp'),
            ('冷藏', 'refrigerated'),
            ('冷冻', 'frozen'),
            ('阴凉干燥', 'cool_dry'),
        ]
        for name, key in storage_options:
            self._storage_combo.addItem(name, key)
        self._storage_combo.setMinimumWidth(150)
        row4.addWidget(self._storage_combo)
        
        row4.addWidget(QLabel("品牌:"))
        self._brand_edit = QLineEdit()
        self._brand_edit.setPlaceholderText("可选")
        self._brand_edit.setMinimumWidth(150)
        row4.addWidget(self._brand_edit)
        
        row4.addWidget(QLabel("价格:"))
        self._price_spin = QDoubleSpinBox()
        self._price_spin.setRange(0, 99999)
        self._price_spin.setPrefix("¥")
        self._price_spin.setDecimals(2)
        self._price_spin.setMinimumWidth(100)
        row4.addWidget(self._price_spin)
        row4.addStretch()
        grid.addLayout(row4)
        
        row5 = QHBoxLayout()
        row5.addWidget(QLabel("备注:"))
        self._notes_edit = QTextEdit()
        self._notes_edit.setPlaceholderText("可选，输入备注信息...")
        self._notes_edit.setMaximumHeight(80)
        row5.addWidget(self._notes_edit, 1)
        grid.addLayout(row5)
        
        form_layout.addLayout(grid)
        layout.addWidget(form_group)
        
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        
        clear_btn = QPushButton("🔄 清空")
        clear_btn.setMinimumWidth(100)
        clear_btn.clicked.connect(self._clear_form)
        btn_layout.addWidget(clear_btn)
        
        add_btn = QPushButton("✅ 添加食品")
        add_btn.setMinimumWidth(120)
        add_btn.setStyleSheet("""
            QPushButton {
                background-color: #4A90D9;
                color: white;
                border: none;
                border-radius: 5px;
                padding: 10px 20px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #5BA0E9;
            }
            QPushButton:pressed {
                background-color: #3A80C9;
            }
        """)
        add_btn.clicked.connect(self._add_food)
        btn_layout.addWidget(add_btn)
        
        layout.addLayout(btn_layout)
        layout.addStretch()
        
        return widget
    
    def _create_ocr_tab(self) -> QWidget:
        """创建OCR识别标签页"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setSpacing(15)
        
        info_label = QLabel("通过摄像头或图片识别购物小票或食品包装，自动提取食品信息")
        info_label.setStyleSheet("color: #666666; padding: 10px; background-color: #F8FAFC; border-radius: 5px;")
        info_label.setWordWrap(True)
        layout.addWidget(info_label)
        
        capture_group = QGroupBox("图像获取")
        capture_layout = QHBoxLayout(capture_group)
        
        camera_btn = QPushButton("📷 摄像头捕获")
        camera_btn.setMinimumHeight(50)
        camera_btn.clicked.connect(self._capture_from_camera)
        capture_layout.addWidget(camera_btn)
        
        or_label = QLabel("或")
        or_label.setAlignment(Qt.AlignCenter)
        capture_layout.addWidget(or_label)
        
        file_btn = QPushButton("📁 选择图片文件")
        file_btn.setMinimumHeight(50)
        file_btn.clicked.connect(self._select_image_file)
        capture_layout.addWidget(file_btn)
        
        layout.addWidget(capture_group)
        
        preview_group = QGroupBox("图像预览")
        preview_layout = QVBoxLayout(preview_group)
        
        self._image_preview = QLabel("暂无图像")
        self._image_preview.setMinimumHeight(300)
        self._image_preview.setAlignment(Qt.AlignCenter)
        self._image_preview.setStyleSheet("""
            QLabel {
                background-color: #F0F0F0;
                border: 2px dashed #CCCCCC;
                border-radius: 10px;
            }
        """)
        preview_layout.addWidget(self._image_preview)
        
        layout.addWidget(preview_group)
        
        result_group = QGroupBox("识别结果")
        result_layout = QVBoxLayout(result_group)
        
        self._ocr_result_text = QTextEdit()
        self._ocr_result_text.setPlaceholderText("识别结果将显示在这里...")
        self._ocr_result_text.setReadOnly(True)
        self._ocr_result_text.setMaximumHeight(150)
        result_layout.addWidget(self._ocr_result_text)
        
        btn_row = QHBoxLayout()
        
        recognize_btn = QPushButton("🔍 开始识别")
        recognize_btn.setMinimumWidth(120)
        recognize_btn.clicked.connect(self._perform_ocr)
        btn_row.addWidget(recognize_btn)
        
        use_result_btn = QPushButton("📝 使用识别结果")
        use_result_btn.setMinimumWidth(120)
        use_result_btn.clicked.connect(self._use_ocr_result)
        btn_row.addWidget(use_result_btn)
        
        btn_row.addStretch()
        result_layout.addLayout(btn_row)
        
        layout.addWidget(result_group)
        layout.addStretch()
        
        return widget
    
    def _update_days_label(self):
        """更新剩余天数标签"""
        purchase = self._purchase_date.date().toPyDate()
        expiry = self._expiry_date.date().toPyDate()
        days = (expiry - purchase).days
        
        if days < 0:
            self._days_label.setText(f"(已过期 {abs(days)} 天)")
            self._days_label.setStyleSheet("color: #FF4444;")
        elif days == 0:
            self._days_label.setText("(今天到期)")
            self._days_label.setStyleSheet("color: #FFA500;")
        else:
            self._days_label.setText(f"(剩余 {days} 天)")
            self._days_label.setStyleSheet("color: #00AA00;")
    
    def _clear_form(self):
        """清空表单"""
        self._name_edit.clear()
        self._category_combo.setCurrentIndex(0)
        self._quantity_spin.setValue(1.0)
        self._unit_combo.setCurrentIndex(0)
        self._purchase_date.setDate(QDate.currentDate())
        self._expiry_date.setDate(QDate.currentDate().addDays(7))
        self._storage_combo.setCurrentIndex(0)
        self._brand_edit.clear()
        self._price_spin.setValue(0)
        self._notes_edit.clear()
    
    def _add_food(self):
        """添加食品"""
        name = self._name_edit.text().strip()
        if not name:
            QMessageBox.warning(self, "提示", "请输入食品名称")
            self._name_edit.setFocus()
            return
        
        purchase_date = self._purchase_date.date().toPyDate()
        expiry_date = self._expiry_date.date().toPyDate()
        
        if expiry_date < purchase_date:
            QMessageBox.warning(self, "提示", "保质期不能早于购买日期")
            return
        
        category_data = self._category_combo.currentData()
        storage_data = self._storage_combo.currentData()
        
        food_item = FoodItem(
            name=name,
            category=category_data if category_data else FoodCategory.OTHER,
            quantity=self._quantity_spin.value(),
            unit=self._unit_combo.currentText(),
            purchase_date=purchase_date,
            expiry_date=expiry_date,
            storage_condition=storage_data if storage_data else 'room_temp',
            status=FoodStatus.ACTIVE,
            notes=self._notes_edit.toPlainText().strip(),
            brand=self._brand_edit.text().strip() or None,
            price=self._price_spin.value() if self._price_spin.value() > 0 else None,
        )
        
        try:
            item_id = db.add_food_item(food_item)
            food_item.id = item_id
            
            QMessageBox.information(self, "成功", f"食品【{name}】添加成功！")
            self.food_added.emit(food_item)
            self._clear_form()
            
        except Exception as e:
            QMessageBox.warning(self, "错误", f"添加失败: {str(e)}")
    
    def _capture_from_camera(self):
        """从摄像头捕获"""
        try:
            result = camera_capture.capture()
            
            if result.success and result.image_path:
                self._captured_image_path = result.image_path
                self._display_image(result.image_path)
            else:
                QMessageBox.warning(self, "错误", result.error_message or "捕获失败")
        except Exception as e:
            QMessageBox.warning(self, "错误", f"摄像头捕获失败: {str(e)}")
    
    def _select_image_file(self):
        """选择图片文件"""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "选择图片",
            "",
            "图片文件 (*.png *.jpg *.jpeg *.bmp *.gif)"
        )
        
        if file_path:
            self._captured_image_path = file_path
            self._display_image(file_path)
    
    def _display_image(self, image_path: str):
        """显示图片预览"""
        try:
            pixmap = QPixmap(image_path)
            if not pixmap.isNull():
                scaled = pixmap.scaled(
                    600, 300,
                    Qt.KeepAspectRatio,
                    Qt.SmoothTransformation
                )
                self._image_preview.setPixmap(scaled)
                self._image_preview.setText("")
            else:
                self._image_preview.setText("无法加载图片")
        except Exception as e:
            self._image_preview.setText(f"加载失败: {str(e)}")
    
    def _perform_ocr(self):
        """执行OCR识别"""
        if not self._captured_image_path:
            QMessageBox.warning(self, "提示", "请先捕获或选择图片")
            return
        
        try:
            result = ocr_engine.recognize_image(self._captured_image_path)
            
            display_text = f"""
识别结果:
────────────────
食品名称: {result.food_name or '未识别'}
购买日期: {result.purchase_date.isoformat() if result.purchase_date else '未识别'}
保质期: {result.expiry_date.isoformat() if result.expiry_date else '未识别'}
价格: ¥{result.price if result.price else '未识别'}
数量: {result.quantity} {result.unit}
类别: {result.category}

识别置信度: {result.confidence:.1%}

原始文本:
{result.raw_text[:500] if result.raw_text else '无'}
"""
            self._ocr_result_text.setText(display_text.strip())
            self._last_ocr_result = result
            
        except Exception as e:
            QMessageBox.warning(self, "错误", f"识别失败: {str(e)}")
    
    def _use_ocr_result(self):
        """使用OCR结果"""
        if not hasattr(self, '_last_ocr_result'):
            QMessageBox.warning(self, "提示", "请先执行识别")
            return
        
        result = self._last_ocr_result
        
        if result.food_name:
            self._name_edit.setText(result.food_name)
        
        if result.purchase_date:
            self._purchase_date.setDate(QDate(result.purchase_date))
        
        if result.expiry_date:
            self._expiry_date.setDate(QDate(result.expiry_date))
        elif result.purchase_date:
            category_config = shelf_life_calculator.get_category_config(result.category)
            default_days = category_config.get('default_shelf_life', 30)
            self._expiry_date.setDate(QDate(result.purchase_date).addDays(default_days))
        
        if result.quantity:
            self._quantity_spin.setValue(result.quantity)
        
        if result.unit:
            index = self._unit_combo.findText(result.unit)
            if index >= 0:
                self._unit_combo.setCurrentIndex(index)
        
        if result.price:
            self._price_spin.setValue(result.price)
        
        for i in range(self._category_combo.count()):
            if self._category_combo.itemText(i) == result.category:
                self._category_combo.setCurrentIndex(i)
                break
        
        self._tab_widget.setCurrentIndex(0)
        
        QMessageBox.information(self, "成功", "已将识别结果填充到表单，请确认后添加")
