"""REST API for Media Center PWA."""
from flask import Flask, jsonify, request

from server.db import (
    delete_service,
    get_bootstrap,
    get_connection,
    import_if_empty,
    init_db,
    list_services,
    row_to_service,
    set_setting,
    upsert_service,
)

app = Flask(__name__)
init_db()


@app.after_request
def add_headers(response):
    response.headers["Cache-Control"] = "no-store"
    return response


@app.route("/api/health")
def health():
    return jsonify({"ok": True})


@app.route("/api/bootstrap")
def bootstrap():
    with get_connection() as conn:
        return jsonify(get_bootstrap(conn))


@app.route("/api/settings", methods=["GET", "PUT"])
def settings():
    with get_connection() as conn:
        if request.method == "GET":
            data = get_bootstrap(conn)
            return jsonify({"ip": data["ip"], "order": data["order"]})

        body = request.get_json(silent=True) or {}
        if "ip" in body:
            set_setting(conn, "server_ip", str(body["ip"]).strip())
        if "order" in body and isinstance(body["order"], list):
            import json

            set_setting(conn, "service_order", json.dumps(body["order"]))
        return jsonify(get_bootstrap(conn))


@app.route("/api/services", methods=["GET", "POST"])
def services_collection():
    with get_connection() as conn:
        if request.method == "GET":
            return jsonify(list_services(conn))

        body = request.get_json(silent=True) or {}
        if not body.get("id") or not body.get("name") or not body.get("port"):
            return jsonify({"error": "id, name, and port are required"}), 400
        svc = upsert_service(conn, body)
        return jsonify(svc), 201


@app.route("/api/services/<service_id>", methods=["GET", "PUT", "DELETE"])
def service_item(service_id):
    with get_connection() as conn:
        if request.method == "GET":
            row = conn.execute(
                "SELECT * FROM services WHERE id = ?", (service_id,)
            ).fetchone()
            if not row:
                return jsonify({"error": "Not found"}), 404
            return jsonify(row_to_service(row))

        if request.method == "DELETE":
            delete_service(conn, service_id)
            return jsonify({"ok": True})

        body = request.get_json(silent=True) or {}
        body["id"] = service_id
        if not body.get("name") or not body.get("port"):
            return jsonify({"error": "name and port are required"}), 400
        svc = upsert_service(conn, body, service_id=service_id)
        return jsonify(svc)


@app.route("/api/migrate", methods=["POST"])
def migrate():
    """One-time import from browser localStorage when DB is empty."""
    body = request.get_json(silent=True) or {}
    with get_connection() as conn:
        ok, message = import_if_empty(conn, body)
        if not ok:
            return jsonify({"error": message}), 409
        return jsonify(get_bootstrap(conn))
