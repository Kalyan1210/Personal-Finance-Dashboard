# Finance Dashboard — Local Setup

100% local. No API keys, no third-party services, nothing leaves your machine.

## Setup (one-time)

```bash
pip install -r requirements.txt
```

## Generate sample data (optional — to test before your real CSVs are ready)

```bash
python generate_samples.py
```

## Run

```bash
streamlit run app.py
```

Opens at `http://localhost:8501`

---

## Dropping in your real CSVs

Two ways:

**Option A — Upload via UI:**  
Sidebar → "Upload CSVs" → drag and drop all your bank exports at once.

**Option B — Folder mode:**  
Create a folder called `my_csvs/`, drop all exports in, then in `app.py` change:

```python
sample_dir = "sample_csvs"
```
to:
```python
sample_dir = "my_csvs"
```

---

## Supported banks (auto-detected)

| Bank | Export location |
|------|----------------|
| Chase | Account → Download → CSV |
| Capital One | Transactions → Download → CSV |
| Bank of America | Statements & Documents → CSV |
| Citi | Account Details → Download → CSV |
| Wells Fargo | Account Activity → Download → CSV |
| Amex | Statements → Download CSV |
| **Any other bank** | Generic parser handles most formats |

---

## Adding a new category rule

Open `normalizer.py` → `CATEGORY_RULES` dict → add keywords under any category or create a new one:

```python
"Subscriptions": [
    "subscription", "monthly", "your_new_keyword",
],
```

---

## Normalizer standalone use

```python
from normalizer import load_all_csvs, save_master

df = load_all_csvs("my_csvs/")
save_master(df, "master.csv")
```
