# """
# 股票量化回测系统 - 多页签界面
# """
import streamlit as st
import pandas as pd
import numpy as np
import sys
import os

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from data_loader import DataLoader
from strategies import (
    DoubleMAStrategy, MACDStrategy, RSIStrategy,
    MomentumRotationStrategy, RSRotationStrategy,
    TrendEmotionTimingStrategy
)
from backtest_engine import BacktestEngine, PerformanceMetrics, RotationBacktestEngine
from batch_backtest import run_batch_backtest, format_metrics_for_display
from plot_utils import plot_price_and_signals, plot_equity_curve, plot_drawdown
from history_manager import BacktestHistoryManager
from page_history import page_backtest_history
from optimization_manager import OptimizationHistoryManager
from page_optimization import page_optimization_history
from page_multi_timeframe import page_multi_timeframe_backtest
from parameter_optimization import (
    generate_param_combinations,
    run_single_optimization,
    run_rotation_optimization
)


# 页面配置
st.set_page_config(
    # page_title="股票量化回测系统",
    page_icon="📈",
    layout="wide"
)


def page_single_backtest():
    """单标的单策略回测页面"""
    st.header("📊 单标的单策略回测")
    
    # 配置区域
    st.subheader("回测配置")
    
    # 获取当前选择的时间级别
    time_level = st.session_state.get('time_level', 'day')
    
    # 加载数据（根据时间级别）
    data_loader = DataLoader(time_level=time_level)
    stocks = data_loader.get_available_stocks()
    
    if not stocks:
        st.error("未找到股票数据文件")
        return
    
    # 第一行：选择股票和策略
    col1, col2 = st.columns(2)
    
    with col1:
        # 选择股票
        stock_options = {f"{code} - {name}": code for code, name in stocks}
        selected_stock_display = st.selectbox(
            "选择股票",
            options=list(stock_options.keys())
        )
        selected_stock = stock_options[selected_stock_display]
    
    with col2:
        # 选择策略
        strategy_map = {
            "双均线策略": DoubleMAStrategy,
            "MACD策略": MACDStrategy,
            "RSI策略": RSIStrategy,
            "趋势-情绪-时机策略": TrendEmotionTimingStrategy
        }
        
        selected_strategy_name = st.selectbox(
            "选择策略",
            options=list(strategy_map.keys())
        )
    
    # 回测参数
    st.subheader("回测参数")
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        initial_capital = st.number_input(
            "初始资金 (元)",
            min_value=10000,
            max_value=10000000,
            value=100000,
            step=10000
        )
    
    with col2:
        commission = st.number_input(
            "手续费率 (%)",
            min_value=0.0,
            max_value=1.0,
            value=0.03,
            step=0.01
        ) / 100
    
    # 日期范围选择
    try:
        full_data = data_loader.load_data(selected_stock)
        min_date = pd.to_datetime(full_data.index.min()).date()
        max_date = pd.to_datetime(full_data.index.max()).date()
        
        with col3:
            start_date = st.date_input(
                "开始日期",
                value=min_date,
                min_value=min_date,
                max_value=max_date
            )
        
        with col4:
            end_date = st.date_input(
                "结束日期",
                value=max_date,
                min_value=min_date,
                max_value=max_date
            )
        
    except Exception as e:
        st.error(f"加载数据失败: {str(e)}")
        return
    
    # 功能选择：普通回测 vs 参数寻优
    st.markdown("---")
    mode = st.radio(
        "选择模式",
        ["普通回测", "参数寻优"],
        horizontal=True,
        key="single_mode"
    )
    
    # 普通回测模式
    if mode == "普通回测":
        # 策略参数配置
        st.subheader("策略参数")
        
        if selected_strategy_name == "双均线策略":
            col1, col2 = st.columns(2)
            with col1:
                short_window = st.slider("短期均线周期", 3, 20, 5)
            with col2:
                long_window = st.slider("长期均线周期", 10, 60, 20)
            strategy = DoubleMAStrategy(short_window=short_window, long_window=long_window)
        
        elif selected_strategy_name == "MACD策略":
            col1, col2, col3 = st.columns(3)
            with col1:
                fast_period = st.slider("快线周期", 5, 20, 12)
            with col2:
                slow_period = st.slider("慢线周期", 15, 40, 26)
            with col3:
                signal_period = st.slider("信号线周期", 5, 15, 9)
            strategy = MACDStrategy(fast_period=fast_period, slow_period=slow_period, signal_period=signal_period)
        
        elif selected_strategy_name == "RSI策略":
            col1, col2, col3 = st.columns(3)
            with col1:
                period = st.slider("RSI周期", 7, 21, 14)
            with col2:
                oversold = st.slider("超卖阈值", 20, 40, 30)
            with col3:
                overbought = st.slider("超买阈值", 60, 80, 70)
            strategy = RSIStrategy(period=period, oversold=oversold, overbought=overbought)
        
        elif selected_strategy_name == "趋势-情绪-时机策略":
            col1, col2 = st.columns(2)
            with col1:
                trend_threshold = st.slider("趋势评分阈值", 0.2, 0.5, 0.33, 0.01)
            with col2:
                timing_threshold = st.slider("时机指标阈值", 0.5, 2.0, 1.0, 0.1)
            strategy = TrendEmotionTimingStrategy(trend_threshold=trend_threshold, timing_threshold=timing_threshold)
        
        # 普通回测按钮
        if st.button("🚀 开始回测", type="primary", key="single_backtest_btn"):
            with st.spinner("正在运行回测..."):
                try:
                    # 加载数据
                    data = data_loader.load_data_by_date_range(
                        selected_stock,
                        str(start_date),
                        str(end_date)
                    )
                    
                    if data.empty:
                        st.error("所选日期范围内没有数据")
                        return
                    
                    # 运行回测
                    engine = BacktestEngine(
                        data=data,
                        initial_capital=initial_capital,
                        commission=commission
                    )
                    
                    results = engine.run(strategy)
                    
                    # 计算性能指标
                    metrics = PerformanceMetrics.calculate_metrics(
                        results['equity_curve'],
                        initial_capital,
                        results['trades']
                    )
                    
                    # 保存到历史记录
                    history_manager = BacktestHistoryManager()
                    stock_info = []
                    for code, name in stocks:
                        if code == selected_stock:
                            stock_info.append({"code": code, "name": name})
                            break
                    
                    # 获取策略参数
                    strategy_params = {}
                    if isinstance(strategy, DoubleMAStrategy):
                        strategy_params = strategy.get_parameters()
                    elif isinstance(strategy, MACDStrategy):
                        strategy_params = strategy.get_parameters()
                    elif isinstance(strategy, RSIStrategy):
                        strategy_params = strategy.get_parameters()
                    
                    backtest_config = {
                        "initial_capital": initial_capital,
                        "commission": commission,
                        "start_date": str(start_date),
                        "end_date": str(end_date)
                    }
                    
                    # 添加metrics到results
                    results['metrics'] = metrics
                    
                    history_manager.save_history(
                        backtest_type="single",
                        stocks=stock_info,
                        strategy_obj=strategy,
                        strategy_params=strategy_params,
                        backtest_config=backtest_config,
                        results=results
                    )
                    
                    # 保存结果到session state
                    st.session_state['single_results'] = results
                    st.session_state['single_metrics'] = metrics
                    st.session_state['single_data'] = data
                    st.session_state['single_strategy_name'] = selected_strategy_name
                    
                    st.success("回测完成并已保存到历史记录！")
                    
                except Exception as e:
                    st.error(f"回测失败: {str(e)}")
                    import traceback
                    st.code(traceback.format_exc())
                    return
    
    # 参数寻优模式
    elif mode == "参数寻优":
        st.subheader("🔍 参数范围设置")
        
        # 根据不同策略显示不同的参数范围输入
        param_ranges = {}
        
        if selected_strategy_name == "双均线策略":
            col1, col2 = st.columns(2)
            with col1:
                st.write("短期均线周期")
                short_min = st.number_input("最小值", 3, 20, 5, key="short_min")
                short_max = st.number_input("最大值", 3, 20, 10, key="short_max")
                short_step = st.number_input("步长", 1, 5, 1, key="short_step")
                param_ranges['short_window'] = list(range(short_min, short_max + 1, short_step))
            
            with col2:
                st.write("长期均线周期")
                long_min = st.number_input("最小值", 10, 60, 20, key="long_min")
                long_max = st.number_input("最大值", 10, 60, 40, key="long_max")
                long_step = st.number_input("步长", 1, 10, 5, key="long_step")
                param_ranges['long_window'] = list(range(long_min, long_max + 1, long_step))
            
            strategy_class = DoubleMAStrategy
        
        elif selected_strategy_name == "MACD策略":
            col1, col2, col3 = st.columns(3)
            with col1:
                st.write("快线周期")
                fast_min = st.number_input("最小值", 5, 20, 10, key="fast_min")
                fast_max = st.number_input("最大值", 5, 20, 15, key="fast_max")
                fast_step = st.number_input("步长", 1, 5, 2, key="fast_step")
                param_ranges['fast_period'] = list(range(fast_min, fast_max + 1, fast_step))
            
            with col2:
                st.write("慢线周期")
                slow_min = st.number_input("最小值", 15, 40, 20, key="slow_min")
                slow_max = st.number_input("最大值", 15, 40, 30, key="slow_max")
                slow_step = st.number_input("步长", 1, 10, 5, key="slow_step")
                param_ranges['slow_period'] = list(range(slow_min, slow_max + 1, slow_step))
            
            with col3:
                st.write("信号线周期")
                signal_min = st.number_input("最小值", 5, 15, 7, key="signal_min")
                signal_max = st.number_input("最大值", 5, 15, 12, key="signal_max")
                signal_step = st.number_input("步长", 1, 5, 2, key="signal_step")
                param_ranges['signal_period'] = list(range(signal_min, signal_max + 1, signal_step))
            
            strategy_class = MACDStrategy
        
        elif selected_strategy_name == "RSI策略":
            col1, col2, col3 = st.columns(3)
            with col1:
                st.write("RSI周期")
                period_min = st.number_input("最小值", 7, 21, 10, key="period_min")
                period_max = st.number_input("最大值", 7, 21, 18, key="period_max")
                period_step = st.number_input("步长", 1, 5, 2, key="period_step")
                param_ranges['period'] = list(range(period_min, period_max + 1, period_step))
            
            with col2:
                st.write("超卖阈值")
                oversold_min = st.number_input("最小值", 20, 40, 25, key="oversold_min")
                oversold_max = st.number_input("最大值", 20, 40, 35, key="oversold_max")
                oversold_step = st.number_input("步长", 1, 5, 5, key="oversold_step")
                param_ranges['oversold'] = list(range(oversold_min, oversold_max + 1, oversold_step))
            
            with col3:
                st.write("超买阈值")
                overbought_min = st.number_input("最小值", 60, 80, 65, key="overbought_min")
                overbought_max = st.number_input("最大值", 60, 80, 75, key="overbought_max")
                overbought_step = st.number_input("步长", 1, 5, 5, key="overbought_step")
                param_ranges['overbought'] = list(range(overbought_min, overbought_max + 1, overbought_step))
            
            strategy_class = RSIStrategy
        
        elif selected_strategy_name == "趋势-情绪-时机策略":
            col1, col2 = st.columns(2)
            with col1:
                st.write("趋势评分阈值")
                trend_min = st.number_input("最小值", 0.20, 0.50, 0.25, 0.01, key="trend_min")
                trend_max = st.number_input("最大值", 0.20, 0.50, 0.40, 0.01, key="trend_max")
                trend_step = st.number_input("步长", 0.01, 0.10, 0.05, 0.01, key="trend_step")
                param_ranges['trend_threshold'] = [round(x, 2) for x in np.arange(trend_min, trend_max + trend_step, trend_step)]
            
            with col2:
                st.write("时机指标阈值")
                timing_min = st.number_input("最小值", 0.5, 2.0, 0.8, 0.1, key="timing_min")
                timing_max = st.number_input("最大值", 0.5, 2.0, 1.5, 0.1, key="timing_max")
                timing_step = st.number_input("步长", 0.1, 0.5, 0.2, 0.1, key="timing_step")
                param_ranges['timing_threshold'] = [round(x, 1) for x in np.arange(timing_min, timing_max + timing_step, timing_step)]
            
            strategy_class = TrendEmotionTimingStrategy
        
        # 显示将要测试的组合数
        total_combinations = 1
        for values in param_ranges.values():
            total_combinations *= len(values)
        
        st.info(f"📊 将要测试 **{total_combinations}** 个参数组合")
        
        # 寻优任务名称
        opt_name = st.text_input(
            "寻优任务名称",
            value=f"{selected_stock_display} - {selected_strategy_name} - 寻参",
            key="opt_name"
        )
        
        # 开始寻优
        if st.button("🔍 开始参数寻优", type="primary", key="start_optimization"):
            with st.spinner(f"正在运行参数寻优，共 {total_combinations} 个组合..."):
                try:
                    # 加载数据
                    data = data_loader.load_data_by_date_range(
                        selected_stock,
                        str(start_date),
                        str(end_date)
                    )
                    
                    if data.empty:
                        st.error("所选日期范围内没有数据")
                        return
                    
                    # 进度条
                    progress_bar = st.progress(0)
                    status_text = st.empty()
                    
                    def update_progress(current, total):
                        progress = current / total
                        progress_bar.progress(progress)
                        status_text.text(f"进度: {current}/{total} ({progress*100:.1f}%)")
                    
                    # 运行寻优
                    results = run_single_optimization(
                        data=data,
                        strategy_class=strategy_class,
                        param_ranges=param_ranges,
                        initial_capital=initial_capital,
                        commission=commission,
                        progress_callback=update_progress
                    )
                    
                    progress_bar.empty()
                    status_text.empty()
                    
                    if not results:
                        st.error("寻优失败，没有生成任何结果")
                        return
                    
                    # 保存寻优结果
                    opt_manager = OptimizationHistoryManager()
                    
                    stock_info = []
                    for code, name in stocks:
                        if code == selected_stock:
                            stock_info.append({"code": code, "name": name})
                            break
                    
                    backtest_config = {
                        "initial_capital": initial_capital,
                        "commission": commission,
                        "start_date": str(start_date),
                        "end_date": str(end_date)
                    }
                    
                    opt_id = opt_manager.save_optimization(
                        name=opt_name,
                        optimization_type="single",
                        stocks=stock_info,
                        strategy_name=selected_strategy_name,
                        param_ranges=param_ranges,
                        results=results,
                        best_params=results[0]['params'],
                        backtest_config=backtest_config
                    )
                    
                    st.success(f"✅ 寻优完成！共测试 {len(results)} 个组合，结果已保存")
                    
                    # 显示最优结果
                    st.markdown("---")
                    st.subheader("🏆 最优参数")
                    
                    best_result = results[0]
                    st.json(best_result['params'])
                    
                    st.subheader("📊 最优结果")
                    metrics = best_result['metrics_summary']
                    
                    col1, col2, col3, col4 = st.columns(4)
                    with col1:
                        st.metric("总收益率", f"{metrics['total_return']*100:.2f}%")
                    with col2:
                        st.metric("夏普比率", f"{metrics['夏普比率']:.2f}")
                    with col3:
                        st.metric("最大回撤", f"{metrics['最大回撤']*100:.2f}%")
                    with col4:
                        st.metric("胜率", f"{metrics['胜率']*100:.2f}%")
                    
                    st.info("📚 完整结果请查看 '🔍 寻参历史' 页面")
                    
                except Exception as e:
                    st.error(f"寻优失败: {str(e)}")
                    import traceback
                    st.code(traceback.format_exc())
                    return
    
    # 显示回测结果
    if 'single_results' in st.session_state:
        results = st.session_state['single_results']
        metrics = st.session_state['single_metrics']
        data = st.session_state['single_data']
        strategy_name = st.session_state['single_strategy_name']
        
        # 性能指标展示
        st.subheader("📊 回测结果")
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("总收益率", metrics.get('总收益率', 'N/A'))
            st.metric("年化收益率", metrics.get('年化收益率', 'N/A'))
        
        with col2:
            st.metric("夏普比率", metrics.get('夏普比率', 'N/A'))
            st.metric("Calmar比率", metrics.get('Calmar比率', 'N/A'))
        
        with col3:
            st.metric("最大回撤", metrics.get('最大回撤', 'N/A'))
            st.metric("年化波动率", metrics.get('年化波动率', 'N/A'))
        
        with col4:
            st.metric("胜率", metrics.get('胜率', 'N/A'))
            st.metric("交易次数", metrics.get('交易次数', 'N/A'))
        
        st.markdown("---")
        
        # 图表展示
        tab1, tab2, tab3, tab4 = st.tabs(["📈 价格与信号", "💰 资金曲线", "📉 回撤分析", "📋 交易明细"])
        
        with tab1:
            st.plotly_chart(
                plot_price_and_signals(data, results['trades'], strategy_name),
                use_container_width=True
            )
        
        with tab2:
            st.plotly_chart(
                plot_equity_curve(results['equity_curve'], initial_capital),
                use_container_width=True
            )
        
        with tab3:
            st.plotly_chart(
                plot_drawdown(results['equity_curve']),
                use_container_width=True
            )
        
        with tab4:
            if not results['trades'].empty:
                trades_display = results['trades'].copy()
                trades_display['date'] = pd.to_datetime(trades_display['date']).dt.strftime('%Y-%m-%d')
                trades_display['type'] = trades_display['type'].map({'buy': '买入', 'sell': '卖出'})
                
                st.dataframe(
                    trades_display,
                    use_container_width=True,
                    hide_index=True
                )
            else:
                st.info("本次回测没有产生交易")
    
    else:
        st.info("👈 请在左侧配置回测参数，然后点击'开始回测'按钮")


