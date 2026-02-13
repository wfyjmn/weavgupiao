"""
绩效分析模块（Phase 4）
计算回测绩效指标，绘制净值曲线
"""
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path
from typing import Dict
from datetime import datetime

from config.settings import FIGURES_DIR, REPORTS_DIR


class PerformanceAnalyzer:
    """
    绩效分析器
    计算回测绩效指标，生成报告和图表
    """
    
    def __init__(self):
        """
        初始化绩效分析器
        """
        plt.rcParams['font.sans-serif'] = ['SimHei', 'DejaVu Sans']
        plt.rcParams['axes.unicode_minus'] = False
    
    def calculate_metrics(self, backtest_df: pd.DataFrame) -> Dict:
        """
        计算绩效指标
        
        Args:
            backtest_df: 回测结果 DataFrame
            
        Returns:
            绩效指标字典
        """
        if len(backtest_df) == 0:
            return {}
        
        returns = backtest_df['return'].values
        cumulative_returns = backtest_df['cumulative_return'].values
        
        # 1. 总收益率
        total_return = cumulative_returns[-1]
        
        # 2. 年化收益率（假设252个交易日）
        n_days = len(backtest_df)
        annual_return = (1 + total_return) ** (252 / n_days) - 1
        
        # 3. 年化波动率
        annual_volatility = np.std(returns) * np.sqrt(252)
        
        # 4. 夏普比率（无风险利率设为3%）
        risk_free_rate = 0.03
        sharpe_ratio = (annual_return - risk_free_rate) / annual_volatility if annual_volatility > 0 else 0
        
        # 5. 最大回撤
        cumulative_values = 1 + cumulative_returns
        cummax = np.maximum.accumulate(cumulative_values)
        drawdown = (cumulative_values - cummax) / cummax
        max_drawdown = abs(np.min(drawdown))
        
        # 6. 胜率
        win_days = np.sum(returns > 0)
        win_rate = win_days / len(returns) if len(returns) > 0 else 0
        
        # 7. 盈亏比
        win_returns = returns[returns > 0]
        loss_returns = returns[returns < 0]
        avg_win = np.mean(win_returns) if len(win_returns) > 0 else 0
        avg_loss = np.mean(loss_returns) if len(loss_returns) > 0 else 0
        profit_loss_ratio = abs(avg_win / avg_loss) if avg_loss != 0 else 0
        
        # 8. 卡尔玛比率（收益/最大回撤）
        calmar_ratio = annual_return / max_drawdown if max_drawdown > 0 else 0
        
        metrics = {
            'total_return': total_return,
            'annual_return': annual_return,
            'annual_volatility': annual_volatility,
            'sharpe_ratio': sharpe_ratio,
            'max_drawdown': max_drawdown,
            'win_rate': win_rate,
            'profit_loss_ratio': profit_loss_ratio,
            'calmar_ratio': calmar_ratio,
            'n_days': n_days
        }
        
        return metrics
    
    def plot_equity_curve(self, 
                         backtest_df: pd.DataFrame,
                         save_path: str = None) -> str:
        """
        绘制净值曲线
        
        Args:
            backtest_df: 回测结果 DataFrame
            save_path: 保存路径
            
        Returns:
            保存路径
        """
        if save_path is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            save_path = FIGURES_DIR / f"equity_curve_{timestamp}.png"
        
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 10))
        
        # 1. 净值曲线
        ax1.plot(backtest_df.index, 1 + backtest_df['cumulative_return'], 
                linewidth=2, color='blue', label='策略净值')
        ax1.axhline(y=1, color='gray', linestyle='--', alpha=0.5)
        ax1.set_ylabel('净值', fontsize=12)
        ax1.set_title('净值曲线', fontsize=14, fontweight='bold')
        ax1.legend(loc='upper left')
        ax1.grid(True, alpha=0.3)
        
        # 2. 回撤曲线
        cumulative_values = 1 + backtest_df['cumulative_return'].values
        cummax = np.maximum.accumulate(cumulative_values)
        drawdown = (cumulative_values - cummax) / cummax * 100
        
        ax2.fill_between(backtest_df.index, drawdown, 0, 
                        color='red', alpha=0.3, label='回撤')
        ax2.plot(backtest_df.index, drawdown, 
                linewidth=1, color='red')
        ax2.set_ylabel('回撤 (%)', fontsize=12)
        ax2.set_xlabel('交易日', fontsize=12)
        ax2.set_title('回撤曲线', fontsize=14, fontweight='bold')
        ax2.legend(loc='upper left')
        ax2.grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
        plt.close()
        
        print(f"净值曲线已保存: {save_path}")
        return save_path
    
    def plot_market_stage_distribution(self,
                                      backtest_df: pd.DataFrame,
                                      save_path: str = None) -> str:
        """
        绘制市场阶段分布
        
        Args:
            backtest_df: 回测结果 DataFrame
            save_path: 保存路径
            
        Returns:
            保存路径
        """
        if save_path is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            save_path = FIGURES_DIR / f"stage_distribution_{timestamp}.png"
        
        stage_counts = backtest_df['market_stage'].value_counts().sort_index()
        
        fig, ax = plt.subplots(figsize=(10, 6))
        
        colors = ['#2ecc71', '#27ae60', '#16a085', '#e74c3c', '#f39c12', '#c0392b']
        stage_counts.plot(kind='bar', color=colors[:len(stage_counts)], ax=ax)
        
        ax.set_xlabel('市场阶段', fontsize=12)
        ax.set_ylabel('交易天数', fontsize=12)
        ax.set_title('市场阶段分布', fontsize=14, fontweight='bold')
        ax.set_xticklabels([f'阶段 {i}' for i in stage_counts.index], rotation=0)
        ax.grid(True, alpha=0.3, axis='y')
        
        # 添加数值标签
        for i, v in enumerate(stage_counts):
            ax.text(i, v + 5, str(int(v)), ha='center', va='bottom')
        
        plt.tight_layout()
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
        plt.close()
        
        print(f"市场阶段分布图已保存: {save_path}")
        return save_path
    
    def generate_report(self, metrics: Dict, save_path: str = None) -> str:
        """
        生成绩效报告
        
        Args:
            metrics: 绩效指标字典
            save_path: 保存路径
            
        Returns:
            保存路径
        """
        if save_path is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            save_path = REPORTS_DIR / f"performance_report_{timestamp}.txt"
        
        report = f"""
{'='*80}
波浪驱动选股策略 - 回测绩效报告
{'='*80}

生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

{'='*80}
一、收益指标
{'='*80}

总收益率:      {metrics['total_return']*100:.2f}%
年化收益率:    {metrics['annual_return']*100:.2f}%
交易天数:      {metrics['n_days']} 天

{'='*80}
二、风险指标
{'='*80}

年化波动率:    {metrics['annual_volatility']*100:.2f}%
最大回撤:      {metrics['max_drawdown']*100:.2f}%

{'='*80}
三、风险调整收益指标
{'='*80}

夏普比率:      {metrics['sharpe_ratio']:.2f}
卡尔玛比率:    {metrics['calmar_ratio']:.2f}

{'='*80}
四、交易统计
{'='*80}

胜率:          {metrics['win_rate']*100:.2f}%
盈亏比:        {metrics['profit_loss_ratio']:.2f}

{'='*80}
五、指标说明
{'='*80}

1. 总收益率: 回测期间累计收益率
2. 年化收益率: 将总收益率年化后的收益率
3. 年化波动率: 日收益率标准差的年化值，衡量策略波动程度
4. 最大回撤: 从最高点到最低点的最大跌幅
5. 夏普比率: (年化收益率 - 无风险利率) / 年化波动率，越高越好
6. 卡尔玛比率: 年化收益率 / 最大回撤，越高越好
7. 胜率: 盈利交易天数占比
8. 盈亏比: 平均盈利 / 平均亏损

{'='*80}
六、风险提示
{'='*80}

1. 本回测结果基于历史数据，不代表未来表现
2. 回测过程中可能存在过拟合风险
3. 实际交易中需考虑滑点、冲击成本等额外因素
4. 请充分了解策略逻辑后再进行实盘投资

{'='*80}
"""
        
        with open(save_path, 'w', encoding='utf-8') as f:
            f.write(report)
        
        print(f"绩效报告已保存: {save_path}")
        return save_path
    
    def analyze(self, backtest_df: pd.DataFrame) -> Dict:
        """
        完整分析流程
        
        Args:
            backtest_df: 回测结果 DataFrame
            
        Returns:
            {
                'metrics': dict,           # 绩效指标
                'equity_curve_path': str,  # 净值曲线路径
                'stage_dist_path': str,    # 阶段分布图路径
                'report_path': str         # 报告路径
            }
        """
        print("=" * 80)
        print("开始绩效分析")
        print("=" * 80)
        
        # 1. 计算绩效指标
        print("计算绩效指标...")
        metrics = self.calculate_metrics(backtest_df)
        
        # 打印关键指标
        print("\n关键绩效指标:")
        print(f"  总收益率: {metrics['total_return']*100:.2f}%")
        print(f"  年化收益率: {metrics['annual_return']*100:.2f}%")
        print(f"  年化波动率: {metrics['annual_volatility']*100:.2f}%")
        print(f"  最大回撤: {metrics['max_drawdown']*100:.2f}%")
        print(f"  夏普比率: {metrics['sharpe_ratio']:.2f}")
        print(f"  胜率: {metrics['win_rate']*100:.2f}%")
        
        # 2. 绘制净值曲线
        print("\n绘制净值曲线...")
        equity_curve_path = self.plot_equity_curve(backtest_df)
        
        # 3. 绘制市场阶段分布
        print("绘制市场阶段分布...")
        stage_dist_path = self.plot_market_stage_distribution(backtest_df)
        
        # 4. 生成报告
        print("生成绩效报告...")
        report_path = self.generate_report(metrics)
        
        print("=" * 80)
        print("绩效分析完成")
        print("=" * 80)
        
        return {
            'metrics': metrics,
            'equity_curve_path': equity_curve_path,
            'stage_dist_path': stage_dist_path,
            'report_path': report_path
        }
