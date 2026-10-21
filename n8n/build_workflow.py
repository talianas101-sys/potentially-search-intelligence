"""Generate n8n/potentially-search-intelligence.workflow.json — the weekly backend for the dashboard.

Branches: sitemap crawl → PageSpeed Insights (Lighthouse) → Semrush (disabled until a key exists)
→ GA4 (disabled until OAuth is connected) → merge into the live report.json → commit to GitHub
(Vercel redeploys on push) → summary email (disabled until Gmail is connected).

usage: python3 n8n/build_workflow.py [dashboard_url]
"""
import json, os, sys, uuid

HERE = os.path.dirname(os.path.abspath(__file__))
DASHBOARD = sys.argv[1] if len(sys.argv) > 1 else "https://potentially-search-intelligence.vercel.app"

CONFIG = {
    "domain": "www.potential.ly",
    "dashboard_url": DASHBOARD,
    "github_owner": "talianas101-sys",
    "github_repo": "potentially-search-intelligence",
    "report_path": "data/report.json",
    "max_pages": 800,
    "ga4_property_id": "REPLACE_WITH_GA4_PROPERTY_ID",
    "semrush_database": "uk",
    "notify_email": "tali.anas.uk@gmail.com",
    "key_pages": [
        {"label": "Homepage", "url": "https://www.potential.ly/"},
        {"label": "Teaching & Learning", "url": "https://www.potential.ly/teaching-learning"},
        {"label": "LMS Skills Capture", "url": "https://www.potential.ly/teaching-learning/skills-capture"},
        {"label": "Portfolio Learning", "url": "https://www.potential.ly/teaching-learning/portfolio"},
        {"label": "Pathways (awards)", "url": "https://www.potential.ly/pathways"},
        {"label": "Insight Compass", "url": "https://www.potential.ly/insight-compass"},
        {"label": "Career readiness (NACE)", "url": "https://www.potential.ly/insight-compass/frameworks"},
        {"label": "Career Services", "url": "https://www.potential.ly/career-services"},
        {"label": "CPD", "url": "https://www.potential.ly/cpd"},
        {"label": "Integrations", "url": "https://www.potential.ly/integrations"},
        {"label": "Case studies", "url": "https://www.potential.ly/case-studies"},
        {"label": "Contact / demo", "url": "https://www.potential.ly/contact"},
    ],
}

# ---------------- Code node sources ----------------
EXTRACT_SITEMAPS = r"""
// potential.ly publishes a single <urlset> sitemap. If it ever becomes a <sitemapindex>, follow the children instead.
const xml = $input.first().json.data || '';
const self = 'https://' + $('Config').first().json.domain + '/sitemap.xml';
if (!/<sitemapindex/i.test(xml)) return [{ json: { sitemap: self } }];
const locs = [...xml.matchAll(/<loc>([^<]+)<\/loc>/g)].map(m => m[1].replace(/^http:\/\//, 'https://'));
return locs.map(sitemap => ({ json: { sitemap } }));
"""

LIST_URLS = r"""
// Every <loc> from the child sitemaps, tagged with its section, de-duplicated, capped by config.max_pages
const cfg = $('Config').first().json;
const out = []; const seen = new Set();
$input.all().forEach((item, idx) => {
  const xml = item.json.data || '';
  for (const m of xml.matchAll(/<url>\s*<loc>([^<]+)<\/loc>(?:\s*<lastmod>([^<]+)<\/lastmod>)?/g)) {
    const url = m[1].replace(/^http:\/\//, 'https://');
    const path = url.replace(/^https?:\/\/[^/]+/, '').replace(/^\/|\/$/g, '');
    const section = path.startsWith('resources/') ? 'resources' : ['privacy', 'terms', 'accessibility', 'help'].includes(path) ? 'legal' : 'page';
    if (seen.has(url)) continue;
    seen.add(url);
    out.push({ json: { url, section, lastmod: m[2] || null } });
  }
});
return out.slice(0, cfg.max_pages || 800);
"""

