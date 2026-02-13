"""
验证 Phase 1 功能：数据获取和过滤规则
测试股票池过滤、波浪识别等功能
"""
import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.features.fetcher import DataFetcher
from src.wave.detector import WaveDetector

# 配置区域
INDEX_CODE = '000001.SH'  # 上证指数作为大盘参考
START_DATE = '20220101'
END_DATE = '20250301'

def main():
    print("=" * 80)
    print("波浪驱动选股策略 - Phase 1 验证")
    print("=" * 80)
    
    # 1. 初始化
    print("\n[步骤 1/4] 初始化数据获取器和波浪识别器...")
    fetcher = DataFetcher()
    detector = WaveDetector()
    print("  ✓ 初始化完成")

    # 2. 获取并识别大盘阶段
    print(f"\n[步骤 2/4] 正在分析大盘 {INDEX_CODE} 的波浪阶段...")
    print(f"  时间范围: {START_DATE} - {END_DATE}")

    df_index = fetcher.get_index_data(INDEX_CODE, START_DATE, END_DATE)
    print(f"  ✓ 获取指数数据: {len(df_index)} 条")

    market_info = detector.detect_market_stage(df_index)
    print(f"\n  大盘当前状态:")
    print(f"    阶段代码: {market_info['stage']}")
    print(f"    阶段描述: {market_info['desc']}")
    print(f"    置信度: {market_info['confidence']:.2f}")
    
    # 根据阶段判断是否是牛市
    is_bullish = market_info['stage'] in [1, 2, 3]  # 阶段1-3为牛市阶段
    print(f"    牛市环境: {'是' if is_bullish else '否'}")
    
    if 'pivots' in market_info:
        print(f"    转折点数量: {len(market_info['pivots'])}")
    else:
        print(f"    转折点数量: 不足（基于趋势判断）")

    # 3. 获取过滤后的股票池
    print(f"\n[步骤 3/4] 正在获取并过滤股票池...")
    print("  过滤规则:")
    print("    1. 排除创业板 (300...)")
    print("    2. 排除科创板 (688...)")
    print("    3. 排除北交所 (8...)")
    print("    4. 排除 ST/*ST 股")

    stock_pool = fetcher.get_filtered_stock_list()
    print(f"  ✓ 过滤后剩余有效个股数量: {len(stock_pool)} 只")

    # 4. 展示样例
    print(f"\n[步骤 4/4] 部分符合条件的候选股票预览:")
    print("-" * 80)

    display_cols = ['ts_code', 'name', 'industry', 'area', 'market', 'list_date']
    if len(stock_pool) > 0:
        print(stock_pool[display_cols].head(10).to_string(index=False))
    else:
        print("  没有符合条件的股票")

    print("-" * 80)

    # 5. 统计信息
    print(f"\n股票池统计:")
    print(f"  总数量: {len(stock_pool)} 只")

    if len(stock_pool) > 0:
        # 行业分布
        industry_dist = stock_pool['industry'].value_counts().head(10)
        print(f"\n  行业分布（前10）:")
        for industry, count in industry_dist.items():
            print(f"    {industry}: {count} 只")

        # 区域分布
        area_dist = stock_pool['area'].value_counts().head(5)
        print(f"\n  区域分布（前5）:")
        for area, count in area_dist.items():
            print(f"    {area}: {count} 只")

        # 市场分布
        market_dist = stock_pool['market'].value_counts()
        print(f"\n  市场分布:")
        for market, count in market_dist.items():
            print(f"    {market}: {count} 只")

    print("\n" + "=" * 80)
    print("✅ Phase 1 验证完成！")
    print("=" * 80)
    print(f"\n下一步：根据市场阶段（{market_info['stage']}）进行个股特征计算")

    return market_info, stock_pool


if __name__ == '__main__':
    try:
        market_info, stock_pool = main()
    except Exception as e:
        print(f"\n❌ 验证失败: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
