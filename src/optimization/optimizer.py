# -*- coding: utf-8 -*-
"""
Phase 5: 参数优化与稳健性测试模块
功能：
    1. 参数网格生成：覆盖波浪识别与选股权重。
    2. 并行优化引擎：利用多核CPU加速回测搜索。
    3. 样本外测试 (OOS)：验证策略在未见数据上的表现。
    4. 敏感度分析：评估单一参数变动对绩效的影响。
"""

import os
import sys
import pandas as pd
import numpy as np
import logging
import itertools
import time
from dataclasses import dataclass, asdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from typing import Dict, List, Optional, Tuple
import json

# 添加项目根目录到路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 导入前序模块
from src.backtest.backtest_engine import BacktestEngine
from config.settings import WaveConfig, SelectionConfig

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

@dataclass
class ConfigSet:
    """参数配置集合类"""
    zigzag_order: int
    atr_mult: float
    price_weight_bull1: float  # 牛市1/3浪价格权重
    quality_weight_bull1: float  # 牛市1/3浪质量权重
    price_weight_bull5: float  # 牛市5浪价格权重
    quality_weight_bull5: float  # 牛市5浪质量权重
    max_stocks: int
    
    def to_dict(self) -> Dict:
        """转换为字典"""
        return asdict(self)
    
    @staticmethod
    def from_dict(d: Dict) -> 'ConfigSet':
        """从字典创建"""
        return ConfigSet(**d)

