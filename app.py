import streamlit as st
import pickle
import pandas as pd
import numpy as np
from database import insert_transaction, fetch_transactions
from sklearn.preprocessing import LabelEncoder
import hashlib
import sqlite3
from datetime import datetime
import matplotlib.pyplot as plt

# Load your trained model
model = pickle.load(open("payment_fraud_model.pkl", "rb"))
types = ["PAYMENT", "TRANSFER", "CASH_OUT", "DEBIT", "CASH_IN"]
le = LabelEncoder().fit(types)

# Create table if it doesn't exist
def create_incoming_table():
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

create_incoming_table()

# --- Session State for Login ---
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

# --- Page Config ---
st.set_page_config(
    page_title="💳 TrustPay Payment Fraud Detection", layout="wide")

# --- CSS Styling ---
st.markdown("""
<style>
body {background: linear-gradient(to right, #f3f8ff, #e9f0ff); font-family: 'Segoe UI', sans-serif;}

/* Buttons */
.stButton>button {
    background-color: #1a73e8; color:white; font-weight:bold;
    border-radius:10px; height:3em; width:100%; transition:0.3s;
}
.stButton>button:hover {background-color:#0b59d1;}

/* Sidebar */
[data-testid="stSidebar"] {background: linear-gradient(180deg, #1a237e, #3949ab, #5c6bc0); color:white;}
[data-testid="stSidebar"] * {color:white !important;}

/* Feature & Cards */
.feature-box, .card, .metric-card {
    background: linear-gradient(135deg, #e3f2fd, #bbdefb);
    border-radius:15px; padding:20px; margin-bottom:15px;
    box-shadow:0 8px 20px rgba(0,0,0,0.1);
    transition: transform 0.3s, box-shadow 0.3s, background 0.3s;
}
.feature-box:hover, .card:hover, .metric-card:hover {
    transform: scale(1.03);
    box-shadow:0 12px 30px rgba(0,0,0,0.2);
    background: linear-gradient(135deg, #bbdefb, #90caf9);
}
.card-title {font-size:24px; font-weight:bold; color:#1a237e; margin-bottom:10px;}
.card-content {font-size:16px; color:#0d47a1;}
.feature-list li {margin-bottom:8px; font-size:16px; color:#0d47a1;}

/* Prediction Box */
.prediction-box {border-radius:12px; padding:20px; text-align:center; font-size:20px; font-weight:bold; margin-top:15px;}

/* Metrics Cards */
.metric-value {font-size:28px; font-weight:bold; color:#b71c1c;}
.metric-label {font-size:16px; color:#b71c1c;}

/* DataFrame Hover */
.stDataFrame tbody tr:hover {background-color:#e3f2fd !important;}
</style>
""", unsafe_allow_html=True)

# --- App Title ---


def app_title():
    st.markdown("""
    <h1 style='text-align:center; font-size:48px; font-weight:bold; margin-bottom:20px;'>
        <span>💳</span>
        <span style='background: linear-gradient(to right, #2196f3, #1a237e);
                     -webkit-background-clip: text;
                     -webkit-text-fill-color: transparent;'>TrustPay Payment Fraud Detection</span>
    </h1>
    """, unsafe_allow_html=True)

# --- Login Functions ---


def create_users_table():
    conn = sqlite3.connect("trustpay.db")
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()


def verify_user(username, password):
    conn = sqlite3.connect("trustpay.db")
    cursor = conn.cursor()
    cursor.execute(
        "SELECT password_hash FROM users WHERE username=?", (username,))
    row = cursor.fetchone()
    conn.close()
    if row:
        hashed = hashlib.sha256(password.encode()).hexdigest()
        return hashed == row[0]
    return False


def add_admin_user():
    conn = sqlite3.connect("trustpay.db")
    cursor = conn.cursor()
    hashed = hashlib.sha256("admin".encode()).hexdigest()
    try:
        cursor.execute(
            "INSERT INTO users (username, password_hash) VALUES (?, ?)", ("admin", hashed))
        conn.commit()
    except sqlite3.IntegrityError:
        pass
    conn.close()