ANALYSE_CRAWL = r"""
// Parse each fetched page and roll the results up into the dashboard's crawl fields.
const pages = $('List page URLs').all().map(i => i.json);
const responses = $input.all().map(i => i.json);
const pick = (re, s) => { const m = s.match(re); return m ? m[1].trim() : ''; };
const rows = responses.map((r, i) => {
  const p = pages[i] || {};
  const html = typeof r.body === 'string' ? r.body : (typeof r.data === 'string' ? r.data : '');
  const status = r.statusCode || (html ? 200 : 0);
  const title = pick(/<title[^>]*>([^<]*)<\/title>/i, html);
  const meta = pick(/<meta\s+name=["']description["']\s+content=["']([^"']*)["']/i, html);
  const h1 = (html.match(/<h1[\s>]/gi) || []).length;
  const types = [...html.matchAll(/"@type"\s*:\s*"([A-Za-z]+)"/g)].map(m => m[1]);
  const text = html.replace(/<script[\s\S]*?<\/script>|<style[\s\S]*?<\/style>/gi, ' ').replace(/<[^>]+>/g, ' ');
  const words = (text.match(/[A-Za-z0-9’']+/g) || []).length;
  const imgs = (html.match(/<img\b/gi) || []).length;
  const imgsNoAlt = (html.match(/<img\b(?![^>]*\balt=["'][^"']+["'])[^>]*>/gi) || []).length;
  const faq = types.includes('FAQPage') || /<h[23][^>]*>[^<]*(frequently asked|FAQ)/i.test(html);
  const author = pick(/<meta\s+name=["']author["']\s+content=["']([^"']*)["']/i, html);
  const qheads = (html.match(/<h[23][^>]*>[^<]*\?\s*<\/h[23]>/gi) || []).length;
  return { url: p.url, section: p.section, status, title, title_len: title.length, meta_desc_len: meta.length,
           h1, types: [...new Set(types)], words, imgs, imgsNoAlt, faq, author, qheads };
});
const ok = rows.filter(r => r.status === 200 && r.title);
const label = { page: 'Product & company pages', resources: 'Resources (articles)' };
const sections = ['page', 'resources'].map(s => {
  const L = ok.filter(r => r.section === s); const n = L.length || 1;
  return { section: s, label: label[s], pages: L.length,
    missing_meta: L.filter(r => !r.meta_desc_len).length, long_title: L.filter(r => r.title_len > 60).length,
    missing_h1: L.filter(r => !r.h1).length, multi_h1: L.filter(r => r.h1 > 1).length,
    thin: L.filter(r => r.words < 300).length, faq: L.filter(r => r.faq).length,
    question_headings: L.filter(r => r.qheads).length, no_brand_title: L.filter(r => !/Potentially/.test(r.title)).length,
    imgs: L.reduce((a, r) => a + r.imgs, 0), imgs_noalt: L.reduce((a, r) => a + r.imgsNoAlt, 0),
    avg_words: Math.round(L.reduce((a, r) => a + r.words, 0) / n), avg_ms: 0 };
});
const WANTED = ['Organization', 'SoftwareApplication', 'FAQPage', 'Review', 'Article', 'Person', 'Event', 'VideoObject', 'HowTo', 'BreadcrumbList'];
const schema = WANTED.map(t => ({ type: t, pages: ok.filter(r => r.types.includes(t)).length }));
// 403s are rate limiting of the crawler, not real errors (the same URLs return 200 to Googlebot)
const errors = rows.filter(r => r.status >= 500 || r.status === 404 || r.status === 0).map(r => ({ url: r.url, issue: `Returns HTTP ${r.status || 'timeout'}`, section: r.section }));
return [{ json: { crawl: { urls_crawled: rows.length, html_pages: ok.length, sections, schema, errors,
  missing_meta_total: sections.reduce((a, s) => a + s.missing_meta, 0),
  multi_h1: sections.reduce((a, s) => a + s.multi_h1, 0), missing_h1: sections.reduce((a, s) => a + s.missing_h1, 0),
  pages_total_checked: sections.reduce((a, s) => a + s.pages, 0) } } }];
"""

KEY_PAGES = r"""
return $('Config').first().json.key_pages.map(p => ({ json: p }));
"""

