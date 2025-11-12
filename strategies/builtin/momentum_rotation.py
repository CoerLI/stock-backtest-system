"""动量轮动策略"""
import inspect
from ..rotation_strategy import RotationStrategy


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
    
    def get_source_code(self) -> str:
        """获取策略源代码"""
        return inspect.getsource(self.__class__)
