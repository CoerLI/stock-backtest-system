"""
多周期策略使用示例
演示如何在系统中使用多时间周期数据进行回测
"""
from data_loader import DataLoader
from backtest_engine import BacktestEngine, PerformanceMetrics
from strategies.external.bollinger_oscillator import BollingerOscillatorStrategy


def example_multi_timeframe_backtest():
    """多周期回测示例"""
    
    # 1. 创建数据加载器（主周期：60分钟）
    loader = DataLoader(data_dir='index_data', time_level='min60')
    
    # 2. 加载股票的多周期数据
    stock_code = '000300.SH'  # 沪深300
    
    # 加载60分钟数据（主周期）
    data_60min = loader.load_data(stock_code)
    
    # 加载多个时间周期的数据
    multi_tf_data = loader.load_multi_timeframe_data(
        stock_code=stock_code,
        timeframes=['day', 'min60']  # 日线和60分钟
    )
    
    print(f"60分钟数据: {len(data_60min)} 条")
    print(f"日线数据: {len(multi_tf_data['day'])} 条")
    
    # 3. 创建策略实例
    strategy = BollingerOscillatorStrategy(
        bb_period=20,      # 布林带周期(日线)
        bb_std=2.0,        # 布林带标准差
        osc_n1=14,         # 震荡指标短期(小时)
        osc_n2=28,         # 震荡指标长期(小时)
        slope_period=5,    # 斜率周期
        osc_threshold=20   # 震荡指标阈值
    )
    
    # 4. 创建回测引擎（传入多周期数据）
    engine = BacktestEngine(
        data=data_60min,  # 主周期数据
        initial_capital=100000,
        commission=0.0003,
        multi_timeframe_data=multi_tf_data  # 多周期数据
    )
    
    # 5. 运行回测
    results = engine.run(strategy)
    
    # 6. 计算性能指标
    metrics = PerformanceMetrics.calculate_metrics(
        equity_curve=results['equity_curve'],
        initial_capital=results['initial_capital'],
        trades=results['trades']
    )
    
    # 7. 打印结果
    print("\n=== 回测结果 ===")
    for key, value in metrics.items():
        print(f"{key}: {value}")
    
    print(f"\n交易次数: {len(results['trades'])}")
    print(f"最终资金: {results['final_capital']:.2f}")
    
    return results, metrics


def example_future_function_prevention():
    """
    未来函数规避示例
    
    核心原则：
    1. 逐Bar遍历数据
    2. 每个Bar只使用当前时刻及之前的数据
    3. 高周期数据只使用已完成的K线
    """
    
    print("\n=== 未来函数规避原则 ===\n")
    
    print("1. 时间对齐机制:")
    print("   - 60分钟K线在 2024-01-15 10:30")
    print("   - 只能使用 2024-01-14 的日线数据")
    print("   - 不能使用 2024-01-15 的日线数据（未完成）\n")
    
    print("2. 逐Bar遍历:")
    print("   for i in range(len(data)):")
    print("       current_time = data.index[i]")
    print("       valid_daily = daily_data[daily_data.index <= current_time]")
    print("       # 只使用 valid_daily 进行计算\n")
    
    print("3. 指标计算:")
    print("   - 在高周期完整计算指标")
    print("   - 在低周期遍历时，只取对应时刻的指标值")
    print("   - 不使用shift(-1)等未来数据\n")


def example_strategy_comparison():
    """对比单周期和多周期策略"""
    
    loader = DataLoader(data_dir='index_data', time_level='min60')
    stock_code = '000300.SH'
    
    # 加载数据
    data_60min = loader.load_data(stock_code)
    multi_tf_data = loader.load_multi_timeframe_data(
        stock_code=stock_code,
        timeframes=['day', 'min60']
    )
    
    strategy = BollingerOscillatorStrategy()
    
    # 测试1：使用多周期数据
    print("\n=== 多周期策略回测 ===")
    engine_multi = BacktestEngine(
        data=data_60min,
        multi_timeframe_data=multi_tf_data
    )
    results_multi = engine_multi.run(strategy)
    print(f"最终收益率: {results_multi['total_return']*100:.2f}%")
    
    # 测试2：单周期降级模式
    print("\n=== 单周期降级模式 ===")
    engine_single = BacktestEngine(
        data=data_60min,
        multi_timeframe_data=None  # 不提供多周期数据
    )
    results_single = engine_single.run(strategy)
    print(f"最终收益率: {results_single['total_return']*100:.2f}%")


if __name__ == '__main__':
    print("=" * 60)
    print("多周期策略回测系统 - 使用示例")
    print("=" * 60)
    
    # 示例1：未来函数规避原则
    example_future_function_prevention()
    
    # 示例2：多周期回测（需要有数据文件）
    # results, metrics = example_multi_timeframe_backtest()
    
    # 示例3：策略对比
    # example_strategy_comparison()