SUMMARISE_LH = r"""
// PageSpeed Insights responses → the dashboard's lighthouse[] rows. Failed calls are skipped (previous values are kept).
const pages = $('Key pages').all().map(i => i.json);
const rows = [];
$input.all().forEach((item, i) => {
  const lr = item.json.lighthouseResult;
  if (!lr || !lr.categories) return;
  const c = lr.categories, a = lr.audits || {};
  const s = k => c[k] && c[k].score != null ? Math.round(c[k].score * 100) : null;
  const nv = k => (a[k] && a[k].numericValue) || 0;
  // Lighthouse 13 reports most speed wins as "insights" with metricSavings rather than overallSavingsMs
  const opportunities = ((c.performance && c.performance.auditRefs) || [])
    .map(ref => [ref.id, a[ref.id] || {}])
    .filter(([, au]) => au.score != null && au.score < 0.9)
    .map(([id, au]) => { const ms = au.metricSavings || {}; return { id, title: au.title,
      savings_ms: Math.round(Math.max(ms.LCP || 0, ms.FCP || 0, (au.details && au.details.overallSavingsMs) || 0)) }; })
    .filter(o => o.savings_ms >= 300)
    .sort((x, y) => y.savings_ms - x.savings_ms).slice(0, 6);
  const failing_audits = [];
  for (const cat of ['accessibility', 'best-practices', 'seo']) {
    for (const ref of (c[cat] && c[cat].auditRefs) || []) {
      const au = a[ref.id];
      if (ref.weight > 0 && au && au.score !== null && au.score < 1) failing_audits.push({ category: cat, id: ref.id, title: au.title });
    }
  }
  rows.push({ label: pages[i].label, url: pages[i].url, fetched: lr.fetchTime,
    performance: s('performance'), accessibility: s('accessibility'), best_practices: s('best-practices'), seo: s('seo'),
    lcp_s: +(nv('largest-contentful-paint') / 1000).toFixed(1), fcp_s: +(nv('first-contentful-paint') / 1000).toFixed(1),
    tbt_ms: Math.round(nv('total-blocking-time')), cls: +nv('cumulative-layout-shift').toFixed(3),
    si_s: +(nv('speed-index') / 1000).toFixed(1), weight_kb: Math.round(nv('total-byte-weight') / 1024),
    requests: ((a['network-requests'] || {}).details || {}).items ? a['network-requests'].details.items.length : 0,
    opportunities, failing_audits });
});
return [{ json: { lighthouse: rows } }];
"""

PARSE_SEMRUSH = r"""
// Semrush domain_organic export (semicolon CSV) → keyword volume + position lookup
const csv = $input.first().json.data || '';
const lines = csv.trim().split(/\r?\n/);
const head = (lines.shift() || '').split(';');
const rows = lines.map(l => Object.fromEntries(l.split(';').map((v, i) => [head[i], v])));
return [{ json: { semrush: { rows: rows.map(r => ({ term: r.Keyword, position: +r.Position, volume: +r['Search Volume'], url: r.Url })) } } }];
"""

PARSE_GA4 = r"""
// GA4 runReport → sessions by channel, AI-referral sessions and key events
const r = $input.first().json;
const rows = (r.rows || []).map(x => ({ source: x.dimensionValues[0].value, sessions: +x.metricValues[0].value, keyEvents: +x.metricValues[1].value }));
const AI = /chatgpt|openai|perplexity|gemini|copilot|claude/i;
const sum = (L, k) => L.reduce((a, x) => a + x[k], 0);
return [{ json: { ga4: { sessions: sum(rows, 'sessions'), ai_referral_sessions: sum(rows.filter(x => AI.test(x.source)), 'sessions'),
  key_events: sum(rows, 'keyEvents'), top_sources: rows.sort((a, b) => b.sessions - a.sessions).slice(0, 10) } } }];
"""

