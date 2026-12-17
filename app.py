"""Dashboard. Reads the small files in data/processed, so it needs no database once deployed."""
import json
from pathlib import Path

import altair as alt
import joblib
import pandas as pd
import streamlit as st

from pipeline.model import CATEGORICAL, NUMERIC, prepare

DATA = Path(__file__).parent / "data" / "processed"
BLUE, ORANGE, INK = "#257de0", "#f47230", "#191919"
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

st.set_page_config(page_title="SFO Fog & Flight Delays", page_icon="✈️", layout="centered")
if not (DATA / "meta.json").exists():
    st.error("No results yet. Run `python run.py demo` or `python run.py real` first.")
    st.stop()

meta = json.loads((DATA / "meta.json").read_text())
results = json.loads((DATA / "model_results.json").read_text())


def table(name):
    return pd.read_csv(DATA / f"{name}.csv")


def clock(h):
    return f"{h % 12 or 12} {'AM' if h < 12 else 'PM'}"


st.title("How does fog affect departures at SFO?")
if meta["source"] == "demo":
    st.warning("**Demo data.** Every number on this page is invented to test the project. "
               "Run `python run.py real` for actual SFO flights.", icon="⚠️")
st.caption(f"{meta['flights']:,} scheduled domestic departures, {meta['first_date']} to {meta['last_date']}. "
           "Late means leaving the gate 15 or more minutes after schedule.")

fog, who, predict, about, closure = st.tabs(["Fog effect", "Who is hit hardest", "Estimate a flight", "Method", "Runway closure"])

with fog:
    q3 = table("q3_fog_effect").iloc[0]
    if pd.isna(q3.foggy_flights):
        st.info("There are too few foggy flights in this date range to compare.")
    else:
        a, b, c = st.columns(3)
        a.metric("Late in low cloud or fog", f"{q3.late_pct_fog:.1f}%")
        b.metric("Late when clear, same hours", f"{q3.late_pct_clear_same_hours:.1f}%")
        c.metric("Difference", f"{q3.extra_late_points:+.1f} points")
    st.subheader("Late departures by hour")
    hourly = table("hourly_fog")
    hourly["Hour"] = hourly["dep_hour"].map(clock)
    base = alt.Chart(hourly).encode(
        x=alt.X("dep_hour:Q", title="Scheduled departure hour", scale=alt.Scale(domain=[0, 23]),
                axis=alt.Axis(values=list(range(0, 24, 3)), grid=False,
                              labelExpr="(datum.value % 12 || 12) + (datum.value < 12 ? ' AM' : ' PM')")),
        y=alt.Y("late_pct:Q", title="Departures 15+ minutes late (%)", scale=alt.Scale(zero=True)),
        color=alt.Color("conditions:N", title=None, legend=alt.Legend(orient="top"),
                        scale=alt.Scale(domain=["Clear", "Low cloud or fog"], range=[BLUE, ORANGE])),
        tooltip=[alt.Tooltip("Hour:N"), alt.Tooltip("conditions:N", title="Conditions"),
                 alt.Tooltip("late_pct:Q", title="Late (%)"), alt.Tooltip("flights:Q", title="Flights", format=",")])
    st.altair_chart(base.mark_line(strokeWidth=2) + base.mark_point(size=70, filled=True, opacity=1).encode(
        shape=alt.Shape("conditions:N", title=None, legend=None)), width="stretch")
    with st.expander("See this chart as a table"):
        st.dataframe(hourly[["Hour", "conditions", "flights", "late_pct"]], hide_index=True)
    st.subheader("All weather conditions")
    st.caption("These raw rates are not adjusted for time of day, so use the figures at the top to judge fog.")
    st.dataframe(table("q2_by_conditions"), hide_index=True, column_config={
        "conditions": "Conditions", "scheduled_flights": "Flights", "cancelled_pct": "Cancelled (%)",
        "late_pct": "Late (%)", "median_late_minutes": "Typical delay when late (min)"})

