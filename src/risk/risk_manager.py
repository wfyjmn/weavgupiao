# -*- coding: utf-8 -*-
"""
Phase 6: 风险管理模块
功能：
    1. 系统性风险评估：大盘趋势恶化时强制空仓
    2. 黑名单管理：维护风险股票名单
    3. 仓位管理：根据置信度动态调整持仓数量
    4. 个股风控：提供止损建议
"""

import pandas as pd
import logging
from typing import List, Dict, Optional
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

class RiskManager:
    """
    风险管理器
    负责系统性风险评估、黑名单管理和仓位控制
    """
    
    def __init__(self, ts_token: str = None):
        """
        初始化风险管理器
        
        Args:
            ts_token: Tushare Token（可选）
        """
        self.ts_token = ts_token
        
        # 系统性风险阈值
        self.ma_short = 5      # 短期均线
        self.ma_long = 20      # 长期均线
        self.trend_threshold = -0.02  # 趋势恶化阈值（-2%）
        
        # 黑名单（手动维护的风险股票）
        self.blacklist = self._load_blacklist()
        
        # 仓位配置
        self.position_config = {
            'high': {'min_confidence': 0.85, 'max_stocks': 5},  # 高置信度
            'medium': {'min_confidence': 0.70, 'max_stocks': 3},  # 中等置信度
            'low': {'min_confidence': 0.55, 'max_stocks': 1},     # 低置信度
            'avoid': {'min_confidence': 0.0, 'max_stocks': 0}     # 避险模式
        }
        
        # 止损配置
        self.stop_loss_threshold = -0.08  # -8% 止损
        
    def _load_blacklist(self) -> set:
        """
        加载黑名单
        
        Returns:
            黑名单股票代码集合
        """
        # 初始化黑名单（可以扩展）
        blacklist = set()
        
        # 从文件加载（如果存在）
        import os
        blacklist_file = './data/risk_blacklist.csv'
        if os.path.exists(blacklist_file):
            try:
                df = pd.read_csv(blacklist_file)
                blacklist = set(df['ts_code'].tolist())
                logger.info(f"加载黑名单：{len(blacklist)} 只股票")
            except Exception as e:
                logger.warning(f"加载黑名单失败：{e}")
        
        return blacklist
    
    def is_systemic_risk(self, index_df: pd.DataFrame, market_stage: int) -> bool:
        """
        判断是否存在系统性风险
        
        Args:
            index_df: 大盘K线数据
            market_stage: 市场阶段（1-6）
        
        Returns:
            True 表示存在系统性风险，建议空仓
        """
        if index_df is None or len(index_df) < self.ma_long:
            logger.warning("数据不足，无法判断系统性风险")
            return False
        
        # 获取最新数据
        latest = index_df.iloc[-1]
        
        # 计算均线
        index_df['ma_short'] = index_df['close'].rolling(self.ma_short).mean()
        index_df['ma_long'] = index_df['close'].rolling(self.ma_long).mean()
        index_df['ma_long_60'] = index_df['close'].rolling(60).mean()
        
        current_ma_short = index_df['ma_short'].iloc[-1]
        current_ma_long = index_df['ma_long'].iloc[-1]
        current_ma_long_60 = index_df['ma_long_60'].iloc[-1]
        
        # 风险判断逻辑
        risk_conditions = []
        
        # 1. 均线死叉（短期均线跌破长期均线）
        is_death_cross = current_ma_short < current_ma_long
        if is_death_cross:
            risk_conditions.append("均线死叉")
            logger.warning(f"系统性风险：短期均线({current_ma_short:.2f}) < 长期均线({current_ma_long:.2f})")
        
        # 2. 大盘跌破60日均线
        is_below_ma60 = latest['close'] < current_ma_long_60
        if is_below_ma60:
            risk_conditions.append("跌破60日线")
            logger.warning(f"系统性风险：收盘价({latest['close']:.2f}) < 60日均线({current_ma_long_60:.2f})")
        
        # 3. 熊市阶段（A浪、C浪）
        is_bear_market = market_stage in [4, 6]  # A浪(4) 或 C浪(6)
        if is_bear_market:
            risk_conditions.append(f"熊市阶段(Stage {market_stage})")
            logger.warning(f"系统性风险：处于熊市阶段 {market_stage}")
        
        # 4. 连续下跌（最近3天累计下跌超过阈值）
        if len(index_df) >= 3:
            recent_ret = (index_df['close'].iloc[-1] / index_df['close'].iloc[-3] - 1)
            if recent_ret < self.trend_threshold:
                risk_conditions.append("连续下跌")
                logger.warning(f"系统性风险：3日累计跌幅 {recent_ret:.2%}")
        
        # 综合判断：满足任意两个条件即认为存在系统性风险
        has_risk = len(risk_conditions) >= 1
        
        if has_risk:
            logger.warning(f">>> 触发系统性风控！风险原因：{', '.join(risk_conditions)}")
        else:
            logger.info("系统性风险检测：通过")
        
        return has_risk
    
    def get_blacklist(self) -> List[str]:
        """
        获取黑名单
        
        Returns:
            黑名单股票代码列表
        """
        return list(self.blacklist)
    
    def add_to_blacklist(self, ts_code: str, reason: str = ""):
        """
        添加股票到黑名单
        
        Args:
            ts_code: 股票代码
            reason: 加入黑名单的原因
        """
        self.blacklist.add(ts_code)
        logger.info(f"添加到黑名单：{ts_code}，原因：{reason}")
        
        # 保存到文件
        self._save_blacklist()
    
    def remove_from_blacklist(self, ts_code: str):
        """
        从黑名单中移除股票
        
        Args:
            ts_code: 股票代码
        """
        if ts_code in self.blacklist:
            self.blacklist.remove(ts_code)
            logger.info(f"从黑名单移除：{ts_code}")
            self._save_blacklist()
    
    def _save_blacklist(self):
        """保存黑名单到文件"""
        import os
        blacklist_file = './data/risk_blacklist.csv'
        os.makedirs('./data', exist_ok=True)
        
        df = pd.DataFrame({
            'ts_code': list(self.blacklist),
            'update_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        })
        df.to_csv(blacklist_file, index=False, encoding='utf-8-sig')
    
    def get_target_position_size(self, confidence: float) -> int:
        """
        根据置信度获取目标持仓数量
        
        Args:
            confidence: 市场置信度（0-1）
        
        Returns:
            建议持仓数量
        """
        if confidence >= self.position_config['high']['min_confidence']:
            return self.position_config['high']['max_stocks']
        elif confidence >= self.position_config['medium']['min_confidence']:
            return self.position_config['medium']['max_stocks']
        elif confidence >= self.position_config['low']['min_confidence']:
            return self.position_config['low']['max_stocks']
        else:
            return self.position_config['avoid']['max_stocks']
    
    def get_stop_loss_price(self, entry_price: float) -> float:
        """
        计算止损价格
        
        Args:
            entry_price: 买入价格
        
        Returns:
            止损价格
        """
        return entry_price * (1 + self.stop_loss_threshold)
    
    def check_position_risk(self, position: Dict) -> Dict:
        """
        检查持仓风险
        
        Args:
            position: 持仓信息 {
                'ts_code': str,
                'name': str,
                'current_price': float,
                'entry_price': float,
                'quantity': int
            }
        
        Returns:
            风险检查结果 {
                'is_risky': bool,
                'pnl_pct': float,
                'stop_loss_price': float,
                'action': str,
                'reason': str
            }
        """
        current_price = position['current_price']
        entry_price = position['entry_price']
        
        # 计算盈亏
        pnl_pct = (current_price / entry_price - 1)
        
        # 计算止损价
        stop_loss_price = self.get_stop_loss_price(entry_price)
        
        # 判断是否触发止损
        is_risky = current_price <= stop_loss_price
        
        if is_risky:
            action = "止损卖出"
            reason = f"价格({current_price:.2f}) 跌破止损位({stop_loss_price:.2f})"
            logger.warning(f"持仓风险触发：{position['ts_code']} {position['name']}，{reason}")
        else:
            action = "持有"
            reason = "持仓正常"
        
        return {
            'is_risky': is_risky,
            'pnl_pct': pnl_pct,
            'stop_loss_price': stop_loss_price,
            'action': action,
            'reason': reason
        }
    
    def generate_risk_report(self, selections: pd.DataFrame, market_status: Dict) -> Dict:
        """
        生成风险报告
        
        Args:
            selections: 选股结果
            market_status: 市场状态
        
        Returns:
            风险报告
        """
        report = {
            'market_stage': market_status.get('stage', 0),
            'market_confidence': market_status.get('confidence', 0),
            'systemic_risk': False,
            'target_position': 0,
            'blacklist_count': len(self.blacklist),
            'filtered_count': 0,
            'stop_loss_threshold': self.stop_loss_threshold
        }
        
        # 计算目标持仓
        report['target_position'] = self.get_target_position_size(market_status.get('confidence', 0))
        
        # 统计黑名单过滤数量
        if not selections.empty:
            blacklist_codes = set(self.blacklist)
            filtered = selections[selections['ts_code'].isin(blacklist_codes)]
            report['filtered_count'] = len(filtered)
        
        return report


# 便捷函数
def create_risk_manager(ts_token: str = None) -> RiskManager:
    """
    创建风险管理器实例
    
    Args:
        ts_token: Tushare Token
    
    Returns:
        RiskManager 实例
    """
    return RiskManager(ts_token=ts_token)
