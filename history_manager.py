"""
回测历史管理模块
"""
import json
import os
import hashlib
import uuid
import pandas as pd
from datetime import datetime
from typing import Dict, List, Optional
import inspect


class BacktestHistoryManager:
    """回测历史管理器"""
    
    def __init__(self, base_dir: str = "backtest_history"):
        """
        初始化历史管理器
        
        Args:
            base_dir: 历史数据存储目录
        """
        self.base_dir = base_dir
        self.index_file = os.path.join(base_dir, "index.json")
        self.details_dir = os.path.join(base_dir, "details")
        self.strategies_dir = os.path.join(base_dir, "strategies")
        
        # 确保目录存在
        self._ensure_directories()
    
    def _ensure_directories(self):
        """确保所有必要的目录存在"""
        os.makedirs(self.details_dir, exist_ok=True)
        os.makedirs(self.strategies_dir, exist_ok=True)
        
        # 如果索引文件不存在，创建空索引
        if not os.path.exists(self.index_file):
            self._save_index({"version": "1.0", "histories": []})
    
    def _load_index(self) -> Dict:
        """加载历史索引"""
        try:
            with open(self.index_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"加载索引失败: {str(e)}")
            return {"version": "1.0", "histories": []}
    
    def _save_index(self, index_data: Dict):
        """保存历史索引"""
        with open(self.index_file, 'w', encoding='utf-8') as f:
            json.dump(index_data, f, ensure_ascii=False, indent=2)
    
    def _calculate_code_md5(self, code: str) -> str:
        """计算代码的MD5哈希值"""
        return hashlib.md5(code.encode('utf-8')).hexdigest()
    
    def _convert_dataframe_to_dict(self, df) -> list:
        """
        将DataFrame转换为JSON可序列化的字典列表
        处理Timestamp等特殊类型
        """
        if not isinstance(df, pd.DataFrame) or df.empty:
            return []
        
        # 复制DataFrame避免修改原始数据
        df_copy = df.copy()
        
        # 将所有Timestamp类型转换为字符串
        for col in df_copy.columns:
            if pd.api.types.is_datetime64_any_dtype(df_copy[col]):
                df_copy[col] = df_copy[col].astype(str)
        
        return df_copy.to_dict('records')
    
    def _get_strategy_code(self, strategy_obj) -> str:
        """获取策略对象的源代码"""
        try:
            return inspect.getsource(strategy_obj.__class__)
        except Exception as e:
            print(f"获取策略代码失败: {str(e)}")
            return ""
    
    def _save_strategy_code(self, code: str, md5_hash: str) -> str:
        """
        保存策略代码（如果不存在）
        
        Args:
            code: 策略代码
            md5_hash: 代码MD5值
            
        Returns:
            策略文件路径
        """
        strategy_file = os.path.join(self.strategies_dir, f"{md5_hash}.py")
        
        # 如果文件已存在，直接返回路径
        if os.path.exists(strategy_file):
            return strategy_file
        
        # 保存新的策略文件
        with open(strategy_file, 'w', encoding='utf-8') as f:
            f.write(code)
        
        return strategy_file
    
    def save_history(self, 
                    backtest_type: str,
                    stocks: List[Dict],
                    strategy_obj,
                    strategy_params: Dict,
                    backtest_config: Dict,
                    results: Dict,
                    name: str = None,
                    tags: List[str] = None,
                    notes: str = "") -> str:
        """
        保存回测历史
        
        Args:
            backtest_type: 回测类型 (single/batch/rotation)
            stocks: 股票信息列表 [{"code": "xxx", "name": "xxx"}]
            strategy_obj: 策略对象
            strategy_params: 策略参数
            backtest_config: 回测配置
            results: 回测结果
            name: 自定义名称
            tags: 标签列表
            notes: 备注说明
            
        Returns:
            历史记录ID
        """
        # 生成唯一ID
        history_id = str(uuid.uuid4())
        created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        # 获取策略代码并计算MD5
        strategy_code = self._get_strategy_code(strategy_obj)
        strategy_md5 = self._calculate_code_md5(strategy_code)
        
        # 保存策略代码
        strategy_file = self._save_strategy_code(strategy_code, strategy_md5)
        
        # 提取关键指标（用于索引）
        metrics_summary = {}
        if 'equity_curve' in results and not results['equity_curve'].empty:
            final_capital = results.get('final_capital', 0)
            initial_capital = results.get('initial_capital', backtest_config.get('initial_capital', 100000))
            total_return = (final_capital - initial_capital) / initial_capital if initial_capital > 0 else 0
            metrics_summary['total_return'] = total_return
        
        # 如果有计算好的指标，提取关键值
        if 'metrics' in results:
            metrics = results['metrics']
            if isinstance(metrics, dict):
                # 提取数值
                for key in ['夏普比率', '最大回撤']:
                    if key in metrics:
                        val_str = str(metrics[key])
                        try:
                            # 去除百分号和其他符号，提取数值
                            val = float(val_str.rstrip('%'))
                            if '%' in val_str:
                                val = val / 100
                            metrics_summary[key] = val
                        except:
                            pass
        
        # 生成默认名称
        if not name:
            stock_names = ", ".join([s.get('name', s.get('code', '')) for s in stocks[:2]])
            if len(stocks) > 2:
                stock_names += f" 等{len(stocks)}个"
            name = f"{strategy_obj.name} - {stock_names}"
        
        # 创建详细数据
        detail_data = {
            "id": history_id,
            "version": "1.0",
            "created_at": created_at,
            "backtest_type": backtest_type,
            "name": name,
            "tags": tags or [],
            "notes": notes,
            "stocks": stocks,
            "strategy": {
                "name": strategy_obj.name,
                "class_name": strategy_obj.__class__.__name__,
                "module": strategy_obj.__class__.__module__,
                "md5": strategy_md5,
                "code_file": os.path.relpath(strategy_file, self.base_dir),
                "parameters": strategy_params
            },
            "backtest_config": backtest_config,
            "results": {
                "metrics": results.get('metrics', {}),
                "equity_curve": self._convert_dataframe_to_dict(results.get('equity_curve', pd.DataFrame())),
                "trades": self._convert_dataframe_to_dict(results.get('trades', pd.DataFrame())),
                "final_capital": results.get('final_capital', 0),
                "initial_capital": results.get('initial_capital', backtest_config.get('initial_capital', 100000)),
                "total_return": results.get('total_return', 0)
            }
        }
        
        # 保存详细数据
        detail_file = os.path.join(self.details_dir, f"{history_id}.json")
        with open(detail_file, 'w', encoding='utf-8') as f:
            json.dump(detail_data, f, ensure_ascii=False, indent=2)
        
        # 更新索引
        index_data = self._load_index()
        index_entry = {
            "id": history_id,
            "created_at": created_at,
            "name": name,
            "backtest_type": backtest_type,
            "stocks": [s.get('code', '') for s in stocks],
            "stock_names": [s.get('name', '') for s in stocks],
            "strategy_name": strategy_obj.name,
            "strategy_md5": strategy_md5,
            "metrics_summary": metrics_summary,
            "tags": tags or [],
            "notes": notes,
            "detail_file": os.path.relpath(detail_file, self.base_dir)
        }
        
        index_data["histories"].insert(0, index_entry)  # 最新的在前面
        self._save_index(index_data)
        
        return history_id
    
    def load_history(self, history_id: str) -> Optional[Dict]:
        """
        加载完整的历史记录
        
        Args:
            history_id: 历史记录ID
            
        Returns:
            完整的历史数据，如果不存在返回None
        """
        detail_file = os.path.join(self.details_dir, f"{history_id}.json")
        
        if not os.path.exists(detail_file):
            return None
        
        try:
            with open(detail_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # 安全加载，处理字段缺失
            return self._safe_load_detail(data)
        except Exception as e:
            print(f"加载历史记录失败: {str(e)}")
            return None
    
    def _safe_load_detail(self, data: Dict) -> Dict:
        """安全加载详细数据，处理字段缺失"""
        # 必填字段校验
        required_fields = ["id", "created_at", "backtest_type"]
        for field in required_fields:
            if field not in data:
                raise ValueError(f"缺少必填字段: {field}")
        
        # 可选字段设置默认值
        data.setdefault("name", "未命名回测")
        data.setdefault("tags", [])
        data.setdefault("notes", "")
        data.setdefault("version", "1.0")
        data.setdefault("stocks", [])
        data.setdefault("strategy", {})
        data.setdefault("backtest_config", {})
        data.setdefault("results", {})
        
        return data
    
    def get_all_histories(self) -> List[Dict]:
        """获取所有历史记录的索引信息"""
        index_data = self._load_index()
        return index_data.get("histories", [])
    
    def delete_history(self, history_id: str) -> bool:
        """
        删除历史记录
        
        Args:
            history_id: 历史记录ID
            
        Returns:
            是否删除成功
        """
        # 从索引中删除
        index_data = self._load_index()
        histories = index_data.get("histories", [])
        
        # 找到要删除的记录
        target_index = None
        for i, h in enumerate(histories):
            if h.get("id") == history_id:
                target_index = i
                break
        
        if target_index is None:
            return False
        
        # 删除索引条目
        histories.pop(target_index)
        self._save_index(index_data)
        
        # 删除详细数据文件
        detail_file = os.path.join(self.details_dir, f"{history_id}.json")
        if os.path.exists(detail_file):
            os.remove(detail_file)
        
        # 注意：不删除策略代码文件，因为可能被其他历史记录引用
        
        return True
    
    def update_history(self, history_id: str, name: str = None, tags: List[str] = None, notes: str = None) -> bool:
        """
        更新历史记录的元数据
        
        Args:
            history_id: 历史记录ID
            name: 新名称
            tags: 新标签
            notes: 新备注
            
        Returns:
            是否更新成功
        """
        # 更新索引
        index_data = self._load_index()
        histories = index_data.get("histories", [])
        
        updated = False
        for h in histories:
            if h.get("id") == history_id:
                if name is not None:
                    h["name"] = name
                if tags is not None:
                    h["tags"] = tags
                if notes is not None:
                    h["notes"] = notes
                updated = True
                break
        
        if updated:
            self._save_index(index_data)
        
        # 更新详细数据
        detail_file = os.path.join(self.details_dir, f"{history_id}.json")
        if os.path.exists(detail_file):
            try:
                with open(detail_file, 'r', encoding='utf-8') as f:
                    detail_data = json.load(f)
                
                if name is not None:
                    detail_data["name"] = name
                if tags is not None:
                    detail_data["tags"] = tags
                if notes is not None:
                    detail_data["notes"] = notes
                
                with open(detail_file, 'w', encoding='utf-8') as f:
                    json.dump(detail_data, f, ensure_ascii=False, indent=2)
            except Exception as e:
                print(f"更新详细数据失败: {str(e)}")
                return False
        
        return updated
    
    def get_strategy_code(self, md5_hash: str) -> Optional[str]:
        """
        获取策略代码
        
        Args:
            md5_hash: 策略代码MD5值
            
        Returns:
            策略代码内容，如果不存在返回None
        """
        strategy_file = os.path.join(self.strategies_dir, f"{md5_hash}.py")
        
        if not os.path.exists(strategy_file):
            return None
        
        try:
            with open(strategy_file, 'r', encoding='utf-8') as f:
                return f.read()
        except Exception as e:
            print(f"读取策略代码失败: {str(e)}")
            return None
    
    def filter_histories(self, 
                        backtest_type: str = None,
                        stock_code: str = None,
                        strategy_name: str = None,
                        tags: List[str] = None,
                        date_from: str = None,
                        date_to: str = None,
                        min_return: float = None,
                        max_return: float = None) -> List[Dict]:
        """
        筛选历史记录
        
        Args:
            backtest_type: 回测类型
            stock_code: 股票代码
            strategy_name: 策略名称
            tags: 标签（包含任意一个即可）
            date_from: 开始日期
            date_to: 结束日期
            min_return: 最小收益率
            max_return: 最大收益率
            
        Returns:
            筛选后的历史记录列表
        """
        histories = self.get_all_histories()
        filtered = []
        
        for h in histories:
            # 类型筛选
            if backtest_type and h.get("backtest_type") != backtest_type:
                continue
            
            # 股票代码筛选
            if stock_code and stock_code not in h.get("stocks", []):
                continue
            
            # 策略名称筛选
            if strategy_name and h.get("strategy_name") != strategy_name:
                continue
            
            # 标签筛选（包含任意一个）
            if tags:
                h_tags = h.get("tags", [])
                if not any(tag in h_tags for tag in tags):
                    continue
            
            # 日期筛选
            created_at = h.get("created_at", "")
            if date_from and created_at < date_from:
                continue
            if date_to and created_at > date_to:
                continue
            
            # 收益率筛选
            metrics = h.get("metrics_summary", {})
            total_return = metrics.get("total_return", 0)
            if min_return is not None and total_return < min_return:
                continue
            if max_return is not None and total_return > max_return:
                continue
            
            filtered.append(h)
        
        return filtered