def page_batch_backtest():
    """批量回测对比页面"""
    st.header("🔄 批量回测对比")
    
    # 获取当前选择的时间级别
    time_level = st.session_state.get('time_level', 'day')
    
    data_loader = DataLoader(time_level=time_level)
    stocks = data_loader.get_available_stocks()
    
    if not stocks:
        st.error("未找到股票数据文件")
        return
    
    # 配置区域
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("选择标的")
        stock_options = [f"{code} - {name}" for code, name in stocks]
        selected_stocks_display = st.multiselect(
            "选择要回测的股票（可多选）",
            options=stock_options,
            default=stock_options[:3] if len(stock_options) >= 3 else stock_options
        )
        
        selected_stocks = []
        for display in selected_stocks_display:
            for code, name in stocks:
                if display == f"{code} - {name}":
                    selected_stocks.append((code, name))
                    break
    
    with col2:
        st.subheader("选择策略")
        strategy_options = ["双均线策略", "MACD策略", "RSI策略", "趋势-情绪-时机策略"]
        selected_strategy_names = st.multiselect(
            "选择要回测的策略（可多选）",
            options=strategy_options,
            default=["双均线策略"]
        )
    
    # 回测参数
    st.subheader("回测参数")
    col3, col4, col5, col6 = st.columns(4)
    
    with col3:
        initial_capital = st.number_input(
            "初始资金 (元)",
            min_value=10000,
            max_value=10000000,
            value=100000,
            step=10000
        )
    
    with col4:
        commission = st.number_input(
            "手续费率 (%)",
            min_value=0.0,
            max_value=1.0,
            value=0.03,
            step=0.01
        ) / 100
    
    # 日期范围
    try:
        sample_data = data_loader.load_data(stocks[0][0])
        min_date = pd.to_datetime(sample_data.index.min()).date()
        max_date = pd.to_datetime(sample_data.index.max()).date()
        
        with col5:
            start_date = st.date_input(
                "开始日期",
                value=min_date,
                min_value=min_date,
                max_value=max_date
            )
        
        with col6:
            end_date = st.date_input(
                "结束日期",
                value=max_date,
                min_value=min_date,
                max_value=max_date
            )
    except:
        st.error("无法加载日期范围")
        return
    
    # 开始批量回测
    if st.button("🚀 开始批量回测", type="primary"):
        if not selected_stocks:
            st.warning("请至少选择一个标的")
            return
        
        if not selected_strategy_names:
            st.warning("请至少选择一个策略")
            return
        
        # 创建策略实例
        strategies = []
        for name in selected_strategy_names:
            if name == "双均线策略":
                strategies.append(DoubleMAStrategy())
            elif name == "MACD策略":
                strategies.append(MACDStrategy())
            elif name == "RSI策略":
                strategies.append(RSIStrategy())
            elif name == "趋势-情绪-时机策略":
                strategies.append(TrendEmotionTimingStrategy())
        
        # 进度条
        progress_bar = st.progress(0)
        status_text = st.empty()
        
        def update_progress(current, total):
            progress = current / total
            progress_bar.progress(progress)
            status_text.text(f"进度: {current}/{total} ({progress*100:.1f}%)")
        
        # 运行批量回测
        with st.spinner("正在批量回测..."):
            results_df = run_batch_backtest(
                selected_stocks,
                strategies,
                initial_capital,
                commission,
                str(start_date),
                str(end_date),
                progress_callback=update_progress
            )
        
        progress_bar.empty()
        status_text.empty()
        
        if results_df.empty:
            st.error("批量回测失败，没有生成任何结果")
            return
        
        # 保存每个回测结果到历史记录
        history_manager = BacktestHistoryManager()
        saved_count = 0
        
        for idx, row in results_df.iterrows():
            try:
                # 构建股票信息
                stock_info = [{
                    "code": row['股票代码'],
                    "name": row['股票名称']
                }]
                
                # 获取策略对象
                strategy_obj = None
                for strategy in strategies:
                    if strategy.name == row['策略名称']:
                        strategy_obj = strategy
                        break
                
                if strategy_obj is None:
                    continue
                
                # 获取策略参数
                strategy_params = {}
                if isinstance(strategy_obj, DoubleMAStrategy):
                    strategy_params = strategy_obj.get_parameters()
                elif isinstance(strategy_obj, MACDStrategy):
                    strategy_params = strategy_obj.get_parameters()
                elif isinstance(strategy_obj, RSIStrategy):
                    strategy_params = strategy_obj.get_parameters()
                elif isinstance(strategy_obj, TrendEmotionTimingStrategy):
                    strategy_params = strategy_obj.get_parameters()
                
                # 回测配置
                backtest_config = {
                    "initial_capital": initial_capital,
                    "commission": commission,
                    "start_date": str(start_date),
                    "end_date": str(end_date)
                }
                
                # 构建结果（包含metrics）
                batch_results = row['详细结果'].copy()
                batch_results['metrics'] = row['原始指标']
                
                # 保存历史
                history_manager.save_history(
                    backtest_type="single",
                    stocks=stock_info,
                    strategy_obj=strategy_obj,
                    strategy_params=strategy_params,
                    backtest_config=backtest_config,
                    results=batch_results
                )
                saved_count += 1
                
            except Exception as e:
                print(f"保存历史记录失败: {str(e)}")
                continue
        
        st.session_state['batch_results'] = results_df
        st.success(f"批量回测完成！共生成 {len(results_df)} 个结果，已保存 {saved_count} 条历史记录")
    
    # 显示批量回测结果
    if 'batch_results' in st.session_state:
        results_df = st.session_state['batch_results']
        
        st.markdown("---")
        st.subheader("📊 回测结果总览")
        
        # 排序选项
        col1, col2 = st.columns([3, 1])
        with col1:
            sort_by = st.selectbox(
                "排序依据",
                options=['总收益率(%)', '年化收益率(%)', '夏普比率', '最大回撤(%)', '胜率(%)', 'Calmar比率'],
                index=0
            )
        with col2:
            sort_order = st.radio("排序", ["降序", "升序"], horizontal=True)
        
        # 排序
        ascending = (sort_order == "升序")
        if sort_by == '最大回撤(%)':  # 回撤是负值，降序表示从小到大
            ascending = not ascending
        
        sorted_df = results_df.sort_values(by=sort_by, ascending=ascending)
        
        # 显示表格
        display_df = format_metrics_for_display(sorted_df)
        st.dataframe(display_df, use_container_width=True, hide_index=True)
        
        # 详情查看
        st.markdown("---")
        st.subheader("📈 详细分析")
        
        # 选择要查看的行
        if len(sorted_df) > 0:
            row_options = [
                f"{row['股票名称']} - {row['策略名称']} (收益: {row['总收益率(%)']}%)"
                for idx, row in sorted_df.iterrows()
            ]
            
            selected_row_display = st.selectbox(
                "选择要查看详情的回测结果",
                options=row_options
            )
            
            selected_idx = row_options.index(selected_row_display)
            selected_row = sorted_df.iloc[selected_idx]
            
            # 显示详细指标
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.metric("总收益率", f"{selected_row['总收益率(%)']}%")
                st.metric("年化收益率", f"{selected_row['年化收益率(%)']}%")
            
            with col2:
                st.metric("夏普比率", f"{selected_row['夏普比率']}")
                st.metric("Calmar比率", f"{selected_row['Calmar比率']}")
            
            with col3:
                st.metric("最大回撤", f"{selected_row['最大回撤(%)']}%")
                st.metric("胜率", f"{selected_row['胜率(%)']}%")
            
            with col4:
                st.metric("交易次数", selected_row['交易次数'])
            
            # 显示图表
            st.markdown("---")
            tab1, tab2, tab3 = st.tabs(["📈 价格与信号", "💰 资金曲线", "📉 回撤分析"])
            
            detail_results = selected_row['详细结果']
            detail_data = selected_row['数据']
            
            with tab1:
                st.plotly_chart(
                    plot_price_and_signals(detail_data, detail_results['trades'], selected_row['策略名称']),
                    use_container_width=True
                )
            
            with tab2:
                st.plotly_chart(
                    plot_equity_curve(detail_results['equity_curve'], initial_capital),
                    use_container_width=True
                )
            
            with tab3:
                st.plotly_chart(
                    plot_drawdown(detail_results['equity_curve']),
                    use_container_width=True
                )


