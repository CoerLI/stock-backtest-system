"""
测试多周期策略功能
"""
import sys
import os

# 添加项目路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from data_loader import DataLoader
from backtest_engine import BacktestEngine, PerformanceMetrics
from strategies.external.bollinger_oscillator import BollingerOscillatorStrategy


def test_multi_timeframe_loading():
    """测试多周期数据加载"""
    print("=" * 60)
    print("测试1：多周期数据加载")
    print("=" * 60)
    
    try:
        # 创建数据加载器
        loader = DataLoader(data_dir='index_data', time_level='min60')
        
        # 获取可用股票
        stocks = loader.get_available_stocks()
        if not stocks:
            print("❌ 未找到任何股票数据")
            return False
        
        print(f"✅ 找到 {len(stocks)} 个股票")
        
        # 测试加载多周期数据
        stock_code = stocks[0][0]
        print(f"\n测试股票: {stock_code} - {stocks[0][1]}")
        
        multi_tf_data = loader.load_multi_timeframe_data(
            stock_code=stock_code,
            timeframes=['day', 'min60']
        )
        
        print(f"\n✅ 成功加载多周期数据:")
        for tf, data in multi_tf_data.items():
            print(f"  - {tf}: {len(data)} 条数据")
            print(f"    日期范围: {data.index[0]} 至 {data.index[-1]}")
        
        return True
        
    except Exception as e:
        print(f"\n❌ 测试失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def test_multi_timeframe_strategy():
    """测试多周期策略回测"""
    print("\n" + "=" * 60)
    print("测试2：多周期策略回测")
    print("=" * 60)
    
    try:
        # 创建数据加载器
        loader = DataLoader(data_dir='index_data', time_level='min60')
        stocks = loader.get_available_stocks()
        
        if not stocks:
            print("❌ 未找到任何股票数据")
            return False
        
        stock_code = stocks[0][0]
        stock_name = stocks[0][1]
        
        print(f"\n测试股票: {stock_code} - {stock_name}")
        
        # 加载主周期数据
        main_data = loader.load_data(stock_code)
        print(f"✅ 加载主周期数据(60分钟): {len(main_data)} 条")
        
        # 加载多周期数据
        multi_tf_data = loader.load_multi_timeframe_data(
            stock_code=stock_code,
            timeframes=['day', 'min60']
        )
        print(f"✅ 加载多周期数据: day({len(multi_tf_data['day'])}条) + min60({len(multi_tf_data['min60'])}条)")
        
        # 创建策略
        strategy = BollingerOscillatorStrategy(
            bb_period=20,
            bb_std=2.0,
            osc_n1=14,
            osc_n2=28,
            slope_period=5,
            osc_threshold=20
        )
        print(f"\n✅ 创建策略: {strategy.strategy_name}")
        print(f"   参数: {strategy.get_parameters()}")
        
        # 运行回测
        print("\n🔄 运行回测...")
        engine = BacktestEngine(
            data=main_data,
            initial_capital=100000,
            commission=0.0003,
            multi_timeframe_data=multi_tf_data
        )
        
        results = engine.run(strategy)
        
        # 计算性能指标
        metrics = PerformanceMetrics.calculate_metrics(
            results['equity_curve'],
            100000,
            results['trades']
        )
        
        # 显示结果
        print("\n" + "=" * 60)
        print("回测结果")
        print("=" * 60)
        
        for key, value in metrics.items():
            print(f"{key:.<20} {value}")
        
        print(f"\n交易次数: {len(results['trades'])}")
        if not results['trades'].empty:
            print(f"首次交易: {results['trades'].iloc[0]['date']}")
            print(f"最后交易: {results['trades'].iloc[-1]['date']}")
        
        print("\n✅ 多周期策略回测成功!")
        return True
        
    except Exception as e:
        print(f"\n❌ 测试失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def test_single_timeframe_fallback():
    """测试单周期降级模式"""
    print("\n" + "=" * 60)
    print("测试3：单周期降级模式")
    print("=" * 60)
    
    try:
        loader = DataLoader(data_dir='index_data', time_level='min60')
        stocks = loader.get_available_stocks()
        
        if not stocks:
            print("❌ 未找到任何股票数据")
            return False
        
        stock_code = stocks[0][0]
        main_data = loader.load_data(stock_code)
        
        print(f"\n测试股票: {stock_code}")
        print("不提供多周期数据，测试降级模式...")
        
        strategy = BollingerOscillatorStrategy()
        
        # 运行回测（不传递多周期数据）
        engine = BacktestEngine(
            data=main_data,
            initial_capital=100000,
            commission=0.0003,
            multi_timeframe_data=None  # 不提供多周期数据
        )
        
        results = engine.run(strategy)
        
        metrics = PerformanceMetrics.calculate_metrics(
            results['equity_curve'],
            100000,
            results['trades']
        )
        
        print(f"\n总收益率: {metrics['总收益率']}")
        print(f"交易次数: {metrics['交易次数']}")
        print("\n✅ 单周期降级模式正常工作!")
        return True
        
    except Exception as e:
        print(f"\n❌ 测试失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == '__main__':
    print("\n" + "=" * 60)
    print("多周期策略功能测试")
    print("=" * 60)
    
    # 执行测试
    test1 = test_multi_timeframe_loading()
    test2 = test_multi_timeframe_strategy()
    test3 = test_single_timeframe_fallback()
    
    # 总结
    print("\n" + "=" * 60)
    print("测试总结")
    print("=" * 60)
    print(f"测试1 - 数据加载: {'✅ 通过' if test1 else '❌ 失败'}")
    print(f"测试2 - 策略回测: {'✅ 通过' if test2 else '❌ 失败'}")
    print(f"测试3 - 降级模式: {'✅ 通过' if test3 else '❌ 失败'}")
    
    if all([test1, test2, test3]):
        print("\n🎉 所有测试通过!")
    else:
        print("\n⚠️  部分测试失败，请检查错误信息")
