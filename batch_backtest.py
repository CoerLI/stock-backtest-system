"""
批量回测功能模块
"""
import pandas as pd
import numpy as np
from typing import List, Dict
from data_loader import DataLoader
from backtest_engine import BacktestEngine, PerformanceMetrics


def run_batch_backtest(stocks: List[tuple], strategies: List, 
                       initial_capital: float, commission: float,
                       start_date: str, end_date: str,
                       progress_callback=None) -> pd.DataFrame:
    """
    批量运行回测
    
    Args:
        stocks: [(code, name), ...] 股票列表
        strategies: [strategy_instance, ...] 策略实例列表
        initial_capital: 初始资金
        commission: 手续费率
        start_date: 开始日期
        end_date: 结束日期
        progress_callback: 进度回调函数
        
    Returns:
        DataFrame包含所有回测结果
    """
    data_loader = DataLoader()
    results = []
    
    total_tasks = len(stocks) * len(strategies)
    current_task = 0
    
    for stock_code, stock_name in stocks:
        try:
            # 加载数据
            data = data_loader.load_data_by_date_range(stock_code, start_date, end_date)
            
            if data.empty:
                continue
            
            for strategy in strategies:
                current_task += 1
                
                if progress_callback:
                    progress_callback(current_task, total_tasks)
                
                try:
                    # 运行回测
                    engine = BacktestEngine(
                        data=data.copy(),
                        initial_capital=initial_capital,
                        commission=commission
                    )
                    
                    backtest_results = engine.run(strategy)
                    
                    # 计算指标
                    metrics = PerformanceMetrics.calculate_metrics(
                        backtest_results['equity_curve'],
                        initial_capital,
                        backtest_results['trades']
                    )
                    
                    # 提取数值用于排序
                    total_return = float(metrics['总收益率'].rstrip('%'))
                    annual_return = float(metrics['年化收益率'].rstrip('%'))
                    sharpe = float(metrics['夏普比率'])
                    max_dd = float(metrics['最大回撤'].rstrip('%'))
                    win_rate = float(metrics['胜率'].rstrip('%'))
                    calmar = float(metrics['Calmar比率'])
                    
                    results.append({
                        '股票代码': stock_code,
                        '股票名称': stock_name,
                        '策略名称': strategy.name,
                        '总收益率(%)': total_return,
                        '年化收益率(%)': annual_return,
                        '夏普比率': sharpe,
                        '最大回撤(%)': max_dd,
                        '胜率(%)': win_rate,
                        'Calmar比率': calmar,
                        '交易次数': metrics['交易次数'],
                        '详细结果': backtest_results,
                        '原始指标': metrics,
                        '数据': data.copy()
                    })
                    
                except Exception as e:
                    print(f"回测失败 {stock_code} - {strategy.name}: {str(e)}")
                    continue
                    
        except Exception as e:
            print(f"加载数据失败 {stock_code}: {str(e)}")
            continue
    
    return pd.DataFrame(results)


def format_metrics_for_display(df: pd.DataFrame) -> pd.DataFrame:
    """格式化指标用于显示"""
    display_df = df[[
        '股票代码', '股票名称', '策略名称',
        '总收益率(%)', '年化收益率(%)', '夏普比率',
        '最大回撤(%)', '胜率(%)', 'Calmar比率', '交易次数'
    ]].copy()
    
    # 格式化数值
    for col in ['总收益率(%)', '年化收益率(%)', '最大回撤(%)', '胜率(%)']:
        display_df[col] = display_df[col].apply(lambda x: f"{x:.2f}")
    
    for col in ['夏普比率', 'Calmar比率']:
        display_df[col] = display_df[col].apply(lambda x: f"{x:.2f}")
    
    return display_df
