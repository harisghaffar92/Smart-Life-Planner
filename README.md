# Smart Life Planner (PKR)

Smart Life Planner is a Python 3.10+ object-oriented CLI application built around practical everyday planning needs in Pakistan: **planning domestic trips within a PKR budget** and **managing monthly household or personal finances**. It includes JSON data persistence, `reportlab` PDF report generation, a lightweight HTML/CSS/JS preview (`frontend/index.html`), and an automated `pytest` test suite.

---

## 1. Key Features

### Pakistan Trip Planner
- Supports major Pakistani destinations (`Murree`, `Nathiagali`, `Swat`, `Kalam`, `Hunza`, `Skardu`, `Naran`, `Lahore`, `Islamabad`, and `Chitral`) with PKR cost estimates in `data/destinations.json`.
- Separates **days** from **nights**, supports **0-night day trips** (zero accommodation cost), and enforces `0 <= nights <= days`.
- Computes required rooms dynamically using `math.ceil(travellers / room_capacity)`.
- Adds a configurable **emergency allowance** (default `10%` of subtotal).
- Classifies plans as **Within Budget**, **Exactly Within Budget**, or **Over Budget** with exact shortage calculation.
- Evaluates genuinely affordable alternatives when over budget (increase budget, reduce travellers, shorten days/nights, switch destination, or adjust travel/accommodation preferences) and ranks only verified affordable options.
- Supports dynamic draft parameter editing with a safe **review -> confirm -> cancel** workflow so cancelled edits never overwrite confirmed plans.
- Generates day-wise itineraries tailored to departure city, destination, days, and nights.

### Monthly Budget Manager
- Pre-populates standard categories for **Home & Kitchen** and **Personal Finance**, while allowing custom budget types and user-defined categories.
- Prevents duplicate category names (case-insensitive) and rejects negative/non-finite planned amounts.
- Supports adding, updating, deleting, and category-filtering actual expenses with ID uniqueness and `YYYY-MM-DD` date validation.
- Computes **total planned**, **total actual**, **remaining balance**, **category & overall overspending flags**, **savings**, and **savings percentage**.
- Persists confirmed monthly budgets to JSON and exports multi-page PDF reports.

---

## 2. Project Structure

```text
Smart Life Planner/
├── config/
│   └── developer.json
├── data/
│   ├── budgets.json
│   ├── destinations.json
│   ├── reports.json
│   └── trips.json
├── frontend/
│   └── index.html
├── models/
│   ├── __init__.py
│   ├── budget.py
│   ├── destination.py
│   ├── expense.py
│   └── trip.py
├── pdf/
│   ├── __init__.py
│   └── pdf_generator.py
├── reports/
│   └── .gitkeep
├── services/
│   ├── __init__.py
│   ├── budget_manager.py
│   ├── feasibility_checker.py
│   ├── report_generator.py
│   ├── trip_calculator.py
│   ├── trip_optimizer.py
│   └── trip_planner.py
├── tests/
│   ├── __init__.py
│   ├── test_budget_manager_and_reports.py
│   ├── test_calculations.py
│   ├── test_data_manager.py
│   ├── test_models.py
│   ├── test_pdf_generator_and_cli.py
│   ├── test_trip_calculator_and_feasibility.py
│   ├── test_trip_optimizer_and_planner.py
│   └── test_validators.py
├── utils/
│   ├── __init__.py
│   ├── calculations.py
│   ├── data_manager.py
│   └── validators.py
├── .gitignore
├── main.py
├── README.md
└── requirements.txt
```

---

## 3. Installation & Setup

