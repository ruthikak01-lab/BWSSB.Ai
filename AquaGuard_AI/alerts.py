# ============================================================
# alerts.py
# Displays alerts stored in SQLite and lets the user mark them
# as reviewed. The reviewed status is saved in the database, so
# it remains after the application is restarted.
# ============================================================

import pandas as pd
import streamlit as st

from database import mark_alert_reviewed
from detection import get_severity


def filter_alerts(alerts, status_filter):
    """Return only the alerts that match the chosen filter."""
    if status_filter == "Pending":
        return [a for a in alerts if not a["reviewed"]]
    if status_filter == "Reviewed":
        return [a for a in alerts if a["reviewed"]]
    return alerts


def alerts_csv(alerts):
    """Return alerts as CSV text (bytes) ready for download."""
    df = pd.DataFrame(alerts)
    if df.empty:
        return b""
    df["severity"] = df["reasons"].apply(get_severity)
    df["reasons"] = df["reasons"].apply(lambda items: "; ".join(items))
    df["review_status"] = df["reviewed"].map({True: "Reviewed", False: "Pending"})
    return df.drop(columns=["reviewed"]).to_csv(index=False).encode("utf-8")


def show_alerts(alerts, status_filter="All"):
    """Draw one card for each alert."""
    if not alerts:
        st.success("There are no alerts yet. Generate readings in the simulator to test the alert system.")
        return

    shown = filter_alerts(alerts, status_filter)
    if not shown:
        st.info(f"No {status_filter.lower()} alerts.")
        return

    for alert in shown:
        severity = get_severity(alert["reasons"])
        icon = "🔴 CRITICAL" if severity == "Critical" else "🟠 WARNING"
        review = "✅ Reviewed" if alert["reviewed"] else "⏳ Pending review"

        with st.container(border=True):
            top_left, top_right = st.columns([3, 1])
            top_left.markdown(f"#### {icon}: {alert['zone']}")
            top_right.markdown(f"**{review}**")

            st.write(f"**Alert time:** {alert['timestamp']}  |  "
                     f"**Water loss:** {alert['water_loss_pct']:.1f}%")
            if alert["pressure"] is not None:
                st.write(f"**Readings:** incoming {alert['incoming_flow']:.1f} L/min, "
                         f"outgoing {alert['outgoing_flow']:.1f} L/min, "
                         f"pressure {alert['pressure']}, vibration {alert['vibration']}")
            st.write("**Reasons:**")
            for reason in alert["reasons"]:
                st.write(f"- {reason}")
            st.caption(f"Recommended next step: inspect {alert['zone']} in this simulation. "
                       "This alert does not confirm a real leak.")

            if not alert["reviewed"]:
                # on_click saves to SQLite BEFORE the page redraws, so the
                # card shows "Reviewed" straight away. (Fixes the original
                # version, which kept showing the old status until restart.)
                st.button("Mark as reviewed", key=f"review-{alert['id']}",
                          on_click=mark_alert_reviewed, args=(alert["id"],))
