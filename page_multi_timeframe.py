"""
多周期策略回测页面
"""
import streamlit as st
import pandas as pd
import numpy as np
from data_loader import DataLoader
from backtest_engine import BacktestEngine, PerformanceMetrics
from strategies.external.bollinger_oscillator import BollingerOscillatorStrategy
from plot_utils import plot_price_and_signals, plot_equity_curve, plot_drawdown
from history_manager import BacktestHistoryManager


def page_multi_timeframe_backtest():
    """多周期策略回测页面"""
    st.header("🔀 多周期策略回测")
    
    st.info("💡 多周期策略同时使用多个时间周期的数据，例如：日线判断趋势，小时线寻找入场点")
    
    # 配置区域
    st.subheader("回测配置")
    
    # 数据加载器（主周期和辅助周期）
    col1, col2 = st.columns(2)
    
    with col1:
        # 主时间周期选择
        main_timeframe = st.selectbox(
            "主时间周期",
            options=["min60", "min30", "min15", "day"],
            index=0,
            help="用于回测的主要时间周期"
        )
    
    with col2:
        # 辅助时间周期选择
        aux_timeframe = st.selectbox(
            "辅助时间周期",
            options=["day", "min60", "min30"],
            index=0,
            help="用于辅助判断的高级别时间周期"
        )
    
    # 检查周期合理性
    timeframe_order = {"min15": 1, "min30": 2, "min60": 3, "day": 4}
    if timeframe_order.get(main_timeframe, 0) >= timeframe_order.get(aux_timeframe, 0):
        st.warning("⚠️ 通常主时间周期应小于辅助时间周期（例如：主=60分钟，辅助=日线）")
    
    # 加载可用股票
    data_loader = DataLoader(time_level=main_timeframe)
    stocks = data_loader.get_available_stocks()
    
    if not stocks:
        st.error(f"未找到 {main_timeframe} 级别的股票数据文件")
        return
    
    # 选择股票
    col1, col2 = st.columns(2)
    
    with col1:
        stock_options = {f"{code} - {name}": code for code, name in stocks}
        selected_stock_display = st.selectbox(
            "选择股票",
            options=list(stock_options.keys())
        )
        selected_stock = stock_options[selected_stock_display]
    
    with col2:
        # 策略选择
        strategy_options = {
            "布林带+震荡指标": "bollinger_oscillator"
        }
        selected_strategy_name = st.selectbox(
            "选择多周期策略",
            options=list(strategy_options.keys())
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
                max_value=max_date,
                key="mtf_start"
            )
        
        with col4:
            end_date = st.date_input(
                "结束日期",
                value=max_date,
                min_value=min_date,
                max_value=max_date,
                key="mtf_end"
            )
        
    except Exception as e:
        st.error(f"加载数据失败: {str(e)}")
        return
    
    # 策略参数配置
    st.subheader("策略参数")
    
    if selected_strategy_name == "布林带+震荡指标":
        st.markdown("""
        **策略说明**：
        - 使用辅助周期（如日线）的布林带判断整体趋势方向
        - 使用主周期（如60分钟）的震荡指标寻找入场时机
        - 严格规避未来函数，确保回测真实性
        """)
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            bb_period = st.slider(
                f"布林带周期 ({aux_timeframe})",
                min_value=10,
                max_value=40,
                value=20,
                help="在辅助时间周期上计算布林带的周期"
            )
            bb_std = st.slider(
                "布林带标准差倍数",
                min_value=1.0,
                max_value=3.0,
                value=2.0,
                step=0.1
            )
        
        with col2:
            osc_n1 = st.slider(
                f"震荡指标周期 ({main_timeframe})",
                min_value=7,
                max_value=30,
                value=14,
                help="在主时间周期上计算震荡指标的短期周期"
            )
            osc_n2 = st.slider(
                "震荡指标长期周期",
                min_value=14,
                max_value=60,
                value=28
            )
        
        with col3:
            slope_period = st.slider(
                "中轨斜率周期",
                min_value=3,
                max_value=10,
                value=5,
                help="判断布林带中轨趋势的周期"
            )
            osc_threshold = st.slider(
                "震荡指标阈值",
                min_value=10,
                max_value=30,
                value=20,
                help="震荡指标上穿此值时产生买入信号"
            )
        
        strategy = BollingerOscillatorStrategy(
            bb_period=bb_period,
            bb_std=bb_std,
            osc_n1=osc_n1,
            osc_n2=osc_n2,
            slope_period=slope_period,
            osc_threshold=osc_threshold
        )
    
    # 开始回测按钮
    st.markdown("---")
    if st.button("🚀 开始多周期回测", type="primary", key="mtf_backtest_btn"):
        with st.spinner("正在加载多周期数据并运行回测..."):
            try:
                # 1. 加载主周期数据
                main_loader = DataLoader(time_level=main_timeframe)
                main_data = main_loader.load_data_by_date_range(
                    selected_stock,
                    str(start_date),
                    str(end_date)
                )
                
                if main_data.empty:
                    st.error(f"{main_timeframe} 周期在所选日期范围内没有数据")
                    return
                
                # 2. 加载多周期数据
                st.info(f"📊 正在加载多周期数据：主周期={main_timeframe}, 辅助周期={aux_timeframe}")
                
                multi_tf_data = {}
                
                # 加载辅助周期数据
                aux_loader = DataLoader(time_level=aux_timeframe)
                aux_data = aux_loader.load_data_by_date_range(
                    selected_stock,
                    str(start_date),
                    str(end_date)
                )
                
                if aux_data.empty:
                    st.warning(f"{aux_timeframe} 周期数据为空，将使用单周期模式")
                else:
                    multi_tf_data[aux_timeframe] = aux_data
                    multi_tf_data[main_timeframe] = main_data
                    st.success(f"✅ 成功加载：{main_timeframe}({len(main_data)}条) + {aux_timeframe}({len(aux_data)}条)")
                
                # 3. 运行回测
                st.info("🔄 正在运行回测引擎...")
                engine = BacktestEngine(
                    data=main_data,
                    initial_capital=initial_capital,
                    commission=commission,
                    multi_timeframe_data=multi_tf_data if multi_tf_data else None
                )
                
                results = engine.run(strategy)
                
                # 4. 计算性能指标
                metrics = PerformanceMetrics.calculate_metrics(
                    results['equity_curve'],
                    initial_capital,
                    results['trades']
                )
                
                # 5. 保存到历史记录
                history_manager = BacktestHistoryManager()
                stock_info = []
                for code, name in stocks:
                    if code == selected_stock:
                        stock_info.append({"code": code, "name": name})
                        break
                
                strategy_params = strategy.get_parameters()
                strategy_params['main_timeframe'] = main_timeframe
                strategy_params['aux_timeframe'] = aux_timeframe
                
                backtest_config = {
                    "initial_capital": initial_capital,
                    "commission": commission,
                    "start_date": str(start_date),
                    "end_date": str(end_date),
                    "main_timeframe": main_timeframe,
                    "aux_timeframe": aux_timeframe
                }
                
                # 添加metrics到results
                results['metrics'] = metrics
                
                history_manager.save_history(
                    backtest_type="multi_timeframe",
                    stocks=stock_info,
                    strategy_obj=strategy,
                    strategy_params=strategy_params,
                    backtest_config=backtest_config,
                    results=results
                )
                
                # 保存到session state
                st.session_state['mtf_results'] = results
                st.session_state['mtf_metrics'] = metrics
                st.session_state['mtf_data'] = main_data
                st.session_state['mtf_strategy_name'] = selected_strategy_name
                
                st.success("✅ 多周期回测完成并已保存到历史记录！")
                
            except Exception as e:
                st.error(f"❌ 回测失败: {str(e)}")
                import traceback
                st.code(traceback.format_exc())
                return
    
    # 显示回测结果
    if 'mtf_results' in st.session_state:
        results = st.session_state['mtf_results']
        metrics = st.session_state['mtf_metrics']
        data = st.session_state['mtf_data']
        strategy_name = st.session_state['mtf_strategy_name']
        
        st.markdown("---")
        st.subheader("📊 回测结果")
        
        # 性能指标展示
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
                plot_price_and_signals(data, results['trades'], f"{strategy_name} ({main_timeframe})"),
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
                trades_display['date'] = pd.to_datetime(trades_display['date']).dt.strftime('%Y-%m-%d %H:%M')
                trades_display['type'] = trades_display['type'].map({'buy': '买入', 'sell': '卖出'})
                
                st.dataframe(
                    trades_display,
                    use_container_width=True,
                    hide_index=True
                )
            else:
                st.info("本次回测没有产生交易")
        
        # 策略说明
        with st.expander("📚 未来函数规避说明"):
            st.markdown("""
            ### ✅ 如何确保没有使用未来数据？
            
            1. **时间对齐机制**
               - 在每个主周期K线上，只使用该时刻之前已完成的辅助周期K线
               - 例如：60分钟K线在 `2024-01-15 10:30`，只能使用 `2024-01-14` 的日线数据
            
            2. **逐Bar遍历**
               - 策略逐根K线遍历数据
               - 每次只传递当前时刻及之前的数据切片
               - 不使用 `shift(-1)` 等向后查看的操作
            
            3. **指标计算**
               - 辅助周期指标在完整数据上计算
               - 但取值时通过时间过滤确保不用未来数据
               - 使用 `data[data.index <= current_time]` 过滤
            
            ### 📖 策略逻辑
            
            - **趋势判断**：使用辅助周期布林带中轨斜率判断趋势方向
            - **入场时机**：主周期震荡指标从超卖区（<20）反转向上
            - **出场条件**：辅助周期趋势转向下 或 跌破布林带下轨
            
            ### ⚠️ 注意事项
            
            - 确保两个周期的数据文件都存在
            - 数据文件命名格式：`代码_名称_周期.csv`
            - 所有数据必须有时间索引且已排序
            """)
    
    else:
        st.info("👈 请在上方配置回测参数，然后点击'开始多周期回测'按钮")
