import sqlite3

conn = sqlite3.connect("trustpay.db")
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS incoming_transactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    step INTEGER,
    type TEXT,
    amount REAL,
    oldOrig REAL,
    newOrig REAL,
    oldDest REAL,
    newDest REAL
)
""")

conn.commit()
conn.close()
print("incoming_transactions table created successfully!")
