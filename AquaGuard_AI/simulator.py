# ============================================================
# simulator.py
# Virtual sensor simulator for AquaGuard AI.
# All readings are created by Python. No hardware is used.
# ============================================================

from datetime import datetime
import numpy as np

# Example starting values for the three simulated zones.
# These are also the project's sample test cases:
#   Zone A -> Normal, Zone B -> Suspicious, Zone C -> Normal
DEFAULT_ZONES = {
    "Zone A": {
        "incoming_flow": 100.0,
        "outgoing_flow": 98.0,
        "pressure": 55,
        "vibration": 12,
    },
    "Zone B": {
        "incoming_flow": 100.0,
        "outgoing_flow": 70.0,
        "pressure": 32,
        "vibration": 45,
    },
    "Zone C": {
        "incoming_flow": 100.0,
        "outgoing_flow": 99.0,
        "pressure": 58,
        "vibration": 10,
    },
}

# New: the list of zone names, used by dropdowns in the website.
ZONES = list(DEFAULT_ZONES.keys())

# New: the allowed input limits. Values outside these limits are
# pulled back inside them, so invalid input cannot break the app.
LIMITS = {
    "incoming_flow": (0.0, 500.0),   # litres per minute
    "outgoing_flow": (0.0, 500.0),   # litres per minute
    "pressure": (0, 100),            # demo scale
    "vibration": (0, 100),           # demo scale
}


def clean_values(values):
    """Make sure every sensor value is a number inside its allowed range.

    Example: a negative flow becomes 0, and pressure 250 becomes 100.
    Text or empty values become the lowest allowed value.
    """
    cleaned = {}
    for name, (low, high) in LIMITS.items():
        try:
            number = float(values[name])
        except (KeyError, TypeError, ValueError):
            number = low
        if number != number:            # "not a number" (NaN) check
            number = low
        cleaned[name] = min(max(number, low), high)
    return cleaned


def make_reading(zone, values):
    """Create one timestamped virtual sensor reading."""
    values = clean_values(values)       # new safety step
    return {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "zone": zone,
        "incoming_flow": float(values["incoming_flow"]),
        "outgoing_flow": float(values["outgoing_flow"]),
        "pressure": int(round(values["pressure"])),
        "vibration": int(round(values["vibration"])),
    }


def generate_random_readings():
    """Generate demonstration values; these are not measurements from real sensors."""
    incoming = float(np.random.randint(80, 151))
    # Keep outgoing flow at or below incoming flow for simple demo scenarios.
    outgoing = float(np.random.randint(max(0, int(incoming * 0.60)), int(incoming) + 1))
    return {
        "incoming_flow": incoming,
        "outgoing_flow": outgoing,
        "pressure": int(np.random.randint(20, 81)),
        "vibration": int(np.random.randint(5, 71)),
    }


# Self-test: run "python simulator.py" to check this file on its own.
if __name__ == "__main__":
    print(make_reading("Zone B", DEFAULT_ZONES["Zone B"]))
    print(make_reading("Zone X", {"incoming_flow": -5, "outgoing_flow": "abc",
                                  "pressure": 250, "vibration": 10}))
    print(generate_random_readings())
