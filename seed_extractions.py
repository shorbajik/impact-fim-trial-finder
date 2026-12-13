"""Builds Claude-extracted entries for three trials (extracted in a Claude Code
session on 2026-12-12) and checks every quote against the source text.
Writes state/extractions.json, which is then written to the page's database."""
import json, re
from pathlib import Path

SITE = Path(__file__).parent / "site"
T = {t["nct"]: t for t in json.loads((SITE / "trials.json").read_text())}
NOW = "2026-12-12T23:45:00Z"


def norm(s):
    s = str(s or "").lower()
    s = re.sub(r"[‐-―]", "-", s)
    return re.sub(r"[^a-z0-9%.<>=≥≤-]+", " ", s).strip()


def corpus(n):
    t = T[n]
    reg = json.dumps(t, ensure_ascii=False) + f" Enrollment: {t['enrollment']} ({t['enrollment_type']})"
    papers = json.loads((SITE / "papers" / f"{n}.json").read_text())
    return norm(reg + " " + " ".join((p.get("full_text") or "") + " " + p["title"] + " " + p["abstract"] for p in papers)), papers


def F(v, q, src, conf="high"):
    return {"value": v, "quote": q, "source": src, "page": None, "confidence": conf}


DATA = {
 "NCT06242808": {
  "notes": "Results paper (PMID 42822833) is available as abstract only; design details come from the open-access protocol. The control arm receives usual (untailored) pantry food, coded here as usual care; the team may prefer 'Different FIM intervention'. Population focus is one of diabetes, dyslipidaemia or hypertension, so no single condition is required.",
  "f": {
   "location": F("United States (Dallas, Texas)", "patients of a safety-net clinic in Dallas, Texas", "PMID 39753253"),
   "design": F("RCT", "A randomised controlled trial whereby patients of a safety-net health centre will be screened", "PMID 39753253"),
   "population": F("Low-income adults (<185% FPL) at a Dallas safety-net clinic with diabetes, dyslipidaemia and/or hypertension", "diagnosis of Diabetes, Dyslipidemia, and/or Hypertension verified by electronic health record", "REGISTRY NCT06242808"),
   "duration": F("4 months", "Eligible patients will be randomised to receive 4 months of usual pantry services (control), MTGs (intervention 1) or MTGs and food resource coaching (intervention 2)", "PMID 39753253"),
   "focus_t2d": F("Yes", "diagnosis of Diabetes, Dyslipidemia, and/or Hypertension verified by electronic health record", "REGISTRY NCT06242808", "medium"),
   "crit_t2d": F("EHR-verified diabetes (one of diabetes, dyslipidaemia or hypertension required)", "diagnosis of Diabetes, Dyslipidemia, and/or Hypertension verified by electronic health record", "REGISTRY NCT06242808", "medium"),
   "focus_htn": F("Yes", "diagnosis of Diabetes, Dyslipidemia, and/or Hypertension verified by electronic health record", "REGISTRY NCT06242808", "medium"),
   "crit_htn": F("EHR-verified hypertension (one of diabetes, dyslipidaemia or hypertension required)", "diagnosis of Diabetes, Dyslipidemia, and/or Hypertension verified by electronic health record", "REGISTRY NCT06242808", "medium"),
   "focus_fi": F("Yes", "Income \\<185% of the federal poverty threshold (self-report)", "REGISTRY NCT06242808", "low"),
   "crit_fi": F("TEFAP eligibility: income <185% of the federal poverty threshold (proxy, not a food-insecurity screener)", "Income \\<185% of the federal poverty threshold (self-report)", "REGISTRY NCT06242808", "medium"),
   "focus_hf": F("No", "diagnosis of Diabetes, Dyslipidemia, and/or Hypertension verified by electronic health record", "REGISTRY NCT06242808"),
   "focus_preg": F("No", "age \\>18 years", "REGISTRY NCT06242808", "medium"),
   "food_form": F("Groceries", "Shoppers in the MTG group are shown a grocery cart with at least 50% of their point allocation prepopulated with MTG items in their cart.", "PMID 39753253"),
   "who_selects": F("Clinician or dietitian", "A community-academic partnership team including a culinary medicine (CM)-trained registered dietitian", "PMID 39753253", "medium"),
   "delivery": F("Pickup", "they are randomised into one of the three study groups and scheduled for their first pantry appointment", "PMID 39753253"),
   "tailored": F("Yes", "our team developed a simple, pragmatic model to medically tailor groceries from the pantry using the Dietary Approaches to Stop Hypertension (DASH) dietary pattern recommendations", "PMID 39753253"),
   "fim_strategy": F("Monthly client-choice pantry visits with a DASH-scored medically tailored grocery cart (at least 50% of points prepopulated), with or without food resource coaching", "Shoppers in the MTG group are shown a grocery cart with at least 50% of their point allocation prepopulated with MTG items in their cart.", "PMID 39753253"),
   "dose": F("Monthly pantry appointment; food for up to 21 meals for up to 5 household members (about US$250/month for a family of 4)", "All participants who use Crossroads pantry receive food for up to 21 meals for up to five people in the household.", "PMID 39753253"),
   "components": F(["Recipes or meal plans", "Peer or health-coach support"], "Participants in the MTG group have recipes handed to them directly rather than having to ask for recipes.", "PMID 39753253", "medium"),
   "control_receives": F("Usual care", "Usual free community food market services, no tailoring of food received.", "REGISTRY NCT06242808", "low"),
   "comparator_detail": F("Usual free community food pantry services, no tailoring", "Usual free community food market services, no tailoring of food received.", "REGISTRY NCT06242808"),
   "n_randomized": F(210, "210 (64% of eligible participants) enrolled.", "PMID 42822833"),
   "n_notes": F("3 arms, 70 planned per group; 81.4% completed", "Among 210 participants, there were no significant differences in characteristics between completers (81.4%) and noncompleters (18.6%).", "PMID 42822833"),
   "secondary_outcomes": F("Food and nutrition security, diet quality, household resiliency, loneliness, well-being, pantry food selections", "Measures collected at baseline and follow-up include food and nutrition security, diet quality, household resiliency, loneliness and overall well-being.", "PMID 39753253"),
  }},
 "NCT04725630": {
  "notes": "Only the protocol is linked; no results paper yet. The registry gives a 12-month incentive, the protocol 6 months. Enrolled N is the registry's actual enrollment (597); the protocol planned 594.",
  "f": {
   "location": F("Canada (Alberta)", "The pamphlet closely mimics current standard of care for patients with diabetes in Alberta", "REGISTRY NCT04725630"),
   "design": F("RCT", "594 adults who are experiencing food insecurity and persistent hyperglycaemia will be randomised to a healthy food prescription incentive (n=297) or a healthy food prescription comparison group (n=297)", "PMID 35168964"),
   "population": F("Adults 18–85 with type 2 diabetes, HbA1c 6.5–12%, experiencing food insecurity", "Adults (18-85 years) with type 2 diabetes (or diabetes of unknown etiology)", "REGISTRY NCT04725630"),
   "duration": F("6 months (protocol); registry states 12 months", "weekly incentive (CDN$10.50/household member) to purchase healthy foods in supermarkets for 6 months", "PMID 35168964", "medium"),
   "focus_t2d": F("Yes", "Adults (18-85 years) with type 2 diabetes (or diabetes of unknown etiology)", "REGISTRY NCT04725630"),
   "crit_t2d": F("Type 2 diabetes with HbA1c 6.5–12%", "Persistent hyperglycemia (i.e. hemoglobin A1C 6.5-12%)", "REGISTRY NCT04725630"),
   "focus_fi": F("Yes", "Are currently experiencing food insecurity and/or report that it is difficult/very difficult to make ends meet", "REGISTRY NCT04725630"),
   "crit_fi": F("Currently food insecure and/or finds it difficult to make ends meet (screening questionnaire)", "Are currently experiencing food insecurity and/or report that it is difficult/very difficult to make ends meet", "REGISTRY NCT04725630"),
   "focus_htn": F("No", "Adults (18-85 years) with type 2 diabetes (or diabetes of unknown etiology)", "REGISTRY NCT04725630", "medium"),
   "focus_preg": F("No", "Are trying to conceive, pregnant and/or breastfeeding", "REGISTRY NCT04725630"),
   "food_form": F("Groceries", "The list of incentive-eligible foods includes whole, minimally processed foods with little to no added fat, sugar or salt from all food groups.", "REGISTRY NCT04725630"),
   "who_selects": F("Participant", "a weekly incentive of $10.50/household member to purchase healthy foods in supermarkets for 12 months", "REGISTRY NCT04725630"),
   "delivery": F("Redeemed at store or market", "a weekly incentive of $10.50/household member to purchase healthy foods in supermarkets for 12 months", "REGISTRY NCT04725630"),
   "tailored": F("No", "The list of incentive-eligible foods includes whole, minimally processed foods with little to no added fat, sugar or salt from all food groups.", "REGISTRY NCT04725630", "medium"),
   "fim_strategy": F("Healthy food prescription pamphlet from a healthcare provider plus a weekly supermarket incentive for eligible healthy foods", "Participants will receive a one-time healthy food prescription pamphlet from their healthcare provider and a weekly incentive of $10.50/household member", "REGISTRY NCT04725630"),
   "dose": F("CDN$10.50 per household member per week", "a weekly incentive of $10.50/household member to purchase healthy foods in supermarkets for 12 months", "REGISTRY NCT04725630"),
   "components": F(["Nutrition education"], "Participants will receive a one-time healthy food prescription pamphlet from their healthcare provider.", "REGISTRY NCT04725630", "medium"),
   "control_receives": F("Usual care", "The pamphlet closely mimics current standard of care for patients with diabetes in Alberta (i.e., nutrition counselling).", "REGISTRY NCT04725630", "medium"),
   "comparator_detail": F("One-time healthy food prescription pamphlet that mimics standard nutrition counselling", "The pamphlet closely mimics current standard of care for patients with diabetes in Alberta (i.e., nutrition counselling).", "REGISTRY NCT04725630"),
   "n_randomized": F(597, "Enrollment: 597 (ACTUAL)", "REGISTRY NCT04725630", "medium"),
   "n_notes": F("Protocol planned 594 (297 per arm); results not yet published", "594 adults who are experiencing food insecurity and persistent hyperglycaemia will be randomised", "PMID 35168964"),
   "secondary_outcomes": F("Food insecurity, diet quality, patient-reported outcomes, biochemical measures; long-term modelled complications and costs", "via impact on glycosylated haemoglobin (primary outcome), food insecurity, diet quality and other clinical and patient-reported outcomes", "PMID 35168964"),
  }},
 "NCT06549699": {
  "notes": "Result: primary outcome 40.6% vs 57.0% (RR 0.72, 95% CI 0.54-0.96). Both arms received a nutrition booklet and a cooking class after the assessment period. Control arm was offered meals after the assessment period.",
  "f": {
   "location": F("United States (Navajo Nation, 2 Indian Health Service sites)", "conducted from May to November 2025 at 2 Indian Health Service sites in rural Navajo Nation", "PMID 42507456"),
   "design": F("RCT", "This pragmatic, open-label randomized clinical trial", "PMID 42507456"),
   "population": F("Adults with heart failure receiving care at 2 IHS sites in Navajo Nation with a hospitalization or ED visit in the last 12 months", "Eligible patients were adults with heart failure who were receiving care at the study sites and had a hospitalization or emergency department visit during the last 12 months.", "PMID 42507456"),
   "duration": F("8 weeks (60 days)", "Patients in the intervention arm received 14 CMTMs weekly (2 meals daily) for 60 days.", "PMID 42507456"),
   "focus_hf": F("Yes", "We included patients with a diagnosis of HF who were receiving care at either study facility", "PMID 42507456"),
   "crit_hf": F("HF diagnosis (ICD I50*) plus hospitalization or ED visit in the last 12 months", "ICD I50\\* diagnosis", "REGISTRY NCT06549699"),
   "focus_t2d": F("No", "We included patients with a diagnosis of HF who were receiving care at either study facility", "PMID 42507456", "medium"),
   "focus_fi": F("No", "We included patients with a diagnosis of HF who were receiving care at either study facility", "PMID 42507456", "medium"),
   "focus_htn": F("No", "We included patients with a diagnosis of HF who were receiving care at either study facility", "PMID 42507456", "medium"),
   "focus_preg": F("No", "We included patients with a diagnosis of HF who were receiving care at either study facility", "PMID 42507456", "medium"),
   "food_form": F("Prepared meals", "to produce the medically tailored frozen meals", "PMID 42507456"),
   "who_selects": F("Clinician or dietitian", "Meals were created by a local Navajo dietitian and culinary expert", "PMID 42507456"),
   "delivery": F("Mixed", "a distribution system was established with 2 primary pick-up sites (a community pantry and the satellite clinic) and delivery to miniature food hubs for local pick-up or directly to home", "PMID 42507456"),
   "tailored": F("Yes", "ensure they met American Heart Association’s sodium-restricted Dietary Approaches to Stop Hypertension guidelines", "PMID 42507456"),
   "fim_strategy": F("Culturally and medically tailored frozen meals with traditional Navajo foods, plus any household equipment needed to store and heat them", "Medically tailored meals that reclaim traditional foods may improve heart failure outcomes and quality of life.", "PMID 42507456"),
   "dose": F("14 meals per week (2 per day) for 60 days", "Patients in the intervention arm received 14 CMTMs weekly (2 meals daily) for 60 days.", "PMID 42507456"),
   "components": F(["Kitchen equipment", "Cooking or culinary classes", "Nutrition education"], "Patients received any needed household infrastructure to participate in the intervention, including microwaves, freezers", "PMID 42507456"),
   "control_receives": F("Usual care", "Patients were randomized in a 1:1 ratio to 8 weeks of a culturally and medically tailored meal program or usual dietary advice.", "PMID 42507456"),
   "comparator_detail": F("Usual care and a nutrition booklet; cooking class and 60 days of meals offered after the assessment period", "The intervention and control arms received usual care, a booklet with nutritional recommendations, and a cooking class at the end of the outcome assessment period.", "PMID 42507456"),
   "n_randomized": F(206, "A total of 206 patients", "PMID 42507456"),
   "n_analyzed": F(206, "The primary outcome was significantly less frequent in the intervention arm (43 [40.6%] vs 57 [57.0%]", "PMID 42507456", "medium"),
   "n_t2d": F(135, "diabetes (135 [65.5%]) or prediabetes (43 [20.9%])", "PMID 42507456"),
   "n_htn": F(148, "hypertension (148 [71.8%])", "PMID 42507456"),
   "n_fi": F(110, "A total of 110 participants (53.4%) had food insecurity", "PMID 42507456"),
   "n_notes": F("106 randomised to meals, 100 to usual care", "106 Randomized to MUTTON intervention. Right upper box reads 100 Randomized to usual care.", "PMID 42507456"),
   "primary_outcomes": F("All-cause hospitalization or ED visit within 90 days", "The primary end point was the proportion of patients with an all-cause hospitalization or emergency department visit within 90 days.", "PMID 42507456"),
   "secondary_outcomes": F("Hospitalizations and ED visits separately and for HF; change in KCCQ, food insecurity, financial strain, blood pressure and weight at 8 weeks", "Secondary outcomes included hospitalizations or emergency department visits separately, and for heart failure specifically", "PMID 42507456"),
  }},
}


