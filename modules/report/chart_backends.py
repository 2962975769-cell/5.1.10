#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
图表渲染后端模块
抽象工厂模式：支持不同的渲染后端
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional, Tuple, Callable, Type
from enum import Enum
import logging
import os


logger = logging.getLogger(__name__)


class BackendCapability(Enum):
    """后端能力枚举"""
    RASTER = 'raster'
    VECTOR = 'vector'
    ANIMATION = 'animation'
    INTERACTIVE = 'interactive'


@dataclass
class BackendInfo:
    """后端信息"""
    name: str
    display_name: str
    capabilities: List[BackendCapability] = field(default_factory=list)
    file_extensions: List[str] = field(default_factory=list)
    is_available: bool = False
    version: Optional[str] = None
    error_message: Optional[str] = None


class IRenderBackend(ABC):
    """
    渲染后端接口
    抽象工厂模式：定义渲染后端的接口
    
    设计原则：
    1. 依赖倒置：依赖抽象，不依赖具体实现
    2. 开闭原则：通过添加新后端扩展功能
    3. 单一职责：每个后端只负责一种渲染方式
    """
    
    @property
    @abstractmethod
    def backend_name(self) -> str:
        """获取后端名称"""
        pass
    
    @property
    @abstractmethod
    def info(self) -> BackendInfo:
        """获取后端信息"""
        pass
    
    @abstractmethod
    def is_available(self) -> bool:
        """检查后端是否可用"""
        pass
    
    @abstractmethod
    def initialize(self, **kwargs) -> bool:
        """
        初始化后端
        
        Args:
            **kwargs: 初始化参数
        
        Returns:
            bool: 初始化是否成功
        """
        pass
    
    @abstractmethod
    def create_figure(
        self,
        figsize: Tuple[float, float],
        dpi: int = 100,
        **kwargs,
    ) -> Tuple[Any, Any]:
        """
        创建Figure和Axes
        
        Args:
            figsize: 图尺寸
            dpi: 分辨率
            **kwargs: 额外参数
        
        Returns:
            Tuple[Figure, Axes or List[Axes]]: Figure和Axes对象
        """
        pass
    
    @abstractmethod
    def save_figure(
        self,
        figure,
        file_path: str,
        **kwargs,
    ) -> bool:
        """
        保存Figure到文件
        
        Args:
            figure: Figure对象
            file_path: 文件路径
            **kwargs: 保存参数
        
        Returns:
            bool: 保存是否成功
        """
        pass
    
    @abstractmethod
    def close_figure(self, figure) -> bool:
        """
        关闭Figure，释放资源
        
        Args:
            figure: Figure对象
        
        Returns:
            bool: 关闭是否成功
        """
        pass
    
    @abstractmethod
    def cleanup(self):
        """清理后端资源"""
        pass


