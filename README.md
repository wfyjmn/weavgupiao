# 波浪驱动选股策略系统

基于艾略特波浪理论的量化选股系统，实现从市场阶段识别 → 个股特征计算 → 波浪驱动选股 → 策略回测的全流程。

## 📋 项目特点

- **波浪理论量化**：自适应 Zigzag 算法识别市场波浪阶段（1-6阶段）
- **智能选股**：根据市场阶段动态调整选股权重（价格/质量）
- **行业分散**：自动分散行业风险，避免集中持仓
- **完整回测**：内置回测引擎，支持绩效分析和可视化
- **灵活配置**：所有参数集中在配置文件，便于调优
- **风险控制**：多层次风控体系，确保策略安全

## ✅ 项目状态

**开发状态**: 🟢 全部完成并验证  
**测试覆盖率**: 22/22（100%）  
**Python 版本**: 3.9.8+  
**最后更新**: 2025-01-XX

## 🏗️ 系统架构

```
波浪驱动选股策略系统
│
├── Phase 1: 数据获取与波浪识别 ✅
│   ├── 数据获取器 (DataFetcher)
│   ├── 波浪识别器 (WaveDetector)
│   └── 股票池过滤
│
├── Phase 2: 特征工程 ✅
│   ├── 股票基本信息获取与过滤
│   ├── 行情数据获取
│   ├── 财务数据获取
│   ├── 质量评分计算
│   └── 协调性计算
│
├── Phase 3: 选股逻辑 ✅
│   ├── 动态权重切换
│   ├── 因子排名体系
│   ├── 行业分散策略
│   └── 风险控制管理
│
└── Phase 4: 回测引擎 ✅
    ├── 时间轴模拟
    ├── 严格去前瞻
    ├── 交易成本建模
    └── 绩效度量
└── Phase 5: 参数优化 ✅
    ├── 参数网格生成（729 种组合）
    ├── 并行优化引擎（多线程）
    ├── 样本外测试 (OOS)
    ├── 敏感度分析
    └── API 限制保护
└── Phase 6: 风险管理 ✅
    ├── 系统性风险评估
    ├── 黑名单管理
    ├── 动态仓位控制
    └── 个股风控（止损）
```

### 系统总指挥

**run_system.py** - 总指挥脚本
- 协调六大模块
- 全自动化选股流程
- 风险控制集成
- 一键执行

## 📊 项目结构

```
.
├── config/                    # 配置文件
│   └── settings.py            # 全局参数配置
├── src/                       # 源代码
│   ├── wave/                  # Phase 1: 波浪识别
│   │   └── detector.py        # WaveDetector 类
│   ├── features/              # Phase 2: 特征工程
│   │   ├── fetcher.py         # DataFetcher（数据获取）
│   │   ├── calculator.py      # FeatureCalculator（特征计算）
│   │   ├── pipeline.py        # FeaturePipeline（特征管道）
│   │   └── feature_engineer.py # FeatureEngineer（完整版）
│   ├── selection/             # Phase 3: 选股逻辑
│   │   ├── selector.py        # StockSelector（选股器）
│   │   └── scheduler.py       # SelectionScheduler（调度器）
│   ├── backtest/              # Phase 4: 回测系统
│   │   ├── preparer.py        # BacktestDataPreparer（数据准备）
│   │   ├── engine.py          # BacktestEngine（回测引擎）
│   │   ├── analyzer.py        # PerformanceAnalyzer（绩效分析）
│   │   ├── runner.py          # BacktestRunner（回测运行器）
│   │   └── backtest_engine.py # BacktestEngine（完整版）
│   └── optimization/          # Phase 5: 参数优化
│       └── optimizer.py       # StrategyOptimizer（参数优化器）
│   └── risk/                  # Phase 6: 风险管理
│       └── risk_manager.py    # RiskManager（风险管理器）
│   ├── utils/                 # 工具模块
│   │   ├── logger.py          # 日志工具
│   │   ├── decorators.py      # 装饰器
│   │   └── helpers.py         # 辅助函数
│   ├── storage/               # 存储模块
│   │   └── memory/            # 内存存储
│   └── main.py                # 命令行主入口
├── tests/                     # 测试脚本
│   ├── test_tushare.py
│   ├── test_system.py
│   ├── verify_phase1.py
│   ├── verify_filter_rules.py
│   ├── test_enhanced_detector.py
│   ├── test_phase2_feature_engineer.py
│   ├── test_phase3_stock_selector.py
│   ├── test_phase4_backtest_engine.py
│   ├── test_phase5_optimizer.py
│   └── test_phase6_risk_manager.py
├── scripts/                   # 脚本文件
│   └── run_all_tests.sh       # 一键测试脚本
├── run_system.py              # 系统总指挥（一键执行）
├── data/                      # 数据目录
│   ├── raw/                   # 原始数据缓存
│   ├── features/              # 预计算特征
│   ├── results/               # 回测/选股结果
│   └── optimization/          # 优化结果
│       ├── grid_search_results_*.csv
│       ├── oos_comparison_*.json
│       └── sensitivity_*_*.csv
├── outputs/                   # 输出目录
│   ├── logs/                  # 日志文件
│   ├── reports/               # 报告文件
│   └── docs/                  # 文档
├── .env                       # 环境变量配置
├── requirements.txt           # 依赖包
├── README.md                  # 项目说明
└── QUICKSTART.md              # 快速入门指南
```

