import pandas as pd
import os
import re
from datetime import datetime

# ── Bank format detection & parsing ──────────────────────────────────────────

BANK_SCHEMAS = {
    "chase": {
        "date_cols": ["Transaction Date"],
        "desc_col": "Description",
        "amount_col": "Amount",
        "type_col": "Type",
    },
    "bofa": {
        "date_cols": ["Date"],
        "desc_col": "Description",
        "amount_col": "Amount",
        "type_col": None,
    },
    "capital_one": {
        "date_cols": ["Transaction Date"],
        "desc_col": "Description",
        "debit_col": "Debit",
        "credit_col": "Credit",
        "type_col": None,
    },
    "wells_fargo": {
        "date_cols": ["Date"],
        "desc_col": "Description",
        "amount_col": "Amount",
        "type_col": None,
    },
    "citi": {
        "date_cols": ["Date"],
        "desc_col": "Description",
        "debit_col": "Debit",
        "credit_col": "Credit",
        "type_col": None,
    },
    "amex": {
        "date_cols": ["Date"],
        "desc_col": "Description",
        "amount_col": "Amount",
        "type_col": None,
    },
}


def detect_bank(df: pd.DataFrame) -> str:
    cols = set(c.strip() for c in df.columns)

    if {"Transaction Date", "Post Date", "Memo"}.issubset(cols):
        return "chase"
    if {"Transaction Date", "Posted Date", "Card No."}.issubset(cols):
        return "capital_one"
    if {"Status", "Debit", "Credit"}.issubset(cols) and "Date" in cols:
        return "citi"
    if {"Debit", "Credit"}.issubset(cols) and "Date" in cols:
        return "capital_one"
    if "Running Bal." in cols or "Running Balance" in cols:
        return "bofa"
    if "Extended Details" in cols or "Appears On Your Statement As" in cols:
        return "amex"
    # Wells Fargo has unnamed columns
    if len(df.columns) >= 5 and df.columns[2] in ["*", " ", ""]:
        return "wells_fargo"
    return "generic"


def parse_date(val):
    for fmt in ["%m/%d/%Y", "%Y-%m-%d", "%m/%d/%y", "%d/%m/%Y", "%m-%d-%Y"]:
        try:
            return datetime.strptime(str(val).strip(), fmt)
        except ValueError:
            continue
    return pd.NaT


def normalize_amount(val):
    """Convert to float; negatives = expense, positives = income."""
    try:
        cleaned = re.sub(r"[^\d\.\-]", "", str(val))
        return float(cleaned) if cleaned else None
    except Exception:
        return None


def parse_chase(df: pd.DataFrame) -> pd.DataFrame:
    df.columns = [c.strip() for c in df.columns]
    rows = []
    for _, r in df.iterrows():
        amount = normalize_amount(r.get("Amount", 0))
        rows.append({
            "date": parse_date(r.get("Transaction Date", "")),
            "description": str(r.get("Description", "")).strip(),
            "amount": amount,
            "raw_category": str(r.get("Category", "")).strip(),
            "account_type": str(r.get("Type", "")).strip(),
        })
    return pd.DataFrame(rows)


def parse_capital_one_citi(df: pd.DataFrame) -> pd.DataFrame:
    df.columns = [c.strip() for c in df.columns]
    rows = []
    for _, r in df.iterrows():
        debit = normalize_amount(r.get("Debit", "") or r.get("debit", ""))
        credit = normalize_amount(r.get("Credit", "") or r.get("credit", ""))
        if debit and not pd.isna(debit):
            amount = -abs(debit)
        elif credit and not pd.isna(credit):
            amount = abs(credit)
        else:
            amount = 0.0
        date_val = r.get("Transaction Date", r.get("Date", ""))
        rows.append({
            "date": parse_date(date_val),
            "description": str(r.get("Description", "")).strip(),
            "amount": amount,
            "raw_category": str(r.get("Category", "")).strip(),
            "account_type": "",
        })
    return pd.DataFrame(rows)


def parse_bofa(df: pd.DataFrame) -> pd.DataFrame:
    df.columns = [c.strip() for c in df.columns]
    rows = []
    for _, r in df.iterrows():
        rows.append({
            "date": parse_date(r.get("Date", "")),
            "description": str(r.get("Description", "")).strip(),
            "amount": normalize_amount(r.get("Amount", 0)),
            "raw_category": "",
            "account_type": "",
        })
    return pd.DataFrame(rows)