with who:
    choice = st.radio("Compare", ["Airlines", "Destinations"], horizontal=True)
    name, col = ("q4_by_airline", "airline_name") if choice == "Airlines" else ("q5_by_destination", "dest_city")
    df = table(name)
    if df.empty:
        st.info("No group has at least 100 foggy flights in this date range.")
    else:
        top = df.head(15)
        st.subheader(f"Extra late departures in fog, by {choice.lower()[:-1]}")
        enc = alt.Chart(top).encode(
            y=alt.Y(f"{col}:N", sort=top[col].tolist(), title=None, axis=alt.Axis(labelLimit=240)),
            x=alt.X("extra_late_points:Q", title="Extra late departures (percentage points)", axis=alt.Axis(tickCount=5)),
            tooltip=[alt.Tooltip(f"{col}:N", title=choice[:-1]), alt.Tooltip("extra_late_points:Q", title="Extra points"),
                     alt.Tooltip("foggy_flights:Q", title="Foggy flights", format=",")])
        st.altair_chart(enc.mark_bar(color=BLUE, size=16, cornerRadiusEnd=4)
                        + enc.mark_text(align="left", dx=5, color=INK).encode(
                            text=alt.Text("extra_late_points:Q", format="+.1f")), width="stretch")
        st.caption("Compared with clear-weather flights in the same hours. Groups with under 100 foggy flights are left "
                   "out. Small differences between neighbors may be chance.")
        with st.expander("See all results as a table"):
            st.dataframe(df, hide_index=True)

with predict:
    saved = joblib.load(DATA / "model.joblib")
    st.write("Estimate the chance of a late departure from the weather an hour before.")
    l, r = st.columns(2)
    airline = l.selectbox("Airline", saved["airlines"], format_func=saved["airlines"].get)
    dest = r.selectbox("Destination", saved["destinations"],
                       format_func=lambda d: f"{saved['destinations'][d]['city']} ({d})")
    hour = l.selectbox("Departure hour", saved["hours"], format_func=clock)
    day = r.selectbox("Day", DAYS)
    vis = l.slider("Visibility (miles)", 0.0, 10.0, 10.0, 0.25)
    ceil = r.select_slider("Cloud ceiling", [200, 500, 800, 1000, 2000, 3000, 5000, 10000, 30000], 30000,
                           format_func=lambda v: "None" if v == 30000 else f"{v:,} ft")
    wind = l.slider("Wind (knots)", 0, 45, 10)
    temp = r.slider("Temperature (°F)", 35, 100, 58)
    flight = pd.DataFrame([dict(zip(CATEGORICAL + NUMERIC, [
        airline, dest, hour, DAYS.index(day) + 1, saved["destinations"][dest]["distance_mi"], vis, ceil, wind, temp, 0.0]))])
    st.metric("Estimated chance of leaving 15+ minutes late",
              f"{saved['model'].predict_proba(prepare(flight))[0, 1]:.0%}")
    st.caption(f"Model: {saved['name']}. Assumes no rain. This is a student project, not travel advice.")

with about:
    st.subheader("How well does the model work?")
    st.write(f"Tested on {results['test_flights']:,} newest flights ({results['test_start']} to {results['test_end']}) "
             f"that it never saw in training. {results['test_late_pct']:.1f}% of them were late.")
    st.dataframe(pd.DataFrame(results["results"]).rename(columns={
        "model": "Model", "validation_avg_precision": "Validation avg. precision", "roc_auc": "Test ROC AUC",
        "avg_precision": "Test avg. precision", "brier": "Test Brier score"}).round(3), hide_index=True)
    st.caption("Higher is better, except for the Brier score. ROC AUC of 0.5 is guessing.")
    st.markdown("""     
#### Method
- **Low cloud or fog** means visibility under 3 miles or a cloud ceiling under 1,000 feet. It can include heavy rain.
- Each flight gets the latest airport weather report from at least one hour before departure.
- Fog is compared with clear weather within the same hour, because both fog and delays change through the day.

#### Limits
- This shows a link, not proof that fog caused a delay. Season and storms elsewhere also matter.
- It covers domestic departures by larger US airlines, not arrivals or international airlines.

#### Sources
Bureau of Transportation Statistics on-time data, and SFO airport weather from the Iowa Environmental Mesonet.
""")
    
with closure:
    st.subheader("Late departures by month")
    monthly = table("q7_by_month")
    chart = alt.Chart(monthly).mark_bar(color=BLUE).encode(
        x=alt.X("month:N", title="Month"),
        y=alt.Y("late_pct:Q", title="Departures 15+ minutes late (%)"),
        tooltip=["month", "late_pct", "flights"])
    st.altair_chart(chart, width="stretch")
    st.write("Late departures nearly doubled in spring 2026, from 17.1% in April to June 2025 "
             "to 31.6% in the same months of 2026. The jump came after Runway 1R closed on "
             "March 30, 2026, when new FAA landing limits also began.")
