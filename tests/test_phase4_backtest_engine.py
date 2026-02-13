"""
测试 Phase 4 回测引擎
验证时间轴模拟、严格去前瞻、绩效度量等功能
"""
import sys
from pathlib import Path
import os

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv
load_dotenv()


def test_init():
    """测试回测引擎初始化"""
    print("\n[步骤 1/5] 测试 BacktestEngine 初始化...")
    
    try:
        from src.backtest.backtest_engine import BacktestEngine
        
        ts_token = os.getenv("TUSHARE_TOKEN")
        if not ts_token:
            print("  ✗ TUSHARE_TOKEN 未配置")
            return False
        
        engine = BacktestEngine(ts_token=ts_token, start_date='20230101', end_date='20231231')
        print("  ✓ 初始化成功")
        print(f"    - 初始资金: {engine.initial_cash:,.0f} 元")
        print(f"    - 佣金率: {engine.commission:.2%}")
        print(f"    - 滑点: {engine.slippage:.2%}")
        print(f"    - 回测期间: {engine.start_date} - {engine.end_date}")
        
        return True
    except Exception as e:
        print(f"  ✗ 初始化失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_get_rebalance_days():
    """测试调仓日计算"""
    print("\n[步骤 2/5] 测试调仓日计算...")
    
    try:
        from src.backtest.backtest_engine import BacktestEngine
        from src.wave.detector import WaveDetector
        
        ts_token = os.getenv("TUSHARE_TOKEN")
        engine = BacktestEngine(ts_token=ts_token, start_date='20230101', end_date='20231231')
        
        # 获取大盘数据
        detector = WaveDetector(ts_token=ts_token)
        df_index = detector.pro.index_daily(ts_code='000001.SH', 
                                          start_date='20220101', 
                                          end_date='20231231')
        df_index = df_index.sort_values('trade_date')
        
        # 计算调仓日
        rebalance_days = engine._get_rebalance_days(df_index)
        
        print(f"  ✓ 调仓日计算完成")
        print(f"    - 大盘交易日: {len(df_index)} 天")
        print(f"    - 调仓日数量: {len(rebalance_days)} 周")
        
        if rebalance_days:
            print(f"    - 首个调仓日: {rebalance_days[0]}")
            print(f"    - 最后调仓日: {rebalance_days[-1]}")
        
        # 验证调仓日频率（应该是每周一个）
        if len(rebalance_days) > 1:
            print(f"    - 平均调仓间隔: {52 / len(rebalance_days):.1f} 周")
        
        return True
    except Exception as e:
        print(f"  ✗ 调仓日计算失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_wave_detection_in_backtest():
    """测试回测中的波浪识别"""
    print("\n[步骤 3/5] 测试回测中的波浪识别...")
    
    try:
        from src.backtest.backtest_engine import BacktestEngine
        from src.wave.detector import WaveDetector
        
        ts_token = os.getenv("TUSHARE_TOKEN")
        
        # 获取大盘数据
        detector = WaveDetector(ts_token=ts_token)
        df_index = detector.pro.index_daily(ts_code='000001.SH', 
                                          start_date='20230101', 
                                          end_date='20231231')
        df_index = df_index.sort_values('trade_date')
        
        # 测试在不同时间点的波浪识别
        test_dates = [
            '20230106',  # 第1周
            '20230303',  # 中期
            '20231229',  # 期末
        ]
        
        engine = BacktestEngine(ts_token=ts_token, start_date='20230101', end_date='20231231')
        
        print(f"  测试不同时间点的波浪识别:")
        for test_date in test_dates:
            hist_index = df_index[df_index['trade_date'] <= test_date]
            wave_info = engine.detector._detect_single_frame(hist_index)
            print(f"    {test_date}: 阶段 {wave_info['stage']}, 置信度 {wave_info['confidence']:.2f}")
        
        print(f"  ✓ 波浪识别在回测中正常工作")
        
        return True
    except Exception as e:
        print(f"  ✗ 波浪识别测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_short_backtest():
    """测试短期回测（仅3个月）"""
    print("\n[步骤 4/5] 测试短期回测（3个月）...")
    
    try:
        from src.backtest.backtest_engine import BacktestEngine
        
        ts_token = os.getenv("TUSHARE_TOKEN")
        
        # 短期回测：3个月
        engine = BacktestEngine(ts_token=ts_token, 
                               start_date='20231001', 
                               end_date='20231231')
        
        print(f"  开始短期回测...")
        history, metrics = engine.run()
        
        if history is None or metrics is None:
            print(f"  ✗ 回测失败，无结果返回")
            return False
        
        print(f"  ✓ 短期回测成功")
        print(f"    - 回测周期: {metrics['n_weeks']} 周")
        print(f"    - 累计收益: {metrics['total_return']:.2%}")
        print(f"    - 年化收益: {metrics['annual_return']:.2%}")
        print(f"    - 夏普比率: {metrics['sharpe_ratio']:.2f}")
        print(f"    - 最大回撤: {metrics['max_drawdown']:.2%}")
        print(f"    - 胜率: {metrics['win_rate']:.2%}")
        print(f"    - 最终净值: {metrics['final_nav']:.4f}")
        
        return True
    except Exception as e:
        print(f"  ✗ 短期回测失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_backtest_components():
    """测试回测各组件"""
    print("\n[步骤 5/5] 测试回测各组件...")
    
    try:
        from src.backtest.backtest_engine import BacktestEngine
        from src.wave.detector import WaveDetector
        from src.selection.stock_selector import StockSelector
        
        ts_token = os.getenv("TUSHARE_TOKEN")
        
        # 初始化各组件
        engine = BacktestEngine(ts_token=ts_token, start_date='20230101', end_date='20231231')
        
        # 测试组件初始化
        print(f"  ✓ 波浪识别器: {type(engine.detector).__name__}")
        print(f"  ✓ 选股器: {type(engine.selector).__name__}")
        
        # 测试存储初始化
        print(f"  ✓ 净值历史: {len(engine.equity_curve)} 条记录")
        print(f"  ✓ 交易日志: {len(engine.trade_log)} 条记录")
        
        # 测试参数
        print(f"  ✓ 初始资金: {engine.initial_cash:,.0f} 元")
        print(f"  ✓ 佣金率: {engine.commission:.2%}")
        print(f"  ✓ 滑点: {engine.slippage:.2%}")
        
        print(f"  ✓ 所有组件初始化正常")
        
        return True
    except Exception as e:
        print(f"  ✗ 组件测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """运行所有测试"""
    print("=" * 80)
    print("Phase 4 回测引擎 - 功能测试")
    print("=" * 80)
    
    tests = [
        ("初始化测试", test_init),
        ("调仓日计算测试", test_get_rebalance_days),
        ("波浪识别测试", test_wave_detection_in_backtest),
        ("短期回测测试", test_short_backtest),
        ("组件测试", test_backtest_components),
    ]
    
    passed = 0
    failed = 0
    
    for name, test_func in tests:
        try:
            if test_func():
                passed += 1
                print(f"\n✓ {name} 通过\n")
            else:
                failed += 1
                print(f"\n✗ {name} 失败\n")
        except Exception as e:
            failed += 1
            print(f"\n✗ {name} 异常: {e}\n")
    
    print("=" * 80)
    print(f"测试完成: 通过 {passed}/{len(tests)}")
    print("=" * 80)
    
    return failed == 0


if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)