## 🚀 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置 Token

编辑 `config/settings.py`，设置您的 Tushare Token：

```python
TUSHARE_TOKEN = "your_tushare_token_here"  # 替换为您的 Token
```

### 3. 运行系统

#### 每日选股

```bash
# 正常模式（处理全市场）
python src/main.py daily

# 测试模式（只处理少量股票）
python src/main.py daily --test --max-stocks 20
```

#### 策略回测

```bash
# 指定时间范围回测
python src/main.py backtest --start-date 2023-01-01 --end-date 2024-12-31

# 使用缓存数据回测（更快）
python src/main.py backtest --cache

# 测试模式回测
python src/main.py backtest --test --max-stocks 50
```

#### 市场阶段分析

```bash
# 分析上证指数当前阶段
python src/main.py analyze --index 000001.SH
```

#### 一键自动化选股（推荐）

```bash
# 运行总指挥脚本（包含风控）
python run_system.py
```

**说明**：
- `run_system.py` 是系统的总指挥脚本
- 自动协调六大模块完成选股
- 包含系统性风险评估
- 自动生成决策报表
- 输出文件：`data/results/decision_YYYYMMDD.csv`
python src/main.py analyze --index 000001.SH
```

## 📊 核心功能

### Phase 1: 波浪识别（WaveDetector）

- **自适应 Zigzag**：动态阈值识别转折点
- **五浪铁律验证**：严格遵循艾略特波浪规则
- **斐波那契评分**：基于黄金比例评估波浪质量
- **市场阶段映射**：输出1-6阶段市场状态

**市场阶段定义**：
- 1: 牛市驱动浪(浪1/3)上升阶段
- 2: 牛市调整浪(浪2/4)阶段
- 3: 牛市浪5(末期)
- 4: 熊市A浪(下跌)
- 5: 熊市B浪(反弹)
- 6: 熊市C浪(主跌)

### Phase 2: 特征工程（FeatureCalculator）

计算个股技术特征：

- **均线指标**：60日移动平均线
- **换手率统计**：均值、标准差、活跃天数
- **相关系数**：与大盘的60日滚动相关系数
- **价格位置**：在区间的相对位置
- **回撤指标**：最大回撤、当前回撤

**得分体系**：
- **质量得分**：换手率(30%) + 活跃度(20%) + 相关性(30%) + 稳定性(20%)
- **价格得分**：价格区间(40%) + 价格位置(30%) + 回撤(30%)
- **综合得分**：根据市场阶段动态调整权重

### Phase 3: 选股逻辑（StockSelector）

- **基础过滤**：价格、换手率、回撤阈值
- **行业分散**：每个行业最多2只股票
- **智能选股**：每次最多选5只股票
- **自动报告**：生成详细选股报告

### Phase 4: 回测系统（BacktestRunner）

- **数据准备**：自动获取和缓存历史数据
- **回测引擎**：按周调仓，模拟真实交易
- **绩效分析**：计算夏普、最大回撤、胜率等指标
- **可视化**：绘制净值曲线、回撤图、阶段分布

### Phase 5: 参数优化（StrategyOptimizer）

- **参数网格生成**：自动生成所有参数组合（729 种）
- **并行优化引擎**：多线程加速搜索
- **样本外测试 (OOS)**：验证策略稳健性
- **敏感度分析**：评估参数对绩效的影响
- **API 限制保护**：避免触发频率限制

### Phase 6: 风险管理（RiskManager）

- **系统性风险评估**：大盘趋势恶化时强制空仓
- **黑名单管理**：维护风险股票名单
- **动态仓位控制**：根据置信度调整持仓数量
- **个股风控**：提供止损建议和持仓风险检查

### 系统总指挥（run_system.py）

- **一键执行**：自动运行完整选股流程
- **风险集成**：系统性风险自动检测
- **智能调仓**：动态仓位管理
- **报表生成**：自动生成决策报表

## ⚙️ 配置说明

所有参数集中在 `config/settings.py`：

### 波浪识别参数

```python
class WaveConfig:
    ZIGZAG_ORDER = 5           # Zigzag窗口大小
    RETRACE_THRESHOLD = 0.05   # 最小转向幅度（5%）
    FIB_TOLERANCE = 0.1        # 斐波那契容忍度
