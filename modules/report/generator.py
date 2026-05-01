#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
可视化报告生成模块
"""

from datetime import date, datetime, timedelta
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from collections import defaultdict
import os
import tempfile


@dataclass
class ReportData:
    """报告数据"""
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


class ReportGenerator:
    """报告生成器"""
    
    def __init__(self):
        self._has_matplotlib = False
        self._has_pandas = False
        self._check_dependencies()
    
    def _check_dependencies(self):
        """检查依赖库"""
        try:
            import matplotlib
            matplotlib.use('Agg')
            self._has_matplotlib = True
        except ImportError:
            self._has_matplotlib = False
        
        try:
            import pandas as pd
            self._has_pandas = True
        except ImportError:
            self._has_pandas = False
    
    def generate_report(
        self,
        food_items: List,
        period_days: int = 30,
    ) -> ReportData:
        """
        生成报告数据
        
        Args:
            food_items: 食品项目列表
            period_days: 统计周期天数
        
        Returns:
            ReportData: 报告数据
        """
        from models.food_item import FoodStatus
        
        period_end = date.today()
        period_start = period_end - timedelta(days=period_days)
        
        active_items = [item for item in food_items if item.status == FoodStatus.ACTIVE]
        expired_items = [item for item in food_items if item.is_expired and item.status == FoodStatus.ACTIVE]
        consumed_items = [item for item in food_items if item.status == FoodStatus.CONSUMED]
        discarded_items = [item for item in food_items if item.status == FoodStatus.DISCARDED]
        
        category_distribution = defaultdict(int)
        for item in active_items:
            category_distribution[item.category.value] += 1
        
        storage_distribution = defaultdict(int)
        for item in active_items:
            storage_distribution[item.storage_condition] += 1
        
        expiration_timeline = self._build_expiration_timeline(active_items)
        
        waste_statistics = self._calculate_waste_statistics(
            food_items, period_start, period_end
        )
        
        spending_summary = self._calculate_spending(food_items, period_start, period_end)
        
        recommendations = self._generate_recommendations(
            active_items, expired_items, category_distribution
        )
        
        return ReportData(
            period_start=period_start,
            period_end=period_end,
            total_items=len(food_items),
            active_items=len(active_items),
            expired_items=len(expired_items),
            consumed_items=len(consumed_items),
            discarded_items=len(discarded_items),
            category_distribution=dict(category_distribution),
            storage_distribution=dict(storage_distribution),
            expiration_timeline=expiration_timeline,
            waste_statistics=waste_statistics,
            spending_summary=spending_summary,
            recommendations=recommendations,
        )
    
    def _build_expiration_timeline(self, active_items: List) -> List[Dict[str, Any]]:
        """构建过期时间线"""
        today = date.today()
        timeline = []
        
        intervals = [
            {'label': '已过期', 'min_days': -999, 'max_days': -1},
            {'label': '1天内', 'min_days': 0, 'max_days': 1},
            {'label': '2-3天', 'min_days': 2, 'max_days': 3},
            {'label': '4-7天', 'min_days': 4, 'max_days': 7},
            {'label': '8-14天', 'min_days': 8, 'max_days': 14},
            {'label': '15-30天', 'min_days': 15, 'max_days': 30},
            {'label': '30天以上', 'min_days': 31, 'max_days': 999},
        ]
        
        for interval in intervals:
            count = 0
            items = []
            for item in active_items:
                days = item.days_remaining
                if interval['min_days'] <= days <= interval['max_days']:
                    count += 1
                    items.append({
                        'name': item.name,
                        'days_remaining': days,
                        'expiry_date': item.expiry_date.isoformat(),
                    })
            
            timeline.append({
                'label': interval['label'],
                'count': count,
                'items': items,
            })
        
        return timeline
    
    def _calculate_waste_statistics(
        self,
        food_items: List,
        period_start: date,
        period_end: date,
    ) -> Dict[str, Any]:
        """计算浪费统计"""
        from models.food_item import FoodStatus
        
        total_count = 0
        wasted_count = 0
        wasted_value = 0.0
        total_value = 0.0
        
        for item in food_items:
            if item.purchase_date and period_start <= item.purchase_date <= period_end:
                total_count += 1
                if item.price:
                    total_value += item.price
            
            if item.status in [FoodStatus.DISCARDED, FoodStatus.EXPIRED]:
                if item.purchase_date and period_start <= item.purchase_date <= period_end:
                    wasted_count += 1
                    if item.price:
                        wasted_value += item.price
        
        waste_rate = 0.0
        if total_count > 0:
            waste_rate = wasted_count / total_count
        
        value_waste_rate = 0.0
        if total_value > 0:
            value_waste_rate = wasted_value / total_value
        
        return {
            'total_count': total_count,
            'wasted_count': wasted_count,
            'total_value': round(total_value, 2),
            'wasted_value': round(wasted_value, 2),
            'waste_rate': round(waste_rate, 4),
            'value_waste_rate': round(value_waste_rate, 4),
            'wasted_percentage': round(waste_rate * 100, 1),
            'value_wasted_percentage': round(value_waste_rate * 100, 1),
        }
    
    def _calculate_spending(
        self,
        food_items: List,
        period_start: date,
        period_end: date,
    ) -> Dict[str, Any]:
        """计算消费统计"""
        total_spending = 0.0
        item_count = 0
        category_spending = defaultdict(float)
        
        for item in food_items:
            if item.purchase_date and period_start <= item.purchase_date <= period_end:
                if item.price:
                    total_spending += item.price
                    item_count += 1
                    category_spending[item.category.value] += item.price
        
        avg_price = 0.0
        if item_count > 0:
            avg_price = total_spending / item_count
        
        weekly_spending = 0.0
        weekly_start = period_end - timedelta(days=7)
        for item in food_items:
            if item.purchase_date and weekly_start <= item.purchase_date <= period_end:
                if item.price:
                    weekly_spending += item.price
        
        return {
            'total_spending': round(total_spending, 2),
            'item_count': item_count,
            'avg_price': round(avg_price, 2),
            'weekly_spending': round(weekly_spending, 2),
            'category_spending': dict(category_spending),
        }
    
    def _generate_recommendations(
        self,
        active_items: List,
        expired_items: List,
        category_distribution: Dict[str, int],
    ) -> List[str]:
        """生成建议"""
        recommendations = []
        
        if expired_items:
            recommendations.append(
                f"当前有 {len(expired_items)} 件食品已过期，建议及时清理并检查储存条件。"
            )
        
        urgent_items = [item for item in active_items if 0 <= item.days_remaining <= 3]
        if urgent_items:
            names = "、".join([item.name for item in urgent_items[:3]])
            recommendations.append(
                f"有 {len(urgent_items)} 件食品即将过期（{names}等），建议优先食用或用于烹饪。"
            )
        
        high_risk_categories = ['肉类', '海鲜', '乳制品']
        for cat in high_risk_categories:
            if category_distribution.get(cat, 0) > 3:
                recommendations.append(
                    f"{cat}类食品库存较多（{category_distribution[cat]}件），请注意冷藏/冷冻储存，避免变质浪费。"
                )
        
        total_active = len(active_items)
        if total_active > 20:
            recommendations.append(
                f"当前库存较多（{total_active}件），建议减少采购频率，按需购买以避免浪费。"
            )
        
        if not recommendations:
            recommendations.append(
                "当前食品管理状况良好，继续保持定期检查和合理储存的习惯。"
            )
        
        return recommendations
    
    def generate_charts(
        self,
        report_data: ReportData,
        output_dir: Optional[str] = None,
    ) -> Dict[str, str]:
        """
        生成图表
        
        Args:
            report_data: 报告数据
            output_dir: 输出目录
        
        Returns:
            图表文件路径字典
        """
        if not self._has_matplotlib:
            return {}
        
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        from matplotlib.patches import Wedge
        
        if output_dir is None:
            output_dir = tempfile.gettempdir()
        
        chart_paths = {}
        
        try:
            category_path = os.path.join(output_dir, 'category_chart.png')
            self._create_category_chart(
                report_data.category_distribution,
                category_path
            )
            chart_paths['category'] = category_path
        except Exception:
            pass
        
        try:
            expiration_path = os.path.join(output_dir, 'expiration_chart.png')
            self._create_expiration_chart(
                report_data.expiration_timeline,
                expiration_path
            )
            chart_paths['expiration'] = expiration_path
        except Exception:
            pass
        
        try:
            waste_path = os.path.join(output_dir, 'waste_chart.png')
            self._create_waste_chart(
                report_data.waste_statistics,
                waste_path
            )
            chart_paths['waste'] = waste_path
        except Exception:
            pass
        
        return chart_paths
    
    def _create_category_chart(self, data: Dict[str, int], save_path: str):
        """创建类别分布图"""
        import matplotlib.pyplot as plt
        import matplotlib as mpl
        
        plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'Arial Unicode MS']
        plt.rcParams['axes.unicode_minus'] = False
        
        fig, ax = plt.subplots(figsize=(8, 6), dpi=100)
        
        categories = list(data.keys())
        counts = list(data.values())
        
        colors = plt.cm.Set3(range(len(categories)))
        
        bars = ax.barh(categories, counts, color=colors, edgecolor='white', linewidth=1)
        
        for bar in bars:
            width = bar.get_width()
            ax.text(width + 0.1, bar.get_y() + bar.get_height()/2,
                    f'{int(width)}',
                    va='center', fontsize=10)
        
        ax.set_xlabel('数量', fontsize=11)
        ax.set_ylabel('类别', fontsize=11)
        ax.set_title('食品类别分布', fontsize=13, fontweight='bold', pad=15)
        
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        
        plt.tight_layout()
        plt.savefig(save_path, bbox_inches='tight', facecolor='white')
        plt.close()
    
    def _create_expiration_chart(self, timeline: List[Dict], save_path: str):
        """创建过期时间线图"""
        import matplotlib.pyplot as plt
        
        plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'Arial Unicode MS']
        plt.rcParams['axes.unicode_minus'] = False
        
        fig, ax = plt.subplots(figsize=(10, 6), dpi=100)
        
        labels = [item['label'] for item in timeline]
        counts = [item['count'] for item in timeline]
        
        colors = ['#FF4444', '#FF6B6B', '#FFA500', '#FFD700', '#90EE90', '#87CEEB', '#9370DB']
        
        bars = ax.bar(labels, counts, color=colors, edgecolor='white', linewidth=1)
        
        for bar, color in zip(bars, colors):
            height = bar.get_height()
            ax.text(bar.get_x() + bar.get_width()/2, height + 0.2,
                    f'{int(height)}',
                    ha='center', fontsize=10)
        
        ax.set_ylabel('数量', fontsize=11)
        ax.set_title('保质期时间分布', fontsize=13, fontweight='bold', pad=15)
        
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        
        plt.xticks(rotation=45, ha='right')
        plt.tight_layout()
        plt.savefig(save_path, bbox_inches='tight', facecolor='white')
        plt.close()
    
    def _create_waste_chart(self, waste_stats: Dict[str, Any], save_path: str):
        """创建浪费统计图"""
        import matplotlib.pyplot as plt
        
        plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'Arial Unicode MS']
        plt.rcParams['axes.unicode_minus'] = False
        
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5), dpi=100)
        
        consumed = waste_stats['total_count'] - waste_stats['wasted_count']
        wasted = waste_stats['wasted_count']
        
        labels1 = ['已食用', '浪费']
        sizes1 = [consumed, wasted]
        colors1 = ['#4CAF50', '#FF6B6B']
        
        wedges1, texts1, autotexts1 = ax1.pie(
            sizes1, labels=labels1, colors=colors1,
            autopct='%1.1f%%', startangle=90,
            textprops={'fontsize': 10}
        )
        ax1.set_title('食品消耗分布（按数量）', fontsize=12, fontweight='bold', pad=15)
        ax1.axis('equal')
        
        total_value = waste_stats['total_value']
        wasted_value = waste_stats['wasted_value']
        consumed_value = total_value - wasted_value
        
        labels2 = ['已食用价值', '浪费价值']
        sizes2 = [consumed_value, wasted_value]
        colors2 = ['#2196F3', '#FF9800']
        
        wedges2, texts2, autotexts2 = ax2.pie(
            sizes2, labels=labels2, colors=colors2,
            autopct='%1.1f%%', startangle=90,
            textprops={'fontsize': 10}
        )
        ax2.set_title('食品消耗分布（按价值）', fontsize=12, fontweight='bold', pad=15)
        ax2.axis('equal')
        
        plt.tight_layout()
        plt.savefig(save_path, bbox_inches='tight', facecolor='white')
        plt.close()
    
    def export_report_text(self, report_data: ReportData) -> str:
        """导出文本格式报告"""
        lines = []
        lines.append("=" * 60)
        lines.append("  智能临期食品管家 - 消费分析报告")
        lines.append("=" * 60)
        lines.append("")
        
        lines.append(f"【统计周期】 {report_data.period_start} 至 {report_data.period_end}")
        lines.append("")
        
        lines.append("-" * 60)
        lines.append("一、库存概览")
        lines.append("-" * 60)
        lines.append(f"  总食品数量: {report_data.total_items} 件")
        lines.append(f"  当前库存: {report_data.active_items} 件")
        lines.append(f"  已过期: {report_data.expired_items} 件")
        lines.append(f"  已食用: {report_data.consumed_items} 件")
        lines.append(f"  已丢弃: {report_data.discarded_items} 件")
        lines.append("")
        
        lines.append("-" * 60)
        lines.append("二、类别分布")
        lines.append("-" * 60)
        for category, count in report_data.category_distribution.items():
            lines.append(f"  {category}: {count} 件")
        lines.append("")
        
        lines.append("-" * 60)
        lines.append("三、保质期时间分布")
        lines.append("-" * 60)
        for item in report_data.expiration_timeline:
            if item['count'] > 0:
                lines.append(f"  {item['label']}: {item['count']} 件")
        lines.append("")
        
        lines.append("-" * 60)
        lines.append("四、浪费统计")
        lines.append("-" * 60)
        waste = report_data.waste_statistics
        lines.append(f"  期间购入: {waste['total_count']} 件，价值 ¥{waste['total_value']}")
        lines.append(f"  浪费数量: {waste['wasted_count']} 件 ({waste['wasted_percentage']}%)")
        lines.append(f"  浪费价值: ¥{waste['wasted_value']} ({waste['value_wasted_percentage']}%)")
        lines.append("")
        
        lines.append("-" * 60)
        lines.append("五、消费分析")
        lines.append("-" * 60)
        spending = report_data.spending_summary
        lines.append(f"  期间总支出: ¥{spending['total_spending']}")
        lines.append(f"  购买商品数: {spending['item_count']} 件")
        lines.append(f"  平均单价: ¥{spending['avg_price']}")
        lines.append(f"  本周支出: ¥{spending['weekly_spending']}")
        lines.append("")
        
        lines.append("-" * 60)
        lines.append("六、建议")
        lines.append("-" * 60)
        for i, rec in enumerate(report_data.recommendations, 1):
            lines.append(f"  {i}. {rec}")
        lines.append("")
        
        lines.append("=" * 60)
        lines.append(f"报告生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append("=" * 60)
        
        return "\n".join(lines)


report_generator = ReportGenerator()
