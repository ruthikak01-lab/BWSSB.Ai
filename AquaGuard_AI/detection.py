# ============================================================
# detection.py
# Water-loss calculation and rule-based detection.
# A "Suspicious" result means the simulated readings should be
# investigated. It is NOT confirmation of a real leak.
# ============================================================

# Demonstration thresholds (unchanged from the original project).
# They are example values for learning, not engineering standards.
WATER_LOSS_LIMIT = 10      # % : water loss above this is unusual
PRESSURE_MIN = 40          # demo scale : pressure below this is unusual
VIBRATION_MAX = 35         # demo scale : vibration above this is unusual


def calculate_water_loss(incoming, outgoing):
    """Return (water difference, water loss %).

    Water Difference = Incoming Flow - Outgoing Flow
    Water Loss (%)   = (Incoming Flow - Outgoing Flow) / Incoming Flow x 100
    """
    difference = incoming - outgoing
    # Avoid division by zero and avoid reporting negative water loss.
    if incoming <= 0:
        loss_pct = 0.0
    else:
        loss_pct = max(0.0, (difference / incoming) * 100.0)
    return difference, loss_pct


def analyse_reading(reading):
    """
    Calculate water difference and apply simple demonstration rules.
    A suspicious result means investigate the simulated readings; it is not
    confirmation of a real leak.
    """
    result = reading.copy()
    incoming = result["incoming_flow"]
    outgoing = result["outgoing_flow"]

    difference, loss_pct = calculate_water_loss(incoming, outgoing)

    reasons = []
    if incoming <= 0:
        reasons.append("Incoming flow is zero; water-loss percentage cannot be calculated.")
    if outgoing > incoming:
        reasons.append("Outgoing flow is greater than incoming flow; check the sample values.")
    if incoming > 0 and loss_pct > WATER_LOSS_LIMIT:
        reasons.append(f"Water loss is above the demo threshold ({WATER_LOSS_LIMIT}%): {loss_pct:.1f}%.")
    if result["pressure"] < PRESSURE_MIN:
        reasons.append(f"Pressure is below the demo threshold ({PRESSURE_MIN}): {result['pressure']}.")
    if result["vibration"] > VIBRATION_MAX:
        reasons.append(f"Vibration is above the demo threshold ({VIBRATION_MAX}): {result['vibration']}.")

    result["water_difference"] = round(difference, 2)
    result["water_loss_pct"] = round(loss_pct, 2)
    result["reasons"] = reasons
    result["status"] = "Suspicious" if reasons else "Normal"
    return result


def get_severity(reasons):
    """New: turn the number of reasons into an alert category.

    0 reasons -> Normal, 1 reason -> Warning, 2 or more -> Critical.
    """
    if len(reasons) == 0:
        return "Normal"
    if len(reasons) == 1:
        return "Warning"
    return "Critical"


# Self-test with the project's sample test cases: run "python detection.py"
if __name__ == "__main__":
    tests = [
        ("Zone A", 100, 98, 55, 12, "Normal"),
        ("Zone B", 100, 70, 32, 45, "Suspicious"),
        ("Zone C", 100, 99, 58, 10, "Normal"),
        ("Zero flow", 0, 0, 50, 10, "Suspicious"),
    ]
    for zone, inc, out, pre, vib, expected in tests:
        r = analyse_reading({"zone": zone, "incoming_flow": inc, "outgoing_flow": out,
                             "pressure": pre, "vibration": vib})
        verdict = "PASS" if r["status"] == expected else "FAIL"
        print(f"{zone}: loss {r['water_loss_pct']}% -> {r['status']} "
              f"({get_severity(r['reasons'])}) {verdict}")
