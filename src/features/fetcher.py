"""
数据获取模块（Phase 2）
封装 Tushare Pro 接口，支持本地缓存、增量更新
"""
import tushare as ts
import pandas as pd
from pathlib import Path
from typing import Optional, List
from datetime import datetime, timedelta
from config.settings import (
    TUSHARE_TOKEN,
    RAW_DATA_DIR,
    FEATURES_DIR,
    FeatureConfig
)


class DataFetcher:
    """
    Tushare 数据获取与缓存管理类
    """
    
    def __init__(self, token: Optional[str] = None):
        """
        初始化数据获取器
        
        Args:
            token: Tushare API Token，默认从配置读取
        """
        self.token = token or TUSHARE_TOKEN
        ts.set_token(self.token)
        self.pro = ts.pro_api()
        
        # 确保目录存在
        RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)
        FEATURES_DIR.mkdir(parents=True, exist_ok=True)
    
    def get_filtered_stock_list(self, use_cache: bool = True) -> pd.DataFrame:
        """
        获取全A股列表并过滤：
        1. 排除创业板 (300...)
        2. 排除科创板 (688...)
        3. 排除ST/*ST股
        4. 排除北交所 (8...)
        5. 排除退市整理期
        
        Args:
            use_cache: 是否使用缓存
            
        Returns:
            过滤后的股票列表 DataFrame
        """
        cache_file = RAW_DATA_DIR / "stock_basic.parquet"
        
        # 检查缓存
        if use_cache and cache_file.exists():
            df = pd.read_parquet(cache_file)
            print(f"从缓存加载股票列表: {len(df)} 只")
            return df
        
        # 从 Tushare 获取
        df = self.pro.stock_basic(
            exchange='', 
            list_status='L',
            fields='ts_code,symbol,name,area,industry,list_date,market'
        )
        
        # 1 & 2. 排除板块
        df = df[~df['ts_code'].str.startswith('300')]  # 创业板
        df = df[~df['ts_code'].str.startswith('688')]  # 科创板
        df = df[~df['ts_code'].str.startswith('8')]    # 北交所
        
        # 3. 排除ST股
        df = df[~df['name'].str.contains('ST|退')]
        
        # 缓存
        if use_cache:
            df.to_parquet(cache_file, index=False)
            print(f"股票列表已缓存: {len(df)} 只")
        
        return df
    
    def get_index_data(self, 
                      index_code: str, 
                      start_date: str, 
                      end_date: str,
                      use_cache: bool = True) -> pd.DataFrame:
        """
        获取指数日线数据
        
        Args:
            index_code: 指数代码（如 000001.SH）
            start_date: 开始日期（YYYYMMDD）
            end_date: 结束日期（YYYYMMDD）
            use_cache: 是否使用缓存
            
        Returns:
            指数日线数据 DataFrame
        """
        cache_file = RAW_DATA_DIR / f"index_{index_code}.parquet"
        
        # 检查缓存
        if use_cache and cache_file.exists():
            df = pd.read_parquet(cache_file)
            df = df[(df['trade_date'] >= start_date) & (df['trade_date'] <= end_date)]
            print(f"从缓存加载指数数据 {index_code}: {len(df)} 条")
            return df
        
        # 从 Tushare 获取
        df = self.pro.index_daily(
            ts_code=index_code, 
            start_date=start_date, 
            end_date=end_date
        )
        df = df.sort_values('trade_date').reset_index(drop=True)
        
        # 缓存
        if use_cache:
            df_full = self.pro.index_daily(ts_code=index_code)
            df_full = df_full.sort_values('trade_date').reset_index(drop=True)
            df_full.to_parquet(cache_file, index=False)
            print(f"指数数据已缓存: {len(df_full)} 条")
        
        return df
    
    def get_stock_daily_data(self, 
                           ts_code: str, 
                           start_date: str, 
                           end_date: str,
                           use_cache: bool = True) -> pd.DataFrame:
        """
        获取个股日线数据
        
        Args:
            ts_code: 股票代码（如 600519.SH）
            start_date: 开始日期（YYYYMMDD）
            end_date: 结束日期（YYYYMMDD）
            use_cache: 是否使用缓存
            
        Returns:
            个股日线数据 DataFrame
        """
        cache_file = RAW_DATA_DIR / f"daily_{ts_code}.parquet"
        
        # 检查缓存
        if use_cache and cache_file.exists():
            df = pd.read_parquet(cache_file)
            df = df[(df['trade_date'] >= start_date) & (df['trade_date'] <= end_date)]
            return df
        
        # 从 Tushare 获取
        df = self.pro.daily(
            ts_code=ts_code, 
            start_date=start_date, 
            end_date=end_date
        )
        
        if df is not None and len(df) > 0:
            df = df.sort_values('trade_date').reset_index(drop=True)
            
            # 缓存（仅缓存最近的数据）
            if use_cache:
                df.to_parquet(cache_file, index=False)
        
        return df if df is not None else pd.DataFrame()
    
    def get_stock_basic_info(self, 
                            ts_code: str,
                            use_cache: bool = True) -> pd.Series:
        """
        获取个股基本信息
        
        Args:
            ts_code: 股票代码
            use_cache: 是否使用缓存
            
        Returns:
            个股基本信息 Series
        """
        stock_list = self.get_filtered_stock_list(use_cache=use_cache)
        stock_info = stock_list[stock_list['ts_code'] == ts_code]
        
        if len(stock_info) > 0:
            return stock_info.iloc[0]
        else:
            return pd.Series()
    
    def get_all_stocks_daily(self, 
                            stock_list: List[str],
                            start_date: str, 
                            end_date: str,
                            use_cache: bool = True) -> pd.DataFrame:
        """
        批量获取多只股票的日线数据
        
        Args:
            stock_list: 股票代码列表
            start_date: 开始日期
            end_date: 结束日期
            use_cache: 是否使用缓存
            
        Returns:
            所有股票的日线数据 DataFrame
        """
        cache_file = RAW_DATA_DIR / "daily_all.parquet"
        
        # 检查缓存
        if use_cache and cache_file.exists():
            df = pd.read_parquet(cache_file)
            df = df[(df['trade_date'] >= start_date) & (df['trade_date'] <= end_date)]
            df = df[df['ts_code'].isin(stock_list)]
            return df
        
        # 批量获取
        all_data = []
        for ts_code in stock_list:
            df = self.get_stock_daily_data(ts_code, start_date, end_date, use_cache)
            if len(df) > 0:
                all_data.append(df)
        
        if all_data:
            result = pd.concat(all_data, ignore_index=True)
            
            # 缓存
            if use_cache:
                result.to_parquet(cache_file, index=False)
            
            return result
        else:
            return pd.DataFrame()
    
    def get_daily_basic(self,
                       ts_code: str,
                       start_date: str,
                       end_date: str,
                       use_cache: bool = True) -> pd.DataFrame:
        """
        获取个股每日指标（市值、换手率等）
        
        Args:
            ts_code: 股票代码
            start_date: 开始日期
            end_date: 结束日期
            use_cache: 是否使用缓存
            
        Returns:
            每日指标 DataFrame
        """
        cache_file = RAW_DATA_DIR / f"daily_basic_{ts_code}.parquet"
        
        # 检查缓存
        if use_cache and cache_file.exists():
            df = pd.read_parquet(cache_file)
            df = df[(df['trade_date'] >= start_date) & (df['trade_date'] <= end_date)]
            return df
        
        # 从 Tushare 获取
        df = self.pro.daily_basic(
            ts_code=ts_code,
            start_date=start_date,
            end_date=end_date,
            fields='ts_code,trade_date,turnover_rate,volume_ratio,pe,pb,total_mv,circ_mv'
        )
        
        if df is not None and len(df) > 0:
            df = df.sort_values('trade_date').reset_index(drop=True)
            
            # 缓存
            if use_cache:
                df.to_parquet(cache_file, index=False)
        
        return df if df is not None else pd.DataFrame()
    
    def clear_cache(self, pattern: str = "*"):
        """
        清除缓存文件
        
        Args:
            pattern: 文件匹配模式
        """
        import shutil
        cache_files = list(RAW_DATA_DIR.glob(f"{pattern}.parquet"))
        for f in cache_files:
            f.unlink()
            print(f"已删除缓存: {f.name}")
        
        print(f"共删除 {len(cache_files)} 个缓存文件")
