"""
回测运行入口（Phase 4）
整合数据准备、回测引擎、绩效分析，提供完整回测流程
"""
from typing import Optional, Dict
from pathlib import Path

from src.backtest.preparer import BacktestDataPreparer
from src.backtest.engine import BacktestEngine
from src.backtest.analyzer import PerformanceAnalyzer
from config.settings import BacktestConfig, RESULTS_DIR


class BacktestRunner:
    """
    回测运行器
    整合数据准备、回测执行、绩效分析的完整流程
    """
    
    def __init__(self, token: Optional[str] = None):
        """
        初始化回测运行器
        
        Args:
            token: Tushare API Token
        """
        self.preparer = BacktestDataPreparer(token)
        self.engine = BacktestEngine()
        self.analyzer = PerformanceAnalyzer()
    
    def run(self,
            start_date: str = None,
            end_date: str = None,
            max_stocks: int = None,
            use_cached_data: bool = False) -> Dict:
        """
        运行完整回测流程
        
        Args:
            start_date: 开始日期
            end_date: 结束日期
            max_stocks: 最多处理股票数（用于测试）
            use_cached_data: 是否使用缓存数据
            
        Returns:
            回测结果字典
        """
        print("=" * 80)
        print("波浪驱动选股策略 - 回测系统")
        print("=" * 80)
        
        # Step 1: 准备数据
        if use_cached_data:
            print("\n尝试加载缓存数据...")
            backtest_data = self.preparer.load_backtest_data(
                f"backtest_data_{BacktestConfig.START_DATE.replace('-', '')}_{BacktestConfig.END_DATE.replace('-', '')}.pkl"
            )
            if backtest_data is None:
                use_cached_data = False
        
        if not use_cached_data:
            print("\n[步骤 1/4] 准备回测数据...")
            backtest_data = self.preparer.prepare_backtest_data(
                start_date=start_date,
                end_date=end_date,
                max_stocks=max_stocks
            )
            
            # 保存数据
            self.preparer.save_backtest_data(backtest_data)
        
        # Step 2: 执行回测
        print("\n[步骤 2/4] 执行回测...")
        backtest_df = self.engine.run_backtest(backtest_data)
        
        # 保存回测结果
        nav_file = RESULTS_DIR / "backtest_nav.csv"
        backtest_df.to_csv(nav_file, index=False, encoding='utf-8-sig')
        print(f"回测净值已保存: {nav_file}")
        
        # Step 3: 绩效分析
        print("\n[步骤 3/4] 绩效分析...")
        analysis_results = self.analyzer.analyze(backtest_df)
        
        # Step 4: 生成摘要
        print("\n[步骤 4/4] 生成摘要...")
        self.print_summary(backtest_data, analysis_results)
        
        print("\n" + "=" * 80)
        print("回测流程完成！")
        print("=" * 80)
        
        return {
            'backtest_data': backtest_data,
            'backtest_df': backtest_df,
            'analysis_results': analysis_results
        }
    
    def print_summary(self, 
                     backtest_data: Dict, 
                     analysis_results: Dict):
        """
        打印回测摘要
        
        Args:
            backtest_data: 回测数据
            analysis_results: 分析结果
        """
        print("\n" + "=" * 80)
        print("回测摘要")
        print("=" * 80)
        
        print(f"\n回测时间范围: {backtest_data['start_date']} - {backtest_data['end_date']}")
        print(f"股票池数量: {len(backtest_data['stock_data'])} 只")
        print(f"交易天数: {analysis_results['metrics']['n_days']} 天")
        
        metrics = analysis_results['metrics']
        print(f"\n收益表现:")
        print(f"  总收益率: {metrics['total_return']*100:.2f}%")
        print(f"  年化收益率: {metrics['annual_return']*100:.2f}%")
        
        print(f"\n风险指标:")
        print(f"  年化波动率: {metrics['annual_volatility']*100:.2f}%")
        print(f"  最大回撤: {metrics['max_drawdown']*100:.2f}%")
        
        print(f"\n风险调整收益:")
        print(f"  夏普比率: {metrics['sharpe_ratio']:.2f}")
        print(f"  卡尔玛比率: {metrics['calmar_ratio']:.2f}")
        
        print(f"\n交易统计:")
        print(f"  胜率: {metrics['win_rate']*100:.2f}%")
        print(f"  盈亏比: {metrics['profit_loss_ratio']:.2f}")
        
        print(f"\n输出文件:")
        print(f"  净值数据: {RESULTS_DIR}/backtest_nav.csv")
        print(f"  净值曲线: {analysis_results['equity_curve_path']}")
        print(f"  阶段分布: {analysis_results['stage_dist_path']}")
        print(f"  绩效报告: {analysis_results['report_path']}")
        
        print("=" * 80)


if __name__ == "__main__":
    # 测试回测流程（小规模）
    runner = BacktestRunner()
    
    result = runner.run(
        start_date="2023-01-01",
        end_date="2024-12-31",
        max_stocks=50,  # 测试模式下只处理50只股票
        use_cached_data=False
    )
    
    print("\n回测测试完成！")
