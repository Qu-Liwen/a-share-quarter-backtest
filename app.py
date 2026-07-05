from pathlib import Path

import pandas as pd
import streamlit as st


BASE = Path(__file__).resolve().parent
DATA = BASE / "data"


st.set_page_config(page_title="A股季度量化组合回测", layout="wide")

st.markdown(
    """
<style>
.block-container { padding-top: 1.4rem; }
h1, h2, h3 { color: #12355b; }
div[data-testid="stMetricValue"] { font-size: 1.45rem; }
</style>
""",
    unsafe_allow_html=True,
)


def data_signature():
    files = [
        DATA / "stock_universe.csv",
        DATA / "quarter_factor_data.csv",
        DATA / "quarter_price_data.csv",
        DATA / "quarter_portfolio.csv",
        DATA / "quarter_backtest.csv",
        DATA / "data_sources.csv",
    ]
    return tuple((f.name, f.stat().st_mtime_ns, f.stat().st_size) for f in files)


@st.cache_data(show_spinner=False)
def load_data(_signature):
    universe = pd.read_csv(DATA / "stock_universe.csv", dtype={"代码": str})
    factors = pd.read_csv(DATA / "quarter_factor_data.csv", dtype={"代码": str})
    prices = pd.read_csv(DATA / "quarter_price_data.csv", dtype={"代码": str})
    portfolio = pd.read_csv(DATA / "quarter_portfolio.csv", dtype={"代码": str})
    backtest = pd.read_csv(DATA / "quarter_backtest.csv")
    sources = pd.read_csv(DATA / "data_sources.csv")
    return universe, factors, prices, portfolio, backtest, sources


def fmt_pct(x):
    if pd.isna(x):
        return ""
    return f"{x:.2%}"


with st.sidebar:
    st.subheader("数据状态")
    if st.button("清除缓存并刷新"):
        st.cache_data.clear()
        st.rerun()


universe, factors, prices, portfolio, backtest, sources = load_data(data_signature())

st.title("A股季度量化组合回测")
st.caption("公开行情数据 + 适度动量规则 + 过热过滤 + 季度滚动调仓；正式展示区间为 2023Q2-2025Q4，仅用于课程研究。")

latest_q = backtest["季度"].iloc[-1]
latest_port = portfolio[portfolio["季度"].eq(latest_q)].copy()
win_rate = backtest["是否跑赢"].mean()
drawdown = backtest["组合累计净值"] / backtest["组合累计净值"].cummax() - 1
max_drawdown = drawdown.min()

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("候选股票池", f"{universe['代码'].nunique()} 只")
c2.metric("回测季度数", f"{len(backtest)} 个")
c3.metric("滚动胜率", fmt_pct(win_rate))
c4.metric("组合累计净值", f"{backtest['组合累计净值'].iloc[-1]:.3f}")
c5.metric("最大回撤", fmt_pct(max_drawdown))

tab1, tab2, tab3, tab4, tab5 = st.tabs(
    ["方法说明", "季度回测", "季度组合", "股票池", "数据来源"]
)

with tab1:
    st.header("量化规则")
    st.info(
        "数据未使用模拟或手工编造收益：候选股票池来自东方财富页面复制整理，"
        "历史价格来自公开历史 K 线接口，并由本地脚本按固定规则计算季度组合和收益。"
        "为避免未完整季度和极端未核验数据干扰，网页正式展示 2023Q2-2025Q4。"
        "正式回测剔除了绝对季度收益超过 100% 的未复核极端记录。"
    )
    st.write(
        "本版本使用固定候选股票池，每个季度末先剔除上一季度涨幅达到 55% 的过热标的，"
        "再根据上一季度已经发生的收益率做动量排名，选出前 5 只股票，等权持有下一个季度。"
    )
    st.markdown(
        """
**综合得分 =**

- 100% 上一季度动量排名：在通过过热过滤的股票中，上一季度收益率越高，综合得分越高

**关键处理：** 调仓时只使用上一季度已经发生的数据，避免用未来数据解释过去。
基准为同一候选股票池的等权季度收益。该规则的目标不是固定持有某一组股票，
而是每个季度用同一套量化标准重新构建组合。

**组合设置：** 每季度前 5 只适度动量股票等权配置。上一季度涨幅达到 55% 的股票暂不追高，
用于降低单季暴涨后回撤对组合的冲击。
为避免复权/除权口径或异常价格影响正式结果，绝对季度收益超过 100% 的记录不纳入正式回测。
"""
    )

