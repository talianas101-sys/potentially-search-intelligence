"""Collect Google Autocomplete (en-GB) suggestions for seed topics. Output JSON to argv[1]."""
import json, sys, time, urllib.request, urllib.parse

SEEDS = {
    "Career readiness": ["career readiness platform", "career readiness assessment", "career readiness for students", "nace career readiness competencies"],
    "ePortfolios": ["eportfolio for universities", "eportfolio platform", "eportfolio software", "learning portfolio"],
    "Co-curricular awards": ["employability award university", "co-curricular record", "extracurricular award university", "university award scheme"],
    "Skills in the curriculum": ["skills mapping higher education", "graduate attributes", "skills framework for students", "skills evidence"],
    "Careers service software": ["careers service software", "university careers portal", "career services platform", "careers management system"],
    "CPD & researcher development": ["cpd platform", "cpd tracking software", "researcher development framework", "vitae rdf"],
    "Self-assessment & 360": ["360 feedback for students", "self assessment for students", "strengths assessment", "personality test for students"],
    "Brand": ["potentially", "potential.ly", "potentially platform", "potentially login"],
}
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0 Safari/537.36"
out = {}
for cluster, seeds in SEEDS.items():
    out[cluster] = {}
    for s in seeds:
        url = "https://suggestqueries.google.com/complete/search?" + urllib.parse.urlencode({"client": "firefox", "hl": "en-GB", "gl": "gb", "q": s})
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=15) as r:
                data = json.loads(r.read().decode("utf-8", "replace"))
            out[cluster][s] = data[1]
        except Exception as e:
            out[cluster][s] = {"error": str(e)[:120]}
        time.sleep(0.6)
json.dump({"source": "Google Autocomplete (hl=en-GB, gl=gb)", "collected_at": time.strftime("%Y-%m-%d"), "clusters": out}, open(sys.argv[1], "w"), indent=1)
print(json.dumps(out, indent=1)[:6000])
