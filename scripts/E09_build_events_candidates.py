"""E3: write data/raw/events/events_candidates.csv from the saved source pages.
Every quote is checked to be verbatim (under 15 words) in the saved copy of source_url_1, else the script stops.
Candidates only: nothing here is an approved event. event_date = the date in docs/02 where it gives a full date,
otherwise the date supported by source_url_1; any other date found goes in date_alternative."""
import glob
import hashlib
import html
import json
import re

import pandas as pd

from E_common import ROOT, log

SCRIPT = "scripts/E09_build_events_candidates.py"
EVENTS = ROOT / "data" / "raw" / "events"
SRC = EVENTS / "sources"


def pages():
    out = {}
    for m in glob.glob(str(SRC / "*.meta.json")):
        meta = json.load(open(m, encoding="utf-8"))
        f = m[: -len(".meta.json")]
        if meta["sha256"]:
            t = open(f, encoding="utf-8", errors="replace").read()
            t = re.sub(r"(?is)<(script|style|noscript|svg)[^>]*>.*?</\1>", " ", t)
            t = re.sub(r"<[^>]+>", " ", t)
            out[meta["url"]] = re.sub(r"\s+", " ", html.unescape(t))
    return out


GS = "https://www.globalsecurity.org/military/library/news/2026/"
# (date, label, type, origin, url1, url2, quote from url1, confidence, alternative date(s), note)
E = [
    ("2026-02-28", "US and Israel begin strikes on Iran (war begins)", "military", "S-E",
     "https://commonslibrary.parliament.uk/research-briefings/cbp-10521/",
     "https://www.al-monitor.com/originals/2026/03/iran-vows-attack-any-ship-trying-pass-through-strait-hormuz",
     "On 28 February 2026, Israel and the United States began a series of strikes", "high", "", ""),
    ("2026-03-02", "IRGC official states the Strait of Hormuz is closed", "shipping", "extra",
     "https://www.al-monitor.com/originals/2026/03/iran-vows-attack-any-ship-trying-pass-through-strait-hormuz",
     "https://globalnews.ca/news/11713355/iran-strait-of-hormuz-ships-threat",
     "The strait (of Hormuz) is closed.", "medium", "2026-02-28",
     "Statement was Monday 2 Mar; the same report says ships were first told of closure on Saturday 28 Feb."),
    ("2026-03-03", "Drone strikes hit the ports of Duqm and Salalah (Oman)", "port", "extra",
     "https://www.seatrade-maritime.com/security/oman-ports-targeted-by-drone-attacks",
     "https://qna.org.qa/en/News-Area/News/2026-3/3/multiple-drones-strike-fuel-tank-at-duqm-port-in-oman",
     "Duqm and Salalah have both been hit by drone strikes today (3 March)", "medium", "",
     "SINGLE-SOURCE for the Salalah part: QNA (citing Oman News Agency) covers Duqm only. Muscat Daily refused access (403)."),
    ("2026-03-11", "IEA members agree to release 400 million barrels of emergency oil", "diplomatic", "extra",
     GS + "03/mil-260311-iea01.htm",
     "https://www.cnbc.com/2026/03/11/iea-oil-reserves-crude-prices-iran-g7-energy.html",
     "unanimously agreed today to make 400 million barrels of oil", "high", "", "First source is a copy of the IEA press release."),
    ("2026-03-11", "Salalah port fuel tanks set on fire by drones; operations suspended", "port", "extra",
     "https://www.omanobserver.om/article/1185938/oman/drones-downed-fuel-tanks-struck-at-salalah-port-no-casualties",
     "https://www.argusmedia.com/en/news-and-insights/latest-market-news/2800095-oman-s-salalah-port-halts-operations-after-drone-attack",
     "several drones were downed, while others struck fuel tanks at Salalah Port", "medium", "2026-03-12",
     "Oman Observer, QNA (11 Mar) and Argus (late 11 Mar) agree; The National (12 Mar) says Thursday. "
     "The National says Iran denied targeting Salalah."),
    ("2026-03-14", "Fujairah oil loading partly suspended after drone interception and fire", "port", "extra",
     "https://www.marineinsight.com/drone-attack-halts-oil-loadings-at-uaes-fujairah-port-after-fire-at-critical-energy-hub/",
     "https://www.cnbc.com/2026/03/14/some-oil-loading-operations-in-uae-hub-suspended-after-fire-reuters.html",
     "were temporarily suspended on Saturday after debris from a drone interception", "high", "", ""),
    ("2026-04-08", "Two-week US-Iran ceasefire", "diplomatic", "extra",
     "https://commonslibrary.parliament.uk/research-briefings/cbp-10521/",
     "https://ici.radio-canada.ca/rci/en/news/2244417/u-s-iran-agree-to-2-week-ceasefire-as-tehran-agrees-to-reopen-strait-of-hormuz",
     "A conditional ceasefire was declared on 8 April.", "medium", "2026-04-07",
     "Radio-Canada story posted 7 Apr (North American time). Probably a time-zone difference (my reading)."),
    ("2026-04-13", "US blockade of Iranian ports begins", "military", "S-E",
     "https://thepeninsulaqatar.com/article/13/04/2026/us-blockade-of-iranian-ports-takes-effect",
     "https://commonslibrary.parliament.uk/research-briefings/cbp-10521/",
     "The US blockade of Iranian ports took effect Monday evening, April 13, 2026.", "high", "", ""),
    ("2026-04-17", "Iran's foreign minister declares the Strait open", "diplomatic", "extra",
     "https://fortune.com/2026/04/18/iran-strait-of-hormuz-regime-factional-infighting-us-naval-blockade-oil-irgc/",
     "https://www.jpost.com/middle-east/iran-news/article-893410",
     "Foreign Minister Abbas Araghchi said the strait was", "high", "", ""),
    ("2026-04-18", "Iran's military says the Strait is closed again", "military", "extra",
     "https://www.npr.org/2026/04/18/nx-s1-5789780/iran-middle-east-updates",
     "https://fortune.com/2026/04/18/iran-strait-of-hormuz-regime-factional-infighting-us-naval-blockade-oil-irgc/",
     "Iran's military said on Saturday the Strait of Hormuz has", "high", "", ""),
    ("2026-04-30", "Karachi Port reports record monthly containers (111,300 TEU, April)", "port", "S-E",
     "https://dailytimes.com.pk/1510713/karachi-port-sets-national-record-with-2-65m-teus-handled-in-fiscal-year/",
     "https://profit.pakistantoday.com.pk/2026/04/30/karachi-port-handles-record-111300-teus-amid-middle-east-crisis/",
     "In April, the port set a new record by handling 111,300 (TEUs)", "medium", "month of April",
     "A monthly figure, not a one-day event. 30 Apr is the Profit publication date, before the month had fully ended."),
    ("2026-05-04", "US launches Project Freedom escort operation (paused 5 May)", "military", "extra",
     "https://gcaptain.com/u-s-launches-project-freedom-to-escort-ships-out-of-hormuz-as-risks-of-clash-with-iran-loom/",
     "https://aa.com.tr/en/americas/us-military-confirms-it-will-launch-project-freedom-to-secure-transit-in-strait-of-hormuz/3925972",
     "The United States has launched a major naval-backed operation in the Strait", "high", "",
     "AA quotes the CENTCOM statement giving 4 May. A search summary says CENTCOM did not call it an escort; "
     "I have not verified that in a saved page. The pause on 5 May is not covered by these two sources."),
    ("2026-05-05", "Iran establishes the Persian Gulf Strait Authority (PGSA)", "shipping", "S-E",
     "https://maritime-executive.com/article/iran-launches-persian-gulf-strait-authority-to-administer-hormuz-tolls",
     "https://www.ttnews.com/articles/iran-creates-new-agency",
     "Iran has launched an official", "medium", "2026-05-18",
     "The day 5 May rests on one source (Maritime Executive article date). AP via TTNews reports on 7 May that the agency "
     "was established; Jerusalem Post (18 May) says officially launched that day."),
    ("2026-05-27", "US Treasury (OFAC) sanctions the PGSA", "diplomatic", "extra",
     "https://home.treasury.gov/news/press-releases/sb0507", "https://www.dawn.com/news/amp/2003508",
     "Treasury Sanctions Persian Gulf Strait Authority", "high", "", "OFAC listing (ofac.treasury.gov/recent-actions/20260527_33) is also saved. Dawn story is dated 28 May (Pakistan)."),
    ("2026-06-18", "US-Iran memorandum of understanding (MoU)", "diplomatic", "S-E",
     "https://timesofoman.com/article/173167-us-iran-sign-14-point-mou-ending-military-operations-reopening-hormuz",
     "https://abcnews.com/Politics/us-iran-ceasefire-mou-broke-timeline/story?id=134622392",
     "US-Iran sign 14-point MoU ending military operations, reopening Hormuz", "medium", "2026-06-17",
     "ABC and NBC say signed 17 Jun; Times of Oman story is dated 18 Jun (docs date); CNN (17 Jun) says agreed "
     "digitally earlier with formal signing due 19 Jun."),
    ("2026-06-18", "US lifts the blockade of Iranian ports", "military", "extra",
     "https://www.tbsnews.net/world/us-lifts-maritime-blockade-iranian-ports-after-peace-deal-1466851",
     "https://www.militarytimes.com/news/your-navy/2026/06/18/us-military-lifts-navy-blockade-in-strait-of-hormuz-after-two-months/",
     "US forces on Thursday (18 June) lifted the blockade", "high", "29 May (Wikipedia only, not counted)",
     "Dawn (18 Jun) agrees. A Wikipedia page gives 29 May; under Q-E-35 it is not counted as a source."),
    ("2026-06-23", "IMO / Oman evacuation framework for stranded ships launched", "shipping", "S-E",
     "https://english.news.cn/20260626/2dcf7c3f18b844a48e155a76573de464/c.html",
     "https://www.rivieramm.com/news-content-hub/imo-oman-phased-evacuation-plan-sets-out-temporary-safe-corridors-to-move-ships-and-seafarers-through-hormuz-89178",
     "IMO launched its evacuation framework for seafarers stranded in the Strait", "high", "",
     "Xinhua says Tuesday (23 Jun); Riviera says promulgated to ships on 23 June."),
    ("2026-06-25", "IMO pauses the evacuation after a ship is attacked", "shipping", "S-E",
     "https://www.imo.org/en/mediacentre/secretarygeneral/pages/statement-pause-evacuation-plan-strait-of-hormuz.aspx",
     "https://english.news.cn/20260626/2dcf7c3f18b844a48e155a76573de464/c.html",
     "IMO has decided to temporarily pause its evacuation operation", "high", "", "First source is the IMO statement."),
    ("2026-07-08", "US-Iran ceasefire / MoU breaks down; Trump says it is over", "military", "S-E",
     "https://www.npr.org/2026/07/08/nx-s1-5883929/trump-nato-iran-strikes-press-conference",
     "https://www.koreatimes.co.kr/world/20260708/trump-says-interim-accord-with-iran-to-end-war-is-over",
     "Trump says ceasefire with Iran is 'over' as NATO summit wraps", "medium", "2026-07-07; 2026-07-14",
     "NPR and Reuters (Korea Times) agree on 8 Jul. ABC calls 7 Jul strikes the latest MoU violation; US blockade resumed "
     "14 Jul. A 12 Jul closure date appears on Wikipedia only."),
    ("2026-07-14", "US resumes the blockade of Iranian ports (announced 13 Jul)", "military", "extra",
     "https://www.iranintl.com/en/202607148782",
     "https://6abc.com/post/us-attacks-iran-tehran-retaliates-middle-east-threatening-return-war/19505227/",
     "American forces resumed a naval blockade against vessels", "high", "2026-07-13 (announcement)", ""),
    ("2026-08-17", "60-day MoU negotiating window expires", "diplomatic", "extra",
     "https://news.cgtn.com/news/2026-08-17/US-Iran-MoU-expires-after-60-days-Where-do-things-stand--1PGHBkN01Rm/p.html",
     "https://www.cnn.com/2026/08/17/world/live-news/iran-war-trump",
     "expired on Monday, with neither side showing much willingness to renew it", "high", "", ""),
    ("2026-08-23", "PGSA publishes first blacklist (45 tankers)", "shipping", "S-E",
     "https://maritime-executive.com/article/iran-blacklists-ships-threatening-detention-confiscation-and-fines",
     "https://www.marineinsight.com/iran-blacklists-45-tankers-threatens-fines-detention-and-cargo-confiscation-in-strait-of-hormuz/",
     "released on Sunday the country’s first list of non-compliant vessels", "medium", "2026-08-24",
     "Both say released Sunday (23 Aug); Windward dates the first tranche 24 Aug."),
    ("2026-10-25", "CENTCOM says primary Hormuz transit routes are free of Iranian mines", "military", "extra",
     "https://www.siasat.com/hormuz-routes-free-and-clear-of-iranian-mines-centcom-chief-3564500/",
     "https://www.maritimegateway.com/centcom-says-hormuz-transit-lanes-cleared-of-mines-as-shipping-incidents-persist/",
     "visited the Strait of Hormuz on October 25", "medium", "2026-10-30",
     "Maritime Gateway dates Cooper's statement 30 Oct. A Wikipedia reference list shows a similar claim on 25 Aug."),
    ("2026-11-24", "PGSA blacklists 26 tugboats and support vessels", "shipping", "extra",
     "https://www.bairdmaritime.com/tugs/offshore-tugs-and-operations/iran-blacklists-hormuz-support-vessels",
     "https://www.ttnews.com/articles/hormuz-blacklists-tugboats",
     "said on November 24 that it had blacklisted 26 vessels", "high", "", ""),
]


