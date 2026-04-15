import sqlite3
from datetime import date
from pathlib import Path
from typing import Iterable

import pandas as pd


DB_PATH = Path("spending.db")


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.execute("PRAGMA journal_mode = WAL;")
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            txn_date TEXT NOT NULL,
            merchant TEXT NOT NULL,
            category TEXT NOT NULL,
            amount REAL NOT NULL CHECK(amount >= 0),
            source TEXT NOT NULL,
            external_id TEXT UNIQUE
        );
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS secrets (
            secret_key TEXT PRIMARY KEY,
            encrypted_value TEXT NOT NULL
        );
        """
    )
    conn.commit()


def add_transaction(
    conn: sqlite3.Connection,
    txn_date: date,
    merchant: str,
    category: str,
    amount: float,
    source: str = "manual",
    external_id: str | None = None,
) -> None:
    conn.execute(
        """
        INSERT OR IGNORE INTO transactions
        (txn_date, merchant, category, amount, source, external_id)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (txn_date.isoformat(), merchant.strip(), category.strip(), amount, source, external_id),
    )
    conn.commit()


def add_many_transactions(conn: sqlite3.Connection, rows: Iterable[tuple]) -> None:
    conn.executemany(
        """
        INSERT OR IGNORE INTO transactions
        (txn_date, merchant, category, amount, source, external_id)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        rows,
    )
    conn.commit()


def get_all_transactions(conn: sqlite3.Connection) -> pd.DataFrame:
    return pd.read_sql_query(
        "SELECT txn_date, merchant, category, amount, source FROM transactions ORDER BY txn_date DESC",
        conn,
    )


def upsert_secret(conn: sqlite3.Connection, key: str, encrypted_value: str) -> None:
    conn.execute(
        """
        INSERT INTO secrets (secret_key, encrypted_value)
        VALUES (?, ?)
        ON CONFLICT(secret_key) DO UPDATE SET encrypted_value = excluded.encrypted_value
        """,
        (key, encrypted_value),
    )
    conn.commit()


def get_secret(conn: sqlite3.Connection, key: str) -> str | None:
    cur = conn.execute("SELECT encrypted_value FROM secrets WHERE secret_key = ?", (key,))
    row = cur.fetchone()
    return row[0] if row else None
