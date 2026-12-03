"""E3: save the pages used to verify candidate events (data/raw/events/sources/) with sidecars.
Each URL came from a web search on 3 Dec 2026. Existing files are skipped; failures are recorded, not replaced."""
import datetime as dt
import hashlib
import json

import requests

from E_common import ROOT, log, sha256

SCRIPT = "scripts/E08_fetch_event_sources.py"
DEST = ROOT / "data" / "raw" / "events" / "sources"
URLS = """
https://commonslibrary.parliament.uk/research-briefings/cbp-10521/
https://www.britannica.com/event/2026-Iran-war
https://www.congress.gov/crs-product/R45281
https://en.wikipedia.org/wiki/2026_Strait_of_Hormuz_crisis
https://www.seatrade-maritime.com/security/oman-ports-targeted-by-drone-attacks
https://www.thenationalnews.com/business/energy/2026/03/12/irans-attack-on-salahah-aims-to-close-hormuz-exit-ramps/
https://www.cnbc.com/2026/03/14/some-oil-loading-operations-in-uae-hub-suspended-after-fire-reuters.html
https://www.argusmedia.com/en/news-and-insights/latest-market-news/2801474-fujairah-oil-loadings-halted-after-new-drone-strike
https://www.marineinsight.com/drone-attack-halts-oil-loadings-at-uaes-fujairah-port-after-fire-at-critical-energy-hub/
https://www.globalsecurity.org/military/library/news/2026/03/mil-260311-iea01.htm
https://www.cnbc.com/2026/03/11/iea-oil-reserves-crude-prices-iran-g7-energy.html
https://aljazeera.com/news/2026/4/7/trump-suspends-iran-bombing-for-two-weeks-following-dire-threats
https://ici.radio-canada.ca/rci/en/news/2244417/u-s-iran-agree-to-2-week-ceasefire-as-tehran-agrees-to-reopen-strait-of-hormuz
https://www.centcom.mil/MEDIA/PUBLIC-RELEASES/Article/4457255/us-to-blockade-ships-entering-or-exiting-iranian-ports/
https://www.aljazeera.com/news/2026/4/13/us-military-threatens-to-blockade-all-iranian-ports-starting-on-monday/
https://fortune.com/2026/04/18/iran-strait-of-hormuz-regime-factional-infighting-us-naval-blockade-oil-irgc/
https://www.jpost.com/middle-east/iran-news/article-893410
https://www.npr.org/2026/04/18/nx-s1-5789780/iran-middle-east-updates
https://profit.pakistantoday.com.pk/2026/04/30/karachi-port-handles-record-111300-teus-amid-middle-east-crisis/
https://www.arabnews.com/node/2647828/pakistan
https://www.dawn.com/news/2009363/karachi-port-handles-record-containers
https://dailytimes.com.pk/1510713/karachi-port-sets-national-record-with-2-65m-teus-handled-in-fiscal-year/
https://gcaptain.com/u-s-military-denies-reported-restart-of-u-s-naval-escorts-in-strait-of-hormuz/
https://www.clevelandjewishnews.com/jns/trump-pauses-hormuz-escort-plan-amid-iran-talks/article_9ff658ec-4bad-5b07-8378-31001675d61e.html
https://en.wikipedia.org/wiki/Operation_Project_Freedom
https://maritime-executive.com/article/iran-launches-persian-gulf-strait-authority-to-administer-hormuz-tolls
https://www.jpost.com/middle-east/iran-news/article-896582
https://en.wikipedia.org/wiki/Persian_Gulf_Strait_Authority
https://home.treasury.gov/news/press-releases/sb0507
https://ofac.treasury.gov/recent-actions/20260527_33
https://www.dawn.com/news/amp/2003508
https://www.cnn.com/2026/06/17/middleeast/us-iran-war-mou-text-intl
https://www.nbcnews.com/world/iran/strait-hormuz-reopen-us-lift-iran-sanctions-14-point-deal-seeking-end-rcna350513
https://timesofoman.com/article/173167-us-iran-sign-14-point-mou-ending-military-operations-reopening-hormuz
https://www.aljazeera.com/news/2026/6/18/us-military-says-it-has-lifted-naval-blockade-of-iranian-ports
https://www.imo.org/en/mediacentre/secretarygeneral/pages/statement-pause-evacuation-plan-strait-of-hormuz.aspx
https://www.imo.org/en/mediacentre/hottopics/pages/middle-east-strait-of-hormuz.aspx
https://www.aljazeera.com/news/2026/6/26/why-has-the-un-paused-plans-to-evacuate-sailors-from-the-strait-of-hormuz
https://www.rivieramm.com/news-content-hub/imo-oman-phased-evacuation-plan-sets-out-temporary-safe-corridors-to-move-ships-and-seafarers-through-hormuz-89178
https://english.news.cn/20260626/2dcf7c3f18b844a48e155a76573de464/c.html
https://www.washingtontimes.com/news/2026/jul/8/us-iran-ceasefire-collapses-amid-new-strikes-trump-mulls-restarting/
https://abcnews.com/Politics/us-iran-ceasefire-mou-broke-timeline/story?id=134622392
https://www.centcom.mil/MEDIA/PUBLIC-RELEASES/Article/4542098/us-forces-to-resume-naval-blockade-against-iran/
https://thehill.com/homenews/administration/5965639-trump-reinstates-naval-blockade-iran/
https://www.aljazeera.com/news/2026/8/17/us-iran-memorandum-of-understanding-expires-how-and-why-it-fell-apart
https://www.upi.com/Top_News/World-News/2026/08/28/Iran-CENTCOM-Hormuz-sea-mines/4511787898915/
https://www.timesofisrael.com/liveblog_entry/us-centcom-chief-flies-over-strait-of-hormuz-says-its-free-of-mines/
https://www.middleeasteye.net/live-blog/live-blog-update/iran-blacklists-77-ships-accused-breaking-strait-hormuz-rules
https://timesofoman.com/article/176404-irans-hormuz-regulatory-body-blacklists-11-more-vessels-transiting-through-strait-over-non-compliance
https://windward.ai/blog/77-ships-blacklisted-irans-failing-hormuz-toll-regime/
https://www.bairdmaritime.com/tugs/offshore-tugs-and-operations/iran-blacklists-hormuz-support-vessels
https://www.ttnews.com/articles/hormuz-blacklists-tugboats
https://zerocarbon-analytics.org/insights/briefings/asian-countries-most-at-risk-from-oil-and-gas-supply-disruptions-in-strait-of-hormuz/
https://www.eia.gov/todayinenergy/detail.php?id=65504
https://www.pbs.org/newshour/world/why-a-u-s-blockade-on-iran-seems-to-be-working
https://www.militarytimes.com/news/your-military/2026/04/14/us-blockade-halts-ship-traffic-to-iranian-ports-centcom-says/
https://thepeninsulaqatar.com/article/13/04/2026/us-blockade-of-iranian-ports-takes-effect
https://www.globalsecurity.org/military/library/news/2026/04/mil-260413-rferl03.htm
https://www.stripes.com/theaters/middle_east/2026-06-18/us-forces-lift-naval-blockade-22008434.html
https://www.tbsnews.net/world/us-lifts-maritime-blockade-iranian-ports-after-peace-deal-1466851
https://www.business-standard.com/world-news/us-lifts-maritime-blockade-on-ships-bound-for-iranian-ports-centcom-126061801444_1.html
https://www.iranintl.com/en/202607148782
https://6abc.com/post/us-attacks-iran-tehran-retaliates-middle-east-threatening-return-war/19505227/
https://asia.nikkei.com/spotlight/iran-tensions/iran-war/us-resumes-iran-blockade-after-ships-attacked-in-hormuz
https://www.cnn.com/2026/08/17/world/live-news/iran-war-trump
https://www.newsnationnow.com/world/us-iran-war-memorandum-of-understanding/
https://news.cgtn.com/news/2026-08-17/US-Iran-MoU-expires-after-60-days-Where-do-things-stand--1PGHBkN01Rm/p.html
https://www.usnews.com/news/world/articles/2026-08-24/iran-warns-vessels-violating-hormuz-transit-rules-of-fines-detention
https://www.marineinsight.com/iran-blacklists-45-tankers-threatens-fines-detention-and-cargo-confiscation-in-strait-of-hormuz/
https://maritime-executive.com/article/iran-blacklists-ships-threatening-detention-confiscation-and-fines
https://globalnews.ca/news/11713355/iran-strait-of-hormuz-ships-threat
https://www.rivieramm.com/news-content-hub/iran-declares-strait-of-hormuz-closed-threatens-to-set-ships-ablaze-if-they-attempt-to-pass-87987
https://www.al-monitor.com/originals/2026/03/iran-vows-attack-any-ship-trying-pass-through-strait-hormuz
https://en.wikipedia.org/wiki/2026_Iranian_strikes_on_Oman
https://www.siasat.com/hormuz-routes-free-and-clear-of-iranian-mines-centcom-chief-3564500/
https://www.maritimegateway.com/centcom-says-hormuz-transit-lanes-cleared-of-mines-as-shipping-incidents-persist/
https://www.themarysue.com/us-says-the-main-strait-of-hormuz-shipping-routes-are-clear-of-mines-but-17-tankers-were-attacked-in-the-waterway-in-november/
https://en.wikipedia.org/wiki/2026_United_States_naval_blockade_of_Iran
https://www.iea.org/about/oil-security-and-emergency-response/strait-of-hormuz
https://www.npr.org/2026/07/08/nx-s1-5883929/trump-nato-iran-strikes-press-conference
https://www.wam.ae/en/article/byzgp2c-two-drones-target-oman’s-duqm-port-infrastructure
https://qna.org.qa/en/News-Area/News/2026-3/3/multiple-drones-strike-fuel-tank-at-duqm-port-in-oman
https://timesofoman.com/article/169005-fuel-tanks-targeted-at-duqm-port-by-drones
https://www.omanobserver.om/ampArticle/1185393
https://www.muscatdaily.com/2026/03/03/drones-target-ports-in-duqm-and-salalah/
https://www.omanobserver.om/article/1185938/oman/drones-downed-fuel-tanks-struck-at-salalah-port-no-casualties
https://qna.org.qa/en/News-Area/News/2026-3/11/drones-shot-down-in-oman-as-others-strike-fuel-tanks-at-salalah-port
https://www.argusmedia.com/en/news-and-insights/latest-market-news/2800095-oman-s-salalah-port-halts-operations-after-drone-attack
https://thepeninsulaqatar.com/article/11/03/2026/drones-shot-down-in-oman-as-others-strike-fuel-tanks-at-salalah-port
https://www.iranwatch.org/library/governments/united-states/executive-branch/department-defense/us-military-supports-launch-project-freedom-strait-hormuz
https://aa.com.tr/en/americas/us-military-confirms-it-will-launch-project-freedom-to-secure-transit-in-strait-of-hormuz/3925972
https://gcaptain.com/u-s-launches-project-freedom-to-escort-ships-out-of-hormuz-as-risks-of-clash-with-iran-loom/
https://mykn.kuehne-nagel.com/news/article/iran-introduces-transit-authority-and-new
https://www.ttnews.com/articles/iran-creates-new-agency
https://gulfnews.com/world/mena/defying-maritime-law-iran-imposes-new-shipping-rules-in-strait-of-hormuz-1.500532868
https://news.usni.org/2026/06/18/u-s-ends-naval-blockade-of-iran
https://www.militarytimes.com/news/your-navy/2026/06/18/us-military-lifts-navy-blockade-in-strait-of-hormuz-after-two-months/
https://www.dawn.com/news/amp/2008921
https://www.koreatimes.co.kr/world/20260708/trump-says-interim-accord-with-iran-to-end-war-is-over
https://www.axios.com/2026/07/08/trump-iran-ceasefire-over-rhetoric-attacks
https://www.spglobal.com/energy/en/news-research/latest-news/crude-oil/091026-appec-aster-shifts-70-of-crude-slate-beyond-persian-gulf-amid-hormuz-disruptions
https://www.mti.gov.sg/newsroom/transcript-of-speech-by-minister-of-state-for-trade-and-industry-gan-siow-huang-at-the-asia-pacific-petroleum-conference--appec--2026/
https://www.opis.com/resources/energy-market-news-from-opis/singapore-poised-for-oil-import-surge-amid-iran-war-supply-disruptions/
https://www.hellenicshippingnews.com/?p=1147277
https://www.bairdmaritime.com/amp/story/shipping/tankers/the-reasons-behind-asias-reliance-on-middle-east-oil-supplies
https://theindependent.sg/how-singapore-s-refineries-bunkers-stabilise-oil-prices-during-a-conflict-in-the-middle-east/
""".split()

DEST.mkdir(parents=True, exist_ok=True)
ok = bad = 0
for url in URLS:
    stem = hashlib.sha256(url.encode()).hexdigest()[:12]
    page, meta = DEST / f"{stem}.html", DEST / f"{stem}.html.meta.json"
    if meta.exists():
        continue
    info = {"source": "event verification page", "url": url,
            "download_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
            "http_status": None, "rows": None, "sha256": None, "notes": ""}
    try:
        r = requests.get(url, timeout=40, headers={"User-Agent": "Mozilla/5.0 (student research client)"})
        info["http_status"] = r.status_code
        if r.ok:
            page.write_bytes(r.content)
            info["sha256"] = sha256(page)
            ok += 1
        else:
            info["notes"] = "page not saved"
            bad += 1
    except requests.RequestException as e:
        info["notes"] = f"request failed: {type(e).__name__}"
        bad += 1
    meta.write_text(json.dumps(info, indent=2), encoding="utf-8")
    print(info["http_status"], info["notes"], url, flush=True)
log(SCRIPT, f"{len(URLS)} URLs", "data/raw/events/sources/", f"saved {ok}, not saved {bad}", "pages for event verification")
