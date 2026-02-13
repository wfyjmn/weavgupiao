"""
回测引擎模块（Phase 4）
回测核心逻辑，模拟交易、记录净值
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional
from datetime import datetime
from tqdm import tqdm

from src.features.calculator import FeatureCalculator
from src.selection.selector import StockSelector
from config.settings import BacktestConfig


class BacktestEngine:
    """
    回测引擎类
    执行策略回测，模拟交易，计算净值
    """
    
    def __init__(self, 
                 initial_capital: float = None,
                 commission_rate: float = None,
                 slippage: float = None):
        """
        初始化回测引擎
        
        Args:
            initial_capital: 初始资金
            commission_rate: 手续费率
            slippage: 滑点
        """
        self.initial_capital = initial_capital or BacktestConfig.INITIAL_CAPITAL
        self.commission_rate = commission_rate or BacktestConfig.COMMISSION_RATE
        self.slippage = slippage or BacktestConfig.SLIPPAGE
        
        self.calculator = FeatureCalculator()
        self.selector = StockSelector()
    
    def calculate_features_for_date(self,
                                   ts_code: str,
                                   stock_data: pd.DataFrame,
                                   index_data: pd.DataFrame,
                                   market_stage: int,
                                   date_idx: int) -> Optional[Dict]:
        """
        计算某只股票在特定日期的特征
        
        Args:
            ts_code: 股票代码
            stock_data: 股票历史数据
            index_data: 指数数据
            market_stage: 市场阶段
            date_idx: 日期索引
            
        Returns:
            特征字典
        """
        # 确保数据长度足够
        if date_idx < BacktestConfig.MA_WINDOW or date_idx >= len(stock_data):
            return None
        
        # 获取窗口数据
        stock_window = stock_data.iloc[:date_idx+1]
        index_window = index_data.iloc[:date_idx+1]
        
        # 重命名列以匹配计算器
        stock_window = stock_window.rename(columns={
            'vol': 'volume',
            'amount': 'turnover'
        })
        
        # 计算特征
        turnover_stats = self.calculator.calculate_turnover_stats(stock_window)
        correlation = self.calculator.calculate_rolling_correlation(stock_window, index_window)
        price_position = self.calculator.calculate_price_position(stock_window)
        drawdown = self.calculator.calculate_drawdown(stock_window)
        
        # 计算得分
        quality_score = self.calculator.calculate_quality_score(turnover_stats, correlation)
        price_score = self.calculator.calculate_price_score(price_position, drawdown, market_stage)
        
        # 根据市场阶段调整权重
        weights = BacktestConfig.SCORE_WEIGHTS.get(market_stage, {"price_score": 0.5, "quality_score": 0.5})
        final_score = weights["price_score"] * price_score + weights["quality_score"] * quality_score
        
        return {
            'ts_code': ts_code,
            'trade_date': stock_data.iloc[date_idx]['trade_date'],
            'close': float(stock_data.iloc[date_idx]['close']),
            'ma60': float(self.calculator.calculate_ma(stock_window).iloc[-1]),
            'turnover_mean': turnover_stats['mean'],
            'active_days': turnover_stats['active_days'],
            'correlation': correlation,
            'price_position': price_position['position'],
            'max_drawdown': drawdown['max_drawdown'],
            'quality_score': quality_score,
            'price_score': price_score,
            'final_score': final_score,
            'market_stage': market_stage
        }
    
    def select_stocks_for_date(self,
                              stock_data_dict: Dict,
                              index_data: pd.DataFrame,
                              market_stage: int,
                              date_idx: int) -> List[str]:
        """
        在特定日期选择股票
        
        Args:
            stock_data_dict: 个股数据字典
            index_data: 指数数据
            market_stage: 市场阶段
            date_idx: 日期索引
            
        Returns:
            选中的股票代码列表
        """
        all_features = []
        
        for ts_code, stock_df in stock_data_dict.items():
            features = self.calculate_features_for_date(
                ts_code, stock_df, index_data, market_stage, date_idx
            )
            if features is not None:
                all_features.append(features)
        
        if not all_features:
            return []
        
        # 转换为 DataFrame
        features_df = pd.DataFrame(all_features)
        
        # 执行选股
        selected_stocks = self.selector.select_stocks(features_df, enable_diversification=True)
        
        # 返回股票代码列表
        return [stock['ts_code'] for stock in selected_stocks]
    
    def execute_trade(self,
                     portfolio: Dict,
                     selected_stocks: List[str],
                     price_data: Dict[str, float],
                     trade_date: str) -> Dict:
        """
        执行交易（调仓）
        
        Args:
            portfolio: 当前持仓
            selected_stocks: 选中的股票列表
            price_data: 价格数据 {ts_code: price}
            trade_date: 交易日期
            
        Returns:
            新的持仓
        """
        new_portfolio = {}
        
        # 卖出不在目标列表中的股票
        for ts_code, pos in portfolio.items():
            if ts_code not in selected_stocks:
                # 卖出
                price = price_data.get(ts_code, pos['price'])
                cash_value = pos['shares'] * price * (1 - self.commission_rate)
                new_portfolio['_cash'] = new_portfolio.get('_cash', 0) + cash_value
        
        # 买入目标股票
        if selected_stocks:
            # 计算总资金
            total_cash = sum(pos['shares'] * price_data.get(ts_code, pos['price']) 
                           for ts_code, pos in portfolio.items() 
                           if ts_code in selected_stocks)
            total_cash += portfolio.get('_cash', 0)
            
            # 平均分配资金
            cash_per_stock = total_cash / len(selected_stocks)
            
            for ts_code in selected_stocks:
                price = price_data.get(ts_code)
                if price and price > 0:
                    # 买入（考虑滑点和手续费）
                    adjusted_price = price * (1 + self.slippage)
                    shares = int(cash_per_stock / adjusted_price / 100) * 100  # 最少100股
                    cost = shares * adjusted_price * (1 + self.commission_rate)
                    
                    new_portfolio[ts_code] = {
                        'shares': shares,
                        'price': adjusted_price,
                        'cost': cost
                    }
        
        # 处理未持有的股票保留
        for ts_code in selected_stocks:
            if ts_code not in new_portfolio:
                price = price_data.get(ts_code)
                if price and ts_code in portfolio:
                    new_portfolio[ts_code] = portfolio[ts_code]
        
        return new_portfolio
    
    def calculate_portfolio_value(self,
                                  portfolio: Dict,
                                  price_data: Dict[str, float]) -> float:
        """
        计算组合总价值
        
        Args:
            portfolio: 持仓
            price_data: 价格数据
            
        Returns:
            组合总价值
        """
        total_value = portfolio.get('_cash', 0)
        
        for ts_code, pos in portfolio.items():
            if ts_code != '_cash':
                price = price_data.get(ts_code, pos['price'])
                total_value += pos['shares'] * price
        
        return total_value
    
    def run_backtest(self,
                    backtest_data: Dict) -> pd.DataFrame:
        """
        执行回测
        
        Args:
            backtest_data: 回测数据
            
        Returns:
            回测结果 DataFrame
        """
        index_data = backtest_data['index_data']
        market_stages = backtest_data['market_stages']
        stock_data_dict = backtest_data['stock_data']
        
        print("=" * 80)
        print("开始回测")
        print("=" * 80)
        
        # 回测结果记录
        backtest_records = []
        
        # 初始化
        portfolio = {'_cash': self.initial_capital}
        
        # 确定调仓频率
        rebalance_freq = BacktestConfig.REBALANCE_FREQUENCY
        rebalance_interval = 5 if rebalance_freq == 'weekly' else 20
        
        # 遍历每个交易日
        for i in tqdm(range(len(index_data)), desc="回测进度"):
            trade_date = index_data.iloc[i]['trade_date']
            
            # 获取市场阶段
            if i < len(market_stages):
                market_stage = market_stages.iloc[i]['stage']
            else:
                continue
            
            # 判断是否调仓日
            if i % rebalance_interval == 0 and i >= BacktestConfig.MA_WINDOW:
                # 选股
                selected_stocks = self.select_stocks_for_date(
                    stock_data_dict, index_data, market_stage, i
                )
                
                # 获取当前价格
                price_data = {}
                for ts_code in selected_stocks:
                    if ts_code in stock_data_dict and i < len(stock_data_dict[ts_code]):
                        price_data[ts_code] = stock_data_dict[ts_code].iloc[i]['close']
                
                # 执行交易
                portfolio = self.execute_trade(portfolio, selected_stocks, price_data, trade_date)
            
            # 计算组合价值
            current_prices = {}
            for ts_code, pos in portfolio.items():
                if ts_code != '_cash' and ts_code in stock_data_dict and i < len(stock_data_dict[ts_code]):
                    current_prices[ts_code] = stock_data_dict[ts_code].iloc[i]['close']
            
            portfolio_value = self.calculate_portfolio_value(portfolio, current_prices)
            
            # 记录结果
            backtest_records.append({
                'date': trade_date,
                'portfolio_value': portfolio_value,
                'return': (portfolio_value / self.initial_capital - 1),
                'market_stage': market_stage,
                'holding_count': len([k for k in portfolio.keys() if k != '_cash'])
            })
        
        # 转换为 DataFrame
        backtest_df = pd.DataFrame(backtest_records)
        backtest_df['cumulative_return'] = (1 + backtest_df['return']).cumprod() - 1
        
        print("=" * 80)
        print("回测完成")
        print("=" * 80)
        
        return backtest_df
