"""IMPACT-FIM Trial Finder: search step.

Searches ClinicalTrials.gov for the 22 Food is Medicine phrases, applies the
rule-based criteria (interventional, adults, >=50 participants), links each
trial to its papers (PubMed + Europe PMC open-access full text) and writes
the data the online page reads:

  site/trials.json            one record per trial
  site/papers/<NCT>.json      papers for trials that pass the rules
  state/first_seen.json       when each trial was first found (marks "new")

Run:  python3 search.py
"""
import datetime as dt
import json
import re
import time
from pathlib import Path

import requests

ROOT = Path(__file__).parent
SITE = ROOT / "site"
PAPERS = SITE / "papers"
STATE = ROOT / "state" / "first_seen.json"
UA = {"User-Agent": "impact-fim-trial-finder/0.1"}

PHRASES = [
    "medically tailored meals", "medically tailored groceries", "medically tailored food",
    "produce prescription", "fruit and vegetable prescription", "food pharmacy",
    "food is medicine", "healthy food prescription", "food prescription",
    "home-delivered meals", "meal delivery", "produce voucher", "food as medicine",
    "food farmacy", "therapeutic food box", "healthy food box", "grocery delivery",
    "food insecurity intervention clinic", "culinary medicine", "teaching kitchen",
    "fresh food prescription", "food box",
]
MIN_N = 50
FULLTEXT_CHARS = 60000


def get(url, params=None, as_json=True, tries=4):
    for i in range(tries):
        try:
            r = requests.get(url, params=params, headers=UA, timeout=60)
            if r.status_code == 429 or r.status_code >= 500:
                raise requests.HTTPError(str(r.status_code))
            r.raise_for_status()
            return r.json() if as_json else r.text
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(2 * (i + 1))


# ---------------------------------------------------------------- 1. search
def search_ctgov():
    found = {}
    for phrase in PHRASES:
        token, hits = None, 0
        while True:
            p = {
                "query.intr": f'"{phrase}"',
                "filter.advanced": "AREA[StudyType]INTERVENTIONAL",
                "pageSize": 1000,
            }
            if token:
                p["pageToken"] = token
            d = get("https://clinicaltrials.gov/api/v2/studies", p)
            for s in d.get("studies", []):
                nct = s["protocolSection"]["identificationModule"]["nctId"]
                found.setdefault(nct, {"study": s, "terms": []})["terms"].append(phrase)
                hits += 1
            token = d.get("nextPageToken")
            if not token:
                break
        print(f"  {phrase!r}: {hits}")
    return found


def pick(d, *path, default=None):
    for k in path:
        if not isinstance(d, dict) or k not in d:
            return default
        d = d[k]
    return d


def flatten(nct, s, terms):
    ps = s["protocolSection"]
    ident, status = ps.get("identificationModule", {}), ps.get("statusModule", {})
    design, elig = ps.get("designModule", {}), ps.get("eligibilityModule", {})
    contacts = ps.get("contactsLocationsModule", {})
    arms = ps.get("armsInterventionsModule", {})
    sponsor = pick(ps, "sponsorCollaboratorsModule", "leadSponsor", "name")
    return {
        "nct": nct,
        "title": ident.get("officialTitle") or ident.get("briefTitle"),
        "brief_title": ident.get("briefTitle"),
        "acronym": ident.get("acronym"),
        "summary": pick(ps, "descriptionModule", "briefSummary"),
        "description": pick(ps, "descriptionModule", "detailedDescription"),
        "conditions": pick(ps, "conditionsModule", "conditions", default=[]),
        "keywords": pick(ps, "conditionsModule", "keywords", default=[]),
        "status": status.get("overallStatus"),
        "start": pick(status, "startDateStruct", "date"),
        "completion": pick(status, "completionDateStruct", "date"),
        "first_posted": pick(status, "studyFirstPostDateStruct", "date"),
        "last_update": pick(status, "lastUpdatePostDateStruct", "date"),
        "has_results": s.get("hasResults", False),
        "allocation": pick(design, "designInfo", "allocation"),
        "model": pick(design, "designInfo", "interventionModel"),
        "purpose": pick(design, "designInfo", "primaryPurpose"),
        "masking": pick(design, "designInfo", "maskingInfo", "masking"),
        "enrollment": pick(design, "enrollmentInfo", "count"),
        "enrollment_type": pick(design, "enrollmentInfo", "type"),
        "eligibility": elig.get("eligibilityCriteria"),
        "min_age": elig.get("minimumAge"),
        "max_age": elig.get("maximumAge"),
        "std_ages": elig.get("stdAges", []),
        "sex": elig.get("sex"),
        "arms": [
            {"label": a.get("label"), "type": a.get("type"), "description": a.get("description"),
             "interventions": a.get("interventionNames", [])}
            for a in arms.get("armGroups", [])
        ],
        "interventions": [
            {"type": i.get("type"), "name": i.get("name"), "description": i.get("description")}
            for i in arms.get("interventions", [])
        ],
        "primary_outcomes": [
            {"measure": o.get("measure"), "timeframe": o.get("timeFrame")}
            for o in pick(ps, "outcomesModule", "primaryOutcomes", default=[])
        ],
        "sponsor": sponsor,
        "officials": [
            {"name": o.get("name"), "role": o.get("role"), "affiliation": o.get("affiliation")}
            for o in contacts.get("overallOfficials", [])
        ],
        "contacts": [
            {"name": c.get("name"), "email": c.get("email"), "phone": c.get("phone")}
            for c in contacts.get("centralContacts", [])
        ],
        "countries": sorted({l.get("country") for l in contacts.get("locations", []) if l.get("country")}),
        "references": [
            {"pmid": r.get("pmid"), "type": r.get("type"), "citation": r.get("citation")}
            for r in pick(ps, "referencesModule", "references", default=[])
        ],
        "search_terms": sorted(set(terms)),
    }


