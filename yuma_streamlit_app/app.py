"""Yuma County agriculture and Colorado River canal water.

Interactive Streamlit dashboard for the Intro to Data Science final project.
Data: USDA NASS (Census of Agriculture 2017/2022, annual Survey 2015-2025) and
USGS discharge measurements for the Yuma Main Canal (site 09525500).
"""
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
from plotly.subplots import make_subplots
import streamlit as st

DATA = Path(__file__).parent / "data"
WATER = "#4FB3D9"   # canal flow
CROP = "#8DC152"    # crop acres and vegetables
MUTED = "#7F8F99"
INK = "#E6EDEF"

st.set_page_config(page_title="Yuma agriculture and canal water", layout="wide")


@st.cache_data
def load_data():
    annual = pd.read_csv(DATA / "yuma_annual_combined.csv")
    sales = pd.read_csv(DATA / "yuma_sales_by_category.csv")
    sales["year_label"] = sales["year"].astype(str)
    return annual, sales


def money(v):
    return f"${v / 1e9:.2f}B" if v >= 1e9 else f"${v / 1e6:,.1f}M"


def pct_change(new, old):
    return f"{(new - old) / old * 100:+.1f}% vs 2017"


annual, sales = load_data()

st.sidebar.header("Yuma agriculture and canal water")
page = st.sidebar.radio(
    "Page", ["Ag overview", "Water and irrigation", "About the data"]
)

# ---------------------------------------------------------------- Ag overview
if page == "Ag overview":
    st.title("What Yuma County grows, and what it earns")
    st.write(
        "Vegetables dominate Yuma County farm sales. The Census of Agriculture "
        "is taken every five years, so this page compares 2017 and 2022."
    )

    choice = st.radio("Census year", ["2017", "2022", "Both"], index=1, horizontal=True)
    years = [2017, 2022] if choice == "Both" else [int(choice)]

    def veg_stats(y):
        row = annual.loc[annual["year"] == y].iloc[0]
        s = sales[sales["year"] == y]
        veg = s.loc[s["sales_category"] == "Vegetables", "sales_usd"].iloc[0]
        return veg, row["vegetable_acres_harvested"], veg / s["sales_usd"].sum()

    c1, c2, c3 = st.columns(3)
    if choice == "Both":
        v17, a17, sh17 = veg_stats(2017)
        v22, a22, sh22 = veg_stats(2022)
        c1.metric("Vegetable sales, 2022", money(v22), pct_change(v22, v17))
        c2.metric("Vegetable acres harvested, 2022", f"{a22:,.0f}", pct_change(a22, a17))
        c3.metric(
            "Vegetable share of crop sales, 2022",
            f"{sh22:.0%}",
            f"{(sh22 - sh17) * 100:+.1f} points vs 2017",
        )
    else:
        v, a, sh = veg_stats(years[0])
        c1.metric(f"Vegetable sales, {years[0]}", money(v))
        c2.metric(f"Vegetable acres harvested, {years[0]}", f"{a:,.0f}")
        c3.metric(f"Vegetable share of crop sales, {years[0]}", f"{sh:.0%}")

    d = sales[sales["year"].isin(years)].copy()
    d["sales_label"] = d["sales_usd"].map(money)
    colors = {c: MUTED for c in d["sales_category"].unique()}
    colors["Vegetables"] = CROP

    left, right = st.columns([3, 2])
    with left:
        st.subheader("Sales by crop category")
        fig = px.treemap(
            d,
            path=["year_label", "sales_category"],
            values="sales_usd",
            color="sales_category",
            color_discrete_map=colors,
            custom_data=["sales_label"],
        )
        fig.update_traces(
            texttemplate="%{label}<br>%{customdata[0]}",
            hovertemplate="%{label}: %{customdata[0]}<extra></extra>",
        )
        fig.update_layout(margin=dict(t=10, l=0, r=0, b=0), height=420)
        st.plotly_chart(fig, width="stretch")
    with right:
        st.subheader("Everything except vegetables")
        nv = d[d["sales_category"] != "Vegetables"]
        fig2 = px.bar(
            nv,
            x=nv["sales_usd"] / 1e6,
            y="sales_category",
            color="year_label",
            barmode="group",
            orientation="h",
            labels={"x": "Sales ($ millions)", "sales_category": "", "year_label": "Year"},
            color_discrete_sequence=[MUTED, WATER],
        )
        fig2.update_layout(margin=dict(t=10, l=0, r=0, b=0), height=420,
                           legend=dict(orientation="h", y=1.08))
        fig2.update_yaxes(autorange="reversed")
        st.plotly_chart(fig2, width="stretch")

    st.caption(
        "Source: USDA NASS Census of Agriculture, Yuma County, AZ. Vegetable sales "
        "include seeds and transplants. Categories shown are the five that do not "
        "overlap (Grain already contains wheat, corn and barley)."
    )

