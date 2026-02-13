#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Phase 5 优化器测试脚本
功能：
    1. 快速测试：验证优化器基本功能
    2. 小规模网格搜索：验证参数优化逻辑
    3. 样本外测试：验证稳健性测试逻辑
    4. 敏感度分析：验证参数敏感度分析
"""

import os
import sys
import pandas as pd
import logging
from datetime import datetime

# 添加项目根目录到路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.optimization.optimizer import StrategyOptimizer, ConfigSet

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_optimizer_initialization():
    """测试优化器初始化"""
    print("\n" + "="*60)
    print("测试 1: 优化器初始化")
    print("="*60)
    
    try:
        from dotenv import load_dotenv
        load_dotenv()
        TOKEN = os.getenv("TUSHARE_TOKEN", "")
        
        if not TOKEN:
            print("❌ 失败：未设置 TUSHARE_TOKEN")
            return False
        
        optimizer = StrategyOptimizer(ts_token=TOKEN)
        
        # 检查参数网格
        assert hasattr(optimizer, 'param_grid'), "缺少 param_grid 属性"
        assert len(optimizer.param_grid) > 0, "param_grid 为空"
        
        print("✅ 优化器初始化成功")
        print(f"参数空间大小: {len(optimizer.param_grid)} 个维度")
        
        # 显示参数网格
        print("\n参数空间:")
        for param, values in optimizer.param_grid.items():
            print(f"  {param}: {values}")
        
        return True
        
    except Exception as e:
        print(f"❌ 失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def test_config_generation():
    """测试参数组合生成"""
    print("\n" + "="*60)
    print("测试 2: 参数组合生成")
    print("="*60)
    
    try:
        from dotenv import load_dotenv
        load_dotenv()
        TOKEN = os.getenv("TUSHARE_TOKEN", "")
        
        optimizer = StrategyOptimizer(ts_token=TOKEN)
        
        # 测试全参数组合
        all_configs = optimizer._generate_param_combinations()
        print(f"全参数组合数: {len(all_configs)}")
        
        # 测试子集组合
        subset = ['zigzag_order', 'atr_mult', 'max_stocks']
        subset_configs = optimizer._generate_param_combinations(subset)
        print(f"子集组合数: {len(subset_configs)}")
        
        # 验证组合格式
        if len(subset_configs) > 0:
            config = subset_configs[0]
            assert isinstance(config, ConfigSet), "配置类型错误"
            print("\n示例配置:")
            print(config.to_dict())
        
        print("✅ 参数组合生成成功")
        return True
        
    except Exception as e:
        print(f"❌ 失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def test_single_backtest():
    """测试单次回测"""
    print("\n" + "="*60)
    print("测试 3: 单次回测")
    print("="*60)
    
    try:
        from dotenv import load_dotenv
        load_dotenv()
        TOKEN = os.getenv("TUSHARE_TOKEN", "")
        
        optimizer = StrategyOptimizer(ts_token=TOKEN)
        
        # 创建测试配置
        config = ConfigSet(
            zigzag_order=10,
            atr_mult=0.6,
            price_weight_bull1=0.6,
            quality_weight_bull1=0.4,
            price_weight_bull5=0.4,
            quality_weight_bull5=0.6,
            max_stocks=5
        )
        
        print("运行回测 (2023年6个月)...")
        result = optimizer._run_single_backtest(
            config=config,
            start_date='20230101',
            end_date='20230630',
            index_code='000001.SH'
        )
        
        # 验证结果
        assert 'status' in result, "缺少 status 字段"
        print(f"\n回测状态: {result['status']}")
        
        if result['status'] == 'success':
            print(f"夏普比率: {result['sharpe']:.2f}")
            print(f"年化收益: {result['annual_ret']:.2%}")
            print(f"最大回撤: {result['max_dd']:.2%}")
            print(f"最终净值: {result['final_nav']:.4f}")
            print("✅ 单次回测成功")
            return True
        else:
            print(f"❌ 回测失败: {result.get('error')}")
            return False
        
    except Exception as e:
        print(f"❌ 失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def test_mini_grid_search():
    """测试小规模网格搜索"""
    print("\n" + "="*60)
    print("测试 4: 小规模网格搜索")
    print("="*60)
    
    try:
        from dotenv import load_dotenv
        load_dotenv()
        TOKEN = os.getenv("TUSHARE_TOKEN", "")
        
        optimizer = StrategyOptimizer(ts_token=TOKEN)
        
        # 使用极小的参数集进行测试
        subset = ['zigzag_order', 'max_stocks']
        print(f"优化参数子集: {subset}")
        
        results_df = optimizer.grid_search(
            start_date='20230101',
            end_date='20230331',  # 只测试 3 个月
            max_workers=2,  # 降低并发数
            subset=subset
        )
        
        # 验证结果
        assert len(results_df) > 0, "结果为空"
        print(f"\n完成 {len(results_df)} 组参数测试")
        
        # 显示统计信息
        success_count = (results_df['status'] == 'success').sum()
        fail_count = (results_df['status'] == 'failed').sum()
        
        print(f"成功: {success_count}, 失败: {fail_count}")
        
        if success_count > 0:
            best = results_df[results_df['status'] == 'success'].loc[
                results_df[results_df['status'] == 'success']['sharpe'].idxmax()
            ]
            print("\n最优参数:")
            print(best.to_string())
            print("✅ 网格搜索测试成功")
            return True
        else:
            print("❌ 所有测试都失败了")
            return False
        
    except Exception as e:
        print(f"❌ 失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def test_oos_test():
    """测试样本外测试"""
    print("\n" + "="*60)
    print("测试 5: 样本外测试")
    print("="*60)
    
    try:
        from dotenv import load_dotenv
        load_dotenv()
        TOKEN = os.getenv("TUSHARE_TOKEN", "")
        
        optimizer = StrategyOptimizer(ts_token=TOKEN)
        
        # 使用预设参数
        best_params = {
            'zigzag_order': 10,
            'atr_mult': 0.6,
            'price_weight_bull1': 0.6,
            'quality_weight_bull1': 0.4,
            'price_weight_bull5': 0.4,
            'quality_weight_bull5': 0.6,
            'max_stocks': 5
        }
        
        # 使用较短的测试周期
        is_res = optimizer._run_single_backtest(
            config=ConfigSet.from_dict(best_params),
            start_date='20210101',
            end_date='20221231',
            index_code='000001.SH'
        )
        
        oos_res = optimizer._run_single_backtest(
            config=ConfigSet.from_dict(best_params),
            start_date='20230101',
            end_date='20230630',
            index_code='000001.SH'
        )
        
        # 打印对比
        optimizer._print_oos_comparison(is_res, oos_res)
        
        if is_res['status'] == 'success' and oos_res['status'] == 'success':
            print("✅ 样本外测试成功")
            return True
        else:
            print("❌ 样本外测试失败")
            return False
        
    except Exception as e:
        print(f"❌ 失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def test_sensitivity_analysis():
    """测试敏感度分析"""
    print("\n" + "="*60)
    print("测试 6: 敏感度分析")
    print("="*60)
    
    try:
        from dotenv import load_dotenv
        load_dotenv()
        TOKEN = os.getenv("TUSHARE_TOKEN", "")
        
        optimizer = StrategyOptimizer(ts_token=TOKEN)
        
        base_params = {
            'zigzag_order': 10,
            'atr_mult': 0.6,
            'price_weight_bull1': 0.6,
            'quality_weight_bull1': 0.4,
            'price_weight_bull5': 0.4,
            'quality_weight_bull5': 0.6,
            'max_stocks': 5
        }
        
        # 测试 zigzag_order 的敏感度
        print("测试 zigzag_order 参数敏感度...")
        results_df = optimizer.sensitivity_analysis(
            base_params=base_params,
            param_name='zigzag_order',
            param_values=[8, 10, 12],
            start_date='20230101',
            end_date='20230630',
            index_code='000001.SH'
        )
        
        # 验证结果
        assert len(results_df) > 0, "结果为空"
        assert 'param_value' in results_df.columns, "缺少 param_value 列"
        assert 'sharpe' in results_df.columns, "缺少 sharpe 列"
        
        print(f"\n完成 {len(results_df)} 组参数测试")
        print("✅ 敏感度分析测试成功")
        return True
        
    except Exception as e:
        print(f"❌ 失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def test_api_limit_protection():
    """测试 API 限制保护"""
    print("\n" + "="*60)
    print("测试 7: API 限制保护")
    print("="*60)
    
    try:
        from dotenv import load_dotenv
        load_dotenv()
        TOKEN = os.getenv("TUSHARE_TOKEN", "")
        
        optimizer = StrategyOptimizer(ts_token=TOKEN)
        
        # 测试 API 间隔
        import time
        
        # 第一次调用（初始化 last_api_call）
        optimizer._respect_api_limit()
        
        # 第二次调用，应该有延迟
        start_time = time.time()
        optimizer._respect_api_limit()
        elapsed = time.time() - start_time
        
        # 验证间隔至少为 min_api_interval
        assert elapsed >= optimizer.min_api_interval, f"API 间隔过短: {elapsed:.2f}s"
        
        print(f"API 间隔: {elapsed:.2f}s (期望 >= {optimizer.min_api_interval}s)")
        print("✅ API 限制保护测试成功")
        return True
        
    except Exception as e:
        print(f"❌ 失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def run_all_tests():
    """运行所有测试"""
    print("\n" + "="*70)
    print(" "*15 + "Phase 5 优化器完整测试套件")
    print("="*70)
    
    tests = [
        ("优化器初始化", test_optimizer_initialization),
        ("参数组合生成", test_config_generation),
        ("单次回测", test_single_backtest),
        ("小规模网格搜索", test_mini_grid_search),
        ("样本外测试", test_oos_test),
        ("敏感度分析", test_sensitivity_analysis),
        ("API 限制保护", test_api_limit_protection),
    ]
    
    results = []
    
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"\n❌ 测试 '{test_name}' 发生异常: {str(e)}")
            results.append((test_name, False))
    
    # 打印总结
    print("\n" + "="*70)
    print(" "*25 + "测试总结")
    print("="*70)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    print(f"\n通过: {passed}/{total}")
    print("\n详细结果:")
    for test_name, result in results:
        status = "✅ 通过" if result else "❌ 失败"
        print(f"  {status}: {test_name}")
    
    print("="*70)
    
    if passed == total:
        print("\n🎉 所有测试通过！Phase 5 优化器已就绪。")
        return True
    else:
        print(f"\n⚠️  {total - passed} 个测试失败，请检查错误信息。")
        return False

if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
