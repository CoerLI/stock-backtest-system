"""
交易策略模块
"""
import pandas as pd
import numpy as np


class BaseStrategy:
    """策略基类"""
    
    def __init__(self, name: str):
        self.name = name
    
    def generate_signals(self, data: pd.DataFrame) -> np.ndarray:
        """
        生成交易信号
        
        Args:
            data: 包含OHLCV数据的DataFrame
            
        Returns:
            信号数组: 1表示买入, -1表示卖出, 0表示持有
        """
        raise NotImplementedError("子类必须实现generate_signals方法")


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
    
    def generate_signals(self, data: pd.DataFrame) -> np.ndarray:
        """
        生成交易信号
        
        策略逻辑:
        - 当短期均线上穿长期均线时买入(金叉)
        - 当短期均线下穿长期均线时卖出(死叉)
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
    
    def generate_signals(self, data: pd.DataFrame) -> np.ndarray:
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
    
    def generate_signals(self, data: pd.DataFrame) -> np.ndarray:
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


class RotationStrategy(BaseStrategy):
    """轮动策略基类"""
    
    def __init__(self, name: str, lookback_period: int = 20, top_n: int = 2):
        """
        初始化轮动策略
        
        Args:
            name: 策略名称
            lookback_period: 回看周期（天）
            top_n: 持仓数量
        """
        super().__init__(name)
        self.lookback_period = lookback_period
        self.top_n = top_n
        self.multi_data = {}  # 存储多个标的数据
    
    def set_multi_data(self, multi_data: dict):
        """设置多标的数据"""
        self.multi_data = multi_data
    
    def calculate_scores(self, current_idx: int) -> dict:
        """计算各标的评分，子类需实现"""
        raise NotImplementedError("子类必须实现calculate_scores方法")
    
    def generate_signals(self, data: pd.DataFrame) -> np.ndarray:
        """轮动策略不使用此方法"""
        raise NotImplementedError("轮动策略使用generate_rotation_signals方法")


class MomentumRotationStrategy(RotationStrategy):
    """动量轮动策略"""
    
    def __init__(self, lookback_period: int = 20, top_n: int = 2):
        """
        初始化动量轮动策略
        
        Args:
            lookback_period: 计算动量的回看天数
            top_n: 持仓数量（选择动量最强的N个标的）
        """
        super().__init__("动量轮动策略", lookback_period, top_n)
    
    def calculate_scores(self, current_idx: int) -> dict:
        """
        计算动量评分（过去N天的收益率）
        
        Args:
            current_idx: 当前索引位置
            
        Returns:
            {stock_code: momentum_score}
        """
        scores = {}
        
        for stock_code, data in self.multi_data.items():
            if current_idx >= self.lookback_period:
                # 计算过去lookback_period天的收益率
                start_price = data.iloc[current_idx - self.lookback_period]['close']
                end_price = data.iloc[current_idx]['close']
                momentum = (end_price - start_price) / start_price
                scores[stock_code] = momentum
            else:
                scores[stock_code] = 0
        
        return scores
    
    def get_parameters(self):
        """获取策略参数"""
        return {
            '回看周期': self.lookback_period,
            '持仓数量': self.top_n
        }


class RSRotationStrategy(RotationStrategy):
    """相对强弱轮动策略"""
    
    def __init__(self, lookback_period: int = 20, top_n: int = 2):
        """
        初始化相对强弱轮动策略
        
        Args:
            lookback_period: 计算RS的回看天数
            top_n: 持仓数量
        """
        super().__init__("相对强弱轮动策略", lookback_period, top_n)
    
    def calculate_scores(self, current_idx: int) -> dict:
        """
        计算相对强弱评分（RS指标）
        
        Args:
            current_idx: 当前索引位置
            
        Returns:
            {stock_code: rs_score}
        """
        scores = {}
        
        for stock_code, data in self.multi_data.items():
            if current_idx >= self.lookback_period:
                # 计算相对强度：最近价格 / 过去N天均价
                recent_prices = data.iloc[current_idx - self.lookback_period:current_idx + 1]['close']
                avg_price = recent_prices.mean()
                current_price = data.iloc[current_idx]['close']
                rs = current_price / avg_price if avg_price != 0 else 1
                scores[stock_code] = rs
            else:
                scores[stock_code] = 1
        
        return scores
    
    def get_parameters(self):
        """获取策略参数"""
        return {
            '回看周期': self.lookback_period,
            '持仓数量': self.top_n
        }


# 导入自定义策略
try:
    from strategies.trend_emotion_timing_strategy import TrendEmotionTimingStrategy
except ImportError:
    # 如果导入失败，说明依赖未安装或策略文件不存在
    TrendEmotionTimingStrategy = None
