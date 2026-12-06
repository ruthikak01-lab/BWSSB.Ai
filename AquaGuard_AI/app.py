# ============================================================
# app.py
# AquaGuard AI: main Streamlit web application.
# Run with:  python -m streamlit run app.py
#
# This file builds the pages. The real work is done by:
#   simulator.py  -> virtual sensor readings
#   detection.py  -> water-loss calculation and rules
#   database.py   -> permanent SQLite storage
#   alerts.py     -> alert cards and review buttons
#   dashboard.py  -> cards, tables and charts
# ============================================================

import streamlit as st

from simulator import DEFAULT_ZONES, ZONES, LIMITS, generate_random_readings, make_reading
from detection import (analyse_reading, get_severity, calculate_water_loss,
                       WATER_LOSS_LIMIT, PRESSURE_MIN, VIBRATION_MAX)
from dashboard import (show_dashboard, show_summary_cards, show_zone_cards, show_table,
                       show_chart, readings_table, readings_csv, trend_chart)
from alerts import show_alerts, alerts_csv
from database import (initialize_database, save_reading, load_latest_readings, load_history,
                      load_suspicious_readings, load_alerts, mark_all_alerts_reviewed,
                      count_records, clear_database)

st.set_page_config(page_title="AquaGuard AI", page_icon="💧", layout="wide")

# ------------------------------------------------------------
# STYLE: blue, white and light-grey water-monitoring theme.
# ------------------------------------------------------------
st.markdown("""
<style>
    .block-container {padding-top: 1.6rem;}
    div[data-testid="stMetric"] {
        background: #FFFFFF;
        border: 1px solid #D6E6F5;
        border-left: 5px solid #1E88E5;
        padding: 14px 16px;
        border-radius: 12px;
        box-shadow: 0 1px 3px rgba(13, 43, 69, 0.06);
    }
    .aq-banner {
        background: linear-gradient(120deg, #0B3D6B 0%, #1565C0 55%, #42A5F5 100%);
        color: #FFFFFF; border-radius: 16px; padding: 18px 24px; margin-bottom: 18px;
        display: flex; align-items: center; gap: 18px; flex-wrap: wrap;
    }
    .aq-banner h1 {color: #FFFFFF; font-size: 1.9rem; margin: 0; padding: 0;}
    .aq-banner p {color: #E3F2FD; margin: 2px 0 0 0;}
    .aq-pill {
        margin-left: auto; background: rgba(255,255,255,0.18); border: 1px solid rgba(255,255,255,0.4);
        border-radius: 999px; padding: 4px 14px; font-size: 0.85rem; color: #FFFFFF;
    }
    .zone-card {
        background: #FFFFFF; border-radius: 12px; padding: 14px 16px; margin-bottom: 8px;
        border: 1px solid #D6E6F5; box-shadow: 0 1px 3px rgba(13, 43, 69, 0.06);
    }
    .zone-ok  {border-top: 6px solid #2E7D32;}
    .zone-bad {border-top: 6px solid #C62828; background: #FFF6F6;}
    .zone-name {font-weight: 700; font-size: 1.1rem; color: #0D2B45;}
    .zone-status {font-weight: 600; margin-bottom: 6px;}
    .zone-ok .zone-status {color: #2E7D32;}
    .zone-bad .zone-status {color: #C62828;}
    .zone-line {font-size: 0.92rem; color: #33475B;}
    .zone-time {font-size: 0.8rem; color: #6B7C8F; margin-top: 6px;}
    section[data-testid="stSidebar"] {background: #EAF3FC;}
</style>
""", unsafe_allow_html=True)

LOGO_SVG = """<svg width="54" height="54" viewBox="0 0 64 64" xmlns="http://www.w3.org/2000/svg">
  <path d="M32 4 C32 4 12 28 12 40 a20 20 0 0 0 40 0 C52 28 32 4 32 4z" fill="#FFFFFF"/>
  <rect x="18" y="38" width="28" height="7" rx="3" fill="#1565C0"/>
  <rect x="29" y="30" width="6" height="15" rx="2" fill="#1565C0"/>
</svg>"""
LOGO_SVG = LOGO_SVG.strip()

