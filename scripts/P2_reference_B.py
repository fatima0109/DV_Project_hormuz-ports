"""Phase 2 Part 2: Python reference for the Brent Prep branch (approved Q-B-3 A, Q-B-4 A, Q-B-5 B).

Mirrors prep/build_sheet_brent.md step by step. Reads data/raw only. Writes ONLY to
data/interim/B/p2_reference/ (nothing to data/clean). Python is a reference for verification,
not the cleaning route (D-11).
"""
import json

import numpy as np
import pandas as pd

from B_common import FREEZE, RAW, ROOT, START, log, sha256

SCRIPT = "P2_reference_B.py"
OUT = ROOT / "data" / "interim" / "B" / "p2_reference"
K = 7  # B-K
OUT.mkdir(parents=True, exist_ok=True)
start, freeze = pd.Timestamp(START), pd.Timestamp(FREEZE)
steps = {}

# --- inputs -------------------------------------------------------------------------------
raw = pd.read_csv(RAW / "DCOILBRENTEU.csv", dtype=str, keep_default_na=False)
steps["B0 input DCOILBRENTEU"] = len(raw)
dim = pd.DataFrame({"date": pd.date_range(start, freeze, freq="D")})  # stand-in for Lane A dim_date
steps["B0d input dim_date"] = len(dim)

# --- B1 R-B1: blank = missing; '.' must not appear ------------------------------------------
n_dot = int((raw.DCOILBRENTEU.str.strip() == ".").sum())
raw["brent_usd"] = pd.to_numeric(raw.DCOILBRENTEU.replace("", np.nan))  # raises if any other text
n_null = int(raw.brent_usd.isna().sum())
steps["B1 R-B1 to number"] = len(raw)

# --- B2 R-B1b: drop NULL prices before the join -----------------------------------------------
brent = raw[raw.brent_usd.notna()].copy()
steps["B2 R-B1b drop null prices"] = len(brent)

# --- B3 R-B2: date ----------------------------------------------------------------------------
brent["brent_date"] = pd.to_datetime(brent.observation_date, format="%Y-%m-%d")
brent = brent[["brent_date", "brent_usd"]]
assert brent.brent_date.is_unique
steps["B3 R-B2 date"] = len(brent)

# --- B4 helper: date_lb, key ------------------------------------------------------------------
dim["date_lb"] = dim.date - pd.Timedelta(days=K)
steps["B4 helper lower bound"] = len(dim)

# --- B5 bounded join. Prep route = cross join on a constant key + calculation filter.
# Row count of the cross join is arithmetic; the filtered result is built through 8 equi-joins
# (offset 0..K days), which is exactly the set brent_date in [date - K, date].
cross_rows = len(dim) * len(brent)
parts = []
for k in range(K + 1):
    p = dim.assign(brent_date=dim.date - pd.Timedelta(days=k)).merge(brent, on="brent_date", how="inner")
    parts.append(p)
joined = pd.concat(parts, ignore_index=True)
steps["B5a cross join (arithmetic)"] = cross_rows
steps["B5b calculation filter"] = len(joined)

# --- B6 aggregate: MAX(brent_date) per date ----------------------------------------------------
agg = joined.groupby("date", as_index=False).agg(last_trading_date=("brent_date", "max"))
steps["B6 last trading day"] = len(agg)

# --- B7 get price: join back on last_trading_date = brent_date -----------------------------------
j2 = agg.merge(brent, left_on="last_trading_date", right_on="brent_date", how="left", validate="m:1")
steps["B7 get price"] = len(j2)

# --- B8 flag ---------------------------------------------------------------------------------
j2["brent_imputed"] = j2.date != j2.last_trading_date
daily = j2[["date", "brent_usd", "brent_imputed", "last_trading_date"]].sort_values("date").reset_index(drop=True)
steps["B8 flag"] = len(daily)

# --- B9 R-B4 window (guard; dim_date is already the window) ---------------------------------------
daily = daily[(daily.date >= start) & (daily.date <= freeze)].reset_index(drop=True)
steps["B9 R-B4 window"] = len(daily)

# --- B10 checks ------------------------------------------------------------------------------
checks = {
    "rows_equal_dim_date": len(daily) == len(dim),
    "no_null_price": int(daily.brent_usd.isna().sum()) == 0,
    "date_unique": bool(daily.date.is_unique),
    "first_day_gets_2018_12_28": (
        daily.loc[0, "date"] == start and daily.loc[0, "last_trading_date"] == pd.Timestamp("2018-12-28")
        and abs(daily.loc[0, "brent_usd"] - brent.loc[brent.brent_date == "2018-12-28", "brent_usd"].iloc[0]) < 1e-12
    ),
    "imputed_iff_date_ne_last": bool(((daily.date != daily.last_trading_date) == daily.brent_imputed).all()),
    "trading_day_price_is_own_price": bool(
        (daily[~daily.brent_imputed].merge(brent, left_on="date", right_on="brent_date").pipe(
            lambda d: (d.brent_usd_x == d.brent_usd_y).all()))
    ),
}
# second, independent method
ref = pd.merge_asof(dim[["date"]], brent.rename(columns={"brent_date": "ltd", "brent_usd": "p"}),
                    left_on="date", right_on="ltd", direction="backward", tolerance=pd.Timedelta(days=K))
