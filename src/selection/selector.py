"""
选股主逻辑模块（Phase 3）
基于波浪阶段和特征得分进行选股，实现行业分散
"""
import pandas as pd
from typing import List, Dict, Optional
from datetime import datetime

from config.settings import SelectionConfig, RESULTS_DIR


class StockSelector:
    """
    股票选择器
    基于特征得分和市场阶段进行选股
    """
    
    def __init__(self):
        """
        初始化选股器
        """
        self.max_stocks = SelectionConfig.MAX_SELECTED_STOCKS
        self.max_per_industry = SelectionConfig.MAX_STOCKS_PER_INDUSTRY
    
    def basic_filter(self, features_df: pd.DataFrame) -> pd.DataFrame:
        """
        基础过滤：排除不符合条件的股票
        
        Args:
            features_df: 特征数据 DataFrame
            
        Returns:
            过滤后的 DataFrame
        """
        # 1. 价格过滤
        config = SelectionConfig.PRICE_SCORE_CONFIG
        filtered = features_df[
            (features_df['close'] >= config['min_price']) &
            (features_df['close'] <= config['max_price'])
        ]
        
        # 2. 换手率过滤
        config_quality = SelectionConfig.QUALITY_SCORE_CONFIG
        filtered = filtered[
            (filtered['turnover_mean'] >= config_quality['min_turnover_avg']) &
            (filtered['turnover_mean'] <= config_quality['max_turnover_avg'])
        ]
        
        # 3. 回撤过滤
        filtered = filtered[
            (filtered['max_drawdown'] >= config['min_drawdown']) &
            (filtered['max_drawdown'] <= config['max_drawdown'])
        ]
        
        return filtered
    
    def diversify_by_industry(self, features_df: pd.DataFrame) -> List[Dict]:
        """
        行业分散选股
        
        Args:
            features_df: 特征数据 DataFrame
            
        Returns:
            选中的股票列表
        """
        selected = []
        industries_count = {}
        
        # 按最终得分排序
        sorted_df = features_df.sort_values('final_score', ascending=False)
        
        for _, row in sorted_df.iterrows():
            industry = row.get('industry', '其他')
            
            # 检查该行业是否已满
            industry_count = industries_count.get(industry, 0)
            
            if industry_count < self.max_per_industry and len(selected) < self.max_stocks:
                selected.append(row.to_dict())
                industries_count[industry] = industry_count + 1
            
            # 检查是否已选满
            if len(selected) >= self.max_stocks:
                break
        
        return selected
    
    def select_stocks(self, 
                     features_df: pd.DataFrame,
                     enable_diversification: bool = True) -> List[Dict]:
        """
        执行选股
        
        Args:
            features_df: 特征数据 DataFrame
            enable_diversification: 是否启用行业分散
            
        Returns:
            选中的股票列表
        """
        if len(features_df) == 0:
            print("没有可用的特征数据")
            return []
        
        print(f"开始选股，候选股票数量: {len(features_df)}")
        
        # 1. 基础过滤
        filtered_df = self.basic_filter(features_df)
        print(f"基础过滤后剩余: {len(filtered_df)} 只")
        
        if len(filtered_df) == 0:
            print("基础过滤后没有符合条件的股票")
            return []
        
        # 2. 行业分散选股
        if enable_diversification:
            selected = self.diversify_by_industry(filtered_df)
        else:
            # 不分散，直接选前N只
            selected = filtered_df.sort_values('final_score', ascending=False).head(self.max_stocks).to_dict('records')
        
        print(f"最终选中: {len(selected)} 只股票")
        
        return selected
    
    def format_selection_result(self, selected_stocks: List[Dict]) -> pd.DataFrame:
        """
        格式化选股结果
        
        Args:
            selected_stocks: 选中的股票列表
            
        Returns:
            格式化后的 DataFrame
        """
        if not selected_stocks:
            return pd.DataFrame()
        
        columns = [
            'ts_code', 'name', 'industry', 'close',
            'ma60', 'turnover_mean', 'correlation',
            'price_position', 'max_drawdown',
            'quality_score', 'price_score', 'final_score'
        ]
        
        result_df = pd.DataFrame(selected_stocks)
        
        # 确保所有列都存在
        for col in columns:
            if col not in result_df.columns:
                result_df[col] = None
        
        result_df = result_df[columns]
        result_df = result_df.sort_values('final_score', ascending=False)
        
        return result_df
    
    def save_selection(self, 
                      result_df: pd.DataFrame,
                      date_str: str = None) -> str:
        """
        保存选股结果
        
        Args:
            result_df: 选股结果 DataFrame
            date_str: 日期字符串
            
        Returns:
            保存路径
        """
        if date_str is None:
            date_str = datetime.now().strftime('%Y%m%d')
        
        filename = RESULTS_DIR / f"selected_stocks_{date_str}.csv"
        result_df.to_csv(filename, index=False, encoding='utf-8-sig')
        print(f"选股结果已保存: {filename}")
        
        return str(filename)
    
    def generate_report(self, selected_stocks: List[Dict], market_stage: int) -> str:
        """
        生成选股报告
        
        Args:
            selected_stocks: 选中的股票列表
            market_stage: 市场阶段
            
        Returns:
            报告文本
        """
        from config.settings import WaveConfig
        
        stage_desc = WaveConfig.STAGE_MAPPING.get(market_stage, "未知")
        
        report = f"""
{'='*60}
波浪驱动选股策略 - 选股报告
{'='*60}

生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
市场阶段: {market_stage} - {stage_desc}
选中数量: {len(selected_stocks)} 只

{'='*60}
推荐股票列表
{'='*60}

"""
        
        for idx, stock in enumerate(selected_stocks, 1):
            report += f"""
股票 {idx}:
  代码: {stock.get('ts_code', 'N/A')}
  名称: {stock.get('name', 'N/A')}
  行业: {stock.get('industry', 'N/A')}
  现价: {stock.get('close', 0):.2f}
  MA60: {stock.get('ma60', 0):.2f}
  换手率均值: {stock.get('turnover_mean', 0):.2f}%
  相关系数: {stock.get('correlation', 0):.2f}
  价格位置: {stock.get('price_position', 0):.2f}
  最大回撤: {stock.get('max_drawdown', 0):.2%}
  质量得分: {stock.get('quality_score', 0):.1f}
  价格得分: {stock.get('price_score', 0):.1f}
  综合得分: {stock.get('final_score', 0):.1f}

"""
        
        report += f"""
{'='*60}
风险提示
{'='*60}
1. 本选股结果基于历史数据和技术分析，不构成投资建议
2. 股市有风险，投资需谨慎
3. 请结合自身风险承受能力做出投资决策
4. 建议在充分研究后，结合基本面分析进行投资

{'='*60}
"""
        
        return report
    
    def save_report(self, report: str, date_str: str = None) -> str:
        """
        保存选股报告
        
        Args:
            report: 报告文本
            date_str: 日期字符串
            
        Returns:
            保存路径
        """
        if date_str is None:
            date_str = datetime.now().strftime('%Y%m%d')
        
        filename = RESULTS_DIR / f"selection_report_{date_str}.txt"
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(report)
        print(f"选股报告已保存: {filename}")
        
        return str(filename)
