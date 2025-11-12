"""单标的策略基类"""
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
import numpy as np
import pandas as pd


class BaseStrategy(ABC):
    """
    单标的策略基类
    所有单标的策略必须继承此类并实现相应的抽象方法
    """
    
    def __init__(self, strategy_name: str):
        """
        初始化策略
        
        Args:
            strategy_name: 策略名称
        """
        self.strategy_name = strategy_name
        self.name = strategy_name  # 添加name属性作为别名，保持兼容性
        self.multi_timeframe_data = {}  # 存储多周期数据
    
    @abstractmethod
    def generate_signals(self, data, multi_timeframe_data: Optional[Dict[str, pd.DataFrame]] = None) -> np.ndarray:
        """
        生成交易信号
        
        Args:
            data: 包含OHLCV数据的DataFrame，必须包含以下列：
                - date: 日期（索引）
                - open: 开盘价
                - high: 最高价
                - low: 最低价
                - close: 收盘价
                - volume: 成交量
            multi_timeframe_data: 多周期数据字典 {timeframe: DataFrame}
                用于多周期策略，如 {'day': df_day, 'min60': df_60min}
        
        Returns:
            信号数组：1=买入, -1=卖出, 0=持有
        """
        pass
    
    def set_multi_timeframe_data(self, data_dict: Dict[str, pd.DataFrame]):
        """
        设置多周期数据
        
        Args:
            data_dict: {timeframe: DataFrame} 字典
        """
        self.multi_timeframe_data = data_dict
    
    @abstractmethod
    def get_parameters(self) -> Dict[str, Any]:
        """
        获取策略参数
        
        Returns:
            参数字典
        """
        pass
    
    @abstractmethod
    def get_source_code(self) -> str:
        """
        获取策略源代码
        
        Returns:
            策略源代码字符串
        """
        pass