def parse_wells_fargo(df: pd.DataFrame) -> pd.DataFrame:
    # WF: Date, Amount, *, *, Description
    rows = []
    for _, r in df.iterrows():
        vals = list(r.values)
        rows.append({
            "date": parse_date(vals[0]),
            "description": str(vals[4]).strip() if len(vals) > 4 else "",
            "amount": normalize_amount(vals[1]),
            "raw_category": "",
            "account_type": "",
        })
    return pd.DataFrame(rows)


def parse_amex(df: pd.DataFrame) -> pd.DataFrame:
    df.columns = [c.strip() for c in df.columns]
    rows = []
    for _, r in df.iterrows():
        amount = normalize_amount(r.get("Amount", 0))
        # Amex: positive = charge (expense), flip sign
        if amount is not None:
            amount = -abs(amount)
        rows.append({
            "date": parse_date(r.get("Date", "")),
            "description": str(r.get("Description", "")).strip(),
            "amount": amount,
            "raw_category": str(r.get("Category", "")).strip(),
            "account_type": "credit",
        })
    return pd.DataFrame(rows)


def parse_generic(df: pd.DataFrame) -> pd.DataFrame:
    df.columns = [c.strip() for c in df.columns]
    col_map = {}
    for col in df.columns:
        lc = col.lower()
        if "date" in lc and "date" not in col_map:
            col_map["date"] = col
        if any(x in lc for x in ["desc", "merchant", "narr", "memo", "payee"]) and "description" not in col_map:
            col_map["description"] = col
        if "amount" in lc and "amount" not in col_map:
            col_map["amount"] = col
        if "debit" in lc:
            col_map["debit"] = col
        if "credit" in lc:
            col_map["credit"] = col

    rows = []
    for _, r in df.iterrows():
        if "amount" in col_map:
            amount = normalize_amount(r[col_map["amount"]])
        elif "debit" in col_map and "credit" in col_map:
            d = normalize_amount(r[col_map["debit"]])
            c = normalize_amount(r[col_map["credit"]])
            amount = -(abs(d) if d else 0) + (abs(c) if c else 0)
        else:
            amount = 0.0

        rows.append({
            "date": parse_date(r[col_map.get("date", df.columns[0])]),
            "description": str(r[col_map.get("description", df.columns[1] if len(df.columns) > 1 else df.columns[0])]).strip(),
            "amount": amount,
            "raw_category": "",
            "account_type": "",
        })
    return pd.DataFrame(rows)


PARSER_MAP = {
    "chase": parse_chase,
    "capital_one": parse_capital_one_citi,
    "citi": parse_capital_one_citi,
    "bofa": parse_bofa,
    "wells_fargo": parse_wells_fargo,
    "amex": parse_amex,
    "generic": parse_generic,
}

# ── Category tagging ──────────────────────────────────────────────────────────

CATEGORY_RULES = {
    "Food & Dining": [
        "restaurant", "cafe", "coffee", "starbucks", "dunkin", "mcdonald", "chipotle",
        "grubhub", "doordash", "ubereats", "pizza", "sushi", "burger", "subway",
        "panera", "sweetgreen", "chick-fil", "taco", "wendy", "diner", "eatery",
        "bakery", "smoothie", "instacart",
    ],
    "Groceries": [
        "whole foods", "trader joe", "stop & shop", "market basket", "aldi", "walmart",
        "target", "kroger", "safeway", "publix", "wegmans", "grocery", "supermarket",
        "shaws", "food lion", "hannaford",
    ],
    "Transport": [
        "uber", "lyft", "mbta", "taxi", "parking", "exxon", "shell", "bp", "mobil",
        "chevron", "gas station", "fuel", "toll", "transit", "zipcar", "enterprise",
        "hertz", "avis",
    ],
    "Rent & Utilities": [
        "rent", "electric", "eversource", "national grid", "water", "comcast",
        "verizon", "at&t", "t-mobile", "spectrum", "xfinity", "landlord", "lease",
        "nstar", "utility",
    ],
    "Entertainment": [
        "netflix", "spotify", "hulu", "disney", "prime", "youtube", "twitch",
        "cinema", "movie", "theater", "concert", "ticketmaster", "eventbrite",
        "gaming", "steam", "playstation", "xbox", "nintendo",
    ],
    "Shopping": [
        "amazon", "apple", "best buy", "costco", "h&m", "zara", "gap", "nike",
        "adidas", "nordstrom", "macy", "old navy", "uniqlo", "ebay", "etsy",
        "shopify", "wayfair",
    ],
    "Health & Fitness": [
        "cvs", "walgreens", "rite aid", "pharmacy", "doctor", "hospital", "clinic",
        "gym", "planet fitness", "anytime fitness", "dental", "optometrist",
        "health", "medical", "insurance",
    ],
    "Travel": [
        "airbnb", "hotel", "marriott", "hilton", "expedia", "booking.com",
        "airline", "delta", "united", "american air", "jetblue", "southwest",
        "flight", "airfare", "vrbo",
    ],
    "Income": [
        "payroll", "direct dep", "zelle", "venmo credit", "refund", "cashback",
        "interest", "dividend", "deposit", "salary",
    ],
    "Transfers": [
        "transfer", "zelle", "venmo", "cash app", "wire", "ach",
    ],
    "Subscriptions": [
        "subscription", "monthly", "annual fee", "membership", "patreon",
        "adobe", "microsoft", "google one", "icloud", "dropbox",
    ],
}


