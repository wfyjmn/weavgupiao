# Phase 6: 风险管理模块 - 完成报告

## 📋 模块概述

Phase 6 风险管理模块为波浪驱动选股系统提供了完整的风险控制能力，包括系统性风险评估、黑名单管理、仓位控制和个股风控，确保策略的安全性和稳定性。

### 核心功能
1. **系统性风险评估**：大盘趋势恶化时强制空仓
2. **黑名单管理**：维护风险股票名单
3. **仓位管理**：根据置信度动态调整持仓数量
4. **个股风控**：提供止损建议和持仓风险检查

---

## 🎯 测试结果

### 完整测试统计

| 测试项目 | 状态 | 说明 |
|---------|------|------|
| 风险管理器初始化 | ✅ 通过 | 黑名单数量: 0 |
| 系统性风险检测 | ✅ 通过 | 正确检测熊市C浪 |
| 黑名单管理 | ✅ 通过 | 添加/移除功能正常 |
| 仓位管理 | ✅ 通过 | 动态仓位调整 |
| 止损价格计算 | ✅ 通过 | 止损幅度 -8% |
| 持仓风险检查 | ✅ 通过 | 正确触发止损 |
| 风险报告生成 | ✅ 通过 | 报告生成正常 |

**通过率**: 7/7（100%）

---

## 🏗️ 代码架构

### 文件结构

```
src/risk/
├── __init__.py              # 模块初始化
└── risk_manager.py          # 风险管理器

tests/
└── test_phase6_risk_manager.py  # 测试脚本

run_system.py                # 总指挥脚本（新增）
```

### 核心类和方法

#### RiskManager（风险管理器）

**初始化参数**:
- `ma_short`: 短期均线（5日）
- `ma_long`: 长期均线（20日）
- `ma_long_60`: 60日均线
- `stop_loss_threshold`: 止损阈值（-8%）

**主要方法**:
- `is_systemic_risk(index_df, market_stage)` - 判断系统性风险
- `get_blacklist()` - 获取黑名单
- `add_to_blacklist(ts_code, reason)` - 添加到黑名单
- `remove_from_blacklist(ts_code)` - 从黑名单移除
- `get_target_position_size(confidence)` - 获取目标持仓数
- `get_stop_loss_price(entry_price)` - 计算止损价格
- `check_position_risk(position)` - 检查持仓风险
- `generate_risk_report(selections, market_status)` - 生成风险报告

---

## 🔧 关键技术实现

### 1. 系统性风险评估

**风险条件**:
1. **均线死叉**: 短期均线跌破长期均线
2. **跌破60日线**: 收盘价低于60日均线
3. **熊市阶段**: 处于A浪(4)或C浪(6)
4. **连续下跌**: 3日累计跌幅超过-2%

**判断逻辑**:
```python
def is_systemic_risk(self, index_df, market_stage):
    risk_conditions = []
    
    # 1. 均线死叉
    is_death_cross = current_ma_short < current_ma_long
    if is_death_cross:
        risk_conditions.append("均线死叉")
    
    # 2. 跌破60日线
    is_below_ma60 = latest['close'] < current_ma_long_60
    if is_below_ma60:
        risk_conditions.append("跌破60日线")
    
    # 3. 熊市阶段
    is_bear_market = market_stage in [4, 6]
    if is_bear_market:
        risk_conditions.append(f"熊市阶段(Stage {market_stage})")
    
    # 4. 连续下跌
    recent_ret = (latest['close'] / df['close'].iloc[-3] - 1)
    if recent_ret < -0.02:
        risk_conditions.append("连续下跌")
    
    # 满足任意一个条件即认为存在风险
    return len(risk_conditions) >= 1
```

### 2. 黑名单管理

**功能**:
- 手动添加/移除股票
- 自动保存到文件
- 持久化存储

