#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
OCR识别引擎模块
"""

import re
import os
import tempfile
from datetime import date, timedelta
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass


@dataclass
class OCRResult:
    """OCR识别结果"""
    food_name: str = ""
    purchase_date: Optional[date] = None
    expiry_date: Optional[date] = None
    quantity: float = 1.0
    unit: str = "个"
    price: Optional[float] = None
    brand: Optional[str] = None
    category: str = "其他"
    confidence: float = 0.0
    raw_text: str = ""


@dataclass
class ReceiptItem:
    """小票商品项"""
    name: str = ""
    price: float = 0.0
    quantity: float = 1.0
    unit: str = "个"


class OCREngine:
    """OCR识别引擎"""
    
    def __init__(self):
        self._date_patterns = [
            r'(\d{4})[-/\.](\d{1,2})[-/\.](\d{1,2})',
            r'(\d{1,2})[-/\.](\d{1,2})[-/\.](\d{4})',
            r'(\d{4})(\d{2})(\d{2})',
            r'(\d{2})[-/\.](\d{2})[-/\.](\d{2})',
        ]
        
        self._price_patterns = [
            r'[￥¥]?\s*(\d+\.?\d*)\s*元?',
            r'价格?[：:]\s*(\d+\.?\d*)',
            r'单价?[：:]\s*(\d+\.?\d*)',
            r'\*\s*(\d+\.?\d*)\s*\*',
        ]
        
        self._quantity_patterns = [
            r'(\d+\.?\d*)\s*[xX×]\s*',
            r'[xX×]\s*(\d+\.?\d*)',
            r'数量[：:]\s*(\d+\.?\d*)',
        ]
        
        self._food_keywords = [
            ('水果', ['苹果', '香蕉', '橙子', '橘子', '葡萄', '西瓜', '草莓', '芒果', '梨', '桃子', '樱桃', '榴莲', '火龙果', '柚子', '柠檬']),
            ('蔬菜', ['白菜', '青菜', '萝卜', '黄瓜', '西红柿', '土豆', '茄子', '辣椒', '豆角', '芹菜', '菠菜', '洋葱', '大蒜', '生姜', '胡萝卜', '西兰花', '菜花']),
            ('肉类', ['猪肉', '牛肉', '羊肉', '鸡肉', '鸭肉', '鹅肉', '排骨', '肉馅', '五花肉', '里脊', '鸡腿', '鸡翅']),
            ('海鲜', ['鱼', '虾', '蟹', '鲍鱼', '海参', '鱿鱼', '章鱼', '扇贝', '牡蛎', '蛤蜊', '带鱼', '黄鱼']),
            ('乳制品', ['牛奶', '酸奶', '奶酪', '芝士', '黄油', '奶油', '奶粉', '炼乳']),
            ('谷物', ['大米', '面粉', '面条', '面包', '馒头', '包子', '饺子', '馄饨', '燕麦', '小米', '玉米']),
            ('零食', ['饼干', '薯片', '巧克力', '糖果', '果冻', '坚果', '瓜子', '花生', '膨化食品']),
            ('饮料', ['矿泉水', '可乐', '雪碧', '果汁', '奶茶', '咖啡', '茶', '啤酒', '白酒', '红酒']),
            ('调料', ['盐', '酱油', '醋', '料酒', '蚝油', '生抽', '老抽', '鸡精', '味精', '花椒', '八角', '桂皮']),
        ]
        
        self._shelf_life_rules = {
            '水果': 7,
            '蔬菜': 5,
            '肉类': 3,
            '海鲜': 2,
            '乳制品': 14,
            '谷物': 90,
            '零食': 180,
            '饮料': 180,
            '调料': 365,
            '烘焙食品': 5,
            '冷冻食品': 180,
            '罐头食品': 730,
            '其他': 30,
        }
    
    def recognize_image(self, image_path: str, image_type: str = 'auto') -> OCRResult:
        """
        识别图像中的食品信息
        image_type: 'receipt' (小票), 'package' (包装), 'auto' (自动检测)
        """
        try:
            text = self._extract_text(image_path)
            
            if image_type == 'auto':
                image_type = self._detect_image_type(text)
            
            if image_type == 'receipt':
                return self._parse_receipt(text, image_path)
            else:
                return self._parse_package(text, image_path)
                
        except Exception as e:
            return OCRResult(
                confidence=0.0,
                raw_text=str(e)
            )
    
    def _extract_text(self, image_path: str) -> str:
        """从图像中提取文本（模拟OCR）"""
        try:
            from PIL import Image
            try:
                import pytesseract
                try:
                    pytesseract.get_tesseract_version()
                except Exception:
                    pass
                else:
                    from config.config import config
                    ocr_config = config.ocr_config
                    text = pytesseract.image_to_string(
                        Image.open(image_path),
                        lang=ocr_config.get('language', 'chi_sim+eng')
                    )
                    return text
            except ImportError:
                pass
        except Exception:
            pass
        
        return ""
    
    def _detect_image_type(self, text: str) -> str:
        """检测图像类型是小票还是包装"""
        receipt_indicators = [
            '小票', '收银', '收款', '合计', '找零', '会员', '积分',
            '收银台', '收银员', '流水号', '单号',
            '合计', '总计', '应收', '实收', '现金', '微信', '支付宝'
        ]
        
        package_indicators = [
            '保质期', '生产日期', '有效期', '过期', '食用期限',
            '储存条件', '贮存', '冷藏', '冷冻', '常温',
            '配料', '成分', '净含量', '规格', '产品标准号',
            '生产许可证', 'SC', 'QS', '制造商', '生产商'
        ]
        
        receipt_score = sum(1 for indicator in receipt_indicators if indicator in text)
        package_score = sum(1 for indicator in package_indicators if indicator in text)
        
        return 'receipt' if receipt_score > package_score else 'package'
    
    def _parse_receipt(self, text: str, image_path: str) -> OCRResult:
        """解析小票内容"""
        result = OCRResult(raw_text=text)
        
        purchase_date = self._extract_date(text)
        if purchase_date:
            result.purchase_date = purchase_date
        
        items = self._extract_receipt_items(text)
        if items:
            main_item = items[0]
            result.food_name = main_item.name
            result.price = main_item.price
            result.quantity = main_item.quantity
            result.unit = main_item.unit
            
            result.category = self._guess_category(main_item.name)
            
            if purchase_date:
                shelf_life_days = self._shelf_life_rules.get(result.category, 30)
                result.expiry_date = purchase_date + timedelta(days=shelf_life_days)
        
        result.confidence = 0.6 if result.food_name else 0.3
        return result
    
    def _parse_package(self, text: str, image_path: str) -> OCRResult:
        """解析食品包装内容"""
        result = OCRResult(raw_text=text)
        
        expiry_date = self._extract_expiry_date(text)
        if expiry_date:
            result.expiry_date = expiry_date
        
        purchase_date = self._extract_production_date(text)
        if purchase_date:
            result.purchase_date = purchase_date
        elif expiry_date:
            result.purchase_date = date.today()
        
        food_name = self._extract_food_name(text)
        if food_name:
            result.food_name = food_name
            result.category = self._guess_category(food_name)
        
        brand = self._extract_brand(text)
        if brand:
            result.brand = brand
        
        result.confidence = 0.5 if result.food_name or result.expiry_date else 0.2
        return result
    
    def _extract_date(self, text: str) -> Optional[date]:
        """提取日期"""
        for pattern in self._date_patterns:
            matches = re.findall(pattern, text)
            for match in matches:
                try:
                    if len(match) == 3:
                        year, month, day = self._parse_date_parts(match)
                        if year and month and day:
                            return date(year, month, day)
                except (ValueError, TypeError):
                    continue
        return None
    
    def _parse_date_parts(self, parts: Tuple[str, ...]) -> Tuple[Optional[int], Optional[int], Optional[int]]:
        """解析日期部分"""
        nums = [int(p) for p in parts]
        
        if nums[0] >= 2000:
            year = nums[0]
            month = nums[1]
            day = nums[2]
        elif nums[2] >= 2000:
            year = nums[2]
            month = nums[0]
            day = nums[1]
        elif nums[0] <= 31 and nums[1] <= 12:
            year = 2000 + nums[2] if nums[2] < 100 else nums[2]
            month = nums[1]
            day = nums[0]
        else:
            year = 2000 + nums[0] if nums[0] < 100 else nums[0]
            month = nums[1]
            day = nums[2]
        
        if 1 <= month <= 12 and 1 <= day <= 31:
            return year, month, day
        
        return None, None, None
    
    def _extract_expiry_date(self, text: str) -> Optional[date]:
        """提取保质期/过期日期"""
        expiry_keywords = ['保质期', '有效期', '过期', '食用期限', '保质期至', '有效期至', 'best before', 'expiry']
        
        for keyword in expiry_keywords:
            idx = text.lower().find(keyword.lower())
            if idx >= 0:
                context = text[max(0, idx-20):min(len(text), idx+50)]
                date_result = self._extract_date(context)
                if date_result:
                    return date_result
        
        return self._extract_date(text)
    
    def _extract_production_date(self, text: str) -> Optional[date]:
        """提取生产日期"""
        production_keywords = ['生产日期', '生产日', '制造日期', '出厂日期', 'production date']
        
        for keyword in production_keywords:
            idx = text.lower().find(keyword.lower())
            if idx >= 0:
                context = text[max(0, idx-10):min(len(text), idx+40)]
                date_result = self._extract_date(context)
                if date_result:
                    return date_result
        
        return None
    
    def _extract_food_name(self, text: str) -> str:
        """提取食品名称"""
        name_keywords = ['产品名称', '品名', '食品名称', '商品名称', 'product name']
        
        for keyword in name_keywords:
            pattern = f'{keyword}[：:\\s]+([^\\n\\r，。；]+)'
            match = re.search(pattern, text)
            if match:
                return match.group(1).strip()
        
        food_words = []
        for category, keywords in self._food_keywords:
            for keyword in keywords:
                if keyword in text:
                    food_words.append(keyword)
        
        if food_words:
            return food_words[0]
        
        return ""
    
    def _extract_brand(self, text: str) -> Optional[str]:
        """提取品牌"""
        brand_keywords = ['品牌', '出品', '生产商', '制造商', '品牌商']
        
        for keyword in brand_keywords:
            pattern = f'{keyword}[：:\\s]+([^\\n\\r，。；]+)'
            match = re.search(pattern, text)
            if match:
                return match.group(1).strip()
        
        return None
    
    def _extract_price(self, text: str) -> Optional[float]:
        """提取价格"""
        for pattern in self._price_patterns:
            match = re.search(pattern, text)
            if match:
                try:
                    return float(match.group(1))
                except (ValueError, TypeError):
                    continue
        return None
    
    def _extract_quantity(self, text: str) -> Tuple[float, str]:
        """提取数量和单位"""
        for pattern in self._quantity_patterns:
            match = re.search(pattern, text)
            if match:
                try:
                    return float(match.group(1)), "个"
                except (ValueError, TypeError):
                    continue
        
        unit_patterns = [
            (r'(\d+\.?\d*)\s*(kg|千克|公斤)', 1.0),
            (r'(\d+\.?\d*)\s*(g|克)', 1.0),
            (r'(\d+\.?\d*)\s*(ml|毫升)', 1.0),
            (r'(\d+\.?\d*)\s*(l|升)', 1.0),
            (r'(\d+)\s*个', 1.0),
            (r'(\d+)\s*袋', 1.0),
            (r'(\d+)\s*包', 1.0),
            (r'(\d+)\s*盒', 1.0),
            (r'(\d+)\s*瓶', 1.0),
            (r'(\d+)\s*罐', 1.0),
        ]
        
        for pattern, default_qty in unit_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                try:
                    quantity = float(match.group(1))
                    unit = match.group(2) if len(match.groups()) > 1 else "个"
                    return quantity, unit
                except (ValueError, TypeError):
                    continue
        
        return 1.0, "个"
    
    def _extract_receipt_items(self, text: str) -> List[ReceiptItem]:
        """提取小票中的商品列表"""
        items = []
        lines = text.split('\n')
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            price = self._extract_price(line)
            quantity, unit = self._extract_quantity(line)
            
            name_parts = []
            for category, keywords in self._food_keywords:
                for keyword in keywords:
                    if keyword in line:
                        name_parts.append(keyword)
            
            if name_parts and price:
                item = ReceiptItem(
                    name="、".join(name_parts),
                    price=price,
                    quantity=quantity,
                    unit=unit
                )
                items.append(item)
            elif price:
                clean_name = re.sub(r'[￥¥0-9\.\s,xX××]+', '', line).strip()
                clean_name = re.sub(r'^[、。，；：]+|[、。，；：]+$', '', clean_name).strip()
                if clean_name and len(clean_name) > 1:
                    item = ReceiptItem(
                        name=clean_name,
                        price=price,
                        quantity=quantity,
                        unit=unit
                    )
                    items.append(item)
        
        return items
    
    def _guess_category(self, name: str) -> str:
        """根据名称猜测类别"""
        for category, keywords in self._food_keywords:
            for keyword in keywords:
                if keyword in name:
                    return category
        return '其他'
    
    def recognize_receipt_items(self, image_path: str) -> List[OCRResult]:
        """从小票中识别多个商品"""
        result = self.recognize_image(image_path, 'receipt')
        text = result.raw_text
        
        items = []
        receipt_items = self._extract_receipt_items(text)
        purchase_date = self._extract_date(text)
        
        for receipt_item in receipt_items:
            item = OCRResult()
            item.food_name = receipt_item.name
            item.price = receipt_item.price
            item.quantity = receipt_item.quantity
            item.unit = receipt_item.unit
            item.category = self._guess_category(receipt_item.name)
            item.purchase_date = purchase_date or date.today()
            
            shelf_life_days = self._shelf_life_rules.get(item.category, 30)
            item.expiry_date = item.purchase_date + timedelta(days=shelf_life_days)
            
            item.confidence = 0.5
            item.raw_text = text
            items.append(item)
        
        return items if items else [result]


ocr_engine = OCREngine()
