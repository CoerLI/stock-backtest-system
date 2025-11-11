"""策略模块"""

# 从上级目录的 strategies.py 文件导入旧策略
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    # 尝试从上级目录导入
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "strategies_file",
        os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "strategies.py")
    )
    strategies_file = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(strategies_file)
    
    # 导出旧策略
    BaseStrategy = strategies_file.BaseStrategy
    DoubleMAStrategy = strategies_file.DoubleMAStrategy
    MACDStrategy = strategies_file.MACDStrategy
    RSIStrategy = strategies_file.RSIStrategy
    RotationStrategy = strategies_file.RotationStrategy
    MomentumRotationStrategy = strategies_file.MomentumRotationStrategy
    RSRotationStrategy = strategies_file.RSRotationStrategy
    
except Exception as e:
    print(f"警告: 无法导入 strategies.py 中的策略: {e}")
    # 使用本地基类
    from strategies.base_strategy import BaseStrategy
    from strategies.rotation_strategy import RotationStrategy
    DoubleMAStrategy = None
    MACDStrategy = None
    RSIStrategy = None
    MomentumRotationStrategy = None
    RSRotationStrategy = None

# 导入新策略
try:
    from strategies.trend_emotion_timing_strategy import TrendEmotionTimingStrategy
    __all__ = ['BaseStrategy', 'RotationStrategy', 'DoubleMAStrategy', 'MACDStrategy', 
               'RSIStrategy', 'MomentumRotationStrategy', 'RSRotationStrategy',
               'TrendEmotionTimingStrategy']
except ImportError as e:
    print(f"警告: 无法导入自定义策略: {e}")
    TrendEmotionTimingStrategy = None
    __all__ = ['BaseStrategy', 'RotationStrategy', 'DoubleMAStrategy', 'MACDStrategy', 
               'RSIStrategy', 'MomentumRotationStrategy', 'RSRotationStrategy']