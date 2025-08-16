# app.py — Weather Data Analysis Dashboard (Streamlit)
import io
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent
FEATURES_CSV = ROOT / "outputs" / "step3" / "features.csv"
SUMMARY_BY_CITY = ROOT / "outputs" / "step4" / "summary_by_city.csv"
PRECIP_BUCKETS = ROOT / "outputs" / "step4" / "precipitation_summary_by_city.csv"
DAILY_AGG = ROOT / "outputs" / "step4" / "daily_city_aggregates.csv"
FORECAST_DIR = ROOT / "outputs" / "step7"
FORECAST_ALL = FORECAST_DIR / "forecast_all.csv"

st.set_page_config(page_title="Maharashtra Weather Dashboard", layout="wide")

# --------------------------
# Data loaders (cached)
# --------------------------
@st.cache_data
def load_features():
    df = pd.read_csv(FEATURES_CSV, parse_dates=["time", "time_local"])
    df = df.sort_values(["city", "time_local"])
    return df

@st.cache_data
def load_city_summary():
    return pd.read_csv(SUMMARY_BY_CITY) if SUMMARY_BY_CITY.exists() else None

@st.cache_data
def load_precip_buckets():
    return pd.read_csv(PRECIP_BUCKETS) if PRECIP_BUCKETS.exists() else None

@st.cache_data
def load_daily_agg():
    return pd.read_csv(DAILY_AGG) if DAILY_AGG.exists() else None

@st.cache_data
def load_forecast(city: str):
    p = FORECAST_DIR / f"forecast_{city}.csv"
    if p.exists():
        return pd.read_csv(p, parse_dates=["time", "time_local"])
    return None

@st.cache_data
def load_forecast_all():
    return pd.read_csv(FORECAST_ALL, parse_dates=["time", "time_local"]) if FORECAST_ALL.exists() else None

# --------------------------
# Page selection
# --------------------------
st.title("🌦️ Maharashtra Weather — Hourly Analysis & Forecast")
st.caption("Synthetic demo dataset you generated locally. Times in Asia/Kolkata.")

pages = ["Overview", "Compare Cities", "Downloads"]
page = st.sidebar.radio("Navigate", pages)

df = load_features()
sum_city = load_city_summary()
precip_buckets = load_precip_buckets()
daily_agg = load_daily_agg()
cities = sorted(df["city"].unique().tolist())

# --------------------------
# OVERVIEW
# --------------------------
if page == "Overview":
    city = st.sidebar.selectbox("Choose a city", cities, index=cities.index("Mumbai") if "Mumbai" in cities else 0)
    metric = st.sidebar.selectbox(
        "Metric",
        ["temp_avg_C","rain_mm","humidity_%","wind_speed_m_s","pressure_hPa","uv_index","cloud_cover_%"]
    )
    show_forecast = st.sidebar.checkbox("Overlay forecast (next 12h)", value=True)

    left, right = st.columns([2,1], gap="large")

    with left:
        st.subheader(f"Hourly {metric} — {city}")
        city_hist = df[df["city"] == city].copy()

        fig = plt.figure(figsize=(10, 4))
        plt.plot(city_hist["time_local"], city_hist[metric], label="Actual")
        plt.xlabel("Local Time")
        plt.ylabel(metric)
        plt.grid(True, alpha=0.3)
        plt.tight_layout()

        if show_forecast:
            fc = load_forecast(city)
            if fc is not None:
                # map humidity/cloud names if forecast file uses *_pct
                ycol = metric
                if metric == "humidity_%":
                    ycol = "humidity_%" if "humidity_%" in fc.columns else ("humidity_pct" if "humidity_pct" in fc.columns else None)
                if metric == "cloud_cover_%":
                    ycol = "cloud_cover_%" if "cloud_cover_%" in fc.columns else ("cloud_cover_pct" if "cloud_cover_pct" in fc.columns else None)
                if ycol and ycol in fc.columns:
                    plt.plot(fc["time_local"], fc[ycol], linestyle="--", label="Forecast")
            else:
                st.info(f"No forecast found for {city}. Run step 7 to generate.")

        plt.legend()
        st.pyplot(fig)

        # quick rainfall bar for context
        st.write(" ")
        st.subheader("Total precipitation (last 24h) by city")
        rain_by_city = df.groupby("city")["precipitation_mm"].sum().sort_values(ascending=False)
        fig2 = plt.figure(figsize=(8, 4))
        rain_by_city.plot(kind="bar")
        plt.ylabel("mm")
        plt.tight_layout()
        st.pyplot(fig2)

    with right:
        st.subheader("City snapshot")
        last_row = city_hist.sort_values("time_local").iloc[-1]
        k1, k2, k3 = st.columns(3)
        k1.metric("Temp Avg (°C)", f"{last_row['temp_avg_C']:.1f}")
        k2.metric("Humidity (%)", f"{last_row['humidity_%']:.0f}")
        k3.metric("Wind (m/s)", f"{last_row['wind_speed_m_s']:.1f}")

        k4, k5, k6 = st.columns(3)
        k4.metric("Pressure (hPa)", f"{last_row['pressure_hPa']:.1f}")
        k5.metric("Rain (mm)", f"{last_row['rain_mm']:.2f}")
        k6.metric("UV Index", f"{last_row['uv_index']:.1f}")

        if sum_city is not None:
            st.write("—")
            st.write("**City aggregates**")
            row = sum_city[sum_city["city"] == city]
            if not row.empty:
                st.dataframe(row.reset_index(drop=True), use_container_width=True)

    st.divider()
    st.subheader("Raw data (filtered)")
    st.dataframe(df[df["city"] == city].sort_values("time_local").reset_index(drop=True), use_container_width=True)

