# Phase 2 特征工程模块 - 快速参考

## 🚀 快速开始

### 1. 初始化

```python
from src.features.feature_engineer import FeatureEngineer
import os
from dotenv import load_dotenv

load_dotenv()
ts_token = os.getenv("TUSHARE_TOKEN")

engineer = FeatureEngineer(ts_token=ts_token)
```

### 2. 生成特征矩阵

```python
# 生成特征矩阵
features = engineer.generate_feature_set(index_code='000001.SH')

# 查看结果
print(f"股票数量: {len(features)}")
print(f"特征字段: {list(features.columns)}")
```

### 3. 加载缓存数据

```python
import pandas as pd

features = pd.read_parquet('./data/features/latest_stock_features.parquet')
```

---

## 📊 核心功能

### 过滤规则

| 规则 | 条件 | 说明 |
|------|------|------|
| 代码过滤 | 排除 300, 688, 8, 4 开头 | 排除创业板、科创板、北交所 |
| 名称过滤 | 排除 ST, 退 | 排除高风险股票 |
| 股价过滤 | 5 - 100 元 | 排除极端价格 |
| 上市时间 | >= 365 天 | 排除新股 |
| 成交额 | >= 3000 万元 | 排除流动性差的股票 |

### 质量评分

```python
# 评分规则
质量评分 = ROE得分(40%) + 增速得分(30%) + 市值得分(20%) + PE合理性(10%)

# ROE得分：20% 以上为满分
# 增速得分：50% 以上为满分
# 市值得分：100 亿以上为满分
```

### 协调性

- 当前实现：固定值 0.7
- 未来实现：滚动相关性
- 用途：衡量个股与大盘的相关性

---

## 🎯 常用操作

### 筛选高质量股票

```python
high_quality = features[features['quality_score'] > 0.5]
```

### 筛选特定行业

```python
bank_stocks = features[features['industry'] == '银行']
```

### 组合过滤

```python
filtered = features[
    (features['quality_score'] > 0.3) &
    (features['amount'] > 5000) &
    (features['pe'] > 0) &
    (features['pe'] < 30)
]
```

### 排序输出

```python
# 按质量评分排序
top_stocks = features.nlargest(10, 'quality_score')

# 按成交额排序
top_volume = features.nlargest(10, 'amount')
```

---

## 📋 特征字段说明

### 基本信息
- `ts_code`: 股票代码
- `name`: 股票名称
- `industry`: 所属行业
- `list_date`: 上市日期
- `market`: 市场类型

### 行情数据
- `close`: 收盘价
- `open`: 开盘价
- `high`: 最高价
- `low`: 最低价
- `amount`: 成交额（万元）
- `vol`: 成交量（手）

### 指标数据
- `pe`: 市盈率
- `pb`: 市净率
- `turnover_rate`: 换手率
- `volume_ratio`: 量比
- `circ_mv`: 流通市值（万元）

### 财务数据
- `roe`: 净资产收益率
- `yoyprofit`: 净利润同比增长率

### 计算特征
- `days_since_list`: 上市天数
- `quality_score`: 质量评分（0-1）
- `coordination`: 协调性（0-1）

---

## ⚠️ 常见问题

### Q1: 财务数据不完整？

**A**: 当前实现使用前 100 只股票作为样本获取财务数据。如需完整数据，需要分批获取。

### Q2: 协调性为什么是固定值？

**A**: 当前简化实现，未来将使用滚动相关性计算真实的协调性。

### Q3: 如何调整过滤条件？

**A**: 修改 `FeatureEngineer` 的初始化参数：

```python
engineer = FeatureEngineer(
    ts_token=ts_token,
    price_range=(3, 150),      # 调整股价区间
    min_vol_amount=5000,       # 调整最小成交额
    min_list_days=180          # 调整最小上市天数
)
```

### Q4: 如何自定义质量评分权重？

**A**: 修改 `compute_quality_score` 方法中的权重参数。

---

## 🔧 性能优化

### 1. 使用缓存

```python
# 首次生成后，数据会自动缓存到 ./data/features/latest_stock_features.parquet
# 后续可直接从缓存加载
```

### 2. 批量处理

```python
# 一次性过滤多个条件，减少中间变量
filtered = features[
    (features['quality_score'] > 0.3) &
    (features['amount'] > 5000)
]
```

### 3. 使用向量化操作

```python
# 使用 Pandas 向量化操作，避免循环
features['custom_score'] = (
    features['roe'] * 0.4 +
    features['yoyprofit'] * 0.3
)
```

---

## 📈 数据统计

### 典型数据规模

| 指标 | 值 |
|------|-----|
| 初始股票数量 | 3812 只 |
| 过滤后数量 | 3242 只 |
| 过滤率 | 14.9% |
| 财务数据覆盖 | 样本 87 只 |

### 质量评分分布

| 指标 | 值 |
|------|-----|
| 平均分 | 0.13 |
| 中位数 | 0.13 |
| 最高分 | 0.67 |
| 最低分 | 0.01 |

---

## 🚀 高级用法

### 与波浪识别集成

```python
from src.wave.detector import WaveDetector

# 识别市场阶段
detector = WaveDetector()
market_info = detector.detect_market_stage(df_index)

# 根据市场阶段选择策略
if market_info['stage'] in [1, 2]:
    # 牛市早期：高质量蓝筹
    selected = features[features['quality_score'] > 0.5]
else:
    # 牛市后期：题材股
    selected = features.nlargest(100, 'quality_score')
```

### 自定义特征

```python
# 添加自定义特征
features['custom_score'] = (
    features['quality_score'] * 0.7 +
    features['coordination'] * 0.3
)
```

### 批量导出

```python
# 导出到 CSV
features.to_csv('features.csv', index=False)

# 导出到 Excel
features.to_excel('features.xlsx', index=False)
```

---

## 📚 相关文档

- [Phase 2 特征工程测试报告](./phase2_feature_engineer_report.md)
- [Phase 2 集成报告](./phase2_integration_report.md)
- [系统使用指南](../README.md)

---

**快速参考版本**: v1.0  
**最后更新**: 2025-01-XX
