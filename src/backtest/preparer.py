"""
回测数据准备模块（Phase 4）
准备回测所需的历史数据，预计算波浪阶段和个股特征
"""
import pandas as pd
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from tqdm import tqdm

from src.wave.detector import WaveDetector
from src.features.fetcher import DataFetcher
from src.features.calculator import FeatureCalculator
from config.settings import (
    DEFAULT_INDEX_CODE,
    BacktestConfig,
    FeatureConfig
)


class BacktestDataPreparer:
    """
    回测数据准备类
    准备回测所需的所有历史数据
    """
    
    def __init__(self, token: Optional[str] = None):
        """
        初始化数据准备器
        
        Args:
            token: Tushare API Token
        """
        self.fetcher = DataFetcher(token)
        self.detector = WaveDetector()
        self.calculator = FeatureCalculator()
    
    def prepare_index_data(self, 
                          start_date: str, 
                          end_date: str) -> pd.DataFrame:
        """
        准备指数数据
        
        Args:
            start_date: 开始日期
            end_date: 结束日期
            
        Returns:
            指数数据 DataFrame
        """
        print(f"准备指数数据: {DEFAULT_INDEX_CODE}")
        df_index = self.fetcher.get_index_data(DEFAULT_INDEX_CODE, start_date, end_date, use_cache=False)
        print(f"获取指数数据: {len(df_index)} 条")
        return df_index
    
    def prepare_market_stages(self, df_index: pd.DataFrame) -> pd.DataFrame:
        """
        预计算每个交易日的市场波浪阶段
        
        Args:
            df_index: 指数数据
            
        Returns:
            市场阶段 DataFrame
        """
        print("预计算市场波浪阶段...")
        
        stages = []
        # 窗口滚动计算（每个交易日基于前N天数据识别阶段）
        window = 200  # 使用前200天数据识别
        
        for i in tqdm(range(window, len(df_index)), desc="计算市场阶段"):
            df_window = df_index.iloc[:i+1].copy()
            result = self.detector.detect_market_stage(df_window)
            
            stages.append({
                'trade_date': df_index.iloc[i]['trade_date'],
                'stage': result['stage'],
                'desc': result['desc'],
                'confidence': result['confidence'],
                'is_bullish': result['is_bullish']
            })
        
        df_stages = pd.DataFrame(stages)
        print(f"计算完成: {len(df_stages)} 个交易日")
        
        return df_stages
    
    def prepare_stock_list(self) -> pd.DataFrame:
        """
        准备股票列表
        
        Returns:
            股票列表 DataFrame
        """
        print("准备股票列表...")
        stock_list = self.fetcher.get_filtered_stock_list(use_cache=True)
        print(f"获取股票列表: {len(stock_list)} 只")
        return stock_list
    
    def prepare_stock_daily_data(self,
                                 ts_code: str,
                                 start_date: str,
                                 end_date: str) -> Optional[pd.DataFrame]:
        """
        准备单只股票的日线数据
        
        Args:
            ts_code: 股票代码
            start_date: 开始日期
            end_date: 结束日期
            
        Returns:
            日线数据 DataFrame
        """
        try:
            df_daily = self.fetcher.get_stock_daily_data(ts_code, start_date, end_date, use_cache=False)
            if len(df_daily) > 0:
                df_basic = self.fetcher.get_daily_basic(ts_code, start_date, end_date, use_cache=False)
                if len(df_basic) > 0:
                    # 合并数据
                    df = pd.merge(df_daily, df_basic, on=['ts_code', 'trade_date'], how='inner')
                    return df
            return None
        except Exception as e:
            print(f"获取 {ts_code} 数据失败: {str(e)}")
            return None
    
    def prepare_all_stocks_data(self,
                                stock_list: List[str],
                                start_date: str,
                                end_date: str,
                                max_stocks: int = None) -> Dict[str, pd.DataFrame]:
        """
        准备所有股票的历史数据
        
        Args:
            stock_list: 股票代码列表
            start_date: 开始日期
            end_date: 结束日期
            max_stocks: 最多处理股票数
            
        Returns:
            {ts_code: DataFrame} 字典
        """
        if max_stocks:
            stock_list = stock_list[:max_stocks]
        
        print(f"准备 {len(stock_list)} 只股票的历史数据...")
        
        stock_data = {}
        for ts_code in tqdm(stock_list, desc="下载股票数据"):
            df = self.prepare_stock_daily_data(ts_code, start_date, end_date)
            if df is not None and len(df) > FeatureConfig.MA_WINDOW:
                stock_data[ts_code] = df
        
        print(f"成功获取 {len(stock_data)} 只股票的数据")
        return stock_data
    
    def prepare_backtest_data(self,
                              start_date: str = None,
                              end_date: str = None,
                              max_stocks: int = None) -> Dict:
        """
        准备完整的回测数据
        
        Args:
            start_date: 开始日期（默认使用配置）
            end_date: 结束日期（默认使用配置）
            max_stocks: 最多处理股票数
            
        Returns:
            {
                'index_data': DataFrame,      # 指数数据
                'market_stages': DataFrame,  # 市场阶段
                'stock_list': DataFrame,     # 股票列表
                'stock_data': Dict           # 个股数据
            }
        """
        if start_date is None:
            start_date = BacktestConfig.START_DATE.replace('-', '')
        if end_date is None:
            end_date = BacktestConfig.END_DATE.replace('-', '')
        
        print("=" * 80)
        print("回测数据准备")
        print("=" * 80)
        print(f"时间范围: {start_date} - {end_date}")
        
        # 1. 准备指数数据
        df_index = self.prepare_index_data(start_date, end_date)
        
        # 2. 预计算市场阶段
        df_stages = self.prepare_market_stages(df_index)
        
        # 3. 准备股票列表
        stock_list_df = self.prepare_stock_list()
        stock_codes = stock_list_df['ts_code'].tolist()
        
        # 4. 准备个股数据
        stock_data_dict = self.prepare_all_stocks_data(
            stock_codes, start_date, end_date, max_stocks
        )
        
        # 5. 保存数据
        backtest_data = {
            'index_data': df_index,
            'market_stages': df_stages,
            'stock_list': stock_list_df,
            'stock_data': stock_data_dict,
            'start_date': start_date,
            'end_date': end_date
        }
        
        print("=" * 80)
        print("回测数据准备完成")
        print("=" * 80)
        
        return backtest_data
    
    def save_backtest_data(self, backtest_data: Dict, filename: str = None):
        """
        保存回测数据（用于缓存）
        
        Args:
            backtest_data: 回测数据字典
            filename: 保存文件名
        """
        import pickle
        from pathlib import Path
        
        if filename is None:
            filename = f"backtest_data_{backtest_data['start_date']}_{backtest_data['end_date']}.pkl"
        
        filepath = Path(__file__).parent.parent.parent / 'data' / 'results' / filename
        filepath.parent.mkdir(parents=True, exist_ok=True)
        
        with open(filepath, 'wb') as f:
            pickle.dump(backtest_data, f)
        
        print(f"回测数据已保存: {filepath}")
    
    def load_backtest_data(self, filename: str) -> Optional[Dict]:
        """
        加载回测数据
        
        Args:
            filename: 文件名
            
        Returns:
            回测数据字典
        """
        import pickle
        from pathlib import Path
        
        filepath = Path(__file__).parent.parent.parent / 'data' / 'results' / filename
        
        if not filepath.exists():
            print(f"回测数据文件不存在: {filepath}")
            return None
        
        with open(filepath, 'rb') as f:
            backtest_data = pickle.load(f)
        
        print(f"回测数据已加载: {filepath}")
        return backtest_data
