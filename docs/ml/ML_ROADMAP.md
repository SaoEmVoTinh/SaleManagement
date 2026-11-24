# Machine Learning Roadmap & Use Case Design
## Retail Intelligence Platform — Phase 1 Foundation

**Document Version:** 1.0  
**Last Updated:** 2026-11-24  
**Status:** Draft  
**Scope:** Phase 1 ML capabilities for self-hosted Retail Intelligence Platform

---

## Table of Contents

1. [ML Strategy Overview](#1-ml-strategy-overview)
2. [ML Use Case 1: Demand Forecasting](#2-ml-use-case-1-demand-forecasting)
3. [ML Use Case 2: Customer Segmentation (RFM + Clustering)](#3-ml-use-case-2-customer-segmentation-rfm--clustering)
4. [ML Use Case 3: Inventory Reorder Point Optimization](#4-ml-use-case-3-inventory-reorder-point-optimization)
5. [Future ML Use Cases (Phase 2+)](#5-future-ml-use-cases-phase-2)
6. [ML Pipeline Architecture](#6-ml-pipeline-architecture)
7. [Data Requirements for ML](#7-data-requirements-for-ml)
8. [Ethical & Quality Guardrails](#8-ethical--quality-guardrails)

---

## 1. ML Strategy Overview

### 1.1 Business Objectives

The ML program for the Retail Intelligence Platform is structured around three core business objectives:

| Objective | Description | Primary Use Case |
|---|---|---|
| **Operational Efficiency** | Reduce manual effort in stock management and ordering decisions | Reorder Point Optimization |
| **Revenue Growth** | Enable data-driven promotions and targeted customer campaigns | Customer Segmentation |
| **Inventory Optimization** | Minimize overstock and stockouts through predictive demand signals | Demand Forecasting |

### 1.2 ML Phasing Plan

#### Phase 1 — Foundation (Current)

Three core use cases are selected for Phase 1 based on data availability, business impact, and implementation feasibility with existing stack components:

| # | Use Case | Type | Algorithm | Cadence |
|---|---|---|---|---|
| UC-ML-01 | Demand Forecasting | Supervised Regression | LightGBM / XGBoost | Weekly retraining |
| UC-ML-02 | Customer Segmentation | Unsupervised Clustering | RFM + K-Means | Monthly retraining |
| UC-ML-03 | Inventory Reorder Optimization | Statistical / Rule-Based | Demand + Lead Time formula | Triggered on forecast update |

#### Phase 2 — Advanced (Future)

| # | Use Case | Type | Prerequisite |
|---|---|---|---|
| UC-ML-04 | Price Elasticity Modeling | Causal Inference / Regression | 18+ months pricing history |
| UC-ML-05 | Customer Churn Prediction | Supervised Classification | 12+ months customer behavior data |
| UC-ML-06 | Product Recommendation | Collaborative Filtering | Sufficient transaction co-occurrence |
| UC-ML-07 | Anomaly Detection | Unsupervised / Statistical | Baseline operational data established |

### 1.3 Local Inference Architecture

> [!IMPORTANT]
> All ML inference is performed **locally on the self-hosted server**. No customer data is transmitted to external APIs or cloud ML services. Models are serialized to disk and loaded at serving time.

```
┌─────────────────────────────────────────────────────────────┐
│                    Retail Intelligence Platform              │
│                                                             │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐  │
│  │  PostgreSQL  │───▶│  Pandas ETL  │───▶│   Feature    │  │
│  │  Analytics   │    │  Pipeline    │    │  Engineering │  │
│  │  Schema      │    │              │    │  Module      │  │
│  └──────────────┘    └──────────────┘    └──────┬───────┘  │
│                                                 │           │
│  ┌──────────────┐    ┌──────────────┐    ┌──────▼───────┐  │
│  │  FastAPI     │◀───│   Joblib     │◀───│  scikit /    │  │
│  │  Prediction  │    │   Model      │    │  LightGBM /  │  │
│  │  Endpoints   │    │   Store      │    │  XGBoost     │  │
│  └──────────────┘    └──────────────┘    └──────────────┘  │
│                                                             │
│  ┌──────────────┐    ┌──────────────┐                       │
│  │  Celery      │───▶│  Retraining  │                       │
│  │  Scheduler   │    │  Workflow    │                       │
│  └──────────────┘    └──────────────┘                       │
└─────────────────────────────────────────────────────────────┘
```

**Key Principles:**
- All models trained on local hardware; inference served from disk-loaded artifacts
- No external ML API dependencies (OpenAI, Google Vertex, AWS SageMaker) in Phase 1
- Model files versioned by date: `model_v{YYYYMMDD}.pkl`
- Registry manifest at `models/registry.json` tracks active model per use case

---

## 2. ML Use Case 1: Demand Forecasting

### 2.1 Business Context

**Goal:** Predict the quantity of units that will be sold for each product over the next N days (default: 7-day horizon), enabling proactive stock replenishment and promotional planning.

**Business Value:**
- Reduce emergency purchase orders caused by stockouts
- Reduce overstock write-offs by avoiding over-ordering
- Provide buyers with data-driven order quantity suggestions

**UC ID:** UC-ML-01  
**Model Type:** Gradient Boosting Regressor (LightGBM primary; XGBoost as fallback)  
**Prediction Horizon:** 7 days (configurable, up to 28 days with accuracy degradation)  
**Retraining Cadence:** Weekly (every Monday, via Celery beat)

---

### 2.2 Target Variable

| Attribute | Value |
|---|---|
| **Variable Name** | `units_sold` |
| **Definition** | Sum of units sold for a given `product_id` over the forecast horizon |
| **Aggregation** | Daily grain; a row represents one product × one day |
| **Source Table** | `fact_daily_sales` (analytics schema) |

> [!CAUTION]
> The target variable `units_sold` for day `T+N` must **never** appear as an input feature. Features must be computed exclusively from data up to and including day `T-1` (the day before the prediction point). Violation constitutes data leakage and will produce artificially inflated performance metrics.

---

### 2.3 Feature Set

All features listed below are derived strictly from historical data available **before** the prediction date.

#### Lag Features

| Feature Name | Description | Leakage-Safe? |
|---|---|---|
| `sales_lag_7d` | Units sold exactly 7 days before prediction date | ✅ Yes |
| `sales_lag_14d` | Units sold exactly 14 days before prediction date | ✅ Yes |
| `sales_lag_28d` | Units sold exactly 28 days before prediction date | ✅ Yes |
| `sales_lag_90d` | Units sold exactly 90 days before prediction date | ✅ Yes |

#### Rolling Statistics

| Feature Name | Description | Window | Leakage-Safe? |
|---|---|---|---|
| `rolling_mean_7d` | Rolling mean of daily sales over last 7 days | 7d | ✅ Yes |
| `rolling_std_7d` | Rolling std dev of daily sales over last 7 days | 7d | ✅ Yes |
| `rolling_mean_30d` | Rolling mean of daily sales over last 30 days | 30d | ✅ Yes |
| `rolling_std_30d` | Rolling std dev of daily sales over last 30 days | 30d | ✅ Yes |
| `rolling_mean_90d` | Rolling mean of daily sales over last 90 days | 90d | ✅ Yes |
| `rolling_std_90d` | Rolling std dev of daily sales over last 90 days | 90d | ✅ Yes |

> [!TIP]
> Use `df.shift(1)` before applying `.rolling()` to ensure the rolling window does not include the current day's value. This is mandatory when computing rolling features at prediction time.

#### Calendar Features

| Feature Name | Description | Type |
|---|---|---|
| `day_of_week` | Day of week (0=Monday, 6=Sunday) | Integer |
| `week_of_year` | ISO week number (1–53) | Integer |
| `month` | Month number (1–12) | Integer |
| `is_weekend` | 1 if Saturday or Sunday, else 0 | Binary |
| `is_holiday` | 1 if date matches configured holiday calendar, else 0 | Binary |
| `days_to_month_end` | Number of days remaining in the calendar month | Integer |

#### Product Features

| Feature Name | Description | Source |
|---|---|---|
| `category_encoded` | Label-encoded product category | `dim_product.category` |
| `price_tier` | Price bucket (budget / mid / premium) derived from product price | `dim_product.price` |
| `days_since_last_sale` | Days elapsed since most recent sale prior to prediction date | `fact_daily_sales` |

#### Trend Features

| Feature Name | Description |
|---|---|
| `ma_30d` | 30-day simple moving average of daily sales |
| `ma_90d` | 90-day simple moving average of daily sales |
| `trend_slope_30d` | Linear regression slope over last 30 days' sales (momentum signal) |

---

### 2.4 Training & Validation Strategy

> [!IMPORTANT]
> Time-series data must **never** be split with random shuffling. Future data leaking into the training set via random CV will produce misleadingly optimistic metrics that do not reflect real-world performance.

**Validation Method:** `sklearn.model_selection.TimeSeriesSplit`

```python
from sklearn.model_selection import TimeSeriesSplit

tscv = TimeSeriesSplit(n_splits=5, gap=7)  # 7-day gap to simulate real deployment lag
for fold, (train_idx, val_idx) in enumerate(tscv.split(X)):
    X_train, X_val = X.iloc[train_idx], X.iloc[val_idx]
    y_train, y_val = y.iloc[train_idx], y.iloc[val_idx]
    # ... train and evaluate
```

**Holdout Set:**
- Reserve the most recent 8 weeks of data as a final holdout (never used during training or CV)
- Report all metrics on this holdout set only

**Training Split Strategy:**

| Split | Data Period | Purpose |
|---|---|---|
| Training folds | Rolling historical window (up to 2 years) | Model fitting |
| Validation folds | TimeSeriesSplit CV windows | Hyperparameter tuning |
| Holdout (test) | Most recent 8 weeks | Final reported metrics |

---

### 2.5 Evaluation Metrics

> [!WARNING]
> Metrics in this document are **not pre-filled**. Actual values must be computed by running the model against the holdout set on real production data. Placeholder values must never be substituted.

| Metric | Formula | Notes |
|---|---|---|
| **MAE** | `mean(|y_true - y_pred|)` | Mean Absolute Error — primary operational metric |
| **RMSE** | `sqrt(mean((y_true - y_pred)²))` | Root Mean Squared Error — penalizes large errors |
| **MAPE** | `mean(|y_true - y_pred| / y_true) × 100` | Mean Absolute Percentage Error — exclude zero-sales days |

Metrics are computed per-product and aggregated as macro-average across all products in the holdout set.

---

### 2.6 Cold Start Strategy

For new products with fewer than 90 days of sales history:

| Data Available | Strategy |
|---|---|
| **< 7 days** | Use category-level average daily demand |
| **7–29 days** | Use product-level mean only; no lag or rolling features |
| **30–89 days** | Partial features; backfill missing lags with category mean |
| **90+ days** | Full feature set; standard model inference |

Cold-start products are tagged with `cold_start=True` in the prediction output so downstream systems can apply appropriate confidence weighting.

---

## 3. ML Use Case 2: Customer Segmentation (RFM + Clustering)

### 3.1 Business Context

**Goal:** Automatically classify customers into behaviorally distinct groups to enable targeted marketing campaigns, personalized promotions, and differentiated customer service.

**Business Value:**
- Identify high-value "Champion" customers for loyalty rewards
- Detect "At-Risk" customers for win-back campaigns
- Prioritize marketing spend on highest-ROI segments

**UC ID:** UC-ML-02  
**Algorithm:** RFM Analysis + K-Means Clustering  
**Output:** `customer_segment` label per customer  
**Retraining Cadence:** Monthly (first Sunday of each month)

> [!NOTE]
> This is an **unsupervised** use case. There is no target variable to leak. No labels are known in advance. The only risk is using future data to compute RFM scores — mitigated by anchoring all computations to a fixed reference date (e.g., the last day of the previous month).

---

### 3.2 RFM Feature Engineering

All features are computed with an **anchor date** = the last day of the period being analyzed (not today's date at runtime, to ensure reproducibility).

| Feature Name | Definition | Computation |
|---|---|---|
| `recency_days` | Days since last purchase | `anchor_date - max(order_date)` per customer |
| `frequency` | Number of distinct orders in last 12 months | `COUNT(DISTINCT order_id)` |
| `monetary_total` | Total spend in last 12 months (excluding returns) | `SUM(net_order_value)` |
| `avg_order_value` | Average spend per order | `monetary_total / frequency` |
| `return_rate` | Fraction of orders that included a return | `COUNT(returned_orders) / frequency` |

**Normalization:** All features are scaled using `sklearn.preprocessing.StandardScaler` before clustering. Raw RFM values are retained in the output for interpretability.

---

### 3.3 Clustering Methodology

**Algorithm:** K-Means (`sklearn.cluster.KMeans`)

**k Selection — Elbow Method:**

```python
from sklearn.cluster import KMeans
import numpy as np

inertias = []
k_range = range(2, 10)
for k in k_range:
    km = KMeans(n_clusters=k, random_state=42, n_init=10)
    km.fit(X_scaled)
    inertias.append(km.inertia_)
# Plot inertia vs k and select the elbow point
```

The elbow point is selected as the value of k where the rate of decrease in inertia sharply changes. Typical range for retail customer bases: **k = 4 to 6**.

**Cluster Labeling:**

After fitting, clusters are labelled based on centroid values in RFM space:

| Segment Label | RFM Profile | Business Action |
|---|---|---|
| **Champions** | Low recency, High frequency, High monetary | Reward, upsell |
| **Loyal** | Low-medium recency, Medium-high frequency | Nurture, cross-sell |
| **At-Risk** | Medium-high recency, Medium frequency | Win-back campaigns |
| **Lost** | High recency, Low frequency, Low monetary | Re-engagement or write-off |
| *(additional segments if k > 4)* | Intermediate profiles | Tailored per analysis |

Labelling is done by sorting cluster centroids and applying business-rule mappings. Mapping is reviewed and confirmed by a business analyst each time the model is retrained.

---

### 3.4 Evaluation Metrics

> [!WARNING]
> Silhouette score and Davies-Bouldin index **must be computed on actual customer data** after each model run. They must never be pre-specified or copied from prior runs without recomputation.

| Metric | Function | Interpretation |
|---|---|---|
| **Silhouette Score** | `sklearn.metrics.silhouette_score(X_scaled, labels)` | Range −1 to +1; higher is better; > 0.5 indicates good separation |
| **Davies-Bouldin Index** | `sklearn.metrics.davies_bouldin_score(X_scaled, labels)` | Lower is better; < 1.0 indicates compact, well-separated clusters |

Both metrics are logged to `models/registry.json` and compared to the previous run. A degradation of > 10% from the prior month triggers a manual review before the new segment labels are published.

---

### 3.5 Output Schema

The clustering pipeline writes results to the `customer_segments` table in the analytics schema:

| Column | Type | Description |
|---|---|---|
| `customer_id` | UUID | Customer identifier |
| `segment_label` | VARCHAR | Champion / Loyal / At-Risk / Lost |
| `cluster_id` | INTEGER | Raw cluster number (0-indexed) |
| `recency_days` | INTEGER | Raw recency value |
| `frequency` | INTEGER | Raw frequency value |
| `monetary_total` | DECIMAL | Raw monetary value |
| `avg_order_value` | DECIMAL | Average order value |
| `return_rate` | FLOAT | Return rate (0.0–1.0) |
| `scored_at` | TIMESTAMP | Timestamp when segment was assigned |
| `model_version` | VARCHAR | Model version identifier |

---

## 4. ML Use Case 3: Inventory Reorder Point Optimization

### 4.1 Business Context

**Goal:** Calculate the optimal reorder point and suggested reorder quantity for each product, minimizing both stockouts (lost sales) and excess inventory (carrying costs).

**Business Value:**
- Eliminate manual reorder point configuration per SKU
- Reduce stockout incidents for high-velocity products
- Right-size safety stock holdings

**UC ID:** UC-ML-03  
**Type:** Statistical / Formula-Based Model  
**Output:** `suggested_reorder_point`, `suggested_reorder_qty` per product  
**Update Cadence:** Triggered automatically after each demand forecast run (weekly)

> [!NOTE]
> This use case does not employ a trained ML model in the traditional sense. It applies a well-established inventory management formula parameterized by outputs from Use Case 1 (Demand Forecasting) and historical purchase order data.

---

### 4.2 Mathematical Model

#### Reorder Point Formula

```
Reorder Point (ROP) = (Average Daily Demand × Average Lead Time) + Safety Stock
```

#### Safety Stock Formula

```
Safety Stock = Z × σ_demand × √(Lead Time)
```

Where:
- **Z** = Service level Z-score (default 1.645 for 95% service level)
- **σ_demand** = Standard deviation of daily demand over last 90 days
- **Lead Time** = Average supplier lead time in days

#### Extended Formula (accounting for lead time variability)

```
Safety Stock = Z × √( (Lead Time × σ_demand²) + (Avg_Demand² × σ_lead_time²) )
```

This extended formula is preferred when lead time variability (`σ_lead_time`) is significant (CV > 0.2).

---

### 4.3 Input Features

All inputs are derived exclusively from historical data:

| Feature Name | Description | Source | Period |
|---|---|---|---|
| `avg_daily_demand` | Average units sold per day | `fact_daily_sales` | Last 90 days |
| `std_daily_demand` | Std dev of daily units sold | `fact_daily_sales` | Last 90 days |
| `avg_supplier_lead_time_days` | Average days from PO issue to goods receipt | `fact_purchase_orders` | Last 12 months |
| `std_supplier_lead_time_days` | Std dev of supplier lead time | `fact_purchase_orders` | Last 12 months |
| `desired_service_level` | Target service level (configurable per product/category) | System config | N/A |
| `forecast_demand_7d` | 7-day demand forecast from UC-ML-01 | Model output | Forward-looking |
| `economic_order_qty` | EOQ derived from ordering cost and holding cost | Finance config | N/A |

#### Service Level to Z-Score Mapping

| Service Level | Z-Score |
|---|---|
| 90% | 1.282 |
| 95% | 1.645 *(default)* |
| 97.5% | 1.960 |
| 99% | 2.326 |
| 99.9% | 3.090 |

---

### 4.4 Output Schema

| Column | Type | Description |
|---|---|---|
| `product_id` | UUID | Product identifier |
| `suggested_reorder_point` | INTEGER | Units level at which to trigger a purchase order |
| `suggested_reorder_qty` | INTEGER | Suggested purchase quantity |
| `avg_daily_demand` | FLOAT | Demand input used in calculation |
| `avg_lead_time_days` | FLOAT | Lead time input used |
| `service_level` | FLOAT | Service level applied |
| `safety_stock` | INTEGER | Computed safety stock component |
| `calculated_at` | TIMESTAMP | Calculation timestamp |
| `demand_model_version` | VARCHAR | Demand forecast model version used |

---

### 4.5 Operational Metrics

> [!NOTE]
> Performance of the reorder optimization is not evaluated by a model metric computed at training time. It is tracked operationally over time by comparing actual business outcomes before and after system adoption.

| Metric | Tracking Method |
|---|---|
| **Stockout rate** | `COUNT(days with zero stock) / total_days` per product, monthly |
| **Overstock rate** | `AVG(excess stock days)` — days where stock > 2× ROP without sales |
| **Service level achieved** | `1 - stockout_rate` vs target service level |
| **Purchase order accuracy** | Actual received qty vs suggested reorder qty deviation |

Operational metrics are captured in the `inventory_performance` table and surfaced in the BI dashboard.

---

## 5. Future ML Use Cases (Phase 2+)

The following use cases are identified for Phase 2 development. They are excluded from Phase 1 due to insufficient historical data or additional infrastructure requirements.

---

### 5.1 Price Elasticity Modeling

| Attribute | Detail |
|---|---|
| **Business Goal** | Understand how demand responds to price changes; optimize pricing strategy |
| **Model Type** | Log-log regression or causal inference (e.g., difference-in-differences) |
| **Data Requirements** | Historical pricing data with sufficient price variation per product |
| **Minimum Data Volume** | 18+ months of pricing history; at least 3 distinct price points per product |
| **Key Challenge** | Confounding factors (promotions, seasonality) must be isolated |
| **Phase Readiness** | Phase 2 — requires pricing experiment infrastructure |

---

### 5.2 Customer Churn Prediction

| Attribute | Detail |
|---|---|
| **Business Goal** | Identify customers at high risk of lapsing to enable proactive retention |
| **Model Type** | Supervised binary classification (LightGBM or Logistic Regression) |
| **Target Variable** | `churned` = 1 if customer has not purchased in last 90 days (threshold configurable) |
| **Data Requirements** | Customer purchase history with at least 12 months of behavior per cohort |
| **Minimum Data Volume** | 500+ customers with 12+ months history; 10%+ churn rate for class balance |
| **Key Challenge** | Churn label definition varies by business; cold-start for new customers |
| **Phase Readiness** | Phase 2 — 12 months post-launch |

---

### 5.3 Product Recommendation (Collaborative Filtering)

| Attribute | Detail |
|---|---|
| **Business Goal** | Surface relevant product suggestions at POS and in customer-facing communications |
| **Model Type** | Collaborative filtering (Implicit ALS or matrix factorization) |
| **Data Requirements** | Transaction co-occurrence data: which products are bought together |
| **Minimum Data Volume** | 10,000+ transactions; 500+ unique customers; sufficient item co-purchase density |
| **Key Challenge** | Sparse interaction matrix for small shops; cold start for new products |
| **Phase Readiness** | Phase 2 — requires sufficient transaction volume |

---

### 5.4 Anomaly Detection in Sales & Inventory

| Attribute | Detail |
|---|---|
| **Business Goal** | Automatically flag unusual spikes, drops, or patterns in sales or inventory data |
| **Model Type** | Isolation Forest, DBSCAN, or statistical Z-score / IQR thresholding |
| **Data Requirements** | Established baseline of normal operational behavior (6+ months) |
| **Minimum Data Volume** | 6+ months of daily sales and inventory snapshots per product |
| **Use Cases** | Theft detection, data entry errors, unexplained inventory shrinkage |
| **Phase Readiness** | Phase 2 — baseline established after 6 months of Phase 1 operation |

---

## 6. ML Pipeline Architecture

### 6.1 End-to-End Pipeline Overview

```
PostgreSQL Analytics Schema
        │
        ▼ SQL Query (via SQLAlchemy)
┌───────────────────┐
│  Data Preparation │  — Raw fact/mart tables → clean DataFrame
│  Pipeline         │  — Null handling, type casting, deduplication
└────────┬──────────┘
         │
         ▼
┌───────────────────┐
│  Feature          │  — Lag computation (shifted, no leakage)
│  Engineering      │  — Rolling stats (shift(1) before rolling)
│  Module           │  — Calendar features, encoding
└────────┬──────────┘
         │
         ▼
┌───────────────────┐
│  Model Training   │  — TimeSeriesSplit CV
│  Workflow         │  — Hyperparameter tuning (Optuna or GridSearchCV)
│                   │  — Final model fit on full training data
└────────┬──────────┘
         │
         ▼
┌───────────────────┐
│  Evaluation &     │  — Holdout set scoring
│  Validation       │  — Metric logging
│                   │  — Leakage audit (feature timestamp check)
└────────┬──────────┘
         │
         ▼
┌───────────────────┐
│  Model            │  — joblib.dump(model, f"models/demand/model_v{date}.pkl")
│  Persistence      │  — Update models/registry.json
│  (Joblib)         │
└────────┬──────────┘
         │
         ▼
┌───────────────────┐
│  Prediction       │  — FastAPI endpoint
│  Serving          │  — Loads model from disk at startup
│                   │  — Returns JSON predictions
└────────┬──────────┘
         │
         ▼
┌───────────────────┐
│  Results Storage  │  — Write predictions to analytics schema
│                   │  — Surface in BI dashboard
└───────────────────┘
```

---

### 6.2 Data Preparation Pipeline

```python
# pipeline/data_loader.py
import pandas as pd
from sqlalchemy import create_engine

def load_daily_sales(engine, cutoff_date: str) -> pd.DataFrame:
    """
    Load daily sales fact table up to (but not including) cutoff_date.
    cutoff_date is the prediction point — no data on or after this date is loaded.
    """
    query = f"""
        SELECT
            product_id,
            sale_date,
            units_sold,
            revenue
        FROM analytics.fact_daily_sales
        WHERE sale_date < '{cutoff_date}'
        ORDER BY product_id, sale_date
    """
    return pd.read_sql(query, engine)
```

**Data Quality Checks (applied before feature engineering):**

| Check | Action on Failure |
|---|---|
| Duplicate `(product_id, sale_date)` rows | Aggregate (sum) or raise if unexplained |
| Negative `units_sold` | Log warning; zero-fill or exclude from training |
| Date gaps > 7 days | Forward-fill with zero (product was not sold, not missing data) |
| `sale_date` after cutoff | Raise `DataLeakageError` — halt pipeline |

---

### 6.3 Feature Engineering Module

```python
# pipeline/features.py
import pandas as pd

def add_lag_features(df: pd.DataFrame, lags=[7, 14, 28, 90]) -> pd.DataFrame:
    """Add lag features. All lags are computed from PAST data only."""
    df = df.sort_values(['product_id', 'sale_date'])
    for lag in lags:
        df[f'sales_lag_{lag}d'] = (
            df.groupby('product_id')['units_sold']
            .shift(lag)   # shift ensures we look backward only
        )
    return df

def add_rolling_features(df: pd.DataFrame, windows=[7, 30, 90]) -> pd.DataFrame:
    """
    Add rolling mean and std.
    shift(1) ensures the current day is not included in the window.
    """
    df = df.sort_values(['product_id', 'sale_date'])
    for w in windows:
        grouped = df.groupby('product_id')['units_sold'].shift(1)
        df[f'rolling_mean_{w}d'] = (
            grouped.rolling(window=w, min_periods=max(1, w//2)).mean()
        )
        df[f'rolling_std_{w}d'] = (
            grouped.rolling(window=w, min_periods=max(1, w//2)).std().fillna(0)
        )
    return df

def add_calendar_features(df: pd.DataFrame,
                           holiday_dates: set) -> pd.DataFrame:
    """Add calendar-based features from the prediction date column."""
    df['day_of_week'] = df['sale_date'].dt.dayofweek
    df['week_of_year'] = df['sale_date'].dt.isocalendar().week.astype(int)
    df['month'] = df['sale_date'].dt.month
    df['is_weekend'] = (df['day_of_week'] >= 5).astype(int)
    df['is_holiday'] = df['sale_date'].isin(holiday_dates).astype(int)
    return df
```

---

### 6.4 Model Training Workflow

```python
# pipeline/train_demand.py
import lightgbm as lgb
from sklearn.model_selection import TimeSeriesSplit
from sklearn.metrics import mean_absolute_error
import numpy as np

FEATURE_COLS = [
    'sales_lag_7d', 'sales_lag_14d', 'sales_lag_28d', 'sales_lag_90d',
    'rolling_mean_7d', 'rolling_std_7d',
    'rolling_mean_30d', 'rolling_std_30d',
    'rolling_mean_90d', 'rolling_std_90d',
    'day_of_week', 'week_of_year', 'month', 'is_weekend', 'is_holiday',
    'category_encoded', 'price_tier', 'days_since_last_sale',
    'ma_30d', 'ma_90d',
]
TARGET_COL = 'units_sold_next_7d'

def train(df_train: pd.DataFrame) -> lgb.LGBMRegressor:
    X = df_train[FEATURE_COLS]
    y = df_train[TARGET_COL]

    tscv = TimeSeriesSplit(n_splits=5, gap=7)
    model = lgb.LGBMRegressor(
        n_estimators=500,
        learning_rate=0.05,
        num_leaves=31,
        random_state=42,
    )

    cv_maes = []
    for train_idx, val_idx in tscv.split(X):
        model.fit(
            X.iloc[train_idx], y.iloc[train_idx],
            eval_set=[(X.iloc[val_idx], y.iloc[val_idx])],
            callbacks=[lgb.early_stopping(50, verbose=False)],
        )
        preds = model.predict(X.iloc[val_idx])
        cv_maes.append(mean_absolute_error(y.iloc[val_idx], preds))

    print(f"CV MAE across folds: {np.mean(cv_maes):.4f} ± {np.std(cv_maes):.4f}")
    # Final fit on all training data
    model.fit(X, y)
    return model
```

---

### 6.5 Model Persistence & Registry

**File Naming Convention:**
```
models/
├── demand/
│   ├── model_v20261101.pkl
│   ├── model_v20261108.pkl   ← current
│   └── model_v20261115.pkl
├── segmentation/
│   ├── model_v20261101.pkl
│   └── model_v20261201.pkl   ← current
└── registry.json
```

**Registry Format (`models/registry.json`):**

```json
{
  "demand_forecasting": {
    "active_version": "20261115",
    "file": "models/demand/model_v20261115.pkl",
    "trained_at": "2026-11-15T02:00:00Z",
    "training_cutoff_date": "2026-11-14",
    "cv_mae": null,
    "holdout_mae": null,
    "holdout_rmse": null,
    "holdout_mape": null,
    "feature_columns": ["sales_lag_7d", "..."]
  },
  "customer_segmentation": {
    "active_version": "20261201",
    "file": "models/segmentation/model_v20261201.pkl",
    "trained_at": "2026-12-01T03:00:00Z",
    "n_clusters": null,
    "silhouette_score": null,
    "davies_bouldin_index": null
  }
}
```

> [!WARNING]
> Metric fields in `registry.json` (MAE, RMSE, silhouette score, etc.) must **only** be populated after running the evaluation step on actual data. Fields left as `null` indicate the model has been trained but not yet evaluated. Never hardcode estimated metric values.

**Serialization:**
```python
import joblib
from datetime import date

def save_model(model, model_type: str):
    version = date.today().strftime("%Y%m%d")
    path = f"models/{model_type}/model_v{version}.pkl"
    joblib.dump(model, path)
    return path, version
```

---

### 6.6 Prediction Serving (FastAPI)

```python
# api/routers/ml.py
from fastapi import APIRouter, HTTPException
import joblib, json
from pathlib import Path

router = APIRouter(prefix="/api/v1/ml", tags=["ML Predictions"])

REGISTRY_PATH = Path("models/registry.json")

def load_active_model(use_case: str):
    registry = json.loads(REGISTRY_PATH.read_text())
    model_file = registry[use_case]["file"]
    return joblib.load(model_file)

@router.get("/demand-forecast/{product_id}")
def get_demand_forecast(product_id: str):
    try:
        model = load_active_model("demand_forecasting")
        # feature extraction logic here (from DB)
        features = extract_features(product_id)
        prediction = model.predict([features])[0]
        return {"product_id": product_id, "forecast_units_7d": round(prediction, 2)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
```

**Endpoints:**

| Endpoint | Method | Description |
|---|---|---|
| `GET /api/v1/ml/demand-forecast/{product_id}` | GET | 7-day demand forecast for a product |
| `GET /api/v1/ml/demand-forecast/batch` | POST | Batch forecast for multiple products |
| `GET /api/v1/ml/customer-segments` | GET | Current segment assignments (all customers) |
| `GET /api/v1/ml/customer-segments/{customer_id}` | GET | Segment for one customer |
| `GET /api/v1/ml/reorder-suggestions` | GET | Reorder points for all products |
| `GET /api/v1/ml/reorder-suggestions/{product_id}` | GET | Reorder suggestion for one product |
| `GET /api/v1/ml/registry` | GET | Model registry status |

---

### 6.7 Retraining Scheduler (Celery)

```python
# tasks/ml_tasks.py
from celery import Celery
from celery.schedules import crontab

app = Celery('retail_ml', broker='redis://localhost:6379/0')

app.conf.beat_schedule = {
    # Demand forecasting: retrain every Monday at 2:00 AM
    'retrain-demand-weekly': {
        'task': 'tasks.ml_tasks.retrain_demand_model',
        'schedule': crontab(hour=2, minute=0, day_of_week='monday'),
    },
    # Customer segmentation: retrain first Sunday of each month at 3:00 AM
    'retrain-segmentation-monthly': {
        'task': 'tasks.ml_tasks.retrain_segmentation_model',
        'schedule': crontab(hour=3, minute=0, day_of_week='sunday', day_of_month='1-7'),
    },
    # Reorder optimization: triggered after demand model completes (via Celery chain)
    'update-reorder-points': {
        'task': 'tasks.ml_tasks.update_reorder_points',
        'schedule': crontab(hour=4, minute=0, day_of_week='monday'),
    },
}
```

---

## 7. Data Requirements for ML

### 7.1 Minimum Data Volume per Use Case

| Use Case | Minimum Records | Minimum Time Span | Notes |
|---|---|---|---|
| Demand Forecasting | 90 days × n_products rows | 90 days history | 365 days preferred for seasonal patterns |
| Customer Segmentation | 200+ customers | 6 months transactions | 500+ customers recommended |
| Reorder Optimization | 90 days daily sales + 10+ POs per supplier | 90 days | PO history required for lead time stats |
| Churn Prediction *(Phase 2)* | 500+ customers | 12+ months | Needs defined churn events |
| Price Elasticity *(Phase 2)* | 3+ price changes per product | 18+ months | Needs price experiment data |
| Product Recommendation *(Phase 2)* | 10,000+ transactions | — | Sparse matrix viability threshold |

---

### 7.2 Data Quality Requirements

| Dimension | Requirement | Validation Check |
|---|---|---|
| **Completeness** | `units_sold`, `sale_date`, `product_id` must not be null | Pre-pipeline null check |
| **Consistency** | Product IDs must exist in `dim_product` | FK validation query |
| **Accuracy** | `units_sold` ≥ 0; negative values flagged | Range check |
| **Timeliness** | Daily sales loaded within 24 hours of day close | Pipeline SLA monitoring |
| **Uniqueness** | One row per `(product_id, sale_date)` in `fact_daily_sales` | Dedup check |
| **Referential Integrity** | Customer IDs, supplier IDs linked to dim tables | JOIN validation |

---

### 7.3 Feature Availability from Analytics Schema

| Feature Group | Source Table(s) | Availability |
|---|---|---|
| Daily sales quantities | `analytics.fact_daily_sales` | ✅ Available from day 1 |
| Product metadata (category, price) | `analytics.dim_product` | ✅ Available from day 1 |
| Customer order history | `analytics.fact_orders`, `analytics.fact_order_lines` | ✅ Available from day 1 |
| Purchase order / lead time data | `analytics.fact_purchase_orders` | ✅ Available from day 1 |
| Return history | `analytics.fact_returns` | ✅ Available from day 1 |
| Holiday calendar | `analytics.dim_calendar` | ✅ Populated at setup |
| Pricing history | `analytics.fact_price_changes` | ⚠️ Required for Phase 2 price modeling |
| Customer interaction events | `analytics.fact_customer_events` | ⚠️ Required for Phase 2 churn prediction |

---

## 8. Ethical & Quality Guardrails

### 8.1 No Fabricated Metrics Policy

> [!CAUTION]
> **Fabricating or estimating ML performance metrics is strictly prohibited.** All reported metrics (MAE, RMSE, MAPE, Silhouette score, etc.) must be computed by running the trained model against a held-out dataset containing real production data. Metrics must never be:
> - Copied from academic papers or benchmarks without evaluation on this platform's data
> - Estimated based on similar use cases
> - Hardcoded as targets in code or documentation before training

Metric fields in `registry.json` start as `null` and are populated only after evaluation completes.

---

### 8.2 Time-Series Split Requirement

**Rule:** Any model trained on temporal data **must** use chronological splits. Random cross-validation is explicitly prohibited for time-series features.

| ✅ Approved | ❌ Prohibited |
|---|---|
| `sklearn.model_selection.TimeSeriesSplit` | `sklearn.model_selection.KFold` with shuffle |
| Chronological train/holdout split | `train_test_split(shuffle=True)` |
| Walk-forward validation | Stratified CV on time-indexed data |

**Enforcement:** The training pipeline raises a `ValueError` if it detects that `val_dates < max(train_dates)` for any CV fold.

---

### 8.3 Feature Leakage Prevention Checklist

Before promoting any model to production, the following checklist must be completed:

| # | Check | Method |
|---|---|---|
| 1 | All feature timestamps ≤ prediction date − 1 day | Automated timestamp audit in `pipeline/leakage_check.py` |
| 2 | Target variable not present in feature DataFrame | Assert `TARGET_COL not in X.columns` |
| 3 | Rolling/lag windows use `shift(1)` before `.rolling()` | Code review + unit test |
| 4 | No features derived from post-prediction data sources | Manual feature documentation review |
| 5 | Train/test temporal ordering verified | Assert `min(test_dates) > max(train_dates)` |
| 6 | Cold-start features sourced from category history only | Category lookup does not include target product |

```python
# pipeline/leakage_check.py
def audit_feature_timestamps(df: pd.DataFrame, prediction_date: str) -> bool:
    """Raise if any feature-generating date >= prediction_date."""
    cutoff = pd.Timestamp(prediction_date)
    if df['sale_date'].max() >= cutoff:
        raise DataLeakageError(
            f"Feature data includes dates >= prediction date {prediction_date}. "
            f"Max date found: {df['sale_date'].max()}"
        )
    return True
```

---

### 8.4 Model Monitoring & Drift Detection

Since there is no external ML monitoring platform (self-hosted constraint), drift is tracked operationally using the following approach:

| Monitoring Signal | Method | Threshold | Action |
|---|---|---|---|
| **Prediction drift** | Weekly: compare distribution of predictions to prior week (KS test on forecast values) | p-value < 0.05 | Flag for review; do not auto-retrain |
| **Feature drift** | Weekly: compare mean/std of lag features to 4-week rolling baseline | > 2 std dev shift | Investigate data pipeline health |
| **Actual vs predicted error (MAE)** | Compare actual sales vs forecasts weekly on holdout window | > 20% degradation from baseline MAE | Trigger emergency retraining |
| **Cluster stability** | Monthly: compare centroid positions across segmentation runs | Centroid shift > 10% in any dimension | Manual review of segment labels |
| **Stockout rate** | Monthly operational review | > 5% stockout rate | Adjust service level parameter |

**Drift Logging:**

All drift metrics are appended to `logs/model_monitoring.jsonl` by the Celery monitoring task, and surfaced in the admin dashboard under "ML Health".

```json
{
  "timestamp": "2026-11-15T08:00:00Z",
  "use_case": "demand_forecasting",
  "model_version": "20261115",
  "metric": "weekly_mae",
  "value": null,
  "baseline_value": null,
  "drift_flag": false,
  "notes": "Values populated after weekly evaluation run"
}
```

---

## Appendix A: Directory Structure for ML Artifacts

```
SaleManangment/
├── models/
│   ├── registry.json               # Model registry manifest
│   ├── demand/
│   │   └── model_v{YYYYMMDD}.pkl  # Versioned demand models
│   └── segmentation/
│       └── model_v{YYYYMMDD}.pkl  # Versioned segmentation models
├── pipeline/
│   ├── data_loader.py             # SQL → DataFrame
│   ├── features.py                # Feature engineering
│   ├── leakage_check.py           # Leakage audit utilities
│   ├── train_demand.py            # Demand forecasting trainer
│   └── train_segmentation.py     # Segmentation trainer
├── tasks/
│   └── ml_tasks.py                # Celery beat tasks
├── api/
│   └── routers/
│       └── ml.py                  # FastAPI ML endpoints
└── logs/
    └── model_monitoring.jsonl    # Drift and monitoring log
```

---

## Appendix B: Glossary

| Term | Definition |
|---|---|
| **MAE** | Mean Absolute Error — average absolute difference between predicted and actual values |
| **RMSE** | Root Mean Squared Error — square root of average squared prediction errors |
| **MAPE** | Mean Absolute Percentage Error — MAE expressed as a percentage of actual values |
| **RFM** | Recency, Frequency, Monetary — framework for customer value analysis |
| **Data Leakage** | Use of information not available at prediction time, causing artificially inflated metrics |
| **TimeSeriesSplit** | scikit-learn cross-validation that respects temporal ordering |
| **Cold Start** | Scenario where a new entity (product/customer) lacks sufficient historical data |
| **Service Level** | Target probability (%) of not experiencing a stockout during lead time |
| **Safety Stock** | Buffer inventory held to protect against demand and lead time variability |
| **Reorder Point** | Inventory level at which a new purchase order should be triggered |
| **Silhouette Score** | Clustering quality metric: how similar an object is to its own cluster vs others |
| **Davies-Bouldin Index** | Clustering quality metric: average similarity ratio of each cluster to its most similar cluster |

---

*This document is part of the Retail Intelligence Platform Phase 1 documentation suite. See also: `BRD.md`, `SRS.md`, `SYSTEM_ARCHITECTURE.md`, `USE_CASES.md`, `DB_SCHEMA.md`.*