def categorize(description: str, raw_category: str) -> str:
    desc_lower = description.lower()
    raw_lower = raw_category.lower()

    for category, keywords in CATEGORY_RULES.items():
        for kw in keywords:
            if kw in desc_lower or kw in raw_lower:
                return category
    return "Other"


# ── Main pipeline ─────────────────────────────────────────────────────────────

def load_and_normalize(filepath: str, account_label: str = None) -> pd.DataFrame:
    """Load a single CSV, detect bank, normalize, and tag categories."""
    # Try reading with/without header skipping
    try:
        df = pd.read_csv(filepath)
    except Exception as e:
        raise ValueError(f"Could not read {filepath}: {e}")

    # Drop fully empty rows/cols
    df.dropna(how="all", inplace=True)
    df = df.loc[:, ~df.columns.str.contains("^Unnamed")]

    bank = detect_bank(df)
    parser = PARSER_MAP.get(bank, parse_generic)
    normalized = parser(df)

    # Add metadata
    normalized["bank"] = bank
    normalized["source_file"] = os.path.basename(filepath)
    normalized["account"] = account_label or os.path.splitext(os.path.basename(filepath))[0]

    # Categorize
    normalized["category"] = normalized.apply(
        lambda r: categorize(str(r.get("description", "")), str(r.get("raw_category", ""))),
        axis=1,
    )

    # Type: income vs expense
    normalized["tx_type"] = normalized["amount"].apply(
        lambda x: "income" if (x is not None and x > 0) else "expense"
    )

    # Clean up
    normalized["amount"] = pd.to_numeric(normalized["amount"], errors="coerce").fillna(0)
    normalized["date"] = pd.to_datetime(normalized["date"], errors="coerce")
    normalized.dropna(subset=["date"], inplace=True)
    normalized.sort_values("date", ascending=False, inplace=True)
    normalized.reset_index(drop=True, inplace=True)

    return normalized


def load_all_csvs(folder: str) -> pd.DataFrame:
    """Load all CSVs from a folder and merge into master DataFrame."""
    csv_files = [f for f in os.listdir(folder) if f.lower().endswith(".csv")]
    if not csv_files:
        raise FileNotFoundError(f"No CSV files found in {folder}")

    frames = []
    errors = []
    for fname in csv_files:
        fpath = os.path.join(folder, fname)
        try:
            df = load_and_normalize(fpath)
            frames.append(df)
            print(f"  ✓ {fname} → {len(df)} rows ({df['bank'].iloc[0]})")
        except Exception as e:
            errors.append((fname, str(e)))
            print(f"  ✗ {fname} → {e}")

    if not frames:
        raise ValueError("No files could be parsed.")

    master = pd.concat(frames, ignore_index=True)
    master.sort_values("date", ascending=False, inplace=True)
    master.reset_index(drop=True, inplace=True)

    if errors:
        print(f"\nWarning: {len(errors)} file(s) failed to parse.")

    return master


def save_master(df: pd.DataFrame, output_path: str = "master_transactions.csv"):
    df.to_csv(output_path, index=False)
    print(f"\n✓ Master file saved → {output_path} ({len(df)} rows)")