class StrategyOptimizer:
    def __init__(self, ts_token: str):
        self.ts_token = ts_token
        
        # 定义搜索空间（简化版本，减少组合数以提高速度）
        self.param_grid = {
            'zigzag_order': [8, 10, 12],
            'atr_mult': [0.5, 0.6, 0.7],
            'price_weight_bull1': [0.5, 0.6, 0.7],
            'quality_weight_bull1': [0.3, 0.4, 0.5],
            'price_weight_bull5': [0.3, 0.4, 0.5],
            'quality_weight_bull5': [0.5, 0.6, 0.7],
            'max_stocks': [5]
        }
        
        # API 调用限制保护
        self.last_api_call = 0
        self.min_api_interval = 0.5  # 每次API调用最少间隔0.5秒
        
    def _respect_api_limit(self):
        """尊重 API 调用频率限制"""
        now = time.time()
        elapsed = now - self.last_api_call
        if elapsed < self.min_api_interval:
            time.sleep(self.min_api_interval - elapsed)
        self.last_api_call = time.time()
    
    def _generate_param_combinations(self, subset: Optional[List[str]] = None) -> List[ConfigSet]:
        """生成参数组合"""
        if subset:
            # 只生成特定参数的子集
            grid = {k: v for k, v in self.param_grid.items() if k in subset}
        else:
            grid = self.param_grid
        
        keys, values = zip(*grid.items())
        combinations = [dict(zip(keys, v)) for v in itertools.product(*values)]
        
        # 定义默认值
        defaults = {
            'zigzag_order': 10,
            'atr_mult': 0.6,
            'price_weight_bull1': 0.6,
            'quality_weight_bull1': 0.4,
            'price_weight_bull5': 0.4,
            'quality_weight_bull5': 0.6,
            'max_stocks': 5
        }
        
        # 转换为 ConfigSet 对象
        config_sets = []
        for combo in combinations:
            # 合并默认值和当前组合
            full_params = {**defaults, **combo}
            config_sets.append(ConfigSet(**full_params))
        
        return config_sets
    
    def _run_single_backtest(self, config: ConfigSet, start_date: str, end_date: str, 
                            index_code: str = '000001.SH') -> Dict:
        """
        运行单次回测（线程安全版本）
        
        注意：由于 Python 的 GIL，使用 ThreadPoolExecutor 而非 ProcessPoolExecutor
        这样可以共享内存和配置，避免多进程的复杂性
        """
        try:
            # 尊重 API 限制
            self._respect_api_limit()
            
            logger.info(f"运行回测: zigzag_order={config.zigzag_order}, "
                       f"atr_mult={config.atr_mult}, "
                       f"max_stocks={config.max_stocks}")
            
            # 创建回测引擎实例
            engine = BacktestEngine(ts_token=self.ts_token, start_date=start_date, end_date=end_date)
            
            # 更新波浪识别器参数
            engine.detector.zigzag_order = config.zigzag_order
            engine.detector.zigzag_atr_mult = config.atr_mult
            
            # 更新选股器参数
            engine.selector.max_stocks = config.max_stocks
            
            # 临时修改配置文件中的权重参数
            original_weights = SelectionConfig.SCORE_WEIGHTS.copy()
            SelectionConfig.SCORE_WEIGHTS[1] = {
                "price_score": config.price_weight_bull1,
                "quality_score": config.quality_weight_bull1
            }
            SelectionConfig.SCORE_WEIGHTS[3] = {
                "price_score": config.price_weight_bull5,
                "quality_score": config.quality_weight_bull5
            }
            
            # 运行回测
            result = engine.run(index_code=index_code)
            
            # 恢复原始配置
            SelectionConfig.SCORE_WEIGHTS = original_weights
            
            # 提取绩效指标
            if result is None:
                return {
                    **config.to_dict(),
                    'sharpe': -999,
                    'annual_ret': -999,
                    'total_ret': -999,
                    'max_dd': -999,
                    'status': 'failed',
                    'error': '回测返回None'
                }
            
            df, metrics = result
            
            return {
                **config.to_dict(),
                'sharpe': round(metrics['sharpe_ratio'], 2),
                'annual_ret': round(metrics['annual_return'], 4),
                'total_ret': round(metrics['total_return'], 4),
                'max_dd': round(metrics['max_drawdown'], 4),
                'final_nav': round(metrics['final_nav'], 4),
                'n_weeks': metrics['n_weeks'],
                'status': 'success'
            }
            
        except Exception as e:
            logger.error(f"回测失败: {str(e)}")
            return {
                **config.to_dict(),
                'sharpe': -999,
                'annual_ret': -999,
                'total_ret': -999,
                'max_dd': -999,
                'status': 'failed',
                'error': str(e)
            }
    
    def grid_search(self, start_date: str, end_date: str, 
                   max_workers: int = 4,
                   subset: Optional[List[str]] = None) -> pd.DataFrame:
        """
        网格搜索主函数
        
        Args:
            start_date: 回测开始日期
            end_date: 回测结束日期
            max_workers: 最大并发数
            subset: 如果提供，只优化这些参数（用于快速测试）
        
        Returns:
            包含所有参数组合及其绩效的 DataFrame
        """
        logger.info(f"开始参数网格搜索...")
        
        # 生成参数组合
        if subset:
            logger.info(f"使用子集优化模式，优化参数: {subset}")
        else:
            logger.info("使用全参数优化模式")
        
        config_sets = self._generate_param_combinations(subset)
        logger.info(f"共生成 {len(config_sets)} 组参数组合")
        
        results = []
        total = len(config_sets)
        
        # 使用 ThreadPoolExecutor 并行执行
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            # 提交所有任务
            future_to_config = {
                executor.submit(self._run_single_backtest, config, start_date, end_date): config
                for config in config_sets
            }
            
            # 收集结果
            for i, future in enumerate(as_completed(future_to_config), 1):
                config = future_to_config[future]
                try:
                    res = future.result()
                    results.append(res)
                    
                    # 打印进度
                    if res['status'] == 'success':
                        logger.info(f"进度 {i}/{total}: Sharpe={res['sharpe']:.2f}, "
                                  f"年化收益={res['annual_ret']:.2%}")
                    else:
                        logger.warning(f"进度 {i}/{total}: 失败 - {res.get('error', 'Unknown')}")
                
                except Exception as e:
                    logger.error(f"处理配置时发生错误: {e}")
                    results.append({
                        **config.to_dict(),
                        'status': 'failed',
                        'error': str(e)
                    })
        
        results_df = pd.DataFrame(results)
        
        # 保存结果
        os.makedirs('./data/optimization', exist_ok=True)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        results_file = f'./data/optimization/grid_search_results_{timestamp}.csv'
        results_df.to_csv(results_file, index=False, encoding='utf-8-sig')
        logger.info(f"优化结果已保存到: {results_file}")
        
        return results_df
    
    def perform_oos_test(self, best_params: Dict, index_code: str = '000001.SH'):
        """
        样本外测试 (Out-of-Sample)
        样本内 (IS): 2019-2022
        样本外 (OOS): 2023-2025
        
        Args:
            best_params: 最优参数字典
            index_code: 指数代码
        
        Returns:
            包含 IS 和 OOS 绩效的字典
        """
        logger.info(">>> 开始样本外(OOS)测试...")
        logger.info(f"最优参数: {best_params}")
        
        config = ConfigSet.from_dict(best_params)
        
        # 1. 运行样本内回测
        logger.info("\n--- 样本内测试 (2019-2022) ---")
        is_res = self._run_single_backtest(config, '20190101', '20221231', index_code)
        
        # 2. 运行样本外回测
        logger.info("\n--- 样本外测试 (2023-2025) ---")
        oos_res = self._run_single_backtest(config, '20230101', '20250301', index_code)
        
        # 3. 对比分析
        self._print_oos_comparison(is_res, oos_res)
        
        # 4. 保存结果
        os.makedirs('./data/optimization', exist_ok=True)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        comparison_file = f'./data/optimization/oos_comparison_{timestamp}.json'
        with open(comparison_file, 'w', encoding='utf-8') as f:
            json.dump({
                'in_sample': is_res,
                'out_of_sample': oos_res,
                'parameters': best_params
            }, f, indent=2, ensure_ascii=False)
        
        logger.info(f"样本外测试结果已保存到: {comparison_file}")
        
        return {
            'in_sample': is_res,
            'out_of_sample': oos_res,
            'parameters': best_params
        }
    
    def _print_oos_comparison(self, is_res: Dict, oos_res: Dict):
        """打印样本外测试对比报告"""
        print("\n" + "="*60)
        print(" "*15 + "样本外测试对比报告")
        print("="*60)
        print(f"{'指标':<12} | {'样本内(IS)':<15} | {'样本外(OOS)':<15} | {'差异':<10}")
        print("-"*60)
        
        if is_res.get('status') == 'success' and oos_res.get('status') == 'success':
            sharpe_diff = oos_res['sharpe'] - is_res['sharpe']
            ret_diff = oos_res['annual_ret'] - is_res['annual_ret']
            dd_diff = oos_res['max_dd'] - is_res['max_dd']
            
            print(f"{'夏普比率':<12} | {is_res['sharpe']:<15.2f} | {oos_res['sharpe']:<15.2f} | {sharpe_diff:>+7.2f}")
            print(f"{'年化收益':<12} | {is_res['annual_ret']:<15.2%} | {oos_res['annual_ret']:<15.2%} | {ret_diff:>+7.2%}")
            print(f"{'最大回撤':<12} | {is_res['max_dd']:<15.2%} | {oos_res['max_dd']:<15.2%} | {dd_diff:>+7.2%}")
            print(f"{'最终净值':<12} | {is_res['final_nav']:<15.4f} | {oos_res['final_nav']:<15.4f} | {'':<10}")
            print(f"{'回测周数':<12} | {is_res['n_weeks']:<15} | {oos_res['n_weeks']:<15} | {'':<10}")
        else:
            print("测试失败，无法进行对比")
            if is_res.get('status') == 'failed':
                print(f"样本内测试失败: {is_res.get('error')}")
            if oos_res.get('status') == 'failed':
                print(f"样本外测试失败: {oos_res.get('error')}")
        
        print("="*60)
    
    def sensitivity_analysis(self, base_params: Dict, param_name: str, 
                           param_values: List, start_date: str, end_date: str,
                           index_code: str = '000001.SH') -> pd.DataFrame:
        """
        敏感度分析：固定其他参数，只变动某一个参数
        
        Args:
            base_params: 基准参数
            param_name: 要分析的参数名
            param_values: 参数值列表
            start_date: 回测开始日期
            end_date: 回测结束日期
            index_code: 指数代码
        
        Returns:
            包含敏感度结果的 DataFrame
        """
        logger.info(f"开始敏感度分析: 参数 {param_name}")
        
        results = []
        
        for value in param_values:
            # 创建新配置
            params = base_params.copy()
            params[param_name] = value
            
            config = ConfigSet.from_dict(params)
            
            # 运行回测
            res = self._run_single_backtest(config, start_date, end_date, index_code)
            
            results.append({
                'param_name': param_name,
                'param_value': value,
                'sharpe': res.get('sharpe'),
                'annual_ret': res.get('annual_ret'),
                'total_ret': res.get('total_ret'),
                'max_dd': res.get('max_dd'),
                'status': res.get('status')
            })
        
        df = pd.DataFrame(results)
        
        # 保存结果
        os.makedirs('./data/optimization', exist_ok=True)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        file_path = f'./data/optimization/sensitivity_{param_name}_{timestamp}.csv'
        df.to_csv(file_path, index=False, encoding='utf-8-sig')
        logger.info(f"敏感度分析结果已保存到: {file_path}")
        
        # 打印总结
        self._print_sensitivity_summary(df)
        
        return df
    
    def _print_sensitivity_summary(self, df: pd.DataFrame):
        """打印敏感度分析总结"""
        print("\n" + "="*60)
        print(" "*20 + "敏感度分析总结")
        print("="*60)
        
        if len(df) == 0:
            print("无数据")
            return
        
        param_name = df['param_name'].iloc[0]
        print(f"\n参数: {param_name}")
        
        # 找到最优值
        valid_df = df[df['status'] == 'success']
        if len(valid_df) > 0:
            best_row = valid_df.loc[valid_df['sharpe'].idxmax()]
            print(f"最优值: {best_row['param_value']}")
            print(f"对应夏普比率: {best_row['sharpe']:.2f}")
            print(f"对应年化收益: {best_row['annual_ret']:.2%}")
            
            # 计算敏感度（标准差）
            sharpe_std = valid_df['sharpe'].std()
            print(f"夏普比率标准差: {sharpe_std:.2f} (越小越稳健)")
            
            if sharpe_std > 1.0:
                print("⚠️  警告：参数敏感度较高，可能存在过拟合风险")
            else:
                print("✅ 参数敏感度较低，策略较为稳健")
        
        print("\n详细数据:")
        print(df.to_string(index=False))
        print("="*60)


