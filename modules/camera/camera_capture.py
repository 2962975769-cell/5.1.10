#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
摄像头捕获模块
"""

import os
import tempfile
from datetime import datetime
from typing import Optional, Tuple
from dataclasses import dataclass


@dataclass
class CameraResult:
    """摄像头捕获结果"""
    success: bool
    image_path: Optional[str] = None
    error_message: str = ""
    timestamp: datetime = None


class CameraCapture:
    """摄像头捕获类"""
    
    def __init__(self):
        self._camera_index = 0
        self._temp_dir = tempfile.gettempdir()
        self._has_opencv = False
        self._has_pillow = False
        
        self._check_dependencies()
    
    def _check_dependencies(self):
        """检查依赖库"""
        try:
            import cv2
            self._has_opencv = True
        except ImportError:
            self._has_opencv = False
        
        try:
            from PIL import Image
            self._has_pillow = True
        except ImportError:
            self._has_pillow = False
    
    def capture(self, camera_index: int = 0, save_path: Optional[str] = None) -> CameraResult:
        """
        从摄像头捕获图像
        """
        self._camera_index = camera_index
        
        if not self._has_opencv:
            return self._capture_fallback(save_path)
        
        return self._capture_with_opencv(save_path)
    
    def _capture_with_opencv(self, save_path: Optional[str] = None) -> CameraResult:
        """使用OpenCV捕获图像"""
        import cv2
        import numpy as np
        
        cap = cv2.VideoCapture(self._camera_index, cv2.CAP_DSHOW)
        
        if not cap.isOpened():
            cap = cv2.VideoCapture(self._camera_index)
        
        if not cap.isOpened():
            return CameraResult(
                success=False,
                error_message="无法打开摄像头，请检查设备连接"
            )
        
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1920)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 1080)
        
        for i in range(5):
            ret, frame = cap.read()
        
        ret, frame = cap.read()
        cap.release()
        
        if not ret or frame is None:
            return CameraResult(
                success=False,
                error_message="无法捕获图像，请重试"
            )
        
        if save_path is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            save_path = os.path.join(self._temp_dir, f"capture_{timestamp}.jpg")
        
        cv2.imwrite(save_path, frame, [cv2.IMWRITE_JPEG_QUALITY, 95])
        
        return CameraResult(
            success=True,
            image_path=save_path,
            timestamp=datetime.now()
        )
    
    def _capture_fallback(self, save_path: Optional[str] = None) -> CameraResult:
        """降级捕获方法（返回模拟结果）"""
        if save_path is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            save_path = os.path.join(self._temp_dir, f"capture_{timestamp}.jpg")
        
        if self._has_pillow:
            from PIL import Image, ImageDraw, ImageFont
            
            img = Image.new('RGB', (640, 480), color=(240, 240, 240))
            draw = ImageDraw.Draw(img)
            
            try:
                font = ImageFont.load_default()
            except:
                font = None
            
            text = "摄像头捕获区域\n请安装OpenCV以启用摄像头功能\n(pip install opencv-python)"
            y_position = 180
            for line in text.split('\n'):
                if font:
                    bbox = draw.textbbox((0, 0), line, font=font)
                    text_width = bbox[2] - bbox[0]
                    x_position = (640 - text_width) // 2
                    draw.text((x_position, y_position), line, fill=(50, 50, 50), font=font)
                else:
                    draw.text((100, y_position), line, fill=(50, 50, 50))
                y_position += 40
            
            img.save(save_path, 'JPEG', quality=95)
            
            return CameraResult(
                success=True,
                image_path=save_path,
                timestamp=datetime.now()
            )
        else:
            return CameraResult(
                success=False,
                error_message="请安装必要的依赖库：\npip install opencv-python pillow"
            )
    
    def list_cameras(self) -> list:
        """列出可用的摄像头"""
        if not self._has_opencv:
            return []
        
        import cv2
        
        cameras = []
        index = 0
        
        while index < 10:
            cap = cv2.VideoCapture(index, cv2.CAP_DSHOW)
            if cap.isOpened():
                ret, _ = cap.read()
                if ret:
                    cameras.append({
                        'index': index,
                        'name': f'摄像头 {index + 1}'
                    })
                cap.release()
            index += 1
        
        return cameras
    
    def get_camera_info(self, camera_index: int = 0) -> dict:
        """获取摄像头信息"""
        if not self._has_opencv:
            return {
                'available': False,
                'error': 'OpenCV未安装'
            }
        
        import cv2
        
        cap = cv2.VideoCapture(camera_index, cv2.CAP_DSHOW)
        
        if not cap.isOpened():
            cap = cv2.VideoCapture(camera_index)
        
        if not cap.isOpened():
            return {
                'available': False,
                'error': '无法打开摄像头'
            }
        
        info = {
            'available': True,
            'width': int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
            'height': int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
            'fps': cap.get(cv2.CAP_PROP_FPS),
        }
        
        cap.release()
        return info
    
    def is_available(self) -> bool:
        """检查摄像头是否可用"""
        return self._has_opencv and len(self.list_cameras()) > 0


camera_capture = CameraCapture()
