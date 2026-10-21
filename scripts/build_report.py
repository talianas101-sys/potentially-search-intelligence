"""Assemble data/report.json for the dashboard from crawl, Lighthouse, autocomplete and GEO prompt results.

This mirrors the payload the n8n workflow will eventually POST/commit; keep the shape stable.
usage: build_report.py <workdir> <out.json>
  <workdir>/data/crawl.json    from crawl.py
  <workdir>/data/suggest.json  from suggest.py
  <workdir>/lh/, <workdir>/lh_comp/  Lighthouse JSON from run_lh.sh
"""
import json, os, re, sys, collections, statistics, urllib.request, urllib.error, ssl

S, OUT = sys.argv[1], sys.argv[2]
crawl = json.load(open(f"{S}/data/crawl.json"))
sugg = json.load(open(f"{S}/data/suggest.json"))
geo = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "geo_prompts.json")))
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0 Safari/537.36"
SNAPSHOT = "2026-10-21"
BASE = "https://www.potential.ly"
BRAND = "Potentially"


def lh_summary(path, label, url):
    d = json.load(open(path)); a = d.get("audits", {})
    if d.get("runtimeError") or not d.get("categories"):
        return {"label": label, "url": url, "error": (d.get("runtimeError") or {}).get("code", "unknown")}
    sc = {k: (round(v["score"] * 100) if v.get("score") is not None else None) for k, v in d["categories"].items()}
    nv = lambda k: (a.get(k) or {}).get("numericValue")
    # Lighthouse 13 reports most speed wins as "insights" with metricSavings rather than overallSavingsMs.
    opps = []
    for ref in d["categories"]["performance"]["auditRefs"]:
        au = a.get(ref["id"]) or {}
        if au.get("score") is None or au["score"] >= 0.9:
            continue
        ms = au.get("metricSavings") or {}
        save = max(ms.get("LCP") or 0, ms.get("FCP") or 0, (au.get("details") or {}).get("overallSavingsMs") or 0)
        if save >= 300:
            opps.append({"id": ref["id"], "title": au["title"], "savings_ms": int(save)})
    fails = []
    for cat in ("accessibility", "best-practices", "seo"):
        for ref in d["categories"][cat]["auditRefs"]:
            au = a.get(ref["id"], {})
            if ref.get("weight", 0) > 0 and au.get("score") is not None and au["score"] < 1:
                fails.append({"category": cat, "id": ref["id"], "title": au["title"]})
    return {"label": label, "url": url, "fetched": d.get("fetchTime"),
            "performance": sc.get("performance"), "accessibility": sc.get("accessibility"),
            "best_practices": sc.get("best-practices"), "seo": sc.get("seo"),
            "lcp_s": round((nv("largest-contentful-paint") or 0) / 1000, 1), "fcp_s": round((nv("first-contentful-paint") or 0) / 1000, 1),
            "tbt_ms": int(nv("total-blocking-time") or 0), "cls": round(nv("cumulative-layout-shift") or 0, 3),
            "si_s": round((nv("speed-index") or 0) / 1000, 1), "weight_kb": int((nv("total-byte-weight") or 0) / 1024),
            "requests": len(((a.get("network-requests") or {}).get("details") or {}).get("items", [])),
            "opportunities": sorted(opps, key=lambda x: -x["savings_ms"])[:6], "failing_audits": fails}


KEY_PAGES = [("Homepage", f"{BASE}/", "www_potential_ly"),
             ("Teaching & Learning", f"{BASE}/teaching-learning", "www_potential_ly_teaching-learning"),
             ("LMS Skills Capture", f"{BASE}/teaching-learning/skills-capture", "www_potential_ly_teaching-learning_skills-capture"),
             ("Portfolio Learning", f"{BASE}/teaching-learning/portfolio", "www_potential_ly_teaching-learning_portfolio"),
             ("Pathways (awards)", f"{BASE}/pathways", "www_potential_ly_pathways"),
             ("Insight Compass", f"{BASE}/insight-compass", "www_potential_ly_insight-compass"),
             ("Career readiness (NACE)", f"{BASE}/insight-compass/frameworks", "www_potential_ly_insight-compass_frameworks"),
             ("Career Services", f"{BASE}/career-services", "www_potential_ly_career-services"),
             ("CPD", f"{BASE}/cpd", "www_potential_ly_cpd"),
             ("Integrations", f"{BASE}/integrations", "www_potential_ly_integrations"),
             ("Case studies", f"{BASE}/case-studies", "www_potential_ly_case-studies"),
             ("Contact / demo", f"{BASE}/contact", "www_potential_ly_contact")]
