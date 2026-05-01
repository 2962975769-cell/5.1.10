#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
食谱推荐页面
"""

from datetime import date
from typing import List

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QComboBox, QGroupBox, QMessageBox, QFrame, QScrollArea,
    QGridLayout, QTextEdit, QSplitter, QListWidget, QListWidgetItem,
    QCheckBox
)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QFont, QColor, QBrush

from models.database import db
from models.food_item import FoodItem, FoodStatus
from modules.recipe.recommender import recipe_recommender, Recipe, CuisineType, DifficultyLevel


class RecipePage(QWidget):
    """食谱推荐页面"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_recommendations: List = []
        self._init_ui()
    
    def _init_ui(self):
        """初始化界面"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)
        
        title_label = QLabel("🍳 食谱推荐")
        title_label.setFont(QFont("Microsoft YaHei", 18, QFont.Bold))
        title_label.setStyleSheet("color: #333333;")
        layout.addWidget(title_label)
        
        filter_group = QGroupBox("推荐设置")
        filter_layout = QHBoxLayout(filter_group)
        filter_layout.setSpacing(15)
        
        filter_layout.addWidget(QLabel("菜系偏好:"))
        self._cuisine_combo = QComboBox()
        self._cuisine_combo.addItem("任意菜系", CuisineType.ANY)
        self._cuisine_combo.addItem("中式", CuisineType.CHINESE)
        self._cuisine_combo.addItem("西式", CuisineType.WESTERN)
        self._cuisine_combo.addItem("日式", CuisineType.JAPANESE)
        self._cuisine_combo.addItem("韩式", CuisineType.KOREAN)
        self._cuisine_combo.addItem("东南亚", CuisineType.SOUTHEAST_ASIAN)
        filter_layout.addWidget(self._cuisine_combo)
        
        filter_layout.addWidget(QLabel("难度:"))
        self._difficulty_combo = QComboBox()
        self._difficulty_combo.addItem("全部难度")
        self._difficulty_combo.addItem("简单", DifficultyLevel.EASY)
        self._difficulty_combo.addItem("中等", DifficultyLevel.MEDIUM)
        self._difficulty_combo.addItem("困难", DifficultyLevel.HARD)
        filter_layout.addWidget(self._difficulty_combo)
        
        filter_layout.addStretch()
        
        recommend_btn = QPushButton("🔍 获取推荐")
        recommend_btn.setMinimumWidth(100)
        recommend_btn.setStyleSheet("""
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
        recommend_btn.clicked.connect(self._get_recommendations)
        filter_layout.addWidget(recommend_btn)
        
        layout.addWidget(filter_group)
        
        ingredients_group = QGroupBox("当前可用食材")
        ingredients_layout = QVBoxLayout(ingredients_group)
        
        self._ingredients_label = QLabel("加载中...")
        self._ingredients_label.setWordWrap(True)
        self._ingredients_label.setStyleSheet("color: #666666; padding: 5px;")
        ingredients_layout.addWidget(self._ingredients_label)
        
        layout.addWidget(ingredients_group)
        
        splitter = QSplitter(Qt.Horizontal)
        
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 0, 0)
        
        list_group = QGroupBox("推荐食谱")
        list_layout = QVBoxLayout(list_group)
        
        self._recipe_list = QListWidget()
        self._recipe_list.setMinimumWidth(250)
        self._recipe_list.itemClicked.connect(self._on_recipe_selected)
        list_layout.addWidget(self._recipe_list)
        
        left_layout.addWidget(list_group)
        splitter.addWidget(left_widget)
        
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(0, 0, 0, 0)
        
        detail_group = QGroupBox("食谱详情")
        detail_layout = QVBoxLayout(detail_group)
        
        self._recipe_detail = QTextEdit()
        self._recipe_detail.setReadOnly(True)
        self._recipe_detail.setPlaceholderText("选择一个食谱查看详情...")
        self._recipe_detail.setStyleSheet("""
            QTextEdit {
                background-color: #FAFAFA;
                border: 1px solid #E0E0E0;
                border-radius: 5px;
                padding: 10px;
                font-size: 13px;
                line-height: 1.6;
            }
        """)
        detail_layout.addWidget(self._recipe_detail)
        
        action_layout = QHBoxLayout()
        action_layout.addStretch()
        
        view_full_btn = QPushButton("📖 查看完整步骤")
        view_full_btn.setMinimumWidth(120)
        view_full_btn.clicked.connect(self._view_full_recipe)
        action_layout.addWidget(view_full_btn)
        
        detail_layout.addLayout(action_layout)
        
        right_layout.addWidget(detail_group)
        splitter.addWidget(right_widget)
        
        splitter.setSizes([300, 500])
        layout.addWidget(splitter, 1)
        
        info_label = QLabel(
            "💡 提示：系统会根据您当前的库存食品推荐食谱，优先推荐包含即将过期食材的菜谱，帮助您减少食品浪费。"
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
            active_items = [item for item in food_items if item.status == FoodStatus.ACTIVE and not item.is_expired]
            
            if active_items:
                ingredient_names = [item.name for item in active_items]
                urgent_items = [item.name for item in active_items if 0 <= item.days_remaining <= 3]
                
                ingredients_text = "📦 当前库存食材：\n"
                ingredients_text += "、".join(ingredient_names[:10])
                if len(ingredient_names) > 10:
                    ingredients_text += f" 等 {len(ingredient_names)} 种食材"
                
                if urgent_items:
                    ingredients_text += f"\n\n⚠️ 即将过期（建议优先使用）：\n"
                    ingredients_text += "、".join(urgent_items)
                
                self._ingredients_label.setText(ingredients_text)
            else:
                self._ingredients_label.setText("当前没有可用食材，请先添加食品到库存。")
            
            self._available_ingredients = [item.name for item in active_items]
            self._urgent_ingredients = [item.name for item in active_items if 0 <= item.days_remaining <= 3]
            
        except Exception as e:
            self._ingredients_label.setText(f"加载食材失败: {str(e)}")
    
    def _get_recommendations(self):
        """获取推荐"""
        if not hasattr(self, '_available_ingredients') or not self._available_ingredients:
            QMessageBox.information(self, "提示", "当前没有可用食材，请先添加食品到库存。")
            return
        
        cuisine_data = self._cuisine_combo.currentData()
        if cuisine_data is None:
            cuisine_data = CuisineType.ANY
        
        try:
            recommendations = recipe_recommender.recommend(
                available_ingredients=self._available_ingredients,
                urgent_ingredients=self._urgent_ingredients,
                cuisine=cuisine_data,
                max_results=10,
            )
            
            self._current_recommendations = recommendations
            self._display_recommendations(recommendations)
            
            if not recommendations:
                QMessageBox.information(self, "提示", "没有找到合适的食谱推荐，请尝试调整筛选条件。")
            
        except Exception as e:
            QMessageBox.warning(self, "错误", f"获取推荐失败: {str(e)}")
    
    def _display_recommendations(self, recommendations):
        """显示推荐列表"""
        self._recipe_list.clear()
        
        for i, rec in enumerate(recommendations):
            recipe = rec.recipe
            
            item_text = f"{i + 1}. {recipe.name}\n"
            
            if rec.urgency_score > 0:
                item_text += f"   🔥 包含紧急食材 (匹配度: {rec.match_score:.0%})\n"
            else:
                item_text += f"   📋 匹配度: {rec.match_score:.0%}\n"
            
            item_text += f"   ⏱️ {recipe.cooking_time}分钟 | 🎯 {recipe.difficulty.value}"
            
            item = QListWidgetItem(item_text)
            item.setData(Qt.UserRole, i)
            
            if rec.urgency_score > 0:
                item.setForeground(QBrush(QColor("#FF6B6B")))
            
            self._recipe_list.addItem(item)
    
    def _on_recipe_selected(self, item: QListWidgetItem):
        """食谱选中"""
        index = item.data(Qt.UserRole)
        if index is None or index >= len(self._current_recommendations):
            return
        
        rec = self._current_recommendations[index]
        recipe = rec.recipe
        
        difficulty_labels = {
            DifficultyLevel.EASY: "⭐ 简单",
            DifficultyLevel.MEDIUM: "⭐⭐ 中等",
            DifficultyLevel.HARD: "⭐⭐⭐ 困难",
        }
        
        detail_text = f"""
<h2 style="color: #4A90D9;">{recipe.name}</h2>

<table style="width: 100%; border-collapse: collapse;">
<tr>
<td style="padding: 8px; background-color: #F5F7FA;"><b>菜系</b></td>
<td style="padding: 8px;">{recipe.cuisine.value}</td>
<td style="padding: 8px; background-color: #F5F7FA;"><b>难度</b></td>
<td style="padding: 8px;">{difficulty_labels.get(recipe.difficulty, recipe.difficulty.value)}</td>
</tr>
<tr>
<td style="padding: 8px; background-color: #F5F7FA;"><b>烹饪时间</b></td>
<td style="padding: 8px;">{recipe.cooking_time} 分钟</td>
<td style="padding: 8px; background-color: #F5F7FA;"><b>份量</b></td>
<td style="padding: 8px;">{recipe.servings} 人份</td>
</tr>
</table>

<p>{recipe.description}</p>

<h3 style="color: #4A90D9;">✅ 您拥有的食材</h3>
"""
        if rec.matched_ingredients:
            detail_text += "<ul>"
            for ing in rec.matched_ingredients:
                if ing in (self._urgent_ingredients or []):
                    detail_text += f"<li><span style='color: #FF6B6B; font-weight: bold;'>🔥 {ing} (即将过期)</span></li>"
                else:
                    detail_text += f"<li><span style='color: #00AA00;'>✅ {ing}</span></li>"
            detail_text += "</ul>"
        else:
            detail_text += "<p style='color: #999999;'>暂无匹配的必需食材</p>"
        
        detail_text += f"""
<h3 style="color: #4A90D9;">📋 必需食材</h3>
<ul>
"""
        for ing in recipe.ingredients:
            if ing in rec.matched_ingredients:
                detail_text += f"<li>✅ {ing}</li>"
            else:
                detail_text += f"<li><span style='color: #999999;'>❌ {ing}</span></li>"
        detail_text += "</ul>"
        
        if recipe.optional_ingredients:
            detail_text += f"""
<h3 style="color: #4A90D9;">🔧 可选配料</h3>
<p>{'、'.join(recipe.optional_ingredients)}</p>
"""
        
        if recipe.tags:
            detail_text += f"""
<h3 style="color: #4A90D9;">🏷️ 标签</h3>
<p style="background-color: #F5F7FA; padding: 8px; border-radius: 5px;">
{' | '.join([f'#{tag}' for tag in recipe.tags])}
</p>
"""
        
        self._recipe_detail.setHtml(detail_text)
    
    def _view_full_recipe(self):
        """查看完整食谱"""
        current_row = self._recipe_list.currentRow()
        if current_row < 0 or current_row >= len(self._current_recommendations):
            QMessageBox.information(self, "提示", "请先选择一个食谱")
            return
        
        rec = self._current_recommendations[current_row]
        recipe = rec.recipe
        
        difficulty_labels = {
            DifficultyLevel.EASY: "简单",
            DifficultyLevel.MEDIUM: "中等",
            DifficultyLevel.HARD: "困难",
        }
        
        steps_text = "\n".join([f"    步骤 {i + 1}: {step}" for i, step in enumerate(recipe.steps)])
        
        full_text = f"""
{'=' * 60}
{recipe.name}
{'=' * 60}

【基本信息】
  菜系: {recipe.cuisine.value}
  难度: {difficulty_labels.get(recipe.difficulty, recipe.difficulty.value)}
  烹饪时间: {recipe.cooking_time} 分钟
  份量: {recipe.servings} 人份

【简介】
  {recipe.description}

【必需食材】
  {'、'.join(recipe.ingredients)}

【可选配料】
  {'、'.join(recipe.optional_ingredients) if recipe.optional_ingredients else '无'}

【烹饪步骤】
{steps_text}

【标签】
  {'、'.join(recipe.tags) if recipe.tags else '无'}

{'=' * 60}
"""
        
        msg = QMessageBox(self)
        msg.setWindowTitle(f"完整食谱 - {recipe.name}")
        msg.setText(full_text)
        msg.setIcon(QMessageBox.Information)
        msg.setStyleSheet("""
            QMessageBox {
                min-width: 600px;
            }
            QLabel {
                font-family: Consolas, Microsoft YaHei;
                font-size: 12px;
            }
        """)
        msg.exec_()