def login_page():
    app_title()
    st.header("💳 Login")
    username = st.text_input("Username")
    password = st.text_input("Password", type="password")
    if st.button("Login"):
        if verify_user(username, password):
            st.session_state.logged_in = True
            st.success("Logged in successfully!")
        else:
            st.error("Invalid credentials")

# --- Pages ---


def dashboard_page():
    app_title()
    st.header("🔍 Enter Transaction Details")
    # Input columns
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        step = st.number_input("Step", min_value=0)
    with col2:
        type_ = st.selectbox("Transaction Type", [
                             "PAYMENT", "TRANSFER", "CASH_OUT", "DEBIT", "CASH_IN"])
    with col3:
        amount = st.number_input("Amount (₹)", min_value=0.0, format="%.2f")
    with col4:
        oldOrig = st.number_input(
            "Old Balance Origin", min_value=0.0, format="%.2f")
        newOrig = st.number_input(
            "New Balance Origin", min_value=0.0, format="%.2f")
        oldDest = st.number_input(
            "Old Balance Destination", min_value=0.0, format="%.2f")
        newDest = st.number_input(
            "New Balance Destination", min_value=0.0, format="%.2f")

    if st.button("🚀 Predict Transaction"):
        type_encoded = LabelEncoder().fit(
            ["PAYMENT", "TRANSFER", "CASH_OUT", "DEBIT", "CASH_IN"]).transform([type_])[0]
        X = [[step, type_encoded, amount, oldOrig, newOrig, oldDest, newDest]]
        prediction = model.predict(X)[0]
        result = "Fraud" if prediction == 1 else "Legit"
        color = "#E53935" if result == "Fraud" else "#4CAF50"
        insert_transaction(step, type_, amount, oldOrig,
                           newOrig, oldDest, newDest, result)
        st.markdown(
            f"<div class='prediction-box' style='color:white; background-color:{color}'>{result}</div>", unsafe_allow_html=True)

from datetime import datetime
import pandas as pd
from streamlit_autorefresh import st_autorefresh
from database import fetch_transactions, insert_transaction
import random
import pickle
from sklearn.preprocessing import LabelEncoder

# Load model once
model = pickle.load(open("payment_fraud_model.pkl", "rb"))
types = ["PAYMENT", "TRANSFER", "CASH_OUT", "DEBIT", "CASH_IN"]
le = LabelEncoder().fit(types)

def generate_transaction():
    step = random.randint(1, 100)
    type_ = random.choice(types)
    oldOrig = round(random.uniform(100, 10000), 2)
    amount = round(random.uniform(10, oldOrig), 2)
    newOrig = oldOrig - amount
    oldDest = round(random.uniform(100, 5000), 2)
    newDest = oldDest + amount
    return step, type_, amount, oldOrig, newOrig, oldDest, newDest

def predict_and_store(txn):
    step, type_, amount, oldOrig, newOrig, oldDest, newDest = txn
    type_encoded = le.transform([type_])[0]
    X = [[step, type_encoded, amount, oldOrig, newOrig, oldDest, newDest]]
    prediction = model.predict(X)[0]
    result = "Fraud" if prediction == 1 else "Legit"
    insert_transaction(step, type_, amount, oldOrig, newOrig, oldDest, newDest, result)
    return result

