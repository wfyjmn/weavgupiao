# Phase 3 波浪驱动选股器 - 快速参考

## 🚀 快速开始

### 1. 基本使用

```python
from src.selection.stock_selector import StockSelector

# 初始化
selector = StockSelector()

# 选股
results = selector.select(market_stage=1, confidence=0.85)

# 查看结果
print(results)
```

### 2. 集成使用

```python
from src.selection.stock_selector import run_daily_selection

# 模拟 Phase 1 输出
stage_info = {'stage': 1, 'confidence': 0.85}

# 执行选股
run_daily_selection(stage_info)
```

---

## 📊 选股策略

### 阶段映射

| Phase 1 阶段 | 选股策略 | 选股逻辑 |
|--------------|----------|----------|
| 1 | 绩优驱动 | 质量(60%) + 协调性(30%) + 价格(10%) |
| 2 | 末期补涨 | 反向质量(40%) + 低价(40%) + 协调性(20%) |
| 3 | 绩优驱动 | 质量(60%) + 协调性(30%) + 价格(10%) |
| 4-6 | 空仓 | 自动空仓避险 |

### 权重分配

**牛市 1/3 浪（阶段 1/3）**：
- 质量分：60%
- 协调性：30%
- 价格：10%

**牛市 5 浪（阶段 2）**：
- 反向质量分：40%（选质量差的）
- 低价分：40%
- 协调性：20%

---

## 🎯 常用操作

### 按阶段选股

```python
# 牛市 1/3 浪
results = selector.select(market_stage=1, confidence=0.85)

# 牛市 5 浪
results = selector.select(market_stage=2, confidence=0.65)

# 熊市（自动空仓）
results = selector.select(market_stage=4, confidence=0.50)
```

### 查看选股结果

```python
# 查看基本信息
print(results[['ts_code', 'name', 'industry', 'close']])

# 查看评分
print(results[['ts_code', 'final_score', 'pick_reason']])

# 查看仓位
print(results[['ts_code', 'position', 'stop_loss']])
```

### 保存结果

```python
# 保存为 CSV
results.to_csv('selection_results.csv', index=False)

# 保存为 Excel
results.to_excel('selection_results.xlsx', index=False)
```

---

## 📋 输出字段说明

### 基本信息
- `ts_code`: 股票代码
- `name`: 股票名称
- `industry`: 所属行业
- `close`: 收盘价

### 评分信息
- `final_score`: 最终得分（0-1）
- `pick_reason`: 选股原因

### 风控信息
- `position`: 建议仓位（%）
- `stop_loss`: 止损价

---

## ⚠️ 常见问题

### Q1: 为什么没有选中股票？

**A**: 可能的原因：
1. 特征数据文件不存在或为空
2. 当前市场阶段为 4-6（熊市/调整浪）
3. 过滤条件过于严格

### Q2: 如何调整选股数量？

**A**: 修改配置文件中的 `MAX_STOCKS` 参数：

```python
# 在 config/settings.py 中
MAX_STOCKS = 10  # 改为 10 只
```

### Q3: 如何调整止损比例？

**A**: 修改配置文件中的 `STOP_LOSS_RATIO` 参数：

```python
# 在 config/settings.py 中
STOP_LOSS_RATIO = 0.10  # 改为 10% 止损
```

### Q4: 为什么不同阶段选股结果差异很大？

**A**: 这是正常现象：
- 牛市 1/3 浪：选绩优蓝筹，价格较高，质量较好
- 牛市 5 浪：选题材低价股，价格较低，质量较差
- 这符合波浪理论的资金轮动规律

### Q5: 如何自定义选股权重？

**A**: 修改 `StockSelector._compute_final_score()` 方法中的权重参数。

---

## 🔧 高级用法

### 自定义特征路径

```python
# 使用自定义特征文件
selector = StockSelector(feature_path='./my_features.parquet')
```

### 批量选股

