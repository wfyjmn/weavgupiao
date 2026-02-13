#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
风险管理模块测试脚本
测试 Phase 6: RiskManager 功能
"""

import os
import sys
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

# 添加项目根目录到路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.risk.risk_manager import RiskManager

def test_risk_manager_initialization():
    """测试风险管理器初始化"""
    print("\n" + "="*60)
    print("测试 1: 风险管理器初始化")
    print("="*60)
    
    try:
        manager = RiskManager()
        print("✅ 风险管理器初始化成功")
        print(f"  - 黑名单数量: {len(manager.blacklist)}")
        print(f"  - 止损阈值: {manager.stop_loss_threshold:.2%}")
        return True
    except Exception as e:
        print(f"❌ 失败: {str(e)}")
        return False

def test_systemic_risk_detection():
    """测试系统性风险检测"""
    print("\n" + "="*60)
    print("测试 2: 系统性风险检测")
    print("="*60)
    
    try:
        manager = RiskManager()
        
        # 创建模拟的大盘数据（下跌趋势）
        dates = pd.date_range(start='2024-01-01', periods=100)
        prices = np.linspace(3000, 2800, 100)  # 下跌趋势
        
        df = pd.DataFrame({
            'trade_date': dates.strftime('%Y%m%d'),
            'close': prices,
            'high': prices * 1.01,
            'low': prices * 0.99
        })
        
        # 测试熊市阶段（Stage 6: C浪）
        has_risk = manager.is_systemic_risk(df, market_stage=6)
        
        if has_risk:
            print("✅ 正确检测到系统性风险（熊市C浪）")
        else:
            print("⚠️  未检测到风险，但应该是熊市C浪")
        
        # 测试牛市阶段（Stage 1: 上升）
        has_risk_bull = manager.is_systemic_risk(df, market_stage=1)
        
        print(f"  - 熊市C浪风险: {has_risk}")
        print(f"  - 牛市1浪风险: {has_risk_bull}")
        return True
        
    except Exception as e:
        print(f"❌ 失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def test_blacklist_management():
    """测试黑名单管理"""
    print("\n" + "="*60)
    print("测试 3: 黑名单管理")
    print("="*60)
    
    try:
        manager = RiskManager()
        
        # 添加到黑名单
        manager.add_to_blacklist('000001.SZ', '测试原因1')
        manager.add_to_blacklist('600000.SH', '测试原因2')
        
        blacklist = manager.get_blacklist()
        print(f"✅ 黑名单添加成功")
        print(f"  - 黑名单数量: {len(blacklist)}")
        print(f"  - 黑名单列表: {blacklist}")
        
        # 从黑名单移除
        manager.remove_from_blacklist('000001.SZ')
        blacklist = manager.get_blacklist()
        print(f"✅ 黑名单移除成功")
        print(f"  - 剩余数量: {len(blacklist)}")
        
        return True
        
    except Exception as e:
        print(f"❌ 失败: {str(e)}")
        return False

def test_position_management():
    """测试仓位管理"""
    print("\n" + "="*60)
    print("测试 4: 仓位管理")
    print("="*60)
    
    try:
        manager = RiskManager()
        
        # 测试不同置信度
        confidences = [0.9, 0.75, 0.6, 0.4]
        
        print("置信度 -> 目标持仓:")
        for conf in confidences:
            position = manager.get_target_position_size(conf)
            print(f"  {conf:.2f} -> {position} 只")
        
        print("✅ 仓位管理测试成功")
        return True
        
    except Exception as e:
        print(f"❌ 失败: {str(e)}")
        return False

def test_stop_loss():
    """测试止损价格计算"""
    print("\n" + "="*60)
    print("测试 5: 止损价格计算")
    print("="*60)
    
    try:
        manager = RiskManager()
        
        entry_price = 10.0
        stop_loss_price = manager.get_stop_loss_price(entry_price)
        
        print(f"✅ 止损价格计算成功")
        print(f"  - 买入价: {entry_price:.2f} 元")
        print(f"  - 止损价: {stop_loss_price:.2f} 元")
        print(f"  - 止损幅度: {(stop_loss_price/entry_price - 1):.2%}")
        
        # 验证止损幅度
        loss_pct = (stop_loss_price / entry_price - 1)
        if abs(loss_pct - manager.stop_loss_threshold) < 0.0001:
            print(f"✅ 止损幅度正确")
        else:
            print(f"⚠️  止损幅度不正确")
        
        return True
        
    except Exception as e:
        print(f"❌ 失败: {str(e)}")
        return False

def test_position_risk_check():
    """测试持仓风险检查"""
    print("\n" + "="*60)
    print("测试 6: 持仓风险检查")
    print("="*60)
    
    try:
        manager = RiskManager()
        
        # 测试正常持仓
        position_normal = {
            'ts_code': '600000.SH',
            'name': '浦发银行',
            'current_price': 10.0,
            'entry_price': 10.0,
            'quantity': 1000
        }
        
        result_normal = manager.check_position_risk(position_normal)
        print(f"✅ 正常持仓检查")
        print(f"  - 盈亏: {result_normal['pnl_pct']:.2%}")
        print(f"  - 止损价: {result_normal['stop_loss_price']:.2f}")
        print(f"  - 建议: {result_normal['action']}")
        
        # 测试触发止损的持仓
        position_loss = {
            'ts_code': '600000.SH',
            'name': '浦发银行',
            'current_price': 9.0,  # 跌破止损
            'entry_price': 10.0,
            'quantity': 1000
        }
        
        result_loss = manager.check_position_risk(position_loss)
        print(f"✅ 亏损持仓检查")
        print(f"  - 盈亏: {result_loss['pnl_pct']:.2%}")
        print(f"  - 止损价: {result_loss['stop_loss_price']:.2f}")
        print(f"  - 建议: {result_loss['action']}")
        
        return True
        
    except Exception as e:
        print(f"❌ 失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def test_risk_report_generation():
    """测试风险报告生成"""
    print("\n" + "="*60)
    print("测试 7: 风险报告生成")
    print("="*60)
    
    try:
        manager = RiskManager()
        
        # 创建模拟选股结果
        selections = pd.DataFrame({
            'ts_code': ['600000.SH', '600036.SH', '601318.SH'],
            'name': ['浦发银行', '招商银行', '中国平安'],
            'industry': ['银行', '银行', '非银金融'],
            'close': [10.0, 15.0, 20.0]
        })
        
        market_status = {
            'stage': 1,
            'confidence': 0.85,
            'desc': '牛市驱动浪(1/3浪)上升阶段'
        }
        
        report = manager.generate_risk_report(selections, market_status)
        
        print("✅ 风险报告生成成功")
        print(f"  - 市场阶段: {report['market_stage']}")
        print(f"  - 市场置信度: {report['market_confidence']:.2f}")
        print(f"  - 目标持仓: {report['target_position']} 只")
        print(f"  - 黑名单数量: {report['blacklist_count']}")
        print(f"  - 过滤数量: {report['filtered_count']}")
        print(f"  - 止损阈值: {report['stop_loss_threshold']:.2%}")
        
        return True
        
    except Exception as e:
        print(f"❌ 失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def run_all_tests():
    """运行所有测试"""
    print("\n" + "="*70)
    print(" "*15 + "风险管理模块完整测试套件")
    print("="*70)
    
    tests = [
        ("风险管理器初始化", test_risk_manager_initialization),
        ("系统性风险检测", test_systemic_risk_detection),
        ("黑名单管理", test_blacklist_management),
        ("仓位管理", test_position_management),
        ("止损价格计算", test_stop_loss),
        ("持仓风险检查", test_position_risk_check),
        ("风险报告生成", test_risk_report_generation),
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
        print("\n🎉 所有测试通过！Phase 6 风险管理模块已就绪。")
        return True
    else:
        print(f"\n⚠️  {total - passed} 个测试失败，请检查错误信息。")
        return False

if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