lighthouse = [lh_summary(f"{S}/lh/{slug}__mobile.json", lab, url) for lab, url, slug in KEY_PAGES if os.path.exists(f"{S}/lh/{slug}__mobile.json")]

# name, homepage, Lighthouse slug, domain, other domains the AI answers cited for the same brand, how the answers name it
COMPETITORS = [("PebblePad", "https://pebblepad.com/", "pebblepad_com", "pebblepad.com", ["pebblepad.co.uk"], "PebblePad"),
               ("Handshake", "https://joinhandshake.co.uk/", "joinhandshake_co_uk", "joinhandshake.co.uk", ["joinhandshake.com"], "Handshake"),
               ("Symplicity", "https://www.symplicity.com/uk", "www_symplicity_com_uk", "symplicity.com", [], "Symplicity"),
               ("Abintegro (Access)", "https://www.theaccessgroup.com/en-gb/our-brands/abintegro/", "www_theaccessgroup_com_en-gb_our-brands_abintegro", "theaccessgroup.com", ["abintegro.com"], "Abintegro"),
               ("Prentus", "https://prentus.com/", "prentus_com", "prentus.com", [], "Prentus"),
               ("Anthology", "https://www.anthology.com/", "www_anthology_com", "anthology.com", [], "Anthology")]


def fetch(url):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=20, context=ssl.create_default_context()) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, ""
    except Exception:
        return 0, ""


def geo_readiness(home_url):
    st, html = fetch(home_url)
    root = "https://" + re.sub(r"^https?://", "", home_url).split("/")[0]
    rst, robots = fetch(root + "/robots.txt")
    lst, _ = fetch(root + "/llms.txt")
    types = sorted(set(re.findall(r'"@type"\s*:\s*"([A-Za-z]+)"', html)))
    blocked = []
    if rst == 200:
        ai = ("gptbot", "oai-searchbot", "chatgpt-user", "perplexitybot", "claudebot", "google-extended", "ccbot", "anthropic-ai")
        cur, in_ua = [], False
        for line in robots.splitlines():
            line = line.split("#")[0].strip()
            low = line.lower()
            if low.startswith("user-agent:"):
                if not in_ua: cur = []
                cur.append(line.split(":", 1)[1].strip().lower()); in_ua = True
            elif low.startswith("disallow:"):
                in_ua = False
                if line.split(":", 1)[1].strip() == "/":
                    blocked += [u for u in cur if u in ai]
            elif line:
                in_ua = False
    return {"homepage_status": st, "robots_txt": rst == 200, "llms_txt": lst == 200, "homepage_h1": len(re.findall(r"<h1[\s>]", html, re.I)),
            "organization_schema": any(t in types for t in ("Organization", "Corporation", "EducationalOrganization", "LocalBusiness")),
            "product_schema": any(t in types for t in ("SoftwareApplication", "WebApplication", "Product")),
            "same_as": '"sameAs"' in html, "faq_schema": "FAQPage" in types, "schema_types": types[:12],
            "ai_bots_blocked": sorted(set(blocked))}


def cites(domains, dom):
    return any(c == dom or c.endswith("." + dom) for c in domains)


competitors = []
for name, url, slug, dom, aliases, named_as in COMPETITORS:
    f = f"{S}/lh_comp/{slug}__mobile.json"
    lh = lh_summary(f, name, url) if os.path.exists(f) else {"label": name, "url": url, "error": "not_run"}
    doms = [dom] + aliases
    competitors.append({"name": name, "domain": dom, "url": url, "lighthouse": lh, "geo": geo_readiness(url),
                        "ai_mentions": sum(1 for p in geo["prompts"] if any(cites(p["cited_domains"], d) for d in doms)),
                        "ai_named": sum(1 for p in geo["prompts"] if any(r.startswith(named_as) for r in p.get("rivals_named", [])))})