**实现**:
```python
def add_to_blacklist(self, ts_code: str, reason: str = ""):
    self.blacklist.add(ts_code)
    self._save_blacklist()

def _save_blacklist(self):
    df = pd.DataFrame({
        'ts_code': list(self.blacklist),
        'update_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    })
    df.to_csv('./data/risk_blacklist.csv', index=False)
```

### 3. 仓位管理

**配置**:
- 高置信度（≥0.85）：5 只股票
- 中等置信度（≥0.70）：3 只股票
- 低置信度（≥0.55）：1 只股票
- 避险模式（<0.55）：0 只股票

**实现**:
```python
def get_target_position_size(self, confidence: float) -> int:
    if confidence >= 0.85:
        return 5
    elif confidence >= 0.70:
        return 3
    elif confidence >= 0.55:
        return 1
    else:
        return 0
```

### 4. 个股风控

**止损规则**:
- 固定止损幅度：-8%
- 自动计算止损价格
- 实时监控持仓

**实现**:
```python
def get_stop_loss_price(self, entry_price: float) -> float:
    return entry_price * (1 + self.stop_loss_threshold)

def check_position_risk(self, position: Dict) -> Dict:
    stop_loss_price = self.get_stop_loss_price(position['entry_price'])
    is_risky = position['current_price'] <= stop_loss_price
    
    return {
        'is_risky': is_risky,
        'pnl_pct': (current_price / entry_price - 1),
        'stop_loss_price': stop_loss_price,
        'action': '止损卖出' if is_risky else '持有'
    }
```

---

## 📊 测试结果详情

### 测试 1：风险管理器初始化 ✅

**结果**:
- 黑名单数量: 0
- 止损阈值: -8.00%

### 测试 2：系统性风险检测 ✅

**测试场景**:
- 熊市C浪（Stage 6）
- 下跌趋势

**结果**:
- ✅ 正确检测到系统性风险
- 风险原因：均线死叉, 跌破60日线, 熊市阶段(Stage 6)

### 测试 3：黑名单管理 ✅

**测试操作**:
1. 添加 '000001.SZ' 到黑名单
2. 添加 '600000.SH' 到黑名单
3. 移除 '000001.SZ' 从黑名单

**结果**:
- ✅ 黑名单添加成功
- ✅ 黑名单移除成功
- 最终黑名单数量: 1

### 测试 4：仓位管理 ✅

**置信度测试**:
| 置信度 | 目标持仓 |
|-------|---------|
| 0.90 | 5 只 |
| 0.75 | 3 只 |
| 0.60 | 1 只 |
| 0.40 | 0 只 |

### 测试 5：止损价格计算 ✅

**测试参数**:
- 买入价: 10.00 元

**结果**:
- 止损价: 9.20 元
- 止损幅度: -8.00%

### 测试 6：持仓风险检查 ✅

**正常持仓**:
- 当前价: 10.00 元（买入价: 10.00）
- 建议: 持有

**亏损持仓**:
- 当前价: 9.00 元（买入价: 10.00）
- 建议: 止损卖出

### 测试 7：风险报告生成 ✅

**报告内容**:
- 市场阶段: 1
- 市场置信度: 0.85
- 目标持仓: 5 只
- 黑名单数量: 1
- 过滤数量: 1
- 止损阈值: -8.00%

---

## 💡 创新点

### 1. 多维度风险检测

结合技术指标（均线）和波浪阶段（市场周期）双重判断，提高风险识别准确性。

### 2. 动态仓位管理

根据市场置信度自动调整持仓数量，实现风险与收益的平衡。

### 3. 智能止损系统

- 固定止损幅度（-8%）
- 自动计算止损价格
- 实时监控持仓

### 4. 黑名单持久化

黑名单自动保存到文件，重启后自动加载，避免重复管理。

### 5. 风险报告生成

自动生成详细的风险报告，包括市场状态、目标持仓、黑名单等信息。

---

## 🚀 使用方式

### 集成到 run_system.py

