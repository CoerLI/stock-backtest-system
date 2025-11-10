"""
参数寻优管理模块
"""
import os
import json
import hashlib
from datetime import datetime
from typing import List, Dict, Optional, Any
import pandas as pd


class OptimizationHistoryManager:
    """参数寻优历史管理器"""
    
    def __init__(self, base_dir: str = "optimization_data"):
        """
        初始化寻优历史管理器
        
        Args:
            base_dir: 基础目录
        """
        self.base_dir = base_dir
        self.index_file = os.path.join(base_dir, "index.json")
        self.details_dir = os.path.join(base_dir, "details")
        
        # 创建目录
        os.makedirs(self.details_dir, exist_ok=True)
        
        # 初始化索引
        if not os.path.exists(self.index_file):
            self._save_index([])
    
    def _save_index(self, index_data: List[Dict]):
        """保存索引文件"""
        with open(self.index_file, 'w', encoding='utf-8') as f:
            json.dump(index_data, f, ensure_ascii=False, indent=2)
    
    def _load_index(self) -> List[Dict]:
        """加载索引文件"""
        try:
            with open(self.index_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return []
    
    def _convert_dataframe_to_dict(self, df) -> list:
        """将DataFrame转换为JSON可序列化的字典列表"""
        if not isinstance(df, pd.DataFrame) or df.empty:
            return []
        
        df_copy = df.copy()
        
        # 将所有Timestamp类型转换为字符串
        for col in df_copy.columns:
            if pd.api.types.is_datetime64_any_dtype(df_copy[col]):
                df_copy[col] = df_copy[col].astype(str)
        
        return df_copy.to_dict('records')
    
    def save_optimization(
        self,
        name: str,
        optimization_type: str,  # 'single', 'batch', 'rotation'
        stocks: List[Dict],
        strategy_name: str,
        param_ranges: Dict,
        results: List[Dict],
        best_params: Dict,
        backtest_config: Dict,
        notes: str = ""
    ) -> str:
        """
        保存寻优任务
        
        Args:
            name: 寻优任务名称
            optimization_type: 寻优类型
            stocks: 股票信息列表 [{"code": "000001", "name": "平安银行"}, ...]
            strategy_name: 策略名称
            param_ranges: 参数范围
            results: 所有参数组合的回测结果
            best_params: 最优参数
            backtest_config: 回测配置
            notes: 备注
            
        Returns:
            寻优任务ID
        """
        # 生成ID
        optimization_id = hashlib.md5(
            f"{datetime.now().isoformat()}_{name}".encode()
        ).hexdigest()
        
        # 处理results中的DataFrame对象
        processed_results = []
        for result in results:
            processed_result = {
                'params': result['params'],
                'metrics_summary': result['metrics_summary'],
                'full_metrics': result['full_metrics']
                # 不保存backtest_results，它包含DataFrame，且占用空间大
            }
            processed_results.append(processed_result)
        
        # 构建索引记录
        index_record = {
            "id": optimization_id,
            "name": name,
            "optimization_type": optimization_type,
            "strategy_name": strategy_name,
            "stock_codes": [s["code"] for s in stocks],
            "stock_names": [s["name"] for s in stocks],
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "total_combinations": len(results),
            "best_params": best_params,
            "best_metrics": results[0]["metrics_summary"] if results else {},
            "notes": notes
        }
        
        # 保存详细数据
        detail_file = os.path.join(self.details_dir, f"{optimization_id}.json")
        detail_data = {
            "id": optimization_id,
            "name": name,
            "optimization_type": optimization_type,
            "stocks": stocks,
            "strategy_name": strategy_name,
            "param_ranges": param_ranges,
            "best_params": best_params,
            "backtest_config": backtest_config,
            "results": processed_results,  # 使用处理后的结果
            "created_at": index_record["created_at"],
            "notes": notes
        }
        
        with open(detail_file, 'w', encoding='utf-8') as f:
            json.dump(detail_data, f, ensure_ascii=False, indent=2)
        
        # 更新索引
        index_data = self._load_index()
        index_data.insert(0, index_record)  # 最新的放在前面
        self._save_index(index_data)
        
        return optimization_id
    
    def get_all_optimizations(self) -> List[Dict]:
        """获取所有寻优任务（索引信息）"""
        return self._load_index()
    
    def load_optimization(self, optimization_id: str) -> Optional[Dict]:
        """加载完整的寻优任务数据"""
        detail_file = os.path.join(self.details_dir, f"{optimization_id}.json")
        
        if not os.path.exists(detail_file):
            return None
        
        try:
            with open(detail_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return None
    
    def delete_optimization(self, optimization_id: str) -> bool:
        """删除寻优任务"""
        # 删除详细数据文件
        detail_file = os.path.join(self.details_dir, f"{optimization_id}.json")
        if os.path.exists(detail_file):
            os.remove(detail_file)
        
        # 从索引中删除
        index_data = self._load_index()
        index_data = [item for item in index_data if item.get("id") != optimization_id]
        self._save_index(index_data)
        
        return True
    
    def update_optimization(
        self,
        optimization_id: str,
        name: Optional[str] = None,
        notes: Optional[str] = None
    ) -> bool:
        """更新寻优任务信息"""
        # 更新索引
        index_data = self._load_index()
        updated = False
        
        for item in index_data:
            if item.get("id") == optimization_id:
                if name is not None:
                    item["name"] = name
                if notes is not None:
                    item["notes"] = notes
                updated = True
                break
        
        if updated:
            self._save_index(index_data)
            
            # 更新详细数据
            detail_file = os.path.join(self.details_dir, f"{optimization_id}.json")
            if os.path.exists(detail_file):
                with open(detail_file, 'r', encoding='utf-8') as f:
                    detail_data = json.load(f)
                
                if name is not None:
                    detail_data["name"] = name
                if notes is not None:
                    detail_data["notes"] = notes
                
                with open(detail_file, 'w', encoding='utf-8') as f:
                    json.dump(detail_data, f, ensure_ascii=False, indent=2)
        
        return updated
