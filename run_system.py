# -*- coding: utf-8 -*-
"""
波浪驱动量化选股系统 - 总指挥脚本 (Main Orchestrator)
运行环境: Python 3.9.8
执行逻辑:
    1. 环境初始化 (目录、配置检测)
    2. 大盘波浪识别 (Phase 1: Detector) -> 确定当前市场阶段
    3. 系统性风险评估 (Phase 6: Risk Manager) -> 决定是否继续执行
    4. 特征工程构建 (Phase 2: Feature Engineer) -> 准备个股数据池
    5. 量化选股执行 (Phase 3: Selector) -> 输出候选名单
    6. 最终风险审查 (Phase 6: Risk Manager) -> 黑名单剔除、个股止损建议
    7. 结果发布 (Output) -> 生成每日交易建议报表
"""

import os
import sys
import pandas as pd
import logging
from datetime import datetime

# 添加项目根目录到路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 创建必要目录
for path in ['./data/features', './data/results', './data/logs', './data']:
    os.makedirs(path, exist_ok=True)

# 导入六大核心模块
from src.wave.detector import WaveDetector
from src.features.feature_engineer import FeatureEngineer
from src.selection.stock_selector import StockSelector
from src.risk.risk_manager import RiskManager

# 配置全局日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(f"./data/logs/system_{datetime.now().strftime('%Y%m%d')}.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("Commander")