PAGES = [
    "🏠 Home / Overview",
    "🎛️ Virtual Sensor Simulator",
    "📊 Live Monitoring Dashboard",
    "🔍 Leak Detection",
    "🔔 Alerts and Notifications",
    "🗂️ Historical Data and Reports",
    "ℹ️ About the Project",
]
SENSORS = ["incoming_flow", "outgoing_flow", "pressure", "vibration"]


# ------------------------------------------------------------
# DATABASE START-UP
# Create the tables if needed, and give every zone a first reading
# (the project's sample data) if it has none yet. Existing records
# are never deleted here.
# ------------------------------------------------------------
initialize_database()
_saved = load_latest_readings()
for _zone in ZONES:
    if _zone not in _saved:
        save_reading(analyse_reading(make_reading(_zone, DEFAULT_ZONES[_zone])))


# ------------------------------------------------------------
# SESSION STATE: memory that survives Streamlit's re-runs.
# Data itself always comes from SQLite; session state only keeps
# the current page, the input boxes and short messages.
# ------------------------------------------------------------
def remember(key, default):
    """Create a value once and keep it (also stops widget values resetting)."""
    st.session_state[key] = st.session_state.get(key, default)


_latest_at_start = load_latest_readings()
remember("page", PAGES[0])
remember("sim_zone", ZONES[0])
remember("random_scope", "Selected zone only")
remember("alert_filter", "All")
remember("hist_zones", list(ZONES))
remember("confirm_clear", False)
remember("flash", None)
for _zone in ZONES:
    for _sensor in SENSORS:
        remember(f"{_sensor}_{_zone}", _latest_at_start[_zone][_sensor])
# Number boxes need decimals; sliders need whole numbers.
for _zone in ZONES:
    st.session_state[f"incoming_flow_{_zone}"] = float(st.session_state[f"incoming_flow_{_zone}"])
    st.session_state[f"outgoing_flow_{_zone}"] = float(st.session_state[f"outgoing_flow_{_zone}"])
    st.session_state[f"pressure_{_zone}"] = int(st.session_state[f"pressure_{_zone}"])
    st.session_state[f"vibration_{_zone}"] = int(st.session_state[f"vibration_{_zone}"])


# ------------------------------------------------------------
# ACTIONS (run by buttons through on_click, before the page redraws)
# ------------------------------------------------------------
def update_reading(zone, incoming, outgoing, pressure, vibration):
    """Create, analyse and permanently save one reading (original function)."""
    raw = make_reading(zone, {
        "incoming_flow": incoming,
        "outgoing_flow": outgoing,
        "pressure": pressure,
        "vibration": vibration,
    })
    result = analyse_reading(raw)
    save_reading(result)  # Save permanently in SQLite.
    return result


def set_inputs(zone, values):
    """Move the input boxes of one zone to new values."""
    st.session_state[f"incoming_flow_{zone}"] = float(values["incoming_flow"])
    st.session_state[f"outgoing_flow_{zone}"] = float(values["outgoing_flow"])
    st.session_state[f"pressure_{zone}"] = int(values["pressure"])
    st.session_state[f"vibration_{zone}"] = int(values["vibration"])


def go_to(page):
    st.session_state.page = page


def on_generate():
    zone = st.session_state.sim_zone
    values = [st.session_state[f"{s}_{zone}"] for s in SENSORS]
    result = update_reading(zone, *values)
    note = ""
    if result["incoming_flow"] <= 0:
        note = " Incoming flow is zero, so water loss is shown as 0% and the zone is marked for review."
    elif result["outgoing_flow"] > result["incoming_flow"]:
        note = " Outgoing flow is higher than incoming flow, so water loss is shown as 0% and the zone is marked for review."
    kind = "success" if result["status"] == "Normal" else "warning"
    st.session_state.flash = (kind, f"Reading saved for {zone} at {result['timestamp']}: "
                                    f"{result['status']} (water loss {result['water_loss_pct']:.1f}%).{note}")


