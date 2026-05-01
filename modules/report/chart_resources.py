#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
图表资源管理模块
负责Matplotlib资源和临时文件的管理，确保资源被正确释放
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional, Tuple, Callable, ContextManager
from contextlib import contextmanager
from enum import Enum
import os
import tempfile
import logging
import weakref
import gc


logger = logging.getLogger(__name__)


class BackendType(Enum):
    """渲染后端类型"""
    AGG = 'Agg'
    SVG = 'svg'
    PDF = 'pdf'
    PS = 'ps'
    CAIRO = 'cairo'
    DEFAULT = 'Agg'


@dataclass
class FigureResource:
    """
    Figure资源包装类
    用于跟踪和管理Matplotlib Figure资源
    """
    figure: Any
    axes: List[Any]
    backend: str
    created_at: float = field(default_factory=lambda: __import__('time').time())
    closed: bool = False
    
    def close(self):
        """关闭Figure，释放资源"""
        if self.closed:
            return
        
        try:
            import matplotlib.pyplot as plt
            
            for ax in self.axes:
                try:
                    ax.clear()
                except Exception:
                    pass
            
            plt.close(self.figure)
            self.closed = True
            
            logger.debug(f"Figure资源已关闭 (backend={self.backend})")
            
        except Exception as e:
            logger.warning(f"关闭Figure时出错: {e}")
        finally:
            try:
                del self.figure
                del self.axes
                gc.collect()
            except Exception:
                pass
    
    def __del__(self):
        """析构函数，确保资源被释放"""
        if not self.closed:
            logger.warning("FigureResource在析构时仍未关闭，将自动关闭")
            self.close()


@dataclass
class TemporaryFile:
    """
    临时文件包装类
    用于管理临时文件的创建和清理
    """
    file_path: str
    auto_cleanup: bool = True
    created_at: float = field(default_factory=lambda: __import__('time').time())
    cleaned: bool = False
    
    def cleanup(self):
        """清理临时文件"""
        if self.cleaned:
            return
        
        try:
            if os.path.exists(self.file_path):
                os.unlink(self.file_path)
                logger.debug(f"临时文件已清理: {self.file_path}")
            self.cleaned = True
        except Exception as e:
            logger.warning(f"清理临时文件时出错: {self.file_path}, 错误: {e}")
    
    def __del__(self):
        """析构函数，自动清理临时文件"""
        if self.auto_cleanup and not self.cleaned:
            logger.warning(f"TemporaryFile在析构时仍未清理，将自动清理: {self.file_path}")
            self.cleanup()