BUILD_REPORT = r"""
// Merge this week's measurements into the currently published report.json.
// Editorial layers (GEO prompt tests, competitors, keywords) are kept; measured layers are replaced.
const cur = $('Get current report').first().json;
const report = JSON.parse(JSON.stringify(cur));
const today = new Date().toISOString().slice(0, 10);
const safe = (name, key) => { try { const j = $(name).first().json; return j && j[key] ? j[key] : null; } catch (e) { return null; } };

const crawl = safe('Analyse crawl', 'crawl');
const lh = safe('Summarise Lighthouse', 'lighthouse');
const semrush = safe('Parse Semrush', 'semrush');
const ga4 = safe('Parse GA4', 'ga4');
const changes = [];

if (crawl && crawl.urls_crawled) {
  const prevErr = report.kpis.server_errors;
  report.sections = crawl.sections;
  report.schema = crawl.schema;
  Object.assign(report.kpis, { urls_crawled: crawl.urls_crawled, html_pages: crawl.html_pages, server_errors: crawl.errors.length,
    missing_meta_total: crawl.missing_meta_total, pages_total_checked: crawl.pages_total_checked,
    multi_h1: crawl.multi_h1, missing_h1: crawl.missing_h1 });
  report.meta.sources.crawl.note = `n8n weekly crawl, ${today}`;
  if (crawl.errors.length !== prevErr) changes.push(`Server errors: ${prevErr} → ${crawl.errors.length}`);
}
if (lh && lh.length) {
  const byUrl = Object.fromEntries(lh.map(r => [r.url, r]));
  report.lighthouse = report.lighthouse.map(r => byUrl[r.url] || r);
  const ok = report.lighthouse.filter(r => r.performance != null);
  const avg = k => Math.round(ok.reduce((a, r) => a + r[k], 0) / ok.length);
  const median = L => { const v = [...L].sort((x, y) => x - y), m = Math.floor(v.length / 2); return v.length % 2 ? v[m] : (v[m - 1] + v[m]) / 2; };
  const prevPerf = report.kpis.avg_mobile_performance;
  Object.assign(report.kpis, { avg_mobile_performance: avg('performance'), avg_accessibility: avg('accessibility'),
    avg_best_practices: avg('best_practices'), avg_seo: avg('seo'),
    worst_lcp_s: Math.max(...ok.map(r => r.lcp_s)), median_lcp_s: +median(ok.map(r => r.lcp_s)).toFixed(1),
    median_weight_mb: +(median(ok.map(r => r.weight_kb)) / 1024).toFixed(1), max_weight_mb: +(Math.max(...ok.map(r => r.weight_kb)) / 1024).toFixed(1) });
  report.meta.sources.lighthouse.note = `PageSpeed Insights via n8n, ${today}`;
  if (report.kpis.avg_mobile_performance !== prevPerf) changes.push(`Mobile performance: ${prevPerf} → ${report.kpis.avg_mobile_performance}`);
}
if (semrush && semrush.rows) {
  const look = Object.fromEntries(semrush.rows.map(r => [r.term.toLowerCase(), r]));
  report.keywords.forEach(c => c.terms.forEach(t => { const m = look[t.term.toLowerCase()]; if (m) { t.volume = m.volume; t.position = m.position; } }));
  report.semrush.status = 'live'; report.semrush.data = { tracked_keywords: semrush.rows.length };
  report.meta.sources.semrush.status = 'live'; report.meta.sources.semrush.note = `Semrush via n8n, ${today}`;
}
if (ga4) {
  report.ga4 = { ...report.ga4, status: 'live', data: ga4 };
  report.meta.sources.ga4.status = 'live'; report.meta.sources.ga4.note = `GA4 Data API via n8n, ${today}`;
}
report.meta.snapshot_date = today;
const content = JSON.stringify(report, null, 1);
return [{ json: { content, changes, summary: changes.length ? changes.join('\n') : 'No headline changes this week.' } }];
"""

# ---------------- Node helpers ----------------
nodes, connections = [], {}


def node(name, type_, version, params, pos, **extra):
    n = {"id": str(uuid.uuid5(uuid.NAMESPACE_URL, "potentially-si/" + name)), "parameters": params, "name": name, "type": type_, "typeVersion": version, "position": pos}
    n.update(extra)
    nodes.append(n)
    return name


def link(a, b, out_index=0):
    connections.setdefault(a, {"main": []})
    while len(connections[a]["main"]) <= out_index:
        connections[a]["main"].append([])
    connections[a]["main"][out_index].append({"node": b, "type": "main", "index": 0})


def code(name, js, pos, **extra):
    return node(name, "n8n-nodes-base.code", 2, {"jsCode": js.strip()}, pos, **extra)


def http(name, url, pos, extra_params=None, **extra):
    p = {"url": url, "options": {"response": {"response": {"responseFormat": "text"}}, "timeout": 30000}}
    if extra_params:
        p.update(extra_params)
    return node(name, "n8n-nodes-base.httpRequest", 4.2, p, pos, **extra)


y0, y1 = 300, 300
node("Weekly schedule (Mon 06:00)", "n8n-nodes-base.scheduleTrigger", 1.2,
     {"rule": {"interval": [{"field": "weeks", "weeksInterval": 1, "triggerAtDay": [1], "triggerAtHour": 6, "triggerAtMinute": 0}]}}, [0, 200])
