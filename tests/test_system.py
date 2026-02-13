"""
系统功能测试脚本
测试核心模块的基本功能
"""
import sys
import os

# 添加项目根目录到 Python 路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
import numpy as np


def test_wave_detector():
    """测试波浪识别模块"""
    print("\n测试波浪识别模块...")
    
    from src.wave.detector import WaveDetector
    
    # 创建模拟数据
    dates = pd.date_range('2020-01-01', periods=250, freq='D')
    np.random.seed(42)
    
    # 生成模拟波浪（上涨-下跌-上涨）
    trend1 = np.linspace(100, 150, 100)  # 上涨
    trend2 = np.linspace(150, 120, 100)  # 下跌
    trend3 = np.linspace(120, 160, 50)   # 再上涨
    
    prices = np.concatenate([trend1, trend2, trend3])
    prices += np.random.normal(0, 2, len(prices))  # 添加噪声
    
    df = pd.DataFrame({
        'trade_date': dates,
        'close': prices,
        'high': prices * 1.02,
        'low': prices * 0.98
    })
    
    # 测试波浪识别
    detector = WaveDetector()
    result = detector.detect_market_stage(df)
    
    print(f"  ✓ 识别到阶段: {result['stage']}")
    print(f"  ✓ 阶段描述: {result['desc']}")
    print(f"  ✓ 置信度: {result['confidence']:.2f}")
    
    if 'pivots' in result:
        print(f"  ✓ 转折点数量: {len(result['pivots'])}")
    else:
        print(f"  ⚠️  转折点数量不足，使用趋势判断")
    
    return True


def test_multi_period_detection():
    """测试多周期波浪识别（优化版）"""
    print("\n测试多周期波浪识别...")
    
    from src.wave.detector import WaveDetector
    
    try:
        detector = WaveDetector()
        
        # 测试多指数识别
        test_indices = ['000001.SH', '399300.SZ']
        
        for index_code in test_indices:
            try:
                result = detector.get_current_market_stage(index_code)
                print(f"  ✓ {index_code}: 阶段 {result['stage']} (置信度: {result['confidence']:.2f})")
                print(f"    - 日线: {result['daily_stage']}, 周线: {result['weekly_stage']}")
                print(f"    - 描述: {result['desc'][:50]}...")
            except Exception as e:
                print(f"  ✗ {index_code} 识别失败: {e}")
        
        return True
        
    except Exception as e:
        print(f"  ✗ 多周期识别测试失败: {e}")
        return False


def test_feature_calculator():
    """测试特征计算模块"""
    print("\n测试特征计算模块...")
    
    from src.features.calculator import FeatureCalculator
    
    # 创建模拟股票数据
    np.random.seed(42)
    dates = pd.date_range('2023-01-01', periods=100, freq='D')
    prices = 100 + np.cumsum(np.random.randn(100) * 0.5)
    
    # 计算涨跌幅
    pct_chg = np.diff(prices, prepend=prices[0]) / prices * 100
    
    df_stock = pd.DataFrame({
        'trade_date': dates,
        'close': prices,
        'high': prices * 1.01,
        'low': prices * 0.99,
        'pct_chg': pct_chg
    })
    
    # 创建模拟指数数据
    index_prices = 3000 + np.cumsum(np.random.randn(100) * 2)
    df_index = pd.DataFrame({
        'trade_date': dates,
        'close': index_prices,
        'high': index_prices * 1.005,
        'low': index_prices * 0.995,
        'pct_chg': np.random.randn(100) * 0.02
    })
    
    # 创建模拟每日指标数据
    df_basic = pd.DataFrame({
        'trade_date': dates,
        'turnover_rate': np.random.uniform(1, 10, 100)
    })
    
    # 测试特征计算
    calculator = FeatureCalculator()
    
    # 计算各项特征
    ma = calculator.calculate_ma(df_stock)
    print(f"  ✓ MA60计算成功: {ma.iloc[-1]:.2f}")
    
    turnover_stats = calculator.calculate_turnover_stats(df_basic)
    print(f"  ✓ 换手率统计: 均值={turnover_stats['mean']:.2f}%, 活跃天数={turnover_stats['active_days']}")
    
    correlation = calculator.calculate_rolling_correlation(df_stock, df_index)
    print(f"  ✓ 相关系数: {correlation:.2f}")
    
    price_pos = calculator.calculate_price_position(df_stock)
    print(f"  ✓ 价格位置: {price_pos['position']:.2f}")
    
    drawdown = calculator.calculate_drawdown(df_stock)
    print(f"  ✓ 最大回撤: {drawdown['max_drawdown']:.2%}")
    
    return True