checks["merge_asof_same_price_every_day"] = bool(
    np.array_equal(ref.p.values, daily.brent_usd.values) and (ref["ltd"].values == daily.last_trading_date.values).all())
checks = {k: bool(v) for k, v in checks.items()}
steps["B10 check"] = 1

# --- monthly (R-B6, Q-B-4 A): trading days only ----------------------------------------------------
m1 = daily[~daily.brent_imputed].copy()
steps["M1 trading days only"] = len(m1)
m1["month_start"] = m1.date.dt.to_period("M").dt.to_timestamp()
steps["M2 month key"] = len(m1)
monthly = (m1.groupby("month_start", as_index=False)
             .agg(brent_usd_avg=("brent_usd", "mean"), n_trading_days=("date", "count")))
steps["M3 monthly average"] = len(monthly)

# cross-check against MCOILBRENTEU (cross-check only; not an output)
mraw = pd.read_csv(RAW / "MCOILBRENTEU.csv", dtype=str, keep_default_na=False)
mraw["month_start"] = pd.to_datetime(mraw.observation_date)
mraw["mc"] = pd.to_numeric(mraw.MCOILBRENTEU.replace("", np.nan))
x = monthly.merge(mraw[["month_start", "mc"]], on="month_start", how="inner")
steps["M5 join MCOILBRENTEU"] = len(x)
x["diff"] = (x.brent_usd_avg - x.mc).abs()
within = int((x["diff"] <= 0.00501).sum())
differ = x[x["diff"] > 0.00501][["month_start", "brent_usd_avg", "mc"]]

# --- write ---------------------------------------------------------------------------------------
d_out = daily.copy()
d_out["date"] = d_out.date.dt.strftime("%Y-%m-%d")
d_out["last_trading_date"] = d_out.last_trading_date.dt.strftime("%Y-%m-%d")
d_out["brent_imputed"] = d_out.brent_imputed.map({True: "true", False: "false"})
d_out.to_csv(OUT / "brent_filled.csv", index=False)
m_out = monthly.copy()
m_out["month_start"] = m_out.month_start.dt.strftime("%Y-%m-%d")
m_out.to_csv(OUT / "brent_monthly.csv", index=False)

counts = {
    "daily_rows": len(daily), "daily_columns": list(d_out.columns),
    "monthly_rows": len(monthly), "monthly_columns": list(m_out.columns),
    "raw_rows": steps["B0 input DCOILBRENTEU"], "raw_null_prices": n_null, "raw_dot_markers": n_dot,
    "after_drop_null": steps["B2 R-B1b drop null prices"],
    "cross_join_rows": cross_rows, "bounded_join_rows": len(joined),
    "trading_days": int((~daily.brent_imputed).sum()), "imputed_days": int(daily.brent_imputed.sum()),
    "price_sum": round(float(daily.brent_usd.sum()), 6),
    "monthly_within_0.00501_of_MCOILBRENTEU": within, "monthly_differing": [
        {"month": r.month_start.strftime("%Y-%m"), "daily_based": round(r.brent_usd_avg, 3), "MCOILBRENTEU": r.mc}
        for r in differ.itertuples()],
    "steps_expected_rows": steps, "checks": checks, "K": K,
    "freeze": FREEZE, "window_start": START,
    "sha256": {"brent_filled.csv": sha256(OUT / "brent_filled.csv"), "brent_monthly.csv": sha256(OUT / "brent_monthly.csv")},
}
(OUT / "B_expected_counts.json").write_text(json.dumps(counts, indent=2, default=str), encoding="utf-8")

for k, v in steps.items():
    print(f"{k:34s} {v:>12,}")
print(json.dumps({k: counts[k] for k in ["daily_rows", "monthly_rows", "trading_days", "imputed_days",
      "monthly_within_0.00501_of_MCOILBRENTEU", "monthly_differing", "checks"]}, indent=1))
assert all(checks.values()), checks
assert len(daily) == 2888 and daily.shape[1] == 4 and len(monthly) == 95
log(SCRIPT, "data/raw/fred/DCOILBRENTEU.csv, MCOILBRENTEU.csv", "data/interim/B/p2_reference/ (brent_filled.csv, brent_monthly.csv, B_expected_counts.json)",
    f"daily {len(daily):,}; monthly {len(monthly)}",
    f"Reference for build sheet. {len(joined):,} bounded-join rows, {int(daily.brent_imputed.sum())} imputed, 0 NULL; all {len(checks)} checks pass. Nothing written to data/clean.")
