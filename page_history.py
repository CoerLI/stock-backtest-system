"""
回测历史页面
"""
import streamlit as st
import pandas as pd
from history_manager import BacktestHistoryManager
from plot_utils import plot_price_and_signals, plot_equity_curve, plot_drawdown


def page_backtest_history():
    """回测历史页面"""
    st.header("📚 回测历史")
    
    # 初始化历史管理器
    history_manager = BacktestHistoryManager()
    
    # 获取所有历史
    histories = history_manager.get_all_histories()
    
    if not histories:
        st.info("暂无回测历史记录")
        return
    
    # 视图切换
    col1, col2 = st.columns([1, 4])
    with col1:
        view_mode = st.radio("视图模式", ["📋 列表", "🎴 卡片"], horizontal=True)
    
    # 筛选区域
    with st.expander("🔍 筛选条件", expanded=False):
        filter_col1, filter_col2, filter_col3, filter_col4 = st.columns(4)
        
        with filter_col1:
            filter_type = st.selectbox(
                "回测类型",
                ["全部", "single", "batch", "rotation"]
            )
        
        with filter_col2:
            all_stocks = list(set([s for h in histories for s in h.get("stocks", [])]))
            filter_stock = st.selectbox(
                "股票代码",
                ["全部"] + all_stocks
            )
        
        with filter_col3:
            all_strategies = list(set([h.get("strategy_name", "") for h in histories]))
            filter_strategy = st.selectbox(
                "策略名称",
                ["全部"] + all_strategies
            )
        
        with filter_col4:
            all_tags = list(set([tag for h in histories for tag in h.get("tags", [])]))
            filter_tags = st.multiselect(
                "标签",
                all_tags
            )
    
    # 应用筛选
    filtered_histories = history_manager.filter_histories(
        backtest_type=None if filter_type == "全部" else filter_type,
        stock_code=None if filter_stock == "全部" else filter_stock,
        strategy_name=None if filter_strategy == "全部" else filter_strategy,
        tags=filter_tags if filter_tags else None
    )
    
    st.markdown(f"**共找到 {len(filtered_histories)} 条记录**")
    st.markdown("---")
    
    # 列表视图
    if view_mode == "📋 列表":
        display_list_view(filtered_histories, history_manager)
    # 卡片视图
    else:
        display_card_view(filtered_histories, history_manager)


def display_list_view(histories, history_manager):
    """列表视图"""
    if not histories:
        st.info("没有符合条件的记录")
        return
    
    # 转换为DataFrame
    df_data = []
    for h in histories:
        metrics = h.get("metrics_summary", {})
        df_data.append({
            "ID": h.get("id", "")[:8],
            "名称": h.get("name", ""),
            "类型": h.get("backtest_type", ""),
            "创建时间": h.get("created_at", ""),
            "策略": h.get("strategy_name", ""),
            "股票": ", ".join(h.get("stock_names", [])[:2]),
            "收益率": f"{metrics.get('total_return', 0)*100:.2f}%",
            "夏普比率": f"{metrics.get('夏普比率', 0):.2f}",
            "最大回撤": f"{metrics.get('最大回撤', 0)*100:.2f}%",
            "标签": ", ".join(h.get("tags", [])),
        })
    
    df = pd.DataFrame(df_data)
    
    # 选择行
    selected_indices = st.dataframe(
        df,
        use_container_width=True,
        hide_index=True,
        on_select="rerun",
        selection_mode="single-row"
    )
    
    # 获取选中的历史ID
    if selected_indices and hasattr(selected_indices, 'selection') and selected_indices.selection.rows:
        selected_idx = selected_indices.selection.rows[0]
        selected_history_id = histories[selected_idx].get("id")
        
        # 显示详情
        st.markdown("---")
        show_history_detail(selected_history_id, history_manager)


def display_card_view(histories, history_manager):
    """卡片视图"""
    if not histories:
        st.info("没有符合条件的记录")
        return
    
    # 检查是否有需要显示详情的记录
    show_detail_id = None
    for h in histories:
        history_id = h.get('id')
        if st.session_state.get(f"show_detail_{history_id}", False):
            show_detail_id = history_id
            break
    
    # 如果有详情要显示，显示详情页面
    if show_detail_id:
        # 返回按钮
        if st.button("← 返回列表"):
            st.session_state[f"show_detail_{show_detail_id}"] = False
            st.rerun()
        
        st.markdown("---")
        show_history_detail(show_detail_id, history_manager)
        return
    
    # 否则显示卡片列表
    # 每行显示2个卡片
    for i in range(0, len(histories), 2):
        cols = st.columns(2)
        
        for j, col in enumerate(cols):
            idx = i + j
            if idx >= len(histories):
                break
            
            h = histories[idx]
            with col:
                display_history_card(h, history_manager)