class MatplotlibBackendBase(IRenderBackend):
    """
    Matplotlib后端基类
    实现通用的Matplotlib功能
    """
    
    def __init__(self):
        self._initialized = False
        self._matplotlib_module = None
        self._pyplot_module = None
        self._figure_count = 0
    
    @property
    @abstractmethod
    def backend_name(self) -> str:
        pass
    
    @property
    def info(self) -> BackendInfo:
        return BackendInfo(
            name=self.backend_name,
            display_name=f"Matplotlib {self.backend_name} Backend",
            is_available=self.is_available(),
        )
    
    def is_available(self) -> bool:
        """检查Matplotlib是否可用"""
        try:
            import matplotlib
            return True
        except ImportError:
            return False
    
    def initialize(self, **kwargs) -> bool:
        """初始化Matplotlib后端"""
        try:
            import matplotlib
            
            backend = kwargs.get('backend', self.backend_name)
            force = kwargs.get('force', False)
            
            matplotlib.use(backend, force=force)
            
            import matplotlib.pyplot as plt
            
            self._matplotlib_module = matplotlib
            self._pyplot_module = plt
            
            font_families = kwargs.get(
                'font_families',
                ['SimHei', 'Microsoft YaHei', 'Arial Unicode MS']
            )
            plt.rcParams['font.sans-serif'] = font_families
            plt.rcParams['axes.unicode_minus'] = kwargs.get('axes_unicode_minus', False)
            
            self._initialized = True
            logger.info(f"Matplotlib后端初始化成功: {backend}")
            
            return True
            
        except ImportError as e:
            logger.error(f"Matplotlib后端初始化失败: 缺少依赖 - {e}")
            return False
        except Exception as e:
            logger.error(f"Matplotlib后端初始化失败: {e}")
            return False
    
    def create_figure(
        self,
        figsize: Tuple[float, float],
        dpi: int = 100,
        nrows: int = 1,
        ncols: int = 1,
        **kwargs,
    ) -> Tuple[Any, Any]:
        """
        创建Figure和Axes
        
        Args:
            figsize: 图尺寸
            dpi: 分辨率
            nrows: 子图行数
            ncols: 子图列数
            **kwargs: 额外参数
        
        Returns:
            Tuple[Figure, Axes or List[Axes]]
        """
        if not self._initialized:
            self.initialize()
        
        plt = self._pyplot_module
        
        fig = plt.figure(figsize=figsize, dpi=dpi)
        self._figure_count += 1
        
        if nrows == 1 and ncols == 1:
            ax = fig.add_subplot(111, **kwargs)
            return fig, ax
        else:
            axes = []
            for i in range(nrows * ncols):
                ax = fig.add_subplot(nrows, ncols, i + 1, **kwargs)
                axes.append(ax)
            return fig, axes
    
    def save_figure(
        self,
        figure,
        file_path: str,
        **kwargs,
    ) -> bool:
        """保存Figure到文件"""
        try:
            bbox_inches = kwargs.get('bbox_inches', 'tight')
            facecolor = kwargs.get('facecolor', 'white')
            pad_inches = kwargs.get('pad_inches', 0.1)
            
            figure.savefig(
                file_path,
                bbox_inches=bbox_inches,
                facecolor=facecolor,
                pad_inches=pad_inches,
                **{k: v for k, v in kwargs.items() 
                   if k not in ['bbox_inches', 'facecolor', 'pad_inches']}
            )
            
            logger.debug(f"Figure已保存到: {file_path}")
            return True
            
        except Exception as e:
            logger.error(f"保存Figure失败: {e}")
            return False
    
    def close_figure(self, figure) -> bool:
        """关闭Figure"""
        try:
            if self._pyplot_module:
                self._pyplot_module.close(figure)
            
            try:
                del figure
            except Exception:
                pass
            
            return True
        except Exception as e:
            logger.warning(f"关闭Figure时出错: {e}")
            return False
    
    def cleanup(self):
        """清理资源"""
        try:
            if self._pyplot_module:
                self._pyplot_module.close('all')
            
            self._matplotlib_module = None
            self._pyplot_module = None
            self._initialized = False
            
            import gc
            gc.collect()
            
            logger.info("Matplotlib后端资源已清理")
        except Exception as e:
            logger.warning(f"清理Matplotlib后端资源时出错: {e}")


class AggBackend(MatplotlibBackendBase):
    """
    Agg渲染后端
    用于生成高质量的栅格图像（PNG、JPG等）
    适合无GUI环境
    """
    
    @property
    def backend_name(self) -> str:
        return 'Agg'
    
    @property
    def info(self) -> BackendInfo:
        return BackendInfo(
            name='Agg',
            display_name='Matplotlib Agg Backend',
            capabilities=[BackendCapability.RASTER],
            file_extensions=['.png', '.jpg', '.jpeg', '.tiff', '.bmp'],
            is_available=self.is_available(),
        )


class SvglBackend(MatplotlibBackendBase):
    """
    SVG渲染后端
    用于生成矢量图像
    """
    
    @property
    def backend_name(self) -> str:
        return 'svg'
    
    @property
    def info(self) -> BackendInfo:
        return BackendInfo(
            name='svg',
            display_name='Matplotlib SVG Backend',
            capabilities=[BackendCapability.VECTOR],
            file_extensions=['.svg'],
            is_available=self.is_available(),
        )


class PdfBackend(MatplotlibBackendBase):
    """
    PDF渲染后端
    用于生成PDF文档
    """
    
    @property
    def backend_name(self) -> str:
        return 'pdf'
    
    @property
    def info(self) -> BackendInfo:
        return BackendInfo(
            name='pdf',
            display_name='Matplotlib PDF Backend',
            capabilities=[BackendCapability.VECTOR],
            file_extensions=['.pdf'],
            is_available=self.is_available(),
        )


class PsBackend(MatplotlibBackendBase):
    """
    PostScript渲染后端
    """
    
    @property
    def backend_name(self) -> str:
        return 'ps'
    
    @property
    def info(self) -> BackendInfo:
        return BackendInfo(
            name='ps',
            display_name='Matplotlib PostScript Backend',
            capabilities=[BackendCapability.VECTOR],
            file_extensions=['.ps', '.eps'],
            is_available=self.is_available(),
        )


class NullBackend(IRenderBackend):
    """
    空后端
    当没有可用的渲染后端时使用
    提供空实现，避免主逻辑崩溃
    """
    
    @property
    def backend_name(self) -> str:
        return 'null'
    
    @property
    def info(self) -> BackendInfo:
        return BackendInfo(
            name='null',
            display_name='Null Backend (No Rendering)',
            capabilities=[],
            file_extensions=[],
            is_available=False,
            error_message='没有可用的渲染后端，请安装matplotlib',
        )
    
    def is_available(self) -> bool:
        return False
    
    def initialize(self, **kwargs) -> bool:
        logger.warning("NullBackend初始化：图表功能将不可用")
        return False
    
    def create_figure(
        self,
        figsize: Tuple[float, float],
        dpi: int = 100,
        **kwargs,
    ) -> Tuple[Any, Any]:
        raise RuntimeError(
            "NullBackend无法创建Figure：缺少渲染后端。"
            "请安装matplotlib: pip install matplotlib"
        )
    
    def save_figure(
        self,
        figure,
        file_path: str,
        **kwargs,
    ) -> bool:
        return False
    
    def close_figure(self, figure) -> bool:
        return True
    
    def cleanup(self):
        pass