node("Run manually", "n8n-nodes-base.manualTrigger", 1, {}, [0, 420])
node("Config", "n8n-nodes-base.set", 3.4, {"mode": "raw", "jsonOutput": json.dumps(CONFIG, indent=2), "options": {}}, [240, 300])
link("Weekly schedule (Mon 06:00)", "Config"); link("Run manually", "Config")

# 1 — Crawl
http("Get sitemap index", "={{ 'https://' + $json.domain + '/sitemap.xml' }}", [480, 300])
code("Extract sitemap URLs", EXTRACT_SITEMAPS, [720, 300])
http("Get child sitemaps", "={{ $json.sitemap }}", [960, 300])
code("List page URLs", LIST_URLS, [1200, 300])
http("Fetch page HTML", "={{ $json.url }}", [1440, 300], {
    "options": {"response": {"response": {"fullResponse": True, "neverError": True, "responseFormat": "text"}},
                "timeout": 30000, "batching": {"batch": {"batchSize": 5, "batchInterval": 1000}}}},
    onError="continueRegularOutput")
code("Analyse crawl", ANALYSE_CRAWL, [1680, 300])
for a, b in [("Config", "Get sitemap index"), ("Get sitemap index", "Extract sitemap URLs"), ("Extract sitemap URLs", "Get child sitemaps"),
             ("Get child sitemaps", "List page URLs"), ("List page URLs", "Fetch page HTML"), ("Fetch page HTML", "Analyse crawl")]:
    link(a, b)

# 2 — Lighthouse via PageSpeed Insights
code("Key pages", KEY_PAGES, [1920, 300])
node("PageSpeed Insights (mobile)", "n8n-nodes-base.httpRequest", 4.2, {
    "url": "https://www.googleapis.com/pagespeedonline/v5/runPagespeed",
    "authentication": "genericCredentialType", "genericAuthType": "httpQueryAuth",
    "sendQuery": True,
    "queryParameters": {"parameters": [
        {"name": "url", "value": "={{ $json.url }}"}, {"name": "strategy", "value": "mobile"},
        {"name": "category", "value": "performance"}, {"name": "category", "value": "accessibility"},
        {"name": "category", "value": "best-practices"}, {"name": "category", "value": "seo"}]},
    "options": {"timeout": 120000, "batching": {"batch": {"batchSize": 1, "batchInterval": 2000}}}},
    [2160, 300], onError="continueRegularOutput", retryOnFail=True, maxTries=2,
    notes="Credential: Query Auth → name `key`, value = Google PageSpeed Insights API key")
code("Summarise Lighthouse", SUMMARISE_LH, [2400, 300])
link("Analyse crawl", "Key pages"); link("Key pages", "PageSpeed Insights (mobile)"); link("PageSpeed Insights (mobile)", "Summarise Lighthouse")

# 3 — Semrush (disabled until an API key is added)
node("Semrush organic keywords", "n8n-nodes-base.httpRequest", 4.2, {
    "url": "https://api.semrush.com/",
    "authentication": "genericCredentialType", "genericAuthType": "httpQueryAuth",
    "sendQuery": True,
    "queryParameters": {"parameters": [
        {"name": "type", "value": "domain_organic"}, {"name": "domain", "value": "={{ $('Config').first().json.domain }}"},
        {"name": "database", "value": "={{ $('Config').first().json.semrush_database }}"}, {"name": "display_limit", "value": "500"},
        {"name": "export_columns", "value": "Ph,Po,Nq,Ur"}]},
    "options": {"response": {"response": {"responseFormat": "text"}}}},
    [2640, 300], disabled=True, onError="continueRegularOutput",
    notes="Enable after adding a Query Auth credential: name `key`, value = Semrush API key")
code("Parse Semrush", PARSE_SEMRUSH, [2880, 300], disabled=True)
link("Summarise Lighthouse", "Semrush organic keywords"); link("Semrush organic keywords", "Parse Semrush")

