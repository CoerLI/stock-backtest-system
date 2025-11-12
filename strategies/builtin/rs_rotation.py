"""相对强弱轮动策略"""
import inspect
from ..rotation_strategy import RotationStrategy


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
    
    def get_source_code(self) -> str:
        """获取策略源代码"""
        return inspect.getsource(self.__class__)
