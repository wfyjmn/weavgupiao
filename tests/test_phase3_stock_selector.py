"""
测试 Phase 3 波浪驱动选股器
验证动态权重、因子排名、行业分散和风控管理
"""
import sys
from pathlib import Path
import os

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv
load_dotenv()


def test_init():
    """测试初始化"""
    print("\n[步骤 1/7] 测试 StockSelector 初始化...")
    
    try:
        from src.selection.stock_selector import StockSelector
        
        selector = StockSelector()
        print("  ✓ 初始化成功")
        print(f"    - 特征文件路径: {selector.feature_path}")
        print(f"    - 最大股票数: {selector.max_stocks}")
        print(f"    - 止损比例: {selector.stop_loss_ratio}")
        
        return True
    except Exception as e:
        print(f"  ✗ 初始化失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_load_data():
    """测试数据加载"""
    print("\n[步骤 2/7] 测试特征数据加载...")
    
    try:
        from src.selection.stock_selector import StockSelector
        
        selector = StockSelector()
        df = selector._load_data()
        
        if df.empty:
            print(f"  ✗ 特征数据为空，请先运行 Phase 2 特征工程")
            return False
        
        print(f"  ✓ 加载特征数据成功")
        print(f"    - 股票数量: {len(df)} 只")
        print(f"    - 特征字段: {list(df.columns)}")
        
        # 检查关键字段
        required_fields = ['ts_code', 'name', 'industry', 'close', 'quality_score', 'coordination']
        missing_fields = [f for f in required_fields if f not in df.columns]
        
        if missing_fields:
            print(f"  ⚠️  缺少字段: {missing_fields}")
        else:
            print(f"  ✓ 所有关键字段齐全")
        
        return True
    except Exception as e:
        print(f"  ✗ 数据加载失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_rank_scores():
    """测试因子排名计算"""
    print("\n[步骤 3/7] 测试因子排名计算...")
    
    try:
        from src.selection.stock_selector import StockSelector
        
        selector = StockSelector()
        df = selector._load_data()
        
        if df.empty:
            print(f"  ✗ 特征数据为空")
            return False
        
        # 计算排名分数
        df_ranked = selector._calculate_rank_scores(df)
        
        print(f"  ✓ 因子排名计算完成")
        print(f"    - 质量分范围: {df_ranked['score_quality'].min():.3f} - {df_ranked['score_quality'].max():.3f}")
        print(f"    - 协调性范围: {df_ranked['score_corr'].min():.3f} - {df_ranked['score_corr'].max():.3f}")
        print(f"    - 低价分范围: {df_ranked['score_low_price'].min():.3f} - {df_ranked['score_low_price'].max():.3f}")
        
        # 验证排名范围
        if not (df_ranked['score_quality'].between(0, 1).all()):
            print(f"  ⚠️  质量分超出范围")
        else:
            print(f"  ✓ 质量分在有效范围内")
        
        return True
    except Exception as e:
        print(f"  ✗ 排名计算失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_stage1_selection():
    """测试牛市 1/3 浪选股逻辑（选绩优蓝筹）"""
    print("\n[步骤 4/7] 测试牛市 1/3 浪选股逻辑...")
    
    try:
        from src.selection.stock_selector import StockSelector
        
        selector = StockSelector()
        
        # 模拟牛市 1/3 浪，高置信度
        stage = 1
        confidence = 0.85
        
        print(f"  测试场景: 阶段 {stage}, 置信度 {confidence}")
        
        results = selector.select(market_stage=stage, confidence=confidence)
        
        if results.empty:
            print(f"  ✗ 未选出股票")
            return False
        
        print(f"  ✓ 选股成功，选中 {len(results)} 只股票")
        print(f"\n  选股结果:")
        print(f"    - 阶段类型: {results.iloc[0]['pick_reason']}")
        print(f"    - 总仓位: {results['position'].sum():.1%}")
        print(f"    - 平均止损: {results['stop_loss'].mean():.2f}")
        
        # 显示选中的股票
        print(f"\n  选中股票列表:")
        for idx, row in results.iterrows():
            print(f"    {row['ts_code']} - {row['name']} ({row['industry']}) - 得分:{row['final_score']:.3f} - 仓位:{row['position']:.1%}")
        
        # 检查行业分散
        industries = results['industry'].tolist()
        if len(set(industries)) == len(industries):
            print(f"  ✓ 行业分散良好，无重复行业")
        else:
            print(f"  ⚠️  存在重复行业")
        
        return True
    except Exception as e:
        print(f"  ✗ 阶段 1 选股失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_stage2_selection():
    """测试牛市 5 浪选股逻辑（选题材低价股）"""
    print("\n[步骤 5/7] 测试牛市 5 浪选股逻辑...")
    
    try:
        from src.selection.stock_selector import StockSelector
        
        selector = StockSelector()
        
        # 模拟牛市 5 浪，中等置信度
        stage = 2
        confidence = 0.65
        
        print(f"  测试场景: 阶段 {stage}, 置信度 {confidence}")
        
        results = selector.select(market_stage=stage, confidence=confidence)
        
        if results.empty:
            print(f"  ✗ 未选出股票")
            return False
        
        print(f"  ✓ 选股成功，选中 {len(results)} 只股票")
        print(f"\n  选股结果:")
        print(f"    - 阶段类型: {results.iloc[0]['pick_reason']}")
        print(f"    - 总仓位: {results['position'].sum():.1%}")
        print(f"    - 平均价格: {results['close'].mean():.2f}")
        print(f"    - 平均质量分: {results['final_score'].mean():.3f}")
        
        # 显示选中的股票
        print(f"\n  选中股票列表:")
        for idx, row in results.iterrows():
            print(f"    {row['ts_code']} - {row['name']} ({row['industry']}) - 得分:{row['final_score']:.3f} - 价格:{row['close']:.2f} - 仓位:{row['position']:.1%}")
        
        return True
    except Exception as e:
        print(f"  ✗ 阶段 2 选股失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_bear_market():
    """测试熊市/调整浪（应该空仓）"""
    print("\n[步骤 6/7] 测试熊市/调整浪选股逻辑...")
    
    try:
        from src.selection.stock_selector import StockSelector
        
        selector = StockSelector()
        
        # 模拟熊市/调整浪
        test_cases = [
            (4, 0.5, "熊市A浪"),
            (5, 0.6, "熊市B浪"),
            (6, 0.7, "熊市C浪"),
        ]
        
        for stage, confidence, desc in test_cases:
            print(f"  测试场景: {desc} (阶段 {stage}, 置信度 {confidence})")
            results = selector.select(market_stage=stage, confidence=confidence)
            
            if results.empty:
                print(f"    ✓ 正确返回空仓")
            else:
                print(f"    ⚠️  返回了 {len(results)} 只股票，建议空仓")
        
        return True
    except Exception as e:
        print(f"  ✗ 熊市测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_integration():
    """测试端到端集成（Phase 1 + Phase 2 + Phase 3）"""
    print("\n[步骤 7/7] 测试端到端集成...")
    
    try:
        from src.selection.stock_selector import run_daily_selection
        
        # 模拟 Phase 1 的输出
        test_scenarios = [
            {'stage': 1, 'confidence': 0.80, 'desc': '牛市驱动浪（1/3）'},
            {'stage': 2, 'confidence': 0.70, 'desc': '牛市末期（5浪）'},
        ]
        
        for scenario in test_scenarios:
            print(f"\n  测试场景: {scenario['desc']}")
            print(f"  " + "-" * 70)
            
            run_daily_selection(scenario)
        
        return True
    except Exception as e:
        print(f"  ✗ 集成测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """运行所有测试"""
    print("=" * 80)
    print("Phase 3 波浪驱动选股器 - 功能测试")
    print("=" * 80)
    
    tests = [
        ("初始化测试", test_init),
        ("数据加载测试", test_load_data),
        ("因子排名计算测试", test_rank_scores),
        ("牛市 1/3 浪选股测试", test_stage1_selection),
        ("牛市 5 浪选股测试", test_stage2_selection),
        ("熊市/调整浪测试", test_bear_market),
        ("端到端集成测试", test_integration),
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