SINGLE_DAY = {"E07", "E11", "E13", "E15", "E23"}  # the chosen day is given by only one saved source


def build():
    text = pages()
    rows, problems = [], []
    for n, (d, label, typ, origin, u1, u2, quote, conf, alt, note) in enumerate(E, 1):
        for u in (u1, u2):
            if u not in text:
                problems.append(f"E{n:02d}: no saved page for {u}")
        if u1 in text and quote not in text[u1]:
            problems.append(f"E{n:02d}: quote not verbatim in source 1: {quote}")
        if len(quote.split()) >= 15:
            problems.append(f"E{n:02d}: quote has {len(quote.split())} words")
        rows.append({"event_date": d, "label": label, "type": typ, "source_url_1": u1, "source_url_2": u2,
                     "quote_under_15_words": quote, "confidence": conf, "event_id": f"E{n:02d}",
                     "candidate_origin": origin, "date_disagreement": "yes" if re.match(r"2026-", alt) and "announcement" not in alt else "no",
                     "date_alternative": alt, "exact_day_single_source": "yes" if f"E{n:02d}" in SINGLE_DAY else "no",
                     "single_source": "yes, Salalah part" if n == 3 else "no", "note": note})
    problems += [f"Wikipedia used as a source (Q-E-35): {r['event_id']}" for r in rows
                 if "wikipedia" in r["source_url_1"] + r["source_url_2"]]
    if problems:
        raise SystemExit("STOP:\n" + "\n".join(problems))
    return pd.DataFrame(rows), text


if __name__ == "__main__":
    df, _ = build()
    out = EVENTS / "events_candidates.csv"
    df.to_csv(out, index=False, encoding="utf-8")
    log(SCRIPT, "data/raw/events/sources/", "data/raw/events/events_candidates.csv", f"{len(df)}",
        f"candidates only; S-E {sum(df.candidate_origin == 'S-E')}, extra {sum(df.candidate_origin == 'extra')}; "
        f"date disagreement {sum(df.date_disagreement == 'yes')}; all quotes verified verbatim")
    print(df[["event_id", "event_date", "type", "candidate_origin", "confidence", "date_disagreement"]].to_string(index=False))
