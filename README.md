# Data Analytics Playground — E-Commerce Analytics

End-to-end analytics project: synthetic data generation → cleaning → feature engineering → EDA → dashboard → documentation.

**7M+ rows | 14 tables | 5 phases | Reproducible (seed=42)**

---

## Quick Start

### 1. Install dependencies
```powershell
cd "c:\Users\Trusha\Downloads\files (2)"
pip install -r requirements.txt
```

### 2. Run the full pipeline
```powershell
$env:PYTHONPATH="src"
python run_pipeline.py
```

This runs Phase 1 (generate) → Phase 2 (clean → features → validate).

**Quick smoke test (10% scale, ~2 min):**
```powershell
$env:SCALE="0.1"
$env:PYTHONPATH="src"
python run_pipeline.py
```

### 3. Open the EDA notebook (Phase 3)
```powershell
jupyter notebook notebooks/01_eda.ipynb
```

### 4. Launch the dashboard (Phase 4)
```powershell
python dashboard/app.py
```
Open **http://127.0.0.1:8050** in your browser.

---

## Project Structure

```
├── data/
│   ├── raw/                  # Phase 1: synthetic dirty data
│   └── processed/
│       └── features/         # Phase 2: analysis-ready tables
├── src/
│   ├── generators/           # Phase 1: data generation
│   ├── cleaning/             # Phase 2: data cleaning
│   ├── features/             # Phase 2: feature engineering
│   └── utils/                # config + validation
├── sql/01_create_tables.sql  # Phase 2: PostgreSQL DDL
├── notebooks/01_eda.ipynb    # Phase 3: EDA
├── dashboard/app.py          # Phase 4: Plotly Dash
├── docs/                     # Phase 5: all documentation
├── run_pipeline.py           # Master pipeline runner
└── requirements.txt
```

---

## Phases

| Phase | What | Output |
|-------|------|--------|
| **1** | Synthetic data generation | `data/raw/` — 14 tables, 7M+ rows |
| **2** | SQL + cleaning + features + validation | `data/processed/`, `data/processed/features/`, reports |
| **3** | EDA notebook | Cohort, funnel, RFM, seasonality |
| **4** | Dashboard | Plotly Dash app + Power BI wireframe |
| **5** | Documentation | KPIs, business questions, ER diagram, case study |

---

## Feature Tables (for dashboards & notebooks)

| Table | Grain | Key Metrics |
|-------|-------|-------------|
| `order_facts.parquet` | 1 row / order | revenue_usd, profit_usd, margin_pct, is_first_order |
| `customer_features.parquet` | 1 row / customer | RFM scores, rfm_segment, clv_estimate_usd |
| `product_features.csv` | 1 row / product | units_sold, return_rate, avg_rating |
| `inventory_features.csv` | 1 row / product-warehouse | turnover, needs_reorder |

---

## Documentation Index

| Doc | Description |
|-----|-------------|
| [docs/01_data_dictionary.md](docs/01_data_dictionary.md) | Raw layer table overview |
| [docs/02_schema_reference.md](docs/02_schema_reference.md) | Column-level reference |
| [docs/03_data_quality_report.md](docs/03_data_quality_report.md) | Cleaning report (auto-generated) |
| [docs/04_feature_dictionary.md](docs/04_feature_dictionary.md) | Feature table definitions |
| [docs/05_validation_report.md](docs/05_validation_report.md) | Validation results (auto-generated) |
| [docs/kpi_definitions.md](docs/kpi_definitions.md) | KPI formulas |
| [docs/business_questions.md](docs/business_questions.md) | 20 business questions |
| [docs/power_bi_wireframe.md](docs/power_bi_wireframe.md) | Power BI layout guide |
| [docs/er_diagram.md](docs/er_diagram.md) | Entity-relationship diagram |
| [docs/case_study.md](docs/case_study.md) | Portfolio case study |

---

## Individual Script Commands

```powershell
$env:PYTHONPATH="src"

# Phase 1 only
python src/generators/run_all.py

# Phase 2 steps
python src/cleaning/clean_all.py
python src/features/build_features.py
python src/utils/validation.py

# Skip generation (data already exists)
python run_pipeline.py --skip-generate
```

---

## Scale Configuration

Set the `SCALE` environment variable to control row counts:

| SCALE | Orders | Total Rows | Approx Time |
|-------|--------|------------|-------------|
| 0.1 | ~100K | ~700K | 2-5 min |
| 0.5 | ~500K | ~3.5M | 10-20 min |
| 1.0 | ~1M | ~7M | 30-60 min |

Default is `1.0` (full scale per data dictionary).
