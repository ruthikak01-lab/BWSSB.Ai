# ============================================================
# database.py
# Permanent storage for AquaGuard AI using SQLite.
# SQLite keeps all data in one file (aquaguard.db) inside the
# project folder, so readings and alerts survive a restart.
# ============================================================

import sqlite3
import json
from contextlib import contextmanager
from pathlib import Path

# The database file is created next to this Python file.
DB_PATH = Path(__file__).with_name("aquaguard.db")


def get_connection():
    """Open a connection to the SQLite database file."""
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row      # lets us read columns by name
    return connection


@contextmanager
def open_db():
    """Open the database, save (commit) the changes, and ALWAYS close it.

    Fix: the original code used "with get_connection() as conn", which saves
    changes but never closes the connection. Open connections can lock the
    database file on Windows, so this helper closes it every time.
    """
    conn = get_connection()
    try:
        with conn:            # commits on success, rolls back on error
            yield conn
    finally:
        conn.close()


def initialize_database():
    """Create the database tables if they do not already exist.

    "CREATE TABLE IF NOT EXISTS" never deletes or replaces existing data.
    """
    with open_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS readings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                zone TEXT NOT NULL,
                incoming_flow REAL NOT NULL,
                outgoing_flow REAL NOT NULL,
                water_difference REAL NOT NULL,
                water_loss_pct REAL NOT NULL,
                pressure INTEGER NOT NULL,
                vibration INTEGER NOT NULL,
                status TEXT NOT NULL,
                reasons TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                reading_id INTEGER,
                timestamp TEXT NOT NULL,
                zone TEXT NOT NULL,
                water_loss_pct REAL NOT NULL,
                reasons TEXT NOT NULL,
                reviewed INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY(reading_id) REFERENCES readings(id)
            )
        """)


def save_reading(reading):
    """Save one analysed reading and create an alert if it is suspicious.

    Each reading creates at most ONE alert, so page refreshes never
    create duplicate alerts.
    """
    with open_db() as conn:
        cursor = conn.execute("""
            INSERT INTO readings (
                timestamp, zone, incoming_flow, outgoing_flow,
                water_difference, water_loss_pct, pressure, vibration,
                status, reasons
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            reading["timestamp"], reading["zone"], reading["incoming_flow"],
            reading["outgoing_flow"], reading["water_difference"],
            reading["water_loss_pct"], reading["pressure"], reading["vibration"],
            reading["status"], json.dumps(reading["reasons"])
        ))
        reading_id = cursor.lastrowid

        if reading["status"] == "Suspicious":
            conn.execute("""
                INSERT INTO alerts (
                    reading_id, timestamp, zone, water_loss_pct, reasons
                ) VALUES (?, ?, ?, ?, ?)
            """, (
                reading_id, reading["timestamp"], reading["zone"],
                reading["water_loss_pct"], json.dumps(reading["reasons"])
            ))
        return reading_id


def load_latest_readings():
    """Return the newest reading of every zone as {zone: reading}."""
    with open_db() as conn:
        rows = conn.execute("""
            SELECT r.* FROM readings r
            INNER JOIN (
                SELECT zone, MAX(id) AS latest_id
                FROM readings GROUP BY zone
            ) latest ON r.id = latest.latest_id
            ORDER BY r.zone
        """).fetchall()
    return {row["zone"]: row_to_reading(row) for row in rows}


def load_history():
    """Return every stored reading, oldest first."""
    with open_db() as conn:
        rows = conn.execute("SELECT * FROM readings ORDER BY id").fetchall()
    return [row_to_reading(row) for row in rows]


def load_suspicious_readings():
    """Return only the readings that were marked Suspicious, newest first."""
    with open_db() as conn:
        rows = conn.execute(
            "SELECT * FROM readings WHERE status = 'Suspicious' ORDER BY id DESC"
        ).fetchall()
    return [row_to_reading(row) for row in rows]


def load_alerts():
    """Return every alert, newest first.

    Improvement: each alert is joined with its reading, so pressure,
    vibration and flow values can be shown on the alert card.
    """
    with open_db() as conn:
        rows = conn.execute("""
            SELECT a.*, r.incoming_flow, r.outgoing_flow, r.pressure, r.vibration
            FROM alerts a
            LEFT JOIN readings r ON r.id = a.reading_id
            ORDER BY a.id DESC
        """).fetchall()
    return [{
        "id": row["id"],
        "reading_id": row["reading_id"],
        "timestamp": row["timestamp"],
        "zone": row["zone"],
        "water_loss_pct": row["water_loss_pct"],
        "reasons": json.loads(row["reasons"]),
        "reviewed": bool(row["reviewed"]),
        "incoming_flow": row["incoming_flow"],
        "outgoing_flow": row["outgoing_flow"],
        "pressure": row["pressure"],
        "vibration": row["vibration"],
    } for row in rows]


def mark_alert_reviewed(alert_id):
    """Save the 'reviewed' status of one alert permanently."""
    with open_db() as conn:
        conn.execute("UPDATE alerts SET reviewed = 1 WHERE id = ?", (alert_id,))


def mark_all_alerts_reviewed():
    """Mark every pending alert as reviewed."""
    with open_db() as conn:
        conn.execute("UPDATE alerts SET reviewed = 1 WHERE reviewed = 0")


def count_records():
    """Return how many readings and alerts are stored."""
    with open_db() as conn:
        readings = conn.execute("SELECT COUNT(*) FROM readings").fetchone()[0]
        alerts = conn.execute("SELECT COUNT(*) FROM alerts").fetchone()[0]
        pending = conn.execute("SELECT COUNT(*) FROM alerts WHERE reviewed = 0").fetchone()[0]
    return {"readings": readings, "alerts": alerts, "pending_alerts": pending}


def clear_database():
    """Delete ALL stored demo data.

    The website only calls this after the user ticks a confirmation box,
    so records are never deleted by accident.
    """
    with open_db() as conn:
        conn.execute("DELETE FROM alerts")
        conn.execute("DELETE FROM readings")


def row_to_reading(row):
    """Turn one database row into a normal Python dictionary."""
    return {
        "id": row["id"],
        "timestamp": row["timestamp"],
        "zone": row["zone"],
        "incoming_flow": row["incoming_flow"],
        "outgoing_flow": row["outgoing_flow"],
        "water_difference": row["water_difference"],
        "water_loss_pct": row["water_loss_pct"],
        "pressure": row["pressure"],
        "vibration": row["vibration"],
        "status": row["status"],
        "reasons": json.loads(row["reasons"]),
    }
