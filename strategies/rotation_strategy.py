"""轮动策略基类"""
from abc import ABC, abstractmethod
from typing import Dict, Any
import pandas as pd


class RotationStrategy(ABC):
    """
    轮动策略基类
    所有轮动策略必须继承此类并实现相应的抽象方法
    """
    
    def __init__(self, strategy_name: str, lookback_period: int, top_n: int):
        """
        初始化轮动策略
        
        Args:
            strategy_name: 策略名称
            lookback_period: 回看周期（天）
            top_n: 持仓数量
        """
        self.strategy_name = strategy_name
        self.name = strategy_name  # 添加name属性作为别名，保持兼容性
        self.lookback_period = lookback_period
        self.top_n = top_n
        self.multi_data = None  # 将在运行时被设置为包含所有标的数据的字典
    
    @abstractmethod
    def calculate_scores(self, current_idx: int) -> Dict[str, float]:
        """
        计算每个标的的评分
        
        Args:
            current_idx: 当前时间索引
        
        Returns:
            {股票代码: 评分} 的字典
        """
        pass
    
    def set_multi_data(self, multi_data: Dict[str, pd.DataFrame]):
        """
        设置多标的数据
        
        Args:
            multi_data: {股票代码: DataFrame} 的字典
        """
        self.multi_data = multi_data
    
    def get_parameters(self) -> Dict[str, Any]:
        """
        获取策略参数
        
        Returns:
            参数字典
        """
        return {
            "strategy_name": self.strategy_name,
            "lookback_period": self.lookback_period,
            "top_n": self.top_n
        }
    
    def get_source_code(self) -> str:
        """
        获取策略源代码
        
        Returns:
            策略源代码字符串
        """
        import inspect
        return inspect.getsource(self.__class__)