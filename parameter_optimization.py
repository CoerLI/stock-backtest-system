"""
参数优化运行模块
"""
import itertools
from typing import List, Dict, Any
import pandas as pd
from backtest_engine import BacktestEngine, RotationBacktestEngine, PerformanceMetrics
from strategies import DoubleMAStrategy, MACDStrategy, RSIStrategy, MomentumRotationStrategy, RSRotationStrategy


def generate_param_combinations(param_ranges: Dict) -> List[Dict]:
    """
    生成所有参数组合
    
    Args:
        param_ranges: 参数范围字典，例如 {"short_window": [5, 10, 20], "long_window": [30, 60]}
    
    Returns:
        所有参数组合的列表
    """
    keys = list(param_ranges.keys())
    values = list(param_ranges.values())
    
    combinations = []
    for combo in itertools.product(*values):
        combinations.append(dict(zip(keys, combo)))
    
    return combinations


def run_single_optimization(
    data: pd.DataFrame,
    strategy_class,
    param_ranges: Dict,
    initial_capital: float,
    commission: float,
    progress_callback=None
) -> List[Dict]:
    """
    运行单标的参数优化
    
    Args:
        data: 股票数据
        strategy_class: 策略类
        param_ranges: 参数范围
        initial_capital: 初始资金
        commission: 手续费率
        progress_callback: 进度回调函数
    
    Returns:
        所有参数组合的回测结果列表
    """
    # 生成所有参数组合
    param_combinations = generate_param_combinations(param_ranges)
    total = len(param_combinations)
    
    results = []
    
    for i, params in enumerate(param_combinations):
        if progress_callback:
            progress_callback(i + 1, total)
        
        try:
            # 创建策略实例
            strategy = strategy_class(**params)
            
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
            
            # 提取关键指标
            total_return = float(metrics['总收益率'].rstrip('%')) / 100
            annual_return = float(metrics['年化收益率'].rstrip('%'))
            sharpe = float(metrics['夏普比率'])
            max_dd = float(metrics['最大回撤'].rstrip('%')) / 100
            win_rate = float(metrics['胜率'].rstrip('%')) / 100
            calmar = float(metrics['Calmar比率'])
            
            results.append({
                'params': params,
                'metrics_summary': {
                    'total_return': total_return,
                    '年化收益率': annual_return,
                    '夏普比率': sharpe,
                    '最大回撤': max_dd,
                    '胜率': win_rate,
                    'Calmar比率': calmar,
                    '交易次数': metrics['交易次数']
                },
                'full_metrics': metrics,
                'backtest_results': backtest_results
            })
            
        except Exception as e:
            print(f"参数组合 {params} 回测失败: {str(e)}")
            continue
    
    # 按总收益率降序排序
    results.sort(key=lambda x: x['metrics_summary']['total_return'], reverse=True)
    
    return results


def run_rotation_optimization(
    multi_data: Dict,
    strategy_class,
    param_ranges: Dict,
    initial_capital: float,
    commission: float,
    progress_callback=None
) -> List[Dict]:
    """
    运行轮动策略参数优化
    
    Args:
        multi_data: 多标的数据字典
        strategy_class: 轮动策略类
        param_ranges: 参数范围
        initial_capital: 初始资金
        commission: 手续费率
        progress_callback: 进度回调函数
    
    Returns:
        所有参数组合的回测结果列表
    """
    # 生成所有参数组合
    param_combinations = generate_param_combinations(param_ranges)
    total = len(param_combinations)
    
    results = []
    
    for i, params in enumerate(param_combinations):
        if progress_callback:
            progress_callback(i + 1, total)
        
        try:
            # 创建策略实例
            strategy = strategy_class(**params)
            
            # 运行回测
            engine = RotationBacktestEngine(
                multi_data=multi_data,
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
            
            # 提取关键指标
            total_return = float(metrics['总收益率'].rstrip('%')) / 100
            annual_return = float(metrics['年化收益率'].rstrip('%'))
            sharpe = float(metrics['夏普比率'])
            max_dd = float(metrics['最大回撤'].rstrip('%')) / 100
            win_rate = float(metrics['胜率'].rstrip('%')) / 100
            calmar = float(metrics['Calmar比率'])
            
            results.append({
                'params': params,
                'metrics_summary': {
                    'total_return': total_return,
                    '年化收益率': annual_return,
                    '夏普比率': sharpe,
                    '最大回撤': max_dd,
                    '胜率': win_rate,
                    'Calmar比率': calmar,
                    '交易次数': metrics['交易次数']
                },
                'full_metrics': metrics,
                'backtest_results': backtest_results
            })
            
        except Exception as e:
            print(f"参数组合 {params} 回测失败: {str(e)}")
            continue
    
    # 按总收益率降序排序
    results.sort(key=lambda x: x['metrics_summary']['total_return'], reverse=True)
    
    return results
