# Potentially Search Intelligence

A concept dashboard showing how **potential.ly** (Potentially, the skills, portfolio and career readiness platform for higher education) is found, understood and cited across Google and AI answer engines.

**n8n workflow:** `n8n/potentially-search-intelligence.workflow.json`

Prepared by **Anas Tali**, October 2026. This is not an official Potentially product. All data comes from public sources, and Potentially branding is used for presentation only.

## What's inside

| Tab | What it shows | Data status |
|---|---|---|
| Overview | Headline KPIs, priority signals, mobile performance by key page | Live snapshot |
| GEO & AI answers | 12 university-buyer prompts tested in an AI answer engine: who gets cited and named, entity confusion, readiness checks, content gaps | Live snapshot + Semrush placeholder |
| Website health | Lighthouse (mobile) for 12 key pages, a full sitemap crawl (46 URLs + 12 linked archive pages), schema coverage, content hygiene | Live snapshot |
| Keywords & content | UK Google Autocomplete demand mapped to Potentially pages, resource-hub cadence and quality | Live snapshot + Semrush placeholder |
| Competitors | Lighthouse, Organization schema, sameAs, llms.txt and AI citations for PebblePad, Handshake, Symplicity, Abintegro, Prentus and Anthology | Live snapshot |
| Recommendations / Roadmap | Prioritised actions and a 90-day plan | Analyst content |
| Data pipeline | The n8n workflow that will refresh everything weekly | Design |

**GA4 and Semrush are placeholders.** They're shown as `—` and fill in once the n8n workflow is connected (see [`n8n/README.md`](n8n/README.md)).

## Headline findings (21 Oct 2026)

- potential.ly is cited in **0 of 12** buyer prompts and Potentially is named once (as the company behind Jisc's discovery tool).
- Both branded prompts failed: engines read “Potentially” as an adverb, and couldn't confirm that “Potential.ly” and “Potentially” are one company.
- The site itself is excellent: 98/100 mobile performance, 99 accessibility, Organization schema on every page and a hand-written llms.txt.
- The resource hub's newest article is from **February 2023**, case studies share one URL, and there are no G2, Capterra or AlternativeTo profiles.

## How it works

A static site (HTML, CSS, vanilla JS and Chart.js) that reads a single file, `data/report.json`. That file is the contract between the dashboard and the backend: n8n regenerates it, commits it to this repo, and Vercel redeploys.

```
index.html          dashboard shell
css/styles.css      Potentially brand tokens (ink #110F0D, warm greys, lime #C6FB50, teal #0F3A4D; Hanken Grotesk stands in for Season Sans)
js/main.js          renders report.json
js/content.js       analyst recommendations, roadmap, pipeline copy
data/report.json    measured data (n8n output contract)
scripts/            the scripts that produced this snapshot
n8n/                backend plan
```

## Run locally

```bash
python3 -m http.server 3000
```

Then open http://localhost:3000.

## Reproduce the snapshot

```bash
mkdir -p scripts/out/data
python3 scripts/crawl.py scripts/out/data/crawl.json
python3 scripts/suggest.py scripts/out/data/suggest.json
scripts/run_lh.sh scripts/out/lh https://www.potential.ly/ https://www.potential.ly/pathways
scripts/run_lh.sh scripts/out/lh_comp https://pebblepad.com/
python3 scripts/build_report.py scripts/out data/report.json
```

The AI prompt results live in `scripts/geo_prompts.json` and are recorded by hand.
