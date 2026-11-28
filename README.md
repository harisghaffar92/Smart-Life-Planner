<div align="center">

![Smart Life Planner Banner](assets/banner.svg)

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Pytest](https://img.shields.io/badge/Pytest-71%20Passed-2E7D32?style=for-the-badge&logo=pytest&logoColor=white)
![ReportLab](https://img.shields.io/badge/PDF-ReportLab-B71C1C?style=for-the-badge&logo=adobeacrobatreader&logoColor=white)
![Architecture](https://img.shields.io/badge/Design-OOP%20%26%20UML-1B4332?style=for-the-badge)
![Currency](https://img.shields.io/badge/Currency-PKR-006600?style=for-the-badge)

[Live Preview](#-live-html-preview) • [Actors & UML](#-actors--uml-diagrams) • [Architecture](#️-system-architecture) • [Worked Examples](#-worked-examples--visual-charts) • [Named Test Cases](#-automated-test-suite--named-test-cases) • [Quick Start](#-quick-start)

</div>

---

> [!NOTE]
> **Cost Estimate Disclaimer:** All destination figures in `data/destinations.json` are approximate planning estimates in **Pakistani Rupees (PKR)**, not guaranteed market prices. Seasonal demand, fuel prices, and local availability affect actual travel expenses.

---

## 🌐 Live HTML Preview

Smart Life Planner ships with a self-contained browser preview at [frontend/index.html](frontend/index.html) that displays sample **Pakistan Trip Planner** and **Monthly Budget Manager** views and lets you load your own exported `data/trips.json` or `data/budgets.json` files locally.

- **Open Online Live Preview (GitHub HTML Preview):** [Launch `frontend/index.html` Live Preview](https://htmlpreview.github.io/?https://github.com/harisghaffar92/Smart-Life-Planner/blob/main/frontend/index.html)
- **Open Locally:** Double-click `frontend/index.html` or run `start frontend/index.html` (Windows) / `open frontend/index.html` (macOS).

![Smart Life Planner Live HTML Preview](assets/live-preview.svg)

---

## ✨ Core Modules

| 🏔️ Pakistan Trip Planner | 💰 Monthly Budget Manager | 📄 PDF & 🌐 HTML Preview |
| :--- | :--- | :--- |
| • 10 Pakistani destinations in PKR | • **Home & Kitchen** & **Personal Finance** | • Multi-page **ReportLab** PDF exports |
| • Separates **Days** & **Nights** (`0` nights supported) | • User-defined custom budget types & categories | • Unique non-overwriting filenames in `reports/` |
| • Room capacity math: `ceil(travellers / capacity)` | • Duplicate-safe IDs & case-insensitive categories | • Developer footer & page numbers on every page |
| • Configurable emergency allowance (`10%` default) | • Category & overall overspending alerts | • Self-contained `frontend/index.html` preview |
| • 5 dynamic optimization strategies when over budget | • Tracks remaining balance & savings `%` | • Local JSON upload (`trips.json` / `budgets.json`) |
| • Safe **Draft → Confirm / Cancel** editing workflow | • Persistent JSON storage in `data/budgets.json` | • Resilient fallback for missing/corrupted JSON |

---

## 🎭 Actors & UML Diagrams

### System Actors

| Actor | Role in Smart Life Planner | Primary Interactions |
| :--- | :--- | :--- |
| **Traveler (End User)** | Plans domestic Pakistan trips within a PKR budget | Enters budget, travellers, days/nights, preferences; reviews optimizer alternatives; edits drafts; confirms & exports Trip PDF |
| **Household / Personal Budget User** | Manages monthly Home & Kitchen or Personal Finance budgets | Sets planned allocations, adds custom categories, logs/updates/deletes expenses, checks overspending alerts, exports Budget PDF |
| **Developer / Maintainer** | Maintains destination estimates, config, and test suite | Updates `config/developer.json` and `data/destinations.json`, runs `pytest`, inspects `frontend/index.html` |
| **Persistence & PDF Engine** | External system actor (`DataManager` + `ReportLab`) | Safely reads/writes `data/*.json`, creates `reports/`, renders multi-page PDFs with developer footers |

### 1. UML Use Case Diagram (Actors & System Boundaries)

```mermaid
flowchart LR
    Traveler(["👤 Traveler"])
    BudgetUser(["👤 Household / Budget User"])
    Developer(["👨‍💻 Developer"])
    PDFEngine(["🖨️ ReportLab & JSON Store"])

    subgraph SLP["Smart Life Planner System"]
        UC1(("Plan & Price Pakistan Trip"))
        UC2(("Evaluate Feasibility & Alternatives"))
        UC3(("Modify / Confirm / Cancel Draft"))
        UC4(("Generate Day-Wise Itinerary"))
        UC5(("Create Monthly Budget & Categories"))
        UC6(("Record & Filter Expenses"))
        UC7(("Detect Overspending & Savings"))
        UC8(("Export Confirmed PDF Report"))
        UC9(("View Report History & Dev Info"))
    end

    Traveler --> UC1
    Traveler --> UC2
    Traveler --> UC3
    Traveler --> UC4
    Traveler --> UC8

    BudgetUser --> UC5
    BudgetUser --> UC6
    BudgetUser --> UC7
    BudgetUser --> UC8

    Developer --> UC9
    UC3 --> PDFEngine
    UC5 --> PDFEngine
    UC8 --> PDFEngine
    UC9 --> PDFEngine
```

### 2. UML Class Diagram (Models, Services & Persistence)

```mermaid
classDiagram
    class Destination {
        +str name
        +str region
        +str destination_type
        +float transport_cost_per_person
        +float accommodation_cost_per_room_night
        +float food_cost_per_person_day
        +float activities_misc_cost
        +int room_capacity
        +list supported_categories
        +supports_category(category) bool
        +matches_type(dest_type) bool
    }

    class Trip {
        +str trip_id
        +float budget
        +int travellers
        +str destination
        +str departure_city
        +int days
        +int nights
        +str feasibility_status
        +float shortage
        +bool confirmed
        +clone() Trip
        +to_dict() dict
    }

    class Expense {
        +int expense_id
        +str category
        +float amount
        +str description
        +str date
        +to_dict() dict
    }

    class Budget {
        +str month
        +str budget_type
        +float total_amount
        +dict category_planned
        +list expenses
        +set custom_categories
        +bool confirmed
        +clone() Budget
    }

    class TripCostCalculator {
        +calculate(trip, destination) CostBreakdown
        +calculate_from_params(...) CostBreakdown
    }

    class TripFeasibilityChecker {
        +evaluate(budget, total_cost) FeasibilityResult
    }

    class TripOptimizer {
        +generate_alternatives(trip, current_dest, all_dests) dict
    }

    class TripPlanner {
        +deque action_history
        +Trip draft_trip
        +Trip confirmed_trip
        +create_trip(...) Trip
        +modify_trip(...) Trip
        +confirm_trip() Trip
        +cancel_draft() Trip
    }

    class MonthlyBudgetManager {
        +deque action_history
        +Budget active_budget
        +Budget confirmed_budget
        +create_budget(...) Budget
        +add_expense(...) Expense
        +get_summary() dict
        +confirm_budget() Budget
    }

    class DataManager {
        +load_destinations() dict
        +load_trips() list
        +save_trips(trips) bool
        +load_budgets() list
        +save_budgets(budgets) bool
        +load_developer_config() dict
    }

    class PDFGenerator {
        +generate_trip_pdf(trip) Path
        +generate_budget_pdf(manager) Path
    }

    Budget "1" *-- "0..*" Expense : contains
    TripPlanner "1" o-- "0..*" Destination : loads
    TripPlanner "1" --> "0..1" Trip : manages
    TripPlanner --> TripCostCalculator : uses
    TripPlanner --> TripFeasibilityChecker : uses
    TripPlanner --> TripOptimizer : uses
    TripPlanner --> DataManager : persists via
    MonthlyBudgetManager "1" --> "0..1" Budget : manages
    MonthlyBudgetManager --> DataManager : persists via
    PDFGenerator --> DataManager : reads config & reports dir
    PDFGenerator ..> Trip : exports confirmed
    PDFGenerator ..> MonthlyBudgetManager : exports confirmed
```

### 3. UML Sequence Diagram (Over-Budget Optimization, Draft Edit & PDF Export)

```mermaid
sequenceDiagram
    actor Traveler as 👤 Traveler
    participant CLI as SmartLifePlannerCLI
    participant TP as TripPlanner
    participant Calc as TripCostCalculator
    participant Opt as TripOptimizer
    participant DM as DataManager
    participant PDF as PDFGenerator

    Traveler->>CLI: Enter trip inputs (Hunza, 4 pax, 4D/3N, PKR 60,000)
    CLI->>TP: create_trip(...)
    TP->>Calc: calculate(trip, destination)
    Calc-->>TP: CostBreakdown (total_cost > 60,000)
    TP-->>CLI: Draft Trip (status="Over Budget", shortage)
    Traveler->>CLI: Request budget-saving alternatives
    CLI->>TP: get_alternatives()
    TP->>Opt: generate_alternatives(...)
    Opt-->>CLI: Ranked affordable options + exact Increase Budget
    Traveler->>CLI: Modify draft parameters (modify_trip) & Confirm
    CLI->>TP: confirm_trip()
    TP->>DM: save_trips(trips.json)
    Traveler->>CLI: Export Confirmed Trip to PDF
    CLI->>PDF: generate_trip_pdf(confirmed_trip)
    PDF->>DM: ensure_reports_dir() & load_developer_config()
    PDF-->>CLI: Unique PDF path in reports/
```

---

## 🏗️ System Architecture

```mermaid
flowchart TB
    subgraph UI["🖥️ Presentation Layer"]
        CLI["main.py<br/>Interactive Menu CLI"]
        HTML["frontend/index.html<br/>Browser Preview & JSON Viewer"]
    end

    subgraph SVC["⚙️ Service Layer (collections-powered)"]
        TP["TripPlanner<br/>deque(maxlen=20) history"]
        TC["TripCostCalculator<br/>CostBreakdown namedtuple"]
        FC["TripFeasibilityChecker<br/>FeasibilityResult namedtuple"]
        TO["TripOptimizer<br/>defaultdict + Counter ranking"]
        BM["MonthlyBudgetManager<br/>Counter + defaultdict + deque"]
        RG["ReportGenerator<br/>ReportEntry namedtuple"]
    end

    subgraph MOD["📦 Domain Models"]
        D["Destination"]
        T["Trip"]
        E["Expense"]
        B["Budget"]
    end

    subgraph CORE["🛠️ Utilities & Export"]
        VAL["utils/validators.py<br/>Finite & Boundary Guards"]
        CALC["utils/calculations.py<br/>Ceiling Rooms & Safe Math"]
        DM["utils/data_manager.py<br/>Safe JSON Persistence"]
        PDF["pdf/pdf_generator.py<br/>ReportLab Multi-Page PDFs"]
    end

    subgraph STORE["💾 Disk Storage"]
        JSON[("data/*.json &<br/>config/developer.json")]
        RPTS[("reports/*.pdf")]
    end

    CLI --> TP & BM & RG & PDF
    HTML -. "Loads sample or exported JSON" .-> JSON
    TP --> TC & FC & TO
    TP & BM --> MOD
    SVC --> VAL & CALC & DM
    PDF --> RG & DM
    DM --> JSON
    PDF --> RPTS
```

### Python `collections` Usage Across Services

| Collection | Where Used | Purpose |
| :--- | :--- | :--- |
| `namedtuple` | `TripCostCalculator`, `TripFeasibilityChecker`, `TripOptimizer`, `ReportGenerator` | Immutable structured records (`CostBreakdown`, `FeasibilityResult`, `TripAlternative`, `ReportEntry`) |
| `Counter` | `MonthlyBudgetManager`, `TripOptimizer`, `ReportGenerator` | Aggregate category spending totals, count feasible strategies, and tally report types |
| `defaultdict` | `MonthlyBudgetManager`, `TripOptimizer` | Group expenses by category and group ranked trip alternatives by strategy |
| `deque(maxlen=20)` | `TripPlanner`, `MonthlyBudgetManager` | Maintain bounded rolling activity logs across edits and confirmations |

---

## 🔄 Trip Lifecycle & Safe Confirmation

```mermaid
stateDiagram-v2
    [*] --> DraftCreated: "create_trip() + validate inputs"
    DraftCreated --> Evaluated: "TripCostCalculator + TripFeasibilityChecker"
    Evaluated --> WithinBudget: "total_cost <= budget"
    Evaluated --> OverBudget: "total_cost > budget"

    OverBudget --> Optimizing: "TripOptimizer (5 ranked strategies)"
    Optimizing --> DraftEdited: "modify_trip() dynamically"
    WithinBudget --> DraftEdited: "Optional modify_trip()"
    DraftEdited --> Evaluated: "Recalculate PKR & itinerary"

    WithinBudget --> Confirmed: "confirm_trip() -> Save trips.json"
    OverBudget --> Confirmed: "User confirms anyway -> Save trips.json"
    DraftEdited --> Restored: "cancel_draft() -> Discard uncommitted edits"
    Restored --> Confirmed: "Previous confirmed plan intact"
    Confirmed --> PDFExported: "generate_trip_pdf() -> reports/*.pdf"
```

---

## 🗺️ Pakistan Destinations Reference (PKR Estimates)

| Destination | Region | Type | Transport / Person | Room / Night | Food / Person / Day | Activities & Misc | Room Cap |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **Murree** | Punjab (Galyat) | 🏔️ Mountains | `3,500` | `7,500` | `2,200` | `3,000` | `3` |
| **Nathiagali** | KPK (Galyat) | 🏔️ Mountains | `4,200` | `9,000` | `2,400` | `3,500` | `3` |
| **Swat** | Khyber Pakhtunkhwa | 🏔️ Mountains | `6,500` | `8,000` | `2,200` | `4,500` | `3` |
| **Kalam** | Upper Swat | 🏞️ Lakes & Nature | `8,500` | `9,500` | `2,500` | `5,500` | `3` |
| **Hunza** | Gilgit-Baltistan | 🏔️ Mountains | `16,000` | `11,500` | `2,800` | `7,500` | `2` |
| **Skardu** | Gilgit-Baltistan | 🏞️ Lakes & Nature | `18,500` | `12,000` | `3,000` | `8,500` | `2` |
| **Naran** | Kaghan Valley | 🏞️ Lakes & Nature | `7,500` | `9,000` | `2,500` | `6,000` | `3` |
| **Lahore** | Punjab | 🏛️ Historical Places | `4,000` | `8,500` | `2,600` | `3,500` | `2` |
| **Islamabad** | ICT | 🏛️ Historical Places | `4,500` | `10,000` | `2,700` | `3,500` | `2` |
| **Chitral** | Khyber Pakhtunkhwa | 🏔️ Mountains | `13,500` | `8,500` | `2,400` | `5,500` | `3` |

> [!TIP]
> Baseline `Standard / Bus / Standard Hotel` estimates scale by `1.0x`. Selecting `Budget` (`0.85x`), `Premium` (`1.40x`), `Guesthouse` (`0.80x`), `Luxury` (`1.50x`), `Train` (`1.10x`), `Private Car` (`1.35x`), or `Air` (`1.85x`) adjusts the respective components transparently.

---

## 📊 Worked Examples & Visual Charts

### 1. Lahore → Hunza Trip (`5 Days / 4 Nights`, `2 Travellers`, `PKR 130,000` Budget)

```mermaid
pie showData
    title "Hunza Trip Cost Share — Total PKR 124,850 (Within PKR 130,000 Budget)"
    "Accommodation (4 Nights)" : 46000
    "Transport (2 Pax)" : 32000
    "Food (5 Days x 2 Pax)" : 28000
    "Emergency Allowance (10%)" : 11350
    "Activities & Misc" : 7500
```

<details>
<summary>📐 View Step-by-Step PKR Trip Math</summary>

| Component | Formula | Cost (PKR) |
| :--- | :--- | ---: |
| **Rooms Required** | `ceil(2 / 2)` = `1 room` | — |
| **Transport** | `16,000 × 1.0 × 2` | `32,000.00` |
| **Accommodation** | `11,500 × 1 × 4 nights` | `46,000.00` |
| **Food & Dining** | `2,800 × 2 × 5 days` | `28,000.00` |
| **Activities & Misc** | `7,500 × 1.0` | `7,500.00` |
| **Subtotal** | Sum of above | `113,500.00` |
| **Emergency Allowance (10%)** | `113,500 × 0.10` | `11,350.00` |
| **Total Estimated Cost** | `113,500 + 11,350` (`62,425 / person`) | **`124,850.00`** |
| **Feasibility** | `Within Budget` (Remaining: `+PKR 5,150.00`) | ✅ |

</details>

---

### 2. Home & Kitchen Monthly Budget (`2026-11`, Total Budget `PKR 85,000`)

```mermaid
xychart-beta
    title "Home & Kitchen: Planned (Bars) vs Actual (Line) in PKR"
    x-axis ["Groceries", "Utilities", "Rent", "Gas & Elec", "Supplies", "Dining"]
    y-axis "Amount (PKR)" 0 --> 35000
    bar [32000, 14000, 22000, 9000, 5000, 3000]
    line [29500, 13200, 22000, 10400, 4200, 2500]
```

| Category | Planned (PKR) | Actual (PKR) | Difference | Utilization | Status |
| :--- | ---: | ---: | ---: | :--- | :--- |
| **Groceries** | `32,000` | `29,500` | `+2,500` | `█████████░` 92% | 🟢 Within Plan |
| **Utilities** | `14,000` | `13,200` | `+800` | `█████████░` 94% | 🟢 Within Plan |
| **Rent & Maintenance** | `22,000` | `22,000` | `0` | `██████████` 100% | 🟢 Within Plan |
| **Gas & Electricity** | `9,000` | `10,400` | `-1,400` | `██████████!` 116% | 🔴 **Overspent** |
| **Household Supplies** | `5,000` | `4,200` | `+800` | `████████░░` 84% | 🟢 Within Plan |
| **Dining Out** | `3,000` | `2,500` | `+500` | `████████░░` 83% | 🟢 Within Plan |
| **Total / Savings** | **`85,000`** | **`81,800`** | **`+3,200`** | **Savings: `3.76%`** | 🟢 **Overall Safe** |

> [!IMPORTANT]
> **Savings Formula:** `savings = max(0.0, total_budget - total_actual)` and `savings_percentage = (savings / total_budget) * 100`. When `total_actual > total_budget`, savings defaults to `PKR 0.00` (`0.00%`) and `overall_overspending` triggers a warning.

---

## 🧪 Automated Test Suite & Named Test Cases

Run all **8 `pytest` modules** (isolated via `tmp_path`, leaving workspace `data/` and `reports/` untouched):

```bash
python -m pytest -v
```

### Summary by Test File (`71` Passed Cases)

| Test Module | Cases | Named Test Cases Included |
| :--- | :---: | :--- |
| `tests/test_validators.py` | `43` | `test_validate_positive_finite_number_rejects_invalid`, `test_validate_non_negative_finite_number_rejects_invalid`, `test_validate_non_negative_finite_number_accepts_zero`, `test_validate_positive_int_rejects_invalid`, `test_validate_non_empty_string_rejects_blank_and_non_str`, `test_validate_non_empty_string_trims_whitespace`, `test_validate_days_and_nights_valid`, `test_validate_days_and_nights_rejects_invalid`, `test_validate_travellers_caps`, `test_validate_menu_choice_and_date` |
| `tests/test_calculations.py` | `8` | `test_calculate_rooms_required_ceiling_math`, `test_zero_night_trip_accommodation_is_zero`, `test_emergency_allowance_and_safe_division`, `test_format_pkr_and_invalid_inputs` |
| `tests/test_trip_calculator_and_feasibility.py` | `5` | `test_single_traveller_and_zero_night_trip`, `test_emergency_allowance_pushes_cost_over_budget`, `test_exact_budget_boundary_minus_one_and_plus_one` |
| `tests/test_trip_optimizer_and_planner.py` | `4` | `test_trip_optimizer_finds_genuine_alternatives_only`, `test_trip_optimizer_no_affordable_destination_under_tiny_budget`, `test_dynamic_edit_confirm_vs_cancel_preserves_confirmed_trip`, `test_itinerary_for_zero_night_and_multiday_trips` |
| `tests/test_data_manager.py` | `3` | `test_data_manager_seeds_destinations_and_creates_reports_dir`, `test_data_manager_handles_corrupted_and_empty_json_safely`, `test_data_manager_roundtrip_trips_and_budgets` |
| `tests/test_models.py` | `3` | `test_destination_model_matching_and_serialization`, `test_trip_model_rejects_invalid_boundaries`, `test_expense_and_budget_models_roundtrip` |
| `tests/test_pdf_generator_and_cli.py` | `3` | `test_pdf_refuses_unconfirmed_trip_and_budget`, `test_pdf_unique_filenames_and_multipage_footer_on_every_page`, `test_cli_developer_info_and_exit_gracefully` |
| `tests/test_budget_manager_and_reports.py` | `2` | `test_budget_categories_expenses_overspending_and_savings`, `test_budget_confirm_cancel_and_report_counts` |

---

## 🚀 Quick Start

```bash
git clone https://github.com/harisghaffar92/Smart-Life-Planner.git
cd Smart-Life-Planner
pip install -r requirements.txt
python main.py
```

<details>
<summary>📁 Project Directory Tree & Developer Config</summary>

```text
Smart Life Planner/
├── assets/
│   ├── banner.svg                 # Vector hero banner for README
│   └── live-preview.svg           # Vector HTML preview illustration
├── config/developer.json          # Developer metadata used in CLI & PDF footers
├── data/
│   ├── destinations.json          # 10 Pakistan destinations with PKR cost estimates
│   ├── trips.json                 # Confirmed trip records
│   ├── budgets.json               # Confirmed monthly budget records
│   └── reports.json               # Exported PDF history metadata
├── frontend/index.html            # Standalone HTML/CSS/JS preview & JSON loader
├── models/                        # Destination, Trip, Expense, Budget OOP classes
├── services/                      # Calculator, Feasibility, Optimizer, Planner, Budget, Reports
├── utils/                         # validators.py, calculations.py, data_manager.py
├── pdf/pdf_generator.py           # ReportLab multi-page PKR PDF exporter
├── reports/.gitkeep               # Auto-populated with unique *.pdf files on export
├── tests/                         # 8 pytest modules (71 test cases)
├── main.py                        # CLI entry point
└── requirements.txt               # pytest, reportlab
```

`config/developer.json` stores non-sensitive footer metadata (`developer_name`, `github_username`, `email`). Missing or malformed config values fall back gracefully without crashing.

</details>

---

## 💾 Data Persistence vs. Reset Transparency

- **Confirmed vs. Draft:** Only explicitly **confirmed** trips and budgets are written to `data/trips.json` and `data/budgets.json`. Draft edits stay in memory until confirmed.
- **Corrupted File Protection:** `DataManager` catches `json.JSONDecodeError` and `OSError`, logs a clear warning, and returns safe defaults (or re-seeds `data/destinations.json`).
- **Auto-Created Output Folder:** `reports/` is created automatically via `os.makedirs(..., exist_ok=True)` whenever a PDF is generated.

<details>
<summary>🧹 How to Reset Saved Application Data</summary>

| Target | Reset Action |
| :--- | :--- |
| Saved Trips | Set `data/trips.json` to `{"trips": []}` |
| Saved Budgets | Set `data/budgets.json` to `{"budgets": []}` |
| Report History | Set `data/reports.json` to `{"reports": []}` |
| Generated PDFs | Delete `reports/*.pdf` (keep `reports/.gitkeep`) |

</details>

---

<div align="center">

### 👨‍💻 Developer

**Haris** • [@harisghaffar92](https://github.com/harisghaffar92) • `hghaffar9292@gmail.com`

</div>
