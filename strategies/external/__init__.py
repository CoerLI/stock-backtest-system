"""外部策略模块"""
try:
    from .trend_emotion_timing import TrendEmotionTimingStrategy
    __all__ = ['TrendEmotionTimingStrategy']
except ImportError as e:
    print(f"警告: 无法加载外部策略 - {e}")
    TrendEmotionTimingStrategy = None
    __all__ = []
