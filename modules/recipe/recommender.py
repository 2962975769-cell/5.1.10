#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
智能食谱推荐模块
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Set
from enum import Enum
import re


class CuisineType(Enum):
    """菜系类型"""
    CHINESE = "中式"
    WESTERN = "西式"
    JAPANESE = "日式"
    KOREAN = "韩式"
    SOUTHEAST_ASIAN = "东南亚"
    ANY = "任意"


class DifficultyLevel(Enum):
    """难度级别"""
    EASY = "简单"
    MEDIUM = "中等"
    HARD = "困难"


@dataclass
class Recipe:
    """食谱数据模型"""
    id: int
    name: str
    cuisine: CuisineType
    difficulty: DifficultyLevel
    ingredients: List[str]
    optional_ingredients: List[str]
    steps: List[str]
    cooking_time: int
    servings: int
    tags: List[str] = field(default_factory=list)
    description: str = ""
    
    match_score: float = 0.0
    matched_ingredients: List[str] = field(default_factory=list)
    missing_ingredients: List[str] = field(default_factory=list)


@dataclass
class RecommendationResult:
    """推荐结果"""
    recipe: Recipe
    match_score: float
    matched_ingredients: List[str]
    missing_ingredients: List[str]
    urgency_score: float


class RecipeRecommender:
    """食谱推荐器"""
    
    def __init__(self):
        self._recipes: List[Recipe] = []
        self._init_default_recipes()
        self._ingredient_categories = self._init_ingredient_categories()
    
    def _init_default_recipes(self):
        """初始化默认食谱库"""
        default_recipes = [
            {
                'name': '番茄炒蛋',
                'cuisine': CuisineType.CHINESE,
                'difficulty': DifficultyLevel.EASY,
                'ingredients': ['番茄', '鸡蛋'],
                'optional_ingredients': ['葱花', '盐', '糖', '食用油'],
                'steps': [
                    '番茄切块，鸡蛋打散加少许盐',
                    '锅中倒油，油热后倒入蛋液',
                    '鸡蛋炒至凝固后盛出备用',
                    '锅中再加少许油，放入番茄翻炒',
                    '番茄出汁后加入炒好的鸡蛋',
                    '加盐和少许糖调味，翻炒均匀即可'
                ],
                'cooking_time': 15,
                'servings': 2,
                'tags': ['快手菜', '家常菜', '下饭菜'],
                'description': '经典家常菜，酸甜可口，简单易做'
            },
            {
                'name': '红烧排骨',
                'cuisine': CuisineType.CHINESE,
                'difficulty': DifficultyLevel.MEDIUM,
                'ingredients': ['排骨'],
                'optional_ingredients': ['生姜', '大蒜', '酱油', '料酒', '冰糖', '八角', '桂皮'],
                'steps': [
                    '排骨冷水下锅焯水，去除血沫后洗净',
                    '锅中倒油，放入冰糖小火炒至焦糖色',
                    '放入排骨翻炒上色',
                    '加入生姜、大蒜、八角、桂皮炒香',
                    '倒入料酒、酱油，加入没过排骨的热水',
                    '大火烧开后转小火炖40-60分钟',
                    '大火收汁即可出锅'
                ],
                'cooking_time': 90,
                'servings': 4,
                'tags': ['硬菜', '宴客菜', '下饭'],
                'description': '色泽红亮，肉质软烂，甜咸适中'
            },
            {
                'name': '蒜蓉西兰花',
                'cuisine': CuisineType.CHINESE,
                'difficulty': DifficultyLevel.EASY,
                'ingredients': ['西兰花'],
                'optional_ingredients': ['大蒜', '盐', '蚝油', '食用油'],
                'steps': [
                    '西兰花掰成小朵，用盐水浸泡10分钟后洗净',
                    '大蒜切末',
                    '锅中烧开水，加少许盐和油，放入西兰花焯水1分钟',
                    '捞出西兰花过凉水，沥干水分',
                    '锅中倒油，小火炒香蒜末',
                    '放入西兰花翻炒，加蚝油和盐调味',
                    '翻炒均匀即可出锅'
                ],
                'cooking_time': 15,
                'servings': 2,
                'tags': ['素菜', '健康', '快手'],
                'description': '清淡健康，蒜香浓郁，保留西兰花的脆嫩'
            },
            {
                'name': '酸辣土豆丝',
                'cuisine': CuisineType.CHINESE,
                'difficulty': DifficultyLevel.EASY,
                'ingredients': ['土豆'],
                'optional_ingredients': ['干辣椒', '花椒', '醋', '盐', '葱花', '食用油'],
                'steps': [
                    '土豆去皮切丝，用清水浸泡去除淀粉',
                    '干辣椒切段，准备葱花',
                    '锅中倒油，小火炒香花椒和干辣椒',
                    '捞出花椒，放入土豆丝大火快炒',
                    '加入醋继续翻炒',
                    '加盐调味，出锅前撒葱花'
                ],
                'cooking_time': 20,
                'servings': 2,
                'tags': ['素菜', '下饭菜', '快手'],
                'description': '酸辣爽脆，开胃下饭，经典家常素菜'
            },
            {
                'name': '清蒸鲈鱼',
                'cuisine': CuisineType.CHINESE,
                'difficulty': DifficultyLevel.MEDIUM,
                'ingredients': ['鲈鱼'],
                'optional_ingredients': ['生姜', '葱', '蒸鱼豉油', '料酒', '食用油'],
                'steps': [
                    '鲈鱼处理干净，在鱼身两面划几刀',
                    '鱼身上放姜片和葱段，淋少许料酒腌制10分钟',
                    '水烧开后放入鱼，大火蒸8-10分钟',
                    '蒸好后倒掉盘中的水，去掉姜片葱段',
                    '鱼身上放新鲜葱丝，淋上蒸鱼豉油',
                    '另起锅烧热油，浇在葱丝上激发香气'
                ],
                'cooking_time': 25,
                'servings': 3,
                'tags': ['海鲜', '清淡', '宴客'],
                'description': '鲜嫩滑口，原汁原味，营养丰富'
            },
            {
                'name': '红烧肉',
                'cuisine': CuisineType.CHINESE,
                'difficulty': DifficultyLevel.MEDIUM,
                'ingredients': ['猪肉', '五花肉'],
                'optional_ingredients': ['生姜', '大蒜', '酱油', '料酒', '冰糖', '八角', '桂皮', '香叶'],
                'steps': [
                    '五花肉切成3厘米见方的块',
                    '冷水下锅焯水，去除血沫后洗净沥干',
                    '锅中放少许油，放入冰糖小火炒至焦糖色',
                    '放入五花肉翻炒上色',
                    '加入生姜、大蒜、八角、桂皮、香叶炒香',
                    '倒入料酒、酱油，加入没过肉的热水',
                    '大火烧开后转小火炖1.5-2小时',
                    '大火收汁，汤汁浓稠即可'
                ],
                'cooking_time': 120,
                'servings': 4,
                'tags': ['硬菜', '宴客', '经典'],
                'description': '肥而不腻，入口即化，色泽红亮诱人'
            },
            {
                'name': '宫保鸡丁',
                'cuisine': CuisineType.CHINESE,
                'difficulty': DifficultyLevel.MEDIUM,
                'ingredients': ['鸡肉', '鸡胸肉'],
                'optional_ingredients': ['花生', '干辣椒', '花椒', '葱', '生姜', '大蒜', '酱油', '醋', '糖', '料酒', '淀粉'],
                'steps': [
                    '鸡胸肉切丁，用料酒、酱油、淀粉腌制15分钟',
                    '调酱汁：酱油、醋、糖、淀粉、少许水',
                    '花生炸至金黄备用',
                    '锅中倒油，放入鸡丁滑炒至变色盛出',
                    '锅中留底油，小火炒香花椒和干辣椒',
                    '放入葱姜蒜爆香，加入鸡丁翻炒',
                    '倒入调好的酱汁，快速翻炒',
                    '出锅前加入花生，翻炒均匀即可'
                ],
                'cooking_time': 30,
                'servings': 3,
                'tags': ['经典', '下饭菜', '微辣'],
                'description': '鸡肉滑嫩，花生酥脆，麻辣鲜香，酸甜适中'
            },
            {
                'name': '麻婆豆腐',
                'cuisine': CuisineType.CHINESE,
                'difficulty': DifficultyLevel.EASY,
                'ingredients': ['豆腐'],
                'optional_ingredients': ['猪肉馅', '豆瓣酱', '花椒粉', '辣椒粉', '葱', '生姜', '大蒜', '酱油', '淀粉'],
                'steps': [
                    '豆腐切成2厘米见方的块',
                    '锅中烧开水，加少许盐，放入豆腐焯水1分钟',
                    '捞出豆腐过凉水，沥干备用',
                    '锅中倒油，放入肉馅炒散',
                    '加入豆瓣酱炒出红油',
                    '加入葱姜蒜爆香，加适量水',
                    '放入豆腐，轻轻推动不要搅碎',
                    '加酱油调味，小火煮5分钟',
                    '用淀粉水勾芡，出锅前撒花椒粉和葱花'
                ],
                'cooking_time': 25,
                'servings': 2,
                'tags': ['川菜', '下饭菜', '麻辣'],
                'description': '麻辣鲜香，豆腐嫩滑，经典川菜代表作'
            },
            {
                'name': '鸡蛋炒饭',
                'cuisine': CuisineType.CHINESE,
                'difficulty': DifficultyLevel.EASY,
                'ingredients': ['米饭', '鸡蛋'],
                'optional_ingredients': ['葱', '盐', '食用油'],
                'steps': [
                    '鸡蛋打散，隔夜米饭提前打散',
                    '锅中倒油，油热后倒入蛋液',
                    '鸡蛋半凝固时倒入米饭',
                    '大火快速翻炒，让米饭裹上蛋液',
                    '加盐调味，出锅前撒葱花',
                    '翻炒均匀即可出锅'
                ],
                'cooking_time': 10,
                'servings': 1,
                'tags': ['主食', '快手', '一人食'],
                'description': '简单快手，粒粒分明，蛋香浓郁'
            },
            {
                'name': '蔬菜沙拉',
                'cuisine': CuisineType.WESTERN,
                'difficulty': DifficultyLevel.EASY,
                'ingredients': ['生菜', '番茄', '黄瓜'],
                'optional_ingredients': ['紫甘蓝', '洋葱', '橄榄油', '醋', '盐', '黑胡椒', '柠檬汁'],
                'steps': [
                    '生菜洗净撕成小片',
                    '番茄切块，黄瓜切片',
                    '紫甘蓝切丝，洋葱切圈',
                    '所有蔬菜放入大碗中',
                    '淋上橄榄油和醋',
                    '加盐、黑胡椒、柠檬汁调味',
                    '轻轻拌匀即可'
                ],
                'cooking_time': 10,
                'servings': 2,
                'tags': ['健康', '轻食', '减脂'],
                'description': '清爽健康，低卡低脂，适合减脂期食用'
            },
            {
                'name': '意大利面',
                'cuisine': CuisineType.WESTERN,
                'difficulty': DifficultyLevel.EASY,
                'ingredients': ['意大利面', '番茄'],
                'optional_ingredients': ['洋葱', '大蒜', '番茄酱', '橄榄油', '盐', '黑胡椒', '罗勒', '芝士粉'],
                'steps': [
                    '锅中烧大量水，加盐，放入意大利面按包装说明煮至弹牙',
                    '洋葱、大蒜切碎，番茄切块',
                    '锅中倒橄榄油，炒香洋葱和大蒜',
                    '加入番茄炒软出汁',
                    '加番茄酱调味，小火煮10分钟',
                    '煮好的意面沥干，加入酱汁中拌匀',
                    '撒黑胡椒、罗勒和芝士粉即可'
                ],
                'cooking_time': 30,
                'servings': 2,
                'tags': ['意面', '西餐', '经典'],
                'description': '经典番茄意面，酸甜可口，简单美味'
            },
            {
                'name': '日式煎饺',
                'cuisine': CuisineType.JAPANESE,
                'difficulty': DifficultyLevel.MEDIUM,
                'ingredients': ['饺子皮', '猪肉馅', '白菜'],
                'optional_ingredients': ['韭菜', '生姜', '大蒜', '酱油', '料酒', '香油', '淀粉', '食用油'],
                'steps': [
                    '白菜切碎，加盐腌制10分钟后挤干水分',
                    '猪肉馅加入酱油、料酒、香油、姜末搅拌',
                    '加入白菜和韭菜拌匀',
                    '饺子皮包入馅料，捏成半月形',
                    '锅中倒油，放入饺子，小火煎至底部金黄',
                    '加入淀粉水（约没过饺子底部1/3）',
                    '盖上锅盖，中小火煮至水分收干',
                    '底部形成脆壳后即可出锅'
                ],
                'cooking_time': 40,
                'servings': 3,
                'tags': ['日式', '主食', '点心'],
                'description': '外皮酥脆，馅料多汁，日式经典美味'
            },
        ]
        
        for idx, recipe_data in enumerate(default_recipes):
            recipe = Recipe(
                id=idx + 1,
                name=recipe_data['name'],
                cuisine=recipe_data['cuisine'],
                difficulty=recipe_data['difficulty'],
                ingredients=recipe_data['ingredients'],
                optional_ingredients=recipe_data['optional_ingredients'],
                steps=recipe_data['steps'],
                cooking_time=recipe_data['cooking_time'],
                servings=recipe_data['servings'],
                tags=recipe_data['tags'],
                description=recipe_data['description'],
            )
            self._recipes.append(recipe)
    
    def _init_ingredient_categories(self) -> Dict[str, List[str]]:
        """初始化食材分类"""
        return {
            '肉类': ['猪肉', '牛肉', '羊肉', '鸡肉', '鸭肉', '鹅肉', '排骨', '肉馅', '五花肉', '里脊', '鸡腿', '鸡翅', '鸡胸肉'],
            '海鲜': ['鱼', '虾', '蟹', '鲍鱼', '海参', '鱿鱼', '章鱼', '扇贝', '牡蛎', '蛤蜊', '带鱼', '黄鱼', '鲈鱼'],
            '蔬菜': ['白菜', '青菜', '萝卜', '胡萝卜', '黄瓜', '西红柿', '番茄', '土豆', '茄子', '辣椒', '豆角', '芹菜', '菠菜', '洋葱', '大蒜', '生姜', '西兰花', '菜花', '韭菜', '生菜', '紫甘蓝'],
            '豆制品': ['豆腐', '豆皮', '豆干', '豆浆'],
            '蛋类': ['鸡蛋', '鸭蛋', '鹅蛋'],
            '主食': ['米饭', '面条', '面包', '馒头', '包子', '饺子', '饺子皮', '馄饨', '意大利面'],
            '水果': ['苹果', '香蕉', '橙子', '橘子', '葡萄', '西瓜', '草莓', '芒果', '梨', '桃子', '樱桃', '榴莲', '火龙果', '柚子', '柠檬'],
        }
    
    def add_recipe(self, recipe: Recipe):
        """添加食谱"""
        recipe.id = len(self._recipes) + 1
        self._recipes.append(recipe)
    
    def get_all_recipes(self) -> List[Recipe]:
        """获取所有食谱"""
        return self._recipes.copy()
    
    def recommend(
        self,
        available_ingredients: List[str],
        urgent_ingredients: List[str] = None,
        cuisine: CuisineType = CuisineType.ANY,
        max_results: int = 5,
    ) -> List[RecommendationResult]:
        """
        推荐食谱
        
        Args:
            available_ingredients: 可用食材列表
            urgent_ingredients: 紧急食材（即将过期）
            cuisine: 菜系偏好
            max_results: 最大返回数量
        
        Returns:
            推荐结果列表
        """
        urgent_ingredients = urgent_ingredients or []
        
        available_set = self._normalize_ingredients(available_ingredients)
        urgent_set = self._normalize_ingredients(urgent_ingredients)
        
        results = []
        
        for recipe in self._recipes:
            if cuisine != CuisineType.ANY and recipe.cuisine != cuisine:
                continue
            
            recipe_ingredients = self._normalize_ingredients(recipe.ingredients)
            recipe_optional = self._normalize_ingredients(recipe.optional_ingredients)
            
            all_recipe_ingredients = recipe_ingredients | recipe_optional
            matched = available_set & all_recipe_ingredients
            required_matched = available_set & recipe_ingredients
            
            if len(recipe_ingredients) > 0:
                match_ratio = len(required_matched) / len(recipe_ingredients)
            else:
                match_ratio = 0
            
            if len(urgent_set) > 0:
                urgent_matched = urgent_set & all_recipe_ingredients
                if len(urgent_matched) > 0:
                    urgency_score = len(urgent_matched) / len(urgent_set)
                    match_ratio += urgency_score * 0.5
            
            if match_ratio > 0:
                matched_ingredients = list(matched)
                missing_ingredients = list(recipe_ingredients - available_set)
                
                result = RecommendationResult(
                    recipe=recipe,
                    match_score=match_ratio,
                    matched_ingredients=matched_ingredients,
                    missing_ingredients=missing_ingredients,
                    urgency_score=sum(1 for ing in urgent_set if ing in all_recipe_ingredients) / max(1, len(urgent_set)),
                )
                results.append(result)
        
        results.sort(key=lambda x: (x.urgency_score, x.match_score), reverse=True)
        
        return results[:max_results]
    
    def _normalize_ingredients(self, ingredients: List[str]) -> Set[str]:
        """标准化食材名称"""
        normalized = set()
        for ing in ingredients:
            ing = ing.strip().lower()
            ing = re.sub(r'[（(][^)）]*[)）]', '', ing)
            ing = re.sub(r'\s+', ' ', ing).strip()
            
            normalized.add(ing)
            
            for category, synonyms in self._ingredient_categories.items():
                if ing in synonyms:
                    normalized.add(category)
                    
                    for synonym in synonyms:
                        if synonym in ing or ing in synonym:
                            normalized.add(synonym)
        
        return normalized
    
    def search_recipes(
        self,
        keyword: str = "",
        ingredients: List[str] = None,
        cuisine: CuisineType = CuisineType.ANY,
        difficulty: DifficultyLevel = None,
        max_time: int = None,
    ) -> List[Recipe]:
        """
        搜索食谱
        
        Args:
            keyword: 关键词
            ingredients: 食材列表
            cuisine: 菜系
            difficulty: 难度
            max_time: 最大烹饪时间
        
        Returns:
            匹配的食谱列表
        """
        ingredients = ingredients or []
        results = []
        
        for recipe in self._recipes:
            match = True
            
            if cuisine != CuisineType.ANY and recipe.cuisine != cuisine:
                match = False
            
            if difficulty and recipe.difficulty != difficulty:
                match = False
            
            if max_time and recipe.cooking_time > max_time:
                match = False
            
            if keyword:
                keyword_lower = keyword.lower()
                if not (keyword_lower in recipe.name.lower() or 
                       any(keyword_lower in tag.lower() for tag in recipe.tags) or
                       keyword_lower in recipe.description.lower()):
                    match = False
            
            if ingredients:
                recipe_ingredients = set(recipe.ingredients + recipe.optional_ingredients)
                ingredient_set = self._normalize_ingredients(ingredients)
                recipe_set = self._normalize_ingredients(recipe_ingredients)
                if not ingredient_set & recipe_set:
                    match = False
            
            if match:
                results.append(recipe)
        
        return results
    
    def get_recipe_by_id(self, recipe_id: int) -> Optional[Recipe]:
        """根据ID获取食谱"""
        for recipe in self._recipes:
            if recipe.id == recipe_id:
                return recipe
        return None
    
    def get_recipe_statistics(self) -> Dict[str, Any]:
        """获取食谱统计"""
        stats = {
            'total_recipes': len(self._recipes),
            'by_cuisine': {},
            'by_difficulty': {},
            'avg_cooking_time': 0,
        }
        
        total_time = 0
        for recipe in self._recipes:
            cuisine_key = recipe.cuisine.value
            if cuisine_key not in stats['by_cuisine']:
                stats['by_cuisine'][cuisine_key] = 0
            stats['by_cuisine'][cuisine_key] += 1
            
            diff_key = recipe.difficulty.value
            if diff_key not in stats['by_difficulty']:
                stats['by_difficulty'][diff_key] = 0
            stats['by_difficulty'][diff_key] += 1
            
            total_time += recipe.cooking_time
        
        if self._recipes:
            stats['avg_cooking_time'] = total_time / len(self._recipes)
        
        return stats


recipe_recommender = RecipeRecommender()
