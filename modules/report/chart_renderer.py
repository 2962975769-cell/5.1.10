#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
图表渲染器模块
遵循单一职责原则：仅负责图表渲染，封装可选依赖
"""

import os
import tempfile
import logging
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from enum import Enum

from modules.report.config import report_config, ReportModuleConfig


logger = logging.getLogger(__name__)


class ChartType(Enum):
    """图表类型枚举"""
    CATEGORY = 'category'
    EXPIRATION = 'expiration'
    WASTE = 'waste'


@dataclass
class ChartRenderResult:
    """图表渲染结果"""
    success: bool
    chart_type: str
    file_path: Optional[str] = None
    error_message: Optional[str] = None
    error_details: Optional[str] = None


@dataclass
class DependencyStatus:
    """依赖状态"""
    has_matplotlib: bool
    has_pandas: bool
    matplotlib_version: Optional[str] = None
    pandas_version: Optional[str] = None
    error_message: Optional[str] = None


class ChartDependencyError(Exception):
    """图表依赖错误"""
    
    def __init__(self, message: str, missing_dependency: str = None):
        super().__init__(message)
        self.message = message
        self.missing_dependency = missing_dependency
    
    def __str__(self):
        if self.missing_dependency:
            return f"{self.message} (缺少依赖: {self.missing_dependency})"
        return self.message


class ChartRenderError(Exception):
    """图表渲染错误"""
    
    def __init__(
        self,
        message: str,
        chart_type: str = None,
        original_error: Optional[Exception] = None,
        error_details: Optional[str] = None,
    ):
        super().__init__(message)
        self.message = message
        self.chart_type = chart_type
        self.original_error = original_error
        self.error_details = error_details
    
    def __str__(self):
        parts = [self.message]
        if self.chart_type:
            parts.append(f"(图表类型: {self.chart_type})")
        if self.original_error:
            parts.append(f"\n原始错误: {str(self.original_error)}")
        return " ".join(parts)


class ChartRenderer:
    """
    图表渲染器
    单一职责：仅负责图表渲染，封装可选依赖，提供完善的错误处理
    
    设计原则：
    1. 封装matplotlib导入，避免主逻辑受可选依赖影响
    2. 提供清晰的依赖状态检查
    3. 完善的异常处理，提供有价值的错误信息
    4. 使用配置模块中的常量，避免硬编码
    """
    
    _instance = None
    
    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self, config: Optional[ReportModuleConfig] = None):
        """
        初始化图表渲染器
        
        Args:
            config: 配置实例，可选，默认为全局配置
        """
        if self._initialized:
            return
        
        self._config = config or report_config
        self._chart_config = self._config.chart
        self._color_config = self._config.colors
        self._font_config = self._config.fonts
        self._chart_type_config = self._config.chart_types
        
        self._dependency_status = self._check_dependencies()
        self._matplotlib_module = None
        self._pyplot_module = None
        
        self._initialized = True
    
    def _check_dependencies(self) -> DependencyStatus:
        """
        检查依赖库
        
        Returns:
            DependencyStatus: 依赖状态对象
        """
        has_matplotlib = False
        has_pandas = False
        matplotlib_version = None
        pandas_version = None
        error_message = None
        
        try:
            import matplotlib
            has_matplotlib = True
            matplotlib_version = getattr(matplotlib, '__version__', 'unknown')
            logger.info(f"检测到 matplotlib 版本: {matplotlib_version}")
        except ImportError as e:
            error_message = f"matplotlib 未安装: {e}"
            logger.warning(error_message)
        except Exception as e:
            error_message = f"检查 matplotlib 时出错: {e}"
            logger.error(error_message, exc_info=True)
        
        try:
            import pandas
            has_pandas = True
            pandas_version = getattr(pandas, '__version__', 'unknown')
            logger.info(f"检测到 pandas 版本: {pandas_version}")
        except ImportError:
            logger.info("pandas 未安装（可选依赖）")
        except Exception as e:
            logger.warning(f"检查 pandas 时出错: {e}")
        
        return DependencyStatus(
            has_matplotlib=has_matplotlib,
            has_pandas=has_pandas,
            matplotlib_version=matplotlib_version,
            pandas_version=pandas_version,
            error_message=error_message,
        )
    
    def _lazy_import_matplotlib(self) -> Tuple:
        """
        延迟导入matplotlib
        
        Returns:
            Tuple: (matplotlib模块, pyplot模块)
        
        Raises:
            ChartDependencyError: 当matplotlib未安装时
        """
        if self._matplotlib_module is not None and self._pyplot_module is not None:
            return self._matplotlib_module, self._pyplot_module
        
        if not self._dependency_status.has_matplotlib:
            error_msg = (
                "无法生成图表：缺少 matplotlib 依赖库。\n"
                "请安装: pip install matplotlib\n"
                f"错误详情: {self._dependency_status.error_message}"
            )
            logger.error(error_msg)
            raise ChartDependencyError(error_msg, 'matplotlib')
        
        try:
            import matplotlib
            matplotlib.use('Agg')
            
            import matplotlib.pyplot as plt
            
            self._matplotlib_module = matplotlib
            self._pyplot_module = plt
            
            logger.debug("matplotlib 延迟导入成功")
            return matplotlib, plt
            
        except ImportError as e:
            error_msg = f"导入 matplotlib 失败: {e}"
            logger.error(error_msg, exc_info=True)
            raise ChartDependencyError(error_msg, 'matplotlib') from e
        except Exception as e:
            error_msg = f"初始化 matplotlib 时发生意外错误: {e}"
            logger.error(error_msg, exc_info=True)
            raise ChartRenderError(error_msg, original_error=e) from e
    
    def _configure_matplotlib(self, plt, mpl):
        """
        配置matplotlib
        
        Args:
            plt: pyplot模块
            mpl: matplotlib模块
        """
        plt.rcParams['font.sans-serif'] = self._font_config.font_families
        plt.rcParams['axes.unicode_minus'] = self._font_config.axes_unicode_minus
        
        logger.debug("matplotlib 字体配置完成")
    
    def is_available(self) -> bool:
        """
        检查图表渲染是否可用
        
        Returns:
            bool: True表示可用
        """
        return self._dependency_status.has_matplotlib
    
    def get_dependency_status(self) -> DependencyStatus:
        """
        获取依赖状态
        
        Returns:
            DependencyStatus: 依赖状态对象
        """
        return self._dependency_status
    
    def render_all_charts(
        self,
        category_distribution: Dict[str, int],
        expiration_timeline: List[Dict[str, Any]],
        waste_statistics: Dict[str, Any],
        output_dir: Optional[str] = None,
    ) -> Dict[str, ChartRenderResult]:
        """
        渲染所有图表
        
        Args:
            category_distribution: 类别分布数据
            expiration_timeline: 过期时间线数据
            waste_statistics: 浪费统计数据
            output_dir: 输出目录，可选，默认为临时目录
        
        Returns:
            Dict[str, ChartRenderResult]: 图表类型到渲染结果的映射
        """
        if output_dir is None:
            output_dir = tempfile.gettempdir()
        
        results = {}
        
        results['category'] = self.render_category_chart(
            category_distribution,
            output_dir
        )
        
        results['expiration'] = self.render_expiration_chart(
            expiration_timeline,
            output_dir
        )
        
        results['waste'] = self.render_waste_chart(
            waste_statistics,
            output_dir
        )
        
        return results
    
    def render_category_chart(
        self,
        data: Dict[str, int],
        output_dir: str,
    ) -> ChartRenderResult:
        """
        渲染类别分布图
        
        Args:
            data: 类别分布数据 {类别名称: 数量}
            output_dir: 输出目录
        
        Returns:
            ChartRenderResult: 渲染结果
        """
        chart_type = ChartType.CATEGORY.value
        file_name = self._chart_type_config.chart_types.get(chart_type, 'category_chart.png')
        save_path = os.path.join(output_dir, file_name)
        
        try:
            if not data:
                return ChartRenderResult(
                    success=False,
                    chart_type=chart_type,
                    error_message="类别分布数据为空，无法生成图表",
                )
            
            mpl, plt = self._lazy_import_matplotlib()
            self._configure_matplotlib(plt, mpl)
            
            categories = list(data.keys())
            counts = list(data.values())
            
            fig, ax = plt.subplots(
                figsize=self._chart_config.figure_size,
                dpi=self._chart_config.dpi
            )
            
            colors = plt.cm.Set3(range(len(categories)))
            
            bars = ax.barh(
                categories,
                counts,
                color=colors,
                edgecolor=self._chart_config.edge_color,
                linewidth=self._chart_config.edge_linewidth
            )
            
            for bar in bars:
                width = bar.get_width()
                ax.text(
                    width + 0.1,
                    bar.get_y() + bar.get_height() / 2,
                    f'{int(width)}',
                    va='center',
                    fontsize=self._chart_config.annotation_font_size
                )
            
            chart_titles = self._chart_type_config.chart_titles
            chart_labels = self._chart_type_config.chart_labels
            
            ax.set_xlabel(
                chart_labels.get('category', {}).get('x', '数量'),
                fontsize=self._chart_config.axis_label_font_size
            )
            ax.set_ylabel(
                chart_labels.get('category', {}).get('y', '类别'),
                fontsize=self._chart_config.axis_label_font_size
            )
            ax.set_title(
                chart_titles.get('category', '食品类别分布'),
                fontsize=self._chart_config.title_font_size,
                fontweight=self._font_config.title_font_weight,
                pad=15
            )
            
            ax.spines['top'].set_visible(False)
            ax.spines['right'].set_visible(False)
            
            plt.tight_layout()
            plt.savefig(
                save_path,
                bbox_inches='tight',
                facecolor=self._color_config.chart_facecolor
            )
            plt.close()
            
            logger.info(f"类别分布图生成成功: {save_path}")
            
            return ChartRenderResult(
                success=True,
                chart_type=chart_type,
                file_path=save_path,
            )
            
        except ChartDependencyError as e:
            logger.error(f"类别分布图渲染依赖错误: {e}")
            return ChartRenderResult(
                success=False,
                chart_type=chart_type,
                error_message=str(e),
                error_details=f"缺少依赖: {e.missing_dependency}" if hasattr(e, 'missing_dependency') else None,
            )
        except ChartRenderError as e:
            logger.error(f"类别分布图渲染错误: {e}")
            return ChartRenderResult(
                success=False,
                chart_type=chart_type,
                error_message=e.message,
                error_details=e.error_details,
            )
        except Exception as e:
            error_msg = f"生成类别分布图时发生意外错误: {str(e)}"
            logger.error(error_msg, exc_info=True)
            return ChartRenderResult(
                success=False,
                chart_type=chart_type,
                error_message=error_msg,
                error_details=type(e).__name__,
            )
    
    def render_expiration_chart(
        self,
        timeline: List[Dict[str, Any]],
        output_dir: str,
    ) -> ChartRenderResult:
        """
        渲染过期时间线图
        
        Args:
            timeline: 时间线数据列表
            output_dir: 输出目录
        
        Returns:
            ChartRenderResult: 渲染结果
        """
        chart_type = ChartType.EXPIRATION.value
        file_name = self._chart_type_config.chart_types.get(chart_type, 'expiration_chart.png')
        save_path = os.path.join(output_dir, file_name)
        
        try:
            if not timeline:
                return ChartRenderResult(
                    success=False,
                    chart_type=chart_type,
                    error_message="过期时间线数据为空，无法生成图表",
                )
            
            mpl, plt = self._lazy_import_matplotlib()
            self._configure_matplotlib(plt, mpl)
            
            labels = [item.get('label', f'区间{i}') for i, item in enumerate(timeline)]
            counts = [item.get('count', 0) for item in timeline]
            
            colors = self._color_config.expiration_colors
            
            fig, ax = plt.subplots(
                figsize=self._chart_config.bar_figure_size,
                dpi=self._chart_config.dpi
            )
            
            bars = ax.bar(
                labels,
                counts,
                color=colors[:len(labels)] if len(labels) <= len(colors) else colors,
                edgecolor=self._chart_config.edge_color,
                linewidth=self._chart_config.edge_linewidth
            )
            
            for i, bar in enumerate(bars):
                height = bar.get_height()
                ax.text(
                    bar.get_x() + bar.get_width() / 2,
                    height + 0.2,
                    f'{int(height)}',
                    ha='center',
                    fontsize=self._chart_config.annotation_font_size
                )
            
            chart_titles = self._chart_type_config.chart_titles
            chart_labels = self._chart_type_config.chart_labels
            
            ax.set_ylabel(
                chart_labels.get('expiration', {}).get('y', '数量'),
                fontsize=self._chart_config.axis_label_font_size
            )
            ax.set_title(
                chart_titles.get('expiration', '保质期时间分布'),
                fontsize=self._chart_config.title_font_size,
                fontweight=self._font_config.title_font_weight,
                pad=15
            )
            
            ax.spines['top'].set_visible(False)
            ax.spines['right'].set_visible(False)
            
            plt.xticks(rotation=45, ha='right')
            plt.tight_layout()
            plt.savefig(
                save_path,
                bbox_inches='tight',
                facecolor=self._color_config.chart_facecolor
            )
            plt.close()
            
            logger.info(f"过期时间线图生成成功: {save_path}")
            
            return ChartRenderResult(
                success=True,
                chart_type=chart_type,
                file_path=save_path,
            )
            
        except ChartDependencyError as e:
            logger.error(f"过期时间线图渲染依赖错误: {e}")
            return ChartRenderResult(
                success=False,
                chart_type=chart_type,
                error_message=str(e),
                error_details=f"缺少依赖: {e.missing_dependency}" if hasattr(e, 'missing_dependency') else None,
            )
        except Exception as e:
            error_msg = f"生成过期时间线图时发生意外错误: {str(e)}"
            logger.error(error_msg, exc_info=True)
            return ChartRenderResult(
                success=False,
                chart_type=chart_type,
                error_message=error_msg,
                error_details=type(e).__name__,
            )
    
    def render_waste_chart(
        self,
        waste_stats: Dict[str, Any],
        output_dir: str,
    ) -> ChartRenderResult:
        """
        渲染浪费统计图
        
        Args:
            waste_stats: 浪费统计数据
            output_dir: 输出目录
        
        Returns:
            ChartRenderResult: 渲染结果
        """
        chart_type = ChartType.WASTE.value
        file_name = self._chart_type_config.chart_types.get(chart_type, 'waste_chart.png')
        save_path = os.path.join(output_dir, file_name)
        
        try:
            if not waste_stats:
                return ChartRenderResult(
                    success=False,
                    chart_type=chart_type,
                    error_message="浪费统计数据为空，无法生成图表",
                )
            
            mpl, plt = self._lazy_import_matplotlib()
            self._configure_matplotlib(plt, mpl)
            
            total_count = waste_stats.get('total_count', 0)
            wasted_count = waste_stats.get('wasted_count', 0)
            total_value = waste_stats.get('total_value', 0)
            wasted_value = waste_stats.get('wasted_value', 0)
            
            consumed = total_count - wasted_count
            wasted = wasted_count
            
            consumed_value = total_value - wasted_value
            
            fig, (ax1, ax2) = plt.subplots(
                1, 2,
                figsize=self._chart_config.pie_figure_size,
                dpi=self._chart_config.dpi
            )
            
            waste_colors = self._color_config.waste_colors
            chart_titles = self._chart_type_config.chart_titles
            chart_labels = self._chart_type_config.chart_labels
            
            labels1 = chart_labels.get('waste', {}).get('count_labels', ['已食用', '浪费'])
            sizes1 = [consumed, wasted]
            colors1 = waste_colors.get('count', ['#4CAF50', '#FF6B6B'])
            
            wedges1, texts1, autotexts1 = ax1.pie(
                sizes1,
                labels=labels1,
                colors=colors1,
                autopct='%1.1f%%',
                startangle=90,
                textprops={'fontsize': self._chart_config.font_size}
            )
            ax1.set_title(
                chart_titles.get('waste_count', '食品消耗分布（按数量）'),
                fontsize=self._chart_config.title_font_size - 1,
                fontweight=self._font_config.title_font_weight,
                pad=15
            )
            ax1.axis('equal')
            
            labels2 = chart_labels.get('waste', {}).get('value_labels', ['已食用价值', '浪费价值'])
            sizes2 = [consumed_value, wasted_value]
            colors2 = waste_colors.get('value', ['#2196F3', '#FF9800'])
            
            wedges2, texts2, autotexts2 = ax2.pie(
                sizes2,
                labels=labels2,
                colors=colors2,
                autopct='%1.1f%%',
                startangle=90,
                textprops={'fontsize': self._chart_config.font_size}
            )
            ax2.set_title(
                chart_titles.get('waste_value', '食品消耗分布（按价值）'),
                fontsize=self._chart_config.title_font_size - 1,
                fontweight=self._font_config.title_font_weight,
                pad=15
            )
            ax2.axis('equal')
            
            plt.tight_layout()
            plt.savefig(
                save_path,
                bbox_inches='tight',
                facecolor=self._color_config.chart_facecolor
            )
            plt.close()
            
            logger.info(f"浪费统计图生成成功: {save_path}")
            
            return ChartRenderResult(
                success=True,
                chart_type=chart_type,
                file_path=save_path,
            )
            
        except ChartDependencyError as e:
            logger.error(f"浪费统计图渲染依赖错误: {e}")
            return ChartRenderResult(
                success=False,
                chart_type=chart_type,
                error_message=str(e),
                error_details=f"缺少依赖: {e.missing_dependency}" if hasattr(e, 'missing_dependency') else None,
            )
        except Exception as e:
            error_msg = f"生成浪费统计图时发生意外错误: {str(e)}"
            logger.error(error_msg, exc_info=True)
            return ChartRenderResult(
                success=False,
                chart_type=chart_type,
                error_message=error_msg,
                error_details=type(e).__name__,
            )
    
    def get_error_help_message(self, result: ChartRenderResult) -> str:
        """
        获取错误帮助信息
        
        Args:
            result: 渲染结果
        
        Returns:
            str: 帮助信息
        """
        if result.success:
            return "图表生成成功"
        
        help_parts = [f"错误: {result.error_message}"]
        
        if result.error_details:
            help_parts.append(f"详情: {result.error_details}")
        
        if 'matplotlib' in (result.error_message or ''):
            help_parts.append("\n解决方案:")
            help_parts.append("  1. 安装 matplotlib: pip install matplotlib")
            help_parts.append("  2. 对于中文显示问题，确保系统有中文字体")
            help_parts.append("  3. 或使用文本报告替代图表功能")
        
        return "\n".join(help_parts)


chart_renderer = ChartRenderer()