def on_generate_random():
    if st.session_state.random_scope == "All zones":
        zones = ZONES
    else:
        zones = [st.session_state.sim_zone]
    summary = []
    for zone in zones:
        values = generate_random_readings()
        set_inputs(zone, values)
        result = update_reading(zone, values["incoming_flow"], values["outgoing_flow"],
                                values["pressure"], values["vibration"])
        summary.append(f"{zone}: {result['status']}")
    st.session_state.flash = ("info", "Random readings saved. " + ", ".join(summary) + ".")


def on_reset():
    """Return every zone to the sample values. History is kept."""
    for zone in ZONES:
        set_inputs(zone, DEFAULT_ZONES[zone])
        values = DEFAULT_ZONES[zone]
        update_reading(zone, values["incoming_flow"], values["outgoing_flow"],
                       values["pressure"], values["vibration"])
    st.session_state.flash = ("info", "All zones were reset to the sample readings. "
                                      "Earlier records remain saved in the history.")


def on_clear_database():
    """Delete all records, only after the confirmation box is ticked."""
    if not st.session_state.confirm_clear:
        st.session_state.flash = ("error", "Tick the confirmation box before deleting records.")
        return
    clear_database()
    for zone in ZONES:
        set_inputs(zone, DEFAULT_ZONES[zone])
        save_reading(analyse_reading(make_reading(zone, DEFAULT_ZONES[zone])))
    st.session_state.confirm_clear = False
    st.session_state.flash = ("warning", "All stored records were deleted. "
                                         "The three sample readings were added again.")


def show_flash():
    """Show the latest action message once, then forget it."""
    if st.session_state.flash:
        kind, text = st.session_state.flash
        getattr(st, kind)(text)
        st.session_state.flash = None


def banner(subtitle):
    st.markdown(f"""
<div class="aq-banner">
  {LOGO_SVG}
  <div><h1>AquaGuard AI</h1><p>{subtitle}</p></div>
  <span class="aq-pill">Simulation mode • Virtual sensors</span>
</div>""", unsafe_allow_html=True)


# ------------------------------------------------------------
# LOAD CURRENT DATA FROM SQLITE (fresh on every page view)
# ------------------------------------------------------------
latest = load_latest_readings()
alerts = load_alerts()
counts = count_records()

# ------------------------------------------------------------
# SIDEBAR
# ------------------------------------------------------------
with st.sidebar:
    st.markdown("## 💧 AquaGuard AI")
    st.caption("Smart Underground Water Pipeline Monitoring")
    st.radio("Navigation", PAGES, key="page")
    st.divider()
    st.markdown("**Database status**")
    st.write(f"Stored readings: {counts['readings']}")
    st.write(f"Stored alerts: {counts['alerts']} ({counts['pending_alerts']} pending)")
    st.info("This prototype uses simulated readings. It does not connect to physical pipeline sensors.")

page = st.session_state.page


# ============================================================
# PAGE 1: HOME / OVERVIEW
# ============================================================
if page == PAGES[0]:
    banner("Smart Underground Water Pipeline Monitoring and Leak Detection System")
    st.write(
        "AquaGuard AI is a software-only monitoring platform for underground water pipelines. "
        "Virtual sensors produce incoming flow, outgoing flow, pressure and vibration readings for "
        "each pipeline zone. The system calculates water loss, flags unusual readings with "
        "demonstration rules, raises alerts and stores every record permanently in SQLite."
    )
    st.info("All readings are simulated. An alert means the sample data crossed a demonstration "
            "threshold; it does not confirm a real underground leak.")

    show_summary_cards(latest, len(ZONES))

    st.markdown("### Latest monitoring information")
    newest = max(latest.values(), key=lambda r: r["id"])
    c1, c2, c3 = st.columns(3)
    c1.metric("Last reading", newest["zone"], newest["status"], delta_color="off")
    c2.metric("Recorded at", newest["timestamp"].split(" ")[1], newest["timestamp"].split(" ")[0],
              delta_color="off")
    c3.metric("Pending alerts", counts["pending_alerts"], f"{counts['readings']} readings stored",
              delta_color="off")

    st.markdown("### Pipeline zones")
    show_zone_cards(latest)

    st.markdown("### Quick navigation")
    n1, n2, n3 = st.columns(3)
    n1.button("🎛️ Open Virtual Sensor Simulator", on_click=go_to, args=(PAGES[1],))
    n2.button("📊 Open Monitoring Dashboard", on_click=go_to, args=(PAGES[2],))
    n3.button("🔔 Open Alerts", on_click=go_to, args=(PAGES[4],))


