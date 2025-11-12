"""MACD策略"""
import pandas as pd
import numpy as np
import inspect
from typing import Optional, Dict
from ..base_strategy import BaseStrategy


class MACDStrategy(BaseStrategy):
    """MACD策略"""
    
    def __init__(self, fast_period: int = 12, slow_period: int = 26, signal_period: int = 9):
        """
        初始化MACD策略
        
        Args:
            fast_period: 快线周期
            slow_period: 慢线周期
            signal_period: 信号线周期
        """
        super().__init__("MACD策略")
        self.fast_period = fast_period
        self.slow_period = slow_period
        self.signal_period = signal_period
    
    def generate_signals(self, data: pd.DataFrame, multi_timeframe_data: Optional[Dict[str, pd.DataFrame]] = None) -> np.ndarray:
        """
        生成交易信号
        
        策略逻辑:
        - 当MACD线上穿信号线时买入
        - 当MACD线下穿信号线时卖出
        """
        # 计算MACD
        close = data['close']
        ema_fast = close.ewm(span=self.fast_period, adjust=False).mean()
        ema_slow = close.ewm(span=self.slow_period, adjust=False).mean()
        
        macd = ema_fast - ema_slow
        signal_line = macd.ewm(span=self.signal_period, adjust=False).mean()
        histogram = macd - signal_line
        
        # 初始化信号数组
        signals = np.zeros(len(data))
        
        # 生成交易信号
        for i in range(1, len(data)):
            # MACD上穿信号线
            if macd.iloc[i] > signal_line.iloc[i] and macd.iloc[i-1] <= signal_line.iloc[i-1]:
                signals[i] = 1
            # MACD下穿信号线
            elif macd.iloc[i] < signal_line.iloc[i] and macd.iloc[i-1] >= signal_line.iloc[i-1]:
                signals[i] = -1
        
        # 保存MACD数据用于可视化
        data['macd'] = macd
        data['signal_line'] = signal_line
        data['histogram'] = histogram
        data['signal'] = signals
        
        return signals
    
    def get_parameters(self):
        """获取策略参数"""
        return {
            '快线周期': self.fast_period,
            '慢线周期': self.slow_period,
            '信号线周期': self.signal_period
        }
    
    def get_source_code(self) -> str:
        """获取策略源代码"""
        return inspect.getsource(self.__class__)
