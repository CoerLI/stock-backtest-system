"""
回测历史管理模块单元测试
"""
import unittest
import os
import shutil
import sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from history_manager import BacktestHistoryManager
from strategies import DoubleMAStrategy
import pandas as pd


class TestBacktestHistoryManager(unittest.TestCase):
    """回测历史管理器测试类"""
    
    def setUp(self):
        """测试前准备"""
        self.test_dir = "test_backtest_history"
        self.manager = BacktestHistoryManager(self.test_dir)
        
        # 准备测试数据
        self.test_stocks = [{"code": "000300.SH", "name": "沪深300"}]
        self.test_strategy = DoubleMAStrategy(short_window=5, long_window=20)
        self.test_params = {"short_window": 5, "long_window": 20}
        self.test_config = {
            "initial_capital": 100000,
            "commission": 0.0003,
            "start_date": "2024-01-01",
            "end_date": "2024-12-31"
        }
        self.test_results = {
            "metrics": {
                "总收益率": "25.00%",
                "夏普比率": "1.50",
                "最大回撤": "-15.00%"
            },
            "equity_curve": pd.DataFrame({
                "date": pd.date_range("2024-01-01", periods=10),
                "equity": range(100000, 110000, 1000)
            }),
            "trades": pd.DataFrame({
                "date": pd.date_range("2024-01-01", periods=5),
                "type": ["buy", "sell", "buy", "sell", "buy"],
                "price": [4000, 4100, 4050, 4150, 4200]
            }),
            "final_capital": 125000,
            "initial_capital": 100000,
            "total_return": 0.25
        }
    
    def tearDown(self):
        """测试后清理"""
        if os.path.exists(self.test_dir):
            shutil.rmtree(self.test_dir)
    
    def test_01_save_history(self):
        """测试保存历史记录"""
        history_id = self.manager.save_history(
            backtest_type="single",
            stocks=self.test_stocks,
            strategy_obj=self.test_strategy,
            strategy_params=self.test_params,
            backtest_config=self.test_config,
            results=self.test_results,
            name="测试回测",
            tags=["测试", "双均线"],
            notes="这是一个测试回测"
        )
        
        # 验证返回了ID
        self.assertIsNotNone(history_id)
        self.assertIsInstance(history_id, str)
        self.assertTrue(len(history_id) > 0)
        
        print(f"✓ 保存历史记录成功，ID: {history_id}")
    
    def test_02_load_history(self):
        """测试加载历史记录"""
        # 先保存
        history_id = self.manager.save_history(
            backtest_type="single",
            stocks=self.test_stocks,
            strategy_obj=self.test_strategy,
            strategy_params=self.test_params,
            backtest_config=self.test_config,
            results=self.test_results
        )
        
        # 再加载
        history = self.manager.load_history(history_id)
        
        # 验证
        self.assertIsNotNone(history)
        self.assertEqual(history["id"], history_id)
        self.assertEqual(history["backtest_type"], "single")
        self.assertEqual(history["strategy"]["class_name"], "DoubleMAStrategy")
        
        print(f"✓ 加载历史记录成功")
        print(f"  - 回测类型: {history['backtest_type']}")
        print(f"  - 策略名称: {history['strategy']['name']}")
    
    def test_03_get_all_histories(self):
        """测试获取所有历史记录"""
        # 保存多个历史
        for i in range(3):
            self.manager.save_history(
                backtest_type="single",
                stocks=self.test_stocks,
                strategy_obj=self.test_strategy,
                strategy_params=self.test_params,
                backtest_config=self.test_config,
                results=self.test_results,
                name=f"测试回测{i+1}"
            )
        
        # 获取所有历史
        histories = self.manager.get_all_histories()
        
        # 验证
        self.assertEqual(len(histories), 3)
        self.assertEqual(histories[0]["name"], "测试回测3")  # 最新的在前面
        
        print(f"✓ 获取所有历史记录成功，共 {len(histories)} 条")
    
    def test_04_delete_history(self):
        """测试删除历史记录"""
        # 保存
        history_id = self.manager.save_history(
            backtest_type="single",
            stocks=self.test_stocks,
            strategy_obj=self.test_strategy,
            strategy_params=self.test_params,
            backtest_config=self.test_config,
            results=self.test_results
        )
        
        # 删除
        result = self.manager.delete_history(history_id)
        self.assertTrue(result)
        
        # 验证已删除
        history = self.manager.load_history(history_id)
        self.assertIsNone(history)
        
        print(f"✓ 删除历史记录成功")
    
    def test_05_update_history(self):
        """测试更新历史记录"""
        # 保存
        history_id = self.manager.save_history(
            backtest_type="single",
            stocks=self.test_stocks,
            strategy_obj=self.test_strategy,
            strategy_params=self.test_params,
            backtest_config=self.test_config,
            results=self.test_results,
            name="原始名称"
        )
        
        # 更新
        result = self.manager.update_history(
            history_id,
            name="更新后的名称",
            tags=["新标签"],
            notes="更新后的备注"
        )
        self.assertTrue(result)
        
        # 验证
        history = self.manager.load_history(history_id)
        self.assertEqual(history["name"], "更新后的名称")
        self.assertEqual(history["tags"], ["新标签"])
        self.assertEqual(history["notes"], "更新后的备注")
        
        print(f"✓ 更新历史记录成功")
    
    def test_06_strategy_code_deduplication(self):
        """测试策略代码去重"""
        # 保存第一个历史
        history_id_1 = self.manager.save_history(
            backtest_type="single",
            stocks=self.test_stocks,
            strategy_obj=self.test_strategy,
            strategy_params=self.test_params,
            backtest_config=self.test_config,
            results=self.test_results
        )
        
        # 保存第二个历史（相同策略）
        history_id_2 = self.manager.save_history(
            backtest_type="single",
            stocks=self.test_stocks,
            strategy_obj=self.test_strategy,
            strategy_params={"short_window": 10, "long_window": 30},  # 参数不同
            backtest_config=self.test_config,
            results=self.test_results
        )
        
        # 加载两个历史
        history_1 = self.manager.load_history(history_id_1)
        history_2 = self.manager.load_history(history_id_2)
        
        # 验证MD5相同（策略代码相同）
        self.assertEqual(
            history_1["strategy"]["md5"],
            history_2["strategy"]["md5"]
        )
        
        
        # 验证策略文件路径相同（复用了）
        self.assertEqual(
            history_1["strategy"]["code_file"],
            history_2["strategy"]["code_file"]
        )
        
        # 验证只有一个策略文件
        strategies_dir = os.path.join(self.test_dir, "strategies")
        strategy_files = os.listdir(strategies_dir)
        self.assertEqual(len(strategy_files), 1)
        
        print(f"✓ 策略代码去重成功")
        print(f"  - 两次回测使用相同MD5: {history_1['strategy']['md5'][:8]}...")
        print(f"  - 策略文件数量: {len(strategy_files)}")
    
    def test_07_filter_histories(self):
        """测试筛选历史记录"""
        # 保存多个不同类型的历史
        self.manager.save_history(
            backtest_type="single",
            stocks=self.test_stocks,
            strategy_obj=self.test_strategy,
            strategy_params=self.test_params,
            backtest_config=self.test_config,
            results=self.test_results,
            tags=["测试"]
        )
        
        self.manager.save_history(
            backtest_type="batch",
            stocks=self.test_stocks,
            strategy_obj=self.test_strategy,
            strategy_params=self.test_params,
            backtest_config=self.test_config,
            results=self.test_results,
            tags=["批量"]
        )
        
        # 按类型筛选
        filtered = self.manager.filter_histories(backtest_type="single")
        self.assertEqual(len(filtered), 1)
        self.assertEqual(filtered[0]["backtest_type"], "single")
        
        # 按标签筛选
        filtered = self.manager.filter_histories(tags=["批量"])
        self.assertEqual(len(filtered), 1)
        self.assertIn("批量", filtered[0]["tags"])
        
        print(f"✓ 筛选历史记录成功")


if __name__ == "__main__":
    # 运行测试
    unittest.main(verbosity=2)