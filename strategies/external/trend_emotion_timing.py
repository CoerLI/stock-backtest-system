"""趋势-情绪-时机交易策略"""
from ..base_strategy import BaseStrategy
import numpy as np
import pandas as pd
from typing import Optional, Dict
from sklearn.linear_model import LinearRegression
import inspect


class TrendEmotionTimingStrategy(BaseStrategy):
    """
    趋势-情绪-时机交易策略
    基于趋势评分、情绪指数和时机指标生成交易信号
    """
    
    def __init__(self, trend_threshold: float = 0.33, timing_threshold: float = 1.0):
        """
        初始化趋势-情绪-时机交易策略
        
        Args:
            trend_threshold: 趋势评分阈值（默认0.33，范围0.2-0.5）
            timing_threshold: 时机指标阈值（默认1.0，范围0.5-2.0）
        """
        super().__init__("趋势-情绪-时机策略")
        
        # 趋势评分参数
        self.price_change_periods = [24, 32, 48, 64, 96, 128, 192, 256, 384, 512]
        self.sma_periods = [24, 32, 48, 64, 96, 128, 192, 256, 384, 512]
        self.ma_cross_pairs = [(20, 400), (50, 400), (100, 400), (200, 400),
                               (20, 200), (50, 200), (100, 200),
                               (20, 100), (50, 100), (20, 50)]
        # 转换月数为交易日（假设每月21个交易日）
        self.lr_periods = [3*21, 4*21, 5*21, 6*21, 7*21, 8*21, 9*21, 12*21, 15*21, 18*21]
        
        # 情绪指数参数
        self.rsi_periods = [5, 8, 11, 14, 17, 20]
        self.candle_range_periods = [3, 6, 9, 12, 15, 18]
        
        # 核心阈值
        self.trend_threshold = trend_threshold
        self.timing_threshold = timing_threshold
    
    def calculate_price_change_indicators(self, df):
        """计算价格变化率指标"""
        indicators = []
        for period in self.price_change_periods:
            if len(df) > period:
                # 计算N日前的价格
                df[f'price_change_{period}'] = np.where(
                    df['close'] > df['close'].shift(period),
                    1.0,
                    np.where(df['close'] < df['close'].shift(period), -1.0, 0.0)
                )
                indicators.append(f'price_change_{period}')
        return df, indicators
    
    def calculate_sma_indicators(self, df):
        """计算简单移动平均指标"""
        indicators = []
        for period in self.sma_periods:
            if len(df) > period:
                df[f'sma_{period}'] = df['close'].rolling(window=period).mean()
                df[f'sma_indicator_{period}'] = np.where(
                    df['close'] > df[f'sma_{period}'],
                    1.0,
                    np.where(df['close'] < df[f'sma_{period}'], -1.0, 0.0)
                )
                indicators.append(f'sma_indicator_{period}')
        return df, indicators
    
    def calculate_ma_cross_indicators(self, df):
        """计算均线交叉系统指标"""
        indicators = []
        for short, long in self.ma_cross_pairs:
            if len(df) > long:
                df[f'sma_short_{short}'] = df['close'].rolling(window=short).mean()
                df[f'sma_long_{long}'] = df['close'].rolling(window=long).mean()
                df[f'ma_cross_{short}_{long}'] = np.where(
                    df[f'sma_short_{short}'] > df[f'sma_long_{long}'],
                    1.0,
                    np.where(df[f'sma_short_{short}'] < df[f'sma_long_{long}'], -1.0, 0.0)
                )
                indicators.append(f'ma_cross_{short}_{long}')
        return df, indicators
    
    def calculate_linear_regression_indicators(self, df):
        """计算线性回归趋势指标"""
        indicators = []
        for period in self.lr_periods:
            if len(df) > period:
                lr_indicator = []
                for i in range(len(df)):
                    if i >= period:
                        # 准备数据
                        x = np.arange(period).reshape(-1, 1)
                        y = df['close'].iloc[i-period:i].values
                        
                        # 线性回归
                        model = LinearRegression().fit(x, y)
                        slope = model.coef_[0]
                        
                        # 计算标准误差
                        y_pred = model.predict(x)
                        mse = np.mean((y - y_pred) ** 2)
                        se = np.sqrt(mse / (period - 2))
                        
                        # 判断信号
                        if slope > se:
                            lr_indicator.append(1.0)
                        elif slope < -se:
                            lr_indicator.append(-1.0)
                        else:
                            lr_indicator.append(0.0)
                    else:
                        lr_indicator.append(0.0)
                
                df[f'lr_indicator_{period}'] = lr_indicator
                indicators.append(f'lr_indicator_{period}')
        return df, indicators
    
    def calculate_trend_score(self, df, indicator_columns):
        """计算趋势评分"""
        # 过滤掉空值列
        valid_columns = [col for col in indicator_columns if col in df.columns]
        if valid_columns:
            df['trend_score'] = df[valid_columns].mean(axis=1)
        return df
    
    def calculate_rsi(self, df, period):
        """计算RSI指标"""
        delta = df['close'].diff()
        gain = delta.where(delta > 0, 0)
        loss = -delta.where(delta < 0, 0)
        
        avg_gain = gain.rolling(window=period).mean()
        avg_loss = loss.rolling(window=period).mean()
        
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        return rsi
    
    def calculate_rsi_indicators(self, df):
        """计算RSI重缩放指标"""
        indicators = []
        for period in self.rsi_periods:
            if len(df) > period:
                rsi = self.calculate_rsi(df, period)
                df[f'rsi_{period}'] = rsi
                df[f'rsi_rescaled_{period}'] = 2.0 * (rsi / 100) - 1.0
                indicators.append(f'rsi_rescaled_{period}')
        return df, indicators
    
    def calculate_candle_range_indicators(self, df):
        """计算蜡烛范围指标"""
        indicators = []
        for period in self.candle_range_periods:
            if len(df) > period:
                df[f'high_{period}'] = df['high'].rolling(window=period).max()
                df[f'low_{period}'] = df['low'].rolling(window=period).min()
                df[f'candle_range_{period}'] = 2.0 * (df['close'] - df[f'low_{period}']) / \
                                             (df[f'high_{period}'] - df[f'low_{period}']) - 1.0
                indicators.append(f'candle_range_{period}')
        return df, indicators
    
    def calculate_emotion_index(self, df, indicator_columns):
        """计算情绪指数"""
        # 过滤掉空值列
        valid_columns = [col for col in indicator_columns if col in df.columns]
        if valid_columns:
            df['emotion_index'] = df[valid_columns].mean(axis=1)
        return df
    
    def calculate_anchored_trend_score(self, df):
        """计算锚定趋势评分"""
        # 初始化锚定趋势评分
        df['anchored_trend_score'] = 0.0
        
        # 检测情绪指数符号变化
        df['emotion_sign'] = np.sign(df['emotion_index'])
        df['emotion_sign_change'] = df['emotion_sign'] != df['emotion_sign'].shift(1)
        
        # 应用锚定机制
        anchor_value = 0.0
        for i in range(len(df)):
            if df['emotion_sign_change'].iloc[i] or i == 0:
                # 情绪指数符号变化时，更新锚定值
                anchor_value = df['trend_score'].iloc[i] if not pd.isna(df['trend_score'].iloc[i]) else 0.0
            
            df.loc[df.index[i], 'anchored_trend_score'] = anchor_value
        
        return df
    
    def calculate_timing_indicator(self, df):
        """计算时机指标"""
        df['timing_indicator'] = df['anchored_trend_score'] - df['emotion_index']
        return df
    
    def generate_signals(self, data: pd.DataFrame, multi_timeframe_data: Optional[Dict[str, pd.DataFrame]] = None) -> np.ndarray:
        """
        生成交易信号
        
        策略逻辑：
        1. 计算多种趋势指标并生成趋势评分
        2. 计算情绪指标并生成情绪指数
        3. 计算锚定趋势评分
        4. 计算时机指标
        5. 根据时机指标和趋势评分生成买入/卖出信号
        
        Args:
            data: 包含OHLCV数据的DataFrame
            
        Returns:
            信号数组：1=买入, -1=卖出, 0=持有
        """
        # 创建数据副本以避免修改原始数据
        df = data.copy()
        
        # 初始化信号数组
        signals = np.zeros(len(df))
        
        # 计算趋势指标
        df, price_change_indicators = self.calculate_price_change_indicators(df)
        df, sma_indicators = self.calculate_sma_indicators(df)
        df, ma_cross_indicators = self.calculate_ma_cross_indicators(df)
        df, lr_indicators = self.calculate_linear_regression_indicators(df)
        
        # 合并所有趋势指标列
        all_trend_indicators = price_change_indicators + sma_indicators + ma_cross_indicators + lr_indicators
        
        # 计算趋势评分
        df = self.calculate_trend_score(df, all_trend_indicators)
        
        # 计算情绪指标
        df, rsi_indicators = self.calculate_rsi_indicators(df)
        df, candle_range_indicators = self.calculate_candle_range_indicators(df)
        
        # 合并所有情绪指标列
        all_emotion_indicators = rsi_indicators + candle_range_indicators
        
        # 计算情绪指数
        df = self.calculate_emotion_index(df, all_emotion_indicators)
        
        # 计算锚定趋势评分
        df = self.calculate_anchored_trend_score(df)
        
        # 计算时机指标
        df = self.calculate_timing_indicator(df)
        
        # 生成交易信号
        for i in range(len(df)):
            # 强烈买入信号
            if (df['timing_indicator'].iloc[i] > self.timing_threshold and 
                df['anchored_trend_score'].iloc[i] > self.trend_threshold):
                signals[i] = 1
            # 强烈卖出信号
            elif (df['timing_indicator'].iloc[i] < -self.timing_threshold and 
                  df['anchored_trend_score'].iloc[i] < -self.trend_threshold):
                signals[i] = -1
        
        return signals
    
    def get_parameters(self) -> dict:
        """
        获取策略参数
        
        Returns:
            参数字典
        """
        return {
            "trend_threshold": self.trend_threshold,
            "timing_threshold": self.timing_threshold
        }
    
    def get_source_code(self) -> str:
        """
        获取策略源代码
        
        Returns:
            策略源代码字符串
        """
        return inspect.getsource(self.__class__)