brand_geo = geo_readiness(f"{BASE}/")

# ---------- crawl rollups (dedupe by final URL) ----------
pages = crawl["pages"]
ok_all = [p for p in pages if p["status"] == 200 and p.get("title") is not None]
seen = set(); uniq = []
for p in ok_all:
    k = p["final"].rstrip("/")
    if k in seen: continue
    seen.add(k); uniq.append(p)
errors = [p for p in pages if p["status"] >= 500 or p["status"] == 404]

SECTION_LABEL = {"page": "Product & company pages", "resources": "Resources (articles)"}
sections = []
for s in ("page", "resources"):
    L = [p for p in uniq if p["section"] == s]
    n = len(L) or 1
    sections.append({"section": s, "label": SECTION_LABEL[s], "pages": len(L),
                     "missing_meta": sum(1 for p in L if not p["meta_desc"]),
                     "long_title": sum(1 for p in L if p["title_len"] > 60),
                     "no_brand_title": sum(1 for p in L if BRAND not in p["title"]),
                     "missing_h1": sum(1 for p in L if not p["h1"]),
                     "multi_h1": sum(1 for p in L if len(p["h1"]) > 1),
                     "thin": sum(1 for p in L if p["words"] < 300),
                     "faq": sum(1 for p in L if p["has_faq"]),
                     "question_headings": sum(1 for p in L if p["question_headings"]),
                     "imgs": sum(p["imgs"] for p in L), "imgs_noalt": sum(p["imgs_noalt"] for p in L),
                     "avg_words": int(sum(p["words"] for p in L) / n), "avg_ms": int(sum(p["ms"] for p in L) / n)})

schema_counts = collections.Counter(t for p in uniq for t in p["schema"])
WANTED = ["Organization", "SoftwareApplication", "FAQPage", "Review", "Article", "Person", "Event", "VideoObject", "HowTo", "BreadcrumbList"]
schema = [{"type": t, "pages": schema_counts.get(t, 0)} for t in WANTED]

res = [p for p in uniq if p["section"] == "resources" and p.get("published")]
by_year = collections.Counter((p["published"] or "")[:4] for p in res)
# "On positioning" = articles about what Potentially sells today (skills, career readiness, portfolios, awards)
focus_re = re.compile(r"career|skill|employab|portfolio|readiness|award|graduate|NACE|future-ready|work\b", re.I)
focus_by_year = collections.Counter((p["published"] or "")[:4] for p in res if focus_re.search(p["title"] + " " + " ".join(p["h1"])))
cadence = [{"year": y, "items": by_year.get(y, 0), "focus_items": focus_by_year.get(y, 0)} for y in [str(y) for y in range(2021, 2027)]]
latest_resource = max((p["published"][:10] for p in res), default=None)

legacy_name = [p for p in uniq if "Potential.ly" in p["title"]]
sitemap_hygiene = [
    {"url": p["url"], "issue": f"Returns HTTP {p['status']}", "section": p["section"]} for p in errors
] + [
    {"url": f"{BASE}/case-studies", "issue": "Six institutions (Westminster, BCU, Jisc, Loughborough, UCC, Berry) share one URL: no page per case study for engines to cite", "section": "page"},
] + [
    {"url": p["url"], "issue": "Title still uses the old name “Potential.ly”", "section": p["section"]} for p in legacy_name
] + [
    {"url": f"{BASE}/resources/how-can-universities-prepare-students-for-work", "issue": "Newest article, published 13 Feb 2023: nothing new in the resource hub for 3½ years", "section": "resources"},
    {"url": f"{BASE}/resources/examples-of-learning-management-systems", "issue": "Off-positioning topic (generic LMS listicle from the corporate-learning era)", "section": "resources"},
    {"url": f"{BASE}/resources/the-student-guide-to-vpns", "issue": "One of 12 ClassOf2020 archive pages linked from /resources (correctly noindexed, but off-topic)", "section": "resources"},
]

