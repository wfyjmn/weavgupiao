"""
验证股票池过滤规则是否正确执行
"""
import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.features.fetcher import DataFetcher


def verify_filter_rules():
    """验证过滤规则"""
    print("=" * 80)
    print("股票池过滤规则验证")
    print("=" * 80)

    # 1. 获取原始股票列表
    print("\n[步骤 1/3] 获取原始股票列表...")
    fetcher = DataFetcher()

    # 直接调用原始接口获取所有股票
    all_stocks = fetcher.pro.stock_basic(
        exchange='',
        list_status='L',
        fields='ts_code,symbol,name,area,industry,market'
    )
    print(f"  原始股票总数: {len(all_stocks)} 只")

    # 2. 统计各板块分布
    print("\n[步骤 2/3] 原始股票板块分布:")
    print("-" * 80)

    # 按代码前缀统计
    prefix_stats = {}
    for code in all_stocks['ts_code']:
        prefix = code.split('.')[0]
        first_digit = prefix[0] if prefix else '0'
        prefix_stats[first_digit] = prefix_stats.get(first_digit, 0) + 1

    print("  按代码首位数字统计:")
    for digit in sorted(prefix_stats.keys()):
        print(f"    {digit}xxx ({'创业板' if digit == '3' else '科创板' if digit == '6' else '北交所' if digit == '8' else '主板/其他'}): {prefix_stats[digit]} 只")

    # 按市场字段统计
    print("\n  按市场字段统计:")
    market_stats = all_stocks['market'].value_counts()
    for market, count in market_stats.items():
        print(f"    {market}: {count} 只")

    # ST股统计
    st_stocks = all_stocks[all_stocks['name'].str.contains('ST|退')]
    print(f"\n  ST/*ST/退市股票: {len(st_stocks)} 只")
    if len(st_stocks) > 0:
        print("  样例:")
        for _, row in st_stocks.head(5).iterrows():
            print(f"    {row['ts_code']}: {row['name']}")

    # 3. 应用过滤规则并验证
    print("\n[步骤 3/3] 应用过滤规则:")
    print("-" * 80)

    filtered_stocks = fetcher.get_filtered_stock_list()
    print(f"  过滤后股票数量: {len(filtered_stocks)} 只")
    print(f"  过滤掉数量: {len(all_stocks) - len(filtered_stocks)} 只")

    # 验证过滤结果
    print("\n  过滤规则验证:")

    # 检查是否还有 300 开头的股票
    has_300 = filtered_stocks['ts_code'].str.startswith('300').any()
    print(f"    创业板 (300...): {'✗ 仍有' if has_300 else '✓ 已排除'}")

    # 检查是否还有 688 开头的股票
    has_688 = filtered_stocks['ts_code'].str.startswith('688').any()
    print(f"    科创板 (688...): {'✗ 仍有' if has_688 else '✓ 已排除'}")

    # 检查是否还有 8 开头的股票
    has_8 = filtered_stocks['ts_code'].str.startswith('8').any()
    print(f"    北交所 (8...): {'✗ 仍有' if has_8 else '✓ 已排除'}")

    # 检查是否还有 ST 股
    has_st = filtered_stocks['name'].str.contains('ST|退').any()
    print(f"    ST/*ST 股: {'✗ 仍有' if has_st else '✓ 已排除'}")

    # 如果发现未过滤的股票，显示详情
    if has_300 or has_688 or has_8:
        print("\n  ⚠️  发现未正确过滤的股票:")
        if has_300:
            stocks_300 = filtered_stocks[filtered_stocks['ts_code'].str.startswith('300')]
            print(f"\n    创业板股票 ({len(stocks_300)} 只):")
            for _, row in stocks_300.head(5).iterrows():
                print(f"      {row['ts_code']}: {row['name']} ({row['market']})")

        if has_688:
            stocks_688 = filtered_stocks[filtered_stocks['ts_code'].str.startswith('688')]
            print(f"\n    科创板股票 ({len(stocks_688)} 只):")
            for _, row in stocks_688.head(5).iterrows():
                print(f"      {row['ts_code']}: {row['name']} ({row['market']})")

        if has_8:
            stocks_8 = filtered_stocks[filtered_stocks['ts_code'].str.startswith('8')]
            print(f"\n    北交所股票 ({len(stocks_8)} 只):")
            for _, row in stocks_8.head(5).iterrows():
                print(f"      {row['ts_code']}: {row['name']} ({row['market']})")

    print("\n" + "=" * 80)
    if not (has_300 or has_688 or has_8 or has_st):
        print("✅ 所有过滤规则验证通过！")
    else:
        print("⚠️  部分过滤规则未正确执行")
    print("=" * 80)


if __name__ == '__main__':
    try:
        verify_filter_rules()
    except Exception as e:
        print(f"\n❌ 验证失败: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
