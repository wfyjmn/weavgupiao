"""
特征管道模块（Phase 2）
整合数据获取、波浪识别、特征计算，形成完整的特征生成流程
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
    FEATURES_DIR,
    RESULTS_DIR,
    FeatureConfig
)


class FeaturePipeline:
    """
    特征生成管道
    整合数据获取、波浪识别、特征计算
    """
    
    def __init__(self, token: Optional[str] = None):
        """
        初始化特征管道
        
        Args:
            token: Tushare API Token
        """
        self.fetcher = DataFetcher(token)
        self.detector = WaveDetector()
        self.calculator = FeatureCalculator()
    
    def get_market_stage(self, 
                        index_code: str = DEFAULT_INDEX_CODE,
                        start_date: Optional[str] = None) -> Dict:
        """
        获取市场当前波浪阶段
        
        Args:
            index_code: 指数代码
            start_date: 数据起始日期
            
        Returns:
            市场阶段信息
        """
        # 默认获取近3年数据
        if start_date is None:
            end_date = datetime.now()
            start_date = (end_date - timedelta(days=3*365)).strftime('%Y%m%d')
        
        df_index = self.fetcher.get_index_data(index_code, start_date, start_date[:4] + '1231')
        market_info = self.detector.detect_market_stage(df_index)
        
        return market_info
    
    def compute_single_stock_features(self,
                                     ts_code: str,
                                     stock_info: pd.Series,
                                     df_index: pd.DataFrame,
                                     market_stage: int,
                                     start_date: str) -> Optional[Dict]:
        """
        计算单只股票的特征
        
        Args:
            ts_code: 股票代码
            stock_info: 股票基本信息
            df_index: 指数数据
            market_stage: 市场阶段
            start_date: 数据起始日期
            
        Returns:
            特征字典或None
        """
        try:
            # 获取个股日线数据
            df_stock = self.fetcher.get_stock_daily_data(ts_code, start_date, start_date[:4] + '1231')
            if len(df_stock) < FeatureConfig.MA_WINDOW:
                return None
            
            # 获取个股每日指标
            df_basic = self.fetcher.get_daily_basic(ts_code, start_date, start_date[:4] + '1231')
            if len(df_basic) < FeatureConfig.MA_WINDOW:
                return None
            
            # 计算特征
            features = self.calculator.calculate_all_features(
                df_stock, df_index, df_basic, market_stage, stock_info
            )
            
            return features
            
        except Exception as e:
            print(f"计算 {ts_code} 特征失败: {str(e)}")
            return None
    
    def compute_all_stocks_features(self,
                                    date_str: str = None,
                                    max_stocks: int = None) -> pd.DataFrame:
        """
        计算全市场股票特征
        
        Args:
            date_str: 指定日期（YYYYMMDD），默认为今天
            max_stocks: 最多处理股票数（用于测试）
            
        Returns:
            所有股票特征 DataFrame
        """
        if date_str is None:
            date_str = datetime.now().strftime('%Y%m%d')
        
        # 计算数据起始日期
        start_date = (datetime.strptime(date_str, '%Y%m%d') - 
                     timedelta(days=FeatureConfig.HISTORY_DAYS)).strftime('%Y%m%d')
        
        print(f"开始计算特征，日期: {date_str}")
        print(f"数据范围: {start_date} - {date_str}")
        
        # 1. 获取市场阶段
        print("正在识别市场波浪阶段...")
        market_info = self.get_market_stage(start_date=start_date)
        print(f"市场阶段: {market_info['stage']} - {market_info['desc']}")
        print(f"置信度: {market_info['confidence']:.2f}")
        
        # 2. 获取股票列表
        print("正在获取股票列表...")
        stock_list_df = self.fetcher.get_filtered_stock_list(use_cache=True)
        
        if max_stocks:
            stock_list_df = stock_list_df.head(max_stocks)
        
        print(f"待处理股票数量: {len(stock_list_df)}")
        
        # 3. 获取指数数据
        print("正在获取指数数据...")
        df_index = self.fetcher.get_index_data(DEFAULT_INDEX_CODE, start_date, date_str)
        
        # 4. 计算每只股票的特征
        all_features = []
        failed_count = 0
        
        for idx, row in tqdm(stock_list_df.iterrows(), total=len(stock_list_df), desc="计算特征"):
            ts_code = row['ts_code']
            features = self.compute_single_stock_features(
                ts_code, row, df_index, market_info['stage'], start_date
            )
            
            if features is not None:
                all_features.append(features)
            else:
                failed_count += 1
        
        # 5. 构建结果 DataFrame
        if all_features:
            features_df = pd.DataFrame(all_features)
            print(f"\n成功计算 {len(features_df)} 只股票的特征")
            print(f"失败 {failed_count} 只")
            
            # 按最终得分降序排列
            features_df = features_df.sort_values('final_score', ascending=False)
            
            return features_df
        else:
            print("没有成功计算任何股票的特征")
            return pd.DataFrame()
    
    def save_features(self, 
                     features_df: pd.DataFrame,
                     date_str: str = None) -> str:
        """
        保存特征数据
        
        Args:
            features_df: 特征数据 DataFrame
            date_str: 日期字符串
            
        Returns:
            保存路径
        """
        if date_str is None:
            date_str = datetime.now().strftime('%Y%m%d')
        
        filename = FEATURES_DIR / f"stock_features_{date_str}.parquet"
        features_df.to_parquet(filename, index=False)
        print(f"特征数据已保存: {filename}")
        
        return str(filename)
    
    def load_features(self, date_str: str) -> pd.DataFrame:
        """
        加载特征数据
        
        Args:
            date_str: 日期字符串
            
        Returns:
            特征数据 DataFrame
        """
        filename = FEATURES_DIR / f"stock_features_{date_str}.parquet"
        
        if filename.exists():
            features_df = pd.read_parquet(filename)
            print(f"已加载特征数据: {len(features_df)} 只股票")
            return features_df
        else:
            print(f"特征数据不存在: {filename}")
            return pd.DataFrame()
    
    def run_daily_update(self, max_stocks: int = None):
        """
        每日更新流程（完整执行）
        
        Args:
            max_stocks: 最多处理股票数（用于测试）
        """
        date_str = datetime.now().strftime('%Y%m%d')
        
        print("=" * 60)
        print(f"开始每日特征更新: {date_str}")
        print("=" * 60)
        
        # 计算特征
        features_df = self.compute_all_stocks_features(date_str=date_str, max_stocks=max_stocks)
        
        if len(features_df) > 0:
            # 保存特征
            self.save_features(features_df, date_str)
            
            # 显示统计信息
            print("\n特征统计:")
            print(features_df.describe())
            
            # 显示前10名
            print("\n最终得分前10名:")
            print(features_df[['ts_code', 'name', 'industry', 'final_score', 'quality_score', 'price_score']].head(10).to_string(index=False))
        else:
            print("没有生成任何特征数据")
        
        print("=" * 60)
        print("每日更新完成")
        print("=" * 60)
        
        return features_df
