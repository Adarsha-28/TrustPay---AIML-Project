# train_model.py
import pandas as pd
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
import pickle

# --- Step 1: Load Dataset ---
df = pd.read_csv("fraud_dataset.csv")

# --- Step 2: Take smaller subset to speed up training ---
df_sample = df.sample(frac=0.1, random_state=42)  # use 10% of data (~fast)

# --- Step 3: Features & Target ---
features = ["step","type","amount","oldbalanceOrg","newbalanceOrig","oldbalanceDest","newbalanceDest"]
X = df_sample[features].copy()
y = df_sample["isFraud"]

# --- Step 4: Encode 'type' column ---
type_encoder = LabelEncoder()
X["type"] = type_encoder.fit_transform(X["type"])

# --- Step 5: Scale features ---
scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)

# --- Step 6: Train/Test Split ---
X_train, X_test, y_train, y_test = train_test_split(X_scaled, y, test_size=0.2, random_state=42)

# --- Step 7: Train RandomForest (fast version) ---
model = RandomForestClassifier(
    n_estimators=100,   # number of trees
    max_depth=8,        # limit depth for speed
    random_state=42,
    n_jobs=-1           # use all CPU cores
)
model.fit(X_train, y_train)

# --- Step 8: Save model, scaler, encoder ---
pickle.dump(model, open("payment_fraud_model.pkl", "wb"))
pickle.dump(scaler, open("payment_scaler.pkl", "wb"))
pickle.dump(type_encoder, open("type_encoder.pkl", "wb"))

# --- Step 9: Print completion ---
print("✅ Training complete!")
print("Files saved: payment_fraud_model.pkl, payment_scaler.pkl, type_encoder.pkl")
