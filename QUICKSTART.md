# 快速开始指南

## 📋 环境配置

您的 Tushare Token 已配置在 `.env` 文件中，无需额外设置。

## 🚀 快速测试

### 1. 测试 API 连接

```bash
python tests/test_tushare.py
```

### 2. 测试系统功能

```bash
python tests/test_system.py
```

### 3. 市场阶段分析

```bash
python src/main.py --mode analyze --index 000001.SH
```

### 4. 每日选股（测试模式）

```bash
python src/main.py --mode daily --test --max-stocks 20
```

### 5. 策略回测（测试模式）

```bash
python src/main.py --mode backtest --start-date 2023-01-01 --end-date 2024-12-31 --test --max-stocks 50
```

## 📊 完整命令

### 每日选股

```bash
# 正常模式（处理全市场）
python src/main.py --mode daily

# 测试模式（只处理少量股票）
python src/main.py --mode daily --test --max-stocks 20

# 不使用行业分散
python src/main.py --mode daily --no-diversification
```

### 策略回测

```bash
# 指定时间范围
python src/main.py --mode backtest --start-date 2023-01-01 --end-date 2024-12-31

# 使用缓存数据（更快）
python src/main.py --mode backtest --cache

# 测试模式
python src/main.py --mode backtest --test --max-stocks 50
```

### 市场分析

```bash
# 分析上证指数
python src/main.py --mode analyze --index 000001.SH

# 分析沪深300
python src/main.py --mode analyze --index 399300.SZ

# 指定时间范围
python src/main.py --mode analyze --index 000001.SH --start-date 20240101 --end-date 20241231
```

## 📁 输出文件

运行后会在以下目录生成结果：

```
data/
├── raw/                    # 原始数据缓存
├── features/               # 特征数据
└── results/                # 选股和回测结果
    ├── selected_stocks_YYYYMMDD.csv    # 选股结果
    └── backtest_nav.csv                # 回测净值

outputs/
├── logs/                   # 日志文件
├── figures/                # 图表文件
│   ├── equity_curve_YYYYMMDD_HHMMSS.png    # 净值曲线
│   └── stage_distribution_YYYYMMDD_HHMMSS.png  # 阶段分布
└── reports/                # 报告文件
    ├── performance_report_YYYYMMDD_HHMMSS.txt  # 绩效报告
    └── selection_report_YYYYMMDD.txt          # 选股报告
```

## ⚙️ 配置参数

所有参数在 `config/settings.py` 中配置：

### 常用配置

```python
# 选股参数
SelectionConfig.MAX_SELECTED_STOCKS = 5           # 每次选5只
SelectionConfig.MAX_STOCKS_PER_INDUSTRY = 2      # 每行业最多2只

# 回测参数
BacktestConfig.INITIAL_CAPITAL = 1000000         # 初始100万
BacktestConfig.COMMISSION_RATE = 0.0003          # 手续费万三
BacktestConfig.REBALANCE_FREQUENCY = "weekly"    # 每周调仓

# 波浪参数
WaveConfig.RETRACE_THRESHOLD = 0.05              # 回撤阈值5%
WaveConfig.FIB_TOLERANCE = 0.1                   # 斐波那契容忍度10%
```

## 🔧 故障排查

### Token 错误

如果出现 "TUSHARE_TOKEN 未设置" 错误：

1. 检查 `.env` 文件是否存在
2. 确保 `.env` 文件在项目根目录
3. 运行 `python tests/test_tushare.py` 测试连接

### 模块导入错误

如果出现模块导入错误：

```bash
# 确保在项目根目录执行
cd /workspace/projects
python src/main.py --mode analyze
```

### 数据获取失败

如果数据获取失败：

1. 检查网络连接
2. 确认 Tushare Token 有效
3. 等待一段时间后重试（Tushare 有请求频率限制）

## 📈 预期结果

### 选股结果示例

```
选股完成 - 结果摘要
市场阶段: 1
选中股票: 5 只

股票 1:
  代码: 600519.SH
  名称: 贵州茅台
  行业: 食品饮料
  得分: 85.2
...
```

### 回测结果示例

```
回测摘要
回测时间范围: 20230101 - 20241231
股票池数量: 50 只
交易天数: 476 天

收益表现:
  总收益率: 25.36%
  年化收益率: 12.18%

风险指标:
  年化波动率: 18.45%
  最大回撤: 15.23%

风险调整收益:
  夏普比率: 0.52
  卡尔玛比率: 0.80
```

## 🎯 下一步

1. **小规模测试**：使用 `--test --max-stocks 20` 快速验证
2. **参数调优**：根据回测结果调整权重配置
3. **完整回测**：使用历史数据进行完整回测
4. **实盘模拟**：在模拟盘环境中观察策略表现

## ⚠️ 风险提示

- 本系统仅供学习研究使用
- 不构成任何投资建议
- 股市有风险，投资需谨慎
- 建议结合基本面分析使用

---

**祝您使用愉快！** 🚀