class MatplotlibResourceManager:
    """
    Matplotlib资源管理器
    使用上下文管理器确保资源被正确释放
    
    设计原则：
    1. RAII模式：通过上下文管理器确保资源获取即初始化
    2. 显式释放：提供close方法手动释放
    3. 垃圾回收兜底：析构函数确保最终释放
    4. 资源跟踪：跟踪所有创建的资源
    """
    
    _instance = None
    _active_figures: weakref.WeakValueDictionary = weakref.WeakValueDictionary()
    _active_files: weakref.WeakValueDictionary = weakref.WeakValueDictionary()
    _figure_counter: int = 0
    _file_counter: int = 0
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        
        self._initialized = True
        logger.info("MatplotlibResourceManager初始化完成")
    
    @contextmanager
    def manage_figure(
        self,
        figsize: Tuple[float, float] = (8, 6),
        dpi: int = 100,
        backend: str = 'Agg',
        tight_layout: bool = True,
    ) -> ContextManager[FigureResource]:
        """
        上下文管理器：管理Figure的创建和释放
        
        Args:
            figsize: 图尺寸 (宽度, 高度)
            dpi: 分辨率
            backend: 渲染后端
            tight_layout: 是否自动调整布局
        
        Yields:
            FigureResource: Figure资源包装对象
        
        Usage:
            with resource_manager.manage_figure((10, 6), dpi=100) as fig_res:
                # 使用 fig_res.figure 和 fig_res.axes
                ax = fig_res.figure.add_subplot(111)
                ax.plot([1, 2, 3])
                # 离开with块时自动释放资源
        """
        figure = None
        fig_res = None
        
        try:
            import matplotlib
            matplotlib.use(backend, force=False)
            
            import matplotlib.pyplot as plt
            
            figure = plt.figure(figsize=figsize, dpi=dpi)
            
            MatplotlibResourceManager._figure_counter += 1
            figure_id = f"figure_{MatplotlibResourceManager._figure_counter}"
            
            fig_res = FigureResource(
                figure=figure,
                axes=[],
                backend=backend,
            )
            
            MatplotlibResourceManager._active_figures[figure_id] = fig_res
            
            logger.debug(f"创建Figure资源: {figure_id}, backend={backend}, figsize={figsize}")
            
            yield fig_res
            
        finally:
            if fig_res is not None:
                fig_res.close()
                if figure_id in MatplotlibResourceManager._active_figures:
                    try:
                        del MatplotlibResourceManager._active_figures[figure_id]
                    except Exception:
                        pass
    
    @contextmanager
    def manage_axes(
        self,
        figure_resource: FigureResource,
        nrows: int = 1,
        ncols: int = 1,
        **kwargs,
    ) -> ContextManager[List[Any]]:
        """
        上下文管理器：管理Axes的创建
        
        Args:
            figure_resource: Figure资源对象
            nrows: 行数
            ncols: 列数
            **kwargs: 传递给subplots的参数
        
        Yields:
            List[Any]: Axes对象列表
        """
        axes = []
        try:
            fig = figure_resource.figure
            
            if nrows == 1 and ncols == 1:
                ax = fig.add_subplot(111, **kwargs)
                axes = [ax]
            else:
                for i in range(nrows * ncols):
                    ax = fig.add_subplot(nrows, ncols, i + 1, **kwargs)
                    axes.append(ax)
            
            figure_resource.axes = axes
            
            yield axes
            
        finally:
            pass
    
    @contextmanager
    def manage_temporary_file(
        self,
        directory: Optional[str] = None,
        prefix: str = 'chart_',
        suffix: str = '.png',
        auto_cleanup: bool = True,
    ) -> ContextManager[TemporaryFile]:
        """
        上下文管理器：管理临时文件的创建和清理
        
        Args:
            directory: 目录，默认使用系统临时目录
            prefix: 文件名前缀
            suffix: 文件名后缀（扩展名）
            auto_cleanup: 是否自动清理
        
        Yields:
            TemporaryFile: 临时文件包装对象
        
        Usage:
            with resource_manager.manage_temporary_file(suffix='.png') as temp_file:
                # 使用 temp_file.file_path
                plt.savefig(temp_file.file_path)
                # 离开with块时自动清理文件
        """
        temp_file = None
        file_handle = None
        
        try:
            if directory is None:
                directory = tempfile.gettempdir()
            
            file_handle, file_path = tempfile.mkstemp(
                suffix=suffix,
                prefix=prefix,
                dir=directory,
            )
            
            MatplotlibResourceManager._file_counter += 1
            file_id = f"file_{MatplotlibResourceManager._file_counter}"
            
            temp_file = TemporaryFile(
                file_path=file_path,
                auto_cleanup=auto_cleanup,
            )
            
            MatplotlibResourceManager._active_files[file_id] = temp_file
            
            logger.debug(f"创建临时文件: {file_path}")
            
            yield temp_file
            
        finally:
            if file_handle is not None:
                try:
                    os.close(file_handle)
                except Exception:
                    pass
            
            if temp_file is not None and auto_cleanup:
                temp_file.cleanup()
                if file_id in MatplotlibResourceManager._active_files:
                    try:
                        del MatplotlibResourceManager._active_files[file_id]
                    except Exception:
                        pass
    
    def create_temporary_file(
        self,
        directory: Optional[str] = None,
        prefix: str = 'chart_',
        suffix: str = '.png',
        auto_cleanup: bool = True,
    ) -> TemporaryFile:
        """
        创建临时文件（非上下文管理器方式）
        
        Args:
            directory: 目录
            prefix: 前缀
            suffix: 后缀
            auto_cleanup: 是否自动清理
        
        Returns:
            TemporaryFile: 临时文件对象
        """
        if directory is None:
            directory = tempfile.gettempdir()
        
        file_handle, file_path = tempfile.mkstemp(
            suffix=suffix,
            prefix=prefix,
            dir=directory,
        )
        
        try:
            os.close(file_handle)
        except Exception:
            pass
        
        return TemporaryFile(
            file_path=file_path,
            auto_cleanup=auto_cleanup,
        )
    
    def get_active_resources_count(self) -> Dict[str, int]:
        """
        获取当前活动资源计数
        
        Returns:
            Dict[str, int]: 资源计数
        """
        return {
            'active_figures': len(MatplotlibResourceManager._active_figures),
            'active_files': len(MatplotlibResourceManager._active_files),
            'total_figures_created': MatplotlibResourceManager._figure_counter,
            'total_files_created': MatplotlibResourceManager._file_counter,
        }
    
    def force_cleanup_all(self):
        """
        强制清理所有活动资源
        紧急情况下使用
        """
        logger.warning("强制清理所有资源")
        
        figures_to_clean = list(MatplotlibResourceManager._active_figures.values())
        for fig_res in figures_to_clean:
            try:
                fig_res.close()
            except Exception as e:
                logger.error(f"清理Figure时出错: {e}")
        
        files_to_clean = list(MatplotlibResourceManager._active_files.values())
        for temp_file in files_to_clean:
            try:
                temp_file.cleanup()
            except Exception as e:
                logger.error(f"清理临时文件时出错: {e}")
        
        MatplotlibResourceManager._active_figures.clear()
        MatplotlibResourceManager._active_files.clear()
        
        try:
            gc.collect()
        except Exception:
            pass
        
        logger.info("所有资源已强制清理")


resource_manager = MatplotlibResourceManager()


class ResourceGuard:
    """
    资源保护器
    使用装饰器模式确保资源被正确释放
    """
    
    def __init__(self, cleanup_callback: Optional[Callable] = None):
        """
        初始化资源保护器
        
        Args:
            cleanup_callback: 清理回调函数
        """
        self._cleanup_callback = cleanup_callback
        self._resources = []
    
    def add_resource(self, resource):
        """
        添加需要管理的资源
        
        Args:
            resource: 资源对象（需实现close()方法）
        """
        self._resources.append(resource)
    
    def cleanup(self):
        """清理所有资源"""
        errors = []
        
        for resource in reversed(self._resources):
            try:
                if hasattr(resource, 'close') and callable(resource.close):
                    resource.close()
                elif hasattr(resource, 'cleanup') and callable(resource.cleanup):
                    resource.cleanup()
            except Exception as e:
                errors.append(str(e))
        
        if self._cleanup_callback:
            try:
                self._cleanup_callback()
            except Exception as e:
                errors.append(str(e))
        
        self._resources.clear()
        
        if errors:
            logger.warning(f"资源清理时发生 {len(errors)} 个错误: {errors}")
    
    def __enter__(self):
        """进入上下文"""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """退出上下文，确保清理"""
        self.cleanup()
        return False
