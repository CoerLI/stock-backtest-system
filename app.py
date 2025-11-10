"""
股票量化回测系统 - Streamlit界面
"""
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import sys
import os

# 添加当前目录到系统路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from data_loader import DataLoader
from strategies import (
    DoubleMAStrategy, MACDStrategy, RSIStrategy,
    MomentumRotationStrategy, RSRotationStrategy
)
from backtest_engine import BacktestEngine, PerformanceMetrics, RotationBacktestEngine


# 页面配置
st.set_page_config(
    page_title="股票量化回测系统",
    page_icon="📈",
    layout="wide"
)


def plot_price_and_signals(data, trades, strategy_name):
    """绘制价格走势和交易信号"""
    fig = make_subplots(
        rows=2, cols=1,
        shared_xaxes=True,
        vertical_spacing=0.05,
        row_heights=[0.7, 0.3],
        subplot_titles=('价格走势与交易信号', '持仓情况')
    )
    
    # 绘制K线图
    fig.add_trace(
        go.Candlestick(
            x=data.index,
            open=data['open'],
            high=data['high'],
            low=data['low'],
            close=data['close'],
            name='K线',
            increasing_line_color='red',
            decreasing_line_color='green'
        ),
        row=1, col=1
    )
    
    # 绘制均线（如果是双均线策略）
    if 'short_ma' in data.columns:
        fig.add_trace(
            go.Scatter(
                x=data.index,
                y=data['short_ma'],
                name=f'短期均线',
                line=dict(color='blue', width=1)
            ),
            row=1, col=1
        )
    
    if 'long_ma' in data.columns:
        fig.add_trace(
            go.Scatter(
                x=data.index,
                y=data['long_ma'],
                name=f'长期均线',
                line=dict(color='orange', width=1)
            ),
            row=1, col=1
        )
    
    # 标记买卖点
    if not trades.empty:
        buy_trades = trades[trades['type'] == 'buy']
        sell_trades = trades[trades['type'] == 'sell']
        
        if not buy_trades.empty:
            fig.add_trace(
                go.Scatter(
                    x=buy_trades['date'],
                    y=buy_trades['price'],
                    mode='markers',
                    name='买入',
                    marker=dict(
                        symbol='triangle-up',
                        size=15,
                        color='red',
                        line=dict(color='darkred', width=2)
                    )
                ),
                row=1, col=1
            )
        
        if not sell_trades.empty:
            fig.add_trace(
                go.Scatter(
                    x=sell_trades['date'],
                    y=sell_trades['price'],
                    mode='markers',
                    name='卖出',
                    marker=dict(
                        symbol='triangle-down',
                        size=15,
                        color='green',
                        line=dict(color='darkgreen', width=2)
                    )
                ),
                row=1, col=1
            )
    
    # 绘制持仓情况
    position_status = []
    current_position = 0
    
    for idx in data.index:
        if not trades.empty:
            buy_before = trades[(trades['date'] <= idx) & (trades['type'] == 'buy')]
            sell_before = trades[(trades['date'] <= idx) & (trades['type'] == 'sell')]
            
            if len(buy_before) > len(sell_before):
                current_position = 1
            else:
                current_position = 0
        
        position_status.append(current_position)
    
    fig.add_trace(
        go.Scatter(
            x=data.index,
            y=position_status,
            name='持仓状态',
            fill='tozeroy',
            line=dict(color='rgba(0, 100, 255, 0.5)')
        ),
        row=2, col=1
    )
    
    fig.update_xaxes(title_text="日期", row=2, col=1)
    fig.update_yaxes(title_text="价格", row=1, col=1)
    fig.update_yaxes(title_text="持仓", row=2, col=1)
    
    fig.update_layout(
        height=800,
        showlegend=True,
        xaxis_rangeslider_visible=False
    )
    
    return fig


def plot_equity_curve(equity_curve, initial_capital):
    """绘制资金曲线"""
    fig = go.Figure()
    
    fig.add_trace(
        go.Scatter(
            x=equity_curve['date'],
            y=equity_curve['equity'],
            name='总资产',
            line=dict(color='blue', width=2)
        )
    )
    
    fig.add_trace(
        go.Scatter(
            x=equity_curve['date'],
            y=[initial_capital] * len(equity_curve),
            name='初始资金',
            line=dict(color='red', width=1, dash='dash')
        )
    )
    
    fig.update_layout(
        title='资金曲线',
        xaxis_title='日期',
        yaxis_title='资产 (元)',
        height=400,
        showlegend=True
    )
    
    return fig


