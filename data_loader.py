"""
数据加载模块
"""
import pandas as pd
import os
from typing import List, Tuple, Dict


class DataLoader:
    """数据加载器"""
    
    def __init__(self, data_dir: str = "index_data", time_level: str = "day"):
        """
        初始化数据加载器
        
        Args:
            data_dir: 数据目录路径
            time_level: 时间级别 (day, min60, min30, min15等)
        """
        self.data_dir = data_dir
        self.time_level = time_level
    
    def get_available_time_levels(self) -> List[str]:
        """
        获取可用的时间级别
        
        Returns:
            时间级别列表，如 ['day', 'min60', 'min30']
        """
        time_levels = set()
        
        if not os.path.exists(self.data_dir):
            return []
        
        for file in os.listdir(self.data_dir):
            if file.endswith('.csv'):
                # 提取时间级别: 000300.SH_沪深300指数_day.csv -> day
                parts = file.rsplit('_', 1)
                if len(parts) == 2:
                    time_level = parts[1].replace('.csv', '')
                    time_levels.add(time_level)
        
        return sorted(list(time_levels))
    
    def get_available_stocks(self) -> List[Tuple[str, str]]:
        """
        获取可用的股票列表（根据当前时间级别）
        
        Returns:
            [(股票代码, 股票名称), ...]
        """
        stocks = []
        
        if not os.path.exists(self.data_dir):
            return stocks
        
        suffix = f'_{self.time_level}.csv'
        
        for file in os.listdir(self.data_dir):
            if file.endswith(suffix):
                # 解析文件名: 000300.SH_沪深300指数_day.csv
                parts = file.replace(suffix, '').split('_')
                if len(parts) >= 2:
                    code = parts[0]
                    name = parts[1]
                    stocks.append((code, name))
        
        return sorted(stocks)
    
    def load_data(self, stock_code: str) -> pd.DataFrame:
        """
        加载指定股票的数据（根据当前时间级别）
        
        Args:
            stock_code: 股票代码
            
        Returns:
            包含OHLCV数据的DataFrame
        """
        # 查找对应的文件
        file_path = None
        suffix = f'_{self.time_level}.csv'
        
        for file in os.listdir(self.data_dir):
            if file.startswith(stock_code) and file.endswith(suffix):
                file_path = os.path.join(self.data_dir, file)
                break
        
        if file_path is None:
            raise ValueError(f"未找到股票代码 {stock_code} 的 {self.time_level} 级别数据文件")
        
        # 读取数据
        df = pd.read_csv(file_path)
        
        # 转换时间列
        if 'kline_time' in df.columns:
            df['kline_time'] = pd.to_datetime(df['kline_time'])
            df.set_index('kline_time', inplace=True)
        elif 'date' in df.columns:
            df['date'] = pd.to_datetime(df['date'])
            df.set_index('date', inplace=True)
        
        # 确保有必要的列
        required_columns = ['open', 'high', 'low', 'close', 'volume']
        for col in required_columns:
            if col not in df.columns:
                raise ValueError(f"数据文件缺少必要的列: {col}")
        
        df.sort_index(inplace=True)
        
        return df
    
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
    
    def load_multi_timeframe_data(self, stock_code: str, timeframes: List[str]) -> Dict[str, pd.DataFrame]:
        """
        加载多个时间周期的数据
        
        Args:
            stock_code: 股票代码
            timeframes: 时间周期列表，如 ['day', 'min60']
            
        Returns:
            {timeframe: DataFrame} 字典
        """
        result = {}
        
        for tf in timeframes:
            # 临时切换时间级别
            original_level = self.time_level
            self.time_level = tf
            
            try:
                result[tf] = self.load_data(stock_code)
            except ValueError as e:
                raise ValueError(f"加载 {tf} 周期数据失败: {str(e)}")
            finally:
                # 恢复原时间级别
                self.time_level = original_level
        
        return result