def page_rotation_backtest():
    """轮动策略回测页面"""
    st.header("🔄 轮动策略回测")
    
    # 获取当前选择的时间级别
    time_level = st.session_state.get('time_level', 'day')
    
    data_loader = DataLoader(time_level=time_level)
    stocks = data_loader.get_available_stocks()
    
    if not stocks:
        st.error("未找到股票数据文件")
        return
    
    # 配置区域
    st.subheader("选择标的池")
    stock_options = [f"{code} - {name}" for code, name in stocks]
    selected_stocks_display = st.multiselect(
        "选择轮动池中的股票（至少选择2个）",
        options=stock_options,
        default=stock_options[:5] if len(stock_options) >= 5 else stock_options
    )
    
    selected_stocks = {}
    for display in selected_stocks_display:
        for code, name in stocks:
            if display == f"{code} - {name}":
                selected_stocks[code] = name
                break
    
    # 策略选择
    st.subheader("轮动策略")
    rotation_strategy = st.selectbox(
        "选择轮动策略",
        options=["动量轮动策略", "相对强弱轮动策略"]
    )
    
    # 回测参数
    st.subheader("回测参数")
    col3, col4, col5, col6 = st.columns(4)
    
    with col3:
        initial_capital = st.number_input(
            "初始资金 (元)",
            min_value=10000,
            max_value=10000000,
            value=100000,
            step=10000
        )
    
    with col4:
        commission = st.number_input(
            "手续费率 (%)",
            min_value=0.0,
            max_value=1.0,
            value=0.03,
            step=0.01
        ) / 100
    
    # 日期范围
    try:
        sample_data = data_loader.load_data(stocks[0][0])
        min_date = pd.to_datetime(sample_data.index.min()).date()
        max_date = pd.to_datetime(sample_data.index.max()).date()
        
        with col5:
            start_date = st.date_input(
                "开始日期",
                value=min_date,
                min_value=min_date,
                max_value=max_date,
                key="rotation_start"
            )
        
        with col6:
            end_date = st.date_input(
                "结束日期",
                value=max_date,
                min_value=min_date,
                max_value=max_date,
                key="rotation_end"
            )
    except:
        st.error("无法加载日期范围")
        return
    
    # 功能选择：普通回测 vs 参数寻优
    st.markdown("---")
    mode = st.radio(
        "选择模式",
        ["普通回测", "参数寻优"],
        horizontal=True,
        key="rotation_mode"
    )
    
    # 普通回测模式
    if mode == "普通回测":
        # 策略参数
        st.subheader("策略参数")
        col1, col2 = st.columns(2)
        with col1:
            lookback_period = st.slider("回看周期（天）", 5, 60, 20, key="rot_lookback")
        with col2:
            top_n = st.slider("持仓数量", 1, min(5, len(selected_stocks)), min(2, len(selected_stocks)), key="rot_topn")
        
        # 开始回测
        if st.button("🚀 开始轮动回测", type="primary", key="rotation_backtest_btn"):
            if len(selected_stocks) < 2:
                st.warning("请至少选择2个标的")
                return
            
            with st.spinner("正在运行轮动策略回测..."):
                try:
                    # 加载所有标的数据
                    multi_data = {}
                    for stock_code in selected_stocks.keys():
                        data = data_loader.load_data_by_date_range(
                            stock_code,
                            str(start_date),
                            str(end_date)
                        )
                        if not data.empty:
                            multi_data[stock_code] = data
                    
                    if len(multi_data) < 2:
                        st.error("有效数据不足2个标的")
                        return
                    
                    # 创建轮动策略
                    if rotation_strategy == "动量轮动策略":
                        strategy = MomentumRotationStrategy(
                            lookback_period=lookback_period,
                            top_n=top_n
                        )
                    else:
                        strategy = RSRotationStrategy(
                            lookback_period=lookback_period,
                            top_n=top_n
                        )
                    
                    # 运行回测
                    engine = RotationBacktestEngine(
                        multi_data=multi_data,
                        initial_capital=initial_capital,
                        commission=commission
                    )
                    
                    results = engine.run(strategy)
                    
                    # 计算性能指标
                    metrics = PerformanceMetrics.calculate_metrics(
                        results['equity_curve'],
                        initial_capital,
                        results['trades']
                    )
                    
                    # 保存到历史记录
                    history_manager = BacktestHistoryManager()
                    
                    # 构建股票信息列表
                    stock_info = []
                    for code, name in selected_stocks.items():
                        stock_info.append({
                            "code": code,
                            "name": name
                        })
                    
                    # 获取策略参数
                    strategy_params = strategy.get_parameters()
                    
                    # 回测配置
                    backtest_config = {
                        "initial_capital": initial_capital,
                        "commission": commission,
                        "start_date": str(start_date),
                        "end_date": str(end_date)
                    }
                    
                    # 添加metrics到results
                    results['metrics'] = metrics
                    
                    # 保存历史（轮动策略类型）
                    history_manager.save_history(
                        backtest_type="rotation",
                        stocks=stock_info,
                        strategy_obj=strategy,
                        strategy_params=strategy_params,
                        backtest_config=backtest_config,
                        results=results
                    )
                    
                    st.session_state['rotation_results'] = results
                    st.session_state['rotation_metrics'] = metrics
                    st.session_state['rotation_strategy'] = rotation_strategy
                    st.session_state['rotation_stocks'] = selected_stocks
                    
                    st.success("轮动策略回测完成并已保存到历史记录！")
                    
                except Exception as e:
                    st.error(f"回测失败: {str(e)}")
                    import traceback
                    st.code(traceback.format_exc())
                    return
    
    # 参数寻优模式
    elif mode == "参数寻优":
        st.subheader("🔍 参数范围设置")
        
        col1, col2 = st.columns(2)
        with col1:
            st.write("回看周期（天）")
            lookback_min = st.number_input("最小值", 5, 60, 10, key="lookback_min")
            lookback_max = st.number_input("最大值", 5, 60, 30, key="lookback_max")
            lookback_step = st.number_input("步长", 1, 10, 5, key="lookback_step")
        
        with col2:
            st.write("持仓数量")
            max_topn = min(5, len(selected_stocks))
            topn_min = st.number_input("最小值", 1, max_topn, 1, key="topn_min")
            topn_max = st.number_input("最大值", 1, max_topn, min(3, max_topn), key="topn_max")
            topn_step = st.number_input("步长", 1, 3, 1, key="topn_step")
        
        param_ranges = {
            'lookback_period': list(range(lookback_min, lookback_max + 1, lookback_step)),
            'top_n': list(range(topn_min, topn_max + 1, topn_step))
        }
        
        # 显示将要测试的组合数
        total_combinations = len(param_ranges['lookback_period']) * len(param_ranges['top_n'])
        st.info(f"📊 将要测试 **{total_combinations}** 个参数组合")
        
        # 寻优任务名称
        opt_name = st.text_input(
            "寻优任务名称",
            value=f"{rotation_strategy} - 寻参",
            key="rot_opt_name"
        )
        
        # 开始寻优
        if st.button("🔍 开始参数寻优", type="primary", key="start_rot_optimization"):
            if len(selected_stocks) < 2:
                st.warning("请至少选择2个标的")
                return
            
            with st.spinner(f"正在运行参数寻优，共 {total_combinations} 个组合..."):
                try:
                    # 加载所有标的数据
                    multi_data = {}
                    for stock_code in selected_stocks.keys():
                        data = data_loader.load_data_by_date_range(
                            stock_code,
                            str(start_date),
                            str(end_date)
                        )
                        if not data.empty:
                            multi_data[stock_code] = data
                    
                    if len(multi_data) < 2:
                        st.error("有效数据不足2个标的")
                        return
                    
                    # 进度条
                    progress_bar = st.progress(0)
                    status_text = st.empty()
                    
                    def update_progress(current, total):
                        progress = current / total
                        progress_bar.progress(progress)
                        status_text.text(f"进度: {current}/{total} ({progress*100:.1f}%)")
                    
                    # 准备策略类
                    if rotation_strategy == "动量轮动策略":
                        strategy_class = MomentumRotationStrategy
                    else:
                        strategy_class = RSRotationStrategy
                    
                    # 运行寻优
                    results = run_rotation_optimization(
                        multi_data=multi_data,
                        strategy_class=strategy_class,
                        param_ranges=param_ranges,
                        initial_capital=initial_capital,
                        commission=commission,
                        progress_callback=update_progress
                    )
                    
                    progress_bar.empty()
                    status_text.empty()
                    
                    if not results:
                        st.error("寻优失败，没有生成任何结果")
                        return
                    
                    # 保存寻优结果
                    opt_manager = OptimizationHistoryManager()
                    
                    stock_info = []
                    for code, name in selected_stocks.items():
                        stock_info.append({"code": code, "name": name})
                    
                    backtest_config = {
                        "initial_capital": initial_capital,
                        "commission": commission,
                        "start_date": str(start_date),
                        "end_date": str(end_date)
                    }
                    
                    opt_id = opt_manager.save_optimization(
                        name=opt_name,
                        optimization_type="rotation",
                        stocks=stock_info,
                        strategy_name=rotation_strategy,
                        param_ranges=param_ranges,
                        results=results,
                        best_params=results[0]['params'],
                        backtest_config=backtest_config
                    )
                    
                    st.success(f"✅ 寻优完成！共测试 {len(results)} 个组合，结果已保存")
                    
                    # 显示最优结果
                    st.markdown("---")
                    st.subheader("🏆 最优参数")
                    
                    best_result = results[0]
                    st.json(best_result['params'])
                    
                    st.subheader("📊 最优结果")
                    metrics = best_result['metrics_summary']
                    
                    col1, col2, col3, col4 = st.columns(4)
                    with col1:
                        st.metric("总收益率", f"{metrics['total_return']*100:.2f}%")
                    with col2:
                        st.metric("夏普比率", f"{metrics['夏普比率']:.2f}")
                    with col3:
                        st.metric("最大回撤", f"{metrics['最大回撤']*100:.2f}%")
                    with col4:
                        st.metric("胜率", f"{metrics['胜率']*100:.2f}%")
                    
                    st.info("📚 完整结果请查看 '🔍 寻参历史' 页面")
                    
                except Exception as e:
                    st.error(f"寻优失败: {str(e)}")
                    import traceback
                    st.code(traceback.format_exc())
                    return
    
    # 显示结果
    if 'rotation_results' in st.session_state:
        results = st.session_state['rotation_results']
        metrics = st.session_state['rotation_metrics']
        rotation_strategy_name = st.session_state['rotation_strategy']
        rotation_stocks = st.session_state['rotation_stocks']
        
        st.markdown("---")
        st.subheader("📊 回测结果")
        
        # 性能指标
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("总收益率", metrics.get('总收益率', 'N/A'))
            st.metric("年化收益率", metrics.get('年化收益率', 'N/A'))
        
        with col2:
            st.metric("夏普比率", metrics.get('夏普比率', 'N/A'))
            st.metric("Calmar比率", metrics.get('Calmar比率', 'N/A'))
        
        with col3:
            st.metric("最大回撤", metrics.get('最大回撤', 'N/A'))
            st.metric("年化波动率", metrics.get('年化波动率', 'N/A'))
        
        with col4:
            st.metric("胜率", metrics.get('胜率', 'N/A'))
            st.metric("交易次数", metrics.get('交易次数', 'N/A'))
        
        st.markdown("---")
        
        # 图表展示
        tab1, tab2, tab3 = st.tabs(["💰 资金曲线", "📉 回撤分析", "📋 交易明细"])
        
        with tab1:
            st.plotly_chart(
                plot_equity_curve(results['equity_curve'], initial_capital),
                use_container_width=True
            )
        
        with tab2:
            st.plotly_chart(
                plot_drawdown(results['equity_curve']),
                use_container_width=True
            )
        
        with tab3:
            if not results['trades'].empty:
                trades_display = results['trades'].copy()
                trades_display['date'] = pd.to_datetime(trades_display['date']).dt.strftime('%Y-%m-%d')
                trades_display['type'] = trades_display['type'].map({'buy': '买入', 'sell': '卖出'})
                
                # 添加股票名称
                trades_display['股票名称'] = trades_display['stock'].map(rotation_stocks)
                
                # 重新排列列
                trades_display = trades_display[['date', 'stock', '股票名称', 'type', 'price', 'shares']]
                trades_display.columns = ['日期', '股票代码', '股票名称', '类型', '价格', '数量']
                
                st.dataframe(
                    trades_display,
                    use_container_width=True,
                    hide_index=True
                )
            else:
                st.info("本次回测没有产生交易")
    
    else:
        st.info("👈 请配置轮动策略参数，然后点击'开始轮动回测'按钮")


