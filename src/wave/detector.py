"""
进化版波浪识别引擎（Phase 1 优化版）
融合逻辑：自适应ATR Zigzag + 严格极值清洗 + 斐波那契铁律验证 + 周线级别校准
"""
import numpy as np
import pandas as pd
from scipy.signal import argrelextrema
import tushare as ts
from typing import List, Tuple, Dict, Optional
import logging
from datetime import datetime, timedelta

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class WaveDetector:
    """
    进化版波浪识别引擎
    融合逻辑：自适应ATR Zigzag + 严格极值清洗 + 斐波那契铁律验证 + 周线级别校准
    """
    
    def __init__(self, ts_token: Optional[str] = None):
        """
        初始化波浪检测器
        
        Args:
            ts_token: Tushare Token，如果不提供则从环境变量读取
        """
        if ts_token is None:
            from dotenv import load_dotenv
            import os
            load_dotenv()
            ts_token = os.getenv("TUSHARE_TOKEN")
        
        if ts_token:
            ts.set_token(ts_token)
            self.pro = ts.pro_api(ts_token)
        else:
            self.pro = ts.pro_api()
        
        # 核心参数配置
        self.zigzag_atr_mult = 0.6      # ATR转向乘数
        self.zigzag_order = 10          # 局部极值窗口
        self.fib_tolerance = 0.08       # 斐波那契容忍度
        self.ma_long_period = 200       # 牛熊分界线
    
    def _get_atr(self, df: pd.DataFrame, period: int = 14) -> pd.Series:
        """计算真实波幅 ATR"""
        high = df['high']
        low = df['low']
        prev_close = df['close'].shift(1)
        tr = pd.concat([
            high - low, 
            (high - prev_close).abs(), 
            (low - prev_close).abs()
        ], axis=1).max(axis=1)
        return tr.rolling(period).mean()
    
    def _get_cleaned_pivots(self, df: pd.DataFrame) -> List[Dict]:
        """
        核心逻辑：获取严格交替的峰谷序列
        """
        df = df.copy().reset_index(drop=True)
        df['atr'] = self._get_atr(df)
        
        # 1. 基础极值检测
        peaks = argrelextrema(df['high'].values, np.greater, order=self.zigzag_order)[0]
        troughs = argrelextrema(df['low'].values, np.less, order=self.zigzag_order)[0]
        
        raw_pivots = []
        for i in peaks: 
            raw_pivots.append({'idx': i, 'price': df.at[i, 'high'], 'type': 'peak'})
        for i in troughs: 
            raw_pivots.append({'idx': i, 'price': df.at[i, 'low'], 'type': 'trough'})
        raw_pivots.sort(key=lambda x: x['idx'])

        if not raw_pivots: 
            return []

        # 2. 严格交替与ATR阈值清洗
        cleaned = [raw_pivots[0]]
        for p in raw_pivots[1:]:
            last = cleaned[-1]
            current_atr = df.at[p['idx'], 'atr']
            threshold = current_atr * self.zigzag_atr_mult
            price_diff = abs(p['price'] - last['price'])

            if p['type'] != last['type']:
                # 只有当波动超过ATR阈值才确认为转向
                if price_diff >= threshold:
                    cleaned.append(p)
            else:
                # 同类型极值：保留更极端的一个
                if (p['type'] == 'peak' and p['price'] > last['price']) or \
                   (p['type'] == 'trough' and p['price'] < last['price']):
                    cleaned[-1] = p
        
        return cleaned
    
    def _validate_wave_rules(self, points: List[float]) -> Tuple[bool, float, str]:
        """
        核心逻辑：铁律验证与斐波那契评分
        points: [p0, p1, p2, p3, p4, p5] 对应 1浪起点到5浪终点
        """
        if len(points) < 6:
            return False, 0.0, "点数不足"
        
        p0, p1, p2, p3, p4, p5 = points
        is_bull = p1 > p0
        score = 0.0
        
        # --- 铁律检查 (必须通过) ---
        # 1. 浪2不破浪1起点
        if is_bull and p2 <= p0: 
            return False, 0.0, "浪2破位"
        if not is_bull and p2 >= p0: 
            return False, 0.0, "浪2破位"
        
        # 2. 浪3不是最短
        len1, len3, len5 = abs(p1-p0), abs(p3-p2), abs(p5-p4)
        if len3 < len1 and len3 < len5: 
            return False, 0.0, "浪3最短"
        
        # 3. 浪4不进入浪1领地
        if is_bull and p4 <= p1: 
            return False, 0.0, "浪4重叠"
        if not is_bull and p4 >= p1: 
            return False, 0.0, "浪4重叠"

        # --- 斐波那契评分 (加分项) ---
        score += 0.4  # 通过铁律的基础分
        
        # 浪2回撤比例评分 (常见 0.5, 0.618)
        if len1 > 0:
            retrace_r2 = abs(p1-p2) / len1
            if any(abs(retrace_r2 - r) < self.fib_tolerance for r in [0.5, 0.618]):
                score += 0.3
        
        # 浪3延伸评分 (常见 1.618, 2.618)
        if len1 > 0:
            ext_r3 = len3 / len1
            if any(abs(ext_r3 - r) < self.fib_tolerance for r in [1.618, 2.618]):
                score += 0.3
        
        return True, min(score, 1.0), "符合驱动浪"
    
    def _detect_single_frame(self, df: pd.DataFrame) -> Dict:
        """单周期识别逻辑"""
        pivots = self._get_cleaned_pivots(df)
        
        if len(pivots) < 6:
            # 基础趋势兜底
            ma200 = df['close'].rolling(self.ma_long_period).mean().iloc[-1]
            curr_price = df['close'].iloc[-1]
            return {
                'stage': 1 if curr_price > ma200 else 6,
                'confidence': 0.3,
                'desc': "点数不足，基于MA200判定"
            }

        # 尝试匹配最近的6个点（一个完整的5浪结构）
        last_six_pivots = pivots[-6:]
        pts = [p['price'] for p in last_six_pivots]
        is_valid, score, msg = self._validate_wave_rules(pts)

        last_type = last_six_pivots[-1]['type']
        
        # 阶段映射逻辑
        if is_valid:
            if last_type == 'peak':  # 刚刚完成5浪上升
                return {
                    'stage': 4, 
                    'confidence': score, 
                    'desc': '驱动浪结束，进入熊A',
                    'pivots': pivots
                }
            else:  # 完成了4浪回撤，正处于5浪启动
                return {
                    'stage': 3, 
                    'confidence': score, 
                    'desc': '牛市浪5阶段',
                    'pivots': pivots
                }
        else:
            # 若不符合标准5浪，通过趋势和最近极点定位
            curr_price = df['close'].iloc[-1]
            ma200 = df['close'].rolling(self.ma_long_period).mean().iloc[-1]
            if curr_price > ma200:
                if last_type == 'trough': 
                    return {
                        'stage': 1, 
                        'confidence': 0.5, 
                        'desc': '牛市驱动中(1/3浪)',
                        'pivots': pivots
                    }
                return {
                    'stage': 2, 
                    'confidence': 0.4, 
                    'desc': '牛市调整中(2/4浪)',
                    'pivots': pivots
                }
            else:
                if last_type == 'peak': 
                    return {
                        'stage': 5, 
                        'confidence': 0.4, 
                        'desc': '熊市B浪反弹',
                        'pivots': pivots
                    }
                return {
                    'stage': 6, 
                    'confidence': 0.5, 
                    'desc': '熊市C浪主跌',
                    'pivots': pivots
                }
    
    def get_current_market_stage(self, index_code: str = '000001.SH') -> Dict:
        """
        对外主接口：实现周线校准日线的多周期逻辑
        """
        # 1. 获取数据
        end_date = datetime.now().strftime('%Y%m%d')
        start_date = (datetime.now() - timedelta(days=365*4)).strftime('%Y%m%d')
        
        df_daily = self.pro.index_daily(ts_code=index_code, start_date=start_date, end_date=end_date)
        df_daily = df_daily.sort_values('trade_date').reset_index(drop=True)
        
        # 2. 生成周线数据
        df_daily['trade_date_dt'] = pd.to_datetime(df_daily['trade_date'])
        df_weekly = df_daily.resample('W', on='trade_date_dt').agg({
            'high': 'max', 
            'low': 'min', 
            'close': 'last', 
            'open': 'first', 
            'vol': 'sum'
        }).dropna().reset_index()

        # 3. 分别计算
        daily_res = self._detect_single_frame(df_daily)
        weekly_res = self._detect_single_frame(df_weekly)

        # 4. 校准逻辑：如果周线处于明确的熊市阶段，强制修正日线
        final_res = daily_res.copy()
        if weekly_res['stage'] in [4, 6] and weekly_res['confidence'] > 0.5:
            final_res['stage'] = weekly_res['stage']
            final_res['desc'] += " (受周线级别压制修正)"
            final_res['confidence'] = (daily_res['confidence'] + weekly_res['confidence']) / 2

        logger.info(f"市场阶段分析完成: {index_code} -> 阶段 {final_res['stage']}")
        
        # 添加额外信息
        final_res['index_code'] = index_code
        final_res['daily_stage'] = daily_res['stage']
        final_res['weekly_stage'] = weekly_res['stage']
        final_res['pivot_count'] = len(final_res.get('pivots', []))
        
        return final_res
    
    # --- 保持向后兼容的接口 ---
    
    def detect_market_stage(self, df: pd.DataFrame) -> Dict:
        """
        向后兼容接口：从DataFrame直接识别波浪阶段
        """
        return self._detect_single_frame(df)