# ------------------------------------------------------- Water and irrigation
elif page == "Water and irrigation":
    st.title("Canal flow and crop acres, year by year")

    season = st.sidebar.radio("Season", ["Winter (Nov-Mar)", "Summer (Apr-Oct)"])
    yr_min, yr_max = st.sidebar.slider("Years", 2015, 2025, (2015, 2025))
    min_reads = st.sidebar.slider("Minimum canal readings per season", 1, 6, 1)
    show_range = st.sidebar.checkbox("Show lowest and highest reading", value=True)

    if season.startswith("Winter"):
        cfg = dict(
            flow="avg_winter_flow_cfs", reads="winter_readings",
            lo="min_winter_flow_cfs", hi="max_winter_flow_cfs",
            acres="durum_wheat_acres_harvested", crop="Durum wheat acres harvested",
            note="Durum wheat is planted in fall and harvested in spring, so each "
                 "year is paired with the winter before it (for example 2023 with 2022-2023).",
        )
    else:
        cfg = dict(
            flow="avg_summer_flow_cfs", reads="summer_readings",
            lo="min_summer_flow_cfs", hi="max_summer_flow_cfs",
            acres="upland_cotton_acres_harvested", crop="Upland cotton acres harvested",
            note="Cotton is a summer crop, so each year is paired with canal flow "
                 "from April to October of the same year.",
        )

    d = annual[(annual["year"].between(yr_min, yr_max)) & (annual[cfg["reads"]] >= min_reads)].copy()
    d["flow"] = d[cfg["flow"]]
    d["acres"] = d[cfg["acres"]]
    d["reads"] = d[cfg["reads"]]

    both = d.dropna(subset=["acres", "flow"])
    r = np.corrcoef(both["flow"], both["acres"])[0, 1] if len(both) >= 3 else np.nan

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Seasons shown", len(d))
    k2.metric("Average canal flow", f"{d['flow'].mean():,.0f} cfs" if len(d) else "n/a")
    k3.metric(f"Average {cfg['crop'].split(' acres')[0].lower()} acres",
              f"{d['acres'].mean():,.0f}" if d["acres"].notna().any() else "n/a")
    k4.metric("Correlation (flow vs acres)", f"{r:.2f}" if not np.isnan(r) else "n/a",
              f"{len(both)} years with both" if len(both) else None, delta_color="off")

    if len(d) == 0:
        st.warning("No seasons match these filters. Lower the minimum readings or widen the years.")
    else:
        fig = make_subplots(specs=[[{"secondary_y": True}]])
        fig.add_bar(
            x=d["year"], y=d["acres"], name=cfg["crop"], marker_color=CROP,
            hovertemplate="%{x}: %{y:,.0f} acres<extra></extra>", secondary_y=False,
        )
        err = None
        if show_range:
            err = dict(
                type="data", symmetric=False,
                array=(d[cfg["hi"]] - d["flow"]).tolist(),
                arrayminus=(d["flow"] - d[cfg["lo"]]).tolist(),
                color=WATER, thickness=1, width=4,
            )
        fig.add_scatter(
            x=d["year"], y=d["flow"], mode="lines+markers", name="Average canal flow (cfs)",
            line=dict(color=WATER, width=3), marker=dict(size=9), error_y=err,
            customdata=d[["reads"]].values,
            hovertemplate="%{x}: %{y:,.0f} cfs average from %{customdata[0]} readings<extra></extra>",
            secondary_y=True,
        )
        fig.update_yaxes(title_text=cfg["crop"], secondary_y=False, rangemode="tozero")
        fig.update_yaxes(title_text="Canal flow (cfs)", secondary_y=True, rangemode="tozero",
                         showgrid=False)
        fig.update_xaxes(dtick=1, title_text="Year")
        fig.update_yaxes(gridcolor="#2A3D46", secondary_y=False)
        fig.update_layout(height=470, margin=dict(t=30, l=0, r=0, b=0),
                          legend=dict(orientation="h", y=1.1), bargap=0.35)
        st.plotly_chart(fig, width="stretch")

        missing = d.loc[d["acres"].isna(), "year"].tolist()
        msgs = [cfg["note"]]
        if missing:
            msgs.append("No acreage was published for " + ", ".join(map(str, missing)) +
                        ", so those years show a flow point but no bar.")
        st.caption(" ".join(msgs))

        if not np.isnan(r):
            if len(both) < 8:
                strength = "too few years to call this a relationship"
            elif abs(r) < 0.3:
                strength = "little to no linear relationship"
            else:
                strength = "a visible linear relationship"
            st.info(
                f"With {len(both)} years of data, r = {r:.2f}: {strength}. "
                "Canal flow is based on spot measurements, and acreage depends on prices, "
                "crop rotation and water programs as well as water."
            )

    with st.expander("Data behind this chart"):
        show = d[["year", "winter_season", "reads", "flow", "acres"]].rename(columns={
            "winter_season": "winter season", "reads": "canal readings",
            "flow": "avg flow (cfs)", "acres": "crop acres"})
        if not season.startswith("Winter"):
            show = show.drop(columns=["winter season"])
        st.dataframe(show, width="stretch", hide_index=True)