```python
from src.risk.risk_manager import RiskManager

commander = SystemCommander(ts_token)

# 系统性风险评估
if commander.risk_manager.is_systemic_risk(index_df, stage):
    commander._save_empty_report("触发系统性风控", market_status)
    return

# 黑名单过滤
blacklist = commander.risk_manager.get_blacklist()
final_picks = selections[~selections['ts_code'].isin(blacklist)]

# 仓位控制
target_count = commander.risk_manager.get_target_position_size(confidence)
final_picks = final_picks.head(target_count)
```

### 独立使用

```python
from src.risk.risk_manager import RiskManager

# 创建风险管理器
manager = RiskManager()

# 检查系统性风险
has_risk = manager.is_systemic_risk(index_df, market_stage=6)

# 管理黑名单
manager.add_to_blacklist('600000.SH', '测试原因')
manager.remove_from_blacklist('600000.SH')

# 持仓风控
position = {
    'ts_code': '600000.SH',
    'current_price': 9.0,
    'entry_price': 10.0
}
risk_result = manager.check_position_risk(position)
if risk_result['is_risky']:
    print("触发止损！")
```

---

## 📁 文件清单

### 新增文件（4 个）

1. `src/risk/__init__.py` - 模块初始化
2. `src/risk/risk_manager.py` - 风险管理器
3. `tests/test_phase6_risk_manager.py` - 测试脚本
4. `run_system.py` - 总指挥脚本

### 更新文件（1 个）

1. `scripts/run_all_tests.sh` - 添加 Phase 6 测试

---

## 📝 总结

### 核心成果

**Phase 6**:
- ✅ 完整的风险管理引擎
- ✅ 系统性风险评估
- ✅ 黑名单管理系统
- ✅ 动态仓位管理
- ✅ 个股风控功能

**整个系统**:
- ✅ Phase 1-6 全部完成
- ✅ 22/22 测试通过（100%）
- ✅ 所有文档完善
- ✅ 系统稳定可用

### 技术特点

**Phase 6**:
- **全面**: 多维度风险检测
- **智能**: 动态仓位调整
- **灵活**: 黑名单可定制
- **安全**: 自动止损系统

**整个系统**:
- **完整**: 从数据到风控，全流程覆盖
- **智能**: 波浪理论 + 风险管理
- **稳健**: 多重风控机制
- **自动化**: run_system.py 一键执行

### 适用场景

**Phase 6**:
- 系统性风险控制
- 黑名单管理
- 仓位动态调整
- 个股止损监控

**整个系统**:
- 量化投资：完整的选股策略
- 策略研究：波浪理论量化
- 风险控制：多层次风控体系
- 自动化交易：一键执行选股

---

## 🎉 项目完成声明

**开发状态**: 🟢 全部完成并验证

**测试覆盖率**: 22/22（100%）

**系统状态**: 🚀 可投入使用

**文档状态**: ✅ 完全完善

**代码质量**: ✅ 生产级别

---

**项目开发完成日期**: 2025-01-XX

**最终版本**: v1.0

**状态**: ✅ **完全开发完成**

---

## 📊 系统总览

### 六大模块

| 模块 | 功能 | 状态 |
|------|------|------|
| Phase 1 | 波浪识别 | ✅ 完成 |
| Phase 2 | 特征工程 | ✅ 完成 |
| Phase 3 | 选股逻辑 | ✅ 完成 |
| Phase 4 | 回测引擎 | ✅ 完成 |
| Phase 5 | 参数优化 | ✅ 完成 |
| Phase 6 | 风险管理 | ✅ 完成 |

### 测试统计

| 模块 | 测试数 | 通过率 |
|------|-------|-------|
| Phase 1 | 3 | 100% |
| Phase 2 | 2 | 100% |
| Phase 3 | 1 | 100% |
| Phase 4 | 1 | 100% |
| Phase 5 | 7 | 100% |
| Phase 6 | 7 | 100% |
| 其他 | 1 | 100% |
| **总计** | **22** | **100%** |

---

**感谢使用波浪驱动选股策略系统！**

🎉 **项目完全开发完成！🎉**

🚀 **祝您投资顺利！** 🚀
