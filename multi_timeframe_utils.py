"""
多周期数据处理工具
用于处理多时间周期数据对齐和未来函数规避
"""
import pandas as pd
import numpy as np
from typing import Dict, Any


class MultiTimeframeAligner:
    """
    多周期数据对齐器
    核心功能：将高周期数据映射到低周期，同时严格规避未来函数
    """
    
    @staticmethod
    def align_higher_to_lower(lower_tf_data: pd.DataFrame, 
                              higher_tf_data: pd.DataFrame,
                              method: str = 'ffill') -> pd.DataFrame:
        """
        将高周期数据对齐到低周期数据
        
        原理：
        - 日线数据映射到60分钟：每根日线K线对应当天的所有60分钟K线
        - 使用前向填充(ffill)确保不使用未来数据
        
        Args:
            lower_tf_data: 低周期数据(如60分钟)
            higher_tf_data: 高周期数据(如日线)
            method: 对齐方法，'ffill'=前向填充
            
        Returns:
            对齐后的高周期数据(索引与低周期一致)
        """
        # 创建副本避免修改原数据
        aligned_data = higher_tf_data.copy()
        
        # 使用reindex对齐索引，forward fill填充
        # 这确保了每个低周期时刻使用的是最近一个已完成的高周期数据
        aligned_data = aligned_data.reindex(
            lower_tf_data.index,
            method=method if method == 'ffill' else None
        )
        
        return aligned_data
    
    @staticmethod
    def get_aligned_value_at_bar(lower_tf_index: int,
                                  lower_tf_data: pd.DataFrame,
                                  higher_tf_data: pd.DataFrame,
                                  column: str) -> Any:
        """
        获取指定低周期Bar对应的高周期数据值
        
        严格规避未来函数：
        - 只使用当前时间点之前已完成的高周期K线数据
        
        Args:
            lower_tf_index: 低周期数据的索引位置
            lower_tf_data: 低周期数据
            higher_tf_data: 高周期数据
            column: 要获取的列名
            
        Returns:
            对齐后的值
        """
        current_time = lower_tf_data.index[lower_tf_index]
        
        # 找到当前时间之前最近的高周期数据
        valid_higher_data = higher_tf_data[higher_tf_data.index <= current_time]
        
        if len(valid_higher_data) == 0:
            return np.nan
        
        # 返回最近一根高周期K线的数据
        return valid_higher_data.iloc[-1][column]
    
    @staticmethod
    def calculate_indicator_on_higher_tf(higher_tf_data: pd.DataFrame,
                                         indicator_func,
                                         **kwargs) -> pd.Series:
        """
        在高周期上计算指标，然后对齐到低周期
        
        Args:
            higher_tf_data: 高周期数据
            indicator_func: 指标计算函数
            **kwargs: 传递给指标函数的参数
            
        Returns:
            计算好的指标序列
        """
        return indicator_func(higher_tf_data, **kwargs)


class SignalGenerator:
    """
    多周期信号生成器基类
    提供逐Bar遍历的信号生成框架，严格规避未来函数
    """
    
    @staticmethod
    def generate_signals_bar_by_bar(data: pd.DataFrame,
                                     signal_func,
                                     multi_tf_data: Dict[str, pd.DataFrame] = None,
                                     **kwargs) -> np.ndarray:
        """
        逐Bar生成信号
        
        这是规避未来函数的关键方法：
        - 遍历每一根K线
        - 每次只使用当前K线及之前的数据
        - 不使用未来数据
        
        Args:
            data: 主周期数据
            signal_func: 信号生成函数，接收(i, data, multi_tf_data, **kwargs)
            multi_tf_data: 多周期数据字典
            **kwargs: 其他参数
            
        Returns:
            信号数组
        """
        signals = np.zeros(len(data))
        
        for i in range(len(data)):
            # 只传递到当前位置的数据切片
            current_data = data.iloc[:i+1]
            
            # 如果有多周期数据，也要对齐切片
            current_multi_tf = {}
            if multi_tf_data:
                current_time = data.index[i]
                for tf_name, tf_data in multi_tf_data.items():
                    # 只使用当前时间之前的数据
                    current_multi_tf[tf_name] = tf_data[tf_data.index <= current_time]
            
            # 生成当前Bar的信号
            signals[i] = signal_func(i, current_data, current_multi_tf, **kwargs)
        
        return signals


class IndicatorCalculator:
    """常用技术指标计算工具"""
    
    @staticmethod
    def bollinger_bands(data: pd.DataFrame, period: int = 20, std_mult: float = 2.0) -> Dict[str, pd.Series]:
        """
        计算布林带
        
        Args:
            data: 包含close列的DataFrame
            period: 周期
            std_mult: 标准差倍数
            
        Returns:
            {'upper': 上轨, 'middle': 中轨, 'lower': 下轨}
        """
        close = data['close']
        middle = close.rolling(window=period).mean()
        std = close.rolling(window=period).std()
        upper = middle + std_mult * std
        lower = middle - std_mult * std
        
        return {
            'upper': upper,
            'middle': middle,
            'lower': lower
        }
    
    @staticmethod
    def custom_oscillator(data: pd.DataFrame, n: int = 14) -> pd.Series:
        """
        自定义震荡指标: 100 * (C - LLV(L, N)) / (HHV(C, N) - LLV(L, N))
        
        Args:
            data: 包含close和low的DataFrame
            n: 周期
            
        Returns:
            震荡指标值
        """
        close = data['close']
        low = data['low']
        
        llv_low = low.rolling(window=n).min()
        hhv_close = close.rolling(window=n).max()
        
        range_val = hhv_close - llv_low
        oscillator = np.where(
            range_val != 0,
            100 * (close - llv_low) / range_val,
            0
        )
        
        return pd.Series(oscillator, index=data.index)
    
    @staticmethod
    def slope(series: pd.Series, period: int = 5) -> pd.Series:
        """
        计算序列的斜率（当前值与N周期前的差值）
        
        Args:
            series: 要计算斜率的序列
            period: 周期
            
        Returns:
            斜率序列（正数=向上，负数=向下）
        """
        return series - series.shift(period)
