# ============================================================
# dashboard.py
# Summary cards, tables and Plotly charts for AquaGuard AI.
# app.py calls these functions to draw the dashboard pages.
# ============================================================

import inspect

import pandas as pd
import plotly.express as px
import streamlit as st

from detection import WATER_LOSS_LIMIT, PRESSURE_MIN, VIBRATION_MAX

# Water-themed colours used across the website.
COLOURS = {
    "Normal": "#2E7D32",        # green
    "Suspicious": "#C62828",    # red
    "Incoming": "#0B5CAD",      # deep blue
    "Outgoing": "#6EC1F0",      # light blue
    "Bar": "#1E88E5",           # blue
}


# ------------------------------------------------------------
# Full-width helper.
# Newer Streamlit versions use width="stretch"; older versions use
# use_container_width=True. This checks which one is available,
# so the app works on both without warnings.
# ------------------------------------------------------------
def full_width(streamlit_function):
    if "width" in inspect.signature(streamlit_function).parameters:
        return {"width": "stretch"}
    return {"use_container_width": True}


def show_chart(fig):
    """Display a Plotly chart across the full width of its column."""
    try:
        st.plotly_chart(fig, **full_width(st.plotly_chart))
    except Exception:
        st.plotly_chart(fig, use_container_width=True)


def show_table(data):
    """Display a table across the full width, without the row numbers."""
    df = pd.DataFrame(data)
    try:
        st.dataframe(df, hide_index=True, **full_width(st.dataframe))
    except Exception:
        st.dataframe(df, hide_index=True, use_container_width=True)


# ------------------------------------------------------------
# Tables
# ------------------------------------------------------------
def readings_table(readings):
    """Turn a list of readings into a table with clear column names."""
    df = pd.DataFrame(readings)
    if df.empty:
        return df
    df["status_label"] = df["status"].map({"Normal": "🟢 Normal", "Suspicious": "🔴 Suspicious"})
    df["reasons_text"] = df["reasons"].apply(lambda items: "; ".join(items) if items else "None")
    columns = {
        "timestamp": "Last updated",
        "zone": "Zone",
        "incoming_flow": "Incoming (L/min)",
        "outgoing_flow": "Outgoing (L/min)",
        "water_difference": "Difference (L/min)",
        "water_loss_pct": "Water loss (%)",
        "pressure": "Pressure (demo)",
        "vibration": "Vibration (demo)",
        "status_label": "Status",
        "reasons_text": "Reasons",
    }
    return df[list(columns)].rename(columns=columns)


def readings_csv(readings):
    """Return readings as CSV text (bytes) ready for download."""
    df = pd.DataFrame(readings)
    if df.empty:
        return b""
    df["reasons"] = df["reasons"].apply(lambda items: "; ".join(items))
    return df.to_csv(index=False).encode("utf-8")


# ------------------------------------------------------------
# Cards
# ------------------------------------------------------------
def show_summary_cards(readings_by_zone, total_zones):
    """Four summary cards: total, normal, suspicious, water difference."""
    rows = list(readings_by_zone.values())
    suspicious = sum(r["status"] == "Suspicious" for r in rows)
    normal = len(rows) - suspicious
    total_difference = sum(r["water_difference"] for r in rows)

    a, b, c, d = st.columns(4)
    a.metric("Total pipeline zones", total_zones)
    b.metric("Normal zones", normal)
    c.metric("Suspicious zones", suspicious)
    d.metric("Total water difference", f"{total_difference:.1f} L/min")


def show_zone_cards(readings_by_zone):
    """One coloured status card per zone."""
    rows = list(readings_by_zone.values())
    if not rows:
        return
    columns = st.columns(len(rows))
    for column, r in zip(columns, rows):
        css_class = "zone-ok" if r["status"] == "Normal" else "zone-bad"
        icon = "🟢" if r["status"] == "Normal" else "🔴"
        column.markdown(f"""
<div class="zone-card {css_class}">
  <div class="zone-name">{icon} {r['zone']}</div>
  <div class="zone-status">{r['status']}</div>
  <div class="zone-line">In {r['incoming_flow']:.1f} / Out {r['outgoing_flow']:.1f} L/min</div>
  <div class="zone-line">Loss {r['water_loss_pct']:.1f}% &nbsp;|&nbsp; Diff {r['water_difference']:.1f} L/min</div>
  <div class="zone-line">Pressure {r['pressure']} &nbsp;|&nbsp; Vibration {r['vibration']}</div>
  <div class="zone-time">Updated {r['timestamp']}</div>
</div>""", unsafe_allow_html=True)