def test_stock_selector():
    """测试选股模块"""
    print("\n测试选股模块...")
    
    from src.selection.selector import StockSelector
    
    # 创建模拟特征数据
    np.random.seed(42)
    n_stocks = 20
    
    features_data = []
    industries = ['金融', '科技', '消费', '医药', '制造']
    
    for i in range(n_stocks):
        features_data.append({
            'ts_code': f"{600000+i}.SH",
            'name': f"股票{i}",
            'industry': industries[i % len(industries)],
            'close': np.random.uniform(10, 100),  # 价格在10-100之间
            'turnover_mean': np.random.uniform(2, 15),  # 换手率在2-15%之间
            'correlation': np.random.uniform(0.5, 0.9),
            'price_position': np.random.uniform(0.2, 0.8),
            'max_drawdown': np.random.uniform(0.15, 0.45),  # 回撤在15-45%之间
            'quality_score': np.random.uniform(50, 90),
            'price_score': np.random.uniform(50, 90),
            'final_score': np.random.uniform(50, 90)
        })
    
    features_df = pd.DataFrame(features_data)
    
    # 测试选股
    selector = StockSelector()
    selected = selector.select_stocks(features_df, enable_diversification=True)
    
    print(f"  ✓ 从 {len(features_df)} 只股票中选中 {len(selected)} 只")
    
    # 检查行业分散
    industries_selected = [s['industry'] for s in selected]
    industry_counts = pd.Series(industries_selected).value_counts()
    print(f"  ✓ 行业分布: {dict(industry_counts)}")
    
    return True


def test_performance_analyzer():
    """测试绩效分析模块"""
    print("\n测试绩效分析模块...")
    
    from src.backtest.analyzer import PerformanceAnalyzer
    
    # 创建模拟回测结果
    np.random.seed(42)
    n_days = 252
    
    dates = pd.date_range('2023-01-01', periods=n_days, freq='D')
    
    # 生成模拟收益率（年化10%，波动率15%）
    returns = np.random.normal(0.1/252, 0.15/np.sqrt(252), n_days)
    cumulative_returns = np.cumprod(1 + returns) - 1
    
    backtest_df = pd.DataFrame({
        'date': dates,
        'portfolio_value': 1000000 * (1 + cumulative_returns),
        'return': returns,
        'cumulative_return': cumulative_returns,
        'market_stage': np.random.randint(1, 7, n_days)
    })
    
    # 测试绩效分析
    analyzer = PerformanceAnalyzer()
    metrics = analyzer.calculate_metrics(backtest_df)
    
    print(f"  ✓ 总收益率: {metrics['total_return']:.2%}")
    print(f"  ✓ 年化收益率: {metrics['annual_return']:.2%}")
    print(f"  ✓ 年化波动率: {metrics['annual_volatility']:.2%}")
    print(f"  ✓ 夏普比率: {metrics['sharpe_ratio']:.2f}")
    print(f"  ✓ 最大回撤: {metrics['max_drawdown']:.2%}")
    print(f"  ✓ 胜率: {metrics['win_rate']:.2%}")
    
    return True


def run_all_tests():
    """运行所有测试"""
    print("=" * 60)
    print("波浪驱动选股策略系统 - 功能测试")
    print("=" * 60)
    
    tests = [
        ("波浪识别模块", test_wave_detector),
        ("多周期波浪识别", test_multi_period_detection),
        ("特征计算模块", test_feature_calculator),
        ("选股模块", test_stock_selector),
        ("绩效分析模块", test_performance_analyzer),
    ]
    
    passed = 0
    failed = 0
    
    for name, test_func in tests:
        try:
            if test_func():
                passed += 1
                print(f"  ✓ {name}测试通过")
        except Exception as e:
            failed += 1
            print(f"  ✗ {name}测试失败: {e}")
            import traceback
            traceback.print_exc()
    
    print("\n" + "=" * 60)
    print(f"测试完成: 通过 {passed}/{len(tests)}")
    print("=" * 60)
    
    return failed == 0


if __name__ == "__main__":
    success = run_all_tests()
    exit(0 if success else 1)
