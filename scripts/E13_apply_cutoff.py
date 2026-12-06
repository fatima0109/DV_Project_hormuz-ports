"""Q-E-37 (approved by Fatima): apply the >= 1 call/day (2024) cutoff with D-06b outlier days excluded.
Run after E07 and E12. Removes failing zone ports from data/clean/dim_port.csv; all other rows stay byte-identical."""
import hashlib

import pandas as pd

from E_common import ROOT, log

SCRIPT = "scripts/E13_apply_cutoff.py"
DIM = ROOT / "data" / "clean" / "dim_port.csv"
RERUN = ROOT / "reports" / "checkpoints" / "CP1-E1_rerun_Q-E-37.csv"
OLD_SHA = "f0709d7957ce531ea3a1db9341532de17dce8763a837ff9f21a33534bbf559c7"  # 71 rows, Gwadar note Q-E-38 A

raw = DIM.read_bytes()
old = hashlib.sha256(raw).hexdigest()
if old != OLD_SHA:
    raise SystemExit(f"STOP: dim_port.csv is not the approved 71-row file (sha256 {old[:12]}); nothing written")
dim = pd.read_csv(DIM)
r = pd.read_csv(RERUN).set_index("port_id")
zone_ports = dim[(dim.zone != "Z6") & ~dim.context_only].port_id
drop = [i for i in zone_ports if r.avg_excl[i] < 1]
controls_failing = [i for i in dim[dim.control_group].port_id if r.avg_excl[i] < 1]
newly_passing = list(r[r.zone_geo.notna() & (r.avg_excl >= 1) & ~r.index.isin(dim.port_id)].index)
if drop != ["port105"] or controls_failing or newly_passing:
    raise SystemExit(f"STOP: unexpected result drop={drop} controls={controls_failing} new={newly_passing}")

lines = raw.splitlines(keepends=True)
removed = [x for x in lines if x.split(b",")[0].decode() in drop]
kept = [x for x in lines if x not in removed]
assert len(removed) == 1 and len(kept) == len(lines) - 1
DIM.write_bytes(b"".join(kept))
new = hashlib.sha256(DIM.read_bytes()).hexdigest()
n = len(pd.read_csv(DIM))
assert n == 70
log(SCRIPT, "data/clean/dim_port.csv + CP1-E1_rerun_Q-E-37.csv", "data/clean/dim_port.csv", "71 -> 70",
    f"removed port105 (Q-E-37); sha256 {old[:12]} -> {new[:12]}")
print("old", old)
print("new", new)
print("removed:", removed[0].decode().strip())
print(pd.read_csv(DIM).zone.value_counts().sort_index().to_dict())
