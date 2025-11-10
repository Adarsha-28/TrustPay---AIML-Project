import sqlite3
import pandas as pd

conn = sqlite3.connect("trustpay.db")

# Show all table names (optional)
tables = pd.read_sql_query("SELECT name FROM sqlite_master WHERE type='table';", conn)
print("Available tables:\n", tables, "\n")

# Read all rows from your transactions table
df = pd.read_sql_query("SELECT * FROM transactions", conn)

# Display all stored transactions
print("\nAll stored transactions in trustpay.db:\n")
print(df)

# Show count
print(f"\nTotal transactions stored: {len(df)}")

conn.close()
