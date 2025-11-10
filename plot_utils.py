"""
绘图工具函数
"""
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots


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
                name='短期均线',
                line=dict(color='blue', width=1)
            ),
            row=1, col=1
        )
    
    if 'long_ma' in data.columns:
        fig.add_trace(
            go.Scatter(
                x=data.index,
                y=data['long_ma'],
                name='长期均线',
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
