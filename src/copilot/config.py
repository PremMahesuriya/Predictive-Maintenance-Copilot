from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_CSV = ROOT / "data" / "raw" / "ai4i2020.csv"
DEMO_CSV = ROOT / "data" / "raw" / "demo.csv"
MANUALS = ROOT / "data" / "manuals"
MODEL_FILE = ROOT / "models" / "model.joblib"
METRICS_FILE = ROOT / "models" / "metrics.json"
SEED = 42
