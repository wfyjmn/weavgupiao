# -*- coding: utf-8 -*-
"""
Phase 4: 波浪驱动策略回测系统
核心功能：
    1. 时间轴模拟：以周为单位进行"点点对齐"回测。
    2. 严格去前瞻：仅使用调仓日前的数据进行决策。
    3. 绩效度量：计算年化收益、夏普比率、最大回撤。
    4. 简化数据流：利用前序模块生成的特征缓存进行回测。
"""

import pandas as pd
import numpy as np
import os
import logging
import matplotlib.pyplot as plt
from datetime import datetime, timedelta
from typing import List, Dict

# 导入前序模块
from src.wave.detector import WaveDetector
from src.selection.stock_selector import StockSelector

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class BacktestEngine:
    def __init__(self, ts_token: str, start_date: str, end_date: str):
        self.ts_token = ts_token
        self.start_date = start_date
        self.end_date = end_date
        self.initial_cash = 1000000.0  # 初始资金 100万
        self.commission = 0.0003       # 佣金 0.03%
        self.slippage = 0.001          # 滑点 0.1%
        
        # 初始化组件
        self.detector = WaveDetector(ts_token=ts_token)
        self.selector = StockSelector()
        
        # 核心存储
        self.equity_curve = []  # 净值历史
        self.trade_log = []     # 交易记录

    def _get_rebalance_days(self, index_df: pd.DataFrame) -> List[str]:
        """获取每周五作为调仓日"""
        index_df['trade_date_dt'] = pd.to_datetime(index_df['trade_date'])
        # 筛选出每周最后一个交易日
        rebalance_days = index_df.resample('W', on='trade_date_dt')['trade_date'].last().tolist()
        # 过滤掉 None 值和不在回测期间的日期
        return [d for d in rebalance_days if d is not None and self.start_date <= d <= self.end_date]

    def run(self, index_code: str = '000001.SH'):
        """执行回测主循环"""
        logger.info(f"开始回测: {self.start_date} -> {self.end_date}")
        
        # 1. 获取大盘历史（用于波浪识别）
        df_index = self.detector.pro.index_daily(ts_code=index_code, 
                                                start_date='20150101', # 提前获取数据以初始化波浪
                                                end_date=self.end_date)
        df_index = df_index.sort_values('trade_date')
        
        # 2. 确定调仓时间线
        rebalance_days = self._get_rebalance_days(df_index)
        logger.info(f"回测期间调仓日数量: {len(rebalance_days)}")
        
        current_cash = self.initial_cash
        current_holdings = {}  # {ts_code: {'shares': 数量, 'price': 成本价}}
        
        # 3. 模拟时间轴
        for idx, t_day in enumerate(rebalance_days):
            logger.info(f"调仓日 {idx+1}/{len(rebalance_days)}: {t_day}")
            
            # --- 步骤 A: 识别当前波浪阶段 (仅使用t_day之前的数据) ---
            hist_index = df_index[df_index['trade_date'] <= t_day]
            wave_info = self.detector._detect_single_frame(hist_index)
            stage = wave_info['stage']
            conf = wave_info['confidence']
            
            logger.info(f"  市场阶段: {stage}, 置信度: {conf:.2f}")
            
            # --- 步骤 B: 选股决策 ---
            # 实战建议：此处应从本地生成的特征库读取当日个股数据
            # 为简化回测演示，我们假设 FeatureEngineer 已预生成特征
            picks = self.selector.select(market_stage=stage, confidence=conf)
            
            # --- 步骤 C: 卖出不在名单中的股票 (清仓调仓) ---
            new_picks_codes = picks['ts_code'].tolist() if not picks.empty else []
            
            # 简化回测：假设以当日收盘价卖出/买入
            for code in list(current_holdings.keys()):
                if code not in new_picks_codes:
                    # 获取当日股价（简化处理：从特征表获取）
                    sell_price = current_holdings[code]['price'] # 实际应获取当日实时价
                    shares = current_holdings[code]['shares']
                    current_cash += shares * sell_price * (1 - self.commission)
                    del current_holdings[code]
                    logger.info(f"  卖出 {code}, 数量 {shares}")
            
            # --- 步骤 D: 买入新股票 ---
            if not picks.empty:
                # 均分可用资金
                cash_per_stock = current_cash / len(picks)
                for _, row in picks.iterrows():
                    code = row['ts_code']
                    if code not in current_holdings:
                        buy_price = row['close'] * (1 + self.slippage)
                        shares = int(cash_per_stock // (buy_price * 100)) * 100
                        if shares > 0:
                            current_holdings[code] = {'shares': shares, 'price': buy_price}
                            current_cash -= shares * buy_price * (1 + self.commission)
                            logger.info(f"  买入 {code}, 数量 {shares}, 价格 {buy_price:.2f}")
            
            # --- 步骤 E: 计算当日总净值 ---
            total_value = current_cash
            for code, info in current_holdings.items():
                # 简化：使用买入价模拟当日市值（更精确应读取当日daily表）
                total_value += info['shares'] * info['price']
            
            self.equity_curve.append({
                'trade_date': t_day,
                'nav': total_value / self.initial_cash,
                'cash': current_cash,
                'holdings_count': len(current_holdings)
            })
            
            logger.info(f"  当日净值: {total_value/self.initial_cash:.4f}, 持仓数: {len(current_holdings)}")
        
        return self._analyze_performance()

    def _analyze_performance(self):
        """计算回测指标"""
        df = pd.DataFrame(self.equity_curve)
        if df.empty: 
            logger.error("净值历史为空，无法计算绩效")
            return None
        
        df['ret'] = df['nav'].pct_change()
        
        # 计算指标
        total_ret = df['nav'].iloc[-1] - 1
        n_weeks = len(df)
        if n_weeks > 0:
            annual_ret = (1 + total_ret) ** (52 / n_weeks) - 1  # 周频数据
        else:
            annual_ret = 0
        
        sharpe = (df['ret'].mean() / df['ret'].std()) * np.sqrt(52) if df['ret'].std() != 0 else 0
        
        # 计算最大回撤
        df['cum_max'] = df['nav'].cummax()
        df['drawdown'] = (df['nav'] - df['cum_max']) / df['cum_max']
        max_dd = df['drawdown'].min()
        
        # 计算胜率
        win_rate = (df['ret'] > 0).sum() / len(df[df['ret'].notna()]) if len(df[df['ret'].notna()]) > 0 else 0
        
        metrics = {
            'total_return': total_ret,
            'annual_return': annual_ret,
            'sharpe_ratio': sharpe,
            'max_drawdown': max_dd,
            'win_rate': win_rate,
            'final_nav': df['nav'].iloc[-1],
            'n_weeks': n_weeks
        }
        
        logger.info("\n" + "="*50)
        logger.info("   回测绩效报告")
        logger.info("="*50)
        logger.info(f"累计收益率: {total_ret:.2%}")
        logger.info(f"年化收益率: {annual_ret:.2%}")
        logger.info(f"夏普比率: {sharpe:.2f}")
        logger.info(f"最大回撤: {max_dd:.2%}")
        logger.info(f"胜率: {win_rate:.2%}")
        logger.info(f"最终净值: {df['nav'].iloc[-1]:.4f}")
        logger.info(f"回测周期: {n_weeks} 周")
        logger.info("="*50)
        
        # 绘图
        try:
            self._plot_equity_curve(df)
        except Exception as e:
            logger.warning(f"绘图失败: {e}")
        
        return df, metrics

    def _plot_equity_curve(self, df: pd.DataFrame):
        """绘制净值曲线"""
        plt.figure(figsize=(12, 6))
        plt.plot(pd.to_datetime(df['trade_date']), df['nav'], label='Wave Strategy', linewidth=2)
        
        # 标记最大回撤点
        max_dd_idx = df['drawdown'].idxmin()
        plt.scatter([pd.to_datetime(df.loc[max_dd_idx, 'trade_date'])], 
                   [df.loc[max_dd_idx, 'nav']], 
                   color='red', s=100, zorder=5, label=f'Max DD: {df.loc[max_dd_idx, "drawdown"]:.2%}')
        
        plt.title("Equity Curve - Wave Driven Strategy", fontsize=14, fontweight='bold')
        plt.xlabel("Date", fontsize=12)
        plt.ylabel("Net Asset Value", fontsize=12)
        plt.grid(True, alpha=0.3)
        plt.legend(fontsize=10)
        plt.tight_layout()
        
        # 保存图表
        output_dir = "./data/results"
        os.makedirs(output_dir, exist_ok=True)
        chart_path = os.path.join(output_dir, f"backtest_{self.start_date}_{self.end_date}.png")
        plt.savefig(chart_path, dpi=150, bbox_inches='tight')
        logger.info(f"净值曲线已保存至: {chart_path}")
        
        # 显示图表
        plt.show()

# ==================== 执行回测 ====================
if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv()
    
    # 配置信息
    MY_TOKEN = os.getenv("TUSHARE_TOKEN")
    
    if not MY_TOKEN:
        logger.error("TUSHARE_TOKEN 未配置，请先在 .env 文件中设置")
        exit(1)
    
    # 初始化回测引擎 (回测2023年到2025年初)
    engine = BacktestEngine(ts_token=MY_TOKEN, 
                           start_date='20230101', 
                           end_date='20250301')
    
    # 运行
    history, metrics = engine.run()
