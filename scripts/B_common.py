"""Shared helpers for Lane B scripts."""
import datetime as dt
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "fred"
LOG = ROOT / "reports" / "agent_log_B.md"
PKT = dt.timezone(dt.timedelta(hours=5))
FREEZE = "2026-11-27"  # D-09 amended (decision A-Q1)
START = "2019-01-01"
SERIES = ["DCOILBRENTEU", "MCOILBRENTEU"]
URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={}"


def log(script, inp, out, rows, notes):
    stamp = dt.datetime.now(PKT).strftime("%Y-%m-%d %H:%M")
    with LOG.open("a", encoding="utf-8") as f:
        f.write(f"| {stamp} | {script} | {inp} | {out} | {rows} | {notes} |\n")


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()