class BackendFactory:
    """
    渲染后端工厂
    抽象工厂模式：创建和管理渲染后端
    
    设计原则：
    1. 单一职责：只负责后端的创建和注册
    2. 开闭原则：通过注册新后端扩展功能
    3. 依赖倒置：依赖IRenderBackend接口
    """
    
    _instance = None
    _backends: Dict[str, Type[IRenderBackend]] = {}
    _backend_cache: Dict[str, IRenderBackend] = {}
    _default_backend: str = 'Agg'
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        
        self._register_default_backends()
        self._initialized = True
    
    def _register_default_backends(self):
        """注册默认后端"""
        self._backends['Agg'] = AggBackend
        self._backends['agg'] = AggBackend
        self._backends['svg'] = SvglBackend
        self._backends['pdf'] = PdfBackend
        self._backends['ps'] = PsBackend
        self._backends['null'] = NullBackend
    
    def register_backend(self, name: str, backend_class: Type[IRenderBackend]) -> bool:
        """
        注册新后端
        
        Args:
            name: 后端名称
            backend_class: 后端类（需实现IRenderBackend）
        
        Returns:
            bool: 是否注册成功
        """
        if not issubclass(backend_class, IRenderBackend):
            logger.error(f"后端类必须实现IRenderBackend接口: {backend_class}")
            return False
        
        self._backends[name] = backend_class
        logger.info(f"已注册新后端: {name}")
        return True
    
    def get_backend(
        self,
        name: Optional[str] = None,
        auto_init: bool = True,
        **init_kwargs,
    ) -> IRenderBackend:
        """
        获取后端实例
        
        Args:
            name: 后端名称，默认使用默认后端
            auto_init: 是否自动初始化
            **init_kwargs: 初始化参数
        
        Returns:
            IRenderBackend: 后端实例
        """
        backend_name = name or self._default_backend
        
        if backend_name in self._backend_cache:
            return self._backend_cache[backend_name]
        
        backend_class = self._backends.get(backend_name)
        
        if backend_class is None:
            logger.warning(f"未知的后端: {backend_name}，使用NullBackend")
            backend_class = NullBackend
        
        backend = backend_class()
        
        if auto_init:
            if not backend.initialize(**init_kwargs):
                if backend_name != 'null':
                    logger.warning(f"后端 {backend_name} 初始化失败，使用NullBackend")
                    backend = NullBackend()
                    backend.initialize()
        
        self._backend_cache[backend_name] = backend
        return backend
    
    def get_available_backends(self) -> List[Tuple[str, BackendInfo]]:
        """
        获取所有可用的后端信息
        
        Returns:
            List[Tuple[str, BackendInfo]]: 后端名称和信息列表
        """
        available = []
        for name, backend_class in self._backends.items():
            try:
                backend = backend_class()
                info = backend.info
                if info.is_available:
                    available.append((name, info))
            except Exception as e:
                logger.warning(f"检查后端 {name} 可用性时出错: {e}")
        
        return available
    
    def set_default_backend(self, name: str) -> bool:
        """
        设置默认后端
        
        Args:
            name: 后端名称
        
        Returns:
            bool: 是否设置成功
        """
        if name in self._backends:
            self._default_backend = name
            logger.info(f"默认后端已设置为: {name}")
            return True
        logger.warning(f"未知的后端: {name}")
        return False
    
    def get_default_backend(self) -> str:
        """获取默认后端名称"""
        return self._default_backend
    
    def cleanup_all(self):
        """清理所有缓存的后端"""
        for name, backend in self._backend_cache.items():
            try:
                backend.cleanup()
            except Exception as e:
                logger.warning(f"清理后端 {name} 时出错: {e}")
        
        self._backend_cache.clear()
        logger.info("所有后端已清理")


backend_factory = BackendFactory()


def get_render_backend(
    name: Optional[str] = None,
    **kwargs,
) -> IRenderBackend:
    """
    便捷函数：获取渲染后端
    
    Args:
        name: 后端名称
        **kwargs: 初始化参数
    
    Returns:
        IRenderBackend: 后端实例
    """
    return backend_factory.get_backend(name, **kwargs)


def is_matplotlib_available() -> bool:
    """检查Matplotlib是否可用"""
    try:
        import matplotlib
        return True
    except ImportError:
        return False