1. Ensure **Python 3.10+** is installed.
2. Clone the repository and enter the project folder:
   ```bash
   git clone https://github.com/harisghaffar92/Smart-Life-Planner.git
   cd Smart-Life-Planner
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

---

## 4. Running the CLI Application

Start the interactive menu:
```bash
python main.py
```

Top-level menu options:
1. **Pakistan Trip Planner**
2. **Monthly Budget Manager**
3. **View Previous Reports**
4. **Developer Information**
5. **Exit**

---

## 5. HTML Frontend Preview

Open `frontend/index.html` directly in any modern browser to visually inspect:
- Sample **Pakistan Trip Planner** breakdowns (`Lahore -> Hunza` 5D/4N and `Islamabad -> Murree` 1D/0N).
- Sample **Monthly Budget Manager** tables (`Home & Kitchen` and `Personal Finance`).
- An interactive JSON file loader to preview your own saved `data/trips.json` or `data/budgets.json` files locally without running a web server.

---

## 6. Developer Configuration (`config/developer.json`)

Developer details used in the CLI "Developer Information" screen and every PDF page footer are stored in `config/developer.json`:
```json
{
  "developer_name": "Haris",
  "github_username": "harisghaffar92",
  "email": "hghaffar9292@gmail.com"
}
```
If the file is missing or corrupted, `DataManager` safely falls back to default metadata without crashing. No secrets or credentials are stored in this file.

---

## 7. Worked Example 1: Lahore-to-Hunza Trip (5 Days / 4 Nights)

- **Inputs**:
  - Budget: `PKR 130,000`
  - Travellers: `2`
  - Destination: `Hunza` (`room_capacity = 2`, `transport = 16,000/person`, `room = 11,500/night`, `food = 2,800/person/day`, `activities = 7,500`)
  - Departure City: `Lahore`
  - Duration: `5 Days`, `4 Nights`
  - Preferences: `Standard` category (`1.0x`), `Bus` (`1.0x`), `Standard Hotel` (`1.0x`), Emergency Allowance `10%`
- **Calculation**:
  - Rooms required: `ceil(2 / 2) = 1 room`
  - Transport: `16,000 * 2 = PKR 32,000`
  - Accommodation: `11,500 * 1 * 4 = PKR 46,000`
  - Food: `2,800 * 2 * 5 = PKR 28,000`
  - Activities & Misc: `PKR 7,500`
  - Subtotal: `PKR 113,500`
  - Emergency Allowance (10%): `PKR 11,350`
  - **Total Estimated Cost**: `PKR 124,850` (`PKR 62,425` per person)
  - **Status**: `Within Budget` (Remaining: `PKR 5,150`)

---

## 8. Worked Example 2: Home & Kitchen Monthly Budget

- **Inputs**:
  - Month: `2026-11`
  - Budget Type: `Home & Kitchen`
  - Total Monthly Budget: `PKR 85,000`
- **Planned vs. Actual Sample**:
  - `Groceries`: Planned `PKR 32,000` | Actual `PKR 29,500` -> Within Plan
  - `Utilities`: Planned `PKR 14,000` | Actual `PKR 13,200` -> Within Plan
  - `Rent & Maintenance`: Planned `PKR 22,000` | Actual `PKR 22,000` -> Within Plan
  - `Gas & Electricity`: Planned `PKR 9,000` | Actual `PKR 10,400` -> **Overspent (`-PKR 1,400`)**
  - `Household Supplies`: Planned `PKR 5,000` | Actual `PKR 4,200` -> Within Plan
  - `Dining Out`: Planned `PKR 3,000` | Actual `PKR 2,500` -> Within Plan
- **Result**:
  - Total Actual: `PKR 81,800`
  - Remaining Balance: `PKR 3,200`
  - Savings Rule: `savings = max(0, total_budget - total_actual)` = `PKR 3,200` (`3.76%`)
  - Overall Overspending: `False` (Category alert raised for `Gas & Electricity`)

---

## 9. Cost Assumptions & Disclaimer

- All values in `data/destinations.json` are **approximate planning estimates in PKR**, not guaranteed market prices.
- Transport, hotel, and meal prices in Pakistan fluctuate significantly by season (summer peak vs. off-season), fuel prices, and booking lead time.
- Multipliers scale baseline `Standard / Bus / Standard Hotel` estimates (`Budget: 0.85x`, `Premium: 1.40x`, `Guesthouse: 0.80x`, `Luxury: 1.50x`, `Train: 1.10x`, `Private Car: 1.35x`, `Air: 1.85x`).

---

## 10. Data Persistence vs. Reset Transparency

- Confirmed trips are saved to `data/trips.json`, confirmed monthly budgets to `data/budgets.json`, and PDF export history to `data/reports.json`.
- Unconfirmed draft changes stay in memory only until you explicitly confirm them; choosing **Cancel Draft Changes** restores the previous confirmed state without touching disk files.
- If any JSON file is missing or corrupted, `DataManager` logs a warning and falls back safely to empty lists (or re-seeds `data/destinations.json`).
- **How to Reset Data**:
  - To clear saved trips, reset `data/trips.json` to `{"trips": []}`.
  - To clear saved budgets, reset `data/budgets.json` to `{"budgets": []}`.
  - To clear report history, reset `data/reports.json` to `{"reports": []}` and remove generated `.pdf` files from `reports/` (keeping `reports/.gitkeep`).

---

## 11. PDF Report Generation Notes

- PDF export is gated behind confirmation (`trip.confirmed` / `budget.confirmed` must be `True`).
- `reports/` is created automatically if missing.
- Every PDF receives a unique timestamped filename (`trip_<dest>_YYYYMMDD_HHMMSS_<hex>.pdf` or `budget_<month>_<type>_YYYYMMDD_HHMMSS_<hex>.pdf`) so prior reports are never overwritten.
- Multi-page tables and itineraries render page numbers (`Page N`) and developer details (`developer_name`, `github_username`, `email`) in the footer of every page.

---

## 12. Automated Testing (`pytest`)

Run the full test suite (uses `tmp_path` fixtures so real `data/` and `reports/` files are untouched):
```bash
python -m pytest -v
```
Verified test run output: **71 passed** across all 8 test files in `tests/`.

---

## 13. Developer & Repository

- **Developer**: Haris
- **GitHub**: [https://github.com/harisghaffar92/Smart-Life-Planner](https://github.com/harisghaffar92/Smart-Life-Planner)
- **Email**: `hghaffar9292@gmail.com`