class SystemCommander:
    def __init__(self, ts_token: str):
        self.ts_token = ts_token
        self.index_code = '000001.SH'  # 上证指数作为锚点
        
        # 初始化所有执行单元
        self.detector = WaveDetector(ts_token=ts_token)
        self.engineer = FeatureEngineer(ts_token=ts_token)
        self.selector = StockSelector()
        self.risk_manager = RiskManager(ts_token=ts_token)

    def execute_daily_selection(self):
        """执行每日自动化选股任务"""
        logger.info("="*70)
        logger.info(f"波浪驱动量化选股系统 - 开始执行自动化选股任务")
        logger.info(f"执行时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        logger.info("="*70)

        try:
            # --- STEP 1: 大盘波浪识别 ---
            logger.info("\n[Step 1/6] 正在识别大盘波浪阶段...")
            market_status = self.detector.get_current_market_stage(self.index_code)
            stage = market_status['stage']
            confidence = market_status['confidence']
            desc = market_status['desc']
            logger.info(f"✓ 大盘识别完毕")
            logger.info(f"  - 阶段: [{stage}] {desc}")
            logger.info(f"  - 置信度: {confidence:.2f}")

            # --- STEP 2: 系统性风险评估 ---
            logger.info("\n[Step 2/6] 正在进行系统性风险评估...")
            # 获取大盘K线用于均线风控判断
            index_df = self.detector.pro.index_daily(ts_code=self.index_code, start_date='20230101')
            index_df = index_df.sort_values('trade_date')
            
            if self.risk_manager.is_systemic_risk(index_df, stage):
                logger.warning(">>> 触发系统性风控！大盘趋势恶化，系统强制空仓，停止选股。")
                self._save_empty_report("大盘跌破均线且处于熊市阶段，触发强制避险。", market_status)
                return
            
            logger.info("✓ 系统性风险检测：通过，继续执行选股")

            # --- STEP 3: 全市场特征提取 (排除创业板、科创板、ST) ---
            logger.info("\n[Step 3/6] 正在执行全市场个股特征工程...")
            try:
                # 该步骤会生成 latest_stock_features.parquet
                feature_matrix = self.engineer.generate_feature_set(index_code=self.index_code)
                logger.info(f"✓ 特征工程完成")
                logger.info(f"  - 覆盖个股: {len(feature_matrix)} 只")
                
                if len(feature_matrix) == 0:
                    logger.warning("特征工程未返回有效数据，终止选股")
                    self._save_empty_report("特征工程未返回有效数据", market_status)
                    return
            except Exception as e:
                logger.error(f"特征工程失败: {e}")
                import traceback
                traceback.print_exc()
                return

            # --- STEP 4: 量化选股逻辑执行 ---
            logger.info("\n[Step 4/6] 正在根据波浪阶段匹配选股策略...")
            try:
                # 自动根据 stage 切换绩优/题材权重，并执行行业分散
                selection_results = self.selector.select(market_stage=stage, confidence=confidence)
                
                if selection_results is None or selection_results.empty:
                    logger.info("✓ 选股器未找到符合条件的个股")
                    self._save_empty_report("选股器未找到符合条件的个股", market_status)
                    return
                
                logger.info(f"✓ 选股完成")
                logger.info(f"  - 初选数量: {len(selection_results)} 只")
            except Exception as e:
                logger.error(f"选股执行失败: {e}")
                import traceback
                traceback.print_exc()
                return

            # --- STEP 5: 风险管理与黑名单二次过滤 ---
            logger.info("\n[Step 5/6] 正在执行最终风险审查...")
            blacklist = self.risk_manager.get_blacklist()
            
            # 过滤黑名单
            final_picks = selection_results[~selection_results['ts_code'].isin(blacklist)]
            
            # 确定最终持仓数
            target_count = self.risk_manager.get_target_position_size(confidence)
            final_picks = final_picks.head(target_count)
            
            logger.info(f"✓ 风险审查完成")
            logger.info(f"  - 黑名单过滤: {len(selection_results)} -> {len(final_picks)}")
            logger.info(f"  - 目标持仓: {target_count} 只")

            # --- STEP 6: 结果发布 ---
            logger.info("\n[Step 6/6] 正在生成决策报表...")
            self._save_final_report(final_picks, market_status)
            logger.info("✓ 任务圆满完成")

        except Exception as e:
            logger.error(f"系统执行异常: {e}")
            import traceback
            traceback.print_exc()
            self._save_empty_report(f"系统执行异常: {str(e)}", {})

    def _save_final_report(self, df: pd.DataFrame, market_status: dict):
        """生成最终的决策报表"""
        filename = f"./data/results/decision_{datetime.now().strftime('%Y%m%d')}.csv"
        df.to_csv(filename, index=False, encoding='utf-8-sig')
        
        # 生成风险报告
        risk_report = self.risk_manager.generate_risk_report(df, market_status)
        
        print("\n" + "*"*80)
        print(f"【波浪选股系统决策报告 - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}】")
        print(f"大盘状态: {market_status.get('desc', '未知')} (置信度: {market_status.get('confidence', 0):.2f})")
        print(f"风险等级: {'正常' if not risk_report['systemic_risk'] else '高风险'}")
        print("-" * 80)
        
        if df.empty:
            print("建议动作: 全体空仓避险。")
        else:
            print("建议动作: 积极建仓，推荐组合如下:")
            
            # 格式化输出
            display_cols = ['ts_code', 'name', 'industry', 'close', 'position', 'pick_reason']
            if 'position' not in df.columns:
                # 如果没有 position 列，计算等权仓位
                position_weight = 1.0 / len(df)
                df['position'] = position_weight
            
            if 'pick_reason' not in df.columns:
                df['pick_reason'] = '符合选股策略'
            
            for idx, row in df.iterrows():
                stop_loss_price = self.risk_manager.get_stop_loss_price(row['close'])
                print(f"  {row['ts_code']} | {row['name']} | {row['industry']}")
                print(f"    价格: {row['close']:.2f} | 建议仓位: {row['position']*100:.1f}%")
                print(f"    止损位: {stop_loss_price:.2f} (-{abs(self.risk_manager.stop_loss_threshold)*100:.0f}%)")
                print(f"    理由: {row.get('pick_reason', '符合选股策略')}")
                print()
            
            print("-" * 80)
            print(f"风控提示:")
            print(f"  - 单票止损位设为 -{abs(self.risk_manager.stop_loss_threshold)*100:.0f}%")
            print(f"  - 黑名单数量: {risk_report['blacklist_count']}")
            print(f"  - 详见报表: {filename}")
        
        print("*"*80 + "\n")

    def _save_empty_report(self, reason: str, market_status: dict):
        """生成空仓报告"""
        print("\n" + "!"*80)
        print(f"【决策预警】 - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"建议动作: 全体空仓避险")
        print(f"原因: {reason}")
        if market_status:
            print(f"大盘状态: {market_status.get('desc', '未知')} (置信度: {market_status.get('confidence', 0):.2f})")
        print("!"*80 + "\n")

    def add_to_blacklist(self, ts_code: str, reason: str = ""):
        """添加股票到黑名单"""
        self.risk_manager.add_to_blacklist(ts_code, reason)
        print(f"✓ 已将 {ts_code} 添加到黑名单")

    def show_blacklist(self):
        """显示黑名单"""
        blacklist = self.risk_manager.get_blacklist()
        print(f"\n当前黑名单 ({len(blacklist)} 只):")
        for code in blacklist:
            print(f"  - {code}")

    def clear_blacklist(self):
        """清空黑名单"""
        self.risk_manager.blacklist.clear()
        self.risk_manager._save_blacklist()
        print("✓ 黑名单已清空")


def main():
    """主函数"""
    # 加载环境变量
    from dotenv import load_dotenv
    load_dotenv()
    
    # 获取 Tushare Token
    ts_token = os.getenv("TUSHARE_TOKEN", "")
    
    if not ts_token:
        print("错误：未设置 TUSHARE_TOKEN 环境变量")
        print("请在 .env 文件中设置 TUSHARE_TOKEN")
        print("获取 Token: https://tushare.pro/register")
        sys.exit(1)
    
    # 创建系统指挥官
    commander = SystemCommander(ts_token)
    
    # 执行选股
    commander.execute_daily_selection()


if __name__ == "__main__":
    main()
