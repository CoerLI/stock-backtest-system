"""
股票量化回测引擎
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Optional
from datetime import datetime


class BacktestEngine:
    """回测引擎"""
    
    def __init__(self, data: pd.DataFrame, initial_capital: float = 100000.0, 
                 commission: float = 0.0003, multi_timeframe_data: Optional[Dict] = None):
        """
        初始化回测引擎
        
        Args:
            data: 包含OHLCV数据的DataFrame
            initial_capital: 初始资金
            commission: 手续费率
            multi_timeframe_data: 多周期数据字典 {timeframe: DataFrame}
        """
        self.data = data.copy()
        self.initial_capital = initial_capital
        self.commission = commission
        self.multi_timeframe_data = multi_timeframe_data or {}
        self.current_capital = initial_capital
        self.positions = 0  # 当前持仓数量
        self.trades = []  # 交易记录
        self.equity_curve = []  # 资金曲线
        
    def run(self, strategy):
        """
        运行回测
        
        Args:
            strategy: 策略对象，需要实现generate_signals方法
        """
        # 生成交易信号，传递多周期数据
        signals = strategy.generate_signals(self.data, self.multi_timeframe_data)
        
        # 重置状态
        self.current_capital = self.initial_capital
        self.positions = 0
        self.trades = []
        self.equity_curve = []
        
        # 遍历每一天的数据
        for i in range(len(self.data)):
            current_price = self.data.iloc[i]['close']
            current_date = self.data.index[i]
            
            # 计算当前总资产
            total_value = self.current_capital + self.positions * current_price
            self.equity_curve.append({
                'date': current_date,
                'equity': total_value,
                'cash': self.current_capital,
                'position_value': self.positions * current_price
            })
            
            # 处理交易信号
            if i < len(signals):
                signal = signals[i]
                
                # 买入信号
                if signal == 1 and self.positions == 0:
                    # 计算可买入数量（使用90%的资金）
                    available_capital = self.current_capital * 0.9
                    shares = int(available_capital / (current_price * (1 + self.commission)))
                    
                    if shares > 0:
                        cost = shares * current_price * (1 + self.commission)
                        self.current_capital -= cost
                        self.positions = shares
                        
                        self.trades.append({
                            'date': current_date,
                            'type': 'buy',
                            'price': current_price,
                            'shares': shares,
                            'cost': cost
                        })
                
                # 卖出信号
                elif signal == -1 and self.positions > 0:
                    revenue = self.positions * current_price * (1 - self.commission)
                    self.current_capital += revenue
                    
                    self.trades.append({
                        'date': current_date,
                        'type': 'sell',
                        'price': current_price,
                        'shares': self.positions,
                        'revenue': revenue
                    })
                    
                    self.positions = 0
        
        # 如果最后还有持仓，按最后价格平仓
        if self.positions > 0:
            final_price = self.data.iloc[-1]['close']
            final_date = self.data.index[-1]
            revenue = self.positions * final_price * (1 - self.commission)
            self.current_capital += revenue
            
            self.trades.append({
                'date': final_date,
                'type': 'sell',
                'price': final_price,
                'shares': self.positions,
                'revenue': revenue
            })
            
            self.positions = 0
        
        # 更新最后的资金曲线
        final_equity = self.current_capital
        if self.equity_curve:
            self.equity_curve[-1]['equity'] = final_equity
            self.equity_curve[-1]['cash'] = self.current_capital
            self.equity_curve[-1]['position_value'] = 0
        
        return self.get_results()
    
    def get_results(self) -> Dict:
        """获取回测结果"""
        equity_df = pd.DataFrame(self.equity_curve)
        trades_df = pd.DataFrame(self.trades)
        
        results = {
            'equity_curve': equity_df,
            'trades': trades_df,
            'final_capital': self.current_capital,
            'initial_capital': self.initial_capital,
            'total_return': (self.current_capital - self.initial_capital) / self.initial_capital,
        }
        
        return results


class PerformanceMetrics:
    """性能评估指标"""
    
    @staticmethod
    def calculate_metrics(equity_curve: pd.DataFrame, initial_capital: float, trades: pd.DataFrame) -> Dict:
        """
        计算各项性能指标
        
        Args:
            equity_curve: 资金曲线DataFrame
            initial_capital: 初始资金
            trades: 交易记录DataFrame
            
        Returns:
            包含各项指标的字典
        """
        if equity_curve.empty:
            return {}
        
        equity = equity_curve['equity'].values
        dates = equity_curve['date'].values
        
        # 总收益率
        total_return = (equity[-1] - initial_capital) / initial_capital
        
        # 年化收益率
        days = (pd.to_datetime(dates[-1]) - pd.to_datetime(dates[0])).days
        years = days / 365.25
        annual_return = (1 + total_return) ** (1 / years) - 1 if years > 0 else 0
        
        # 计算日收益率
        daily_returns = pd.Series(equity).pct_change().dropna()
        
        # 夏普比率 (假设无风险利率为3%)
        risk_free_rate = 0.03
        excess_returns = daily_returns - risk_free_rate / 252
        sharpe_ratio = np.sqrt(252) * excess_returns.mean() / daily_returns.std() if daily_returns.std() != 0 else 0
        
        # 最大回撤
        cumulative = pd.Series(equity)
        running_max = cumulative.expanding().max()
        drawdown = (cumulative - running_max) / running_max
        max_drawdown = drawdown.min()
        
        # 胜率
        if not trades.empty and len(trades) >= 2:
            buy_trades = trades[trades['type'] == 'buy'].reset_index(drop=True)
            sell_trades = trades[trades['type'] == 'sell'].reset_index(drop=True)
            
            winning_trades = 0
            total_trades = min(len(buy_trades), len(sell_trades))
            
            for i in range(total_trades):
                if sell_trades.iloc[i]['price'] > buy_trades.iloc[i]['price']:
                    winning_trades += 1
            
            win_rate = winning_trades / total_trades if total_trades > 0 else 0
        else:
            win_rate = 0
            total_trades = 0
        
        # Calmar比率
        calmar_ratio = annual_return / abs(max_drawdown) if max_drawdown != 0 else 0
        
        # 波动率
        volatility = daily_returns.std() * np.sqrt(252)
        
        metrics = {
            '总收益率': f"{total_return * 100:.2f}%",
            '年化收益率': f"{annual_return * 100:.2f}%",
            '夏普比率': f"{sharpe_ratio:.2f}",
            '最大回撤': f"{max_drawdown * 100:.2f}%",
            '胜率': f"{win_rate * 100:.2f}%",
            'Calmar比率': f"{calmar_ratio:.2f}",
            '年化波动率': f"{volatility * 100:.2f}%",
            '交易次数': total_trades,
            '回测天数': days,
        }
        
        return metrics


class RotationBacktestEngine:
    """轮动策略回测引擎"""
    
    def __init__(self, multi_data: dict, initial_capital: float = 100000.0, commission: float = 0.0003):
        """
        初始化轮动回测引擎
        
        Args:
            multi_data: {stock_code: DataFrame} 多个标的数据
            initial_capital: 初始资金
            commission: 手续费率
        """
        self.multi_data = multi_data
        self.initial_capital = initial_capital
        self.commission = commission
        self.current_capital = initial_capital
        self.positions = {}  # {stock_code: shares}
        self.trades = []  # 交易记录
        self.equity_curve = []  # 资金曲线
        
        # 确保所有数据的日期范围一致
        self.dates = None
        self._align_dates()
    
    def _align_dates(self):
        """对齐所有标的的日期"""
        # 获取所有日期的交集
        all_dates = None
        for stock_code, data in self.multi_data.items():
            if all_dates is None:
                all_dates = set(data.index)
            else:
                all_dates = all_dates.intersection(set(data.index))
        
        self.dates = sorted(list(all_dates))
        
        # 过滤数据，只保留共同日期
        for stock_code in self.multi_data.keys():
            self.multi_data[stock_code] = self.multi_data[stock_code].loc[self.dates]
    
    def run(self, strategy):
        """
        运行轮动策略回测
        
        Args:
            strategy: 轮动策略对象
        """
        from strategies import RotationStrategy
        
        if not isinstance(strategy, RotationStrategy):
            raise ValueError("必须使用RotationStrategy类型的策略")
        
        # 设置多标的数据
        strategy.set_multi_data(self.multi_data)
        
        # 重置状态
        self.current_capital = self.initial_capital
        self.positions = {}
        self.trades = []
        self.equity_curve = []
        
        # 遍历每一天
        for i, current_date in enumerate(self.dates):
            # 计算当前持仓价值
            position_value = 0
            for stock_code, shares in self.positions.items():
                current_price = self.multi_data[stock_code].loc[current_date, 'close']
                position_value += shares * current_price
            
            # 记录资金曲线
            total_value = self.current_capital + position_value
            self.equity_curve.append({
                'date': current_date,
                'equity': total_value,
                'cash': self.current_capital,
                'position_value': position_value
            })
            
            # 每天重新评估（按日调仓）
            scores = strategy.calculate_scores(i)
            
            # 按评分排序，选择top_n
            sorted_stocks = sorted(scores.items(), key=lambda x: x[1], reverse=True)
            target_stocks = [stock for stock, score in sorted_stocks[:strategy.top_n]]
            
            # 卖出不在目标列表中的持仓
            stocks_to_sell = [stock for stock in self.positions.keys() if stock not in target_stocks]
            for stock_code in stocks_to_sell:
                if self.positions[stock_code] > 0:
                    current_price = self.multi_data[stock_code].loc[current_date, 'close']
                    shares = self.positions[stock_code]
                    revenue = shares * current_price * (1 - self.commission)
                    self.current_capital += revenue
                    
                    self.trades.append({
                        'date': current_date,
                        'stock': stock_code,
                        'type': 'sell',
                        'price': current_price,
                        'shares': shares,
                        'revenue': revenue
                    })
                    
                    del self.positions[stock_code]
            
            # 买入目标标的（等权重分配）
            if len(target_stocks) > 0:
                capital_per_stock = (self.current_capital * 0.95) / len(target_stocks)
                
                for stock_code in target_stocks:
                    current_price = self.multi_data[stock_code].loc[current_date, 'close']
                    
                    # 如果已持有，跳过
                    if stock_code in self.positions:
                        continue
                    
                    # 计算可买入数量
                    shares = int(capital_per_stock / (current_price * (1 + self.commission)))
                    
                    if shares > 0:
                        cost = shares * current_price * (1 + self.commission)
                        if cost <= self.current_capital:
                            self.current_capital -= cost
                            self.positions[stock_code] = shares
                            
                            self.trades.append({
                                'date': current_date,
                                'stock': stock_code,
                                'type': 'buy',
                                'price': current_price,
                                'shares': shares,
                                'cost': cost
                            })
        
        # 最后平仓
        if self.dates:
            final_date = self.dates[-1]
            for stock_code, shares in list(self.positions.items()):
                if shares > 0:
                    final_price = self.multi_data[stock_code].loc[final_date, 'close']
                    revenue = shares * final_price * (1 - self.commission)
                    self.current_capital += revenue
                    
                    self.trades.append({
                        'date': final_date,
                        'stock': stock_code,
                        'type': 'sell',
                        'price': final_price,
                        'shares': shares,
                        'revenue': revenue
                    })
            
            self.positions = {}
        
        return self.get_results()
    
    def get_results(self) -> Dict:
        """获取回测结果"""
        equity_df = pd.DataFrame(self.equity_curve)
        trades_df = pd.DataFrame(self.trades)
        
        results = {
            'equity_curve': equity_df,
            'trades': trades_df,
            'final_capital': self.current_capital,
            'initial_capital': self.initial_capital,
            'total_return': (self.current_capital - self.initial_capital) / self.initial_capital,
        }
        
        return results
