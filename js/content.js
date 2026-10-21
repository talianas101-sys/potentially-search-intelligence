/* Editorial layer: analyst recommendations, roadmap and pipeline design.
   Measured data lives in data/report.json (the file n8n will regenerate). */
window.SI_CONTENT = {
  clusters: [
    {
      impact: "High impact",
      title: "Career readiness platforms for UK & Irish universities: a guide",
      body: "The category answer was built from US vendor listicles (one self-ranked). Publish a fair, dated UK/IE guide: what each type of platform does (marketplace, careers CRM, skills and evidence), how they sit with the LMS, and the questions to ask, with Potentially's place in it.",
      prompt: "Tested: “Best career readiness platform for universities” → Handshake, Symplicity, Prentus named; Potentially absent"
    },
    {
      impact: "High impact",
      title: "ePortfolios in UK higher education, 2026",
      body: "The ePortfolio answer relies on 2006–09 research, and Waterloo is dropping PebblePad in 2027 over cost. A current guide (portfolio types, LMS-native vs dedicated, cost drivers, migration) answers both the category and the “PebblePad alternatives” question.",
      prompt: "Tested: “ePortfolio platforms for HE UK” · “PebblePad alternatives” → Potentially absent"
    },
    {
      impact: "High impact",
      title: "How to map skills across the curriculum without a two-year project",
      body: "The how-to answer is spreadsheets from Australian universities, and the LMS answer says Canvas and Blackboard have no skills tracking. A step-by-step guide with a template and a worked example (UCC's graduate attributes, BCU's Graduate+) owns both questions.",
      prompt: "Tested: “How to map skills across the curriculum” · “Track student skills inside Canvas or Blackboard”"
    },
    {
      impact: "Medium impact",
      title: "A researcher development platform mapped to the Vitae RDF 2025",
      body: "The engine said it “did not find a single researcher development platform”. An answer-first page on mapping provision to the revised RDF, with a sample record, FAQ and SoftwareApplication schema, can be the only answer in a small but well-funded niche.",
      prompt: "Tested: “Researcher development platform mapped to Vitae RDF” → only Vitae's planner found"
    }
  ],

  recommendations: [
    {
      priority: "high", category: "Entity & brand", effort: "Low", impact: "High", owner: "Marketing + web",
      title: "Make “Potentially” and “Potential.ly” one recognisable company",
      body: "Both branded prompts failed. Engines read “Potentially” as an adverb and couldn't confirm that Potential.ly and Potentially are the same supplier. The Organization schema has the legal name but no alternate name or sameAs links.",
      actions: [
        "Add alternateName (“Potential.ly”, “Potentially Ltd”), a one-line description and sameAs (LinkedIn, Companies House 09101474, Bett, Jisc) to the Organization schema",
        "Create a Wikidata item for Potentially Limited (none exists; searching the name returns volcanoes and asteroids)",
        "Say “Potentially (formerly Potential.ly)” on the About page and in the llms.txt summary",
        "Use “Potentially skills platform” rather than “Potentially” alone in key titles and headings"
      ],
      evidence: "2 of 2 branded prompts confused · autocomplete: “potentially meaning”, “potential lyrics”"
    },
    {
      priority: "high", category: "Proof & authority", effort: "Medium", impact: "High", owner: "Marketing + customer success",
      title: "Give every case study its own page, and get credit from clients",
      body: "Six institutions share one URL, and client programmes run under their own names. BCU's Graduate+ (the first employability scheme endorsed by Advance HE) didn't surface at all, and Jisc's tool is linked to Potentially only through a 2018 blog post.",
      actions: [
        "One page per institution: the programme, the numbers (5,000 BCU students a year, 250+ Jisc subscribers), a quote and the date",
        "Ask clients to add a “Powered by Potentially” line and link on their programme pages",
        "Ask Westminster and Sussex to update pages that still say “Potential.ly”"
      ],
      evidence: "/case-studies covers 6 institutions on 1 URL · “BCU Graduate+” prompt found nothing"
    },
    {
      priority: "high", category: "Content & GEO", effort: "Medium", impact: "High", owner: "Marketing",
      title: "Restart the resource hub around today's positioning",
      body: "The newest article is from February 2023, and most of the 22 are from the platform's corporate-learning era. Engines can't cite Potentially on skills, portfolios or career readiness if it hasn't written about them recently.",
      actions: [
        "Publish the four priority guides in the GEO tab, then one article a month",
        "Refresh the 2021 NACE guide for the current competencies and link it to the career readiness assessment",
        "Refresh or retire off-positioning pieces (LMS vs CMS, gamification, content software)",
        "Open each guide with a 2–3 sentence answer and end with an FAQ block"
      ],
      evidence: "0 articles in 2024–26 · newest 13 Feb 2023 · 0 of 12 prompts cite potential.ly"
    },
    {
      priority: "high", category: "Third-party presence", effort: "Low", impact: "High", owner: "Marketing",
      title: "Get listed where AI engines look",
      body: "Competitors are found through other people's pages: G-Cloud and press for Symplicity, research papers and university help pages for PebblePad, tenders for Abintegro. The reviews prompt found nothing at all for Potentially.",
      actions: [
        "Create G2, Capterra and AlternativeTo profiles (AlternativeTo builds the “PebblePad alternatives” answer)",
        "Check whether a G-Cloud listing is worthwhile: Symplicity's is cited for UK careers software",
        "Update the dated Bett and Wellfound profiles (Wellfound still says “startup in initial stages”)",
        "Ask happy clients for reviews after each go-live"
      ],
      evidence: "“Potential.ly reviews” → “I couldn't find anything about Potential.ly”"
    },
    {
      priority: "high", category: "Structured data", effort: "Low", impact: "Medium", owner: "Web",
      title: "Extend product and FAQ markup to every product page",
      body: "SoftwareApplication schema is on /business-schools and /pi-indicator only, and FAQPage on /pi-indicator only. The pages that match buyer questions (Pathways, Insight Compass, Portfolio, Skills Capture, CPD) have neither.",
      actions: [
        "Add SoftwareApplication schema (category, audience, LMS integrations, link to contact) to each product page",
        "Add an FAQ block with FAQPage schema: LTI 1.3 set-up, EU hosting, time to launch, pricing model",
        "Turn a few H2s into the questions buyers ask (“Does it work inside Canvas?”)"
      ],
      evidence: "SoftwareApplication on 2 of 46 pages · FAQPage on 1 · 0 question-style headings on product pages"
    },
    {
      priority: "high", category: "Measurement", effort: "Low", impact: "High", owner: "Marketing",
      title: "Connect GA4 + Semrush through n8n",
      body: "Make this dashboard self-updating, and show whether entity and content work turns into demo requests.",
      actions: [
        "GA4: create an “AI referrals” channel group (chatgpt.com, perplexity.ai, gemini.google.com, copilot.microsoft.com)",
        "GA4: key events for demo bookings on /contact, case-study views and guide reads",
        "Semrush: track the 12 tested prompts plus PebblePad, Handshake and Symplicity in AI Visibility",
        "n8n: a weekly run writes data/report.json, which triggers a Vercel redeploy, then emails a change summary"
      ],
      evidence: "Pipeline design in the Data pipeline tab"
    },
    {
      priority: "medium", category: "Search demand", effort: "Low", impact: "Medium", owner: "Marketing",
      title: "Match page titles to the words buyers search",
      body: "Buyers search “career readiness assessment tool”, “eportfolio software”, “co-curricular record” and “cpd tracking software”. Product pages use brand names (Pathways, Insight Compass) that nobody searches for yet.",
      actions: [
        "Lead titles and H1s with the category: “Co-curricular award platform — Pathways”",
        "Add a “Signing in through your university” help page: students search “potential ly bcu”",
        "Use the client terms people search (“Westminster Employability Award”) in case-study titles"
      ],
      evidence: "Keywords tab: Gap and Partial terms on product categories"
    },
    {
      priority: "medium", category: "Content", effort: "Low", impact: "Low", owner: "Marketing",
      title: "Tidy the existing article titles",
      body: "14 of 22 article titles don't include the brand, 2 still say “Potential.ly”, and 6 run over 60 characters.",
      actions: [
        "Add “— Potentially” to every article title",
        "Rename the two “Potential.ly” titles",
        "Shorten the six long titles so they aren't cut off in results"
      ],
      evidence: "Crawl: 14 unbranded titles · 2 legacy-name titles · 6 over 60 characters"
    },
    {
      priority: "low", category: "Accessibility", effort: "Low", impact: "Low", owner: "Web",
      title: "Close the last accessibility gaps",
      body: "The site averages 99/100 for accessibility. Two small items remain.",
      actions: [
        "Raise contrast on the low-contrast text flagged on 4 of 12 key pages",
        "Change the cookie banner's title from an H1 to a paragraph or H2, so each page has one H1",
        "Add a Content-Security-Policy header (the other security headers are already set)"
      ],
      evidence: "Lighthouse colour-contrast fails on 4/12 pages · rendered DOM has 2 H1s"
    }
  ],

  roadmap: [
    {
      when: "Weeks 1–2", title: "Identity and quick fixes",
      items: [
        "Add alternateName, description and sameAs to the Organization schema",
        "Create the Wikidata item",
        "“Formerly Potential.ly” on the About page and in llms.txt",
        "Fix the article titles and the cookie banner heading",
        "Set a baseline: re-run the 12 prompts and record results"
      ],
      kpi: "Success: both names linked in schema and Wikidata · baseline recorded"
    },
    {
      when: "Weeks 3–6", title: "Proof and measurement",
      items: [
        "Publish one page per case study (6)",
        "Ask clients for “Powered by Potentially” links",
        "Create G2, Capterra and AlternativeTo profiles",
        "Build the n8n workflow and connect GA4 and Semrush"
      ],
      kpi: "Success: 6 case-study URLs live · 3 third-party profiles · dashboard refreshes itself"
    },
    {
      when: "Months 2–3", title: "Citable content",
      items: [
        "Publish the four priority guides",
        "Refresh the NACE guide",
        "Add SoftwareApplication and FAQPage schema to the product pages",
        "Lead product titles with category terms"
      ],
      kpi: "Success: Potentially named in 4+ of 12 prompts · both branded prompts resolve"
    },
    {
      when: "Months 3–6", title: "Authority beyond the site",
      items: [
        "One article a month on skills, portfolios and career readiness",
        "Get listed or quoted by Jisc, Advance HE and AGCAS",
        "Turn conference talks and webinars into pages",
        "Monthly review: re-test prompts, compare against PebblePad, Handshake and Symplicity"
      ],
      kpi: "Success: cited in 3+ of 12 prompts · demo requests attributed to organic + AI referrals"
    }
  ],

  pipeline: [
    { tag: "Trigger", title: "Schedule", items: ["Cron: Mondays 06:00", "Manual run from n8n"] },
    { tag: "Collect", title: "Data sources", items: ["Sitemap crawler (HTTP Request + HTML Extract)", "PageSpeed Insights API (Lighthouse)", "Semrush API (keywords, AI visibility)", "GA4 Data API (sessions, AI referrals, key events)"] },
    { tag: "Transform", title: "Score & merge", items: ["Code node builds report.json", "Week-on-week deltas", "GEO readiness score"] },
    { tag: "Publish", title: "Deploy", items: ["Commit report.json to GitHub", "Vercel auto-redeploys"] },
    { tag: "Notify", title: "Alert the team", items: ["Email / Teams summary", "Flag score drops & new errors"] }
  ],

  method: [
    "Crawl: all 46 URLs in Potentially's XML sitemap fetched on 21 Oct 2026, plus the 12 archive pages they link to. Titles, meta descriptions, H1s, JSON-LD types, authors, dates and internal links extracted.",
    "Lighthouse 13.5 (mobile preset, simulated throttling) run locally on 12 key Potentially pages and 6 competitor homepages. Lab data, not real-user (CrUX) data.",
    "AI crawler access: the homepage requested with the user agents of GPTBot, OAI-SearchBot, ChatGPT-User, PerplexityBot, ClaudeBot, Googlebot, Bingbot, Applebot and CCBot.",
    "GEO prompt test: 12 buyer-style prompts in one AI answer engine with live web search, recording citations, brands named and entity confusion. Directional; Semrush AI Visibility will measure across models at scale.",
    "Keyword demand: Google Autocomplete (en-GB) suggestions for 32 seed terms, matched against Potentially page titles, H1s, URLs and meta descriptions. Search volumes pending Semrush.",
    "Static HTML checks miss anything rendered by JavaScript (for example the cookie banner's H1, which was checked in a browser). Unavailable proprietary data is shown as pending, never as zero."
  ]
};
