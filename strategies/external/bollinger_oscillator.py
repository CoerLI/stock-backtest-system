"""
布林带+震荡指标多周期策略
基于TradingView Pine Script: 布林带+单针下20

策略逻辑:
1. 使用日线布林带判断趋势方向
2. 使用1小时震荡指标寻找入场时机
3. 严格规避未来函数
"""
import numpy as np
import pandas as pd
from typing import Dict, Any, Optional
from strategies.base_strategy import BaseStrategy
from multi_timeframe_utils import MultiTimeframeAligner, IndicatorCalculator
import inspect


class BollingerOscillatorStrategy(BaseStrategy):
    """布林带+震荡指标多周期策略"""
    
    def __init__(self, 
                 bb_period: int = 20,
                 bb_std: float = 2.0,
                 osc_n1: int = 14,
                 osc_n2: int = 28,
                 slope_period: int = 5,
                 osc_threshold: int = 20):
        """
        初始化策略
        
        Args:
            bb_period: 布林带周期(日线)
            bb_std: 布林带标准差倍数
            osc_n1: 震荡指标短期周期(小时)
            osc_n2: 震荡指标长期周期(小时)
            slope_period: 中轨斜率判断周期
            osc_threshold: 震荡指标阈值
        """
        super().__init__("布林带+震荡指标")
        self.bb_period = bb_period
        self.bb_std = bb_std
        self.osc_n1 = osc_n1
        self.osc_n2 = osc_n2
        self.slope_period = slope_period
        self.osc_threshold = osc_threshold
    
    def generate_signals(self, data: pd.DataFrame, 
                        multi_timeframe_data: Optional[Dict[str, pd.DataFrame]] = None) -> np.ndarray:
        """
        生成交易信号
        
        要求:
        - data: 主周期数据(60分钟)
        - multi_timeframe_data: 必须包含 'day' 键的日线数据
        """
        signals = np.zeros(len(data))
        
        # 检查是否提供了日线数据
        if not multi_timeframe_data or 'day' not in multi_timeframe_data:
            # 如果没有多周期数据，降级为单周期策略
            return self._single_timeframe_fallback(data)
        
        daily_data = multi_timeframe_data['day']
        
        # === 1. 在日线上计算布林带 ===
        bb = IndicatorCalculator.bollinger_bands(daily_data, self.bb_period, self.bb_std)
        daily_middle = bb['middle']
        daily_lower = bb['lower']
        
        # 计算日线布林带趋势（中轨斜率）
        middle_slope = IndicatorCalculator.slope(daily_middle, self.slope_period)
        daily_trend_up = middle_slope > 0  # True表示向上
        
        # === 2. 在小时线上计算震荡指标 ===
        osc_short = IndicatorCalculator.custom_oscillator(data, self.osc_n1)
        
        # === 3. 逐Bar生成信号，严格规避未来函数 ===
        for i in range(len(data)):
            current_time = data.index[i]
            
            # 获取当前时间对应的日线数据（只使用已完成的日线）
            valid_daily = daily_data[daily_data.index <= current_time]
            
            if len(valid_daily) < self.bb_period + self.slope_period:
                signals[i] = 0
                continue
            
            # 获取最近一根日线的趋势状态
            latest_daily_idx = len(valid_daily) - 1
            is_uptrend = daily_trend_up.iloc[latest_daily_idx]
            latest_daily_lower = daily_lower.iloc[latest_daily_idx]
            
            # 当前小时线的收盘价
            current_close = data.iloc[i]['close']
            current_osc = osc_short.iloc[i]
            
            # 买入条件：日线向上 且 震荡指标从下方上穿阈值
            if i > 0:
                prev_osc = osc_short.iloc[i-1]
                osc_cross_up = prev_osc <= self.osc_threshold and current_osc > self.osc_threshold
                
                if is_uptrend and osc_cross_up:
                    signals[i] = 1
            
            # 卖出条件1：日线转为向下
            if not is_uptrend and i > 0 and signals[i-1] != -1:
                # 检查是否持仓（通过之前的信号判断）
                if np.any(signals[:i] == 1):
                    signals[i] = -1
            
            # 卖出条件2：跌破日线布林带下轨
            if current_close < latest_daily_lower and i > 0:
                if np.any(signals[:i] == 1):
                    signals[i] = -1
        
        # 转换为持续持仓信号
        return self._convert_to_position_signals(signals)
    
    def _single_timeframe_fallback(self, data: pd.DataFrame) -> np.ndarray:
        """单周期降级策略（当没有多周期数据时）"""
        signals = np.zeros(len(data))
        
        # 使用当前周期计算布林带和震荡指标
        bb = IndicatorCalculator.bollinger_bands(data, self.bb_period, self.bb_std)
        middle = bb['middle']
        lower = bb['lower']
        
        middle_slope = IndicatorCalculator.slope(middle, self.slope_period)
        osc = IndicatorCalculator.custom_oscillator(data, self.osc_n1)
        
        for i in range(1, len(data)):
            if pd.isna(middle.iloc[i]) or pd.isna(osc.iloc[i]):
                continue
            
            is_uptrend = middle_slope.iloc[i] > 0
            osc_cross_up = osc.iloc[i-1] <= self.osc_threshold and osc.iloc[i] > self.osc_threshold
            
            if is_uptrend and osc_cross_up:
                signals[i] = 1
            elif not is_uptrend or data.iloc[i]['close'] < lower.iloc[i]:
                if np.any(signals[:i] == 1):
                    signals[i] = -1
        
        return self._convert_to_position_signals(signals)
    
    def _convert_to_position_signals(self, signals: np.ndarray) -> np.ndarray:
        """
        将买卖信号转换为持仓信号
        
        Args:
            signals: 原始信号(1=买入, -1=卖出, 0=无操作)
            
        Returns:
            持仓信号(1=持有多头, 0=空仓)
        """
        position = np.zeros(len(signals))
        current_position = 0
        
        for i in range(len(signals)):
            if signals[i] == 1:  # 买入信号
                current_position = 1
            elif signals[i] == -1:  # 卖出信号
                current_position = 0
            
            position[i] = current_position
        
        # 转换回买卖信号格式：进场时=1，出场时=-1
        result = np.zeros(len(signals))
        for i in range(1, len(position)):
            if position[i] == 1 and position[i-1] == 0:
                result[i] = 1
            elif position[i] == 0 and position[i-1] == 1:
                result[i] = -1
        
        return result
    
    def get_parameters(self) -> Dict[str, Any]:
        """获取策略参数"""
        return {
            'bb_period': self.bb_period,
            'bb_std': self.bb_std,
            'osc_n1': self.osc_n1,
            'osc_n2': self.osc_n2,
            'slope_period': self.slope_period,
            'osc_threshold': self.osc_threshold
        }
    
    def get_source_code(self) -> str:
        """获取策略源代码"""
        return inspect.getsource(self.__class__)
