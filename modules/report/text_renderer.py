#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
文本报告渲染器模块
遵循单一职责原则：仅负责文本报告生成
"""

from datetime import date, datetime
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from enum import Enum
import logging
import io

from modules.report.config import report_config, ReportModuleConfig


logger = logging.getLogger(__name__)


class ReportSection(Enum):
    """报告章节枚举"""
    TITLE = 'title'
    INVENTORY = 'inventory'
    CATEGORY = 'category'
    EXPIRATION = 'expiration'
    WASTE = 'waste'
    SPENDING = 'spending'
    RECOMMENDATIONS = 'recommendations'
    FOOTER = 'footer'


@dataclass
class TextRenderResult:
    """文本渲染结果"""
    success: bool
    content: Optional[str] = None
    error_message: Optional[str] = None
    encoding: str = 'utf-8'


class ReportTextError(Exception):
    """报告文本错误"""
    
    def __init__(self, message: str, section: Optional[str] = None):
        super().__init__(message)
        self.message = message
        self.section = section
    
    def __str__(self):
        if self.section:
            return f"{self.message} (章节: {self.section})"
        return self.message


class TextRenderer:
    """
    文本报告渲染器
    单一职责：仅负责文本报告的格式化和生成
    
    设计原则：
    1. 分离文本生成逻辑，便于单元测试
    2. 使用配置模块中的常量，避免硬编码
    3. 提供灵活的输出格式（字符串、文件、StringIO）
    4. 完善的异常处理
    """
    
    def __init__(self, config: Optional[ReportModuleConfig] = None):
        """
        初始化文本渲染器
        
        Args:
            config: 配置实例，可选，默认为全局配置
        """
        self._config = config or report_config
        self._report_config = self._config.report
        self._font_config = self._config.fonts
    
    def render_report(
        self,
        report_data: 'ReportData',
        encoding: str = 'utf-8',
    ) -> TextRenderResult:
        """
        渲染完整报告
        
        Args:
            report_data: 报告数据对象
            encoding: 输出编码
        
        Returns:
            TextRenderResult: 渲染结果
        """
        try:
            logger.debug("开始渲染文本报告")
            
            lines = []
            
            lines.extend(self._render_title_section())
            lines.append("")
            
            lines.extend(self._render_period_section(report_data))
            lines.append("")
            
            lines.extend(self._render_inventory_section(report_data))
            lines.append("")
            
            lines.extend(self._render_category_section(report_data))
            lines.append("")
            
            lines.extend(self._render_expiration_section(report_data))
            lines.append("")
            
            lines.extend(self._render_waste_section(report_data))
            lines.append("")
            
            lines.extend(self._render_spending_section(report_data))
            lines.append("")
            
            lines.extend(self._render_recommendations_section(report_data))
            lines.append("")
            
            lines.extend(self._render_footer_section())
            
            content = "\n".join(lines)
            
            logger.info(f"文本报告渲染成功，共 {len(content)} 字符")
            
            return TextRenderResult(
                success=True,
                content=content,
                encoding=encoding,
            )
            
        except ReportTextError as e:
            logger.error(f"报告文本渲染错误: {e}")
            return TextRenderResult(
                success=False,
                error_message=str(e),
            )
        except Exception as e:
            error_msg = f"渲染文本报告时发生意外错误: {str(e)}"
            logger.error(error_msg, exc_info=True)
            return TextRenderResult(
                success=False,
                error_message=error_msg,
            )
    
    def _render_title_section(self) -> List[str]:
        """
        渲染标题章节
        
        Returns:
            List[str]: 标题行列表
        
        Raises:
            ReportTextError: 当渲染失败时
        """
        try:
            lines = []
            lines.append(self._report_config.title_separator)
            lines.append(f"  {self._report_config.report_title}")
            lines.append(self._report_config.title_separator)
            return lines
        except Exception as e:
            raise ReportTextError(f"渲染标题章节失败: {e}", 'title') from e
    
    def _render_period_section(self, report_data) -> List[str]:
        """
        渲染统计周期章节
        
        Args:
            report_data: 报告数据
        
        Returns:
            List[str]: 周期行列表
        
        Raises:
            ReportTextError: 当渲染失败时
        """
        try:
            period_start = getattr(report_data, 'period_start', date.today())
            period_end = getattr(report_data, 'period_end', date.today())
            
            period_label = self._report_config.period_label
            
            return [
                f"【{period_label}】 {period_start} 至 {period_end}",
            ]
        except Exception as e:
            raise ReportTextError(f"渲染周期章节失败: {e}", 'period') from e
    
    def _render_inventory_section(self, report_data) -> List[str]:
        """
        渲染库存概览章节
        
        Args:
            report_data: 报告数据
        
        Returns:
            List[str]: 库存行列表
        
        Raises:
            ReportTextError: 当渲染失败时
        """
        try:
            section_name = self._report_config.sections.get('inventory', '一、库存概览')
            labels = self._report_config.inventory_labels
            indent = self._report_config.indent
            
            lines = []
            lines.append(self._report_config.section_separator)
            lines.append(section_name)
            lines.append(self._report_config.section_separator)
            
            fields = [
                ('total', 'total_items', '件'),
                ('active', 'active_items', '件'),
                ('expired', 'expired_items', '件'),
                ('consumed', 'consumed_items', '件'),
                ('discarded', 'discarded_items', '件'),
            ]
            
            for label_key, data_key, unit in fields:
                label = labels.get(label_key, data_key)
                value = getattr(report_data, data_key, 0)
                lines.append(f"{indent}{label}: {value} {unit}")
            
            return lines
        except Exception as e:
            raise ReportTextError(f"渲染库存章节失败: {e}", 'inventory') from e
    
    def _render_category_section(self, report_data) -> List[str]:
        """
        渲染类别分布章节
        
        Args:
            report_data: 报告数据
        
        Returns:
            List[str]: 类别行列表
        
        Raises:
            ReportTextError: 当渲染失败时
        """
        try:
            section_name = self._report_config.sections.get('category', '二、类别分布')
            indent = self._report_config.indent
            
            lines = []
            lines.append(self._report_config.section_separator)
            lines.append(section_name)
            lines.append(self._report_config.section_separator)
            
            category_distribution = getattr(report_data, 'category_distribution', {})
            
            if category_distribution:
                for category, count in category_distribution.items():
                    lines.append(f"{indent}{category}: {count} 件")
            else:
                lines.append(f"{indent}暂无类别数据")
            
            return lines
        except Exception as e:
            raise ReportTextError(f"渲染类别章节失败: {e}", 'category') from e
    
    def _render_expiration_section(self, report_data) -> List[str]:
        """
        渲染保质期时间分布章节
        
        Args:
            report_data: 报告数据
        
        Returns:
            List[str]: 保质期行列表
        
        Raises:
            ReportTextError: 当渲染失败时
        """
        try:
            section_name = self._report_config.sections.get('expiration', '三、保质期时间分布')
            indent = self._report_config.indent
            
            lines = []
            lines.append(self._report_config.section_separator)
            lines.append(section_name)
            lines.append(self._report_config.section_separator)
            
            expiration_timeline = getattr(report_data, 'expiration_timeline', [])
            
            has_data = False
            for item in expiration_timeline:
                count = item.get('count', 0)
                if count > 0:
                    label = item.get('label', '未知')
                    lines.append(f"{indent}{label}: {count} 件")
                    has_data = True
            
            if not has_data:
                lines.append(f"{indent}暂无保质期数据")
            
            return lines
        except Exception as e:
            raise ReportTextError(f"渲染保质期章节失败: {e}", 'expiration') from e
    
    def _render_waste_section(self, report_data) -> List[str]:
        """
        渲染浪费统计章节
        
        Args:
            report_data: 报告数据
        
        Returns:
            List[str]: 浪费统计行列表
        
        Raises:
            ReportTextError: 当渲染失败时
        """
        try:
            section_name = self._report_config.sections.get('waste', '四、浪费统计')
            labels = self._report_config.waste_labels
            indent = self._report_config.indent
            
            lines = []
            lines.append(self._report_config.section_separator)
            lines.append(section_name)
            lines.append(self._report_config.section_separator)
            
            waste_stats = getattr(report_data, 'waste_statistics', {})
            
            if not waste_stats:
                lines.append(f"{indent}暂无浪费统计数据")
                return lines
            
            total_count = waste_stats.get('total_count', 0)
            total_value = waste_stats.get('total_value', 0)
            wasted_count = waste_stats.get('wasted_count', 0)
            wasted_value = waste_stats.get('wasted_value', 0)
            wasted_percentage = waste_stats.get('wasted_percentage', 0)
            value_wasted_percentage = waste_stats.get('value_wasted_percentage', 0)
            
            total_label = labels.get('total', '期间购入')
            lines.append(
                f"{indent}{total_label}: {total_count} 件，价值 ¥{total_value}"
            )
            
            count_label = labels.get('wasted_count', '浪费数量')
            lines.append(
                f"{indent}{count_label}: {wasted_count} 件 ({wasted_percentage}%)"
            )
            
            value_label = labels.get('wasted_value', '浪费价值')
            lines.append(
                f"{indent}{value_label}: ¥{wasted_value} ({value_wasted_percentage}%)"
            )
            
            return lines
        except Exception as e:
            raise ReportTextError(f"渲染浪费章节失败: {e}", 'waste') from e
    
    def _render_spending_section(self, report_data) -> List[str]:
        """
        渲染消费分析章节
        
        Args:
            report_data: 报告数据
        
        Returns:
            List[str]: 消费分析行列表
        
        Raises:
            ReportTextError: 当渲染失败时
        """
        try:
            section_name = self._report_config.sections.get('spending', '五、消费分析')
            labels = self._report_config.spending_labels
            indent = self._report_config.indent
            
            lines = []
            lines.append(self._report_config.section_separator)
            lines.append(section_name)
            lines.append(self._report_config.section_separator)
            
            spending_summary = getattr(report_data, 'spending_summary', {})
            
            if not spending_summary:
                lines.append(f"{indent}暂无消费统计数据")
                return lines
            
            total_spending = spending_summary.get('total_spending', 0)
            item_count = spending_summary.get('item_count', 0)
            avg_price = spending_summary.get('avg_price', 0)
            weekly_spending = spending_summary.get('weekly_spending', 0)
            
            total_label = labels.get('total', '期间总支出')
            lines.append(f"{indent}{total_label}: ¥{total_spending}")
            
            count_label = labels.get('count', '购买商品数')
            lines.append(f"{indent}{count_label}: {item_count} 件")
            
            avg_label = labels.get('avg_price', '平均单价')
            lines.append(f"{indent}{avg_label}: ¥{avg_price}")
            
            weekly_label = labels.get('weekly', '本周支出')
            lines.append(f"{indent}{weekly_label}: ¥{weekly_spending}")
            
            category_spending = spending_summary.get('category_spending', {})
            if category_spending:
                lines.append(f"{indent}类别支出分布:")
                for category, amount in category_spending.items():
                    lines.append(f"{indent}{indent}- {category}: ¥{amount}")
            
            return lines
        except Exception as e:
            raise ReportTextError(f"渲染消费章节失败: {e}", 'spending') from e
    
    def _render_recommendations_section(self, report_data) -> List[str]:
        """
        渲染建议章节
        
        Args:
            report_data: 报告数据
        
        Returns:
            List[str]: 建议行列表
        
        Raises:
            ReportTextError: 当渲染失败时
        """
        try:
            section_name = self._report_config.sections.get('recommendations', '六、建议')
            indent = self._report_config.indent
            
            lines = []
            lines.append(self._report_config.section_separator)
            lines.append(section_name)
            lines.append(self._report_config.section_separator)
            
            recommendations = getattr(report_data, 'recommendations', [])
            
            if recommendations:
                for i, rec in enumerate(recommendations, 1):
                    lines.append(f"{indent}{i}. {rec}")
            else:
                lines.append(f"{indent}暂无建议")
            
            return lines
        except Exception as e:
            raise ReportTextError(f"渲染建议章节失败: {e}", 'recommendations') from e
    
    def _render_footer_section(self) -> List[str]:
        """
        渲染页脚章节
        
        Returns:
            List[str]: 页脚行列表
        
        Raises:
            ReportTextError: 当渲染失败时
        """
        try:
            lines = []
            lines.append(self._report_config.title_separator)
            
            generated_at_label = self._report_config.generated_at_label
            time_format = self._report_config.time_format
            now = datetime.now().strftime(time_format)
            
            lines.append(f"{generated_at_label}: {now}")
            lines.append(self._report_config.title_separator)
            
            return lines
        except Exception as e:
            raise ReportTextError(f"渲染页脚章节失败: {e}", 'footer') from e
    
    def render_to_stringio(
        self,
        report_data,
        encoding: str = 'utf-8',
    ) -> io.StringIO:
        """
        渲染到StringIO对象
        
        Args:
            report_data: 报告数据
            encoding: 编码（StringIO不使用，但为了接口一致性保留）
        
        Returns:
            io.StringIO: StringIO对象
        
        Raises:
            ReportTextError: 当渲染失败时
        """
        result = self.render_report(report_data, encoding)
        
        if not result.success:
            raise ReportTextError(result.error_message or "渲染失败")
        
        stringio = io.StringIO(result.content)
        stringio.seek(0)
        return stringio
    
    def write_to_file(
        self,
        report_data,
        file_path: str,
        encoding: str = 'utf-8',
    ) -> bool:
        """
        写入文件
        
        Args:
            report_data: 报告数据
            file_path: 文件路径
            encoding: 编码
        
        Returns:
            bool: True表示成功
        
        Raises:
            ReportTextError: 当渲染或写入失败时
        """
        result = self.render_report(report_data, encoding)
        
        if not result.success:
            raise ReportTextError(result.error_message or "渲染失败")
        
        try:
            with open(file_path, 'w', encoding=encoding) as f:
                f.write(result.content)
            
            logger.info(f"报告已写入文件: {file_path}")
            return True
            
        except IOError as e:
            error_msg = f"写入文件失败: {e}"
            logger.error(error_msg, exc_info=True)
            raise ReportTextError(error_msg, 'file_write') from e
        except Exception as e:
            error_msg = f"写入文件时发生意外错误: {e}"
            logger.error(error_msg, exc_info=True)
            raise ReportTextError(error_msg, 'file_write') from e
    
    def render_section(
        self,
        section: ReportSection,
        report_data,
    ) -> List[str]:
        """
        渲染单个章节
        
        Args:
            section: 章节类型
            report_data: 报告数据
        
        Returns:
            List[str]: 章节行列表
        
        Raises:
            ReportTextError: 当渲染失败时
        """
        renderers = {
            ReportSection.TITLE: self._render_title_section,
            ReportSection.INVENTORY: lambda: self._render_inventory_section(report_data),
            ReportSection.CATEGORY: lambda: self._render_category_section(report_data),
            ReportSection.EXPIRATION: lambda: self._render_expiration_section(report_data),
            ReportSection.WASTE: lambda: self._render_waste_section(report_data),
            ReportSection.SPENDING: lambda: self._render_spending_section(report_data),
            ReportSection.RECOMMENDATIONS: lambda: self._render_recommendations_section(report_data),
            ReportSection.FOOTER: self._render_footer_section,
        }
        
        renderer = renderers.get(section)
        if renderer is None:
            raise ReportTextError(f"未知的章节类型: {section}", 'unknown_section')
        
        return renderer()


text_renderer = TextRenderer()
