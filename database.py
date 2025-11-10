# database.py
import sqlite3
from datetime import datetime

DB_NAME = "trustpay.db"

# --- Initialize Database ---
def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            step INTEGER,
            type TEXT,
            amount REAL,
            oldbalanceOrg REAL,
            newbalanceOrig REAL,
            oldbalanceDest REAL,
            newbalanceDest REAL,
            prediction TEXT,
            time TEXT
        )
    """)
    conn.commit()
    conn.close()

# --- Insert Transaction ---
def insert_transaction(step, type_, amount, oldbalanceOrg, newbalanceOrig, oldbalanceDest, newbalanceDest, prediction):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO transactions (step,type,amount,oldbalanceOrg,newbalanceOrig,oldbalanceDest,newbalanceDest,prediction,time)
        VALUES (?,?,?,?,?,?,?,?,?)
    """, (step, type_, amount, oldbalanceOrg, newbalanceOrig, oldbalanceDest, newbalanceDest, prediction, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
    conn.commit()
    conn.close()

# --- Fetch Transactions ---
def fetch_transactions():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM transactions ORDER BY id DESC")
    rows = cursor.fetchall()
    conn.close()
    return rows

# Initialize DB on first run
init_db()
