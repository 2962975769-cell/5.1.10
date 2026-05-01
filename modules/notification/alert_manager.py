#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
预警通知管理模块
"""

from datetime import date, datetime, timedelta
from typing import List, Dict, Any, Optional, Callable
from dataclasses import dataclass, asdict
from enum import Enum
import threading
import time


class AlertLevel(Enum):
    """预警级别"""
    EXPIRED = "expired"
    CRITICAL = "critical"
    WARNING = "warning"
    NOTICE = "notice"
    NORMAL = "normal"


@dataclass
class AlertConfig:
    """预警配置"""
    level: AlertLevel
    days_before: int
    priority: int
    color: str
    description: str
    sound_enabled: bool = True
    notification_enabled: bool = True


@dataclass
class AlertInfo:
    """预警信息"""
    id: Optional[int]
    food_id: int
    food_name: str
    level: AlertLevel
    days_remaining: int
    expiry_date: date
    purchase_date: date
    category: str
    is_read: bool
    is_dismissed: bool
    created_at: datetime
    dismissed_at: Optional[datetime]


class AlertManager:
    """预警管理器"""
    
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        
        self._alert_configs = self._init_alert_configs()
        self._listeners: Dict[str, List[Callable]] = {}
        self._monitor_thread: Optional[threading.Thread] = None
        self._stop_monitor = False
        self._initialized = True
    
    def _init_alert_configs(self) -> Dict[AlertLevel, AlertConfig]:
        """初始化预警配置"""
        return {
            AlertLevel.EXPIRED: AlertConfig(
                level=AlertLevel.EXPIRED,
                days_before=-1,
                priority=1,
                color='#FF0000',
                description='已过期',
                sound_enabled=True,
                notification_enabled=True,
            ),
            AlertLevel.CRITICAL: AlertConfig(
                level=AlertLevel.CRITICAL,
                days_before=1,
                priority=2,
                color='#FF4444',
                description='即将过期（1天内）',
                sound_enabled=True,
                notification_enabled=True,
            ),
            AlertLevel.WARNING: AlertConfig(
                level=AlertLevel.WARNING,
                days_before=3,
                priority=3,
                color='#FFA500',
                description='即将过期（3天内）',
                sound_enabled=True,
                notification_enabled=True,
            ),
            AlertLevel.NOTICE: AlertConfig(
                level=AlertLevel.NOTICE,
                days_before=7,
                priority=4,
                color='#FFD700',
                description='即将过期（7天内）',
                sound_enabled=False,
                notification_enabled=True,
            ),
            AlertLevel.NORMAL: AlertConfig(
                level=AlertLevel.NORMAL,
                days_before=30,
                priority=5,
                color='#00AA00',
                description='正常',
                sound_enabled=False,
                notification_enabled=False,
            ),
        }
    
    def get_alert_level(self, days_remaining: int) -> AlertLevel:
        """根据剩余天数获取预警级别"""
        if days_remaining < 0:
            return AlertLevel.EXPIRED
        elif days_remaining <= 1:
            return AlertLevel.CRITICAL
        elif days_remaining <= 3:
            return AlertLevel.WARNING
        elif days_remaining <= 7:
            return AlertLevel.NOTICE
        else:
            return AlertLevel.NORMAL
    
    def get_alert_config(self, level: AlertLevel) -> AlertConfig:
        """获取预警配置"""
        return self._alert_configs.get(level, self._alert_configs[AlertLevel.NORMAL])
    
    def check_food_alerts(self, food_item) -> List[AlertInfo]:
        """检查食品是否需要触发预警"""
        from models.food_item import FoodStatus
        
        if food_item.status != FoodStatus.ACTIVE:
            return []
        
        days_remaining = food_item.days_remaining
        alert_level = self.get_alert_level(days_remaining)
        
        if alert_level == AlertLevel.NORMAL:
            return []
        
        config = self.get_alert_config(alert_level)
        if not config.notification_enabled:
            return []
        
        alert = AlertInfo(
            id=None,
            food_id=food_item.id or 0,
            food_name=food_item.name,
            level=alert_level,
            days_remaining=days_remaining,
            expiry_date=food_item.expiry_date,
            purchase_date=food_item.purchase_date,
            category=food_item.category.value,
            is_read=False,
            is_dismissed=False,
            created_at=datetime.now(),
            dismissed_at=None,
        )
        
        return [alert]
    
    def check_all_alerts(self, food_items: list) -> List[AlertInfo]:
        """检查所有食品的预警"""
        all_alerts = []
        for item in food_items:
            alerts = self.check_food_alerts(item)
            all_alerts.extend(alerts)
        
        all_alerts.sort(key=lambda x: self.get_alert_config(x.level).priority)
        return all_alerts
    
    def get_statistics(self, food_items: list) -> Dict[str, Any]:
        """获取预警统计"""
        stats = {
            'total': len(food_items),
            'by_level': {
                'expired': 0,
                'critical': 0,
                'warning': 0,
                'notice': 0,
                'normal': 0,
            },
            'urgent_count': 0,
        }
        
        for item in food_items:
            level = self.get_alert_level(item.days_remaining)
            level_key = level.value
            if level_key in stats['by_level']:
                stats['by_level'][level_key] += 1
            
            if level in [AlertLevel.EXPIRED, AlertLevel.CRITICAL]:
                stats['urgent_count'] += 1
        
        return stats
    
    def add_listener(self, event: str, callback: Callable):
        """添加事件监听器"""
        if event not in self._listeners:
            self._listeners[event] = []
        self._listeners[event].append(callback)
    
    def remove_listener(self, event: str, callback: Callable):
        """移除事件监听器"""
        if event in self._listeners and callback in self._listeners[event]:
            self._listeners[event].remove(callback)
    
    def _notify_listeners(self, event: str, data: Any):
        """通知监听器"""
        if event in self._listeners:
            for callback in self._listeners[event]:
                try:
                    callback(data)
                except Exception:
                    pass
    
    def start_monitor(self, check_interval: int = 300):
        """启动预警监控线程"""
        if self._monitor_thread and self._monitor_thread.is_alive():
            return
        
        self._stop_monitor = False
        
        def monitor_loop():
            while not self._stop_monitor:
                try:
                    self._check_and_notify()
                except Exception:
                    pass
                
                for _ in range(check_interval):
                    if self._stop_monitor:
                        break
                    time.sleep(1)
        
        self._monitor_thread = threading.Thread(target=monitor_loop, daemon=True)
        self._monitor_thread.start()
    
    def stop_monitor(self):
        """停止监控"""
        self._stop_monitor = True
        if self._monitor_thread:
            self._monitor_thread.join(timeout=5)
    
    def _check_and_notify(self):
        """检查并通知"""
        from models.database import db
        from models.food_item import FoodStatus
        
        food_items = db.get_all_food_items()
        active_items = [item for item in food_items if item.status == FoodStatus.ACTIVE]
        
        alerts = self.check_all_alerts(active_items)
        
        urgent_alerts = [a for a in alerts if a.level in [AlertLevel.EXPIRED, AlertLevel.CRITICAL]]
        if urgent_alerts:
            self._notify_listeners('urgent_alerts', urgent_alerts)
        
        self._notify_listeners('alerts_updated', alerts)
    
    def show_system_notification(self, title: str, message: str, level: AlertLevel = AlertLevel.NOTICE):
        """显示系统通知"""
        try:
            from win10toast import ToastNotifier
            toaster = ToastNotifier()
            toaster.show_toast(
                title,
                message,
                icon_path=None,
                duration=5,
                threaded=True
            )
        except ImportError:
            try:
                import tkinter as tk
                from tkinter import messagebox
                
                root = tk.Tk()
                root.withdraw()
                
                config = self.get_alert_config(level)
                if level in [AlertLevel.EXPIRED, AlertLevel.CRITICAL]:
                    messagebox.showerror(title, message)
                elif level == AlertLevel.WARNING:
                    messagebox.showwarning(title, message)
                else:
                    messagebox.showinfo(title, message)
                
                root.destroy()
            except Exception:
                pass
    
    def create_alert_message(self, alert: AlertInfo) -> Dict[str, str]:
        """创建预警消息"""
        config = self.get_alert_config(alert.level)
        
        if alert.level == AlertLevel.EXPIRED:
            title = "⚠️ 食品已过期"
            message = f"【{alert.food_name}】已过期 {abs(alert.days_remaining)} 天，请立即处理！"
        elif alert.level == AlertLevel.CRITICAL:
            title = "🔴 紧急预警"
            message = f"【{alert.food_name}】将在 {alert.days_remaining} 天后过期，请尽快食用！"
        elif alert.level == AlertLevel.WARNING:
            title = "🟠 预警通知"
            message = f"【{alert.food_name}】将在 {alert.days_remaining} 天后过期，建议近期食用。"
        elif alert.level == AlertLevel.NOTICE:
            title = "🟡 温馨提醒"
            message = f"【{alert.food_name}】将在 {alert.days_remaining} 天后过期，请注意保质期。"
        else:
            title = "✅ 正常"
            message = f"【{alert.food_name}】保质期充足。"
        
        return {
            'title': title,
            'message': message,
            'color': config.color,
            'priority': config.priority,
        }


alert_manager = AlertManager()
