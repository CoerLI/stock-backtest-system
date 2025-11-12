"""RSI策略"""
import pandas as pd
import numpy as np
import inspect
from typing import Optional, Dict
from ..base_strategy import BaseStrategy


class RSIStrategy(BaseStrategy):
    """RSI策略"""
    
    def __init__(self, period: int = 14, oversold: int = 30, overbought: int = 70):
        """
        初始化RSI策略
        
        Args:
            period: RSI计算周期
            oversold: 超卖阈值
            overbought: 超买阈值
        """
        super().__init__("RSI策略")
        self.period = period
        self.oversold = oversold
        self.overbought = overbought
    
    def generate_signals(self, data: pd.DataFrame, multi_timeframe_data: Optional[Dict[str, pd.DataFrame]] = None) -> np.ndarray:
        """
        生成交易信号
        
        策略逻辑:
        - 当RSI从下方突破超卖线时买入
        - 当RSI从上方跌破超买线时卖出
        """
        # 计算RSI
        close = data['close']
        delta = close.diff()
        
        gain = (delta.where(delta > 0, 0)).rolling(window=self.period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=self.period).mean()
        
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        
        # 初始化信号数组
        signals = np.zeros(len(data))
        
        # 生成交易信号
        for i in range(1, len(data)):
            # RSI从下方突破超卖线
            if rsi.iloc[i] > self.oversold and rsi.iloc[i-1] <= self.oversold:
                signals[i] = 1
            # RSI从上方跌破超买线
            elif rsi.iloc[i] < self.overbought and rsi.iloc[i-1] >= self.overbought:
                signals[i] = -1
        
        # 保存RSI数据用于可视化
        data['rsi'] = rsi
        data['signal'] = signals
        
        return signals
    
    def get_parameters(self):
        """获取策略参数"""
        return {
            'RSI周期': self.period,
            '超卖阈值': self.oversold,
            '超买阈值': self.overbought
        }
    
    def get_source_code(self) -> str:
        """获取策略源代码"""
        return inspect.getsource(self.__class__)
