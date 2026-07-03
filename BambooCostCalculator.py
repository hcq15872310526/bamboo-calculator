import streamlit as st
import pandas as pd

# ===================== 页面基础配置 =====================
st.set_page_config(page_title="鲜毛竹项目成本盈亏测算器", layout="wide")
st.title("🎋 无人机采伐+移动工作站 成本测算工具")

# 初始化会话状态（保存计算结果，防止刷新丢失）
if "calc_result" not in st.session_state:
    st.session_state.calc_result = None
if "scene_df" not in st.session_state:
    st.session_state.scene_df = None

# ===================== 默认基准参数 =====================
default_fixed = {
    "6台大疆T100无人机（含吊具）": 348000,
    "7块备用重载电池": 45500,
    "无人机充电/存放配套": 32000,
    "自动采伐装置成套": 128000,
    "移动自动化工作站整套": 536000,
    "2台四驱农用转运车": 72000,
    "设备运输、安装调试、培训备件": 85000
}

default_var_daily = {
    "飞手日工资": 200,
    "工作站巡检操作工日薪": 180,
    "工作站柴油机组日燃油费": 825,
    "设备日均维保耗材摊销": 150,
    "场内农用车台班费(2台)": 1600,
    "竹片半挂日运费": 1400,
    "竹枝4.2米轻卡日运费": 650,
    "竹叶4.2米轻卡日运费": 650
}

default_base = {
    "折旧年限(年)": 5,
    "年开工天数": 300,
    "日产量(吨)": 24,
    "鲜竹销售单价(元/吨)": 320
}

# ===================== 统一表单：所有参数输入区 =====================
with st.form("input_form", clear_on_submit=False):
    tab1, tab2, tab3 = st.tabs(["1.固定资产投资", "2.每日可变运营成本", "3.产能盈利基础参数"])
    with tab1:
        st.subheader("一次性设备采购投入，可全部修改")
        fixed_input = {}
        for name, val in default_fixed.items():
            fixed_input[name] = st.number_input(f"{name}", value=val, min_value=0, step=1000)
    with tab2:
        st.subheader("每日人工、燃油、转运运费支出")
        var_input = {}
        for name, val in default_var_daily.items():
            var_input[name] = st.number_input(f"{name}", value=val, min_value=0, step=50)
    with tab3:
        col_a, col_b = st.columns(2)
        with col_a:
            dep_year = st.number_input("折旧年限(年)", value=default_base["折旧年限(年)"], min_value=1)
            work_year_days = st.number_input("年开工天数", value=default_base["年开工天数"], min_value=1)
        with col_b:
            daily_t = st.number_input("日产量(吨)", value=default_base["日产量(吨)"], min_value=1)
            sell_price = st.number_input("鲜竹销售单价(元/吨)", value=default_base["鲜竹销售单价(元/吨)"], min_value=0)

    # 核心触发按钮：只有点击才计算
    submit_btn = st.form_submit_button("✅ 开始测算成本与盈亏", type="primary")

# ===================== 计算逻辑（仅点击按钮后执行） =====================
if submit_btn:
    with st.spinner("正在计算全套成本、盈亏平衡点、多场景对比..."):
        # 1.固定资产汇总
        total_fixed = sum(fixed_input.values())
        # 2.日可变成本汇总
        sum_var_day = sum(var_input.values())
        # 3.基础折旧计算
        total_life_days = dep_year * work_year_days
        daily_dep = total_fixed / total_life_days
        day_total_cost = sum_var_day + daily_dep
        cost_per_t = day_total_cost / daily_t
        # 4.营收利润
        daily_revenue = daily_t * sell_price
        daily_profit = daily_revenue - day_total_cost
        # 5.保本产量
        var_per_t = sum_var_day / daily_t
        if sell_price - var_per_t <= 0:
            break_t = float("inf")
        else:
            break_t = daily_dep / (sell_price - var_per_t)
        # 6.回本天数
        if daily_profit <= 0:
            break_day = float("inf")
        else:
            break_day = total_fixed / daily_profit

        # 保存基础计算结果到会话
        st.session_state.calc_result = {
            "total_fixed": total_fixed,
            "sum_var_day": sum_var_day,
            "daily_dep": daily_dep,
            "day_total_cost": day_total_cost,
            "cost_per_t": cost_per_t,
            "daily_revenue": daily_revenue,
            "daily_profit": daily_profit,
            "break_t": break_t,
            "break_day": break_day,
            "dep_year": dep_year,
            "work_year_days": work_year_days,
            "daily_t": daily_t,
            "sell_price": sell_price
        }

        # 7.多场景批量测算表
        scene_list = [
            {"name": "基准方案", "t": 24, "price": 320, "dep": 5},
            {"name": "提价至350元/吨", "t": 24, "price": 350, "dep": 5},
            {"name": "扩产日产30吨", "t": 30, "price": 320, "dep": 5},
            {"name": "折旧6年", "t": 24, "price": 320, "dep": 6},
            {"name": "低价290元/吨", "t": 24, "price": 290, "dep": 5},
        ]
        scene_rows = []
        for s in scene_list:
            s_dep = s["dep"]
            s_t = s["t"]
            s_price = s["price"]
            s_dep_day = total_fixed / (s_dep * work_year_days)
            s_total_day_cost = sum_var_day + s_dep_day
            s_t_cost = s_total_day_cost / s_t
            s_rev = s_t * s_price
            s_pro = s_rev - s_total_day_cost
            if s_pro <= 0:
                s_back = "永久亏损"
            else:
                s_back_d = total_fixed / s_pro
                s_back = f"{s_back_d:.1f}天"
            scene_rows.append({
                "场景名称": s["name"],
                "日产量(t)": s_t,
                "售价(元/t)": s_price,
                "日综合总成本(元)": round(s_total_day_cost,2),
                "单位吨成本(元)": round(s_t_cost,2),
                "日净利润(元)": round(s_pro,2),
                "静态回本周期": s_back
            })
        st.session_state.scene_df = pd.DataFrame(scene_rows)

