"""双均线策略"""
import pandas as pd
import numpy as np
import inspect
from typing import Optional, Dict
from ..base_strategy import BaseStrategy


class DoubleMAStrategy(BaseStrategy):
    """双均线策略"""
    
    def __init__(self, short_window: int = 5, long_window: int = 20):
        """
        初始化双均线策略
        
        Args:
            short_window: 短期均线周期
            long_window: 长期均线周期
        """
        super().__init__("双均线策略")
        self.short_window = short_window
        self.long_window = long_window
    
    def generate_signals(self, data: pd.DataFrame, multi_timeframe_data: Optional[Dict[str, pd.DataFrame]] = None) -> np.ndarray:
        """
        生成交易信号
        
        策略逻辑:
        - 当短期均线上穿长期均线时买入(金叉)
        - 当短期均线下穿长期均线时卖出(死叉)
        
        Args:
            data: 主周期数据
            multi_timeframe_data: 多周期数据（本策略不使用）
        """
        # 计算短期和长期均线
        short_ma = data['close'].rolling(window=self.short_window).mean()
        long_ma = data['close'].rolling(window=self.long_window).mean()
        
        # 初始化信号数组
        signals = np.zeros(len(data))
        
        # 生成交易信号
        for i in range(1, len(data)):
            # 金叉: 短期均线上穿长期均线
            if short_ma.iloc[i] > long_ma.iloc[i] and short_ma.iloc[i-1] <= long_ma.iloc[i-1]:
                signals[i] = 1
            # 死叉: 短期均线下穿长期均线
            elif short_ma.iloc[i] < long_ma.iloc[i] and short_ma.iloc[i-1] >= long_ma.iloc[i-1]:
                signals[i] = -1
        
        # 将均线数据添加到data中，用于后续可视化
        data['short_ma'] = short_ma
        data['long_ma'] = long_ma
        data['signal'] = signals
        
        return signals
    
    def get_parameters(self):
        """获取策略参数"""
        return {
            '短期均线': self.short_window,
            '长期均线': self.long_window
        }
    
    def get_source_code(self) -> str:
        """获取策略源代码"""
        return inspect.getsource(self.__class__)
