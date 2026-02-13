"""
波浪驱动选股策略系统 - 全局配置文件
集中管理所有可调参数，避免硬编码
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# 加载 .env 文件
load_dotenv()

# ==================== 项目路径配置 ====================
PROJECT_ROOT = Path(__file__).parent.parent
DATA_DIR = PROJECT_ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
FEATURES_DIR = DATA_DIR / "features"
RESULTS_DIR = DATA_DIR / "results"
OUTPUTS_DIR = PROJECT_ROOT / "outputs"
LOGS_DIR = OUTPUTS_DIR / "logs"
FIGURES_DIR = OUTPUTS_DIR / "figures"
REPORTS_DIR = OUTPUTS_DIR / "reports"

# 创建必要的目录
for dir_path in [RAW_DATA_DIR, FEATURES_DIR, RESULTS_DIR, LOGS_DIR, FIGURES_DIR, REPORTS_DIR]:
    dir_path.mkdir(parents=True, exist_ok=True)


# ==================== Tushare 配置 ====================
# 从环境变量读取 Tushare Token（优先从 .env 文件读取）
TUSHARE_TOKEN = os.getenv("TUSHARE_TOKEN", "")

if not TUSHARE_TOKEN:
    raise ValueError(
        "TUSHARE_TOKEN 未设置！\n"
        "请在 .env 文件中设置 TUSHARE_TOKEN\n"
        "获取 Token: https://tushare.pro/register"
    )

# 默认指数代码（大盘参考）
DEFAULT_INDEX_CODE = "000001.SH"  # 上证指数
# 备选指数: "399300.SZ" 沪深300, "000300.SH" 中证100


# ==================== 波浪识别参数（Phase 1） ====================
class WaveConfig:
    # 自适应 Zigzag 参数
    ZIGZAG_ORDER = 5  # 极值识别窗口大小
    ATR_PERIOD = 20  # ATR周期
    RETRACE_THRESHOLD = 0.05  # 最小转向幅度（5%）
    
    # 斐波那契评分
    FIB_TOLERANCE = 0.1  # 斐波那契比率容忍度（±10%）
    
    # 市场阶段定义
    STAGE_MAPPING = {
        1: "牛市驱动浪(1/3浪)上升阶段",
        2: "牛市调整浪(2/4浪)阶段",
        3: "牛市浪5(末期)",
        4: "熊市A浪(下跌)",
        5: "熊市B浪(反弹)",
        6: "熊市C浪(主跌)"
    }


# ==================== 特征工程参数（Phase 2） ====================
class FeatureConfig:
    # 时间窗口
    MA_WINDOW = 60  # 60日均线
    TURNOVER_WINDOW = 60  # 60日换手率均值
    CORRELATION_WINDOW = 60  # 60日滚动相关系数
    
    # 数据获取周期
    HISTORY_DAYS = 500  # 获取历史数据天数
    
    # 过滤规则
    MIN_MARKET_CAP = 0  # 最小市值（亿元），0表示不限制
    MAX_MARKET_CAP = 10000  # 最大市值（亿元）
    MIN_LISTING_DAYS = 180  # 最小上市天数（6个月）
    
    # 活跃度阈值
    ACTIVE_DAYS_THRESHOLD = 30  # 30天内至少有N天换手率>3%


# ==================== 选股逻辑参数（Phase 3） ====================
class SelectionConfig:
    # 选股数量
    MAX_SELECTED_STOCKS = 5  # 每次最多选5只股票
    
    # 行业分散
    MAX_STOCKS_PER_INDUSTRY = 2  # 每个行业最多选2只
    
    # 得分权重
    SCORE_WEIGHTS = {
        1: {"price_score": 0.6, "quality_score": 0.4},  # 牛市驱动浪，价格权重高
        2: {"price_score": 0.5, "quality_score": 0.5},  # 牛市调整浪，平衡
        3: {"price_score": 0.4, "quality_score": 0.6},  # 牛市末期，质量优先
        4: {"price_score": 0.3, "quality_score": 0.7},  # 熊市A浪，质量优先
        5: {"price_score": 0.5, "quality_score": 0.5},  # 熊市B浪，平衡
        6: {"price_score": 0.7, "quality_score": 0.3},  # 熊市C浪，价格优先（抄底）
    }
    
    # 价格得分参数
    PRICE_SCORE_CONFIG = {
        "min_price": 5,      # 最低价格（元）
        "max_price": 100,    # 最高价格（元）
        "min_drawdown": 0.15,  # 最小回撤（15%）
        "max_drawdown": 0.50   # 最大回撤（50%）
    }
    
    # 质量得分参数
    QUALITY_SCORE_CONFIG = {
        "min_turnover_avg": 0.02,  # 最小日均换手率（2%）
        "max_turnover_avg": 0.20,  # 最大日均换手率（20%）
        "min_correlation": 0.5,    # 最小相关系数
        "max_correlation": 0.9,    # 最大相关系数
    }


# ==================== 回测参数（Phase 4） ====================
class BacktestConfig:
    # 回测时间范围
    START_DATE = "2020-01-01"
    END_DATE = "2025-01-01"
    
    # 交易设置
    INITIAL_CAPITAL = 1000000  # 初始资金（100万）
    COMMISSION_RATE = 0.0003   # 手续费率（万三）
    SLIPPAGE = 0.001           # 滑点（0.1%）
    
    # 调仓频率
    REBALANCE_FREQUENCY = "weekly"  # weekly（每周）或 monthly（每月）
    REBALANCE_DAY = 1  # 每周/每月的第几天调仓
    
    # 持仓限制
    MAX_POSITION_RATIO = 0.2  # 单只股票最大仓位（20%）
    MIN_POSITION_RATIO = 0.1  # 单只股票最小仓位（10%）


# ==================== 日志配置 ====================
class LogConfig:
    LEVEL = "INFO"  # DEBUG, INFO, WARNING, ERROR
    FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    DATE_FORMAT = "%Y-%m-%d %H:%M:%S"
    LOG_FILE = LOGS_DIR / "app.log"
    MAX_BYTES = 10 * 1024 * 1024  # 10MB
    BACKUP_COUNT = 5


# ==================== 缓存配置 ====================
class CacheConfig:
    ENABLE_CACHE = True  # 是否启用缓存
    CACHE_EXPIRE_DAYS = 1  # 缓存过期天数


# ==================== 交易时间配置 ====================
class TradingTimeConfig:
    # 开盘时间（时:分）
    MORNING_START = "09:30"
    MORNING_END = "11:30"
    AFTERNOON_START = "13:00"
    AFTERNOON_END = "15:00"
    
    # 选股任务执行时间
    SELECTION_TIME = "08:00"  # 早上8点执行选股任务
