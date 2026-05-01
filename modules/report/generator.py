#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
报告生成器模块 - Facade模式
协调计算器和渲染器，提供统一的报告生成接口

重构说明：
1. 原有的 ReportGenerator 拆分为：
   - ReportCalculator: 负责数据统计计算
   - ChartRenderer: 负责图表渲染
   - TextRenderer: 负责文本报告生成
   
2. 当前的 ReportGenerator 作为 Facade，协调各子系统

3. 所有硬编码配置已提取到 config.py

4. 依赖管理已封装在 ChartRenderer 中
"""

from datetime import date, timedelta
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
import logging

from models.food_item import FoodStatus
from modules.report.config import report_config, ReportModuleConfig
from modules.report.calculator import (
    ReportCalculator,
    ReportCalculationError,
    report_calculator,
)
from modules.report.chart_renderer import (
    ChartRenderer,
    ChartRenderResult,
    ChartDependencyError,
    ChartRenderError,
    chart_renderer,
)
from modules.report.text_renderer import (
    TextRenderer,
    TextRenderResult,
    ReportTextError,
    text_renderer,
)


logger = logging.getLogger(__name__)


@dataclass
class ReportData:
    """
    报告数据类
    保持与原有API兼容
    """
    period_start: date
    period_end: date
    total_items: int
    active_items: int
    expired_items: int
    consumed_items: int
    discarded_items: int
    category_distribution: Dict[str, int]
    storage_distribution: Dict[str, int]
    expiration_timeline: List[Dict[str, Any]]
    waste_statistics: Dict[str, Any]
    spending_summary: Dict[str, Any]
    recommendations: List[str]


class ReportGenerationError(Exception):
    """
    报告生成错误
    聚合所有子系统的错误信息
    """
    
    def __init__(
        self,
        message: str,
        phase: Optional[str] = None,
        original_errors: Optional[List[Exception]] = None,
    ):
        super().__init__(message)
        self.message = message
        self.phase = phase
        self.original_errors = original_errors or []
    
    def __str__(self):
        parts = [self.message]
        if self.phase:
            parts.append(f"(阶段: {self.phase})")
        if self.original_errors:
            parts.append(f"\n原始错误: {[str(e) for e in self.original_errors]}")
        return " ".join(parts)


class ReportGenerator:
    """
    报告生成器 - Facade模式
    
    职责：
    1. 协调各子系统（Calculator, ChartRenderer, TextRenderer）
    2. 提供统一的API接口，保持向后兼容
    3. 处理错误聚合和日志记录
    
    设计原则：
    - 单一职责：仅负责协调，不直接实现具体功能
    - 依赖倒置：依赖抽象，具体实现由子系统处理
    - 开放封闭：通过子系统扩展功能，无需修改Facade
    """
    
    def __init__(
        self,
        config: Optional[ReportModuleConfig] = None,
        calculator: Optional[ReportCalculator] = None,
        chart_renderer: Optional[ChartRenderer] = None,
        text_renderer: Optional[TextRenderer] = None,
    ):
        """
        初始化报告生成器
        
        Args:
            config: 配置实例
            calculator: 计算器实例（可选，用于依赖注入）
            chart_renderer: 图表渲染器实例（可选，用于依赖注入）
            text_renderer: 文本渲染器实例（可选，用于依赖注入）
        """
        self._config = config or report_config
        self._calc_config = self._config.calculation
        
        self._calculator = calculator or report_calculator
        self._chart_renderer = chart_renderer or chart_renderer
        self._text_renderer = text_renderer or text_renderer
        
        logger.info("ReportGenerator (Facade模式) 初始化完成")
    
    def generate_report(
        self,
        food_items: List,
        period_days: int = None,
    ) -> ReportData:
        """
        生成报告数据
        保持与原有API兼容
        
        Args:
            food_items: 食品项目列表
            period_days: 统计周期天数，默认为配置中的值
        
        Returns:
            ReportData: 报告数据对象
        
        Raises:
            ReportGenerationError: 当报告生成失败时
        """
        if period_days is None:
            period_days = self._calc_config.default_period_days
        
        try:
            logger.info(f"开始生成报告，统计周期: {period_days} 天")
            
            period_end = date.today()
            period_start = period_end - timedelta(days=period_days)
            
            active_items = [
                item for item in food_items
                if hasattr(item, 'status') and item.status == FoodStatus.ACTIVE
            ]
            
            expired_items = [
                item for item in food_items
                if hasattr(item, 'is_expired') and item.is_expired
                and hasattr(item, 'status') and item.status == FoodStatus.ACTIVE
            ]
            
            consumed_items = [
                item for item in food_items
                if hasattr(item, 'status') and item.status == FoodStatus.CONSUMED
            ]
            
            discarded_items = [
                item for item in food_items
                if hasattr(item, 'status') and item.status == FoodStatus.DISCARDED
            ]
            
            try:
                category_distribution, storage_distribution = self._calculator.calculate_distributions(
                    active_items
                )
            except ReportCalculationError as e:
                logger.error(f"计算分布失败: {e}")
                category_distribution = {}
                storage_distribution = {}
            
            try:
                timeline_items = self._calculator.build_expiration_timeline(active_items)
                expiration_timeline = [item.to_dict() for item in timeline_items]
            except ReportCalculationError as e:
                logger.error(f"构建过期时间线失败: {e}")
                expiration_timeline = []
            
            try:
                waste_stats = self._calculator.calculate_waste_statistics(
                    food_items, period_start, period_end
                )
                waste_statistics = waste_stats.to_dict()
            except ReportCalculationError as e:
                logger.error(f"计算浪费统计失败: {e}")
                waste_statistics = {
                    'total_count': 0,
                    'wasted_count': 0,
                    'total_value': 0.0,
                    'wasted_value': 0.0,
                    'waste_rate': 0.0,
                    'value_waste_rate': 0.0,
                    'wasted_percentage': 0.0,
                    'value_wasted_percentage': 0.0,
                }
            
            try:
                spending = self._calculator.calculate_spending_summary(
                    food_items, period_start, period_end
                )
                spending_summary = spending.to_dict()
            except ReportCalculationError as e:
                logger.error(f"计算消费统计失败: {e}")
                spending_summary = {
                    'total_spending': 0.0,
                    'item_count': 0,
                    'avg_price': 0.0,
                    'weekly_spending': 0.0,
                    'category_spending': {},
                }
            
            try:
                recommendations = self._calculator.generate_recommendations(
                    active_items, expired_items, category_distribution
                )
            except ReportCalculationError as e:
                logger.error(f"生成建议失败: {e}")
                recommendations = ["报告生成过程中发生部分错误，请检查日志"]
            
            report_data = ReportData(
                period_start=period_start,
                period_end=period_end,
                total_items=len(food_items),
                active_items=len(active_items),
                expired_items=len(expired_items),
                consumed_items=len(consumed_items),
                discarded_items=len(discarded_items),
                category_distribution=category_distribution,
                storage_distribution=storage_distribution,
                expiration_timeline=expiration_timeline,
                waste_statistics=waste_statistics,
                spending_summary=spending_summary,
                recommendations=recommendations,
            )
            
            logger.info("报告数据生成成功")
            return report_data
            
        except Exception as e:
            error_msg = f"生成报告失败: {str(e)}"
            logger.error(error_msg, exc_info=True)
            raise ReportGenerationError(
                error_msg,
                phase='数据计算',
                original_errors=[e]
            ) from e
    
    def generate_charts(
        self,
        report_data: ReportData,
        output_dir: Optional[str] = None,
    ) -> Dict[str, str]:
        """
        生成图表
        保持与原有API兼容
        
        Args:
            report_data: 报告数据
            output_dir: 输出目录
        
        Returns:
            Dict[str, str]: 图表类型到文件路径的映射
                注意：与原有API不同，失败时返回空字典而非静默失败，
                但提供详细的错误信息
        """
        try:
            logger.info("开始生成图表")
            
            if not self._chart_renderer.is_available():
                logger.warning("图表渲染不可用（缺少matplotlib依赖）")
                self._last_chart_errors = [
                    "缺少 matplotlib 依赖库",
                    "请安装: pip install matplotlib",
                    "或使用文本报告替代"
                ]
                return {}
            
            results = self._chart_renderer.render_all_charts(
                category_distribution=report_data.category_distribution,
                expiration_timeline=report_data.expiration_timeline,
                waste_statistics=report_data.waste_statistics,
                output_dir=output_dir,
            )
            
            chart_paths = {}
            errors = []
            
            for chart_type, result in results.items():
                if result.success and result.file_path:
                    chart_paths[chart_type] = result.file_path
                    logger.info(f"图表生成成功: {chart_type} -> {result.file_path}")
                else:
                    error_msg = self._chart_renderer.get_error_help_message(result)
                    logger.warning(f"图表生成失败: {chart_type} - {result.error_message}")
                    errors.append(f"[{chart_type}] {error_msg}")
            
            if errors:
                self._last_chart_errors = errors
                logger.warning(f"部分图表生成失败: {len(errors)} 个")
            else:
                self._last_chart_errors = []
                logger.info(f"全部图表生成成功: {len(chart_paths)} 个")
            
            return chart_paths
            
        except Exception as e:
            error_msg = f"生成图表时发生意外错误: {str(e)}"
            logger.error(error_msg, exc_info=True)
            self._last_chart_errors = [error_msg]
            return {}
    
    def get_last_chart_errors(self) -> List[str]:
        """
        获取上次图表生成的错误信息
        
        Returns:
            List[str]: 错误信息列表
        """
        return getattr(self, '_last_chart_errors', [])
    
    def export_report_text(self, report_data: ReportData) -> str:
        """
        导出文本格式报告
        保持与原有API兼容
        
        Args:
            report_data: 报告数据
        
        Returns:
            str: 报告文本内容
        """
        try:
            logger.info("开始渲染文本报告")
            
            result = self._text_renderer.render_report(report_data)
            
            if result.success and result.content:
                logger.info("文本报告渲染成功")
                return result.content
            else:
                error_msg = result.error_message or "文本报告渲染失败"
                logger.error(error_msg)
                return f"报告渲染失败: {error_msg}"
                
        except Exception as e:
            error_msg = f"渲染文本报告时发生意外错误: {str(e)}"
            logger.error(error_msg, exc_info=True)
            return error_msg
    
    def is_chart_available(self) -> bool:
        """
        检查图表功能是否可用
        
        Returns:
            bool: True表示可用
        """
        return self._chart_renderer.is_available()
    
    def get_dependency_status(self):
        """
        获取依赖状态
        
        Returns:
            DependencyStatus: 依赖状态对象
        """
        return self._chart_renderer.get_dependency_status()
    
    def get_calculator(self) -> ReportCalculator:
        """
        获取计算器实例
        
        Returns:
            ReportCalculator: 计算器实例
        """
        return self._calculator
    
    def get_chart_renderer(self) -> ChartRenderer:
        """
        获取图表渲染器实例
        
        Returns:
            ChartRenderer: 图表渲染器实例
        """
        return self._chart_renderer
    
    def get_text_renderer(self) -> TextRenderer:
        """
        获取文本渲染器实例
        
        Returns:
            TextRenderer: 文本渲染器实例
        """
        return self._text_renderer


report_generator = ReportGenerator()