link_checks = crawl["link_checks"]
broken_links = [{"url": l["url"], "status": l["status"], "linked_from": l["linked_from"]} for l in link_checks if l["status"] >= 400]
malformed_links = [{"href": l["url"], "linked_from_count": l["linked_from_count"], "linked_from": l["linked_from"]} for l in link_checks if l["status"] == 0]

priority_pages = []
for lab, url, slug in KEY_PAGES:
    p = next((x for x in uniq if x["final"].rstrip("/") == url.rstrip("/")), None)
    if p:
        priority_pages.append({"label": lab, "url": url, "title": p["title"], "title_len": p["title_len"], "meta_desc": p["meta_desc"],
                               "h1": p["h1"], "words": p["words"], "schema": p["schema"], "has_faq": p["has_faq"],
                               "imgs_noalt": p["imgs_noalt"], "imgs": p["imgs"]})

# ---------- keyword demand vs coverage ----------
# A page "targets" a query when the words are in its title (minus the brand suffix), H1 or URL slug.
# Meta descriptions only count towards Partial. Ties go to the page whose URL matches, then the homepage, then product pages over articles.
SECTION_RANK = {"page": 0, "resources": 2, "legal": 9}
SYN = {"careers": "career", "skills": "skill", "students": "student", "universities": "university", "platforms": "platform",
       "competencies": "competency", "awards": "award", "eportfolio": "portfolio", "eportfolios": "portfolio", "portfolios": "portfolio",
       "assessments": "assessment", "attributes": "attribute", "frameworks": "framework", "services": "service"}
tok = lambda text: {SYN.get(w, w) for w in re.findall(r"[a-z0-9]+", text.lower())}


def clean_title(t):
    parts = [x.strip() for x in re.split(r"\s[|—–-]\s", t)]
    return " ".join(x for x in parts if x.lower() not in ("potentially",)) or t


corpus = []
for p in uniq:
    if p["section"] == "legal": continue
    slug = p["final"].replace(BASE, "").replace("-", " ").replace("/", " ")
    focus = tok(clean_title(p["title"]) + " " + " ".join(p["h1"]) + " " + slug) | ({"potentially"} if p["final"].rstrip("/") == BASE else set())
    rank = -1 if p["final"].rstrip("/") == BASE else SECTION_RANK.get(p["section"], 9)
    corpus.append((p["url"], focus, focus | tok(p["meta_desc"]), rank, tok(slug)))
STOP = {"the", "a", "and", "in", "for", "of", "to", "me", "what", "is", "how", "or", "vs", "best", "uk", "e", "are", "why"}
INTENT = [(r"login|portal|\bapp\b", "Navigational / support"),
          (r"\bvs\b|alternative|reviews|price|best\b|handshake", "Comparison"),
          (r"what is|what are|meaning|why|definition", "Informational")]
NOISE = re.compile(r"high school|middle school|elementary|kids|alberta|occupational|disabilit|pdf|questionnaire|jobs|hindi|urdu|bengali|lyrics|synonym|meaning|definition|hazardous|"
                   r"power platform|celtics|free|template|cover page|parsons|new school|\bub\b|utsc|uoft|ucsd|concordia|uwo|sfu|carleton|galway|odisha|qatar|durham|newcastle|"
                   r"zetech|amity|nscs|unlv|kellogg|yale|interactive detailing|github|project|jms|hamad|wcea|nurses|download|therapist|gallup|clifton|worksheet|social work|"
                   r"printable|with answers|fun |\bufs\b|olfu|\bnba\b|ecsa|\bugc\b|ustp|stellenbosch|seoul|unesco|decider|coping|life skills|dofe|software engineer|developer|"
                   r"grant|cambridge|instrumental|highest|list of|ranking|answers|examples|ideas|vocational|employment readiness|work readiness|recruitment|job portal|job management|"
                   r"job service|important|identified as|should be used|2010|2024|2025|2026|sgsss|glasgow|srf|career advice|career guidance|national careers|hours tracker|keep track|"
                   r"cpd platform \d|cpd platform app|cpd platform login|meeting students|amp|llms|importance|^potentially$|^potential\.ly$|careers in software|evidence based|is called|"
                   r"college and career|college students|\(ccr\)|\(rdf\)|and teachers|uni career portal", re.I)


