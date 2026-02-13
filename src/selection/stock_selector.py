# -*- coding: utf-8 -*-
"""
Phase 3: 波浪驱动选股逻辑实现
核心逻辑：
    1. 动态权重：牛1/3浪选绩优蓝筹，牛5浪选题材/低价补涨。
    2. 因子排名：采用百分位排名（Percentile Rank）消除量纲影响。
    3. 行业分散：强制同一申万行业最多入选1只。
    4. 风险控制：内置止损价计算与基于波浪置信度的仓位管理。
"""

import os
import pandas as pd
import numpy as np
import logging
from datetime import datetime
from typing import Dict, List, Tuple, Optional

# 尝试引用配置，若无则使用默认值
try:
    from config.settings import STOP_LOSS_RATIO, MAX_STOCKS, DATA_DIR
except ImportError:
    STOP_LOSS_RATIO = 0.08
    MAX_STOCKS = 5
    DATA_DIR = './data/features'

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class StockSelector:
    def __init__(self, feature_path: str = './data/features/latest_stock_features.parquet'):
        self.feature_path = feature_path
        self.max_stocks = MAX_STOCKS
        self.stop_loss_ratio = STOP_LOSS_RATIO

    def _load_data(self) -> pd.DataFrame:
        """加载Phase 2生成的特征矩阵"""
        if not os.path.exists(self.feature_path):
            logger.error(f"特征文件不存在: {self.feature_path}，请先运行特征工程模块。")
            return pd.DataFrame()
        return pd.read_parquet(self.feature_path)

    def _calculate_rank_scores(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        因子排名化处理：将原始指标转换为0-1之间的得分
        """
        # 质量分越高越好
        df['score_quality'] = df['quality_score'].rank(pct=True)
        # 协调性（相关性）越高越好
        df['score_corr'] = df['coordination'].rank(pct=True)
        # 价格排名：中等价位得分最高（借鉴方案B）
        # 这里简化为：价格越低得分越高（用于牛5浪筛选）
        df['score_low_price'] = df['close'].rank(pct=True, ascending=False)
        
        return df

    def _compute_final_score(self, df: pd.DataFrame, stage: int, confidence: float) -> pd.DataFrame:
        """
        核心逻辑：根据波浪阶段分配不同的因子权重
        """
        # 初始分
        df['final_score'] = 0.0
        
        if stage in [1, 3]: # 对应识别模块中的：牛市驱动浪1/3
            # 权重：质量(60%) + 协调性(30%) + 价格(10%)
            df['final_score'] = (
                df['score_quality'] * 0.6 + 
                df['score_corr'] * 0.3 + 
                df['score_low_price'] * 0.1
            )
            df['pick_reason'] = "绩优驱动：蓝筹/成长领涨"
            
        elif stage == 2: # 对应识别模块中的：牛市末期5浪
            # 权重：反向质量(40% - 选差的) + 低价(40%) + 协调性(20%)
            # 理由：牛5浪往往是垃圾股/题材股补涨
            df['final_score'] = (
                (1 - df['score_quality']) * 0.4 + 
                df['score_low_price'] * 0.4 + 
                df['score_corr'] * 0.2
            )
            df['pick_reason'] = "末期补涨：题材/低价活跃"
        
        # 乘上波浪识别的置信度
        df['final_score'] *= confidence
        return df

    def _apply_diversification(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        行业分散策略：贪心算法选取每个行业得分最高的1只
        """
        df_sorted = df.sort_values(by='final_score', ascending=False)
        selected_stocks = []
        used_industries = set()
        
        for _, row in df_sorted.iterrows():
            if len(selected_stocks) >= self.max_stocks:
                break
            
            industry = row['industry'] if pd.notna(row['industry']) else "其他"
            if industry not in used_industries:
                selected_stocks.append(row)
                used_industries.add(industry)
        
        return pd.DataFrame(selected_stocks)

    def select(self, market_stage: int, confidence: float) -> pd.DataFrame:
        """
        主选股入口
        """
        # 1. 过滤：仅在牛市阶段选股 (1: 1/3浪, 2: 5浪)
        # 注意：此处stage需与Phase 1输出对应
        if market_stage not in [1, 2, 3]:
            logger.info(f"当前阶段({market_stage})为调整浪或熊市，建议空仓避险。")
            return pd.DataFrame()

        # 2. 加载与排名
        df = self._load_data()
        if df.empty: return df
        
        df = self._calculate_rank_scores(df)
        
        # 3. 计算最终分
        df = self._compute_final_score(df, market_stage, confidence)
        
        # 4. 行业分散筛选
        final_picks = self._apply_diversification(df)
        
        if final_picks.empty:
            logger.warning("未筛选出符合条件的股票。")
            return final_picks

        # 5. 添加风控信息
        final_picks['position'] = (1.0 / len(final_picks)) * (confidence) # 根据信心调整总仓位
        final_picks['stop_loss'] = final_picks['close'] * (1 - self.stop_loss_ratio)
        
        # 6. 整理输出格式
        cols = ['ts_code', 'name', 'industry', 'close', 'final_score', 'position', 'stop_loss', 'pick_reason']
        return final_picks[cols]

# ==================== 执行脚本 ====================

def run_daily_selection(stage_info: Dict):
    """
    集成入口：接收Phase 1输出的stage_info
    """
    selector = StockSelector()
    
    # 从Phase 1结果中获取阶段和置信度
    stage = stage_info.get('stage', 0)
    conf = stage_info.get('confidence', 0.0)
    
    results = selector.select(market_stage=stage, confidence=conf)
    
    if not results.empty:
        print("\n" + "="*80)
        print(f"【波浪选股决策】 日期: {datetime.now().strftime('%Y-%m-%d')}  大盘阶段: {stage}")
        print("-"*80)
        print(results.to_string(index=False, formatters={'final_score': '{:,.2f}'.format, 'position': '{:.1%}'.format}))
        print("="*80)
        
        # 保存结果
        save_path = f"./data/results/selection_{datetime.now().strftime('%Y%m%d')}.csv"
        os.makedirs("./data/results", exist_ok=True)
        results.to_csv(save_path, index=False, encoding='utf-8-sig')
        logger.info(f"选股建议已保存至: {save_path}")
    else:
        print("\n[决策建议]: 当前市场环境下无可匹配策略，建议空仓。")

if __name__ == "__main__":
    # 模拟Phase 1传入的识别结果
    # 场景示例：牛市浪1/3，置信度0.85
    mock_stage_info = {'stage': 1, 'confidence': 0.85} 
    run_daily_selection(mock_stage_info)
