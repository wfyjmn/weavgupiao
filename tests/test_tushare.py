"""
测试 Tushare API 连接
"""
import sys
import os
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from config.settings import TUSHARE_TOKEN

def test_tushare_connection():
    """测试 Tushare API 连接"""
    print("=" * 60)
    print("Tushare API 连接测试")
    print("=" * 60)

    try:
        import tushare as ts

        # 设置 Token
        ts.set_token(TUSHARE_TOKEN)
        pro = ts.pro_api()

        # 测试获取交易日历
        print("\n[1/3] 测试获取交易日历...")
        df_cal = pro.trade_cal(exchange='SSE', start_date='20250101', end_date='20250110')
        print(f"  ✓ 获取到 {len(df_cal)} 条交易日历数据")

        # 测试获取指数日线数据
        print("\n[2/3] 测试获取指数日线数据...")
        df_index = pro.index_daily(ts_code='000001.SH', start_date='20250101', end_date='20250110')
        print(f"  ✓ 获取到 {len(df_index)} 条指数数据")
        if len(df_index) > 0:
            print(f"  - 最新收盘价: {df_index.iloc[0]['close']:.2f}")

        # 测试获取股票列表
        print("\n[3/3] 测试获取股票列表...")
        df_stock = pro.stock_basic(exchange='', list_status='L', fields='ts_code,name,industry')
        print(f"  ✓ 获取到 {len(df_stock)} 只股票")

        print("\n" + "=" * 60)
        print("✅ Tushare API 连接测试通过！")
        print("=" * 60)

        return True

    except Exception as e:
        print("\n" + "=" * 60)
        print("❌ Tushare API 连接测试失败")
        print("=" * 60)
        print(f"\n错误信息: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = test_tushare_connection()
    sys.exit(0 if success else 1)
