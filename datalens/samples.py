"""Deterministic, synthetic demo datasets for DataLens."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd


def make_business_sales(seed: int = 7, rows: int = 180) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2025-01-01", periods=rows, freq="D")
    products = rng.choice(["Aurora Lamp", "Summit Bottle", "Metro Backpack", "Canvas Tote"], rows, p=[.28, .24, .27, .21])
    units = rng.integers(1, 13, rows)
    price_map = {"Aurora Lamp": 42.0, "Summit Bottle": 24.0, "Metro Backpack": 68.0, "Canvas Tote": 19.0}
    price = np.array([price_map[p] for p in products]) * rng.normal(1, .035, rows)
    discount = rng.choice([0, .05, .10, .15, .20], rows, p=[.30, .20, .26, .16, .08])
    revenue = np.round(units * price * (1 - discount), 2)
    frame = pd.DataFrame({
        "order_date": dates, "region": rng.choice(["North", "South", "East", "West"], rows),
        "product": products, "units_sold": units, "unit_price": np.round(price, 2),
        "discount_rate": discount, "revenue": revenue,
        "customer_rating": np.clip(np.round(rng.normal(4.1, .65, rows), 1), 1, 5),
        "sales_channel": rng.choice(["Online", "Retail", "Partner"], rows, p=[.56, .30, .14]),
    })
    frame.loc[[9, 33, 92], "customer_rating"] = np.nan
    frame.loc[51, "region"] = None
    frame.loc[120, "revenue"] = 4800.0  # Synthetic high-value order for outlier review.
    frame.loc[145, "units_sold"] = 165
    frame = pd.concat([frame, frame.iloc[[4]]], ignore_index=True)
    return frame


def make_student_performance(seed: int = 19, rows: int = 160) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    study = np.clip(rng.normal(2.8, 1.25, rows), 0, 7)
    attendance = np.clip(rng.normal(82, 11, rows), 38, 100)
    assignments = np.clip(38 + 6.0 * study + .18 * (attendance - 70) + rng.normal(0, 10, rows), 0, 100)
    exam = np.clip(.55 * assignments + 3.3 * study + .12 * (attendance - 70) + rng.normal(0, 12, rows), 0, 100)
    frame = pd.DataFrame({
        "student_id": [f"STU-{i + 1001:04d}" for i in range(rows)],
        "program": rng.choice(["AI & Data Science", "Computer Science", "Electronics"], rows, p=[.42, .38, .20]),
        "year": rng.choice([1, 2, 3, 4], rows, p=[.28, .27, .25, .20]),
        "study_hours_per_day": np.round(study, 1), "attendance_pct": np.round(attendance, 1),
        "assignment_score": np.round(assignments, 1), "exam_score": np.round(exam, 1),
        "learning_mode": rng.choice(["Classroom", "Hybrid", "Online"], rows, p=[.62, .25, .13]),
    })
    frame["study_hours_per_day"] = frame["study_hours_per_day"].astype("object")
    frame.loc[[13, 61], "attendance_pct"] = np.nan
    frame.loc[38, "exam_score"] = 142.0
    frame.loc[94, "study_hours_per_day"] = "3 hours"  # Deliberate mixed type for detection.
    frame.loc[111, "program"] = None
    frame = pd.concat([frame, frame.iloc[[10]]], ignore_index=True)
    return frame


def make_ecommerce(seed: int = 31, rows: int = 190) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    categories = rng.choice(["Home", "Electronics", "Clothing", "Fitness", "Books"], rows, p=[.23, .22, .24, .16, .15])
    products = {"Home": ["Desk lamp", "Throw blanket", "Storage set"], "Electronics": ["Wireless mouse", "USB hub", "Headphones"],
                "Clothing": ["T-shirt", "Jacket", "Sneakers"], "Fitness": ["Yoga mat", "Water bottle", "Resistance bands"],
                "Books": ["Data handbook", "Cookbook", "Travel guide"]}
    product = [rng.choice(products[c]) for c in categories]
    qty = rng.integers(1, 6, rows)
    price = rng.uniform(8, 180, rows).round(2)
    frame = pd.DataFrame({
        "order_id": [f"ORD-{i + 5001:05d}" for i in range(rows)],
        "order_date": pd.date_range("2025-03-01", periods=rows, freq="D"),
        "customer_segment": rng.choice(["New", "Returning", "Loyal"], rows, p=[.38, .40, .22]),
        "category": categories, "product": product, "quantity": qty,
        "unit_price": price, "order_value": (qty * price).round(2),
        "payment_method": rng.choice(["Card", "Wallet", "Bank transfer", "Cash on delivery"], rows),
        "returned": rng.choice(["No", "Yes"], rows, p=[.91, .09]),
        "review_rating": rng.choice([1, 2, 3, 4, 5], rows, p=[.04, .07, .16, .36, .37]),
    })
    frame.loc[[16, 67, 133], "review_rating"] = np.nan
    frame.loc[89, "order_value"] = 3200.0
    frame.loc[150, "customer_segment"] = None
    frame = pd.concat([frame, frame.iloc[[21]]], ignore_index=True)
    return frame


def write_sample_files(folder: str | Path) -> dict[str, Path]:
    path = Path(folder)
    path.mkdir(parents=True, exist_ok=True)
    datasets = {
        "business_sales.csv": make_business_sales(),
        "student_performance.csv": make_student_performance(),
        "ecommerce_orders.csv": make_ecommerce(),
    }
    result = {}
    for name, frame in datasets.items():
        target = path / name
        frame.to_csv(target, index=False)
        result[name] = target
    return result
