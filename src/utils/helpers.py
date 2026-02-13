"""
辅助工具模块
提供常用的辅助函数
"""
import pandas as pd
from datetime import datetime, timedelta
from typing import List, Optional


def date_str_to_datetime(date_str: str) -> datetime:
    """
    将日期字符串转换为 datetime 对象
    
    Args:
        date_str: 日期字符串（YYYYMMDD 或 YYYY-MM-DD）
        
    Returns:
        datetime 对象
    """
    if '-' in date_str:
        return datetime.strptime(date_str, '%Y-%m-%d')
    else:
        return datetime.strptime(date_str, '%Y%m%d')


def datetime_to_date_str(dt: datetime, format_type: str = 'standard') -> str:
    """
    将 datetime 对象转换为日期字符串
    
    Args:
        dt: datetime 对象
        format_type: 格式类型（'standard' 或 'compact'）
        
    Returns:
        日期字符串
    """
    if format_type == 'compact':
        return dt.strftime('%Y%m%d')
    else:
        return dt.strftime('%Y-%m-%d')


def get_trading_days_between(start_date: str, end_date: str) -> int:
    """
    估算两个日期之间的交易日数量（粗略估算，排除周末）
    
    Args:
        start_date: 开始日期（YYYYMMDD 或 YYYY-MM-DD）
        end_date: 结束日期（YYYYMMDD 或 YYYY-MM-DD）
        
    Returns:
        交易日数量
    """
    start = date_str_to_datetime(start_date)
    end = date_str_to_datetime(end_date)
    
    delta = end - start
    days = delta.days
    
    # 排除周末（粗略估算：交易日约占总天数的 5/7）
    trading_days = int(days * 5 / 7)
    
    return max(0, trading_days)


def format_number(num: float, precision: int = 2) -> str:
    """
    格式化数字，添加千位分隔符
    
    Args:
        num: 数字
        precision: 小数位数
        
    Returns:
        格式化后的字符串
    """
    return f"{num:,.{precision}f}"


def format_percentage(num: float, precision: int = 2) -> str:
    """
    格式化百分比
    
    Args:
        num: 小数形式的百分比（如 0.15 表示 15%）
        precision: 小数位数
        
    Returns:
        格式化后的字符串
    """
    return f"{num * 100:.{precision}f}%"


def validate_ts_code(ts_code: str) -> bool:
    """
    验证股票代码格式
    
    Args:
        ts_code: 股票代码（如 600519.SH）
        
    Returns:
        是否有效
    """
    if not ts_code:
        return False
    
    # 检查格式：6位数字 + . + 交易所代码
    parts = ts_code.split('.')
    if len(parts) != 2:
        return False
    
    code, exchange = parts
    
    # 检查代码部分
    if not code.isdigit() or len(code) != 6:
        return False
    
    # 检查交易所代码
    if exchange not in ['SH', 'SZ']:
        return False
    
    return True


def ensure_dataframe_columns(df: pd.DataFrame, required_columns: List[str]) -> pd.DataFrame:
    """
    确保 DataFrame 包含所需列，缺失则填充 None
    
    Args:
        df: DataFrame
        required_columns: 必需列名列表
        
    Returns:
        填充后的 DataFrame
    """
    for col in required_columns:
        if col not in df.columns:
            df[col] = None
    return df


def split_list(lst: List, chunk_size: int) -> List[List]:
    """
    将列表分割成多个块
    
    Args:
        lst: 原始列表
        chunk_size: 每块大小
        
    Returns:
        分割后的列表
    """
    return [lst[i:i + chunk_size] for i in range(0, len(lst), chunk_size)]


def safe_divide(numerator: float, denominator: float, default: float = 0.0) -> float:
    """
    安全除法，避免除零错误
    
    Args:
        numerator: 分子
        denominator: 分母
        default: 默认值（当分母为0时）
        
    Returns:
        除法结果
    """
    if denominator == 0:
        return default
    return numerator / denominator


def clamp(value: float, min_val: float, max_val: float) -> float:
    """
    将数值限制在指定范围内
    
    Args:
        value: 原始值
        min_val: 最小值
        max_val: 最大值
        
    Returns:
        限制后的值
    """
    return max(min_val, min(value, max_val))