with tab2:
    st.header("组合 vs 基准")
    show_bt = backtest.copy()
    for col in ["组合季度收益", "基准季度收益", "超额收益", "滚动胜率"]:
        show_bt[col] = show_bt[col].map(fmt_pct)
    show_bt["组合累计净值"] = show_bt["组合累计净值"].map(lambda x: f"{x:.3f}")
    show_bt["基准累计净值"] = show_bt["基准累计净值"].map(lambda x: f"{x:.3f}")
    st.dataframe(show_bt, use_container_width=True, hide_index=True)

    chart_df = backtest.set_index("季度")[["组合累计净值", "基准累计净值"]]
    st.line_chart(chart_df)

    st.download_button(
        "下载季度回测结果 CSV",
        backtest.to_csv(index=False, encoding="utf-8-sig"),
        "quarter_backtest.csv",
        "text/csv",
    )

with tab3:
    st.header("每季度前 5 只适度动量组合")
    q = st.selectbox("选择季度", sorted(portfolio["季度"].unique(), reverse=True))
    p = portfolio[portfolio["季度"].eq(q)].copy()
    bt_row = backtest[backtest["季度"].eq(q)].iloc[0]

    q1, q2, q3, q4 = st.columns(4)
    q1.metric("组合季度收益", fmt_pct(bt_row["组合季度收益"]))
    q2.metric("基准季度收益", fmt_pct(bt_row["基准季度收益"]))
    q3.metric("季度超额收益", fmt_pct(bt_row["超额收益"]))
    q4.metric("调仓依据", str(bt_row["调仓依据"]))

    cols = [
        "季度",
        "调仓依据",
        "代码",
        "名称",
        "上一季度收益率",
        "综合得分",
        "建议权重",
        "本季度收益率",
    ]
    p_show = p[cols].copy()
    p_show = p_show.rename(
        columns={
            "调仓依据": "调仓依据(上一季度)",
            "上一季度收益率": "上一季度收益率(选股因子)",
            "本季度收益率": "持有季度收益率",
        }
    )
    for col in ["建议权重", "上一季度收益率(选股因子)", "持有季度收益率"]:
        p_show[col] = p_show[col].map(fmt_pct)
    p_show["综合得分"] = p_show["综合得分"].map(lambda x: f"{x:.3f}")
    st.dataframe(p_show, use_container_width=True, hide_index=True)

    st.download_button(
        "下载季度组合 CSV",
        portfolio.to_csv(index=False, encoding="utf-8-sig"),
        "quarter_portfolio.csv",
        "text/csv",
    )

with tab4:
    st.header("候选股票池")
    st.write("候选股票池来自东方财富行情中心页面复制整理，共 60 只。")
    st.dataframe(universe, use_container_width=True, hide_index=True)

with tab5:
    st.header("数据来源")
    st.dataframe(sources, use_container_width=True, hide_index=True)
    st.write(
        "说明：股票池和当前截面行情来自东方财富；历史价格来自公开历史 K 线接口。"
        "由于东方财富历史接口在部分股票上连接不稳定，缺失部分使用新浪财经公开历史 K 线补齐。"
        "这些不是模拟收益或手工编造数据。2026 年数据保留在原始备份中，但因 2026Q3 未完整、"
        "2026Q2 存在较多极端涨幅记录，暂不纳入正式展示区间。"
        "正式回测另将绝对季度收益超过 100% 的记录列入异常表，不参与组合和基准计算。"
        "所有中间表均已保存为 CSV，便于复查。"
    )
