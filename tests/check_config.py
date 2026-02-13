"""
系统配置确认脚本
验证所有配置是否正确
"""
import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

def check_config():
    """检查系统配置"""
    print("=" * 70)
    print("波浪驱动选股策略系统 - 配置确认")
    print("=" * 70)
    
    # 1. 检查 .env 文件
    print("\n[1/5] 检查 .env 文件...")
    env_file = Path(__file__).parent.parent / '.env'
    if env_file.exists():
        print(f"  ✓ .env 文件存在: {env_file}")
        with open(env_file) as f:
            lines = [line for line in f if not line.startswith('#') and '=' in line]
            print(f"  ✓ 配置项数量: {len(lines)}")
    else:
        print(f"  ✗ .env 文件不存在: {env_file}")
        return False
    
    # 2. 检查 Tushare Token
    print("\n[2/5] 检查 Tushare Token...")
    try:
        from config.settings import TUSHARE_TOKEN
        if TUSHARE_TOKEN and len(TUSHARE_TOKEN) > 0:
            print(f"  ✓ Token 已配置")
            print(f"  ✓ Token 长度: {len(TUSHARE_TOKEN)}")
            print(f"  ✓ Token 格式: {TUSHARE_TOKEN[:10]}...{TUSHARE_TOKEN[-10:]}")
        else:
            print(f"  ✗ Token 未配置")
            return False
    except Exception as e:
        print(f"  ✗ Token 配置错误: {e}")
        return False
    
    # 3. 检查目录结构
    print("\n[3/5] 检查目录结构...")
    from config.settings import (
        DATA_DIR, RAW_DATA_DIR, FEATURES_DIR, RESULTS_DIR,
        OUTPUTS_DIR, LOGS_DIR, FIGURES_DIR, REPORTS_DIR
    )
    
    dirs = {
        'data/': DATA_DIR,
        'data/raw/': RAW_DATA_DIR,
        'data/features/': FEATURES_DIR,
        'data/results/': RESULTS_DIR,
        'outputs/': OUTPUTS_DIR,
        'outputs/logs/': LOGS_DIR,
        'outputs/figures/': FIGURES_DIR,
        'outputs/reports/': REPORTS_DIR,
    }
    
    all_exist = True
    for name, path in dirs.items():
        if path.exists():
            print(f"  ✓ {name}")
        else:
            print(f"  ✗ {name} 不存在")
            all_exist = False
    
    if not all_exist:
        return False
    
    # 4. 检查模块导入
    print("\n[4/5] 检查模块导入...")
    modules = [
        ('config.settings', '配置模块'),
        ('src.wave.detector', '波浪识别'),
        ('src.features.fetcher', '数据获取'),
        ('src.features.calculator', '特征计算'),
        ('src.features.pipeline', '特征管道'),
        ('src.selection.selector', '选股器'),
        ('src.selection.scheduler', '调度器'),
        ('src.backtest.preparer', '回测准备'),
        ('src.backtest.engine', '回测引擎'),
        ('src.backtest.analyzer', '绩效分析'),
        ('src.backtest.runner', '回测运行器'),
    ]
    
    for module_name, desc in modules:
        try:
            __import__(module_name)
            print(f"  ✓ {desc}")
        except Exception as e:
            print(f"  ✗ {desc}: {e}")
            return False
    
    # 5. 测试 Tushare 连接
    print("\n[5/5] 测试 Tushare 连接...")
    try:
        import tushare as ts
        ts.set_token(TUSHARE_TOKEN)
        pro = ts.pro_api()
        
        # 测试获取交易日历
        df = pro.trade_cal(exchange='SSE', start_date='20250101', end_date='20250105')
        print(f"  ✓ API 连接正常")
        print(f"  ✓ 获取到 {len(df)} 条测试数据")
    except Exception as e:
        print(f"  ✗ API 连接失败: {e}")
        return False
    
    print("\n" + "=" * 70)
    print("✅ 所有配置检查通过！系统可以正常使用")
    print("=" * 70)
    
    return True


if __name__ == "__main__":
    success = check_config()
    sys.exit(0 if success else 1)
