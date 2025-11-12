"""策略模块"""

# 导出基类
from .base_strategy import BaseStrategy
from .rotation_strategy import RotationStrategy

# 导出内置策略
from .builtin import (
    DoubleMAStrategy,
    MACDStrategy,
    RSIStrategy,
    MomentumRotationStrategy,
    RSRotationStrategy
)

# 导出外部策略
try:
    from .external import TrendEmotionTimingStrategy
except ImportError:
    TrendEmotionTimingStrategy = None

__all__ = [
    # 基类
    'BaseStrategy',
    'RotationStrategy',
    
    # 内置策略
    'DoubleMAStrategy',
    'MACDStrategy',
    'RSIStrategy',
    'MomentumRotationStrategy',
    'RSRotationStrategy',
    
    # 外部策略
    'TrendEmotionTimingStrategy'
]