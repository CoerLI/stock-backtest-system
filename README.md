# 股票量化回测系统

一个基于Streamlit的股票量化回测系统，支持多种策略和参数寻优功能。

## 功能特性

- ✅ **单标的回测**：支持双均线、MACD、RSI策略
- ✅ **批量回测对比**：多股票、多策略组合回测
- ✅ **轮动策略**：动量轮动、相对强弱轮动
- ✅ **参数寻优**：智能搜索最优参数组合
- ✅ **历史管理**：回测历史和寻参历史分别管理
- ✅ **可视化分析**：资金曲线、回撤分析、交易明细

## 技术栈

- Python 3.x
- Streamlit - Web界面
- Pandas - 数据处理
- Plotly - 图表可视化

## 安装依赖

```bash
pip install streamlit pandas plotly -i https://pypi.tuna.tsinghua.edu.cn/simple
```

## 运行项目

```bash
streamlit run app_new.py
```

## 数据格式

将日线量价数据（CSV格式）放置在 `index_data` 目录下，文件命名格式：`股票代码_名称_day.csv`

## 目录结构

```
├── app_new.py                 # 主应用入口
├── backtest_engine.py         # 回测引擎
├── strategies.py              # 策略实现
├── data_loader.py             # 数据加载
├── plot_utils.py              # 图表工具
├── history_manager.py         # 历史管理
├── optimization_manager.py    # 寻优管理
├── parameter_optimization.py  # 参数优化
├── page_history.py            # 历史页面
├── page_optimization.py       # 寻优页面
└── index_data/                # 数据目录
```

## 使用说明

### 1. 单标的回测
- 选择股票和策略
- 设置回测参数
- 选择"普通回测"或"参数寻优"模式

### 2. 批量回测
- 选择多个股票和策略
- 自动运行所有组合并对比结果

### 3. 轮动策略
- 选择轮动池标的
- 设置轮动参数
- 支持参数寻优

### 4. 查看历史
- 回测历史：查看所有普通回测记录
- 寻参历史：查看所有参数优化任务

## License

MIT

## 作者

[您的名字]
