"""
参数寻优历史页面
"""
import streamlit as st
import pandas as pd
from optimization_manager import OptimizationHistoryManager


def page_optimization_history():
    """参数寻优历史页面"""
    st.header("🔍 参数寻优历史")
    
    # 初始化管理器
    opt_manager = OptimizationHistoryManager()
    
    # 获取所有寻优任务
    optimizations = opt_manager.get_all_optimizations()
    
    if not optimizations:
        st.info("暂无寻优历史记录")
        return
    
    st.markdown(f"**共 {len(optimizations)} 个寻优任务**")
    st.markdown("---")
    
    # 任务列表
    for opt in optimizations:
        with st.expander(
            f"🎯 {opt.get('name', '未命名')} - {opt.get('strategy_name', '')} - {opt.get('created_at', '')}",
            expanded=False
        ):
            display_optimization_task(opt, opt_manager)


def display_optimization_task(opt_summary, opt_manager):
    """显示单个寻优任务"""
    opt_id = opt_summary.get('id')
    
    # 基本信息
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("策略", opt_summary.get('strategy_name', 'N/A'))
    with col2:
        st.metric("测试组合数", opt_summary.get('total_combinations', 0))
    with col3:
        st.metric("股票", ', '.join(opt_summary.get('stock_names', [])[:2]))
    
    # 最优参数
    st.write("**🏆 最优参数**")
    best_params = opt_summary.get('best_params', {})
    st.json(best_params)
    
    # 最优结果指标
    best_metrics = opt_summary.get('best_metrics', {})
    if best_metrics:
        metric_col1, metric_col2, metric_col3, metric_col4 = st.columns(4)
        with metric_col1:
            st.metric("收益率", f"{best_metrics.get('total_return', 0)*100:.2f}%")
        with metric_col2:
            st.metric("夏普比率", f"{best_metrics.get('夏普比率', 0):.2f}")
        with metric_col3:
            st.metric("最大回撤", f"{best_metrics.get('最大回撤', 0)*100:.2f}%")
        with metric_col4:
            st.metric("胜率", f"{best_metrics.get('胜率', 0)*100:.2f}%")
    
    # 操作按钮
    col1, col2, col3 = st.columns([1, 1, 3])
    with col1:
        if st.button("📊 查看详情", key=f"view_{opt_id}"):
            st.session_state[f"show_opt_detail_{opt_id}"] = True
            st.rerun()
    
    with col2:
        if st.button("🗑️ 删除", key=f"del_{opt_id}"):
            if opt_manager.delete_optimization(opt_id):
                st.success("删除成功")
                st.rerun()
    
    # 显示详情
    if st.session_state.get(f"show_opt_detail_{opt_id}", False):
        st.markdown("---")
        
        # 关闭详情按钮
        if st.button("收起详情", key=f"hide_{opt_id}"):
            st.session_state[f"show_opt_detail_{opt_id}"] = False
            st.rerun()
        
        # 加载完整数据
        opt_detail = opt_manager.load_optimization(opt_id)
        
        if not opt_detail:
            st.error("加载详情失败")
            return
        
        # 显示所有参数组合的结果
        st.subheader("📋 所有参数组合结果")
        
        results = opt_detail.get('results', [])
        
        if results:
            # 转换为DataFrame
            df_data = []
            for i, result in enumerate(results):
                params = result.get('params', {})
                metrics = result.get('metrics_summary', {})
                
                row = {
                    "排名": i + 1,
                    **params,  # 展开所有参数
                    "总收益率(%)": metrics.get('total_return', 0) * 100,
                    "年化收益率(%)": metrics.get('年化收益率', 0),
                    "夏普比率": metrics.get('夏普比率', 0),
                    "最大回撤(%)": metrics.get('最大回撤', 0) * 100,
                    "胜率(%)": metrics.get('胜率', 0) * 100,
                    "Calmar比率": metrics.get('Calmar比率', 0),
                    "交易次数": metrics.get('交易次数', 0)
                }
                df_data.append(row)
            
            df = pd.DataFrame(df_data)
            
            # 排序选项
            sort_col1, sort_col2 = st.columns([3, 1])
            with sort_col1:
                sort_by = st.selectbox(
                    "排序依据",
                    ["总收益率(%)", "年化收益率(%)", "夏普比率", "最大回撤(%)", "胜率(%)", "Calmar比率"],
                    key=f"sort_{opt_id}"
                )
            with sort_col2:
                sort_order = st.radio(
                    "排序",
                    ["降序", "升序"],
                    horizontal=True,
                    key=f"order_{opt_id}"
                )
            
            # 排序
            ascending = (sort_order == "升序")
            if sort_by == '最大回撤(%)':
                ascending = not ascending
            
            df_sorted = df.sort_values(by=sort_by, ascending=ascending)
            
            # 重新排名
            df_sorted['排名'] = range(1, len(df_sorted) + 1)
            
            # 格式化显示
            display_df = df_sorted.copy()
            for col in ['总收益率(%)', '年化收益率(%)', '最大回撤(%)', '胜率(%)']:
                if col in display_df.columns:
                    display_df[col] = display_df[col].apply(lambda x: f"{x:.2f}")
            
            for col in ['夏普比率', 'Calmar比率']:
                if col in display_df.columns:
                    display_df[col] = display_df[col].apply(lambda x: f"{x:.2f}")
            
            # 显示表格
            st.dataframe(
                display_df,
                use_container_width=True,
                hide_index=True,
                height=400
            )
            
            # 参数范围信息
            st.write("**参数范围**")
            param_ranges = opt_detail.get('param_ranges', {})
            st.json(param_ranges)
            
            # 备注
            notes = opt_detail.get('notes', '')
            if notes:
                st.write("**备注**")
                st.write(notes)
