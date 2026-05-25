"""SQLite storage for Media Center PWA (shared across all clients)."""
import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone

DB_PATH = os.environ.get("DB_PATH", "/data/mediacenter.db")

DEFAULT_SERVICES = [
    {
        "id": "radarr",
        "name": "Radarr",
        "port": "7878",
        "description": "Movie Collection",
        "color": "#F5C518",
        "dark": "#B8860B",
        "logo": "logos/radarr.png",
        "open_mode": "embed",
    },
    {
        "id": "sonarr",
        "name": "Sonarr",
        "port": "8989",
        "description": "TV Series",
        "color": "#35A8E0",
        "dark": "#1A6FA0",
        "logo": "logos/sonarr.png",
        "open_mode": "embed",
    },
    {
        "id": "bazarr",
        "name": "Bazarr",
        "port": "6767",
        "description": "Subtitles",
        "color": "#2C3E50",
        "dark": "#1A252F",
        "logo": "logos/bazarr.png",
        "open_mode": "embed",
    },
    {
        "id": "prowlarr",
        "name": "Prowlarr",
        "port": "9696",
        "description": "Indexer Manager",
        "color": "#E8712A",
        "dark": "#B84E10",
        "logo": "logos/prowlarr.png",
        "open_mode": "embed",
    },
    {
        "id": "qbittorrent",
        "name": "qBittorrent",
        "port": "8080",
        "description": "Download Client",
        "color": "#4A90D9",
        "dark": "#1A5FAA",
        "logo": "logos/qbittorrent.png",
        "open_mode": "tab",
    },
    {
        "id": "jellyseerr",
        "name": "Jellyseerr",
        "port": "5055",
        "description": "Request Manager",
        "color": "#9B72F2",
        "dark": "#5B35B8",
        "logo": "logos/jellyseerr.png",
        "open_mode": "embed",
    },
    {
        "id": "homepage",
        "name": "Homepage",
        "port": "3001",
        "description": "Service Dashboard",
        "color": "#4AB0E4",
        "dark": "#1A7AAA",
        "logo": "logos/homepage.png",
        "open_mode": "embed",
    },
]

DEFAULT_IP = "192.168.1.100"


def _now():
    return datetime.now(timezone.utc).isoformat()


