"""Load AI4I 2020, or create small demo data for checking that the code runs.

python -m copilot.data download   -> real dataset from UCI (id 601)
python -m copilot.data demo       -> made-up data, NOT for reporting results
"""
import re
import sys

import numpy as np
import pandas as pd

from .config import DATA_CSV, DEMO_CSV, ROOT, SEED

TARGET = "machine_failure"
RAW = ["type", "air_temperature", "process_temperature", "rotational_speed", "torque", "tool_wear"]
FEATURES = RAW + ["temp_diff", "power_w", "strain"]
TYPE_CODE = {"L": 0, "M": 1, "H": 2}


def clean_columns(df):
    """'Air temperature [K]' -> 'air_temperature'"""
    return df.rename(columns=lambda c: re.sub(r"\s*\[.*?\]", "", c).strip().lower().replace(" ", "_"))


def add_features(df):
    """Keep only sensor inputs. TWF/HDF/PWF/OSF/RNF describe the failure itself,
    so using them as inputs would leak the answer."""
    x = df[RAW].copy()
    x["type"] = x["type"].map(TYPE_CODE)
    if x["type"].isna().any():
        raise ValueError("type must be L, M or H")
    x["temp_diff"] = x["process_temperature"] - x["air_temperature"]
    x["power_w"] = x["torque"] * x["rotational_speed"] * 2 * np.pi / 60
    x["strain"] = x["tool_wear"] * x["torque"]
    return x[FEATURES].astype(float)


def load(path):
    df = clean_columns(pd.read_csv(path))
    return add_features(df), df[TARGET].astype(int)


def download():
    from ucimlrepo import fetch_ucirepo

    d = fetch_ucirepo(id=601).data
    DATA_CSV.parent.mkdir(parents=True, exist_ok=True)
    pd.concat([d.features, d.targets], axis=1).to_csv(DATA_CSV, index=False)
    print("Saved", DATA_CSV.relative_to(ROOT))


def make_demo(n=4000):
    r = np.random.default_rng(SEED)
    air = r.normal(300, 2, n)
    torque = r.normal(40, 10, n).clip(4, 77)
    df = pd.DataFrame({
        "Type": r.choice(list("LMH"), n, p=[0.5, 0.3, 0.2]),
        "Air temperature [K]": air,
        "Process temperature [K]": air + r.normal(10, 1, n),
        "Rotational speed [rpm]": (1538 - 14 * (torque - 40) + r.normal(0, 60, n)).clip(1160, 2880),
        "Torque [Nm]": torque,
        "Tool wear [min]": r.uniform(0, 250, n),
    })
    x = add_features(clean_columns(df))
    limit = df["Type"].map({"L": 11000, "M": 12000, "H": 13000})
    fail = (
        ((x.temp_diff < 8.6) & (x.rotational_speed < 1380))
        | (x.power_w < 3500) | (x.power_w > 9000)
        | (x.strain > limit)
        | (r.random(n) < 0.004)
    )
    df["Machine failure"] = fail.astype(int)
    DEMO_CSV.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(DEMO_CSV, index=False)
    print(f"Saved {DEMO_CSV.name} ({fail.mean():.1%} failures). Demo only.")


if __name__ == "__main__":
    {"download": download, "demo": make_demo}[sys.argv[1]]()