def main():
    """主函数"""
    # st.title("📈 股票量化回测系统")
    
    # 侧边栏选择功能
    st.sidebar.title("📊 功能选择")
    
    # 数据级别选择
    st.sidebar.markdown("---")
    st.sidebar.subheader("⏰ 数据级别")
    
    # 初始化临时的DataLoader来获取可用时间级别
    temp_loader = DataLoader()
    available_levels = temp_loader.get_available_time_levels()
    
    # 时间级别映射（用于显示友好名称）
    level_map = {
        'day': '日线',
        'min60': '60分钟',
        'min30': '30分钟',
        'min15': '15分钟',
        'min5': '5分钟'
    }
    
    # 生成选项（显示友好名称，但value是实际的级别标识）
    level_options = {level_map.get(level, level): level for level in available_levels}
    
    if level_options:
        selected_level_display = st.sidebar.radio(
            "选择数据时间级别",
            options=list(level_options.keys()),
            index=0,
            key="time_level_selector"
        )
        selected_time_level = level_options[selected_level_display]
    else:
        st.sidebar.error("未找到任何数据文件")
        selected_time_level = 'day'
    
    # 将时间级别存储到session_state
    if 'time_level' not in st.session_state or st.session_state.get('time_level') != selected_time_level:
        st.session_state['time_level'] = selected_time_level
        # 清空之前的结果，因为数据级别改变了
        for key in ['single_results', 'batch_results', 'rotation_results']:
            if key in st.session_state:
                del st.session_state[key]
    
    st.sidebar.markdown("---")
    
    page = st.sidebar.radio(
        "请选择功能模块",
        ["📊 单标的回测", "🔄 批量回测对比", "🔁 轮动策略", "🔀 多周期策略", "📚 回测历史", "🔍 寻参历史"],
        index=0
    )
    
    st.sidebar.markdown("---")
    
    # 根据选择显示不同页面
    if page == "📊 单标的回测":
        page_single_backtest()
    elif page == "🔄 批量回测对比":
        page_batch_backtest()
    elif page == "🔁 轮动策略":
        page_rotation_backtest()
    elif page == "🔀 多周期策略":
        page_multi_timeframe_backtest()
    elif page == "📚 回测历史":
        page_backtest_history()
    elif page == "🔍 寻参历史":
        page_optimization_history()


if __name__ == "__main__":
    main()
