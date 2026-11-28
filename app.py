"""
Smart Support Ticket Management System - Flask backend.

Request flow for POST /api/tickets:
  JSON body -> validate -> ML classify (category + priority) -> INSERT into SQLite -> 201 JSON
"""
import os
from werkzeug.exceptions import HTTPException
from flask import Flask, jsonify, render_template, request

import db
from ml.predict import classify
from validators import (CATEGORIES, PRIORITIES, STATUSES,
                        validate_create, validate_update)


def create_app(test_config=None):
    app = Flask(__name__)
    app.config["DATABASE"] = os.path.join(app.root_path, "tickets.db")
    if test_config:
        app.config.update(test_config)
    db.init_db(app)

    # ---------- helpers ----------
    def row_to_dict(row):
        return dict(row) if row else None

    def error(message, status=400, details=None):
        body = {"error": message}
        if details:
            body["details"] = details
        return jsonify(body), status

    # ---------- CORS (lets a separately hosted frontend call the API) ----------
    @app.after_request
    def add_cors(resp):
        resp.headers["Access-Control-Allow-Origin"] = "*"
        resp.headers["Access-Control-Allow-Headers"] = "Content-Type"
        resp.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, PATCH, DELETE, OPTIONS"
        return resp

    # ---------- page ----------
    @app.get("/")
    def index():
        return render_template("index.html", categories=CATEGORIES,
                               priorities=PRIORITIES, statuses=STATUSES)

    # ---------- CREATE ----------
    @app.post("/api/tickets")
    def create_ticket():
        data = request.get_json(silent=True)
        clean, errors = validate_create(data)
        if errors:
            return error("Validation failed", 400, errors)

        prediction = classify(clean["title"], clean["description"])     # <-- AI step
        cur = db.get_db().execute(
            """INSERT INTO tickets (title, description, customer_name, email,
                                    category, priority, category_conf, priority_conf)
               VALUES (?,?,?,?,?,?,?,?)""",
            (clean["title"], clean["description"], clean["customer_name"], clean["email"],
             prediction["category"], prediction["priority"],
             prediction["category_conf"], prediction["priority_conf"]))
        db.get_db().commit()
        row = db.get_db().execute("SELECT * FROM tickets WHERE id=?", (cur.lastrowid,)).fetchone()
        return jsonify(row_to_dict(row)), 201

    # ---------- READ (list + filters) ----------
    @app.get("/api/tickets")
    def list_tickets():
        where, params = [], []
        for field, allowed in (("category", CATEGORIES), ("priority", PRIORITIES), ("status", STATUSES)):
            value = request.args.get(field)
            if value:
                if value not in allowed:
                    return error(f"Invalid {field} filter", 400, {field: f"Must be one of {allowed}"})
                where.append(f"{field} = ?")
                params.append(value)
        sql = "SELECT * FROM tickets"
        if where:
            sql += " WHERE " + " AND ".join(where)       # column names are whitelisted above
        sql += " ORDER BY datetime(created_at) DESC, id DESC"
        rows = db.get_db().execute(sql, params).fetchall()
        return jsonify([dict(r) for r in rows])

    # ---------- READ (single) ----------
    @app.get("/api/tickets/<int:ticket_id>")
    def get_ticket(ticket_id):
        row = db.get_db().execute("SELECT * FROM tickets WHERE id=?", (ticket_id,)).fetchone()
        if row is None:
            return error("Ticket not found", 404)
        return jsonify(row_to_dict(row))

    # ---------- UPDATE ----------
    @app.route("/api/tickets/<int:ticket_id>", methods=["PUT", "PATCH"])
    def update_ticket(ticket_id):
        clean, errors = validate_update(request.get_json(silent=True))
        if errors:
            return error("Validation failed", 400, errors)
        conn = db.get_db()
        if conn.execute("SELECT 1 FROM tickets WHERE id=?", (ticket_id,)).fetchone() is None:
            return error("Ticket not found", 404)
        sets = ", ".join(f"{k} = ?" for k in clean)      # keys come from the validator whitelist
        conn.execute(f"UPDATE tickets SET {sets}, updated_at = datetime('now') WHERE id = ?",
                     [*clean.values(), ticket_id])
        conn.commit()
        row = conn.execute("SELECT * FROM tickets WHERE id=?", (ticket_id,)).fetchone()
        return jsonify(row_to_dict(row))

    # ---------- DELETE ----------
    @app.delete("/api/tickets/<int:ticket_id>")
    def delete_ticket(ticket_id):
        conn = db.get_db()
        cur = conn.execute("DELETE FROM tickets WHERE id=?", (ticket_id,))
        conn.commit()
        if cur.rowcount == 0:
            return error("Ticket not found", 404)
        return jsonify({"message": "Ticket deleted", "id": ticket_id})

    # ---------- ANALYTICS ----------
    @app.get("/api/stats")
    def stats():
        conn = db.get_db()
        total = conn.execute("SELECT COUNT(*) FROM tickets").fetchone()[0]
        by_status = {s: 0 for s in STATUSES}
        for r in conn.execute("SELECT status, COUNT(*) c FROM tickets GROUP BY status"):
            by_status[r["status"]] = r["c"]
        by_cat = {c: 0 for c in CATEGORIES}
        for r in conn.execute("SELECT category, COUNT(*) c FROM tickets GROUP BY category"):
            by_cat[r["category"]] = r["c"]
        high = conn.execute("SELECT COUNT(*) FROM tickets WHERE priority='High'").fetchone()[0]
        return jsonify({
            "total": total,
            "open": by_status["Open"] + by_status["In Progress"],   # anything not yet resolved
            "resolved": by_status["Resolved"],
            "by_status": by_status,
            "by_category": by_cat,
            "high_priority": high,
        })

    # ---------- error handlers ----------
    @app.errorhandler(404)
    def not_found(_e):
        return error("Resource not found", 404)

    @app.errorhandler(405)
    def bad_method(_e):
        return error("Method not allowed", 405)

    @app.errorhandler(FileNotFoundError)
    def model_missing(e):
        return error(str(e), 503)

    @app.errorhandler(Exception)
    def unexpected(e):
        if isinstance(e, HTTPException):              # keep 400/415/etc. as-is
            return error(e.description, e.code)
        app.logger.exception(e)
        return error("Internal server error", 500)

    return app


if __name__ == "__main__":
    create_app().run(debug=True)
