"""IMPACT-FIM Trial Finder: email the team about new studies.

Compares the trial list from before today's search with the new one and
emails what changed:
  - trials found for the first time (split into "meets the rules" / "doesn't")
  - trials that now meet the rules but did not before
  - new papers linked to trials that meet the rules

Run:  python3 notify.py PREVIOUS_trials.json site/trials.json
No changes -> no email. Without SMTP settings it prints the email instead.

Settings (environment variables / GitHub secrets):
  SMTP_HOST, SMTP_PORT (default 587), SMTP_USER, SMTP_PASS
  MAIL_FROM (default SMTP_USER), MAIL_TO (comma-separated), SITE_URL
"""
import html
import json
import os
import smtplib
import sys
from email.message import EmailMessage
from pathlib import Path


def load(path):
    p = Path(path)
    return {t["nct"]: t for t in json.loads(p.read_text())} if p.exists() else {}


def pmids(t):
    return {p.get("pmid") for p in t.get("papers") or [] if p.get("pmid")}


def changes(prev, now):
    new_pass, new_other, now_pass, new_papers = [], [], [], []
    for n, t in now.items():
        old = prev.get(n)
        if old is None:
            (new_pass if t.get("rule_pass") else new_other).append(t)
            continue
        if t.get("rule_pass") and not old.get("rule_pass"):
            now_pass.append(t)
        if t.get("rule_pass"):
            added = [p for p in t.get("papers") or [] if p.get("pmid") in pmids(t) - pmids(old)]
            if added:
                new_papers.append((t, added))
    return new_pass, new_other, now_pass, new_papers


def build(prev, now, site):
    new_pass, new_other, now_pass, new_papers = changes(prev, now)
    if not prev or not (new_pass or new_other or now_pass or new_papers):
        return None
    ct = "https://clinicaltrials.gov/study/"

    def row(t):
        return (f'<li><a href="{ct}{t["nct"]}">{t["nct"]}</a> {html.escape(t.get("brief_title") or t.get("title") or "")}'
                f' <span style="color:#667">({html.escape(t.get("sponsor") or "")}; {t.get("enrollment") or "?"} participants; '
                f'{(t.get("status") or "").replace("_", " ").lower()})</span></li>')

    parts, text = [], []

    def section(title, items, fmt):
        if items:
            parts.append(f"<h3>{title} ({len(items)})</h3><ul>" + "".join(fmt(i) for i in items) + "</ul>")
            text.append(f"{title} ({len(items)})")

    section("New trials that meet the rules", new_pass, row)
    section("Trials that now meet the rules", now_pass, row)
    section("New papers for included trials", new_papers, lambda tp: (
        f'<li><a href="{ct}{tp[0]["nct"]}">{tp[0]["nct"]}</a>: ' + "; ".join(
            f'<a href="https://pubmed.ncbi.nlm.nih.gov/{p["pmid"]}/">{html.escape(p.get("title") or p["pmid"])}</a>'
            f' ({html.escape(p.get("journal") or "")} {p.get("year") or ""})' for p in tp[1]) + "</li>"))
    section("New trials that don't meet the rules (for a quick look)", new_other, row)

    n_new = len(new_pass) + len(now_pass)
    subject = (f"IMPACT-FIM: {n_new} new trial{'s' if n_new != 1 else ''} to screen" if n_new
               else f"IMPACT-FIM: {len(new_papers)} trial{'s' if len(new_papers) != 1 else ''} with new papers"
               if new_papers else "IMPACT-FIM: new registry entries")
    link = f'<p><a href="{site}">Open the Trial Finder</a> to screen and extract them.</p>' if site else ""
    body = ("<div style='font-family:Arial,sans-serif;font-size:14px'>"
            f"<p>Today's ClinicalTrials.gov search found changes.</p>{''.join(parts)}{link}"
            "<p style='color:#889;font-size:12px'>Sent automatically by the daily IMPACT-FIM search.</p></div>")
    plain = "Today's search found: " + ", ".join(text) + (f"\nOpen the Trial Finder: {site}" if site else "")
    return subject, plain, body


def main(prev_path, now_path):
    msg = build(load(prev_path), load(now_path), os.environ.get("SITE_URL", ""))
    if not msg:
        print("No new studies; no email sent.")
        return
    subject, plain, body = msg
    to = [a.strip() for a in os.environ.get("MAIL_TO", "").split(",") if a.strip()]
    host = os.environ.get("SMTP_HOST")
    if not (host and to):
        print("SMTP_HOST or MAIL_TO not set; email not sent. It would say:\n", subject, "\n", plain)
        return
    m = EmailMessage()
    m["Subject"] = subject
    m["From"] = os.environ.get("MAIL_FROM") or os.environ["SMTP_USER"]
    m["To"] = ", ".join(to)
    m.set_content(plain)
    m.add_alternative(body, subtype="html")
    with smtplib.SMTP(host, int(os.environ.get("SMTP_PORT") or 587), timeout=60) as s:
        s.starttls()
        s.login(os.environ["SMTP_USER"], os.environ["SMTP_PASS"])
        s.send_message(m)
    print(f"Emailed {len(to)} recipient(s): {subject}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