# ============================================================
# PAGE 2: VIRTUAL SENSOR SIMULATOR
# ============================================================
elif page == PAGES[1]:
    banner("Virtual Sensor Simulator")
    st.write("Choose a pipeline zone, change its virtual sensor values, then generate a reading. "
             "Every reading is analysed by the detection rules and saved in the SQLite database.")
    show_flash()

    zone = st.selectbox("Select pipeline zone", ZONES, key="sim_zone")

    with st.container(border=True):
        st.markdown(f"#### Sensor inputs: {zone}")
        left, right = st.columns(2)
        with left:
            st.number_input("Sensor 1: Incoming water flow (L/min)", min_value=LIMITS["incoming_flow"][0],
                            max_value=LIMITS["incoming_flow"][1], step=1.0, key=f"incoming_flow_{zone}")
            st.number_input("Sensor 2: Outgoing water flow (L/min)", min_value=LIMITS["outgoing_flow"][0],
                            max_value=LIMITS["outgoing_flow"][1], step=1.0, key=f"outgoing_flow_{zone}")
        with right:
            st.slider("Sensor 3: Pressure (demo scale 0 to 100)", min_value=LIMITS["pressure"][0],
                      max_value=LIMITS["pressure"][1], key=f"pressure_{zone}")
            st.slider("Sensor 4: Vibration (demo scale 0 to 100)", min_value=LIMITS["vibration"][0],
                      max_value=LIMITS["vibration"][1], key=f"vibration_{zone}")

        # Live preview: the same detection function, but nothing is saved yet.
        preview = analyse_reading(make_reading(zone, {s: st.session_state[f"{s}_{zone}"] for s in SENSORS}))
        p1, p2, p3 = st.columns(3)
        p1.metric("Preview: water difference", f"{preview['water_difference']:.1f} L/min")
        p2.metric("Preview: water loss", f"{preview['water_loss_pct']:.1f}%")
        p3.metric("Preview: status", preview["status"])
        st.caption("The preview updates as the inputs change. Press Generate Readings to save it.")

    st.radio("Generate Random Readings applies to", ["Selected zone only", "All zones"],
             key="random_scope", horizontal=True)
    b1, b2, b3 = st.columns(3)
    b1.button("Generate Readings", type="primary", on_click=on_generate)
    b2.button("🎲 Generate Random Readings", on_click=on_generate_random)
    b3.button("↺ Reset Readings", on_click=on_reset,
              help="Saves the sample readings for all zones again. History is kept.")

    st.markdown("### Latest saved reading for each zone")
    show_table(readings_table(list(latest.values())))

    with st.expander("Database maintenance (deletes records)"):
        st.write("This permanently deletes every stored reading and alert. Use it only to start a fresh demonstration.")
        st.checkbox("I understand that all stored records will be deleted.", key="confirm_clear")
        st.button("Delete all stored records", on_click=on_clear_database,
                  disabled=not st.session_state.confirm_clear)


# ============================================================
# PAGE 3: LIVE MONITORING DASHBOARD
# ============================================================
elif page == PAGES[2]:
    banner("Live Monitoring Dashboard")
    st.caption("Simulated monitoring: the dashboard shows the newest virtual reading saved for each zone. "
               "It does not receive real-time physical sensor data.")
    show_dashboard(latest, len(ZONES))


