"""Crawl potential.ly sitemap and collect on-page SEO / GEO signals. Output: JSON to argv[1]."""
import json, re, sys, time, ssl, gzip
import urllib.request, urllib.error
from html.parser import HTMLParser
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urljoin, urlparse

OUT = sys.argv[1]
BASE = "https://www.potential.ly"
SITEMAP = f"{BASE}/sitemap.xml"


def section_of(url):
    path = url.replace(BASE, "").strip("/")
    if path.startswith("resources/"): return "resources"
    if path in ("privacy", "terms", "accessibility", "help"): return "legal"
    return "page"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0 Safari/537.36"
CTX = ssl.create_default_context()


class Follow308(urllib.request.HTTPRedirectHandler):
    """Python 3.9's urllib doesn't follow 308 Permanent Redirect (Next.js/Vercel uses it), so treat it like 307."""
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return super().redirect_request(req, fp, 307 if code == 308 else code, msg, headers, newurl)
    http_error_308 = urllib.request.HTTPRedirectHandler.http_error_302


urllib.request.install_opener(urllib.request.build_opener(Follow308, urllib.request.HTTPSHandler(context=CTX)))


def fetch(url, ua=UA, method="GET", timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": ua, "Accept-Encoding": "gzip"}, method=method)
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read() if method == "GET" else b""
            if r.headers.get("Content-Encoding") == "gzip":
                body = gzip.decompress(body)
            return {"status": r.status, "final": r.geturl(), "ms": int((time.time() - t0) * 1000),
                    "body": body.decode("utf-8", "replace"), "headers": dict(r.headers)}
    except urllib.error.HTTPError as e:
        return {"status": e.code, "final": url, "ms": int((time.time() - t0) * 1000), "body": "", "headers": dict(e.headers or {})}
    except Exception as e:
        return {"status": 0, "final": url, "ms": int((time.time() - t0) * 1000), "body": "", "error": str(e)[:200], "headers": {}}


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title = ""; self._in_title = False
        self.meta = {}; self.canonical = None
        self.h = {"h1": [], "h2": [], "h3": []}; self._hcur = None; self._hbuf = ""
        self.jsonld = []; self._in_ld = False; self._ldbuf = ""
        self.imgs = 0; self.imgs_noalt = 0
        self.links = []
        self.lists = 0; self.tables = 0
        self.text = []; self._skip = 0
        self.lang = None

    def handle_starttag(self, tag, a):
        a = dict(a)
        if tag == "html": self.lang = a.get("lang")
        if tag == "title" and not self.title: self._in_title = True
        if tag == "meta":
            k = (a.get("name") or a.get("property") or "").lower()
            if k: self.meta[k] = a.get("content", "")
        if tag == "link" and (a.get("rel") or "").lower() == "canonical": self.canonical = a.get("href")
        if tag in self.h: self._hcur = tag; self._hbuf = ""
        if tag == "script":
            if (a.get("type") or "") == "application/ld+json": self._in_ld = True; self._ldbuf = ""
            else: self._skip += 1
        if tag in ("style", "noscript"): self._skip += 1
        if tag == "img":
            self.imgs += 1
            if not (a.get("alt") or "").strip(): self.imgs_noalt += 1
        if tag == "a" and a.get("href"): self.links.append(a["href"])
        if tag in ("ul", "ol"): self.lists += 1
        if tag == "table": self.tables += 1

    def handle_endtag(self, tag):
        if tag == "title": self._in_title = False
        if tag == self._hcur:
            self.h[tag].append(re.sub(r"\s+", " ", self._hbuf).strip()); self._hcur = None
        if tag == "script":
            if self._in_ld:
                self.jsonld.append(self._ldbuf); self._in_ld = False
            elif self._skip: self._skip -= 1
        if tag in ("style", "noscript") and self._skip: self._skip -= 1

    def handle_data(self, d):
        if self._in_title: self.title += d
        if self._hcur: self._hbuf += d
        if self._in_ld: self._ldbuf += d
        elif not self._skip: self.text.append(d)


def ld_types(blobs):
    types = set(); dates = {}
    def walk(o):
        if isinstance(o, dict):
            t = o.get("@type")
            if isinstance(t, str): types.add(t)
            elif isinstance(t, list): types.update(x for x in t if isinstance(x, str))
            for k in ("datePublished", "dateModified"):
                if k in o and k not in dates: dates[k] = o[k]
            for v in o.values(): walk(v)
        elif isinstance(o, list):
            for v in o: walk(v)
    for b in blobs:
        try: walk(json.loads(b))
        except Exception: pass
    return sorted(types), dates


def analyse(item):
    url, section, lastmod = item
    r = fetch(url)
    rec = {"url": url, "section": section, "lastmod": lastmod, "status": r["status"], "ms": r["ms"],
           "final": r["final"], "bytes": len(r["body"])}
    if r["status"] != 200 or not r["body"]:
        rec["error"] = r.get("error"); return rec
    p = Page()
    try: p.feed(r["body"])
    except Exception as e: rec["parse_error"] = str(e)[:100]
    text = re.sub(r"\s+", " ", " ".join(p.text)).strip()
    types, dates = ld_types(p.jsonld)
    internal = set(); external = 0
    for h in p.links:
        u = urljoin(r["final"], h.split("#")[0])
        pu = urlparse(u)
        if pu.scheme not in ("http", "https"): continue
        if pu.netloc.endswith("potential.ly"): internal.add(u)
        else: external += 1
    qheads = [h for h in p.h["h2"] + p.h["h3"] if h.strip().endswith("?")]
    rec.update({
        "title": p.title.strip(), "title_len": len(p.title.strip()),
        "meta_desc": p.meta.get("description", ""), "meta_desc_len": len(p.meta.get("description", "")),
        "og_title": bool(p.meta.get("og:title")), "og_image": bool(p.meta.get("og:image")),
        "robots": p.meta.get("robots", ""), "canonical": p.canonical, "lang": p.lang,
        "published": p.meta.get("article:published_time") or dates.get("datePublished"),
        "modified": p.meta.get("article:modified_time") or dates.get("dateModified"),
        "h1": p.h["h1"], "h2_count": len(p.h["h2"]), "h3_count": len(p.h["h3"]),
        "h2": p.h["h2"][:12], "question_headings": qheads[:10],
        "schema": types, "words": len(text.split()),
        "imgs": p.imgs, "imgs_noalt": p.imgs_noalt, "internal_links": sorted(internal), "external_links": external,
        "lists": p.lists, "tables": p.tables,
        "has_faq": ("FAQPage" in types) or bool(re.search(r"frequently asked|\bFAQs?\b", " ".join(p.h["h2"] + p.h["h3"]), re.I)),
        "author_meta": p.meta.get("author", ""),
    })
    return rec


def main():
    items = []
    sm_info = {}
    r = fetch(SITEMAP)
    locs = re.findall(r"<url>\s*<loc>([^<]+)</loc>(?:\s*<lastmod>([^<]+)</lastmod>)?", r["body"])
    for loc, lm in locs:
        items.append((loc, section_of(loc), lm or None))
    for sec in ("page", "resources", "legal"):
        sm_info[sec] = {"count": sum(1 for i in items if i[1] == sec), "http_urls": sum(1 for i in items if i[1] == sec and i[0].startswith("http://"))}
    seen = set(); uniq = []
    for it in items:
        if it[0] not in seen: seen.add(it[0]); uniq.append(it)
    print(f"crawling {len(uniq)} urls", flush=True)
    with ThreadPoolExecutor(max_workers=6) as ex:
        pages = list(ex.map(analyse, uniq))

    # Internal link check: links not in sitemap, HEAD (fallback GET)
    sm_urls = {p["url"].rstrip("/") for p in pages}
    linked = {}
    for p in pages:
        for l in p.get("internal_links", []):
            linked.setdefault(l, set()).add(p["url"])
    extra = [u for u in linked if u.rstrip("/") not in sm_urls and not re.search(r"\.(pdf|jpg|jpeg|png|svg|webp|gif|mp4|docx?|xlsx?|zip)$|/wp-content/|/feed/?$|\?", u, re.I)]
    print(f"checking {len(extra)} non-sitemap internal links", flush=True)
    def chk(u):
        r = fetch(u, method="GET", timeout=20)
        return {"url": u, "status": r["status"], "final": r["final"], "linked_from": sorted(linked[u])[:5], "linked_from_count": len(linked[u])}
    with ThreadPoolExecutor(max_workers=6) as ex:
        link_checks = list(ex.map(chk, extra[:600]))
    for p in pages:
        p["internal_link_count"] = len(p.pop("internal_links", []))

    # Site-level checks
    site = {}
    rb = fetch(f"{BASE}/robots.txt"); site["robots_txt"] = rb["body"][:2000]; site["robots_status"] = rb["status"]
    for f in ["llms.txt", "llms-full.txt", ".well-known/security.txt"]:
        site[f] = fetch(f"{BASE}/{f}")["status"]
    h = fetch("http://potential.ly/"); site["http_to_https"] = h["final"]
    w = fetch("https://potential.ly/"); site["www_final"] = w["final"]; site["www_status"] = w["status"]
    nf = fetch(f"{BASE}/this-page-should-not-exist-404-check/"); site["soft404_status"] = nf["status"]
    home = fetch(f"{BASE}/")
    hh = {k.lower(): v for k, v in home["headers"].items()}
    site["headers"] = {k: hh.get(k) for k in ["strict-transport-security", "content-security-policy", "x-frame-options", "x-content-type-options", "referrer-policy", "server", "cache-control", "cf-cache-status", "x-powered-by"]}
    bots = {"Googlebot": "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)",
            "Bingbot": "Mozilla/5.0 (compatible; bingbot/2.0; +http://www.bing.com/bingbot.htm)",
            "OAI-SearchBot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; OAI-SearchBot/1.0; +https://openai.com/searchbot",
            "GPTBot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; GPTBot/1.1; +https://openai.com/gptbot",
            "ChatGPT-User": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; ChatGPT-User/1.0; +https://openai.com/bot",
            "PerplexityBot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; PerplexityBot/1.0; +https://perplexity.ai/perplexitybot)",
            "ClaudeBot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; ClaudeBot/1.0; +claudebot@anthropic.com)",
            "Applebot": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_5) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/13.1.1 Safari/605.1.15 (Applebot/0.1; +http://www.apple.com/go/applebot)",
            "CCBot": "CCBot/2.0 (https://commoncrawl.org/faq/)"}
    site["bot_access"] = {}
    for name, ua in bots.items():
        r = fetch(f"{BASE}/", ua=ua)
        site["bot_access"][name] = {"status": r["status"], "bytes": len(r["body"]), "has_h1": "<h1" in r["body"]}
    site["sitemaps"] = sm_info
    json.dump({"crawled_at": time.strftime("%Y-%m-%dT%H:%M:%S"), "site": site, "pages": pages, "link_checks": link_checks}, open(OUT, "w"), indent=1)
    print("done", len(pages), "pages;", sum(1 for l in link_checks if l["status"] >= 400 or l["status"] == 0), "broken links", flush=True)


main()
