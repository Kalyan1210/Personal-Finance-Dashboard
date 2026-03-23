"""Generate realistic sample CSVs for all supported bank formats."""
import os
import pandas as pd
import random
from datetime import datetime, timedelta

random.seed(42)

MERCHANTS = [
    ("Starbucks", -5.75), ("Amazon", -34.99), ("Uber", -12.50),
    ("Whole Foods Market", -87.23), ("Netflix", -15.49), ("Spotify", -9.99),
    ("Chipotle Mexican Grill", -14.25), ("CVS Pharmacy", -22.10),
    ("Shell Gas Station", -65.00), ("Target", -54.32), ("Dunkin", -4.50),
    ("Planet Fitness", -24.99), ("T-Mobile", -75.00), ("Comcast Xfinity", -89.99),
    ("Direct Deposit Payroll", 2800.00), ("Venmo Transfer", -150.00),
    ("Delta Airlines", -320.00), ("Airbnb", -245.00), ("Trader Joes", -62.15),
    ("Stop & Shop", -45.78), ("Sweetgreen", -16.50), ("DoorDash", -28.90),
    ("Grubhub", -31.45), ("Best Buy", -129.99), ("H&M", -67.00),
]

def random_date(days_back=180):
    return datetime.today() - timedelta(days=random.randint(0, days_back))

def make_rows(n=40):
    rows = []
    for _ in range(n):
        m = random.choice(MERCHANTS)
        rows.append({"merchant": m[0], "amount": m[1], "date": random_date()})
    # Always include a few income rows
    for _ in range(3):
        rows.append({"merchant": "Direct Deposit Payroll", "amount": 2800.00, "date": random_date()})
    return rows


def generate_chase(folder):
    rows = make_rows()
    data = []
    for r in rows:
        data.append({
            "Transaction Date": r["date"].strftime("%m/%d/%Y"),
            "Post Date": r["date"].strftime("%m/%d/%Y"),
            "Description": r["merchant"],
            "Category": "",
            "Type": "Sale" if r["amount"] < 0 else "Payment",
            "Amount": r["amount"],
            "Memo": "",
        })
    pd.DataFrame(data).to_csv(os.path.join(folder, "chase_checking.csv"), index=False)
    print("  ✓ chase_checking.csv")


def generate_capital_one(folder):
    rows = make_rows()
    data = []
    for r in rows:
        data.append({
            "Transaction Date": r["date"].strftime("%m/%d/%Y"),
            "Posted Date": r["date"].strftime("%m/%d/%Y"),
            "Card No.": "1234",
            "Description": r["merchant"],
            "Category": "",
            "Debit": abs(r["amount"]) if r["amount"] < 0 else "",
            "Credit": r["amount"] if r["amount"] > 0 else "",
        })
    pd.DataFrame(data).to_csv(os.path.join(folder, "capital_one_credit.csv"), index=False)
    print("  ✓ capital_one_credit.csv")


def generate_bofa(folder):
    rows = make_rows()
    data = []
    balance = 3000.0
    for r in rows:
        balance += r["amount"]
        data.append({
            "Date": r["date"].strftime("%m/%d/%Y"),
            "Description": r["merchant"],
            "Amount": r["amount"],
            "Running Bal.": round(balance, 2),
        })
    pd.DataFrame(data).to_csv(os.path.join(folder, "bofa_savings.csv"), index=False)
    print("  ✓ bofa_savings.csv")


def generate_citi(folder):
    rows = make_rows()
    data = []
    for r in rows:
        data.append({
            "Status": "Cleared",
            "Date": r["date"].strftime("%m/%d/%Y"),
            "Description": r["merchant"],
            "Debit": abs(r["amount"]) if r["amount"] < 0 else "",
            "Credit": r["amount"] if r["amount"] > 0 else "",
        })
    pd.DataFrame(data).to_csv(os.path.join(folder, "citi_card.csv"), index=False)
    print("  ✓ citi_card.csv")


if __name__ == "__main__":
    folder = "sample_csvs"
    os.makedirs(folder, exist_ok=True)
    print("Generating sample CSVs...")
    generate_chase(folder)
    generate_capital_one(folder)
    generate_bofa(folder)
    generate_citi(folder)
    print(f"\nDone → {folder}/")