# ============================================================
# PAGE 4: LEAK DETECTION
# ============================================================
elif page == PAGES[3]:
    banner("Leak Detection")

    st.markdown("### How the water loss is calculated")
    st.markdown(
        "- **Water Difference** = Incoming Flow - Outgoing Flow\n"
        "- **Water Loss (%)** = ((Incoming Flow - Outgoing Flow) / Incoming Flow) x 100\n"
        "- If incoming flow is 0, the loss is shown as 0% to avoid division by zero, and the zone is marked for review.\n"
        "- If outgoing flow is higher than incoming flow, the loss is shown as 0% and the values are marked for checking."
    )
    _, example_loss = calculate_water_loss(100, 70)
    st.caption(f"Example: 100 L/min in and 70 L/min out gives 30 L/min difference and {example_loss:.0f}% loss.")

    st.markdown("### Demonstration detection rules")
    show_table([
        {"Rule": "Water loss", "Flag when": f"above {WATER_LOSS_LIMIT}%"},
        {"Rule": "Pressure", "Flag when": f"below {PRESSURE_MIN} (demo scale)"},
        {"Rule": "Vibration", "Flag when": f"above {VIBRATION_MAX} (demo scale)"},
        {"Rule": "Flow sensors", "Flag when": "incoming flow is 0, or outgoing is higher than incoming"},
    ])
    st.caption("Alert category: 1 reason = Warning, 2 or more reasons = Critical.")

    st.markdown("### Results for each zone (latest reading)")
    for r in latest.values():
        severity = get_severity(r["reasons"])
        with st.container(border=True):
            icon = "🟢" if r["status"] == "Normal" else "🔴"
            st.markdown(f"#### {icon} {r['zone']}: {r['status']}"
                        + ("" if severity == "Normal" else f" ({severity})"))
            st.write(f"Water difference = {r['incoming_flow']:.1f} - {r['outgoing_flow']:.1f} "
                     f"= **{r['water_difference']:.1f} L/min**")
            if r["incoming_flow"] > 0:
                st.write(f"Water loss = {r['water_difference']:.1f} / {r['incoming_flow']:.1f} x 100 "
                         f"= **{r['water_loss_pct']:.1f}%**")
            else:
                st.write("Water loss = **0.0%** (incoming flow is zero, so the percentage cannot be calculated)")
            st.write(f"Pressure: {r['pressure']}  |  Vibration: {r['vibration']}  |  Reading time: {r['timestamp']}")
            if r["reasons"]:
                st.write("**Reasons:**")
                for reason in r["reasons"]:
                    st.write(f"- {reason}")
            else:
                st.write("No unusual readings detected.")

    st.markdown("### Pipeline zones requiring investigation")
    flagged = [r["zone"] for r in latest.values() if r["status"] == "Suspicious"]
    if flagged:
        st.error("Inspect: " + ", ".join(flagged))
    else:
        st.success("No zone currently requires investigation.")
    st.warning("These thresholds are demonstration values. They must be calibrated with real pipeline "
               "data before any real-world use. Simulated readings cannot confirm an actual underground leak.")


# ============================================================
# PAGE 5: ALERTS AND NOTIFICATIONS
# ============================================================
elif page == PAGES[4]:
    banner("Alerts and Notifications")

    pending = [a for a in alerts if not a["reviewed"]]
    a1, a2, a3, a4 = st.columns(4)
    a1.metric("Total alerts", len(alerts))
    a2.metric("Pending review", len(pending))
    a3.metric("Reviewed", len(alerts) - len(pending))
    a4.metric("Critical alerts", sum(get_severity(a["reasons"]) == "Critical" for a in alerts))

    flagged = [r["zone"] for r in latest.values() if r["status"] == "Suspicious"]
    if flagged:
        st.error("Suspicious pipeline zones (latest readings): " + ", ".join(flagged))
    else:
        st.success("All zones are Normal in their latest readings.")

    f1, f2 = st.columns([3, 1])
    f1.radio("Show alerts", ["All", "Pending", "Reviewed"], key="alert_filter", horizontal=True)
    f2.button("Mark all pending as reviewed", on_click=mark_all_alerts_reviewed, disabled=not pending)

    st.caption("Alerts and their review status are stored in SQLite and remain after restarting the app.")
    show_alerts(alerts, st.session_state.alert_filter)


