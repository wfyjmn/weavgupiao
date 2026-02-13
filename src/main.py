"""
波浪驱动选股策略系统 - 命令行主入口
提供每日选股、回测等功能
"""
import argparse
import sys
import os

# 添加项目根目录到 Python 路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.selection.scheduler import SelectionScheduler
from src.backtest.runner import BacktestRunner
from config.settings import TUSHARE_TOKEN


def run_daily_selection(args):
    """
    执行每日选股
    
    Args:
        args: 命令行参数
    """
    print("\n" + "="*80)
    print("模式：每日选股")
    print("="*80 + "\n")
    
    # 检查 Token
    if TUSHARE_TOKEN == "your_tushare_token_here":
        print("错误：请先在 config/settings.py 中设置 TUSHARE_TOKEN")
        return
    
    scheduler = SelectionScheduler()
    
    # 执行选股
    max_stocks = args.max_stocks if args.test else None
    result = scheduler.run_daily_selection(
        max_stocks=max_stocks,
        enable_diversification=not args.no_diversification
    )
    
    # 打印摘要
    scheduler.print_summary(result)


def run_backtest(args):
    """
    执行回测
    
    Args:
        args: 命令行参数
    """
    print("\n" + "="*80)
    print("模式：策略回测")
    print("="*80 + "\n")
    
    # 检查 Token
    if TUSHARE_TOKEN == "your_tushare_token_here":
        print("错误：请先在 config/settings.py 中设置 TUSHARE_TOKEN")
        return
    
    runner = BacktestRunner()
    
    # 执行回测
    result = runner.run(
        start_date=args.start_date,
        end_date=args.end_date,
        max_stocks=args.max_stocks if args.test else None,
        use_cached_data=args.cache
    )


def analyze_market(args):
    """
    分析市场波浪阶段
    
    Args:
        args: 命令行参数
    """
    print("\n" + "="*80)
    print("模式：市场阶段分析")
    print("="*80 + "\n")
    
    # 检查 Token
    if TUSHARE_TOKEN == "your_tushare_token_here":
        print("错误：请先在 config/settings.py 中设置 TUSHARE_TOKEN")
        return
    
    from src.wave.detector import WaveDetector
    from src.features.fetcher import DataFetcher
    from config.settings import DEFAULT_INDEX_CODE
    
    fetcher = DataFetcher()
    detector = WaveDetector()
    
    # 获取指数数据
    end_date = args.end_date or "20241231"
    start_date = args.start_date or "20200101"
    
    print(f"分析指数: {args.index or DEFAULT_INDEX_CODE}")
    print(f"时间范围: {start_date} - {end_date}\n")
    
    df_index = fetcher.get_index_data(args.index or DEFAULT_INDEX_CODE, start_date, end_date)
    market_info = detector.detect_market_stage(df_index)
    
    # 打印结果
    print(f"市场阶段: {market_info['stage']}")
    print(f"阶段描述: {market_info['desc']}")
    print(f"置信度: {market_info['confidence']:.2f}")
    print(f"牛市环境: {'是' if market_info['is_bullish'] else '否'}")
    
    # 显示转折点
    pivots = market_info['pivots']
    print(f"\n关键转折点数量: {len(pivots)}")
    print("\n最近5个转折点:")
    for p in pivots[-5:]:
        date = df_index.iloc[p[0]]['trade_date']
        print(f"  日期: {date}, 价格: {p[1]:.2f}, 类型: {p[2]}")


def main():
    """
    主函数
    """
    parser = argparse.ArgumentParser(
        description='波浪驱动选股策略系统',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 每日选股
  python main.py --mode daily
  
  # 快速测试（只处理少量股票）
  python main.py --mode daily --test --max-stocks 20
  
  # 执行回测
  python main.py --mode backtest --start-date 2023-01-01 --end-date 2024-12-31
  
  # 使用缓存数据回测
  python main.py --mode backtest --cache
  
  # 分析市场阶段
  python main.py --mode analyze --index 000001.SH
        """
    )
    
    # 子命令
    subparsers = parser.add_subparsers(dest='mode', help='运行模式')
    
    # 每日选股模式
    daily_parser = subparsers.add_parser('daily', help='执行每日选股')
    daily_parser.add_argument('--test', action='store_true', help='测试模式（只处理少量股票）')
    daily_parser.add_argument('--max-stocks', type=int, help='最多处理股票数')
    daily_parser.add_argument('--no-diversification', action='store_true', help='不使用行业分散')
    
    # 回测模式
    backtest_parser = subparsers.add_parser('backtest', help='执行策略回测')
    backtest_parser.add_argument('--start-date', type=str, help='开始日期（YYYY-MM-DD）')
    backtest_parser.add_argument('--end-date', type=str, help='结束日期（YYYY-MM-DD）')
    backtest_parser.add_argument('--test', action='store_true', help='测试模式')
    backtest_parser.add_argument('--max-stocks', type=int, help='最多处理股票数')
    backtest_parser.add_argument('--cache', action='store_true', help='使用缓存数据')
    
    # 市场分析模式
    analyze_parser = subparsers.add_parser('analyze', help='分析市场波浪阶段')
    analyze_parser.add_argument('--index', type=str, help='指数代码（如 000001.SH）')
    analyze_parser.add_argument('--start-date', type=str, help='开始日期（YYYYMMDD）')
    analyze_parser.add_argument('--end-date', type=str, help='结束日期（YYYYMMDD）')
    
    args = parser.parse_args()
    
    # 检查模式
    if args.mode is None:
        parser.print_help()
        return
    
    # 执行对应模式
    if args.mode == 'daily':
        run_daily_selection(args)
    elif args.mode == 'backtest':
        run_backtest(args)
    elif args.mode == 'analyze':
        analyze_market(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