@contextmanager
def get_connection():
    directory = os.path.dirname(DB_PATH)
    if directory:
        os.makedirs(directory, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    with get_connection() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS services (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                port TEXT NOT NULL,
                color TEXT NOT NULL,
                dark TEXT NOT NULL,
                logo TEXT NOT NULL DEFAULT '',
                open_mode TEXT NOT NULL DEFAULT 'embed',
                sort_order INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            """
        )
        count = conn.execute("SELECT COUNT(*) FROM services").fetchone()[0]
        if count == 0:
            seed_defaults(conn)


def seed_defaults(conn):
    ts = _now()
    order = []
    for index, svc in enumerate(DEFAULT_SERVICES):
        order.append(svc["id"])
        conn.execute(
            """
            INSERT INTO services (
                id, name, description, port, color, dark, logo, open_mode,
                sort_order, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                svc["id"],
                svc["name"],
                svc["description"],
                svc["port"],
                svc["color"],
                svc["dark"],
                svc.get("logo", ""),
                svc.get("open_mode", "embed"),
                index,
                ts,
                ts,
            ),
        )
    conn.execute(
        "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)",
        ("server_ip", DEFAULT_IP),
    )
    conn.execute(
        "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)",
        ("service_order", json.dumps(order)),
    )


def get_setting(conn, key, default=None):
    row = conn.execute(
        "SELECT value FROM settings WHERE key = ?", (key,)
    ).fetchone()
    if not row:
        return default
    return row["value"]


def set_setting(conn, key, value):
    conn.execute(
        "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)",
        (key, str(value)),
    )


def row_to_service(row):
    return {
        "id": row["id"],
        "name": row["name"],
        "description": row["description"],
        "port": row["port"],
        "color": row["color"],
        "dark": row["dark"],
        "logo": row["logo"],
        "openMode": row["open_mode"],
    }


def list_services(conn):
    order_json = get_setting(conn, "service_order", "[]")
    try:
        order = json.loads(order_json)
    except json.JSONDecodeError:
        order = []

    rows = conn.execute(
        "SELECT * FROM services ORDER BY sort_order ASC, name ASC"
    ).fetchall()
    by_id = {row["id"]: row_to_service(row) for row in rows}

    ordered = [by_id[sid] for sid in order if sid in by_id]
    for row in rows:
        svc = row_to_service(row)
        if not any(s["id"] == svc["id"] for s in ordered):
            ordered.append(svc)
    return ordered


def get_bootstrap(conn):
    services = list_services(conn)
    order = [s["id"] for s in services]
    return {
        "ip": get_setting(conn, "server_ip", DEFAULT_IP),
        "order": order,
        "services": services,
    }


def upsert_service(conn, payload, service_id=None):
    ts = _now()
    sid = service_id or payload["id"]
    existing = conn.execute(
        "SELECT id FROM services WHERE id = ?", (sid,)
    ).fetchone()

    if existing:
        conn.execute(
            """
            UPDATE services SET
                name = ?, description = ?, port = ?, color = ?, dark = ?,
                logo = ?, open_mode = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                payload["name"],
                payload.get("description", ""),
                payload["port"],
                payload["color"],
                payload["dark"],
                payload.get("logo", ""),
                payload.get("openMode", "embed"),
                ts,
                sid,
            ),
        )
    else:
        max_order = conn.execute(
            "SELECT COALESCE(MAX(sort_order), -1) FROM services"
        ).fetchone()[0]
        conn.execute(
            """
            INSERT INTO services (
                id, name, description, port, color, dark, logo, open_mode,
                sort_order, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                sid,
                payload["name"],
                payload.get("description", ""),
                payload["port"],
                payload["color"],
                payload["dark"],
                payload.get("logo", ""),
                payload.get("openMode", "embed"),
                max_order + 1,
                ts,
                ts,
            ),
        )
        order = json.loads(get_setting(conn, "service_order", "[]"))
        if sid not in order:
            order.append(sid)
            set_setting(conn, "service_order", json.dumps(order))

    row = conn.execute("SELECT * FROM services WHERE id = ?", (sid,)).fetchone()
    return row_to_service(row)


def delete_service(conn, service_id):
    conn.execute("DELETE FROM services WHERE id = ?", (service_id,))
    order = json.loads(get_setting(conn, "service_order", "[]"))
    order = [x for x in order if x != service_id]
    set_setting(conn, "service_order", json.dumps(order))


def import_if_empty(conn, payload):
    count = conn.execute("SELECT COUNT(*) FROM services").fetchone()[0]
    if count > 0:
        return False, "Database already has services"

    services = payload.get("services") or []
    if not services:
        return False, "No services to import"

    ts = _now()
    order = payload.get("order") or []
    for index, raw in enumerate(services):
        svc = {
            "id": raw.get("id") or f"service-{index}",
            "name": raw.get("name") or "Service",
            "description": raw.get("description") or raw.get("tagline") or "",
            "port": str(raw.get("port") or ""),
            "color": raw.get("color") or "#388FC9",
            "dark": raw.get("dark") or "#1A5FAA",
            "logo": raw.get("logo") or "",
            "openMode": raw.get("openMode") or raw.get("open_mode") or "embed",
        }
        conn.execute(
            """
            INSERT INTO services (
                id, name, description, port, color, dark, logo, open_mode,
                sort_order, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                svc["id"],
                svc["name"],
                svc["description"],
                svc["port"],
                svc["color"],
                svc["dark"],
                svc["logo"],
                svc["openMode"],
                index,
                ts,
                ts,
            ),
        )
        if svc["id"] not in order:
            order.append(svc["id"])

    if payload.get("ip"):
        set_setting(conn, "server_ip", payload["ip"])
    set_setting(conn, "service_order", json.dumps(order))
    return True, "Imported"