# ------------------------------------------------------------
# Charts (each function returns a Plotly figure)
# ------------------------------------------------------------
def _style(fig):
    """Apply the same clean look to every chart."""
    fig.update_layout(template="plotly_white", margin=dict(l=20, r=20, t=60, b=20),
                      legend_title_text="", font=dict(color="#0D2B45"))
    return fig


def flow_chart(df):
    flow_df = df.melt(id_vars="zone", value_vars=["incoming_flow", "outgoing_flow"],
                      var_name="Flow type", value_name="Flow (L/min)")
    flow_df["Flow type"] = flow_df["Flow type"].map({"incoming_flow": "Incoming",
                                                     "outgoing_flow": "Outgoing"})
    fig = px.bar(flow_df, x="zone", y="Flow (L/min)", color="Flow type", barmode="group",
                 title="Incoming vs outgoing water flow",
                 color_discrete_map={"Incoming": COLOURS["Incoming"], "Outgoing": COLOURS["Outgoing"]},
                 labels={"zone": "Pipeline zone"})
    return _style(fig)


def loss_chart(df):
    fig = px.bar(df, x="zone", y="water_loss_pct", color="status",
                 title="Calculated water loss by zone",
                 color_discrete_map={"Normal": COLOURS["Normal"], "Suspicious": COLOURS["Suspicious"]},
                 labels={"zone": "Pipeline zone", "water_loss_pct": "Water loss (%)", "status": "Status"})
    fig.add_hline(y=WATER_LOSS_LIMIT, line_dash="dash", line_color=COLOURS["Suspicious"],
                  annotation_text=f"Demo threshold {WATER_LOSS_LIMIT}%")
    return _style(fig)


def pressure_chart(df):
    fig = px.bar(df, x="zone", y="pressure", title="Pressure comparison (demo scale)",
                 color_discrete_sequence=[COLOURS["Bar"]],
                 labels={"zone": "Pipeline zone", "pressure": "Pressure"})
    fig.add_hline(y=PRESSURE_MIN, line_dash="dash", line_color=COLOURS["Suspicious"],
                  annotation_text=f"Minimum {PRESSURE_MIN}")
    return _style(fig)


def vibration_chart(df):
    fig = px.bar(df, x="zone", y="vibration", title="Vibration comparison (demo scale)",
                 color_discrete_sequence=[COLOURS["Outgoing"]],
                 labels={"zone": "Pipeline zone", "vibration": "Vibration"})
    fig.add_hline(y=VIBRATION_MAX, line_dash="dash", line_color=COLOURS["Suspicious"],
                  annotation_text=f"Maximum {VIBRATION_MAX}")
    return _style(fig)


def trend_chart(history):
    """Water loss over time, one line per zone."""
    df = pd.DataFrame(history)
    df["time"] = pd.to_datetime(df["timestamp"])
    fig = px.line(df, x="time", y="water_loss_pct", color="zone", markers=True,
                  title="Water-loss trend over time",
                  labels={"time": "Time", "water_loss_pct": "Water loss (%)", "zone": "Zone"})
    fig.add_hline(y=WATER_LOSS_LIMIT, line_dash="dash", line_color=COLOURS["Suspicious"],
                  annotation_text=f"Demo threshold {WATER_LOSS_LIMIT}%")
    return _style(fig)


def show_zone_charts(readings_by_zone):
    """The four comparison charts for the latest reading of each zone."""
    df = pd.DataFrame(list(readings_by_zone.values()))
    if df.empty:
        return
    left, right = st.columns(2)
    with left:
        show_chart(flow_chart(df))
    with right:
        show_chart(loss_chart(df))
    left, right = st.columns(2)
    with left:
        show_chart(pressure_chart(df))
    with right:
        show_chart(vibration_chart(df))


def show_dashboard(readings_by_zone, total_zones=None):
    """The complete monitoring dashboard (kept from the original project)."""
    if not readings_by_zone:
        st.info("No readings available yet.")
        return
    show_summary_cards(readings_by_zone, total_zones or len(readings_by_zone))
    st.markdown("### Zone status")
    show_zone_cards(readings_by_zone)
    st.markdown("### Latest zone readings")
    show_table(readings_table(list(readings_by_zone.values())))
    st.markdown("### Zone comparison charts")
    show_zone_charts(readings_by_zone)
