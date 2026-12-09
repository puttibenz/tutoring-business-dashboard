# 🎓 Thailand Tutoring Market Intelligence & Pricing Optimization Dashboard

[![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.68-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io/)
[![SciPy HiGHS](https://img.shields.io/badge/OR-SciPy%20HiGHS%20MILP-8CAAE6)](https://scipy.org/)
[![scikit-learn](https://img.shields.io/badge/ML-scikit--learn%20RidgeCV-F7931E?logo=scikit-learn&logoColor=white)](https://scikit-learn.org/)
[![CI](https://github.com/puttibenz/tutoring-business-dashboard/actions/workflows/ci.yml/badge.svg)](https://github.com/puttibenz/tutoring-business-dashboard/actions/workflows/ci.yml)
[![Live Dashboard](https://img.shields.io/badge/Live%20Dashboard-Streamlit%20Cloud-FF4B4B)](https://tutoring-business-dashboard-gtfhnsmpsef5usaalbsg5c.streamlit.app/)

> 🌐 **Language**: **English** | [ภาษาไทย (Thai Summary)](README.th.md)

An end-to-end **Applied Math & Data Science** market intelligence platform analyzing **439 courses** across **5 leading Thai tutoring institutes** (**59 tutors**, **639 tutor-course mappings**). Built by scraping multi-institute course catalogs with Selenium, engineering clean relational datasets, and deploying an interactive **5-tab Streamlit application** combining **Exploratory Market Analytics**, **Mixed-Integer Linear Programming (MILP)** bundle optimization, and **Out-of-Fold Log-Linear Ridge Regression** fair-price valuation.

---

## 🚀 Live Dashboard

- **Streamlit Community Cloud**: [`https://tutoring-business-dashboard-gtfhnsmpsef5usaalbsg5c.streamlit.app/`](https://tutoring-business-dashboard-gtfhnsmpsef5usaalbsg5c.streamlit.app/) *(deployed on Python 3.12 using the pinned runtime `requirements.txt`)*

---

## 💡 Executive Summary & Key Business Insights

| Analytical Pillar | Quantified Market Finding (N = 439 Courses, 5 Institutes) | Strategic / Modeling Implication |
|---|---|---|
| **Bulk Pricing & Scale Discount** | Courses $\ge 100$ hrs ($n=97$) have a median rate of **35.5 THB/hr** (**88.7%** are under **50 THB/hr**), compared to **312–541 THB/hr** for short/intensive packages (and **95.2 THB/hr** median for $<20$-hr courses). | Quantified via log-linear regression as a **Bulk Discount Elasticity of $\hat{\beta}_{\text{hours}} = 0.643$** ($+1\%$ hours $\rightarrow +0.64\%$ total price). |
| **Subject Value Asymmetry (2.1×–2.4×)** | Core subject medians: **English (103.2 THB/hr — 2.40× Math)**, **Chemistry (96.4 — 2.24×)**, **Biology (92.0 — 2.14×)**, **Physics (87.1 — 2.03×)** vs. **Mathematics (43.0 THB/hr)**. | Mathematics behaves as a high-supply Red Ocean market; English and specialized sciences sustain ~2×+ hourly pricing power. |
| **Institute Positioning** | **WE By The Brain** allocates **100%** of its catalog to modular content/grade-boost courses (`0%` bundles), whereas **SmartMathPro** allocates **70.5%** to bundled packages. | Clear strategic split between modular topic acquisition and high-LTV multi-subject bundling. |
| **Key Man Concentration Risk** | Top tutor (`P.Pan / พี่ปั้น SmartMathPro`) teaches **102 courses** — representing **23.2%** of the entire dataset and **79.1%** of SmartMathPro's 129 courses. | High single-instructor revenue concentration highlights critical succession and IP diversification risk. |
| **Hybrid Bundle Arbitrage (ILP)** | Combining cross-institute single courses and bundles via MILP saves **7.4%** on core STEM (`฿3,770` vs. `฿4,070` singles) and packs **288.0 learning hours** (`฿33.9/hr`) within a **฿10,000** budget. | Pure all-in-one bundles often over-serve students; hybrid MILP combinations strictly dominate naive selection. |

---

## 🖥️ Interactive Dashboard Previews (5 Modules)

### 1. Market Overview & Competitor Intelligence (`Course Finder` & `Market Analysis`)
Real-time multi-filter search across 439 courses, CSV export, head-to-head tutor comparison, price/hour distribution benchmarks, institute × subject heatmaps, and Key Man Risk monitoring.

![Dashboard Overview](pic/dashboard_overview.png)

### 2. Smart Bundle Optimizer (`streamlit_app/optimizer.py` · SciPy HiGHS MILP)
Solves two exact binary Mixed-Integer Linear Programming formulations (`mip_rel_gap = 0.0`) over parsed multi-subject course coverage matrices:
- **Mode 1 — Minimum-Cost Set Cover (`min_cost`)**:
  $$\min_{x \in \{0,1\}^N} \sum_{i=1}^{N} (p_i + \varepsilon)\,x_i \quad \text{s.t.} \quad \sum_{i:\, s \in C_i} x_i \ge 1 \;\; \forall s \in S, \qquad \sum_{i=1}^{N} p_i x_i \le B_{\max}$$
- **Mode 2 — Budget-Constrained Value Maximization (`max_value`)**:
  $$\max_{x, y} \left( W \sum_{s \in S} y_s + \sum_{i=1}^{N} h_i x_i \right) \quad \text{s.t.} \quad y_s \le \sum_{i:\, s \in C_i} x_i, \;\; \sum_{i:\, s \in C_i} x_i \le 2, \;\; \sum_{i=1}^{N} p_i x_i \le B_{\max}$$
- Supports optional **Full-Course-Only** filtering, **Single-Institute** binary indicator constraints ($\sum_k z_k \le 1,\; x_i \le z_{k(i)}$), and exact infeasibility diagnostics reporting the minimum budget required.

![ILP Smart Bundle Optimizer](pic/dashboard_ilp_optimizer.png)

### 3. ML Price Valuation & Mispricing Engine (`streamlit_app/pricing_model.py` · 5-Fold CV Ridge)
Trains a **Log-Linear RidgeCV** model ($\ln P \sim \ln H + \text{tutor\_count} + \text{subject} + \text{institute} + \text{course\_type} + \text{course\_scope}$) with **5-fold out-of-fold predictions** (`cross_val_predict`) and **Duan's non-parametric smearing estimator** ($\hat{s} = 1.047$) to avoid in-sample leakage and log-backtransformation bias:

| Out-of-Sample CV Metric | Measured Value | Interpretation |
|---|---:|---|
| **5-Fold CV $R^2$ (Log Scale)** | **0.857** | Explains 85.7% of out-of-sample log-price variance |
| **5-Fold CV $R^2$ (THB Scale)** | **0.885** | Explains 88.5% of price variance in Thai Baht |
| **5-Fold CV MAE** | **฿854** | Mean absolute out-of-fold valuation error |
| **5-Fold CV Median APE** | **14.4%** | Typical relative valuation accuracy across 439 courses |
| **Bulk Elasticity ($\hat{\beta}_{\text{hours}}$)** | **0.643** | Doubling hours increases fair price by $2^{0.643} - 1 \approx 56\%$ (not $100\%$) |
| **Mispricing Split ($\pm 15\%$ Band)** | **120 / 232 / 87** | **120 Underpriced** · **232 Fair** · **87 Overpriced** |

![ML Price Valuation Engine](pic/dashboard_price_valuation.png)

---

## 📊 Exploratory Data Analysis (`notebooks/eda.ipynb`)

| Bulk Pricing Curve (`35.5` vs `312–541 THB/hr`) | Subject Value Hierarchy (`2.4×` English vs Math) |
| :---: | :---: |
| ![Bulk Pricing Scatter](pic/scatter_hours_price.png) | ![Median Price by Subject](pic/bar_price_by_subject.png) |
| **Institute Business Positioning (`100%` Modular vs `70.5%` Bundles)** | **Key Man Risk (`102` Courses on Top Instructor)** |
| ![Course Type by Institute](pic/stacked_course_type.png) | ![Top 10 Tutors](pic/bar_top_tutors.png) |

---

## 📂 Project Structure

```text
tutoring-business-dashboard/
├── main.py                         # Streamlit entrypoint, design system CSS & 5-tab router
├── requirements.txt                # Pinned runtime-only deps for Streamlit Cloud
├── requirements-dev.txt            # Pinned dev deps (pytest, Selenium scrapers, EDA)
├── .streamlit/
│   └── config.toml                 # Light theme & headless server configuration
├── streamlit_app/
│   ├── __init__.py
│   ├── course_finder.py            # Tab 1: Real-time search, CSV export & tutor comparison
│   ├── market_analysis.py          # Tab 2: KPI benchmarks, boxplots, heatmaps & Key Man Risk
│   ├── bundle_calculator.py        # Tab 3: ILP Smart Bundle Optimizer UI & LaTeX formulation
│   ├── optimizer.py                # Pure-Python SciPy HiGHS MILP solver engine
│   ├── tutor_profile.py            # Tab 4: Individual tutor portfolio & best-value deals
│   ├── price_valuation.py          # Tab 5: ML scatter, Underpriced/Overpriced & What-If UI
│   └── pricing_model.py            # Log-Linear RidgeCV pipeline, 5-fold CV & smearing estimator
├── tests/
│   ├── conftest.py
│   ├── test_data_validation.py     # Schema, numeric bounds & referential integrity tests
│   ├── test_optimizer.py           # Synthetic optimality, infeasibility & real-data ILP tests
│   └── test_pricing_model.py       # Out-of-sample R², elasticity & monotonicity invariants
├── data/
│   ├── raw/                        # Raw Selenium scrape CSVs from 5 tutoring institutes
│   └── processed/
│       ├── cleaned_courses.csv     # Clean dataset (439 courses, 11 columns)
│       └── tutor_course_mapping.csv# Normalized tutor mapping (639 rows, 59 tutors)
├── src/                            # Selenium web scrapers per institute
├── notebooks/                      # Data cleaning & EDA notebooks
├── pic/                            # Exported EDA charts & live dashboard screenshots
├── README.md                       # English documentation (primary)
└── README.th.md                    # Thai documentation summary
```

---

## 🛠️ Setup, Testing & Deployment

### 1. Local Dashboard Setup (Runtime Only)
```bash
git clone https://github.com/puttibenz/tutoring-business-dashboard.git
cd tutoring-business-dashboard
pip install -r requirements.txt
streamlit run main.py
```

### 2. Development & Running Tests
```bash
pip install -r requirements-dev.txt
pytest -v
```
The test suite validates:
- **`tests/test_data_validation.py`**: CSV schemas, zero missing values, `|price / total_hours - price_per_hour| <= 0.1`, and 1:1 key integrity between courses and tutor mappings.
- **`tests/test_optimizer.py`**: MILP global optimality on synthetic hybrid combos, budget infeasibility diagnostics, `max_value` coverage maximization, `single_institute_only` constraints, and real-dataset runs.
- **`tests/test_pricing_model.py`**: 5-fold out-of-sample $R^2$ quality, sub-linear bulk elasticity ($0 < \hat{\beta}_{\text{hours}} < 1$), finite-difference elasticity verification, and What-If prediction monotonicity.

### 3. Deploy to Streamlit Community Cloud
1. Go to [share.streamlit.io](https://share.streamlit.io/) and select **New app**.
2. Point to repository **`puttibenz/tutoring-business-dashboard`**, branch **`main`**, main file **`main.py`**.
3. Streamlit Cloud automatically installs the lightweight pinned **`requirements.txt`** (`streamlit`, `pandas`, `numpy`, `plotly`, `scipy`, `scikit-learn`).

---

*Built for data-driven market intelligence, operations research optimization, and educational price transparency.*
