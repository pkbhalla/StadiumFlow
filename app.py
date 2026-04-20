"""
StadiumFlow — Real-time Crowd Management & Venue Coordination
Backend: Flask 3.0.3 + SQLite
"""

import os
import sqlite3
from datetime import datetime

from flask import Flask, g, jsonify, render_template, request

# ---------------------------------------------------------------------------
# App configuration
# ---------------------------------------------------------------------------
app = Flask(__name__)
DATABASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "stadium.db")


# ---------------------------------------------------------------------------
# Database helpers
# ---------------------------------------------------------------------------
def get_db():
    """Open a new database connection per-request."""
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA journal_mode=WAL")
        g.db.execute("PRAGMA foreign_keys=ON")
    return g.db


@app.teardown_appcontext
def close_db(exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


# ---------------------------------------------------------------------------
# Schema + seed data
# ---------------------------------------------------------------------------
def init_db():
    """Create tables (if missing) and seed dummy data."""
    db = sqlite3.connect(DATABASE)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA journal_mode=WAL")
    db.execute("PRAGMA foreign_keys=ON")

    db.executescript(
        """
        CREATE TABLE IF NOT EXISTS zones (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT    NOT NULL,
            capacity    INTEGER NOT NULL,
            current_count INTEGER NOT NULL DEFAULT 0,
            wait_min    INTEGER NOT NULL DEFAULT 0,
            status      TEXT    NOT NULL DEFAULT 'green'
        );

        CREATE TABLE IF NOT EXISTS incidents (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            zone_id     INTEGER NOT NULL,
            type        TEXT    NOT NULL,
            description TEXT    NOT NULL,
            severity    TEXT    NOT NULL DEFAULT 'low',
            reported_by TEXT    NOT NULL DEFAULT 'system',
            resolved    INTEGER NOT NULL DEFAULT 0,
            created_at  TEXT    NOT NULL,
            FOREIGN KEY (zone_id) REFERENCES zones(id)
        );

        CREATE TABLE IF NOT EXISTS staff_tasks (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            staff_name  TEXT    NOT NULL,
            zone_id     INTEGER NOT NULL,
            task        TEXT    NOT NULL,
            status      TEXT    NOT NULL DEFAULT 'pending',
            assigned_at TEXT    NOT NULL,
            FOREIGN KEY (zone_id) REFERENCES zones(id)
        );
        """
    )

    # Only seed if zones table is empty
    row = db.execute("SELECT COUNT(*) AS cnt FROM zones").fetchone()
    if row["cnt"] == 0:
        now = datetime.utcnow().isoformat()

        zones = [
            ("Gate 1", 500, 120, 3, "green"),
            ("Gate 2", 500, 440, 14, "red"),
            ("Gate 3", 300, 80, 2, "green"),
            ("Gate 4", 300, 250, 10, "amber"),
            ("Food Court A", 200, 175, 8, "red"),
            ("Food Court B", 200, 55, 2, "green"),
            ("Restrooms North", 50, 38, 5, "amber"),
            ("Stand A Lower", 1500, 900, 0, "amber"),
        ]
        db.executemany(
            "INSERT INTO zones (name, capacity, current_count, wait_min, status) VALUES (?,?,?,?,?)",
            zones,
        )

        incidents = [
            (2, "overcrowding", "Gate 2 approaching max capacity", "high", "Raj K.", 0, now),
            (5, "equipment", "POS terminal #3 offline at Food Court A", "medium", "Priya S.", 0, now),
            (7, "medical", "Fan feeling dizzy near Restrooms North", "high", "Amit D.", 0, now),
            (4, "security", "Unauthorized vendor spotted near Gate 4", "medium", "Neha R.", 0, now),
        ]
        db.executemany(
            "INSERT INTO incidents (zone_id, type, description, severity, reported_by, resolved, created_at) VALUES (?,?,?,?,?,?,?)",
            incidents,
        )

        tasks = [
            ("Raj K.", 2, "Redirect fans from Gate 2 to Gate 1", "pending", now),
            ("Priya S.", 5, "Reboot POS terminal #3", "pending", now),
            ("Amit D.", 7, "Escort medical team to Restrooms North", "pending", now),
            ("Neha R.", 4, "Verify vendor credentials at Gate 4", "pending", now),
            ("Sunil M.", 1, "Prepare Gate 1 for overflow traffic", "pending", now),
        ]
        db.executemany(
            "INSERT INTO staff_tasks (staff_name, zone_id, task, status, assigned_at) VALUES (?,?,?,?,?)",
            tasks,
        )

        db.commit()

    db.close()


# ---------------------------------------------------------------------------
# Utility
# ---------------------------------------------------------------------------
def _calc_status(current_count: int, capacity: int) -> str:
    ratio = current_count / capacity if capacity else 0
    if ratio > 0.8:
        return "red"
    elif ratio > 0.5:
        return "amber"
    return "green"


def _row_to_dict(row):
    return dict(row) if row else None


# ---------------------------------------------------------------------------
# HTML routes
# ---------------------------------------------------------------------------
@app.route("/")
def fan_view():
    return render_template("fan.html")


@app.route("/dashboard")
def dashboard_view():
    return render_template("dashboard.html")


@app.route("/staff")
def staff_view():
    return render_template("staff.html")


# ---------------------------------------------------------------------------
# API — Zones
# ---------------------------------------------------------------------------
@app.route("/api/zones", methods=["GET"])
def api_zones():
    db = get_db()
    rows = db.execute("SELECT * FROM zones ORDER BY id").fetchall()
    return jsonify([_row_to_dict(r) for r in rows])


@app.route("/api/zones/<int:zone_id>/update", methods=["POST"])
def api_zone_update(zone_id):
    db = get_db()
    data = request.get_json(force=True)

    zone = db.execute("SELECT * FROM zones WHERE id = ?", (zone_id,)).fetchone()
    if not zone:
        return jsonify({"error": "Zone not found"}), 404

    current_count = data.get("current_count", zone["current_count"])
    wait_min = data.get("wait_min", zone["wait_min"])
    status = _calc_status(current_count, zone["capacity"])

    db.execute(
        "UPDATE zones SET current_count = ?, wait_min = ?, status = ? WHERE id = ?",
        (current_count, wait_min, status, zone_id),
    )
    db.commit()
    return jsonify({"ok": True, "status": status})


# ---------------------------------------------------------------------------
# API — Incidents
# ---------------------------------------------------------------------------
@app.route("/api/incidents", methods=["GET"])
def api_incidents():
    db = get_db()
    rows = db.execute(
        """
        SELECT i.*, z.name AS zone_name
        FROM incidents i
        JOIN zones z ON z.id = i.zone_id
        WHERE i.resolved = 0
        ORDER BY i.created_at DESC
        """
    ).fetchall()
    return jsonify([_row_to_dict(r) for r in rows])


@app.route("/api/incidents", methods=["POST"])
def api_incident_create():
    db = get_db()
    data = request.get_json(force=True)
    now = datetime.utcnow().isoformat()
    db.execute(
        """
        INSERT INTO incidents (zone_id, type, description, severity, reported_by, resolved, created_at)
        VALUES (?, ?, ?, ?, ?, 0, ?)
        """,
        (
            data["zone_id"],
            data["type"],
            data["description"],
            data.get("severity", "low"),
            data.get("reported_by", "staff"),
            now,
        ),
    )
    db.commit()
    return jsonify({"ok": True}), 201


@app.route("/api/incidents/<int:inc_id>/resolve", methods=["POST"])
def api_incident_resolve(inc_id):
    db = get_db()
    db.execute("UPDATE incidents SET resolved = 1 WHERE id = ?", (inc_id,))
    db.commit()
    return jsonify({"ok": True})


# ---------------------------------------------------------------------------
# API — Staff Tasks
# ---------------------------------------------------------------------------
@app.route("/api/tasks", methods=["GET"])
def api_tasks():
    db = get_db()
    rows = db.execute(
        """
        SELECT t.*, z.name AS zone_name
        FROM staff_tasks t
        JOIN zones z ON z.id = t.zone_id
        WHERE t.status = 'pending'
        ORDER BY t.assigned_at DESC
        """
    ).fetchall()
    return jsonify([_row_to_dict(r) for r in rows])


@app.route("/api/tasks", methods=["POST"])
def api_task_create():
    db = get_db()
    data = request.get_json(force=True)
    now = datetime.utcnow().isoformat()
    db.execute(
        """
        INSERT INTO staff_tasks (staff_name, zone_id, task, status, assigned_at)
        VALUES (?, ?, ?, 'pending', ?)
        """,
        (data["staff_name"], data["zone_id"], data["task"], now),
    )
    db.commit()
    return jsonify({"ok": True}), 201


@app.route("/api/tasks/<int:task_id>/done", methods=["POST"])
def api_task_done(task_id):
    db = get_db()
    db.execute("UPDATE staff_tasks SET status = 'done' WHERE id = ?", (task_id,))
    db.commit()
    return jsonify({"ok": True})


# ---------------------------------------------------------------------------
# API — Recommendation
# ---------------------------------------------------------------------------
@app.route("/api/recommend", methods=["GET"])
def api_recommend():
    db = get_db()
    row = db.execute(
        """
        SELECT * FROM zones
        WHERE name LIKE 'Gate%'
        ORDER BY current_count ASC
        LIMIT 1
        """
    ).fetchone()
    return jsonify(_row_to_dict(row) if row else {})


# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    init_db()
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port, debug=False)