# ============================================================
# PAGE 6: HISTORICAL DATA AND REPORTS
# ============================================================
elif page == PAGES[5]:
    banner("Historical Data and Reports")
    history = load_history()
    suspicious = load_suspicious_readings()

    h1, h2, h3, h4 = st.columns(4)
    h1.metric("Stored readings", len(history))
    h2.metric("Suspicious readings", len(suspicious))
    h3.metric("Stored alerts", len(alerts))
    h4.metric("First record", history[0]["timestamp"].split(" ")[0] if history else "None")

    selected = st.multiselect("Filter by zone", ZONES, key="hist_zones")
    history_f = [r for r in history if r["zone"] in selected]
    suspicious_f = [r for r in suspicious if r["zone"] in selected]
    alerts_f = [a for a in alerts if a["zone"] in selected]

    tab1, tab2, tab3, tab4 = st.tabs(["📈 Water-loss trends", "📋 All readings",
                                      "⚠️ Suspicious readings", "🔔 Alert history"])
    with tab1:
        if history_f:
            show_chart(trend_chart(history_f))
        else:
            st.info("No readings for the selected zones.")
    with tab2:
        if history_f:
            show_table(readings_table(list(reversed(history_f))))
            st.download_button("⬇️ Download readings as CSV", data=readings_csv(history_f),
                               file_name="aquaguard_readings.csv", mime="text/csv")
        else:
            st.info("No readings for the selected zones.")
    with tab3:
        if suspicious_f:
            show_table(readings_table(suspicious_f))
            st.download_button("⬇️ Download suspicious readings as CSV", data=readings_csv(suspicious_f),
                               file_name="aquaguard_suspicious_readings.csv", mime="text/csv")
        else:
            st.success("No suspicious readings for the selected zones.")
    with tab4:
        if alerts_f:
            alert_rows = [{
                "Alert time": a["timestamp"], "Zone": a["zone"],
                "Category": get_severity(a["reasons"]),
                "Water loss (%)": a["water_loss_pct"],
                "Reasons": "; ".join(a["reasons"]),
                "Review status": "Reviewed" if a["reviewed"] else "Pending",
            } for a in alerts_f]
            show_table(alert_rows)
            st.download_button("⬇️ Download alerts as CSV", data=alerts_csv(alerts_f),
                               file_name="aquaguard_alerts.csv", mime="text/csv")
        else:
            st.info("No alerts for the selected zones.")


# ============================================================
# PAGE 7: ABOUT THE PROJECT
# ============================================================
elif page == PAGES[6]:
    banner("About the Project")
    st.write("""
    AquaGuard AI is a beginner-friendly, software-only demonstration of a water
    pipeline monitoring workflow. It generates virtual sensor readings, calculates
    the difference between incoming and outgoing flow, and flags unusual patterns
    for investigation.
    """)
    st.success("Permanent storage is enabled with SQLite. Readings and alerts remain saved after closing and reopening the app.")
    st.markdown("### How the system works")
    show_table([
        {"Step": 1, "File": "simulator.py", "Role": "Creates virtual readings for Zone A, B and C"},
        {"Step": 2, "File": "detection.py", "Role": "Calculates water loss and applies the demo rules"},
        {"Step": 3, "File": "database.py", "Role": "Saves readings and alerts permanently in aquaguard.db"},
        {"Step": 4, "File": "alerts.py", "Role": "Shows alerts and saves the reviewed status"},
        {"Step": 5, "File": "dashboard.py", "Role": "Builds the cards, tables and Plotly charts"},
        {"Step": 6, "File": "app.py", "Role": "Joins everything into the Streamlit website"},
    ])
    st.warning("""
    **Important limitation:** All readings are simulated. An alert means the sample
    data crossed a demonstration threshold; it does not confirm a real underground
    leak or locate a physical pipe defect. Real deployment would require physical
    sensors, calibration, field testing, and validated thresholds.
    """)
    st.markdown("### Demo detection thresholds")
    st.write(f"- Water loss above {WATER_LOSS_LIMIT}%")
    st.write(f"- Pressure below {PRESSURE_MIN} on the demo scale")
    st.write(f"- Vibration above {VIBRATION_MAX} on the demo scale")
    st.caption("These are example thresholds for learning, not engineering standards.")
    st.markdown("### Possible future enhancements")
    st.write("Machine-learning anomaly detection, user roles, a citizen leak-reporting form, "
             "a map of pipeline zones, advanced analytics, and integration with real sensors.")