# 4 — GA4 (disabled until Google OAuth is connected)
node("GA4 runReport", "n8n-nodes-base.httpRequest", 4.2, {
    "method": "POST",
    "url": "=https://analyticsdata.googleapis.com/v1beta/properties/{{ $('Config').first().json.ga4_property_id }}:runReport",
    "authentication": "predefinedCredentialType", "nodeCredentialType": "googleAnalyticsOAuth2",
    "sendBody": True, "specifyBody": "json",
    "jsonBody": json.dumps({"dateRanges": [{"startDate": "28daysAgo", "endDate": "yesterday"}],
                            "dimensions": [{"name": "sessionSource"}],
                            "metrics": [{"name": "sessions"}, {"name": "keyEvents"}], "limit": 250}, indent=2),
    "options": {}},
    [3120, 300], disabled=True, onError="continueRegularOutput",
    notes="Enable after connecting a Google Analytics OAuth2 credential and setting ga4_property_id in Config")
code("Parse GA4", PARSE_GA4, [3360, 300], disabled=True)
link("Parse Semrush", "GA4 runReport"); link("GA4 runReport", "Parse GA4")

# 5 — Merge into the published report and commit
node("Get current report", "n8n-nodes-base.httpRequest", 4.2, {
    "url": "={{ $('Config').first().json.dashboard_url }}/data/report.json", "options": {}}, [3600, 300])
code("Build report.json", BUILD_REPORT, [3840, 300])
node("Commit to GitHub", "n8n-nodes-base.github", 1.1, {
    "resource": "file", "operation": "edit",
    "owner": {"__rl": True, "value": CONFIG["github_owner"], "mode": "name"},
    "repository": {"__rl": True, "value": CONFIG["github_repo"], "mode": "name"},
    "filePath": CONFIG["report_path"],
    "fileContent": "={{ $json.content }}",
    "commitMessage": "=chore(data): weekly report refresh {{ $now.toFormat('yyyy-LL-dd') }}"},
    [4080, 300], notes="Credential: GitHub API (fine-grained token, Contents: write on this repo). Vercel redeploys on push.")
node("Email summary", "n8n-nodes-base.gmail", 2.1, {
    "sendTo": "={{ $('Config').first().json.notify_email }}",
    "subject": "=Potentially Search Intelligence — weekly refresh {{ $now.toFormat('d LLL yyyy') }}",
    "emailType": "text",
    "message": "={{ $('Build report.json').first().json.summary }}\n\nDashboard: {{ $('Config').first().json.dashboard_url }}",
    "options": {}}, [4320, 300], disabled=True, notes="Enable after connecting Gmail OAuth2")
link("Parse GA4", "Get current report"); link("Get current report", "Build report.json")
link("Build report.json", "Commit to GitHub"); link("Commit to GitHub", "Email summary")

# Sticky notes
def sticky(content, pos, w, h, color):
    nodes.append({"id": str(uuid.uuid5(uuid.NAMESPACE_URL, "potentially-si/note/" + str(len(nodes)))), "parameters": {"content": content, "width": w, "height": h, "color": color},
                  "name": f"Note {len(nodes)}", "type": "n8n-nodes-base.stickyNote", "typeVersion": 1, "position": pos})

sticky("## Potentially Search Intelligence: weekly backend\nRebuilds `data/report.json` for the dashboard every Monday 06:00, commits it to GitHub, and Vercel redeploys.\n\n**Live now:** crawl + Lighthouse.\n**Placeholders:** Semrush and GA4 nodes are disabled until credentials are added.",
       [-40, -60], 440, 220, 4)
sticky("### 1 · Site crawl\nsitemap.xml → every URL (5 req/s) → titles, meta descriptions, H1s, schema, word count, alt text", [440, 160], 1400, 300, 7)
sticky("### 2 · Lighthouse\nPageSpeed Insights API, mobile, 12 key pages. Needs a Google API key (Query Auth `key`)", [1880, 160], 680, 300, 5)
sticky("### 3 · Semrush (placeholder)\nOrganic keywords, volumes and positions. Enable + add API key", [2600, 160], 440, 300, 3)
sticky("### 4 · GA4 (placeholder)\nSessions, AI-referral sources, key events. Enable + connect OAuth", [3080, 160], 440, 300, 3)
sticky("### 5 · Publish\nMerge into the live report → commit to GitHub → Vercel redeploys → email summary", [3560, 160], 920, 300, 6)

workflow = {"name": "Potentially Search Intelligence — weekly report", "nodes": nodes, "connections": connections,
            "settings": {"executionOrder": "v1", "timezone": "Europe/London", "saveManualExecutions": True}}
out = os.path.join(HERE, "potentially-search-intelligence.workflow.json")
json.dump(workflow, open(out, "w"), indent=2)
print(out, len(nodes), "nodes")