# --------------------------
# COMPARE CITIES
# --------------------------
elif page == "Compare Cities":
    st.subheader("Compare metrics across cities")
    metric = st.selectbox(
        "Metric",
        ["temp_avg_C","rain_mm","humidity_%","wind_speed_m_s","pressure_hPa","uv_index","cloud_cover_%"],
        index=0
    )
    sel = st.multiselect("Pick cities to compare", options=cities, default=["Mumbai","Pune","Nagpur"][: min(3, len(cities))])
    if not sel:
        st.warning("Select at least one city.")
    else:
        # time range selector (use the full range of your data)
        col_a, col_b = st.columns(2)
        full_start = df["time_local"].min()
        full_end = df["time_local"].max()
        start = col_a.date_input("Start date", full_start.date())
        end = col_b.date_input("End date", full_end.date())
        mask = (df["city"].isin(sel)) & (df["time_local"].dt.date >= start) & (df["time_local"].dt.date <= end)
        view = df.loc[mask].copy()

        # line chart — multi-city
        fig = plt.figure(figsize=(10, 4))
        for c in sel:
            sub = view[view["city"] == c]
            if not sub.empty:
                plt.plot(sub["time_local"], sub[metric], label=c)
        plt.xlabel("Local Time")
        plt.ylabel(metric)
        plt.grid(True, alpha=0.3)
        plt.tight_layout()
        plt.legend()
        st.pyplot(fig)

        # top-N summary table by metric mean
        st.write("—")
        st.write(f"**Average {metric} by city (selected range)**")
        tab = view.groupby("city")[metric].mean().sort_values(ascending=False).to_frame("mean")
        st.dataframe(tab, use_container_width=True)

# --------------------------
# DOWNLOADS
# --------------------------
else:
    st.subheader("Downloads")
    st.caption("Export analysis tables and forecasts right from your browser.")

    def file_dl(label: str, path: Path):
        if path.exists():
            b = path.read_bytes()
            st.download_button(label=label, data=b, file_name=path.name, mime="text/csv")
        else:
            st.info(f"Not found: {path}")

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("**Core tables**")
        file_dl("⬇️ Features (outputs/step3/features.csv)", FEATURES_CSV)
        file_dl("⬇️ Summary by city (outputs/step4/summary_by_city.csv)", SUMMARY_BY_CITY)
        file_dl("⬇️ Daily aggregates (outputs/step4/daily_city_aggregates.csv)", DAILY_AGG)
        file_dl("⬇️ Precipitation buckets (outputs/step4/precipitation_summary_by_city.csv)", PRECIP_BUCKETS)

    with col2:
        st.markdown("**Forecasts**")
        if FORECAST_ALL.exists():
            file_dl("⬇️ Combined forecast (outputs/step7/forecast_all.csv)", FORECAST_ALL)
        else:
            st.info("Run step 7 to generate combined forecast.")
        # Per-city forecast zips (lightweight in-memory)
        if FORECAST_DIR.exists():
            for p in sorted(FORECAST_DIR.glob("forecast_*.csv")):
                file_dl(f"⬇️ {p.name}", p)
        else:
            st.info("Forecast folder not found.")

    st.write("—")
    st.markdown("**Figures** (open the folder on disk)")
    if (ROOT / "figures").exists():
        st.write(str((ROOT / "figures").resolve()))
    else:
        st.info("No figures yet. Run Step 5 in your pipeline.")
