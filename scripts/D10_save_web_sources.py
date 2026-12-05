"""D2: save the web pages that rows of official_monthly_raw.csv are copied from.

Pages already saved are not requested again. Failures are logged, not worked around (D-Q5).
"""
from D_common import RAW, fetch, log, save_raw, sha256

OUT = RAW / "web"
PROFIT = "https://profit.pakistantoday.com.pk"
PAGES = [  # (saved name, url, source label)
    ("pqa_port_performance", "https://www.pqa.gov.pk/en/port-operations/port-performance", "PQA port performance page (official)"),
    ("kpt_port_statistics", "https://kpt.gov.pk/pages/21/port-statistics", "KPT port statistics page (official)"),
    ("kpt_performance_report", "https://kpt.gov.pk/pages/114/KPT-Performance-Report-(March-2025-to-March-2026)", "KPT performance report page (official)"),
    ("press_arynews_kpt_2003", "https://arynews.tv/karachi-port-surpasses-2000-ship-calls-marking-eight-year-high", "press citing KPT data"),
    ("press_dailytimes_1508555", "https://dailytimes.com.pk/1508555/karachi-port-surpasses-2000-vessel-calls-after-nearly-eight-years/", "press citing KPT data"),
    ("press_profit_kpt_fy26", PROFIT + "/2026/08/01/kpt-cargo-throughput-surges-past-55-million-tons-in-fy26-on-import-boom", "press citing KPT"),
    ("press_profit_pqa_julmar", PROFIT + "/2026/03/31/port-qasim-cargo-rises-8-2-to-36-5-million-tonnes-despite-fewer-ships/", "press citing PQA"),
    ("press_tribune_pqa_julmar", "https://tribune.com.pk/story/2600213/port-qasim-cargo-rises-82-despite-fewer-ships", "press citing PQA"),
    ("press_brecorder_40418919", "https://www.brecorder.com/news/40418919", "press, April record"),
    ("press_profit_april_record", PROFIT + "/2026/04/30/karachi-port-handles-record-111300-teus-amid-middle-east-crisis/", "press, April record"),
    ("press_brecorder_40426332", "https://www.brecorder.com/news/40426332/karachi-port-sets-national-record-with-265mn-teus-handled-in-fiscal-year", "press, April record"),
    ("press_dailytimes_1510713", "https://dailytimes.com.pk/1510713/karachi-port-sets-national-record-with-2-65m-teus-handled-in-fiscal-year/", "press, April record"),
    ("press_inp_kpt_octmar", "https://inp.net.pk/article-detail/inp-wealthpk/kpt-cargo-handling-rises-223-on-strong-dry-bulk-container-growth", "press (INP-WealthPk) citing KPT; link given by reviewer, Q-D-13"),
]
OUT.mkdir(parents=True, exist_ok=True)
for name, url, source in PAGES:
    path = OUT / f"{name}.html"
    if path.exists():
        print("exists", name)
        continue
    r, errors = fetch(url, attempts=2, timeout=90)
    if r is None:
        why = " ;; ".join(errors)
        log("scripts/D10_save_web_sources.py", url, "-", "-", "FAILED: " + why)
        print("FAILED", name, why)
        continue
    save_raw(path, r, source, None, "D2 source page")
    log("scripts/D10_save_web_sources.py", url, f"data/raw/pakistan_official/web/{path.name}", "-",
        f"{len(r.content)} bytes, sha256 {sha256(path)[:12]}")
    print("saved", name, len(r.content))