def transactions_page():
    # --- Auto-refresh every 4 seconds ---
    st_autorefresh(interval=4000, limit=None, key="transactions_autorefresh")

    app_title()
    st.header("📜 Recent Transactions")

    # --- Generate new transaction & predict ---
    new_txn = generate_transaction()
    result = predict_and_store(new_txn)
    st.success(f"New transaction processed: {new_txn[1]} of ₹{new_txn[2]:.2f} → Prediction: {result}")

    # --- Display last refresh time ---
    st.markdown(f"**Last refreshed at:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    rows = fetch_transactions()
    if rows:
        df = pd.DataFrame(
            rows,
            columns=["ID","Step","Type","Amount","OldOrig","NewOrig","OldDest","NewDest","Prediction","Time"]
        )

        # Filter by prediction
        filter_type = st.selectbox("Filter by Prediction", ["All", "Legit", "Fraud"])
        if filter_type != "All":
            df = df[df["Prediction"] == filter_type]

        # Display table
        st.dataframe(df, use_container_width=True)

        # Download CSV
        st.download_button(
            "⬇️ Download CSV",
            df.to_csv(index=False).encode('utf-8'),
            "transactions.csv",
            "text/csv"
        )
    else:
        st.info("No transactions yet.")

def analytics_page():
    app_title()
    st_autorefresh(interval=4000, key="analytics_autorefresh")
    st.header("📊 Analytics Dashboard")

    rows = fetch_transactions()
    if rows:
        df = pd.DataFrame(
            rows,
            columns=["ID","Step","Type","Amount","OldOrig","NewOrig","OldDest","NewDest","Prediction","Time"]
        )

        # --- Summary Metrics ---
        total_txn = len(df)
        total_fraud = sum(df["Prediction"] == "Fraud")
        total_legit = sum(df["Prediction"] == "Legit")
        total_amount = df["Amount"].sum()
        avg_amount = df["Amount"].mean()
        max_amount = df["Amount"].max()

        st.subheader("📌 Summary Metrics")
        col1, col2, col3 = st.columns(3)
        col1.markdown(
            f"<div class='metric-card'><div class='metric-value'>{total_txn}</div><div class='metric-label'>Total Transactions</div></div>",
            unsafe_allow_html=True
        )
        col2.markdown(
            f"<div class='metric-card'><div class='metric-value'>{total_fraud}</div><div class='metric-label'>Fraud Transactions</div></div>",
            unsafe_allow_html=True
        )
        col3.markdown(
            f"<div class='metric-card'><div class='metric-value'>{total_legit}</div><div class='metric-label'>Legit Transactions</div></div>",
            unsafe_allow_html=True
        )

        col4, col5, col6 = st.columns(3)
        col4.markdown(
            f"<div class='metric-card'><div class='metric-value'>₹{total_amount:.2f}</div><div class='metric-label'>Total Amount</div></div>",
            unsafe_allow_html=True
        )
        col5.markdown(
            f"<div class='metric-card'><div class='metric-value'>₹{avg_amount:.2f}</div><div class='metric-label'>Average Transaction</div></div>",
            unsafe_allow_html=True
        )
        col6.markdown(
            f"<div class='metric-card'><div class='metric-value'>₹{max_amount:.2f}</div><div class='metric-label'>Max Transaction</div></div>",
            unsafe_allow_html=True
        )

        # --- Fraud vs Legit Bar Chart ---
        st.subheader("📈 Fraud vs Legit Transactions")
        fig, ax = plt.subplots(figsize=(6,4))
        ax.bar(["Legit","Fraud"], [total_legit,total_fraud], color=["#4CAF50","#E53935"])
        ax.set_ylabel("Number of Transactions")
        ax.set_title("Fraud vs Legit Transactions")
        st.pyplot(fig)

        # --- Transaction Trend Line Chart ---
        st.subheader("📈 Transaction Trend Over Steps")
        trend_df = df.groupby(["Step","Prediction"]).size().unstack(fill_value=0).sort_index()
        fig2, ax2 = plt.subplots(figsize=(8,4))
        if "Legit" in trend_df.columns:
            ax2.plot(trend_df.index, trend_df["Legit"], label="Legit", color="#4CAF50", marker='o')
        if "Fraud" in trend_df.columns:
            ax2.plot(trend_df.index, trend_df["Fraud"], label="Fraud", color="#E53935", marker='o')
        ax2.set_xlabel("Step (Hour)")
        ax2.set_ylabel("Number of Transactions")
        ax2.set_title("Transaction Trend Over Steps")
        ax2.legend()
        st.pyplot(fig2)

        # --- High-value Fraud Insights ---
        st.subheader("⚡ High-value Fraud Transactions (>90th percentile)")
        high_fraud = df[(df["Prediction"]=="Fraud") & (df["Amount"]>df["Amount"].quantile(0.9))]
        st.markdown(f"Number of high-value fraud transactions: **{len(high_fraud)}**")
        if not high_fraud.empty:
            st.dataframe(high_fraud[["Step","Type","Amount","OldOrig","NewOrig","OldDest","NewDest","Prediction"]])
    else:
        st.warning("Not enough data to display analytics.")


def dashboard_page():
    app_title()
    st.header("🔍 Enter Transaction Details")

    # --- Input Columns ---
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        step = st.number_input(
            "Step",
            min_value=0,
            help="Transaction step (hour of simulation)"
        )
        st.markdown("<div class='feature-box'>Step</div>", unsafe_allow_html=True)

    with col2:
        type_ = st.selectbox(
            "Transaction Type",
            ["PAYMENT", "TRANSFER", "CASH_OUT", "DEBIT", "CASH_IN"]
        )
        st.markdown("<div class='feature-box'>Transaction Type</div>", unsafe_allow_html=True)

    with col3:
        amount = st.number_input(
            "Amount (₹)",
            min_value=0.0,
            format="%.2f"
        )
        st.markdown("<div class='feature-box'>Amount</div>", unsafe_allow_html=True)

    with col4:
        oldOrig = st.number_input(
            "Old Balance Origin",
            min_value=0.0,
            format="%.2f"
        )
        newOrig = st.number_input(
            "New Balance Origin",
            min_value=0.0,
            format="%.2f"
        )
        oldDest = st.number_input(
            "Old Balance Destination",
            min_value=0.0,
            format="%.2f"
        )
        newDest = st.number_input(
            "New Balance Destination",
            min_value=0.0,
            format="%.2f"
        )
        st.markdown("<div class='feature-box'>Balances</div>", unsafe_allow_html=True)

    # --- Extra Derived Features ---
    st.subheader("⚡ Extra Features (Auto-calculated)")
    col1, col2 = st.columns(2)

    with col1:
        amt_ratio = amount / (oldOrig + 1e-6)
        st.metric("Amount / Old Balance Ratio", f"{amt_ratio:.2f}")

    with col2:
        balance_change = newOrig - oldOrig
        st.metric("Balance Change (Origin)", f"{balance_change:.2f}")

    # --- Prediction Button ---
    if st.button("🚀 Predict Transaction"):
        # Encode type
        type_encoded = LabelEncoder().fit(
            ["PAYMENT", "TRANSFER", "CASH_OUT", "DEBIT", "CASH_IN"]
        ).transform([type_])[0]

        X = [[step, type_encoded, amount, oldOrig, newOrig, oldDest, newDest]]
        prediction = model.predict(X)[0]

        result = "Fraud" if prediction == 1 else "Legit"
        color = "#E53935" if result == "Fraud" else "#4CAF50"

        # Insert into DB
        insert_transaction(step, type_, amount, oldOrig, newOrig, oldDest, newDest, result)

        # Display Result
        st.markdown(
            f"<div class='prediction-box' style='color:white; background-color:{color}; border:2px solid {color}'>Result: {result}</div>",
            unsafe_allow_html=True
        )

    # --- Summary Metrics ---
    st.subheader("📊 Summary Metrics")
    rows = fetch_transactions()
    if rows:
        df = pd.DataFrame(
            rows,
            columns=["ID", "Step", "Type", "Amount", "OldOrig", "NewOrig", "OldDest", "NewDest", "Prediction", "Time"]
        )

        total_txn = len(df)
        total_fraud = sum(df["Prediction"] == "Fraud")
        total_legit = sum(df["Prediction"] == "Legit")

        col1, col2, col3 = st.columns(3)
        col1.markdown(
            f"<div class='metric-card'><div class='metric-value'>{total_txn}</div><div class='metric-label'>Total Transactions</div></div>",
            unsafe_allow_html=True
        )
        col2.markdown(
            f"<div class='metric-card'><div class='metric-value'>{total_fraud}</div><div class='metric-label'>Fraud Transactions</div></div>",
            unsafe_allow_html=True
        )
        col3.markdown(
            f"<div class='metric-card'><div class='metric-value'>{total_legit}</div><div class='metric-label'>Legit Transactions</div></div>",
            unsafe_allow_html=True
        )

    # --- Quick Analytics ---
    if rows:
        st.subheader("📈 Quick Analytics")
        st.subheader("📈 Transactions Trend Over Time")

        trend_df = df.groupby(["Step", "Prediction"]).size().unstack(fill_value=0).sort_index()

        fig2, ax2 = plt.subplots(figsize=(8, 4))
        if "Legit" in trend_df.columns:
            ax2.plot(trend_df.index, trend_df["Legit"], label="Legit", color="#4CAF50", marker='o')
        if "Fraud" in trend_df.columns:
            ax2.plot(trend_df.index, trend_df["Fraud"], label="Fraud", color="#E53935", marker='o')

        ax2.set_xlabel("Step (Hour)")
        ax2.set_ylabel("Number of Transactions")
        ax2.set_title("Transaction Trend Over Steps")
        ax2.legend()
        st.pyplot(fig2)



def about_page():
    app_title()
    st.header("ℹ️ About TrustPay")

    # --- Project Description ---
    st.markdown("""
    <div class='card'>
        <div class='card-title'>What is TrustPay?</div>
        <div class='card-content'>
            TrustPay is an AI-powered online payment fraud detection system that identifies suspicious transactions in real-time. 
            It leverages machine learning models to analyze transaction patterns and detect fraud before it happens, ensuring safer digital payments for businesses and customers.
        </div>
    </div>
    """, unsafe_allow_html=True)

    # --- Core Features ---
    st.markdown("""
    <div class='card'>
        <div class='card-title'>Core Features</div>
        <ul class='feature-list'>
            <li>Real-time fraud prediction for online transactions</li>
            <li>Interactive and visually appealing dashboard</li>
            <li>Analytics with charts and transaction trends</li>
            <li>Secure storage using SQLite database</li>
            <li>CSV download for transaction history</li>
            <li>Admin login with authentication</li>
        </ul>
    </div>
    """, unsafe_allow_html=True)

    # --- Tech Stack ---
    st.markdown("""
    <div class='card'>
        <div class='card-title'>Tech Stack</div>
        <ul class='feature-list'>
            <li>Python | Streamlit | Scikit-learn</li>
            <li>Pandas | NumPy | Matplotlib | Seaborn</li>
            <li>SQLite for secure database storage</li>
            <li>HTML & CSS for custom UI styling</li>
        </ul>
    </div>
    """, unsafe_allow_html=True)

    # --- Team Info ---
    st.markdown("""
    <div class='card'>
        <div class='card-title'>Team</div>
        <ul class='feature-list'>
            <li>Project Lead: Adarsha</li>
        </ul>
    </div>
    """, unsafe_allow_html=True)

    # --- Contact Info ---
    st.markdown("""
    <div class='card'>
        <div class='card-title'>Contact</div>
        <div class='card-content'>
            📧 Email: support@trustpay.com<br>
            🌐 Website: www.trustpay.com<br>
            📞 Phone: +91 98765 43210
        </div>
    </div>
    """, unsafe_allow_html=True)

    # --- Fun Stats / Call-to-Action ---
    st.markdown("""
    <div class='card'>
        <div class='card-title'>Did you know?</div>
        <div class='card-content'>
            ✅ Over 95% of fraudulent transactions can be detected in real-time.<br>
            ✅ TrustPay helps businesses save thousands of rupees by preventing online fraud.<br>
            ✅ Safe, secure, and user-friendly interface.
        </div>
    </div>
    """, unsafe_allow_html=True)

def payments_page():
    app_title()
    st.header("💰 Payments Overview")

    rows = fetch_transactions()
    if rows:
        df = pd.DataFrame(
            rows,
            columns=["ID","Step","Type","Amount","OldOrig","NewOrig","OldDest","NewDest","Prediction","Time"]
        )

        # --- Summary Payment Metrics ---
        total_txn = len(df)
        total_amount = df['Amount'].sum()
        avg_amount = df['Amount'].mean()
        max_amount = df['Amount'].max()
        min_amount = df['Amount'].min()
        total_high_value = sum(df['Amount'] > df['Amount'].quantile(0.9))

        st.subheader("📌 Payment Metrics")
        col1, col2, col3 = st.columns(3)
        col1.markdown(
            f"<div class='metric-card'><div class='metric-value'>{total_txn}</div><div class='metric-label'>Total Transactions</div></div>",
            unsafe_allow_html=True
        )
        col2.markdown(
            f"<div class='metric-card'><div class='metric-value'>₹{total_amount:.2f}</div><div class='metric-label'>Total Amount</div></div>",
            unsafe_allow_html=True
        )
        col3.markdown(
            f"<div class='metric-card'><div class='metric-value'>₹{avg_amount:.2f}</div><div class='metric-label'>Average Transaction</div></div>",
            unsafe_allow_html=True
        )

        col4, col5, col6 = st.columns(3)
        col4.markdown(
            f"<div class='metric-card'><div class='metric-value'>₹{max_amount:.2f}</div><div class='metric-label'>Max Transaction</div></div>",
            unsafe_allow_html=True
        )
        col5.markdown(
            f"<div class='metric-card'><div class='metric-value'>₹{min_amount:.2f}</div><div class='metric-label'>Min Transaction</div></div>",
            unsafe_allow_html=True
        )
        col6.markdown(
            f"<div class='metric-card'><div class='metric-value'>{total_high_value}</div><div class='metric-label'>High-value Transactions</div></div>",
            unsafe_allow_html=True
        )

        # --- Step-wise Payment Trend ---
        st.subheader("📈 Step-wise Payment Trend")
        step_trend = df.groupby("Step")["Amount"].sum()
        fig, ax = plt.subplots(figsize=(8,4))
        ax.plot(step_trend.index, step_trend.values, marker='o', color="#1a73e8")
        ax.set_xlabel("Step (Hour)")
        ax.set_ylabel("Total Amount (₹)")
        ax.set_title("Payment Amount Trend Over Time")
        st.pyplot(fig)

        # --- Top 10 Largest Payments ---
        st.subheader("⚡ Top 10 Largest Payments")
        top_payments = df.sort_values(by="Amount", ascending=False).head(10)
        st.dataframe(top_payments[["Step","Type","Amount","OldOrig","NewOrig","OldDest","NewDest","Prediction"]])

        # --- Payment Type Distribution ---
        st.subheader("📊 Payment Type Distribution")
        type_counts = df["Type"].value_counts()
        fig2, ax2 = plt.subplots(figsize=(6,4))
        ax2.pie(type_counts, labels=type_counts.index, autopct='%1.1f%%', startangle=140, colors=plt.cm.Set3.colors)
        ax2.set_title("Payment Types")
        st.pyplot(fig2)

        # --- Extra Insight: Net Balance Changes ---
        st.subheader("💡 Net Balance Change Insights")
        df['NetOrigChange'] = df['OldOrig'] - df['NewOrig']
        df['NetDestChange'] = df['NewDest'] - df['OldDest']
        large_orig_change = df[df['NetOrigChange'] > df['NetOrigChange'].quantile(0.95)]
        st.markdown(f"Number of transactions with unusually high origin balance deduction: **{len(large_orig_change)}**")
        if not large_orig_change.empty:
            st.dataframe(large_orig_change[["Step","Type","Amount","OldOrig","NewOrig","Prediction"]])
    else:
        st.info("No payment data available.")


# --- Main App ---
create_users_table()
add_admin_user()

if not st.session_state.logged_in:
    login_page()
else:
    menu = st.sidebar.radio("📁 Navigation", [
                            "🏠 Dashboard", "🧾 Transactions", "📊 Analytics", "💰 Payments", "ℹ️ About"])
    if menu == "🏠 Dashboard":
        dashboard_page()
    elif menu == "🧾 Transactions":
        transactions_page()
    elif menu == "📊 Analytics":
        analytics_page()
    elif menu == "💰 Payments":
        payments_page()
    elif menu == "ℹ️ About":
        about_page()
