from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")  # optional LLM settings; variables already set in the terminal win
DATA_CSV = ROOT / "data" / "raw" / "ai4i2020.csv"
DEMO_CSV = ROOT / "data" / "raw" / "demo.csv"
MANUALS = ROOT / "data" / "manuals"
MODEL_FILE = ROOT / "models" / "model.joblib"
EMBEDDING_DIR = ROOT / "models" / "embedding"
DASHBOARD = ROOT / "dashboard" / "dist"
METRICS_FILE = ROOT / "models" / "metrics.json"
SEED = 42
