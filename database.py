"""
database.py — Gestion SQLite
Stocke l'historique des prix pour suivre les évolutions dans le temps.
"""

import sqlite3
from datetime import datetime

DB_PATH = "veille_prix.db"


def init_db():
    """Crée les tables si elles n'existent pas encore."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS prix (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            date        TEXT NOT NULL,
            produit     TEXT NOT NULL,
            concurrent  TEXT NOT NULL,
            url         TEXT,
            prix        REAL,
            disponible  INTEGER,   -- 1 = en stock, 0 = rupture
            note        TEXT
        )
    """)
    conn.commit()
    conn.close()


def sauvegarder(produit, concurrent, url, prix, disponible, note=""):
    """Insère une nouvelle ligne de prix dans l'historique."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        INSERT INTO prix (date, produit, concurrent, url, prix, disponible, note)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        datetime.now().strftime("%Y-%m-%d %H:%M"),
        produit,
        concurrent,
        url,
        prix,
        1 if disponible else 0,
        note
    ))
    conn.commit()
    conn.close()


def historique(produit, concurrent, limite=10):
    """Retourne les N derniers prix enregistrés pour un produit/concurrent."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        SELECT date, prix, disponible
        FROM prix
        WHERE produit = ? AND concurrent = ?
        ORDER BY id DESC
        LIMIT ?
    """, (produit, concurrent, limite))
    rows = c.fetchall()
    conn.close()
    return rows


def tous_les_prix(produit):
    """Retourne tous les prix du dernier scan pour un produit donné."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        SELECT concurrent, prix, disponible, date
        FROM prix
        WHERE produit = ?
        AND id IN (
            SELECT MAX(id) FROM prix
            WHERE produit = ?
            GROUP BY concurrent
        )
        ORDER BY prix ASC
    """, (produit, produit))
    rows = c.fetchall()
    conn.close()
    return rows