def status_map(s):
    if not s: return None
    if "COMPLETED" in s: return "Completed"
    if re.search("TERMINATED|WITHDRAWN|SUSPENDED", s): return "Terminated / withdrawn"
    return "Ongoing"


def derive_fim(v):
    f, w, d, tl = v.get("food_form"), v.get("who_selects"), v.get("delivery"), v.get("tailored")
    if not f: return None
    if f == "Mixed": return "Multiple"
    if f == "Prepared meals": return "MTM"
    if tl == "Yes" or w == "Clinician or dietitian": return "MTG"
    if d == "Redeemed at store or market" or w == "Participant": return "PRX"
    return "PRX" if f == "Produce only" else "MTG"


COMP = {"No control arm": "No comparator", "Nothing or waitlist": "True or waitlist control", "Usual care": "True or waitlist control",
        "Usual care plus non-food extra": "Enhanced, non-FIM comparator", "Different FIM intervention": "Active FIM comparator only"}

out = {}
for n, d in DATA.items():
    t = T[n]
    text, papers = corpus(n)
    ai, values = {}, {}
    alloc = {"PARALLEL": "Parallel", "SINGLE_GROUP": "Single group", "FACTORIAL": "Factorial", "CROSSOVER": "Crossover"}.get(t["model"])
    pre = {"location": ", ".join(t["countries"]) or None, "status": status_map(t["status"]), "allocation": alloc, "n_registry": t["enrollment"],
           "primary_outcomes": "; ".join(o["measure"] + (f" ({o['timeframe']})" if o["timeframe"] else "") for o in t["primary_outcomes"]) or None}
    for k, v in pre.items():
        if v is not None: ai[k] = {"value": v, "from": "registry"}; values[k] = v
    missing = []
    for k, f in d["f"].items():
        found = norm(f["quote"])[:120] in text
        if not found: missing.append(k)
        ai[k] = {**f, "quote_found": found, "from": "claude"}
        values[k] = f["value"]
    fim = derive_fim(values)
    if fim: ai["fim_type"] = {"value": fim, "from": "code"}; values["fim_type"] = fim
    cc = COMP.get(values.get("control_receives"))
    if cc: ai["comparator_cat"] = {"value": cc, "from": "code"}; values["comparator_cat"] = cc
    labels = [f"REGISTRY {n}"] + [f"PMID {p['pmid']}" for p in papers if p.get("full_text") or p.get("abstract")]
    out[n] = {"nct": n, "title": t["brief_title"], "ai": ai, "values": values, "ai_at": NOW, "ai_by": None,
              "status": "draft", "notes": d["notes"] + " Extracted by Claude in a Claude Code session.", "sources": labels,
              "history": [{"k": "*", "from": None, "to": "AI extraction", "by": None, "at": NOW, "stage": "ai"}]}
    print(n, "fim", fim, "| comparator", cc, "| quotes not found:", missing or "none")

(Path(__file__).parent / "state" / "extractions.json").write_text(json.dumps(out, ensure_ascii=False))
