"""
波浪识别核心模块（Phase 1）
实现自适应 Zigzag、五浪验证、斐波那契评分、市场阶段识别
"""
import numpy as np
import pandas as pd
from scipy.signal import argrelextrema
from typing import List, Tuple, Dict, Optional
from config.settings import WaveConfig


class WaveDetector:
    """
    艾略特波浪识别核心类
    功能：自适应Zigzag、五浪/三浪结构验证、市场阶段映射
    """
    
    def __init__(self, 
                 zigzag_order: int = None, 
                 atr_period: int = None, 
                 retrace_threshold: float = None, 
                 fib_tolerance: float = None):
        """
        初始化波浪检测器
        
        Args:
            zigzag_order: Zigzag极值识别窗口大小
            atr_period: ATR周期
            retrace_threshold: 最小转向幅度
            fib_tolerance: 斐波那契容忍度
        """
        self.order = zigzag_order or WaveConfig.ZIGZAG_ORDER
        self.atr_period = atr_period or WaveConfig.ATR_PERIOD
        self.retrace_threshold = retrace_threshold or WaveConfig.RETRACE_THRESHOLD
        self.fib_tolerance = fib_tolerance or WaveConfig.FIB_TOLERANCE
    
    def _get_adaptive_pivots(self, df: pd.DataFrame) -> List[Tuple]:
        """
        自适应 Zigzag 算法：利用动态阈值识别转折点
        
        Args:
            df: 包含 close, high, low 列的 DataFrame
            
        Returns:
            pivots: [(索引, 价格, 类型), ...] 类型为 'peak' 或 'trough'
        """
        if len(df) < self.order * 2:
            return []
            
        close = df['close'].values
        high = df['high'].values
        low = df['low'].values
        
        # 1. 识别局部极值
        peaks_idx = argrelextrema(high, np.greater, order=self.order)[0]
        troughs_idx = argrelextrema(low, np.less, order=self.order)[0]
        
        all_idx = np.sort(np.concatenate([peaks_idx, troughs_idx]))
        
        if len(all_idx) == 0:
            return []
        
        # 2. 动态过滤机制
        last_pivot_val = close[all_idx[0]]
        last_pivot_idx = all_idx[0]
        last_type = 'peak' if all_idx[0] in peaks_idx else 'trough'
        
        pivots = [(last_pivot_idx, last_pivot_val, last_type)]
        
        for i in all_idx[1:]:
            curr_val = high[i] if i in peaks_idx else low[i]
            curr_type = 'peak' if i in peaks_idx else 'trough'
            
            # 计算回撤幅度
            if last_pivot_val != 0:
                retrace = abs(curr_val - last_pivot_val) / last_pivot_val
            else:
                retrace = 0
            
            # 类型必须交替且回撤足够大
            if curr_type != last_type and retrace >= self.retrace_threshold:
                pivots.append((i, curr_val, curr_type))
                last_pivot_val = curr_val
                last_type = curr_type
                last_pivot_idx = i
            elif curr_type == last_type:
                # 同类型则更新极值（保持最极值）
                if (curr_type == 'peak' and curr_val > last_pivot_val) or \
                   (curr_type == 'trough' and curr_val < last_pivot_val):
                    pivots[-1] = (i, curr_val, curr_type)
                    last_pivot_val = curr_val
        
        return pivots
    
    def _validate_impulse_rules(self, p: List[float]) -> Tuple[bool, float]:
        """
        驱动五浪铁律验证及斐波那契评分
        
        Args:
            p: [p0, p1, p2, p3, p4, p5] -> 0起始, 1, 2, 3, 4, 5浪顶点
            
        Returns:
            (is_valid, score): 是否为有效五浪结构，置信度得分
        """
        if len(p) < 6:
            return False, 0.0
        
        is_bull = p[1] > p[0]
        score = 0.0
        
        # 铁律1: 浪2不破浪1起点
        if is_bull:
            if p[2] <= p[0]: 
                return False, 0.0
        else:
            if p[2] >= p[0]: 
                return False, 0.0
        
        # 铁律2: 浪3不是最短
        w1 = abs(p[1] - p[0])
        w2 = abs(p[2] - p[1])
        w3 = abs(p[3] - p[2])
        w4 = abs(p[4] - p[3])
        w5 = abs(p[5] - p[4])
        
        if w3 < w1 and w3 < w5: 
            return False, 0.0
        
        # 铁律3: 浪4不进入浪1价格区间
        if is_bull:
            if p[4] <= p[1]: 
                return False, 0.0
        else:
            if p[4] >= p[1]: 
                return False, 0.0
        
        # 评分项：斐波那契比率（浪3 = 浪1 * 1.618）
        if w1 > 0:
            ratio_3_1 = w3 / w1
            if abs(ratio_3_1 - 1.618) < self.fib_tolerance:
                score += 0.5
        
        # 评分项：交替原则（浪2与浪4回撤深度差异）
        if w1 > 0 and w3 > 0:
            r2 = abs(p[2] - p[1]) / w1
            r4 = abs(p[4] - p[3]) / w3
            if abs(r2 - r4) > 0.2:  # 深度有明显差异
                score += 0.5
        
        return True, min(score + 0.5, 1.0)  # 基础分0.5 + 评分项
    
    def _calculate_atr(self, df: pd.DataFrame, period: int = 20) -> pd.Series:
        """
        计算平均真实波幅（ATR）
        
        Args:
            df: 包含 high, low, close 列的 DataFrame
            period: ATR周期
            
        Returns:
            ATR序列
        """
        high = df['high']
        low = df['low']
        close = df['close']
        
        tr1 = high - low
        tr2 = abs(high - close.shift())
        tr3 = abs(low - close.shift())
        
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        atr = tr.rolling(window=period).mean()
        
        return atr
    
    def detect_market_stage(self, df: pd.DataFrame) -> Dict:
        """
        综合识别当前市场阶段（1-6）
        
        Args:
            df: 指数日线数据 DataFrame
            
        Returns:
            {
                'stage': int,           # 阶段编号（1-6）
                'desc': str,            # 阶段描述
                'confidence': float,    # 置信度（0-1）
                'pivots': List[Tuple], # 关键转折点
                'is_bullish': bool     # 是否为牛市环境
            }
        """
        if len(df) < 100:
            return {
                'stage': 0,
                'desc': '数据不足，至少需要100个交易日数据',
                'confidence': 0,
                'pivots': [],
                'is_bullish': False
            }
        
        # 获取转折点
        pivots = self._get_adaptive_pivots(df)
        
        if len(pivots) < 4:
            return {
                'stage': 0,
                'desc': '转折点不足，无法识别波浪结构',
                'confidence': 0,
                'pivots': pivots,
                'is_bullish': False
            }
        
        # 获取最新状态
        last_p = pivots[-1]
        last_type = last_p[2]
        prices = [x[1] for x in pivots]
        
        # 计算长期趋势（MA200）
        ma200 = df['close'].rolling(200).mean().iloc[-1]
        curr_price = df['close'].iloc[-1]
        is_bullish = curr_price > ma200
        
        # 尝试匹配五浪结构
        stage = 0
        desc = "未知"
        confidence = 0.5
        
        if len(prices) >= 6:
            is_impulse, imp_score = self._validate_impulse_rules(prices[-6:])
            if is_impulse:
                if last_type == 'peak':
                    # 五浪刚刚完成，可能进入熊A
                    stage = 4
                    desc = "驱动浪结束，熊市A浪风险"
                    confidence = 0.8
                else:
                    # 浪4回撤完成，正在浪5中
                    stage = 3
                    desc = "牛市浪5（末期）"
                    confidence = 0.7
            else:
                # 未匹配五浪，根据极值排列和趋势判定
                if is_bullish:
                    if last_type == 'trough':
                        stage = 1
                        desc = "牛市驱动浪（浪1/3）"
                        confidence = 0.6
                    else:
                        stage = 2
                        desc = "牛市调整浪（浪2/4）"
                        confidence = 0.6
                else:
                    if last_type == 'peak':
                        stage = 5
                        desc = "熊市B浪（反弹）"
                        confidence = 0.5
                    else:
                        stage = 6
                        desc = "熊市C浪（主跌）"
                        confidence = 0.7
        else:
            # 转折点不足6个，简化判定
            if is_bullish:
                if last_type == 'trough':
                    stage = 1
                    desc = "牛市驱动浪（浪1/3）"
                    confidence = 0.5
                else:
                    stage = 2
                    desc = "牛市调整浪（浪2/4）"
                    confidence = 0.5
            else:
                if last_type == 'peak':
                    stage = 5
                    desc = "熊市B浪（反弹）"
                    confidence = 0.4
                else:
                    stage = 6
                    desc = "熊市C浪（主跌）"
                    confidence = 0.6
        
        return {
            'stage': stage,
            'desc': desc,
            'confidence': confidence,
            'pivots': pivots,
            'is_bullish': is_bullish
        }
    
    def get_wave_points_for_visualization(self, df: pd.DataFrame) -> List[Dict]:
        """
        获取用于可视化的波浪转折点
        
        Args:
            df: 指数日线数据 DataFrame
            
        Returns:
            [{'date': str, 'price': float, 'type': str}, ...]
        """
        pivots = self._get_adaptive_pivots(df)
        result = []
        
        for idx, price, pivot_type in pivots:
            date = df.iloc[idx].get('trade_date') or df.index[idx]
            result.append({
                'date': str(date),
                'price': float(price),
                'type': pivot_type
            })
        
        return result