# ==================== 执行脚本 ====================
if __name__ == "__main__":
    from dotenv import load_dotenv
    import os
    
    # 加载环境变量
    load_dotenv()
    TOKEN = os.getenv("TUSHARE_TOKEN", "")
    
    if not TOKEN:
        print("错误：未设置 TUSHARE_TOKEN 环境变量")
        print("请在 .env 文件中设置 TUSHARE_TOKEN")
        sys.exit(1)
    
    optimizer = StrategyOptimizer(ts_token=TOKEN)
    
    print("\n" + "="*60)
    print(" "*10 + "Phase 5: 参数优化与稳健性测试")
    print("="*60)
    
    # 选择执行模式
    print("\n请选择执行模式:")
    print("1. 快速测试（子集优化，约 10-20 分钟）")
    print("2. 完整优化（全参数搜索，约 1-2 小时）")
    print("3. 样本外测试（使用预设参数）")
    print("4. 敏感度分析")
    
    choice = input("\n请输入选项 (1/2/3/4): ").strip()
    
    if choice == "1":
        print("\n--- 快速测试模式 ---")
        # 只优化核心参数
        subset = ['zigzag_order', 'atr_mult', 'max_stocks']
        results = optimizer.grid_search(
            start_date='20210101', 
            end_date='20221231',
            max_workers=2,  # 降低并发数以避免 API 限制
            subset=subset
        )
        
        # 显示最优参数
        valid_results = results[results['status'] == 'success']
        if len(valid_results) > 0:
            best = valid_results.loc[valid_results['sharpe'].idxmax()]
            print("\n最优参数组合:")
            print(best.to_string())
            
            # 询问是否进行样本外测试
            oos_choice = input("\n是否进行样本外测试？(y/n): ").strip().lower()
            if oos_choice == 'y':
                best_params = best.to_dict()
                optimizer.perform_oos_test(best_params)
    
    elif choice == "2":
        print("\n--- 完整优化模式 ---")
        print("⚠️  警告：这可能需要 1-2 小时")
        confirm = input("确认继续？(y/n): ").strip().lower()
        
        if confirm == 'y':
            results = optimizer.grid_search(
                start_date='20210101', 
                end_date='20221231',
                max_workers=3
            )
            
            # 显示最优参数
            valid_results = results[results['status'] == 'success']
            if len(valid_results) > 0:
                best = valid_results.loc[valid_results['sharpe'].idxmax()]
                print("\n最优参数组合:")
                print(best.to_string())
                
                # 询问是否进行样本外测试
                oos_choice = input("\n是否进行样本外测试？(y/n): ").strip().lower()
                if oos_choice == 'y':
                    best_params = best.to_dict()
                    optimizer.perform_oos_test(best_params)
    
    elif choice == "3":
        print("\n--- 样本外测试模式 ---")
        # 使用预设的"合理"参数
        best_combo = {
            'zigzag_order': 10,
            'atr_mult': 0.6,
            'price_weight_bull1': 0.6,
            'quality_weight_bull1': 0.4,
            'price_weight_bull5': 0.4,
            'quality_weight_bull5': 0.6,
            'max_stocks': 5
        }
        
        optimizer.perform_oos_test(best_combo)
    
    elif choice == "4":
        print("\n--- 敏感度分析模式 ---")
        
        # 选择要分析的参数
        print("\n选择要分析的参数:")
        print("1. zigzag_order (波浪识别窗口)")
        print("2. atr_mult (ATR 乘数)")
        print("3. max_stocks (最大持仓数)")
        
        param_choice = input("请输入选项 (1/2/3): ").strip()
        
        if param_choice == "1":
            param_name = 'zigzag_order'
            param_values = [6, 8, 10, 12, 14]
        elif param_choice == "2":
            param_name = 'atr_mult'
            param_values = [0.4, 0.5, 0.6, 0.7, 0.8]
        elif param_choice == "3":
            param_name = 'max_stocks'
            param_values = [3, 5, 7, 10]
        else:
            print("无效选项")
            sys.exit(1)
        
        base_params = {
            'zigzag_order': 10,
            'atr_mult': 0.6,
            'price_weight_bull1': 0.6,
            'quality_weight_bull1': 0.4,
            'price_weight_bull5': 0.4,
            'quality_weight_bull5': 0.6,
            'max_stocks': 5
        }
        
        optimizer.sensitivity_analysis(
            base_params=base_params,
            param_name=param_name,
            param_values=param_values,
            start_date='20210101',
            end_date='20231231'
        )
    
    else:
        print("无效选项")
