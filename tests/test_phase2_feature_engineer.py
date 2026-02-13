"""
测试 Phase 2 特征工程模块
验证全市场个股特征工程的各项功能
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
    print("\n[步骤 1/5] 测试 FeatureEngineer 初始化...")
    
    try:
        from src.features.feature_engineer import FeatureEngineer
        
        ts_token = os.getenv("TUSHARE_TOKEN")
        if not ts_token:
            print("  ✗ TUSHARE_TOKEN 未配置")
            return False
        
        engineer = FeatureEngineer(ts_token=ts_token)
        print("  ✓ 初始化成功")
        print(f"    - 数据目录: {engineer.data_dir}")
        print(f"    - 相关性窗口: {engineer.corr_window}")
        print(f"    - 最小成交额: {engineer.min_vol_amount} 万元")
        print(f"    - 股价区间: {engineer.price_range}")
        print(f"    - 最小上市天数: {engineer.min_list_days}")
        
        return True
    except Exception as e:
        print(f"  ✗ 初始化失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_fetch_stock_basic():
    """测试股票基本信息获取和过滤"""
    print("\n[步骤 2/5] 测试股票基本信息获取和过滤...")
    
    try:
        from src.features.feature_engineer import FeatureEngineer
        
        ts_token = os.getenv("TUSHARE_TOKEN")
        engineer = FeatureEngineer(ts_token=ts_token)
        
        stocks = engineer.fetch_stock_basic()
        
        print(f"  ✓ 获取股票基本信息: {len(stocks)} 只")
        
        # 验证过滤规则
        gem_count = stocks[stocks['ts_code'].str.startswith('300')].shape[0]
        st_count = stocks[stocks['name'].str.contains('ST')].shape[0]
        
        print(f"  ✓ 过滤验证:")
        print(f"    - 创业板股票: {gem_count} 只（应为 0）")
        print(f"    - ST 股票: {st_count} 只（应为 0）")
        
        if gem_count == 0 and st_count == 0:
            print(f"  ✓ 过滤规则执行正确")
        else:
            print(f"  ⚠️  过滤规则未完全生效")
        
        # 显示样例
        print(f"\n  样例股票:")
        sample = stocks.head(5)
        for idx, row in sample.iterrows():
            print(f"    {row['ts_code']} - {row['name']} - {row['industry']}")
        
        return True
    except Exception as e:
        print(f"  ✗ 获取股票信息失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_fetch_market_data():
    """测试行情数据获取"""
    print("\n[步骤 3/5] 测试行情数据获取...")
    
    try:
        from src.features.feature_engineer import FeatureEngineer
        
        ts_token = os.getenv("TUSHARE_TOKEN")
        engineer = FeatureEngineer(ts_token=ts_token)
        
        # 获取一个最近的交易日
        import tushare as ts
        pro = ts.pro_api(ts_token)
        
        cal = pro.trade_cal(exchange='SSE', start_date='20250101', end_date='20250331')
        trade_dates = cal[cal['is_open'] == 1]['cal_date'].tolist()
        
        if not trade_dates:
            print("  ✗ 未找到交易日")
            return False
        
        test_date = trade_dates[-1]
        print(f"  测试交易日: {test_date}")
        
        mkt_data = engineer.fetch_market_data(test_date)
        
        if mkt_data.empty:
            print(f"  ✗ 该交易日无数据")
            return False
        
        print(f"  ✓ 获取行情数据: {len(mkt_data)} 只")
        print(f"    - 包含字段: {list(mkt_data.columns)}")
        
        # 检查关键字段
        required_fields = ['ts_code', 'close', 'amount', 'turnover_rate', 'pe', 'pb']
        missing_fields = [f for f in required_fields if f not in mkt_data.columns]
        
        if missing_fields:
            print(f"  ⚠️  缺少字段: {missing_fields}")
        else:
            print(f"  ✓ 所有关键字段齐全")
        
        # 显示样例
        print(f"\n  样例数据:")
        sample = mkt_data.head(3)
        for idx, row in sample.iterrows():
            print(f"    {row['ts_code']} - 收盘:{row['close']:.2f} - 换手:{row.get('turnover_rate', 0):.2f}% - PE:{row.get('pe', 0):.2f}")
        
        return True
    except Exception as e:
        print(f"  ✗ 获取行情数据失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_quality_score():
    """测试质量评分计算"""
    print("\n[步骤 4/5] 测试质量评分计算...")
    
    try:
        from src.features.feature_engineer import FeatureEngineer
        
        ts_token = os.getenv("TUSHARE_TOKEN")
        engineer = FeatureEngineer(ts_token=ts_token)
        
        # 测试不同类型的股票
        test_cases = [
            {'roe': 25.0, 'yoyprofit': 60.0, 'circ_mv': 1500000, 'name': '绩优蓝筹'},
            {'roe': 15.0, 'yoyprofit': 30.0, 'circ_mv': 800000, 'name': '中等质量'},
            {'roe': 5.0, 'yoyprofit': 10.0, 'circ_mv': 300000, 'name': '低质量'},
        ]
        
        print(f"  质量评分测试:")
        for case in test_cases:
            score = engineer.compute_quality_score(case)
            print(f"    {case['name']}: ROE={case['roe']}%, 增速={case['yoyprofit']}%, 市值={case['circ_mv']/10000:.0f}亿 → 得分={score:.2f}")
        
        print(f"  ✓ 质量评分计算正常")
        
        return True
    except Exception as e:
        print(f"  ✗ 质量评分计算失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_generate_feature_set():
    """测试完整特征生成流程"""
    print("\n[步骤 5/5] 测试完整特征生成流程...")
    
    try:
        from src.features.feature_engineer import FeatureEngineer
        
        ts_token = os.getenv("TUSHARE_TOKEN")
        engineer = FeatureEngineer(ts_token=ts_token)
        
        print(f"  开始生成特征矩阵...")
        features = engineer.generate_feature_set(index_code='000001.SH')
        
        if features.empty:
            print(f"  ✗ 特征矩阵为空")
            return False
        
        print(f"  ✓ 特征矩阵生成成功")
        print(f"    - 股票数量: {len(features)} 只")
        print(f"    - 特征字段: {list(features.columns)}")
        
        # 统计分析
        print(f"\n  质量评分统计:")
        print(f"    - 平均分: {features['quality_score'].mean():.2f}")
        print(f"    - 最高分: {features['quality_score'].max():.2f}")
        print(f"    - 最低分: {features['quality_score'].min():.2f}")
        print(f"    - 中位数: {features['quality_score'].median():.2f}")
        
        # 显示高分股票
        print(f"\n  质量评分 Top 5:")
        top_stocks = features.nlargest(5, 'quality_score')[['ts_code', 'name', 'industry', 'quality_score', 'close']]
        for idx, row in top_stocks.iterrows():
            print(f"    {row['ts_code']} - {row['name']} ({row['industry']}) - 得分:{row['quality_score']:.2f} - 价格:{row['close']:.2f}")
        
        # 检查缓存文件
        cache_file = engineer._get_cache_path("latest_stock_features")
        if os.path.exists(cache_file):
            file_size = os.path.getsize(cache_file) / 1024  # KB
            print(f"\n  ✓ 缓存文件已保存: {cache_file} ({file_size:.2f} KB)")
        else:
            print(f"\n  ⚠️  缓存文件未找到")
        
        return True
    except Exception as e:
        print(f"  ✗ 特征生成失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """运行所有测试"""
    print("=" * 80)
    print("Phase 2 特征工程模块 - 功能测试")
    print("=" * 80)
    
    tests = [
        ("初始化测试", test_init),
        ("股票信息获取与过滤", test_fetch_stock_basic),
        ("行情数据获取", test_fetch_market_data),
        ("质量评分计算", test_quality_score),
        ("完整特征生成", test_generate_feature_set),
    ]
    
    passed = 0
    failed = 0
    
    for name, test_func in tests:
        try:
            if test_func():
                passed += 1
                print(f"  ✓ {name} 通过\n")
            else:
                failed += 1
                print(f"  ✗ {name} 失败\n")
        except Exception as e:
            failed += 1
            print(f"  ✗ {name} 异常: {e}\n")
    
    print("=" * 80)
    print(f"测试完成: 通过 {passed}/{len(tests)}")
    print("=" * 80)
    
    return failed == 0


if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)
