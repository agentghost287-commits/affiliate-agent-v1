import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path(os.getenv("AFFILIATE_DB_PATH", "data/affiliate.db"))
COLUMNS = [
    "product", "platform", "category", "price", "commission_pct", "rating",
    "sales_signal", "affiliate_url", "notes", "stock_status", "checked_at",
    "clicks", "orders", "commission_earned", "created_at", "updated_at",
]

def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with connect() as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product TEXT NOT NULL,
            platform TEXT NOT NULL,
            category TEXT DEFAULT '',
            price REAL DEFAULT 0,
            commission_pct REAL DEFAULT 0,
            rating REAL DEFAULT 0,
            sales_signal INTEGER DEFAULT 50,
            affiliate_url TEXT DEFAULT '',
            notes TEXT DEFAULT '',
            stock_status TEXT DEFAULT 'Belum dicek',
            checked_at TEXT DEFAULT '',
            clicks INTEGER DEFAULT 0,
            orders INTEGER DEFAULT 0,
            commission_earned REAL DEFAULT 0,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )""")
        conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_products_unique ON products(product, platform, affiliate_url)")
        conn.execute("""CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT DEFAULT '',
            updated_at TEXT NOT NULL
        )""")
        conn.commit()

def get_setting(key, default=""):
    init_db()
    with connect() as conn:
        row = conn.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
    return row["value"] if row else default

def set_setting(key, value):
    init_db()
    with connect() as conn:
        conn.execute(
            "INSERT INTO settings(key,value,updated_at) VALUES(?,?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at",
            (key, value, now()),
        )
        conn.commit()

def now():
    return datetime.now(timezone.utc).isoformat()

def list_products(search=""):
    init_db()
    with connect() as conn:
        if search:
            rows = conn.execute(
                "SELECT * FROM products WHERE product LIKE ? OR category LIKE ? OR platform LIKE ? ORDER BY updated_at DESC",
                (f"%{search}%", f"%{search}%", f"%{search}%"),
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM products ORDER BY updated_at DESC").fetchall()
    return [dict(r) for r in rows]

def add_product(data):
    init_db()
    ts = now()
    values = [data.get(c, "") for c in COLUMNS[:-2]] + [ts, ts]
    with connect() as conn:
        cur = conn.execute(
            f"INSERT INTO products ({','.join(COLUMNS)}) VALUES ({','.join('?' for _ in COLUMNS)})",
            values,
        )
        conn.commit()
        return cur.lastrowid

def update_product(product_id, data):
    init_db()
    fields = [c for c in COLUMNS if c not in {"created_at"}]
    values = [data.get(c, "") for c in fields[:-1]] + [now(), product_id]
    with connect() as conn:
        conn.execute(f"UPDATE products SET {','.join(c+'=?' for c in fields)} WHERE id=?", values)
        conn.commit()

def delete_product(product_id):
    init_db()
    with connect() as conn:
        conn.execute("DELETE FROM products WHERE id=?", (product_id,))
        conn.commit()