def display_history_card(history, history_manager):
    """显示单个历史卡片"""
    metrics = history.get("metrics_summary", {})
    
    with st.container(border=True):
        # 标题行
        col1, col2 = st.columns([3, 1])
        with col1:
            st.subheader(history.get("name", "未命名"))
        with col2:
            if st.button("查看详情", key=f"view_{history.get('id')}", use_container_width=True):
                st.session_state[f"show_detail_{history.get('id')}"] = True
                st.rerun()
        
        # 基本信息
        st.caption(f"🕒 {history.get('created_at', '')}")
        st.caption(f"📊 {history.get('backtest_type', '')} | {history.get('strategy_name', '')}")
        st.caption(f"📈 {', '.join(history.get('stock_names', [])[:2])}")
        
        # 关键指标
        metric_col1, metric_col2, metric_col3 = st.columns(3)
        with metric_col1:
            st.metric("收益率", f"{metrics.get('total_return', 0)*100:.2f}%")
        with metric_col2:
            st.metric("夏普", f"{metrics.get('夏普比率', 0):.2f}")
        with metric_col3:
            st.metric("回撤", f"{metrics.get('最大回撤', 0)*100:.2f}%")
        
        # 标签和操作
        if history.get("tags"):
            st.caption(f"🏷️ {', '.join(history.get('tags', []))}")


def show_history_detail(history_id, history_manager):
    """显示历史详情"""
    # 加载完整历史
    history = history_manager.load_history(history_id)
    
    if not history:
        st.error("加载历史记录失败")
        return
    
    st.subheader(f"📄 {history.get('name', '未命名')}")
    
    # 操作按钮
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        if st.button("🗑️ 删除", key=f"del_{history_id}"):
            if history_manager.delete_history(history_id):
                st.success("删除成功")
                st.rerun()
    
    with col2:
        if st.button("✏️ 编辑", key=f"edit_{history_id}"):
            st.session_state[f"editing_{history_id}"] = True
    
    # 编辑表单
    if st.session_state.get(f"editing_{history_id}", False):
        with st.form(f"edit_form_{history_id}"):
            new_name = st.text_input("名称", value=history.get("name", ""))
            new_tags = st.text_input("标签（逗号分隔）", value=", ".join(history.get("tags", [])))
            new_notes = st.text_area("备注", value=history.get("notes", ""))
            
            submitted = st.form_submit_button("保存")
            if submitted:
                tags_list = [t.strip() for t in new_tags.split(",") if t.strip()]
                if history_manager.update_history(history_id, name=new_name, tags=tags_list, notes=new_notes):
                    st.success("更新成功")
                    st.session_state[f"editing_{history_id}"] = False
                    st.rerun()
    
    # 显示配置信息
    tab1, tab2, tab3, tab4 = st.tabs(["📊 性能指标", "📈 图表分析", "⚙️ 配置信息", "📝 备注"])
    
    with tab1:
        # 性能指标
        results = history.get("results", {})
        metrics = results.get("metrics", {})
        
        if isinstance(metrics, dict):
            metric_col1, metric_col2, metric_col3, metric_col4 = st.columns(4)
            
            with metric_col1:
                st.metric("总收益率", metrics.get("总收益率", "N/A"))
                st.metric("年化收益率", metrics.get("年化收益率", "N/A"))
            
            with metric_col2:
                st.metric("夏普比率", metrics.get("夏普比率", "N/A"))
                st.metric("Calmar比率", metrics.get("Calmar比率", "N/A"))
            
            with metric_col3:
                st.metric("最大回撤", metrics.get("最大回撤", "N/A"))
                st.metric("年化波动率", metrics.get("年化波动率", "N/A"))
            
            with metric_col4:
                st.metric("胜率", metrics.get("胜率", "N/A"))
                st.metric("交易次数", metrics.get("交易次数", "N/A"))
    
    with tab2:
        # 图表
        results = history.get("results", {})
        equity_curve_data = results.get("equity_curve", [])
        
        if equity_curve_data:
            equity_df = pd.DataFrame(equity_curve_data)
            if 'date' in equity_df.columns:
                equity_df['date'] = pd.to_datetime(equity_df['date'])
            
            initial_capital = results.get("initial_capital", 100000)
            
            chart_tab1, chart_tab2 = st.tabs(["💰 资金曲线", "📉 回撤分析"])
            
            with chart_tab1:
                st.plotly_chart(
                    plot_equity_curve(equity_df, initial_capital),
                    use_container_width=True
                )
            
            with chart_tab2:
                st.plotly_chart(
                    plot_drawdown(equity_df),
                    use_container_width=True
                )
    
    with tab3:
        # 配置信息
        col1, col2 = st.columns(2)
        
        with col1:
            st.write("**回测配置**")
            config = history.get("backtest_config", {})
            st.json(config)
        
        with col2:
            st.write("**策略配置**")
            strategy = history.get("strategy", {})
            st.json({
                "名称": strategy.get("name", ""),
                "类名": strategy.get("class_name", ""),
                "参数": strategy.get("parameters", {})
            })
        
        # 策略代码
        if st.checkbox("显示策略代码"):
            strategy_md5 = strategy.get("md5", "")
            code = history_manager.get_strategy_code(strategy_md5)
            if code:
                st.code(code, language="python")
    
    with tab4:
        # 备注
        notes = history.get("notes", "")
        if notes:
            st.write(notes)
        else:
            st.info("暂无备注")