def plot_drawdown(equity_curve):
    """绘制回撤曲线"""
    equity = equity_curve['equity'].values
    cumulative = pd.Series(equity)
    running_max = cumulative.expanding().max()
    drawdown = (cumulative - running_max) / running_max * 100
    
    fig = go.Figure()
    
    fig.add_trace(
        go.Scatter(
            x=equity_curve['date'],
            y=drawdown,
            fill='tozeroy',
            name='回撤',
            line=dict(color='red')
        )
    )
    
    fig.update_layout(
        title='回撤曲线',
        xaxis_title='日期',
        yaxis_title='回撤 (%)',
        height=400,
        showlegend=True
    )
    
    return fig


def main():
    """主函数"""
    st.title("📈 股票量化回测系统")
    st.markdown("---")
    
    # 侧边栏配置
    st.sidebar.header("回测配置")
    
    # 加载数据
    data_loader = DataLoader()
    stocks = data_loader.get_available_stocks()
    
    if not stocks:
        st.error("未找到股票数据文件，请确保数据文件在 index_data 目录下")
        return
    
    # 选择股票
    stock_options = {f"{code} - {name}": code for code, name in stocks}
    selected_stock_display = st.sidebar.selectbox(
        "选择股票",
        options=list(stock_options.keys())
    )
    selected_stock = stock_options[selected_stock_display]
    
    # 选择策略
    strategy_map = {
        "双均线策略": DoubleMAStrategy,
        "MACD策略": MACDStrategy,
        "RSI策略": RSIStrategy
    }
    
    selected_strategy_name = st.sidebar.selectbox(
        "选择策略",
        options=list(strategy_map.keys())
    )
    
    # 策略参数配置
    st.sidebar.subheader("策略参数")
    
    if selected_strategy_name == "双均线策略":
        short_window = st.sidebar.slider("短期均线周期", 3, 20, 5)
        long_window = st.sidebar.slider("长期均线周期", 10, 60, 20)
        strategy = DoubleMAStrategy(short_window=short_window, long_window=long_window)
    
    elif selected_strategy_name == "MACD策略":
        fast_period = st.sidebar.slider("快线周期", 5, 20, 12)
        slow_period = st.sidebar.slider("慢线周期", 15, 40, 26)
        signal_period = st.sidebar.slider("信号线周期", 5, 15, 9)
        strategy = MACDStrategy(fast_period=fast_period, slow_period=slow_period, signal_period=signal_period)
    
    elif selected_strategy_name == "RSI策略":
        period = st.sidebar.slider("RSI周期", 7, 21, 14)
        oversold = st.sidebar.slider("超卖阈值", 20, 40, 30)
        overbought = st.sidebar.slider("超买阈值", 60, 80, 70)
        strategy = RSIStrategy(period=period, oversold=oversold, overbought=overbought)
    
    # 回测参数
    st.sidebar.subheader("回测参数")
    initial_capital = st.sidebar.number_input(
        "初始资金 (元)",
        min_value=10000,
        max_value=10000000,
        value=100000,
        step=10000
    )
    
    commission = st.sidebar.number_input(
        "手续费率 (%)",
        min_value=0.0,
        max_value=1.0,
        value=0.03,
        step=0.01
    ) / 100
    
    # 日期范围选择
    try:
        full_data = data_loader.load_data(selected_stock)
        min_date = full_data.index.min().date()
        max_date = full_data.index.max().date()
        
        st.sidebar.subheader("回测时间范围")
        start_date = st.sidebar.date_input(
            "开始日期",
            value=min_date,
            min_value=min_date,
            max_value=max_date
        )
        
        end_date = st.sidebar.date_input(
            "结束日期",
            value=max_date,
            min_value=min_date,
            max_value=max_date
        )
        
    except Exception as e:
        st.error(f"加载数据失败: {str(e)}")
        return
    
    # 运行回测按钮
    if st.sidebar.button("🚀 开始回测", type="primary"):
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
                
                # 保存结果到session state
                st.session_state['results'] = results
                st.session_state['metrics'] = metrics
                st.session_state['data'] = data
                st.session_state['strategy_name'] = selected_strategy_name
                
                st.success("回测完成！")
                
            except Exception as e:
                st.error(f"回测失败: {str(e)}")
                import traceback
                st.code(traceback.format_exc())
                return
    
    # 显示回测结果
    if 'results' in st.session_state:
        results = st.session_state['results']
        metrics = st.session_state['metrics']
        data = st.session_state['data']
        strategy_name = st.session_state['strategy_name']
        
        # 性能指标展示
        st.header("📊 回测结果")
        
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
                
                # 计算每笔交易的盈亏
                if 'revenue' in trades_display.columns or 'cost' in trades_display.columns:
                    st.dataframe(
                        trades_display,
                        use_container_width=True,
                        hide_index=True
                    )
                else:
                    st.dataframe(
                        trades_display,
                        use_container_width=True,
                        hide_index=True
                    )
            else:
                st.info("本次回测没有产生交易")
    
    else:
        st.info("👈 请在左侧配置回测参数，然后点击'开始回测'按钮")


if __name__ == "__main__":
    main()
