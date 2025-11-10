"""
数据加载模块
"""
import pandas as pd
import os
from typing import List, Tuple


class DataLoader:
    """数据加载器"""
    
    def __init__(self, data_dir: str = "index_data"):
        """
        初始化数据加载器
        
        Args:
            data_dir: 数据目录路径
        """
        self.data_dir = data_dir
    
    def get_available_stocks(self) -> List[Tuple[str, str]]:
        """
        获取可用的股票列表
        
        Returns:
            [(股票代码, 股票名称), ...]
        """
        stocks = []
        
        if not os.path.exists(self.data_dir):
            return stocks
        
        for file in os.listdir(self.data_dir):
            if file.endswith('.csv'):
                # 解析文件名: 000300.SH_沪深300指数_day.csv
                parts = file.replace('_day.csv', '').split('_')
                if len(parts) >= 2:
                    code = parts[0]
                    name = parts[1]
                    stocks.append((code, name))
        
        return sorted(stocks)
    
    def load_data(self, stock_code: str) -> pd.DataFrame:
        """
        加载指定股票的数据
        
        Args:
            stock_code: 股票代码
            
        Returns:
            包含OHLCV数据的DataFrame
        """
        # 查找对应的文件
        file_path = None
        for file in os.listdir(self.data_dir):
            if file.startswith(stock_code) and file.endswith('.csv'):
                file_path = os.path.join(self.data_dir, file)
                break
        
        if file_path is None:
            raise ValueError(f"未找到股票代码 {stock_code} 的数据文件")
        
        # 读取数据
        df = pd.read_csv(file_path)
        
        # 转换时间列
        if 'kline_time' in df.columns:
            df['kline_time'] = pd.to_datetime(df['kline_time'])
        
        # 按日期聚合数据（将分钟数据转换为日线数据）
        df['date'] = df['kline_time'].dt.date
        
        daily_data = df.groupby('date').agg({
            'open': 'first',
            'high': 'max',
            'low': 'min',
            'close': 'last',
            'volume': 'sum',
            'amount': 'sum'
        }).reset_index()
        
        daily_data['date'] = pd.to_datetime(daily_data['date'])
        daily_data.set_index('date', inplace=True)
        daily_data.sort_index(inplace=True)
        
        return daily_data
    
    def load_data_by_date_range(self, stock_code: str, start_date: str, end_date: str) -> pd.DataFrame:
        """
        加载指定日期范围的数据
        
        Args:
            stock_code: 股票代码
            start_date: 开始日期 (YYYY-MM-DD)
            end_date: 结束日期 (YYYY-MM-DD)
            
        Returns:
            包含OHLCV数据的DataFrame
        """
        df = self.load_data(stock_code)
        
        start = pd.to_datetime(start_date)
        end = pd.to_datetime(end_date)
        
        return df[(df.index >= start) & (df.index <= end)]