# ------------------------------------------------------------- About the data
else:
    st.title("About the data")
    st.markdown(
        """
**Question.** How do crop acreage and sales in Yuma County line up with water
flowing through the Yuma Main Canal? Intended audience: local farmers, ag planners,
water district members and residents curious about regional water stability.

**Sources**
- USDA NASS Quick Stats, Yuma County, AZ: Census of Agriculture (2017, 2022) and the
  annual Survey (2015-2025) for durum wheat, upland cotton and alfalfa hay.
- USGS site 09525500, Yuma Main Canal below Colorado River Siphon: 88 discharge
  measurements (cfs), February 2015 to December 2025.

**Preparation**
- Converted USDA values from text to numbers and kept withheld `(D)` values as blanks.
- Kept only the sales categories that do not overlap (Grain already includes wheat,
  corn and barley).
- Grouped canal readings into winter (Nov-Mar) and summer (Apr-Oct) seasons and averaged
  them, keeping the number of readings and the lowest and highest values.
- Matched durum wheat (fall planted, spring harvested) to the winter before its harvest year.

**Limitations**
- County-level vegetable data exists only for the 2017 and 2022 Census years. There is no
  annual leafy greens series, so the year-by-year comparison uses durum wheat and cotton.
- Canal flow comes from field measurements, about 8 per year, not a continuous record.
  Some seasons rest on one or two readings.
- Durum wheat acres are missing for 2019 and 2024; alfalfa hay is available only for
  2015-2018 and is not used.
- The canal gauge is one of several diversions in the Yuma area. It does not represent all
  irrigation water.
- Correlation does not show cause. Prices, rotations and conservation programs also
  drive acreage.

**Next steps.** Find an annual vegetable acreage source, add the continuous river gauge
if one covers the same years, and test more crops.
"""
    )
