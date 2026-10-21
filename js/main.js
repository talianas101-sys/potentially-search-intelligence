/* Potentially Search Intelligence — renders data/report.json (the n8n output contract) into the dashboard. */
(function () {
  "use strict";

  const C = window.SI_CONTENT;
  const COLORS = { series: "#0f3a4d", other: "#c9c4bf", brand: "#0f3a4d", accent: "#9b6bd6", grid: "#f0eeec", axis: "#6e6964", ink: "#110f0d" };
  const BRAND = "Potentially", DOMAIN = "potential.ly";
  const charts = {};
  let R = null;

  const $ = (s, el = document) => el.querySelector(s);
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const short = (u) => esc(String(u || "").replace(/^https?:\/\/(www\.)?potential\.ly/, "") || "/");
  const fmtDate = (iso) => new Date(iso + "T12:00:00").toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" });

  function pill(score) {
    if (score === null || score === undefined) return '<span class="pill na">–</span>';
    const cls = score >= 90 ? "good" : score >= 50 ? "ok" : "bad";
    return `<span class="pill ${cls}">${score}</span>`;
  }
  const lcpPill = (s) => `<span class="pill ${s <= 2.5 ? "good" : s <= 4 ? "ok" : "bad"}">${s}s</span>`;
  const yesNo = (v, yes = "Yes", no = "No") =>
    v ? `<span class="tag yes"><span class="ico" aria-hidden="true">✓</span>${yes}</span>` : `<span class="tag no"><span class="ico" aria-hidden="true">✕</span>${no}</span>`;

  function kpi({ label, value, unit = "", sub = "", tone = "" }) {
    return `<div class="kpi ${tone}"><div class="label">${esc(label)}</div><div class="value">${value}${unit ? `<small>${unit}</small>` : ""}</div><div class="sub">${sub}</div></div>`;
  }
  const pendingKpi = (label) => kpi({ label, value: "—", sub: "Populates when n8n connects", tone: "pending" });

  function table(el, head, rows) {
    el.innerHTML = `<thead><tr>${head.map((h) => `<th class="${h.num ? "num" : ""}" scope="col">${h.t}</th>`).join("")}</tr></thead><tbody>${rows.join("")}</tbody>`;
  }

  /* ---------- Chart helpers ---------- */
  Chart.defaults.font.family = '"Hanken Grotesk", "Helvetica Neue", Arial, sans-serif';
  Chart.defaults.font.size = 12;
  Chart.defaults.color = COLORS.axis;

  function barChart(id, labels, data, opts = {}) {
    const el = document.getElementById(id);
    if (!el) return;
    charts[id]?.destroy();
    charts[id] = new Chart(el, {
      type: "bar",
      data: {
        labels,
        datasets: opts.datasets || [{
          label: opts.label || "",
          data,
          backgroundColor: opts.colors || COLORS.series,
          borderRadius: 4, borderSkipped: "start", maxBarThickness: 22, categoryPercentage: 0.8, barPercentage: 0.85
        }]
      },
      options: {
        indexAxis: opts.horizontal ? "y" : "x",
        responsive: true, maintainAspectRatio: false,
        animation: { duration: 400 },
        plugins: {
          legend: { display: !!opts.datasets, position: "top", align: "start", labels: { boxWidth: 10, boxHeight: 10, useBorderRadius: true, borderRadius: 2, color: COLORS.ink } },
          tooltip: { backgroundColor: "#110f0d", padding: 10, cornerRadius: 8, displayColors: !!opts.datasets, callbacks: opts.tooltip || {} }
        },
        scales: {
          [opts.horizontal ? "x" : "y"]: { beginAtZero: true, max: opts.max, grid: { color: COLORS.grid }, border: { display: false }, ticks: { stepSize: opts.step } },
          [opts.horizontal ? "y" : "x"]: { grid: { display: false }, border: { color: "#d5dbe4" }, ticks: { color: COLORS.ink, autoSkip: false } }
        }
      }
    });
  }

  /* ---------- Tabs ---------- */
  const TABS = ["overview", "geo", "website", "keywords", "competitors", "recommendations", "roadmap", "pipeline"];
  let current = null;
  function show(tab) {
    if (!TABS.includes(tab)) tab = "overview";
    if (current && current !== tab) window.scrollTo({ top: 0 });
    current = tab;
    document.querySelectorAll("[data-panel]").forEach((p) => (p.hidden = p.dataset.panel !== tab));
    document.querySelectorAll('.tabs [role="tab"]').forEach((b) => b.setAttribute("aria-selected", String(b.dataset.tab === tab)));
    if (location.hash.slice(1) !== tab) history.replaceState(null, "", "#" + tab);
    Object.values(charts).forEach((c) => c.resize());
    $(`.tabs [data-tab="${tab}"]`)?.scrollIntoView({ block: "nearest", inline: "nearest" });
  }
  document.addEventListener("click", (e) => {
    const t = e.target.closest("[data-tab]");
    if (!t) return;
    e.preventDefault();
    show(t.dataset.tab);
  });
  window.addEventListener("hashchange", () => show(location.hash.slice(1)));

  /* ---------- Overview ---------- */
  function renderOverview() {
    const k = R.kpis;
    $("#ov-snapshot").textContent = `Snapshot updated ${fmtDate(R.meta.snapshot_date)}`;
    $("#snapshot-pill").textContent = `Snapshot · ${fmtDate(R.meta.snapshot_date)}`;
    const mon = new Date(k.latest_resource + "T12:00:00").toLocaleDateString("en-GB", { month: "short", year: "numeric" });
    $("#ov-kpis").innerHTML = [
      kpi({ label: "AI answer citations", value: k.ai_citations, unit: `/${k.ai_prompts}`, sub: `Buyer prompts citing ${DOMAIN} · named in ${k.brand_mentions}`, tone: "alert" }),
      kpi({ label: "Branded prompts resolved", value: k.branded_prompts - k.entity_confused, unit: `/${k.branded_prompts}`, sub: "“Potentially” read as an ordinary word", tone: "alert" }),
      kpi({ label: "GEO readiness", value: k.geo_score, unit: "/100", sub: "Internal benchmark", tone: "warn" }),
      kpi({ label: "Newest resource article", value: mon, sub: `${k.resources} articles, all 2021–2023`, tone: "alert" }),
      kpi({ label: "Mobile performance", value: k.avg_mobile_performance, unit: "/100", sub: "Average across 12 key pages", tone: "good" }),
      kpi({ label: "Accessibility", value: k.avg_accessibility, unit: "/100", sub: "Lighthouse average", tone: "good" }),
      kpi({ label: "Median mobile LCP", value: k.median_lcp_s, unit: "s", sub: "Target ≤ 2.5s · worst " + k.worst_lcp_s + "s", tone: "good" }),
      kpi({ label: "URLs crawled", value: k.urls_crawled, sub: `${k.broken_links} broken links · ${k.server_errors} errors` })
    ].join("");

    const sig = [
      ["bad", "!", `<b>Invisible in AI answers.</b> ${k.ai_citations} of ${k.ai_prompts} buyer prompts cited ${DOMAIN}, and Potentially was named once, as the company behind Jisc's discovery tool.`],
      ["bad", "?", `<b>The name works against the brand.</b> Engines read “Potentially” as an adverb, autocomplete offers its meaning and synonyms, and “potential.ly” returns song lyrics. The engine couldn't confirm that the two names are one company.`],
      ["bad", "◷", `<b>The resource hub stopped in ${mon}.</b> All ${k.resources} articles date from 2021–2023, many from the platform's corporate-learning era, so nothing current is there to cite.`],
      ["ok", "◎", `<b>The proof is hidden.</b> Six institutions share one case-study URL, and client programmes run under their own names (Personal Best, Graduate+, Jisc's Discovery Tool), so the vendor gets no credit.`],
      ["info", "↗", `<b>No vendor owns these answers yet.</b> No vendor is named in more than 2 of the 12 answers. The ePortfolio answer relies on 2006–09 papers, and the engine said it found no researcher-development platform.`],
      ["good", "✓", `<b>Technically excellent.</b> ${k.avg_mobile_performance}/100 mobile performance, ${k.avg_accessibility}/100 accessibility, Organization schema on every page and a hand-written llms.txt. The site isn't the problem.`]
    ];
    $("#ov-signals").innerHTML = sig.map(([c, i, t]) => `<li><span class="sig-ico ${c}" aria-hidden="true">${i}</span><span>${t}</span></li>`).join("");

    const lh = R.lighthouse.filter((l) => l.performance != null).sort((a, b) => a.performance - b.performance);
    barChart("ov-perf-chart", lh.map((l) => l.label), lh.map((l) => l.performance), {
      horizontal: true, max: 100, step: 25, label: "Performance",
      tooltip: { label: (c) => { const l = lh[c.dataIndex]; return [` Performance ${l.performance}/100`, ` LCP ${l.lcp_s}s · TBT ${l.tbt_ms}ms`]; } }
    });

    $("#ov-ga4").innerHTML = R.ga4.metrics.slice(0, 4).map(pendingKpi).join("");
  }

  /* ---------- GEO ---------- */
  function renderGeo() {
    const k = R.kpis, g = R.geo;
    const named = {};
    g.prompts.forEach((p) => (p.rivals_named || []).forEach((r) => { const key = r.split(/ (?=ePortfolio|Portfolios|Outcomes|iRubric|CareerHub|\()/)[0]; named[key] = (named[key] || 0) + 1; }));
    const topRival = Math.max(...Object.values(named));
    $("#geo-kpis").innerHTML = [
      kpi({ label: `${DOMAIN} cited`, value: k.ai_citations, unit: `/${k.ai_prompts}`, sub: "Prompts citing a Potentially page", tone: "alert" }),
      kpi({ label: "Potentially named", value: k.brand_mentions, unit: `/${k.ai_prompts}`, sub: "Only on the Jisc proof-point prompt", tone: "alert" }),
      kpi({ label: "Branded prompts resolved", value: k.branded_prompts - k.entity_confused, unit: `/${k.branded_prompts}`, sub: "Entity confusion on both", tone: "alert" }),
      kpi({ label: "Most-named rival", value: topRival, unit: `/${k.ai_prompts}`, sub: Object.entries(named).filter(([, n]) => n === topRival).map(([r]) => r).join(", "), tone: "warn" })
    ].join("");

    table($("#geo-prompts"), [{ t: "Buyer prompt" }, { t: "Intent" }, { t: "Potentially cited", num: 1 }, { t: "Cited sources" }, { t: "Insight" }],
      g.prompts.map((p) => `<tr>
        <td><b>${esc(p.prompt)}</b></td>
        <td class="muted">${esc(p.intent)}</td>
        <td class="num">${p.brand_cited ? yesNo(true) : p.brand_mentioned ? '<span class="tag part">Named only</span>' : p.entity_confused ? '<span class="tag no">Confused</span>' : yesNo(false)}</td>
        <td><div class="domains">${[...p.cited_domains].sort((x, y) => (y === DOMAIN) - (x === DOMAIN)).slice(0, 4).map((d) => `<span${d === DOMAIN ? ' class="brand"' : ""}>${esc(d)}</span>`).join("")}${p.cited_domains.length > 4 ? `<span>+${p.cited_domains.length - 4}</span>` : ""}</div></td>
        <td class="muted">${esc(p.insight)}</td></tr>`));
    $("#geo-engine-note").textContent = g.engine_note;

    // keep the 11 most-named rivals and always show Potentially, first within its tie group
    const top = Object.entries(named).sort((a, b) => b[1] - a[1]).slice(0, 11).concat([[BRAND, k.brand_mentions]])
      .sort((a, b) => b[1] - a[1] || (b[0] === BRAND) - (a[0] === BRAND));
    barChart("geo-cited-chart", top.map(([d]) => d), top.map(([, n]) => n), {
      horizontal: true, step: 1, max: 4, label: "Answers naming",
      colors: top.map(([d]) => (d === BRAND ? COLORS.brand : COLORS.other)),
      tooltip: { label: (c) => ` Named in ${c.raw} of ${g.prompts.length} answers` }
    });

    $("#geo-score").textContent = g.score;
    $("#geo-parts").innerHTML = Object.entries(g.score_parts).map(([n, v]) =>
      `<div class="bar-row"><span>${esc(n)}</span><div class="track" role="img" aria-label="${esc(n)} ${v} of 100"><div class="fill" style="width:${v}%"></div></div><span class="val">${v}</span></div>`).join("");

    $("#geo-checks").innerHTML = g.checks.map((c) =>
      `<li><span class="status ${c.status}">${c.status}</span><div><b>${esc(c.check)}</b><span class="detail">${esc(c.detail)}</span></div></li>`).join("");
    $("#geo-semrush").innerHTML = ["Brand presence", "Citation rate", "Share of voice", "Brand sentiment"].map(pendingKpi).join("");
    $("#geo-clusters").innerHTML = C.clusters.map((c) =>
      `<div class="cluster"><div class="impact">${esc(c.impact)}</div><h3>${esc(c.title)}</h3><p>${esc(c.body)}</p><div class="prompt">${esc(c.prompt)}</div></div>`).join("");
  }

  /* ---------- Website ---------- */
  function renderWebsite() {
    const k = R.kpis, s = R.site;
    $("#web-kpis").innerHTML = [
      kpi({ label: "Performance", value: k.avg_mobile_performance, unit: "/100", sub: "Mobile average · 12 pages", tone: k.avg_mobile_performance < 90 ? "warn" : "" }),
      kpi({ label: "Accessibility", value: k.avg_accessibility, unit: "/100", sub: "Mobile average", tone: k.avg_accessibility < 90 ? "warn" : "" }),
      kpi({ label: "Best practices", value: k.avg_best_practices, unit: "/100", sub: "Mobile average" }),
      kpi({ label: "SEO", value: k.avg_seo, unit: "/100", sub: "Lighthouse SEO audit", tone: k.avg_seo < 90 ? "warn" : "" })
    ].join("");

    table($("#web-lh"), [{ t: "Page" }, { t: "Perf.", num: 1 }, { t: "Access.", num: 1 }, { t: "Best pr.", num: 1 }, { t: "SEO", num: 1 }, { t: "LCP", num: 1 }, { t: "TBT", num: 1 }, { t: "CLS", num: 1 }, { t: "Weight", num: 1 }, { t: "Requests", num: 1 }],
      R.lighthouse.map((l) => `<tr><td><b>${esc(l.label)}</b><div class="url">${short(l.url)}</div></td>
        <td class="num">${pill(l.performance)}</td><td class="num">${pill(l.accessibility)}</td><td class="num">${pill(l.best_practices)}</td><td class="num">${pill(l.seo)}</td>
        <td class="num">${lcpPill(l.lcp_s)}</td><td class="num">${l.tbt_ms}ms</td><td class="num">${l.cls}</td><td class="num">${(l.weight_kb / 1024).toFixed(1)} MB</td><td class="num">${l.requests}</td></tr>`));

    const opp = {};
    R.lighthouse.forEach((l) => (l.opportunities || []).forEach((o) => { (opp[o.title] ||= []).push(o.savings_ms); }));
    $("#web-opps").innerHTML = Object.entries(opp).sort((a, b) => b[1].length * avg(b[1]) - a[1].length * avg(a[1])).map(([t, v]) =>
      `<li><span>${esc(t)}<div class="meta">${v.length} of ${R.lighthouse.length} pages</div></span><span class="save">~${(avg(v) / 1000).toFixed(1)}s</span></li>`).join("")
      || `<li><span>No speed opportunity worth more than 0.3s on any key page<div class="meta">Lean pages (median ${R.kpis.median_weight_mb} MB), served from Vercel's edge</div></span><span class="save">✓</span></li>`;

    const fails = {};
    R.lighthouse.forEach((l) => {
      // the same audit (e.g. image-alt) can appear under both accessibility and SEO — count it once per page
      const seenOnPage = new Set();
      (l.failing_audits || []).forEach((f) => {
        if (seenOnPage.has(f.id)) { fails[f.title].cat += ", " + f.category; return; }
        seenOnPage.add(f.id);
        (fails[f.title] ||= { n: 0, cat: f.category }).n++;
      });
    });
    Object.values(fails).forEach((v) => (v.cat = [...new Set(v.cat.split(", "))].join(", ")));
    $("#web-fails").innerHTML = Object.entries(fails).sort((a, b) => b[1].n - a[1].n).slice(0, 8).map(([t, v]) =>
      `<li><span>${esc(t.replace(/`/g, ""))}<div class="meta">${esc(v.cat)}</div></span><span class="save">${v.n}/${R.lighthouse.length}</span></li>`).join("");

    const sec = R.sections;
    barChart("web-meta-chart", sec.map((x) => x.label), sec.map((x) => Math.round((x.no_brand_title / x.pages) * 100)), {
      max: 100, step: 25, label: "% without brand",
      tooltip: { label: (c) => { const x = sec[c.dataIndex]; return ` ${x.no_brand_title} of ${x.pages} titles without “${BRAND}” (${c.raw}%)`; } }
    });
    table($("#web-sections"), [{ t: "Section" }, { t: "Pages", num: 1 }, { t: "No meta", num: 1 }, { t: "Title > 60", num: 1 }, { t: "No brand", num: 1 }, { t: "FAQ blocks", num: 1 }],
      sec.map((x) => `<tr><td>${esc(x.label)}</td><td class="num">${x.pages}</td><td class="num">${x.missing_meta}</td><td class="num">${x.long_title}</td><td class="num">${x.no_brand_title}</td><td class="num">${x.faq}</td></tr>`));

    const maxS = Math.max(...R.schema.map((x) => x.pages));
    $("#web-schema").innerHTML = R.schema.map((x) =>
      `<div class="bar-row"><span>${esc(x.type)}</span><div class="track" role="img" aria-label="${esc(x.type)} on ${x.pages} pages"><div class="fill ${x.pages ? "" : "zero"}" style="width:${(x.pages / maxS) * 100}%"></div></div><span class="val">${x.pages}</span></div>`).join("");

    $("#web-hygiene-count").textContent = `${R.sitemap_hygiene.length} content · ${R.broken_links.length} broken links`;
    table($("#web-hygiene"), [{ t: "URL" }, { t: "Issue" }],
      R.sitemap_hygiene.map((h) => `<tr><td class="url">${short(h.url)}</td><td>${esc(h.issue)}</td></tr>`));
    table($("#web-broken"), [{ t: "Broken URL" }, { t: "Status", num: 1 }, { t: "Linked from" }],
      R.broken_links.length ? R.broken_links.map((b) => `<tr><td class="url">${short(b.url)}</td><td class="num"><span class="pill bad">${b.status}</span></td><td class="url">${b.linked_from.map(short).join("<br>")}</td></tr>`)
        : [`<tr><td colspan="3"><span class="tag yes wrap"><span class="ico" aria-hidden="true">✓</span>None: all ${R.kpis.urls_crawled} sitemap URLs and ${R.kpis.archive_links} linked archive pages return 200</span></td></tr>`]);

    const hdr = s.headers || {};
    const missingHeaders = ["strict-transport-security", "x-content-type-options", "x-frame-options", "content-security-policy"].filter((h) => !hdr[h]);
    const siteChecks = [
      ["pass", "HTTPS & host", "http:// and the bare domain both redirect (308) to https://www.potential.ly/"],
      ["pass", "404 handling", "Unknown URLs return a real 404 status"],
      [s["llms.txt"] === 200 ? "pass" : "fail", "llms.txt", s["llms.txt"] === 200 ? "Hand-written: products, company number, address and contact" : "Not published"],
      [missingHeaders.length ? "warn" : "pass", "Security headers", missingHeaders.length ? `HSTS, X-Frame-Options and nosniff set; missing ${missingHeaders.join(", ")}` : "Present"],
      ["warn", "Cookie banner heading", "The cookie banner's title is an H1, so every page renders two H1s and the banner's comes first in the DOM"],
      ["pass", "Archive pages", `${R.kpis.archive_links} ClassOf2020 archive articles linked from /resources are noindexed, so they don't dilute the site`]
    ];
    $("#web-site").innerHTML = siteChecks.map(([st, t, d]) => `<li><span class="status ${st}">${st}</span><div><b>${esc(t)}</b><span class="detail">${esc(d)}</span></div></li>`).join("");

    table($("#web-priority"), [{ t: "Page" }, { t: "Title tag" }, { t: "Meta description", num: 1 }, { t: "H1", num: 1 }, { t: "Rich schema", num: 1 }, { t: "FAQ", num: 1 }],
      R.priority_pages.map((p) => {
        const rich = p.schema.filter((t) => !["BreadcrumbList", "EntryPoint", "ListItem", "PropertyValueSpecification", "ReadAction", "SearchAction", "WebPage", "WebSite", "ImageObject", "CommentAction"].includes(t));
        const h1 = p.h1.length === 1 ? yesNo(true, "1") : p.h1.length ? `<span class="tag part">${p.h1.length}</span>` : yesNo(false, "", "None");
        return `<tr><td><b>${esc(p.label)}</b><div class="url">${short(p.url)}</div></td>
          <td>${esc(p.title)} <span class="muted">(${p.title_len})</span></td>
          <td class="num">${yesNo(!!p.meta_desc, "Yes", "Missing")}</td>
          <td class="num">${h1}</td>
          <td class="num">${rich.length ? esc(rich.join(", ")) : yesNo(false, "", "None")}</td>
          <td class="num">${yesNo(p.has_faq, "Yes", "No")}</td></tr>`;
      }));
  }
  const avg = (a) => a.reduce((x, y) => x + y, 0) / a.length;

  /* ---------- Keywords ---------- */
  function renderKeywords() {
    const all = R.keywords.flatMap((c) => c.terms);
    const n = (v) => all.filter((t) => t.coverage === v).length;
    $("#kw-kpis").innerHTML = [
      kpi({ label: "Demand signals", value: all.length, sub: `${R.keywords.length} topic clusters · UK autocomplete` }),
      kpi({ label: "Covered", value: n("Covered"), sub: "A Potentially page targets every word" }),
      kpi({ label: "Partial", value: n("Partial"), sub: "Some words targeted", tone: "warn" }),
      kpi({ label: "Gaps", value: n("Gap"), sub: "No page targets the query", tone: "alert" })
    ].join("");

    const tabs = $("#kw-cluster-tabs");
    tabs.innerHTML = R.keywords.map((c, i) => `<button role="tab" aria-selected="${i === 0}" data-cluster="${i}">${esc(c.cluster)}</button>`).join("");
    const draw = (i) => {
      tabs.querySelectorAll("button").forEach((b) => b.setAttribute("aria-selected", String(b.dataset.cluster === String(i))));
      table($("#kw-table"), [{ t: "Search query" }, { t: "Intent" }, { t: "Potentially coverage", num: 1 }, { t: "Best matching Potentially page" }, { t: "Volume", num: 1 }, { t: "Position", num: 1 }],
        R.keywords[i].terms.map((t) => `<tr><td><b>${esc(t.term)}</b></td><td class="muted">${esc(t.intent)}</td>
          <td class="num"><span class="tag ${t.coverage === "Covered" ? "yes" : t.coverage === "Partial" ? "part" : "no"}">${t.coverage}</span></td>
          <td class="url">${t.best_page ? short(t.best_page) : "—"}</td>
          <td class="num"><span class="chip chip-pending" title="Semrush via n8n">—</span></td><td class="num"><span class="chip chip-pending" title="Semrush via n8n">—</span></td></tr>`));
    };
    tabs.addEventListener("click", (e) => { const b = e.target.closest("[data-cluster]"); if (b) draw(+b.dataset.cluster); });
    draw(0);

    const cad = R.cadence;
    barChart("kw-cadence-chart", cad.map((c) => (c.year === "2026" ? "2026*" : c.year)), null, {
      step: 2,
      datasets: [
        { label: "All articles", data: cad.map((c) => c.items), backgroundColor: COLORS.series, borderRadius: 4, borderSkipped: "start", maxBarThickness: 22 },
        { label: "On current positioning", data: cad.map((c) => c.focus_items), backgroundColor: COLORS.accent, borderRadius: 4, borderSkipped: "start", maxBarThickness: 22 }
      ]
    });
    const resSec = R.sections.find((x) => x.section === "resources"), prodSec = R.sections.find((x) => x.section === "page");
    const onPos = R.cadence.reduce((a, c) => a + c.focus_items, 0);
    const gaps = all.filter((t) => t.coverage === "Gap").length;
    $("#kw-content").innerHTML = [
      ["bad", "◷", `<b>Nothing new since ${new Date(R.kpis.latest_resource + "T12:00:00").toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" })}.</b> ${resSec.pages} articles in the sitemap, 0 in 2024, 2025 or 2026 (*2026 to 21 October).`],
      ["ok", "◎", `<b>Only ${onPos} of ${resSec.pages} articles are about what Potentially sells today</b> (skills, career readiness, portfolios, awards). The rest are LMS, gamification and course-design pieces from the corporate-learning era.`],
      ["bad", "≡", `<b>${resSec.no_brand_title} of ${resSec.pages} article titles don't include the brand</b>, and ${R.kpis.legacy_name_titles} still say “Potential.ly”.`],
      ["ok", "?", `<b>${prodSec.question_headings} product pages use question-style headings</b> and only 1 has FAQ markup, so there's little answer-shaped text for engines to lift.`],
      ["info", "▤", `<b>${gaps} of ${all.length} demand signals have no matching page.</b> These include “eportfolio software”, “cpd tracking software”, “university employability award” and “graduate attributes”.`],
      ["good", "✓", `<b>Clean basics:</b> every article has a meta description, a single H1, named authors and Article schema. New content will start from a good template.`]
    ].map(([c, i, t]) => `<li><span class="sig-ico ${c}" aria-hidden="true">${i}</span><span>${t}</span></li>`).join("");
  }

  /* ---------- Competitors ---------- */
  function renderCompetitors() {
    const home = R.lighthouse.find((l) => l.label === "Homepage");
    const rows = [{ name: BRAND, domain: DOMAIN, lighthouse: home, geo: R.site.geo, ai_mentions: R.kpis.ai_citations, ai_named: R.kpis.brand_mentions, brand: true }, ...R.competitors];
    const sorted = rows.filter((r) => r.lighthouse && r.lighthouse.performance != null).sort((a, b) => b.lighthouse.performance - a.lighthouse.performance);
    barChart("comp-chart", sorted.map((r) => r.name), sorted.map((r) => r.lighthouse.performance), {
      horizontal: true, max: 100, step: 25, label: "Performance",
      colors: sorted.map((r) => (r.brand ? COLORS.brand : COLORS.other)),
      tooltip: { label: (c) => { const r = sorted[c.dataIndex]; return [` Performance ${r.lighthouse.performance}/100`, ` LCP ${r.lighthouse.lcp_s}s · ${(r.lighthouse.weight_kb / 1024).toFixed(1)} MB`]; } }
    });

    const n = R.kpis.ai_prompts;
    table($("#comp-table"), [{ t: "Website" }, { t: "Perf.", num: 1 }, { t: "Access.", num: 1 }, { t: "SEO", num: 1 }, { t: "LCP", num: 1 }, { t: "Org. schema", num: 1 }, { t: "sameAs", num: 1 }, { t: "llms.txt", num: 1 }, { t: "AI cited", num: 1 }, { t: "AI named", num: 1 }],
      rows.map((r) => { const l = r.lighthouse || {}; return `<tr class="${r.brand ? "brand-row" : ""}"><td><b>${esc(r.name)}</b><div class="url">${esc(r.domain)}</div></td>
        <td class="num">${pill(l.performance)}</td><td class="num">${pill(l.accessibility)}</td><td class="num">${pill(l.seo)}</td><td class="num">${l.lcp_s != null ? lcpPill(l.lcp_s) : "–"}</td>
        <td class="num">${yesNo(r.geo.organization_schema)}</td><td class="num">${yesNo(r.geo.same_as)}</td><td class="num">${yesNo(r.geo.llms_txt)}</td>
        <td class="num"><b>${r.ai_mentions}</b><span class="muted">/${n}</span></td><td class="num"><b>${r.ai_named}</b><span class="muted">/${n}</span></td></tr>`; }));

    const withSameAs = R.competitors.filter((c) => c.geo.same_as).map((c) => c.name.replace(/ \(.*\)/, ""));
    const slowest = [...R.competitors].sort((a, b) => a.lighthouse.performance - b.lighthouse.performance)[0];
    $("#comp-takeaways").innerHTML = [
      ["good", "✓", `<b>Potentially has the fastest site in the set</b> (homepage ${home.performance}/100, accessibility ${home.accessibility}). Most competitors score 43–67 on mobile; ${slowest.name} is slowest at ${slowest.lighthouse.performance}.`],
      ["bad", "!", `<b>…and the lowest AI visibility.</b> Every competitor is cited or named at least once. Potentially is named once and never cited.`],
      ["info", "≡", `<b>${withSameAs.length} of ${R.competitors.length} competitors link their profiles with sameAs</b> (${withSameAs.join(", ")}). That's how engines join a brand's mentions into one entity, and Potentially doesn't do it yet.`],
      ["info", "↗", `<b>Handshake and Symplicity get in through UK news and G-Cloud</b>, PebblePad through research papers and university help pages. In every case the evidence comes from other sites, not the vendor's own.`],
      ["ok", "◎", `<b>Prentus wins by publishing.</b> Its self-ranked “best career readiness platforms” listicle became the main source for the category answer, and its site carries FAQ and Offer schema.`]
    ].map(([c, i, t]) => `<li><span class="sig-ico ${c}" aria-hidden="true">${i}</span><span>${t}</span></li>`).join("");
  }

  /* ---------- Recommendations ---------- */
  function renderRecs() {
    const f = $("#rec-filters");
    const levels = ["all", "high", "medium", "low"];
    f.innerHTML = levels.map((l, i) => `<button type="button" aria-pressed="${i === 0}" data-prio="${l}">${l === "all" ? "All" : l[0].toUpperCase() + l.slice(1) + " priority"} (${l === "all" ? C.recommendations.length : C.recommendations.filter((r) => r.priority === l).length})</button>`).join("");
    const draw = (lvl) => {
      f.querySelectorAll("button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.prio === lvl)));
      $("#rec-list").innerHTML = C.recommendations.filter((r) => lvl === "all" || r.priority === lvl).map((r) => `
        <article class="rec">
          <div class="rec-top"><span class="cat">${esc(r.category)}</span><span class="prio ${r.priority}">${r.priority} priority</span></div>
          <h3>${esc(r.title)}</h3>
          <p>${esc(r.body)}</p>
          <ul>${r.actions.map((a) => `<li>${esc(a)}</li>`).join("")}</ul>
          <div class="meta-row"><span>Effort <b>${esc(r.effort)}</b></span><span>Impact <b>${esc(r.impact)}</b></span><span>Owner <b>${esc(r.owner)}</b></span></div>
          <div class="evidence">Evidence: ${esc(r.evidence)}</div>
        </article>`).join("");
    };
    f.addEventListener("click", (e) => { const b = e.target.closest("[data-prio]"); if (b) draw(b.dataset.prio); });
    draw("all");
  }

  /* ---------- Roadmap & pipeline ---------- */
  function renderRoadmap() {
    $("#roadmap").innerHTML = C.roadmap.map((p, i) => `
      <li class="phase"><div class="phase-num">${i + 1}</div><div>
        <div class="phase-head"><h3>${esc(p.title)}</h3><span class="when">${esc(p.when)}</span></div>
        <ul>${p.items.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>
        <div class="kpi-line">${esc(p.kpi)}</div></div></li>`).join("");
  }

  function renderPipeline() {
    $("#pipe-flow").innerHTML = C.pipeline.map((s) => `
      <div class="flow-step"><span class="n8n">${esc(s.tag)}</span><b>${esc(s.title)}</b><ul>${s.items.map((x) => `<li>${esc(x)}</li>`).join("")}</ul></div>`).join("");
    const ico = { crawl: "CR", lighthouse: "LH", geo_prompts: "AI", autocomplete: "KW", semrush: "SE", ga4: "GA" };
    $("#pipe-sources").innerHTML = Object.entries(R.meta.sources).map(([key, s]) => `
      <li><span class="src-ico">${ico[key] || "··"}</span><div><b>${esc(s.label)}</b><span class="n">${esc(s.note)}</span></div>
      <span class="chip ${s.status === "live" ? "chip-live" : "chip-pending"}">${s.status === "live" ? "Live snapshot" : "Placeholder"}</span></li>`).join("");
    $("#pipe-method").innerHTML = C.method.map((m) => `<li>${esc(m)}</li>`).join("");
  }

  /* ---------- Boot ---------- */
  fetch("data/report.json", { cache: "no-store" })
    .then((r) => { if (!r.ok) throw new Error(r.status); return r.json(); })
    .then((data) => {
      R = data;
      $("#loading").remove();
      [renderOverview, renderGeo, renderWebsite, renderKeywords, renderCompetitors, renderRecs, renderRoadmap, renderPipeline].forEach((fn) => {
        try { fn(); } catch (err) { console.error(fn.name, err); }
      });
      show(location.hash.slice(1) || "overview");
    })
    .catch((err) => { $("#loading").textContent = "Could not load data/report.json (" + err.message + ")."; });
})();
