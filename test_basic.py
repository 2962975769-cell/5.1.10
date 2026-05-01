#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
基本功能测试脚本
"""

import sys
import os
import io
from datetime import date, timedelta

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_root)


def test_imports():
    """测试导入"""
    print("正在测试模块导入...")
    
    try:
        from config.config import config
        print("  [OK] 配置模块 - 应用名称:", config.APP_NAME)
    except Exception as e:
        print("  [FAIL] 配置模块导入失败:", e)
        return False
    
    try:
        from models.database import db
        from models.food_item import FoodItem, FoodCategory, FoodStatus
        print("  [OK] 数据模型模块")
    except Exception as e:
        print("  [FAIL] 数据模型模块导入失败:", e)
        return False
    
    try:
        from modules.shelf_life.calculator import shelf_life_calculator
        print("  [OK] 保质期计算模块")
    except Exception as e:
        print("  [FAIL] 保质期计算模块导入失败:", e)
        return False
    
    try:
        from modules.notification.alert_manager import alert_manager
        print("  [OK] 预警通知模块")
    except Exception as e:
        print("  [FAIL] 预警通知模块导入失败:", e)
        return False
    
    try:
        from modules.recipe.recommender import recipe_recommender
        recipes = recipe_recommender.get_all_recipes()
        print("  [OK] 食谱推荐模块 - 食谱数量:", len(recipes))
    except Exception as e:
        print("  [FAIL] 食谱推荐模块导入失败:", e)
        return False
    
    try:
        from modules.report.generator import report_generator
        print("  [OK] 报告生成模块")
    except Exception as e:
        print("  [FAIL] 报告生成模块导入失败:", e)
        return False
    
    try:
        from modules.ocr.ocr_engine import ocr_engine
        print("  [OK] OCR识别模块")
    except Exception as e:
        print("  [FAIL] OCR识别模块导入失败:", e)
        return False
    
    try:
        from modules.camera.camera_capture import camera_capture
        print("  [OK] 摄像头捕获模块")
    except Exception as e:
        print("  [FAIL] 摄像头捕获模块导入失败:", e)
        return False
    
    return True


def test_database():
    """测试数据库"""
    print("\n正在测试数据库功能...")
    
    try:
        from models.database import db
        from models.food_item import FoodItem, FoodCategory, FoodStatus
        from datetime import date, timedelta
        
        test_item = FoodItem(
            name="测试食品-苹果",
            category=FoodCategory.FRUITS,
            quantity=2.0,
            unit="个",
            purchase_date=date.today(),
            expiry_date=date.today() + timedelta(days=7),
            storage_condition="refrigerated",
            price=5.5,
        )
        
        item_id = db.add_food_item(test_item)
        print("  [OK] 添加测试食品成功 (ID:", item_id, ")")
        
        retrieved = db.get_food_item(item_id)
        if retrieved and retrieved.name == "测试食品-苹果":
            print("  [OK] 查询测试食品成功")
        else:
            print("  [FAIL] 查询测试食品失败")
            return False
        
        stats = db.get_statistics()
        print("  [OK] 数据库统计: 总库存", stats['total_items'], "件")
        
        if db.delete_food_item(item_id):
            print("  [OK] 删除测试食品成功")
        else:
            print("  [FAIL] 删除测试食品失败")
        
        return True
        
    except Exception as e:
        print("  [FAIL] 数据库测试失败:", e)
        import traceback
        traceback.print_exc()
        return False


def test_shelf_life():
    """测试保质期计算"""
    print("\n正在测试保质期计算...")
    
    try:
        from modules.shelf_life.calculator import shelf_life_calculator
        from datetime import date, timedelta
        
        purchase_date = date.today()
        expiry_date = purchase_date + timedelta(days=7)
        
        result = shelf_life_calculator.calculate(
            original_expiry_date=expiry_date,
            purchase_date=purchase_date,
            storage_condition='refrigerated',
            category='水果'
        )
        
        print("  原始保质期:", expiry_date)
        print("  调整后保质期:", result.adjusted_expiry_date)
        print("  剩余天数:", result.days_remaining)
        print("  风险等级:", result.risk_level)
        print("  建议:", result.recommendations[:2] if result.recommendations else [])
        print("  [OK] 保质期计算成功")
        
        recommended = shelf_life_calculator.get_recommended_storage('肉类')
        print("  [OK] 肉类推荐储存条件:", recommended)
        
        return True
        
    except Exception as e:
        print("  [FAIL] 保质期计算测试失败:", e)
        import traceback
        traceback.print_exc()
        return False


def test_recipe_recommender():
    """测试食谱推荐"""
    print("\n正在测试食谱推荐...")
    
    try:
        from modules.recipe.recommender import recipe_recommender, CuisineType
        
        available_ingredients = ['番茄', '鸡蛋', '米饭', '猪肉']
        urgent_ingredients = ['番茄']
        
        recommendations = recipe_recommender.recommend(
            available_ingredients=available_ingredients,
            urgent_ingredients=urgent_ingredients,
            cuisine=CuisineType.CHINESE,
            max_results=3
        )
        
        print("  可用食材:", available_ingredients)
        print("  紧急食材:", urgent_ingredients)
        
        if recommendations:
            for i, rec in enumerate(recommendations[:3], 1):
                print("\n  推荐", i, ":", rec.recipe.name)
                print("     匹配度:", f"{rec.match_score:.0%}")
                print("     已匹配食材:", rec.matched_ingredients)
                print("     烹饪时间:", rec.recipe.cooking_time, "分钟")
        else:
            print("  没有找到合适的推荐")
        
        print("  [OK] 食谱推荐成功")
        
        stats = recipe_recommender.get_recipe_statistics()
        print("  [OK] 食谱统计: 共", stats['total_recipes'], "个食谱")
        
        return True
        
    except Exception as e:
        print("  [FAIL] 食谱推荐测试失败:", e)
        import traceback
        traceback.print_exc()
        return False


def test_alert_manager():
    """测试预警管理器"""
    print("\n正在测试预警管理器...")
    
    try:
        from modules.notification.alert_manager import alert_manager, AlertLevel
        from models.food_item import FoodItem, FoodCategory, FoodStatus
        from datetime import date, timedelta
        
        test_items = []
        
        expired_item = FoodItem(
            name="过期牛奶",
            category=FoodCategory.DAIRY,
            purchase_date=date.today() - timedelta(days=20),
            expiry_date=date.today() - timedelta(days=5),
            status=FoodStatus.ACTIVE,
        )
        test_items.append(expired_item)
        
        critical_item = FoodItem(
            name="紧急面包",
            category=FoodCategory.BAKED,
            purchase_date=date.today() - timedelta(days=3),
            expiry_date=date.today(),
            status=FoodStatus.ACTIVE,
        )
        test_items.append(critical_item)
        
        normal_item = FoodItem(
            name="正常大米",
            category=FoodCategory.GRAINS,
            purchase_date=date.today(),
            expiry_date=date.today() + timedelta(days=90),
            status=FoodStatus.ACTIVE,
        )
        test_items.append(normal_item)
        
        for item in test_items:
            level = alert_manager.get_alert_level(item.days_remaining)
            print("  ", item.name, ": 剩余", item.days_remaining, "天, 级别:", level.value)
        
        stats = alert_manager.get_statistics(test_items)
        print("  紧急预警数量:", stats['urgent_count'])
        
        print("  [OK] 预警管理器测试成功")
        
        return True
        
    except Exception as e:
        print("  [FAIL] 预警管理器测试失败:", e)
        import traceback
        traceback.print_exc()
        return False


def main():
    """主测试函数"""
    print("=" * 60)
    print("  智能临期食品管家 - 基本功能测试")
    print("=" * 60)
    
    all_passed = True
    
    all_passed = test_imports() and all_passed
    all_passed = test_database() and all_passed
    all_passed = test_shelf_life() and all_passed
    all_passed = test_recipe_recommender() and all_passed
    all_passed = test_alert_manager() and all_passed
    
    print("\n" + "=" * 60)
    if all_passed:
        print("  [OK] 所有测试通过！")
    else:
        print("  [FAIL] 部分测试失败，请检查错误信息")
    print("=" * 60)
    
    print("\n要运行完整的GUI应用程序，请执行:")
    print("  python main.py")
    print("\n建议先安装依赖包:")
    print("  pip install PyQt5")
    print("  pip install matplotlib pandas (用于图表功能)")
    print("  pip install opencv-python pytesseract (用于摄像头和OCR功能)")
    
    return all_passed


if __name__ == '__main__':
    main()