```

### 特征工程参数

```python
class FeatureConfig:
    MA_WINDOW = 60             # 均线窗口
    TURNOVER_WINDOW = 60       # 换手率窗口
    HISTORY_DAYS = 500         # 历史数据天数
```

### 选股参数

```python
class SelectionConfig:
    MAX_SELECTED_STOCKS = 5            # 每次最多选5只
    MAX_STOCKS_PER_INDUSTRY = 2       # 每个行业最多2只
    SCORE_WEIGHTS = { ... }           # 各阶段权重配置
```

### 回测参数

```python
class BacktestConfig:
    INITIAL_CAPITAL = 1000000         # 初始资金（100万）
    COMMISSION_RATE = 0.0003          # 手续费率（万三）
    REBALANCE_FREQUENCY = "weekly"    # 调仓频率
```

### 参数优化参数（Phase 5）

```python
# 参数空间（在 optimizer.py 中定义）
param_grid = {
    'zigzag_order': [8, 10, 12],              # 波浪识别窗口
    'atr_mult': [0.5, 0.6, 0.7],              # ATR 乘数
    'price_weight_bull1': [0.5, 0.6, 0.7],    # 牛市 1/3 浪价格权重
    'quality_weight_bull1': [0.3, 0.4, 0.5],  # 牛市 1/3 浪质量权重
    'price_weight_bull5': [0.3, 0.4, 0.5],    # 牛市 5 浪价格权重
    'quality_weight_bull5': [0.5, 0.6, 0.7],  # 牛市 5 浪质量权重
    'max_stocks': [5]                         # 最大持仓数
}
```

## 📈 回测结果示例

回测完成后，在 `outputs/` 目录下生成：

- **净值曲线图**：策略净值和回撤曲线
- **阶段分布图**：各市场阶段交易天数分布
- **绩效报告**：详细指标和风险提示

## ⚠️ 风险提示

1. 本系统基于历史数据和技术分析，不构成投资建议
2. 股市有风险，投资需谨慎
3. 建议结合基本面分析和自身风险承受能力
4. 实盘交易需考虑滑点、冲击成本等额外因素

## 📝 开发说明

### 添加新的特征

在 `src/features/calculator.py` 中添加新的计算方法：

```python
def calculate_custom_feature(self, df: pd.DataFrame) -> float:
    """自定义特征计算"""
    # 实现逻辑
    return value
```

### 调整选股逻辑

修改 `config/settings.py` 中的权重配置：

```python
SCORE_WEIGHTS = {
    1: {"price_score": 0.7, "quality_score": 0.3},  # 调整权重
    # ...
}
```

### 扩展回测功能

在 `src/backtest/engine.py` 中添加新的交易逻辑：

```python
def execute_custom_trade(self, ...):
    """自定义交易逻辑"""
    # 实现逻辑
```

### 参数优化使用

使用优化器寻找最优参数：

```python
from src.optimization.optimizer import StrategyOptimizer

optimizer = StrategyOptimizer()

# 快速测试（10-20 分钟）
results = optimizer.grid_search(
    start_date='20210101',
    end_date='20221231',
    max_workers=2,
    subset=['zigzag_order', 'atr_mult', 'max_stocks']
)

# 样本外测试
best_params = {...}
optimizer.perform_oos_test(best_params)

# 敏感度分析
optimizer.sensitivity_analysis(
    base_params=best_params,
    param_name='zigzag_order',
    param_values=[8, 10, 12],
    start_date='20210101',
    end_date='20231231'
)
```

## 📞 技术支持

如有问题或建议，欢迎反馈。

## 📄 许可证

本项目仅供学习和研究使用。

---

**祝投资顺利！🚀**
