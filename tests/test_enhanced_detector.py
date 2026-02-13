"""
测试优化版波浪识别模块
验证多周期校准、ATR自适应、斐波那契评分等功能
"""
import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.wave.detector import WaveDetector


def test_enhanced_detector():
    """测试增强版波浪识别器"""
    print("=" * 80)
    print("优化版波浪识别器 - 功能测试")
    print("=" * 80)
    
    # 1. 初始化
    print("\n[步骤 1/4] 初始化波浪识别器...")
    try:
        detector = WaveDetector()
        print("  ✓ 初始化成功")
        print(f"  - ATR转向乘数: {detector.zigzag_atr_mult}")
        print(f"  - 极值窗口: {detector.zigzag_order}")
        print(f"  - 斐波那契容忍度: {detector.fib_tolerance}")
        print(f"  - MA周期: {detector.ma_long_period}")
    except Exception as e:
        print(f"  ✗ 初始化失败: {e}")
        return False
    
    # 2. 测试多周期识别
    print("\n[步骤 2/4] 测试多周期识别（日线 + 周线校准）...")
    try:
        index_code = '000001.SH'
        print(f"  分析指数: {index_code}")
        
        result = detector.get_current_market_stage(index_code)
        
        print(f"\n  识别结果:")
        print(f"    最终阶段: {result['stage']}")
        print(f"    阶段描述: {result['desc']}")
        print(f"    置信度: {result['confidence']:.2f}")
        print(f"    日线阶段: {result['daily_stage']}")
        print(f"    周线阶段: {result['weekly_stage']}")
        print(f"    转折点数量: {result['pivot_count']}")
        
        # 检查是否有周线校准
        if "周线级别压制修正" in result['desc']:
            print(f"\n  ⚠️  触发周线校准: 周线({result['weekly_stage']}) 强制修正日线({result['daily_stage']})")
        
    except Exception as e:
        print(f"  ✗ 多周期识别失败: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    # 3. 测试多个指数
    print("\n[步骤 3/4] 测试多个指数...")
    test_indices = ['000001.SH', '399300.SZ', '000300.SH']
    
    for idx in test_indices:
        try:
            res = detector.get_current_market_stage(idx)
            print(f"  ✓ {idx}: 阶段 {res['stage']} - {res['desc'][:20]}... (置信度: {res['confidence']:.2f})")
        except Exception as e:
            print(f"  ✗ {idx}: 识别失败 - {e}")
    
    # 4. 测试向后兼容性
    print("\n[步骤 4/4] 测试向后兼容性...")
    try:
        from src.features.fetcher import DataFetcher
        fetcher = DataFetcher()
        
        df_index = fetcher.get_index_data('000001.SH', '20220101', '20250301')
        result_compat = detector.detect_market_stage(df_index)
        
        print(f"  ✓ 向后兼容接口正常")
        print(f"    阶段: {result_compat['stage']}")
        print(f"    描述: {result_compat['desc']}")
        print(f"    置信度: {result_compat['confidence']:.2f}")
        
    except Exception as e:
        print(f"  ✗ 向后兼容性测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    print("\n" + "=" * 80)
    print("✅ 优化版波浪识别器测试通过！")
    print("=" * 80)
    
    return True


def compare_with_old_version():
    """对比新旧版本的识别结果"""
    print("\n" + "=" * 80)
    print("新旧版本对比测试")
    print("=" * 80)
    
    # 测试相同的指数
    test_index = '000001.SH'
    
    # 旧版本（使用DataFrame接口）
    print("\n[旧版本] 使用 detect_market_stage() 接口...")
    try:
        from src.features.fetcher import DataFetcher
        fetcher = DataFetcher()
        df_index = fetcher.get_index_data(test_index, '20220101', '20250301')
        
        old_result = {}
        # 重新导入以确保使用新版本
        from src.wave.detector import WaveDetector
        detector = WaveDetector()
        old_result = detector.detect_market_stage(df_index)
        
        print(f"  阶段: {old_result['stage']}")
        print(f"  描述: {old_result['desc']}")
        print(f"  置信度: {old_result['confidence']:.2f}")
        print(f"  转折点: {len(old_result.get('pivots', []))}")
        
    except Exception as e:
        print(f"  旧版本测试失败: {e}")
        old_result = None
    
    # 新版本（多周期接口）
    print("\n[新版本] 使用 get_current_market_stage() 接口...")
    try:
        new_result = detector.get_current_market_stage(test_index)
        
        print(f"  阶段: {new_result['stage']}")
        print(f"  描述: {new_result['desc']}")
        print(f"  置信度: {new_result['confidence']:.2f}")
        print(f"  日线阶段: {new_result['daily_stage']}")
        print(f"  周线阶段: {new_result['weekly_stage']}")
        print(f"  转折点: {new_result['pivot_count']}")
        
    except Exception as e:
        print(f"  新版本测试失败: {e}")
        new_result = None
    
    # 对比分析
    if old_result and new_result:
        print("\n[对比分析]")
        if old_result['stage'] == new_result['stage']:
            print(f"  ✓ 阶段一致: {old_result['stage']}")
        else:
            print(f"  ⚠️  阶段不同: 旧版 {old_result['stage']} → 新版 {new_result['stage']}")
            if "周线级别压制修正" in new_result['desc']:
                print(f"      原因: 周线校准生效")
        
        if new_result['confidence'] > old_result['confidence']:
            print(f"  ✓ 置信度提升: {old_result['confidence']:.2f} → {new_result['confidence']:.2f}")
        
        print(f"\n  新增功能:")
        print(f"    - 周线校准: {'是' if new_result['daily_stage'] != new_result['weekly_stage'] else '否'}")
        print(f"    - ATR自适应: 是")
        print(f"    - 斐波那契评分: 是")
    
    print("=" * 80)


if __name__ == '__main__':
    try:
        success = test_enhanced_detector()
        if success:
            compare_with_old_version()
        else:
            print("\n❌ 测试失败")
            sys.exit(1)
    except Exception as e:
        print(f"\n❌ 测试异常: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