def intent_of(q):
    for rx, lab in INTENT:
        if re.search(rx, q): return lab
    return "Product / category"


keywords = []
for cluster, seeds in sugg["clusters"].items():
    terms = []
    for s, lst in seeds.items():
        if isinstance(lst, list): terms += lst
    dedup = []
    for t in terms:
        if t not in dedup and not NOISE.search(t): dedup.append(t)
    rows = []
    for t in dedup[:10]:
        toks = [w for w in tok(t) if w not in STOP]
        if not toks: continue
        best = max(corpus, key=lambda c: (sum(w in c[1] for w in toks), sum(w in c[2] for w in toks), sum(w in c[4] for w in toks), -c[3], -len(c[1])))
        focus_hit = sum(w in best[1] for w in toks); all_hit = sum(w in best[2] for w in toks)
        n = len(toks)
        cov = "Covered" if focus_hit == n else ("Partial" if all_hit == n or focus_hit / n >= 0.6 else "Gap")
        rows.append({"term": t, "intent": intent_of(t), "coverage": cov, "best_page": best[0] if cov != "Gap" else None,
                     "volume": None, "position": None})
    if rows:
        keywords.append({"cluster": cluster, "terms": rows})

# ---------- scores ----------
ok_perf = [l for l in lighthouse if l.get("performance") is not None]
avg = lambda k: round(sum(l[k] for l in ok_perf) / len(ok_perf)) if ok_perf else None
prod = next(s for s in sections if s["section"] == "page")
sa_pages = [p["url"].replace(BASE, "") for p in uniq if "SoftwareApplication" in p["schema"]]
geo_checks = [
    {"check": "AI crawlers can read the site", "status": "pass", "detail": "GPTBot, OAI-SearchBot, PerplexityBot, ClaudeBot and others all received the full homepage (HTTP 200), and robots.txt allows all agents."},
    {"check": "llms.txt discovery file", "status": "pass", "detail": "Hand-written and current: every product page, the company number and the address. One of the best examples in the sector."},
    {"check": "Organisation identity (entity) markup", "status": "warn", "detail": "Organization schema on every page with legal name and address, but no sameAs links, no “Potential.ly” alternate name and no company number. There's no Wikidata entry either."},
    {"check": "Brand-name ambiguity", "status": "fail", "detail": "“Potentially” is an everyday adverb. Autocomplete returns its meaning and synonyms, “potential.ly” returns song lyrics, and both branded prompts failed to resolve to the company."},
    {"check": "Product structured data", "status": "warn", "detail": f"SoftwareApplication schema on only {len(sa_pages)} pages ({', '.join(sa_pages)}). Pathways, Insight Compass, Portfolio, Skills Capture and CPD have none."},
    {"check": "FAQ / question-led answers", "status": "fail", "detail": f"FAQPage schema on 1 page (/pi-indicator). {prod['question_headings']} product pages use question-style headings, the format AI answers lift most easily."},
    {"check": "Author & expertise signals", "status": "pass", "detail": "Articles carry Article schema with named authors (for example AJ McCaw) and publish dates."},
    {"check": "Freshness signals", "status": "fail", "detail": f"The newest resource article is from {latest_resource}. All 22 sitemap articles date from 2021–2023, many from the platform's corporate-learning era."},
    {"check": "Third-party footprint", "status": "fail", "detail": "No G2, Capterra, G-Cloud or AlternativeTo profile surfaced. Bett and Wellfound profiles are dated, and client pages still say “Potential.ly” or use white-label names."},
]
geo_score_parts = {"Access": 100, "Entity clarity": 25, "Structured data": 55, "Answer formats": 35, "Authority signals": 25, "Freshness": 20}
geo_score = round(sum(geo_score_parts.values()) / len(geo_score_parts))