```python
# 测试多个阶段
for stage in [1, 2, 3]:
    results = selector.select(market_stage=stage, confidence=0.80)
    print(f"阶段 {stage}: 选中 {len(results)} 只股票")
```

### 筛选特定行业

```python
# 筛选银行股
bank_stocks = results[results['industry'] == '银行']

# 筛选科技股
tech_stocks = results[results['industry'].str.contains('计算机|软件')]
```

### 按分数排序

```python
# 按得分排序
sorted_results = results.sort_values('final_score', ascending=False)

# 查看前 3 名
top3 = sorted_results.head(3)
```

---

## 📈 数据统计

### 典型数据规模

| 指标 | 值 |
|------|-----|
| 输入股票数量 | 3242 只 |
| 选中股票数量 | 5 只（默认） |
| 选中比例 | 0.15% |
| 行业分散度 | 5 个不同行业 |

### 不同阶段对比

| 阶段 | 平均得分 | 平均价格 | 总仓位 |
|------|----------|----------|--------|
| 1（绩优驱动） | 0.716 | 5.45 | 85% |
| 2（末期补涨） | 0.603 | 6.03 | 65% |

---

## 🚀 完整流程示例

### 端到端选股流程

```python
# 1. 波浪识别
from src.wave.detector import WaveDetector
detector = WaveDetector()
market_info = detector.get_current_market_stage('000001.SH')

print(f"市场阶段: {market_info['stage']}")
print(f"置信度: {market_info['confidence']:.2f}")

# 2. 特征工程（如果需要更新）
from src.features.feature_engineer import FeatureEngineer
engineer = FeatureEngineer(ts_token=ts_token)
features = engineer.generate_feature_set()

# 3. 选股
from src.selection.stock_selector import StockSelector
selector = StockSelector()
results = selector.select(market_info['stage'], market_info['confidence'])

# 4. 查看结果
print("\n选股结果:")
print(results[['ts_code', 'name', 'industry', 'close', 'final_score', 'position', 'stop_loss']])

# 5. 保存结果
results.to_csv(f'selection_{datetime.now().strftime("%Y%m%d")}.csv', index=False)
```

---

## 🔍 调试技巧

### 查看中间结果

```python
# 加载特征数据
df = selector._load_data()

# 计算排名分数
df_ranked = selector._calculate_rank_scores(df)

# 查看排名分数
print(df_ranked[['ts_code', 'name', 'score_quality', 'score_corr', 'score_low_price']].head(10))
```

### 调整参数测试

```python
# 测试不同的置信度
for conf in [0.5, 0.7, 0.9]:
    results = selector.select(market_stage=1, confidence=conf)
    print(f"置信度 {conf}: 总仓位 {results['position'].sum():.1%}")
```

---

## 📚 相关文档

- [Phase 3 选股器测试报告](../reports/phase3_stock_selector_report.md)
- [Phase 3 集成报告](../reports/phase3_integration_report.md)
- [系统使用指南](../README.md)

---

## 🎯 最佳实践

### 1. 定期更新特征数据

```python
# 每日更新特征数据
from src.features.feature_engineer import FeatureEngineer
engineer = FeatureEngineer(ts_token=ts_token)
features = engineer.generate_feature_set()
```

### 2. 严格遵守止损纪律

```python
# 每日检查止损
for idx, row in results.iterrows():
    current_price = get_current_price(row['ts_code'])
    if current_price < row['stop_loss']:
        print(f"止损触发: {row['name']} 当前价 {current_price} < 止损价 {row['stop_loss']}")
```

### 3. 根据市场调整仓位

```python
# 置信度高时高仓位，置信度低时低仓位
if market_info['confidence'] > 0.8:
    print("高置信度，建议满仓")
elif market_info['confidence'] > 0.6:
    print("中等置信度，建议半仓")
else:
    print("低置信度，建议轻仓")
```

---

**快速参考版本**: v1.0  
**最后更新**: 2025-01-XX
