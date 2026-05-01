#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
报告数据计算器模块
遵循单一职责原则：仅负责数据统计计算
"""

from datetime import date, timedelta
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from collections import defaultdict
import logging

from models.food_item import FoodStatus
from modules.report.config import report_config, ReportModuleConfig


logger = logging.getLogger(__name__)


@dataclass
class WasteStatistics:
    """浪费统计结果"""
    total_count: int
    wasted_count: int
    total_value: float
    wasted_value: float
    waste_rate: float
    value_waste_rate: float
    wasted_percentage: float
    value_wasted_percentage: float
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'total_count': self.total_count,
            'wasted_count': self.wasted_count,
            'total_value': self.total_value,
            'wasted_value': self.wasted_value,
            'waste_rate': self.waste_rate,
            'value_waste_rate': self.value_waste_rate,
            'wasted_percentage': self.wasted_percentage,
            'value_wasted_percentage': self.value_wasted_percentage,
        }


@dataclass
class SpendingSummary:
    """消费统计结果"""
    total_spending: float
    item_count: int
    avg_price: float
    weekly_spending: float
    category_spending: Dict[str, float]
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'total_spending': self.total_spending,
            'item_count': self.item_count,
            'avg_price': self.avg_price,
            'weekly_spending': self.weekly_spending,
            'category_spending': self.category_spending,
        }


@dataclass
class TimelineItem:
    """时间线项目"""
    label: str
    min_days: int
    max_days: int
    count: int
    items: List[Dict[str, Any]]
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'label': self.label,
            'count': self.count,
            'items': self.items,
        }


class ReportCalculationError(Exception):
    """报告计算错误"""
    
    def __init__(self, message: str, original_error: Optional[Exception] = None):
        super().__init__(message)
        self.original_error = original_error
        self.message = message
    
    def __str__(self):
        if self.original_error:
            return f"{self.message}: {str(self.original_error)}"
        return self.message


class ReportCalculator:
    """
    报告数据计算器
    单一职责：仅负责数据统计计算，不涉及渲染逻辑
    """
    
    def __init__(self, config: Optional[ReportModuleConfig] = None):
        """
        初始化计算器
        
        Args:
            config: 配置实例，可选，默认为全局配置
        """
        self._config = config or report_config
        self._calc_config = self._config.calculation
        self._rec_config = self._config.recommendations
    
    def calculate_waste_statistics(
        self,
        food_items: List,
        period_start: date,
        period_end: date,
    ) -> WasteStatistics:
        """
        计算浪费统计
        
        Args:
            food_items: 食品项目列表
            period_start: 统计周期开始日期
            period_end: 统计周期结束日期
        
        Returns:
            WasteStatistics: 浪费统计结果
        
        Raises:
            ReportCalculationError: 当计算过程中发生错误时
        """
        try:
            logger.debug(f"计算浪费统计: 周期 {period_start} 至 {period_end}")
            
            total_count = 0
            wasted_count = 0
            wasted_value = 0.0
            total_value = 0.0
            
            for item in food_items:
                if not hasattr(item, 'purchase_date') or item.purchase_date is None:
                    continue
                
                try:
                    if period_start <= item.purchase_date <= period_end:
                        total_count += 1
                        if hasattr(item, 'price') and item.price is not None:
                            try:
                                price = float(item.price)
                                total_value += price
                            except (TypeError, ValueError):
                                logger.warning(f"无效的价格值: {item.price}")
                                continue
                    
                    if hasattr(item, 'status'):
                        if item.status in [FoodStatus.DISCARDED, FoodStatus.EXPIRED]:
                            if period_start <= item.purchase_date <= period_end:
                                wasted_count += 1
                                if hasattr(item, 'price') and item.price is not None:
                                    try:
                                        price = float(item.price)
                                        wasted_value += price
                                    except (TypeError, ValueError):
                                        continue
                except Exception as e:
                    logger.warning(f"处理食品项时出错: {e}", exc_info=True)
                    continue
            
            waste_rate = 0.0
            if total_count > 0:
                waste_rate = wasted_count / total_count
            
            value_waste_rate = 0.0
            if total_value > 0:
                value_waste_rate = wasted_value / total_value
            
            result = WasteStatistics(
                total_count=total_count,
                wasted_count=wasted_count,
                total_value=round(total_value, self._calc_config.value_rounding_decimals),
                wasted_value=round(wasted_value, self._calc_config.value_rounding_decimals),
                waste_rate=round(waste_rate, self._calc_config.rounding_decimals),
                value_waste_rate=round(value_waste_rate, self._calc_config.rounding_decimals),
                wasted_percentage=round(waste_rate * 100, self._calc_config.percentage_decimals),
                value_wasted_percentage=round(value_waste_rate * 100, self._calc_config.percentage_decimals),
            )
            
            logger.debug(f"浪费统计完成: 浪费率 {result.wasted_percentage}%")
            return result
            
        except Exception as e:
            error_msg = "计算浪费统计失败"
            logger.error(f"{error_msg}: {e}", exc_info=True)
            raise ReportCalculationError(error_msg, e) from e
    
    def calculate_spending_summary(
        self,
        food_items: List,
        period_start: date,
        period_end: date,
    ) -> SpendingSummary:
        """
        计算消费统计
        
        Args:
            food_items: 食品项目列表
            period_start: 统计周期开始日期
            period_end: 统计周期结束日期
        
        Returns:
            SpendingSummary: 消费统计结果
        
        Raises:
            ReportCalculationError: 当计算过程中发生错误时
        """
        try:
            logger.debug(f"计算消费统计: 周期 {period_start} 至 {period_end}")
            
            total_spending = 0.0
            item_count = 0
            category_spending = defaultdict(float)
            
            for item in food_items:
                if not hasattr(item, 'purchase_date') or item.purchase_date is None:
                    continue
                
                try:
                    if period_start <= item.purchase_date <= period_end:
                        if hasattr(item, 'price') and item.price is not None:
                            try:
                                price = float(item.price)
                                if price > 0:
                                    total_spending += price
                                    item_count += 1
                                    
                                    if hasattr(item, 'category'):
                                        category_value = getattr(item.category, 'value', str(item.category))
                                        category_spending[category_value] += price
                            except (TypeError, ValueError):
                                logger.warning(f"无效的价格值: {item.price}")
                                continue
                except Exception as e:
                    logger.warning(f"处理食品项消费统计时出错: {e}", exc_info=True)
                    continue
            
            avg_price = 0.0
            if item_count > 0:
                avg_price = total_spending / item_count
            
            weekly_spending = 0.0
            weekly_start = period_end - timedelta(days=self._calc_config.weeks_in_period)
            
            for item in food_items:
                if not hasattr(item, 'purchase_date') or item.purchase_date is None:
                    continue
                
                try:
                    if weekly_start <= item.purchase_date <= period_end:
                        if hasattr(item, 'price') and item.price is not None:
                            try:
                                price = float(item.price)
                                weekly_spending += price
                            except (TypeError, ValueError):
                                continue
                except Exception:
                    continue
            
            result = SpendingSummary(
                total_spending=round(total_spending, self._calc_config.value_rounding_decimals),
                item_count=item_count,
                avg_price=round(avg_price, self._calc_config.value_rounding_decimals),
                weekly_spending=round(weekly_spending, self._calc_config.value_rounding_decimals),
                category_spending=dict(category_spending),
            )
            
            logger.debug(f"消费统计完成: 总支出 ¥{result.total_spending}")
            return result
            
        except Exception as e:
            error_msg = "计算消费统计失败"
            logger.error(f"{error_msg}: {e}", exc_info=True)
            raise ReportCalculationError(error_msg, e) from e
    
    def build_expiration_timeline(self, active_items: List) -> List[TimelineItem]:
        """
        构建过期时间线
        
        Args:
            active_items: 当前有效食品项目列表
        
        Returns:
            List[TimelineItem]: 时间线项目列表
        
        Raises:
            ReportCalculationError: 当计算过程中发生错误时
        """
        try:
            logger.debug(f"构建过期时间线: {len(active_items)} 个有效项目")
            
            timeline = []
            
            for interval in self._config.expiration_intervals:
                count = 0
                items = []
                
                for item in active_items:
                    try:
                        if not hasattr(item, 'days_remaining'):
                            logger.warning(f"食品项缺少 days_remaining 属性: {item}")
                            continue
                        
                        days = item.days_remaining
                        if interval.min_days <= days <= interval.max_days:
                            count += 1
                            item_info = self._extract_timeline_item_info(item)
                            if item_info:
                                items.append(item_info)
                    except Exception as e:
                        logger.warning(f"处理时间线项目时出错: {e}", exc_info=True)
                        continue
                
                timeline_item = TimelineItem(
                    label=interval.label,
                    min_days=interval.min_days,
                    max_days=interval.max_days,
                    count=count,
                    items=items,
                )
                timeline.append(timeline_item)
            
            logger.debug(f"过期时间线构建完成: {len(timeline)} 个区间")
            return timeline
            
        except Exception as e:
            error_msg = "构建过期时间线失败"
            logger.error(f"{error_msg}: {e}", exc_info=True)
            raise ReportCalculationError(error_msg, e) from e
    
    def _extract_timeline_item_info(self, item) -> Optional[Dict[str, Any]]:
        """
        提取时间线项目信息
        
        Args:
            item: 食品项目
        
        Returns:
            Optional[Dict]: 项目信息字典，失败返回None
        """
        try:
            info = {
                'name': getattr(item, 'name', '未知'),
                'days_remaining': getattr(item, 'days_remaining', 0),
            }
            
            if hasattr(item, 'expiry_date'):
                expiry_date = item.expiry_date
                if hasattr(expiry_date, 'isoformat'):
                    info['expiry_date'] = expiry_date.isoformat()
                else:
                    info['expiry_date'] = str(expiry_date)
            
            return info
        except Exception as e:
            logger.warning(f"提取时间线项目信息失败: {e}")
            return None
    
    def generate_recommendations(
        self,
        active_items: List,
        expired_items: List,
        category_distribution: Dict[str, int],
    ) -> List[str]:
        """
        生成智能建议
        
        Args:
            active_items: 当前有效食品项目列表
            expired_items: 已过期食品项目列表
            category_distribution: 类别分布
        
        Returns:
            List[str]: 建议列表
        
        Raises:
            ReportCalculationError: 当生成过程中发生错误时
        """
        try:
            logger.debug("生成智能建议")
            
            recommendations = []
            rec_config = self._rec_config
            
            if expired_items:
                msg = rec_config.messages['expired'].format(count=len(expired_items))
                recommendations.append(msg)
                logger.debug(f"添加过期食品建议: {msg}")
            
            urgent_items = []
            for item in active_items:
                try:
                    if hasattr(item, 'days_remaining'):
                        if 0 <= item.days_remaining <= rec_config.urgent_days_threshold:
                            urgent_items.append(item)
                except Exception:
                    continue
            
            if urgent_items:
                display_names = []
                for item in urgent_items[:rec_config.urgent_display_count]:
                    display_names.append(getattr(item, 'name', '未知'))
                
                names_str = "、".join(display_names)
                msg = rec_config.messages['urgent'].format(
                    count=len(urgent_items),
                    names=names_str
                )
                recommendations.append(msg)
                logger.debug(f"添加紧急食品建议: {msg}")
            
            for category in rec_config.high_risk_categories:
                count = category_distribution.get(category, 0)
                if count > rec_config.high_risk_threshold:
                    msg = rec_config.messages['high_risk'].format(
                        category=category,
                        count=count
                    )
                    recommendations.append(msg)
                    logger.debug(f"添加高风险类别建议: {msg}")
            
            total_active = len(active_items)
            if total_active > rec_config.large_inventory_threshold:
                msg = rec_config.messages['large_inventory'].format(count=total_active)
                recommendations.append(msg)
                logger.debug(f"添加库存过多建议: {msg}")
            
            if not recommendations:
                msg = rec_config.messages['good_status']
                recommendations.append(msg)
                logger.debug(f"添加良好状态建议: {msg}")
            
            logger.debug(f"共生成 {len(recommendations)} 条建议")
            return recommendations
            
        except Exception as e:
            error_msg = "生成智能建议失败"
            logger.error(f"{error_msg}: {e}", exc_info=True)
            raise ReportCalculationError(error_msg, e) from e
    
    def calculate_distributions(
        self,
        active_items: List,
    ) -> tuple:
        """
        计算类别和储存条件分布
        
        Args:
            active_items: 当前有效食品项目列表
        
        Returns:
            tuple: (类别分布字典, 储存条件分布字典)
        
        Raises:
            ReportCalculationError: 当计算过程中发生错误时
        """
        try:
            logger.debug(f"计算分布: {len(active_items)} 个项目")
            
            category_distribution = defaultdict(int)
            storage_distribution = defaultdict(int)
            
            for item in active_items:
                try:
                    if hasattr(item, 'category'):
                        category_value = getattr(item.category, 'value', str(item.category))
                        category_distribution[category_value] += 1
                    
                    if hasattr(item, 'storage_condition'):
                        storage_distribution[item.storage_condition] += 1
                except Exception as e:
                    logger.warning(f"处理分布计算时出错: {e}", exc_info=True)
                    continue
            
            logger.debug(f"分布计算完成: {len(category_distribution)} 个类别, {len(storage_distribution)} 个储存条件")
            return dict(category_distribution), dict(storage_distribution)
            
        except Exception as e:
            error_msg = "计算分布失败"
            logger.error(f"{error_msg}: {e}", exc_info=True)
            raise ReportCalculationError(error_msg, e) from e


report_calculator = ReportCalculator()
