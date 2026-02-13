"""
特征计算模块（Phase 2）
向量化计算个股技术特征：均线、换手率、相关性、活跃度、质量得分
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional
from config.settings import FeatureConfig


class FeatureCalculator:
    """
    个股特征计算类
    提供向量化技术指标计算功能
    """
    
    def __init__(self, config: Optional[FeatureConfig] = None):
        """
        初始化特征计算器
        
        Args:
            config: 特征配置，默认使用全局配置
        """
        self.config = config or FeatureConfig()
    
    def calculate_ma(self, df: pd.DataFrame, window: int = None) -> pd.Series:
        """
        计算移动平均线
        
        Args:
            df: 包含 close 列的 DataFrame
            window: 移动平均窗口
            
        Returns:
            MA序列
        """
        window = window or self.config.MA_WINDOW
        return df['close'].rolling(window=window).mean()
    
    def calculate_turnover_stats(self, 
                                df_basic: pd.DataFrame, 
                                window: int = None) -> Dict[str, float]:
        """
        计算换手率统计指标
        
        Args:
            df_basic: 包含 turnover_rate 列的 DataFrame
            window: 统计窗口
            
        Returns:
            {'mean': float, 'std': float, 'active_days': int}
        """
        window = window or self.config.TURNOVER_WINDOW
        
        turnover = df_basic['turnover_rate'].fillna(0)
        
        mean_turnover = turnover.rolling(window=window).mean().iloc[-1]
        std_turnover = turnover.rolling(window=window).std().iloc[-1]
        
        # 活跃天数：30天内换手率>3%的天数
        recent_turnover = turnover.tail(30)
        active_days = (recent_turnover > 3).sum()
        
        return {
            'mean': float(mean_turnover),
            'std': float(std_turnover) if not np.isnan(std_turnover) else 0,
            'active_days': int(active_days)
        }
    
    def calculate_rolling_correlation(self, 
                                     stock_df: pd.DataFrame,
                                     index_df: pd.DataFrame,
                                     window: int = None) -> float:
        """
        计算个股与指数的滚动相关系数
        
        Args:
            stock_df: 个股日线数据
            index_df: 指数日线数据
            window: 滚动窗口
            
        Returns:
            相关系数
        """
        window = window or self.config.CORRELATION_WINDOW
        
        # 对齐日期
        stock_returns = stock_df.set_index('trade_date')['pct_chg']
        index_returns = index_df.set_index('trade_date')['pct_chg']
        
        # 确保长度足够
        min_len = min(len(stock_returns), len(index_returns))
        if min_len < window:
            return 0.0
        
        stock_returns = stock_returns.tail(window)
        index_returns = index_returns.tail(window)
        
        # 计算相关系数
        corr = stock_returns.corr(index_returns)
        
        return float(corr) if not np.isnan(corr) else 0.0
    
    def calculate_price_position(self, df: pd.DataFrame, window: int = 60) -> Dict[str, float]:
        """
        计算价格在区间内的位置
        
        Args:
            df: 包含 high, low, close 列的 DataFrame
            window: 统计窗口
            
        Returns:
            {'current_price': float, 'max_price': float, 'min_price': float, 'position': float}
        """
        recent = df.tail(window)
        
        current_price = df['close'].iloc[-1]
        max_price = recent['high'].max()
        min_price = recent['low'].min()
        
        if max_price == min_price:
            position = 0.5
        else:
            position = (current_price - min_price) / (max_price - min_price)
        
        return {
            'current_price': float(current_price),
            'max_price': float(max_price),
            'min_price': float(min_price),
            'position': float(position)
        }
    
    def calculate_drawdown(self, df: pd.DataFrame, window: int = 60) -> Dict[str, float]:
        """
        计算回撤
        
        Args:
            df: 包含 close 列的 DataFrame
            window: 统计窗口
            
        Returns:
            {'max_drawdown': float, 'current_drawdown': float}
        """
        recent = df.tail(window)
        
        # 计算累计最高点
        cummax = recent['close'].cummax()
        
        # 计算回撤
        drawdown = (recent['close'] - cummax) / cummax
        
        max_drawdown = drawdown.min()
        current_drawdown = drawdown.iloc[-1]
        
        return {
            'max_drawdown': float(abs(max_drawdown)),
            'current_drawdown': float(abs(current_drawdown))
        }
    
    def calculate_quality_score(self, 
                               turnover_stats: Dict[str, float],
                               correlation: float) -> float:
        """
        计算质量得分（基于换手率和相关系数）
        
        Args:
            turnover_stats: 换手率统计
            correlation: 相关系数
            
        Returns:
            质量得分（0-100）
        """
        score = 0.0
        
        # 1. 换手率得分（30%权重）
        mean_turnover = turnover_stats['mean']
        config_min = self.config.QUALITY_SCORE_CONFIG['min_turnover_avg']
        config_max = self.config.QUALITY_SCORE_CONFIG['max_turnover_avg']
        
        if config_min <= mean_turnover <= config_max:
            turnover_score = 100 * (mean_turnover - config_min) / (config_max - config_min)
        elif mean_turnover > config_max:
            turnover_score = 100
        else:
            turnover_score = 0
        
        score += 0.3 * turnover_score
        
        # 2. 活跃度得分（20%权重）
        active_days = turnover_stats['active_days']
        active_score = min(active_days / self.config.ACTIVE_DAYS_THRESHOLD * 100, 100)
        score += 0.2 * active_score
        
        # 3. 相关性得分（30%权重）
        config_corr_min = self.config.QUALITY_SCORE_CONFIG['min_correlation']
        config_corr_max = self.config.QUALITY_SCORE_CONFIG['max_correlation']
        
        if config_corr_min <= correlation <= config_corr_max:
            corr_score = 100 * (correlation - config_corr_min) / (config_corr_max - config_corr_min)
        elif correlation > config_corr_max:
            corr_score = 100
        else:
            corr_score = 0
        
        score += 0.3 * corr_score
        
        # 4. 稳定性得分（20%权重，基于换手率标准差）
        std_turnover = turnover_stats['std']
        stability_score = max(0, 100 - std_turnover * 10)  # 标准差越小，得分越高
        score += 0.2 * stability_score
        
        return min(score, 100)
    
    def calculate_price_score(self, 
                             price_position: Dict[str, float],
                             drawdown: Dict[str, float],
                             market_stage: int) -> float:
        """
        计算价格得分（基于价格位置和回撤）
        
        Args:
            price_position: 价格位置信息
            drawdown: 回撤信息
            market_stage: 市场阶段（1-6）
            
        Returns:
            价格得分（0-100）
        """
        score = 0.0
        config = self.config.PRICE_SCORE_CONFIG
        
        current_price = price_position['current_price']
        position = price_position['position']
        max_drawdown = drawdown['max_drawdown']
        
        # 1. 价格区间得分（40%权重）
        if config['min_price'] <= current_price <= config['max_price']:
            price_range_score = 100
        else:
            price_range_score = 0
        
        score += 0.4 * price_range_score
        
        # 2. 价格位置得分（30%权重）
        # 根据市场阶段调整理想位置
        if market_stage in [1, 2]:  # 牛市驱动/调整浪，偏重中高位
            ideal_position = 0.5
        elif market_stage in [3]:  # 牛市末期，偏重低位
            ideal_position = 0.3
        elif market_stage in [4, 5]:  # 熊市A/B浪，偏重低位
            ideal_position = 0.2
        else:  # 熊市C浪，偏重极低位
            ideal_position = 0.1
        
        position_score = 100 * (1 - abs(position - ideal_position))
        score += 0.3 * position_score
        
        # 3. 回撤得分（30%权重）
        if config['min_drawdown'] <= max_drawdown <= config['max_drawdown']:
            drawdown_score = 100
        elif max_drawdown > config['max_drawdown']:
            # 超过最大回撤，得分降低
            drawdown_score = 100 * (config['max_drawdown'] / max_drawdown)
        else:
            drawdown_score = 100 * (max_drawdown / config['min_drawdown'])
        
        score += 0.3 * drawdown_score
        
        return min(score, 100)
    
    def calculate_all_features(self,
                               stock_df: pd.DataFrame,
                               index_df: pd.DataFrame,
                               stock_basic_df: pd.DataFrame,
                               market_stage: int,
                               stock_info: pd.Series = None) -> Dict:
        """
        计算个股的所有特征
        
        Args:
            stock_df: 个股日线数据
            index_df: 指数日线数据
            stock_basic_df: 个股每日指标数据
            market_stage: 市场阶段
            stock_info: 个股基本信息
            
        Returns:
            特征字典
        """
        # 确保数据长度足够
        if len(stock_df) < self.config.MA_WINDOW or len(stock_basic_df) < self.config.MA_WINDOW:
            return None
        
        # 计算各项指标
        turnover_stats = self.calculate_turnover_stats(stock_basic_df)
        correlation = self.calculate_rolling_correlation(stock_df, index_df)
        price_position = self.calculate_price_position(stock_df)
        drawdown = self.calculate_drawdown(stock_df)
        
        # 计算得分
        quality_score = self.calculate_quality_score(turnover_stats, correlation)
        price_score = self.calculate_price_score(price_position, drawdown, market_stage)
        
        # 根据市场阶段调整权重
        weights = self.config.SCORE_WEIGHTS.get(market_stage, {"price_score": 0.5, "quality_score": 0.5})
        final_score = weights["price_score"] * price_score + weights["quality_score"] * quality_score
        
        # 构建特征字典
        features = {
            'ts_code': stock_df['ts_code'].iloc[-1],
            'trade_date': stock_df['trade_date'].iloc[-1],
            'close': float(stock_df['close'].iloc[-1]),
            'ma60': float(self.calculate_ma(stock_df).iloc[-1]),
            'turnover_mean': turnover_stats['mean'],
            'turnover_std': turnover_stats['std'],
            'active_days': turnover_stats['active_days'],
            'correlation': correlation,
            'price_position': price_position['position'],
            'max_drawdown': drawdown['max_drawdown'],
            'current_drawdown': drawdown['current_drawdown'],
            'quality_score': quality_score,
            'price_score': price_score,
            'final_score': final_score,
            'market_stage': market_stage
        }
        
        # 添加基本信息
        if stock_info is not None and len(stock_info) > 0:
            features.update({
                'name': stock_info.get('name', ''),
                'industry': stock_info.get('industry', ''),
                'area': stock_info.get('area', ''),
                'list_date': stock_info.get('list_date', '')
            })
        
        return features
