"""
定时任务模块（Phase 3）
封装每日选股流程，支持定时执行
"""
from datetime import datetime
from typing import Optional

from src.features.pipeline import FeaturePipeline
from src.selection.selector import StockSelector


class SelectionScheduler:
    """
    选股任务调度器
    整合特征计算和选股逻辑，支持定时执行
    """
    
    def __init__(self, token: Optional[str] = None):
        """
        初始化调度器
        
        Args:
            token: Tushare API Token
        """
        self.pipeline = FeaturePipeline(token)
        self.selector = StockSelector()
    
    def run_daily_selection(self, 
                           max_stocks: int = None,
                           enable_diversification: bool = True) -> dict:
        """
        执行每日选股流程
        
        Args:
            max_stocks: 最多处理股票数（用于测试）
            enable_diversification: 是否启用行业分散
            
        Returns:
            {
                'market_info': dict,      # 市场阶段信息
                'features_df': DataFrame, # 特征数据
                'selected_stocks': list,  # 选中的股票
                'result_df': DataFrame,   # 格式化结果
                'report': str             # 选股报告
            }
        """
        print("=" * 80)
        print("波浪驱动选股策略 - 每日选股流程")
        print("=" * 80)
        print(f"执行时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 80)
        
        # Step 1: 计算特征
        print("\n[Step 1/3] 计算个股特征...")
        features_df = self.pipeline.compute_all_stocks_features(max_stocks=max_stocks)
        
        if len(features_df) == 0:
            print("没有生成任何特征数据，选股终止")
            return {
                'success': False,
                'message': '没有可用的特征数据'
            }
        
        # 保存特征
        date_str = datetime.now().strftime('%Y%m%d')
        self.pipeline.save_features(features_df, date_str)
        
        # Step 2: 执行选股
        print("\n[Step 2/3] 执行选股...")
        selected_stocks = self.selector.select_stocks(
            features_df, 
            enable_diversification=enable_diversification
        )
        
        if len(selected_stocks) == 0:
            print("没有选中任何股票")
            return {
                'success': False,
                'message': '没有符合条件的股票'
            }
        
        # 格式化结果
        result_df = self.selector.format_selection_result(selected_stocks)
        
        # Step 3: 生成报告
        print("\n[Step 3/3] 生成选股报告...")
        market_stage = features_df['market_stage'].iloc[0] if 'market_stage' in features_df.columns else 0
        report = self.selector.generate_report(selected_stocks, market_stage)
        
        # 保存结果
        self.selector.save_selection(result_df, date_str)
        self.selector.save_report(report, date_str)
        
        # 打印结果摘要
        print("\n" + "=" * 80)
        print("选股结果摘要")
        print("=" * 80)
        print(result_df.to_string(index=False))
        print("=" * 80)
        print("\n" + report)
        
        # 返回完整结果
        return {
            'success': True,
            'market_info': {
                'stage': market_stage,
                'date': date_str
            },
            'features_df': features_df,
            'selected_stocks': selected_stocks,
            'result_df': result_df,
            'report': report
        }
    
    def quick_select(self, 
                    max_stocks: int = 100,
                    enable_diversification: bool = True) -> dict:
        """
        快速选股（用于测试，只处理少量股票）
        
        Args:
            max_stocks: 最多处理股票数
            enable_diversification: 是否启用行业分散
            
        Returns:
            选股结果
        """
        print("快速选股模式（测试用）")
        print(f"最多处理 {max_stocks} 只股票")
        
        return self.run_daily_selection(
            max_stocks=max_stocks,
            enable_diversification=enable_diversification
        )
    
    def print_summary(self, result: dict):
        """
        打印选股结果摘要
        
        Args:
            result: 选股结果字典
        """
        if not result.get('success'):
            print(f"选股失败: {result.get('message', '未知错误')}")
            return
        
        market_info = result.get('market_info', {})
        selected = result.get('selected_stocks', [])
        
        print("\n" + "=" * 60)
        print("选股完成 - 结果摘要")
        print("=" * 60)
        print(f"市场阶段: {market_info.get('stage', 'N/A')}")
        print(f"选中股票: {len(selected)} 只")
        
        for idx, stock in enumerate(selected, 1):
            print(f"\n  股票 {idx}:")
            print(f"    代码: {stock.get('ts_code', 'N/A')}")
            print(f"    名称: {stock.get('name', 'N/A')}")
            print(f"    得分: {stock.get('final_score', 0):.1f}")
        
        print("=" * 60)


if __name__ == "__main__":
    # 测试选股流程
    scheduler = SelectionScheduler()
    result = scheduler.quick_select(max_stocks=20)
    scheduler.print_summary(result)
