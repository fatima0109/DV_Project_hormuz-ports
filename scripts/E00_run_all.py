"""Re-run the whole Lane E pipeline from scratch and check that it reproduces the approved files.

    .venv\\Scripts\\python.exe scripts\\E00_run_all.py [empty_or_new_folder]

The run happens in a separate folder (a new temporary one by default). Only the scripts, the docs, the saved raw
downloads and the hand-written Q-E-36 note are copied there; every derived file is built again. Network access is
blocked, so nothing is downloaded again and the saved raw files are the input. Project data, reports and decisions
are not changed; the only write in the project is one line in reports/agent_log_E.md."""
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
from E_common import ROOT, log  # noqa: E402

SCRIPT = "scripts/E00_run_all.py"
EXPECTED_SHA = "74d4dea1087b11c9ccb323a4627326c83c6a397816d708c0a880278f4735c446"  # 70 ports (Q-E-37, Gwadar note Q-E-38 A)
EXPECTED_71 = "f0709d7957ce531ea3a1db9341532de17dce8763a837ff9f21a33534bbf559c7"   # 71 ports (CP1-E1, Gwadar note Q-E-38 A)

ORDER = [
    "E01_download_portwatch_dbs.py",     # ports and chokepoints databases -> data/interim/ports_db.csv
    "E02_probe_daily_service.py",        # record of the missing Daily_Trade_Data service
    "E03_checkpoint_E1a.py",             # CP1-E1a report
    "E04_download_candidate_calls.py",   # daily calls for candidate ports
    "E05_build_dim_port_draft.py",       # data/interim/dim_port_draft.csv
    "E06_checkpoint_E1.py",              # CP1-E1 report
    "E07_write_dim_port.py",             # data/clean/dim_port.csv, 71 ports
    "E08_fetch_event_sources.py",        # event source pages
    "E11_download_iea_factsheet.py",     # IEA factsheet (a source page, so it runs with E08)
    "E09_build_events_candidates.py",    # data/raw/events/events_candidates.csv
    "E10_checkpoint_E2.py",              # CP1-E2 draft report (replaced by E15 below)
    "E12_cutoff_rerun.py",               # outlier-excluded cutoff; needs the 71-port file
    "E13_apply_cutoff.py",               # 71 -> 70 ports
    "E14_write_events_final.py",         # events_final.csv, crisis_phase.csv
    "E15_checkpoint_E2_final.py",        # CP1-E2 final report
]
RAW_INPUTS = ["data/raw/portwatch/ports_db*", "data/raw/portwatch/chokepoints_db*", "data/raw/portwatch/laneE_calls*"]
COMPARE = [
    "data/interim/ports_db.csv",
    "data/interim/dim_port_draft.csv",
    "data/clean/dim_port.csv",
    "data/raw/events/events_candidates.csv",
    "data/raw/events/events_final.csv",
    "data/raw/events/crisis_phase.csv",
    "reports/checkpoints/CP1-E1_rerun_Q-E-37.csv",
]
PROTECTED = ["data", "reports/checkpoints", "docs"]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else "missing"


def snapshot():
    """Hashes of the Lane E files in the project, to show the run did not touch them."""
    files = [ROOT / p for p in COMPARE]
    files += sorted((ROOT / "data" / "raw" / "events").rglob("*"))
    for pattern in RAW_INPUTS:
        files += sorted(ROOT.glob(pattern))
    files += sorted((ROOT / "reports" / "checkpoints").glob("CP1-E*")) + [ROOT / "docs" / "05_decisions_log.md"]
    return {p: sha(p) for p in files if p.is_file()}


def prepare(work):
    if work.exists() and any(work.iterdir()):
        raise SystemExit(f"STOP: {work} is not empty")
    if work.resolve() == ROOT or ROOT in work.resolve().parents:
        raise SystemExit("STOP: the work folder must be outside the project")
    skip = shutil.ignore_patterns("__pycache__")
    shutil.copytree(ROOT / "scripts", work / "scripts", ignore=skip)
    shutil.copytree(ROOT / "docs", work / "docs")
    for d in ("data/raw/portwatch", "data/raw/events", "data/interim", "data/clean", "reports/checkpoints"):
        (work / d).mkdir(parents=True, exist_ok=True)
    for pattern in RAW_INPUTS:
        for f in ROOT.glob(pattern):
            shutil.copy2(f, work / f.relative_to(ROOT))
    shutil.copytree(ROOT / "data/raw/events/sources", work / "data/raw/events/sources")
    note = "reports/checkpoints/CP1-E2_note_Q-E-36.md"
    shutil.copy2(ROOT / note, work / note)
    (work / "reports" / "agent_log_E.md").write_text("| time | script | input | output | rows | notes |\n", encoding="utf-8")


def main():
    work = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(tempfile.mkdtemp(prefix="laneE_rebuild_"))
    before = snapshot()
    prepare(work)
    raw_before = {p: sha(p) for p in (work / "data" / "raw").rglob("*") if p.is_file()}
    dead = "http://127.0.0.1:9"  # any attempt to download fails
    env = {**os.environ, "HTTP_PROXY": dead, "HTTPS_PROXY": dead, "NO_PROXY": "", "PYTHONDONTWRITEBYTECODE": "1"}
    after_e07 = None
    print("work folder:", work)
    for n, name in enumerate(ORDER, 1):
        r = subprocess.run([sys.executable, "-X", "utf8", str(work / "scripts" / name)], cwd=work, env=env,
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        print(f"{n:2d}/{len(ORDER)} {name}: {'ok' if r.returncode == 0 else 'FAILED'}", flush=True)
        if r.returncode:
            print(r.stdout[-2000:], r.stderr[-4000:])
            log(SCRIPT, "saved raw files", str(work), "-", f"FAILED at {name} (exit {r.returncode})")
            raise SystemExit(1)
        if name.startswith("E07"):
            after_e07 = sha(work / "data" / "clean" / "dim_port.csv")

    final = sha(work / "data" / "clean" / "dim_port.csv")
    rows = len((work / "data" / "clean" / "dim_port.csv").read_bytes().splitlines()) - 1
    results = [("dim_port after E07 is the 71-port file", after_e07 == EXPECTED_71),
               ("final dim_port sha256 matches 74d4dea1...", final == EXPECTED_SHA),
               ("final dim_port has 70 ports", rows == 70)]
    results += [(f"rebuilt {p} is byte-identical to the project file", sha(work / p) == sha(ROOT / p) != "missing")
                for p in COMPARE]
    changed_raw = [p for p, h in raw_before.items() if sha(p) != h and not p.name.endswith(".csv")]
    results.append(("copied raw downloads unchanged by the run", not changed_raw))
    results.append(("project data, checkpoints and decisions log unchanged", snapshot() == before))
    for label, ok in results:
        print("PASS" if ok else "FAIL", label)
    print("dim_port sha256:", final)
    bad = [label for label, ok in results if not ok]
    log(SCRIPT, f"saved raw files, {len(ORDER)} scripts, network blocked", str(work), f"{rows} ports",
        f"from-scratch run: {len(results) - len(bad)}/{len(results)} checks PASS; dim_port sha256 {final}"
        + (f"; FAILED: {'; '.join(bad)}" if bad else ""))
    raise SystemExit(1 if bad else 0)


if __name__ == "__main__":
    main()
