#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
图表渲染器模块（重构版）
使用策略模式、资源管理器和抽象工厂模式

设计模式：
1. 策略模式：IChartRenderStrategy 定义渲染算法接口
2. 工厂模式：ChartStrategyFactory、BackendFactory 创建对象
3. 抽象工厂：IRenderBackend 抽象渲染后端
4. 上下文管理器：MatplotlibResourceManager 确保资源释放
5. Facade模式：ChartRenderer 作为统一接口
"""

import os
import tempfile
import logging
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import weakref
import gc

from modules.report.chart_config import (
    ChartType,
    ChartRenderConfig,
    IChartRenderStrategy,
    ChartStrategyFactory,
    chart_strategy_factory,
)
from modules.report.chart_resources import (
    MatplotlibResourceManager,
    resource_manager,
    ResourceGuard,
    FigureResource,
    TemporaryFile,
)
from modules.report.chart_backends import (
    IRenderBackend,
    BackendFactory,
    backend_factory,
    BackendType,
    BackendInfo,
    NullBackend,
    is_matplotlib_available,
)


logger = logging.getLogger(__name__)


@dataclass
class ChartRenderResult:
    """图表渲染结果"""
    success: bool
    chart_type: str
    file_path: Optional[str] = None
    error_message: Optional[str] = None
    error_details: Optional[str] = None
    backend_used: Optional[str] = None
    strategy_used: Optional[str] = None


@dataclass
class DependencyStatus:
    """依赖状态"""
    has_matplotlib: bool
    has_pandas: bool
    matplotlib_version: Optional[str] = None
    pandas_version: Optional[str] = None
    error_message: Optional[str] = None
    available_backends: List[Tuple[str, BackendInfo]] = None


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
    图表渲染器（重构版）
    
    设计原则：
    1. 开闭原则：通过策略模式扩展新图表类型
    2. 单一职责：只负责协调渲染流程
    3. 依赖倒置：依赖IRenderBackend和IChartRenderStrategy接口
    4. 资源管理：使用上下文管理器确保资源释放
    
    使用方式：
        renderer = ChartRenderer()
        renderer.set_backend('Agg')  # 可选：设置渲染后端
        result = renderer.render_chart(
            chart_type=ChartType.CATEGORY,
            data={'蔬菜': 5, '肉类': 3},
            output_dir='/tmp'
        )
    """
    
    _instance = None
    
    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(
        self,
        strategy_factory: Optional[ChartStrategyFactory] = None,
        backend_factory: Optional[BackendFactory] = None,
        resource_manager: Optional[MatplotlibResourceManager] = None,
    ):
        """
        初始化图表渲染器
        
        Args:
            strategy_factory: 策略工厂（依赖注入，便于测试）
            backend_factory: 后端工厂（依赖注入，便于测试）
            resource_manager: 资源管理器（依赖注入，便于测试）
        """
        if self._initialized:
            return
        
        self._strategy_factory = strategy_factory or chart_strategy_factory
        self._backend_factory = backend_factory or backend_factory
        self._resource_manager = resource_manager or resource_manager
        
        self._backend: Optional[IRenderBackend] = None
        self._backend_name: Optional[str] = None
        
        self._dependency_status = self._check_dependencies()
        self._last_errors: Dict[str, ChartRenderResult] = {}
        
        self._active_figures: weakref.WeakSet = weakref.WeakSet()
        self._active_files: weakref.WeakSet = weakref.WeakSet()
        
        self._initialized = True
        logger.info("ChartRenderer（重构版）初始化完成")
    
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
        available_backends = []
        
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
        
        if has_matplotlib:
            try:
                available_backends = self._backend_factory.get_available_backends()
            except Exception as e:
                logger.warning(f"获取可用后端时出错: {e}")
        
        return DependencyStatus(
            has_matplotlib=has_matplotlib,
            has_pandas=has_pandas,
            matplotlib_version=matplotlib_version,
            pandas_version=pandas_version,
            error_message=error_message,
            available_backends=available_backends,
        )
    
    def set_backend(self, backend_name: str, **init_kwargs) -> bool:
        """
        设置渲染后端
        
        Args:
            backend_name: 后端名称（'Agg', 'svg', 'pdf', 'ps'等）
            **init_kwargs: 后端初始化参数
        
        Returns:
            bool: 是否设置成功
        
        示例：
            renderer.set_backend('Agg')  # 栅格渲染，适合无GUI环境
            renderer.set_backend('svg')  # 矢量渲染
        """
        try:
            self._backend = self._backend_factory.get_backend(
                backend_name,
                auto_init=True,
                **init_kwargs
            )
            self._backend_name = backend_name
            logger.info(f"已设置渲染后端: {backend_name}")
            return True
        except Exception as e:
            logger.error(f"设置后端失败: {e}")
            return False
    
    def get_backend(self) -> IRenderBackend:
        """
        获取当前后端
        
        Returns:
            IRenderBackend: 后端实例
        """
        if self._backend is None:
            self.set_backend('Agg')
        return self._backend
    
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
    
    def get_available_backends(self) -> List[Tuple[str, BackendInfo]]:
        """
        获取所有可用的后端
        
        Returns:
            List[Tuple[str, BackendInfo]]: 后端列表
        """
        if not self._dependency_status.available_backends:
            return []
        return self._dependency_status.available_backends
    
    def register_strategy(
        self,
        name: str,
        strategy: IChartRenderStrategy,
        is_default: bool = False,
    ) -> bool:
        """
        注册新的渲染策略
        
        Args:
            name: 策略名称
            strategy: 策略实例（需实现IChartRenderStrategy）
            is_default: 是否作为该类型的默认策略
        
        Returns:
            bool: 是否注册成功
        
        新增图表类型时：
        1. 创建新类实现IChartRenderStrategy接口
        2. 调用此方法注册
        无需修改核心渲染逻辑
        """
        try:
            if is_default:
                try:
                    chart_type = ChartType(name)
                    self._strategy_factory.register_strategy(chart_type, strategy)
                except ValueError:
                    pass
            
            self._strategy_factory.register_custom_strategy(name, strategy)
            logger.info(f"已注册新渲染策略: {name}")
            return True
        except Exception as e:
            logger.error(f"注册策略失败: {e}")
            return False
    
    def render_chart(
        self,
        chart_type: str,
        data: Any,
        output_dir: Optional[str] = None,
        strategy_override: Optional[IChartRenderStrategy] = None,
        config_override: Optional[ChartRenderConfig] = None,
    ) -> ChartRenderResult:
        """
        渲染图表（统一入口）
        
        Args:
            chart_type: 图表类型（'category', 'expiration', 'waste'或自定义名称）
            data: 图表数据
            output_dir: 输出目录，默认为临时目录
            strategy_override: 覆盖使用的策略（依赖注入）
            config_override: 覆盖配置
        
        Returns:
            ChartRenderResult: 渲染结果
        
        示例：
            result = renderer.render_chart(
                chart_type='category',
                data={'蔬菜': 10, '肉类': 5},
                output_dir='/tmp'
            )
        """
        output_dir = output_dir or tempfile.gettempdir()
        
        strategy: Optional[IChartRenderStrategy] = None
        strategy_name: str = chart_type
        
        with ResourceGuard() as guard:
            try:
                if strategy_override:
                    strategy = strategy_override
                    strategy_name = 'custom_override'
                else:
                    strategy = self._strategy_factory.get_strategy_by_name(chart_type)
                    if strategy is None:
                        error_msg = f"找不到图表类型 '{chart_type}' 的渲染策略"
                        logger.error(error_msg)
                        return ChartRenderResult(
                            success=False,
                            chart_type=chart_type,
                            error_message=error_msg,
                            error_details=f"可用策略: {self._strategy_factory.get_all_strategy_types()}",
                        )
                
                valid, error_msg = strategy.validate_data(data)
                if not valid:
                    logger.error(f"数据验证失败: {error_msg}")
                    return ChartRenderResult(
                        success=False,
                        chart_type=chart_type,
                        error_message=error_msg,
                        strategy_used=strategy_name,
                    )
                
                if not self.is_available():
                    error_msg = (
                        "无法生成图表：缺少 matplotlib 依赖库。\n"
                        "请安装: pip install matplotlib"
                    )
                    logger.error(error_msg)
                    return ChartRenderResult(
                        success=False,
                        chart_type=chart_type,
                        error_message=error_msg,
                        error_details=self._dependency_status.error_message,
                    )
                
                backend = self.get_backend()
                config = config_override or strategy.config
                
                figsize = config.dimensions.figure_size
                dpi = config.dimensions.dpi
                
                file_name = config.file.generate_filename(chart_type)
                save_path = os.path.join(output_dir, file_name)
                
                logger.info(f"开始渲染图表: {chart_type}, 输出: {save_path}")
                
                render_success = False
                figure = None
                axes = None
                
                try:
                    with self._resource_manager.manage_figure(
                        figsize=figsize,
                        dpi=dpi,
                        backend=self._backend_name or 'Agg',
                    ) as fig_res:
                        figure = fig_res.figure
                        self._active_figures.add(fig_res)
                        
                        nrows = 1
                        ncols = 1
                        if chart_type == ChartType.WASTE.value:
                            ncols = 2
                        
                        if nrows == 1 and ncols == 1:
                            ax = figure.add_subplot(111)
                            axes = [ax]
                        else:
                            axes = []
                            for i in range(nrows * ncols):
                                ax = figure.add_subplot(nrows, ncols, i + 1)
                                axes.append(ax)
                        
                        if len(axes) == 1:
                            render_ax = axes[0]
                        else:
                            render_ax = axes
                        
                        render_success = strategy.render(
                            data=data,
                            figure=figure,
                            ax=render_ax,
                            config=config,
                        )
                        
                        if render_success:
                            save_success = backend.save_figure(
                                figure=figure,
                                file_path=save_path,
                                **config.file.save_kwargs,
                            )
                            
                            if save_success:
                                logger.info(f"图表渲染成功: {save_path}")
                                result = ChartRenderResult(
                                    success=True,
                                    chart_type=chart_type,
                                    file_path=save_path,
                                    backend_used=self._backend_name,
                                    strategy_used=strategy_name,
                                )
                                self._last_errors[chart_type] = result
                                return result
                            else:
                                error_msg = f"保存图表失败: {save_path}"
                                logger.error(error_msg)
                        else:
                            error_msg = "渲染策略返回失败"
                            logger.error(error_msg)
                        
                        return ChartRenderResult(
                            success=False,
                            chart_type=chart_type,
                            error_message=error_msg,
                            backend_used=self._backend_name,
                            strategy_used=strategy_name,
                        )
                        
                except Exception as render_e:
                    error_msg = f"渲染过程中出错: {str(render_e)}"
                    logger.error(error_msg, exc_info=True)
                    return ChartRenderResult(
                        success=False,
                        chart_type=chart_type,
                        error_message=error_msg,
                        error_details=type(render_e).__name__,
                        backend_used=self._backend_name,
                        strategy_used=strategy_name,
                    )
                    
            except ChartDependencyError as e:
                logger.error(f"依赖错误: {e}")
                return ChartRenderResult(
                    success=False,
                    chart_type=chart_type,
                    error_message=str(e),
                    error_details=f"缺少依赖: {e.missing_dependency}" if hasattr(e, 'missing_dependency') else None,
                    strategy_used=strategy_name,
                )
            except ChartRenderError as e:
                logger.error(f"渲染错误: {e}")
                return ChartRenderResult(
                    success=False,
                    chart_type=chart_type,
                    error_message=e.message,
                    error_details=e.error_details,
                    strategy_used=strategy_name,
                )
            except Exception as e:
                error_msg = f"渲染图表时发生意外错误: {str(e)}"
                logger.error(error_msg, exc_info=True)
                return ChartRenderResult(
                    success=False,
                    chart_type=chart_type,
                    error_message=error_msg,
                    error_details=type(e).__name__,
                    strategy_used=strategy_name,
                )
    
    def render_all_charts(
        self,
        category_distribution: Dict[str, int],
        expiration_timeline: List[Dict[str, Any]],
        waste_statistics: Dict[str, Any],
        output_dir: Optional[str] = None,
    ) -> Dict[str, ChartRenderResult]:
        """
        渲染所有标准图表（保持向后兼容）
        
        Args:
            category_distribution: 类别分布数据
            expiration_timeline: 过期时间线数据
            waste_statistics: 浪费统计数据
            output_dir: 输出目录
        
        Returns:
            Dict[str, ChartRenderResult]: 结果字典
        """
        results = {}
        
        results['category'] = self.render_chart(
            chart_type='category',
            data=category_distribution,
            output_dir=output_dir,
        )
        
        results['expiration'] = self.render_chart(
            chart_type='expiration',
            data=expiration_timeline,
            output_dir=output_dir,
        )
        
        results['waste'] = self.render_chart(
            chart_type='waste',
            data=waste_statistics,
            output_dir=output_dir,
        )
        
        return results
    
    def render_category_chart(
        self,
        data: Dict[str, int],
        output_dir: str,
    ) -> ChartRenderResult:
        """渲染类别分布图（保持向后兼容）"""
        return self.render_chart(
            chart_type='category',
            data=data,
            output_dir=output_dir,
        )
    
    def render_expiration_chart(
        self,
        timeline: List[Dict[str, Any]],
        output_dir: str,
    ) -> ChartRenderResult:
        """渲染过期时间线图（保持向后兼容）"""
        return self.render_chart(
            chart_type='expiration',
            data=timeline,
            output_dir=output_dir,
        )
    
    def render_waste_chart(
        self,
        waste_stats: Dict[str, Any],
        output_dir: str,
    ) -> ChartRenderResult:
        """渲染浪费统计图（保持向后兼容）"""
        return self.render_chart(
            chart_type='waste',
            data=waste_stats,
            output_dir=output_dir,
        )
    
    def get_last_errors(self) -> Dict[str, ChartRenderResult]:
        """获取最近的错误"""
        return self._last_errors.copy()
    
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
        
        if result.backend_used:
            help_parts.append(f"使用后端: {result.backend_used}")
        
        if result.strategy_used:
            help_parts.append(f"使用策略: {result.strategy_used}")
        
        if 'matplotlib' in (result.error_message or '') or \
           '缺少' in (result.error_message or '') or \
           '依赖' in (result.error_message or ''):
            help_parts.append("\n解决方案:")
            help_parts.append("  1. 安装 matplotlib: pip install matplotlib")
            help_parts.append("  2. 对于中文显示问题，确保系统有中文字体")
            help_parts.append("  3. 无GUI环境下使用 'Agg' 后端")
            help_parts.append("  4. 或使用文本报告替代图表功能")
        
        if '策略' in (result.error_message or ''):
            help_parts.append("\n可用图表类型:")
            for chart_type in ChartType:
                if chart_type != ChartType.CUSTOM:
                    help_parts.append(f"  - {chart_type.value}")
        
        return "\n".join(help_parts)
    
    def cleanup(self):
        """清理所有资源"""
        logger.info("清理ChartRenderer资源")
        
        for fig_res in list(self._active_figures):
            try:
                fig_res.close()
            except Exception:
                pass
        self._active_figures.clear()
        
        for temp_file in list(self._active_files):
            try:
                temp_file.cleanup()
            except Exception:
                pass
        self._active_files.clear()
        
        if self._backend:
            try:
                self._backend.cleanup()
            except Exception:
                pass
            self._backend = None
        
        try:
            gc.collect()
        except Exception:
            pass
        
        logger.info("ChartRenderer资源清理完成")
    
    def __del__(self):
        """析构函数，确保资源清理"""
        self.cleanup()
    
    def get_resource_stats(self) -> Dict[str, Any]:
        """
        获取资源统计
        
        Returns:
            Dict[str, Any]: 统计信息
        """
        resource_stats = self._resource_manager.get_active_resources_count()
        return {
            **resource_stats,
            'renderer_active_figures': len(self._active_figures),
            'renderer_active_files': len(self._active_files),
            'current_backend': self._backend_name,
            'is_available': self.is_available(),
        }


chart_renderer = ChartRenderer()