report = {
    "meta": {"client": "Potentially", "domain": "potential.ly", "snapshot_date": SNAPSHOT,
             "prepared_by": "Anas Tali", "crawl_started": crawl["crawled_at"],
             "sources": {"crawl": {"status": "live", "label": "Site crawler", "note": "Manual run 21 Oct 2026 — n8n will schedule weekly"},
                         "lighthouse": {"status": "live", "label": "Google Lighthouse 13", "note": "Mobile lab runs, 21 Oct 2026 — n8n will schedule via PageSpeed API"},
                         "geo_prompts": {"status": "live", "label": "AI answer prompt test", "note": "12 buyer prompts, 1 AI search engine, 21 Oct 2026"},
                         "autocomplete": {"status": "live", "label": "Google Autocomplete (en-GB)", "note": "Demand signals without volumes"},
                         "semrush": {"status": "pending", "label": "Semrush", "note": "Keyword volumes, rankings, AI visibility — awaiting n8n connection"},
                         "ga4": {"status": "pending", "label": "Google Analytics 4", "note": "Traffic, demo requests, AI referrals — awaiting n8n connection"}}},
    "kpis": {"urls_crawled": len(pages), "html_pages": len(uniq), "server_errors": sum(1 for p in errors if p["status"] >= 500),
             "avg_mobile_performance": avg("performance"), "avg_accessibility": avg("accessibility"), "avg_seo": avg("seo"), "avg_best_practices": avg("best_practices"),
             "worst_lcp_s": max((l["lcp_s"] for l in ok_perf), default=None), "median_lcp_s": round(statistics.median(l["lcp_s"] for l in ok_perf), 1) if ok_perf else None,
             "median_weight_mb": round(statistics.median(l["weight_kb"] for l in ok_perf) / 1024, 1) if ok_perf else None,
             "max_weight_mb": round(max(l["weight_kb"] for l in ok_perf) / 1024, 1) if ok_perf else None,
             "geo_score": geo_score, "ai_citations": sum(1 for p in geo["prompts"] if p["brand_cited"]), "ai_prompts": len(geo["prompts"]),
             "brand_mentions": sum(1 for p in geo["prompts"] if p["brand_mentioned"]),
             "entity_confused": sum(1 for p in geo["prompts"] if p.get("entity_confused")), "branded_prompts": sum(1 for p in geo["prompts"] if p["intent"].startswith("Branded")),
             "missing_meta_total": sum(s["missing_meta"] for s in sections), "pages_total_checked": sum(s["pages"] for s in sections),
             "multi_h1": sum(s["multi_h1"] for s in sections), "missing_h1": sum(s["missing_h1"] for s in sections),
             "resources": next(s for s in sections if s["section"] == "resources")["pages"], "latest_resource": latest_resource,
             "no_brand_titles": sum(s["no_brand_title"] for s in sections), "legacy_name_titles": len(legacy_name),
             "archive_links": len(link_checks), "broken_links": len(broken_links), "malformed_links": len(malformed_links), "sitemap_issues": len(sitemap_hygiene)},
    "site": crawl["site"] | {"geo": brand_geo},
    "sections": sections, "schema": schema, "cadence": cadence, "priority_pages": priority_pages,
    "sitemap_hygiene": sitemap_hygiene, "broken_links": broken_links, "malformed_links": malformed_links,
    "lighthouse": lighthouse, "competitors": competitors,
    "geo": {"score": geo_score, "score_parts": geo_score_parts, "checks": geo_checks, "prompts": geo["prompts"], "engine_note": geo["engine_note"]},
    "keywords": keywords,
    "ga4": {"status": "pending", "metrics": ["Sessions", "Organic sessions", "AI referral sessions", "Demo requests", "Case-study views", "Resource downloads"]},
    "semrush": {"status": "pending", "metrics": ["AI Visibility score", "Brand mentions", "Cited pages", "Share of voice", "Organic keywords", "Avg. position"]},
}
json.dump(report, open(OUT, "w"), indent=1, ensure_ascii=False)
print("kpis:", json.dumps(report["kpis"], indent=1))
print("competitors:", [(c["name"], c["lighthouse"].get("performance"), c["lighthouse"].get("error"), c["geo"]["llms_txt"], c["geo"]["organization_schema"], c["geo"]["same_as"], c["ai_mentions"], c["ai_named"]) for c in competitors])
print("sections:", sections)