# ===================== 展示计算结果（有结果才显示） =====================
if st.session_state.calc_result is not None:
    res = st.session_state.calc_result
    st.divider()
    st.header("📊 测算结果汇总报表")

    # 1.总投资与折旧
    c1, c2 = st.columns(2)
    with c1:
        st.metric("总固定资产投资", f"{res['total_fixed']:,.2f} 元")
        st.metric("每日可变运营总成本", f"{res['sum_var_day']:,.2f} 元/天")
    with c2:
        st.metric("日均设备折旧摊销", f"{res['daily_dep']:,.2f} 元/天")
        st.metric("每日综合总成本(可变+折旧)", f"{res['day_total_cost']:,.2f} 元/天")

    # 2.吨成本、营收、利润、保本
    st.divider()
    c3, c4, c5 = st.columns(3)
    with c3:
        st.metric("鲜竹综合单位成本", f"{res['cost_per_t']:,.2f} 元/吨")
    with c4:
        st.metric("每日销售收入", f"{res['daily_revenue']:,.2f} 元/天")
    with c5:
        st.metric("每日净利润", f"{res['daily_profit']:,.2f} 元/天")

    # 保本、回本说明
    st.subheader("盈亏平衡点说明")
    if res["break_t"] == float("inf"):
        st.error("当前售价不足以覆盖单位可变成本，无论产量多少持续亏损，无法保本")
    else:
        st.info(f"保本最低日产量：{res['break_t']:.2f} 吨/天")

    if res["break_day"] == float("inf"):
        st.error("每日净利润为负，项目永久亏损，无回本周期")
    else:
        back_year = res["break_day"] / res["work_year_days"]
        st.success(f"静态回本生产天数：{res['break_day']:.1f} 天，折合 {back_year:.2f} 年")

    # 内置全部计算公式
    st.divider()
    st.subheader("📐 全套计算逻辑公式")
    formula_text = """
    1. 总固定资产投资 = 所有设备分项金额求和
    2. 日均折旧 = 总固投 ÷ (折旧年限 × 年开工天数)
    3. 日可变总成本 = 人工/燃油/运费等每日支出总和
    4. 日综合总成本 = 日可变成本 + 日均设备折旧
    5. 单位吨综合成本 = 每日综合总成本 ÷ 日产量
    6. 日销售收入 = 日产量 × 鲜竹销售单价
    7. 日净利润 = 日销售收入 − 每日综合总成本
    8. 保本最低日产量 = 日均折旧 ÷ (售价 − 单位可变成本)
    9. 静态回本天数 = 总固定资产投资 ÷ 每日净利润（盈利状态有效）
    """
    st.code(formula_text, language="text")

    # 多场景对比表格
    st.divider()
    st.header("📈 多经营方案盈亏对比表")
    st.dataframe(st.session_state.scene_df, use_container_width=True)

# ===================== 侧边栏使用说明 =====================
st.sidebar.header("📖 使用操作指南")
st.sidebar.markdown("""
1. 在上方表单切换3个标签页，自由修改所有投资、运费、产能、售价参数；
2. 修改完成后，**必须点击【开始测算成本与盈亏】按钮**才会执行计算；
3. 不点击按钮，页面不会自动刷新、不会重新计算；
4. 测算结果会保存，修改参数后重新点按钮即可更新报表；
5. 底部自动输出全套计算公式、盈亏平衡点、5套经营方案对比。
""")