# ----------------------------------------------------------- 2. rule screen
def rule_screen(t):
    """Fixed criteria handled by code. Returns (passes, reasons)."""
    reasons = []
    n = t["enrollment"]
    if n is not None and n < MIN_N:
        reasons.append(f"Enrollment {n} < {MIN_N}")
    ages = set(t["std_ages"] or [])
    if ages and not ages & {"ADULT", "OLDER_ADULT"}:
        reasons.append("Children only")
    return (not reasons, reasons)


# ------------------------------------------------------------ 3. find papers
def pubmed_ids_for(nct):
    d = get("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi",
            {"db": "pubmed", "term": f"{nct}[si] OR {nct}[tiab]", "retmode": "json", "retmax": 50})
    time.sleep(0.35)
    return d.get("esearchresult", {}).get("idlist", [])


def europepmc_records(pmids):
    if not pmids:
        return []
    q = "SRC:MED AND (" + " OR ".join(f"EXT_ID:{p}" for p in pmids) + ")"
    d = get("https://www.ebi.ac.uk/europepmc/webservices/rest/search",
            {"query": q, "format": "json", "resultType": "core", "pageSize": 100})
    return d.get("resultList", {}).get("result", [])


def full_text(pmcid):
    try:
        xml = get(f"https://www.ebi.ac.uk/europepmc/webservices/rest/{pmcid}/fullTextXML", as_json=False)
    except Exception:
        return None
    xml = re.sub(r"<ref-list.*?</ref-list>", " ", xml, flags=re.S)
    xml = re.sub(r"<(title|label)>", "\n## ", xml)
    xml = re.sub(r"</(p|title|tr|caption)>", "\n", xml)
    xml = re.sub(r"</t[dh]>", " | ", xml)
    text = re.sub(r"<[^>]+>", " ", xml)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n\s*\n+", "\n\n", text).strip()
    return text[:FULLTEXT_CHARS]


def papers_for(t):
    pmids = {r["pmid"] for r in t["references"] if r.get("pmid") and r.get("type") != "BACKGROUND"}
    pmids |= set(pubmed_ids_for(t["nct"]))
    out = []
    for r in europepmc_records(sorted(pmids)):
        rec = {
            "pmid": r.get("pmid"),
            "pmcid": r.get("pmcid"),
            "doi": r.get("doi"),
            "title": r.get("title"),
            "journal": pick(r, "journalInfo", "journal", "title"),
            "year": r.get("pubYear"),
            "type": ", ".join(pick(r, "pubTypeList", "pubType", default=[]) or []),
            "abstract": re.sub(r"<[^>]+>", " ", r.get("abstractText") or ""),
            "open_access": r.get("isOpenAccess") == "Y",
            "full_text": None,
        }
        if rec["pmcid"] and rec["open_access"]:
            rec["full_text"] = full_text(rec["pmcid"])
        out.append(rec)
    out.sort(key=lambda p: p.get("year") or "", reverse=True)
    return out


# --------------------------------------------------------------------- main
def main():
    today = dt.date.today().isoformat()
    PAPERS.mkdir(parents=True, exist_ok=True)
    STATE.parent.mkdir(parents=True, exist_ok=True)
    seen = json.loads(STATE.read_text()) if STATE.exists() else {}
    first_run = not seen

    print("1. Searching ClinicalTrials.gov")
    found = search_ctgov()
    trials = [flatten(nct, v["study"], v["terms"]) for nct, v in found.items()]
    print(f"   {len(trials)} unique interventional trials")

    print("2. Rule screen + 3. papers")
    passing = 0
    for i, t in enumerate(trials, 1):
        seen.setdefault(t["nct"], today)
        t["first_seen"] = seen[t["nct"]]
        t["new"] = (not first_run) and seen[t["nct"]] == today
        ok, reasons = rule_screen(t)
        t["rule_pass"], t["rule_reasons"] = ok, reasons
        t["papers"] = []
        if ok:
            passing += 1
            papers = papers_for(t)
            t["papers"] = [{k: p[k] for k in ("pmid", "pmcid", "title", "journal", "year", "open_access")}
                           | {"has_full_text": bool(p["full_text"])} for p in papers]
            (PAPERS / f"{t['nct']}.json").write_text(json.dumps(papers, ensure_ascii=False))
        if i % 25 == 0:
            print(f"   {i}/{len(trials)}")

    trials.sort(key=lambda t: (t["first_posted"] or ""), reverse=True)
    (SITE / "trials.json").write_text(
        "[\n" + ",\n".join(json.dumps(t, ensure_ascii=False) for t in trials) + "\n]\n")
    (SITE / "run.json").write_text(json.dumps(
        {"run_date": today, "total": len(trials), "rule_pass": passing, "phrases": PHRASES}))
    STATE.write_text(json.dumps(seen, indent=0, sort_keys=True))
    print(f"Done: {len(trials)} trials, {passing} pass the rules, "
          f"{sum(len(t['papers']) for t in trials)} linked papers")


if __name__ == "__main__":
    main()
