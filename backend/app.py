import os
from contextlib import closing

import psycopg2
from flask import Flask, jsonify, request

app = Flask(__name__)
_table_ready = False


def get_conn():
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "db"),
        dbname=os.getenv("DB_NAME", "shop"),
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD", ""),
        connect_timeout=3,
    )


def run(sql, params=(), fetch=False):
    with closing(get_conn()) as conn:
        with conn, conn.cursor() as cur:
            cur.execute(sql, params)
            return cur.fetchall() if fetch else None


def ensure_table():
    global _table_ready
    if not _table_ready:
        run(
            "CREATE TABLE IF NOT EXISTS items ("
            "id SERIAL PRIMARY KEY, name TEXT NOT NULL, "
            "created_at TIMESTAMP DEFAULT NOW())"
        )
        _table_ready = True


@app.route("/api/health")
def health():
    # Liveness: does not touch the database
    return jsonify(status="ok")


@app.route("/api/ready")
def ready():
    # Readiness: verifies the database connection
    try:
        run("SELECT 1")
        return jsonify(status="ready")
    except Exception as exc:
        return jsonify(status="db-unavailable", detail=str(exc)), 503


@app.route("/api/items", methods=["GET"])
def list_items():
    ensure_table()
    rows = run("SELECT id, name FROM items ORDER BY id DESC", fetch=True)
    return jsonify([{"id": r[0], "name": r[1]} for r in rows])


@app.route("/api/items", methods=["POST"])
def add_item():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    if not name:
        return jsonify(error="name is required"), 400
    ensure_table()
    run("INSERT INTO items (name) VALUES (%s)", (name,))
    return jsonify(status="created"), 201


@app.route("/api/items/<int:item_id>", methods=["DELETE"])
def delete_item(item_id):
    ensure_table()
    run("DELETE FROM items WHERE id = %s", (item_id,))
    return jsonify(status="deleted")
