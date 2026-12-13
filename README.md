# IMPACT-FIM Trial Finder (prototype)

Two parts:

| Part | Where it runs | What it does |
|---|---|---|
| `search.py` | Your Mac, on a schedule | Searches ClinicalTrials.gov (22 FIM phrases, interventional studies). Applies the fixed rules (≥50 participants, adults). Finds linked papers in PubMed and open-access full text in Europe PMC. Writes `site/`. |
| `site/index.html` | Online, as a claude.ai page | **Find trials:** Claude screens each trial as Yes / Needs a look / No; the team confirms and tracks PI invitations. **Extract data:** Claude fills the Data Vault fields from the registry, papers and uploaded PDFs, with a quote and source per field; the team edits and approves. **Export:** CSV of approved entries. |

Team decisions, extractions, edits (who, when) and uploaded PDF text are stored in the page's shared database. Everyone opening the page sees the same data.

## Sign-in and roles

There is no separate password. People sign in with their own claude.ai account, and the page shows who is signed in. What they can do depends on the level the owner gives them in the page's Share menu:

| Share level | Can do |
|---|---|
| Viewer | Browse trials and the **Extracted data** tab (read only) |
| Contributor | Also screen, extract with Claude, edit and approve |
| Editor / Owner | Everything, plus publish new versions |

People who are not signed in, or the page was not shared with, see no team data.

`seed_extractions.py` holds three entries extracted in a Claude Code session (NCT06242808, NCT04725630, NCT06549699). Every quote was checked against the source text.

## Run the search

```bash
cd ~/Desktop/claude/Ifeoma/trial_finder && python3 search.py
```

After the search, republish `site/` to the same page so the team sees new trials. Trials first seen in a run are marked **New**.

## Files

- `site/trials.json`: one record per trial
- `site/papers/<NCT>.json`: papers for trials that pass the rules
- `state/first_seen.json`: when each trial was first found (keep this file; it is how "new" is worked out)

## Known limits of the prototype

- The monthly run happens on this Mac. A production version would run on a WashU or AHA server, or in GitHub Actions.
- Claude screening and extraction use the Claude account of the person clicking. Nothing is billed separately.
- MTM/MTG/PRX and comparator coding rules are a first draft (`deriveFim` and `deriveComp` in `index.html`) for the team to confirm.
- There is no push to Qualtrics yet. The export is CSV.

## Hosted version (daily search + email)

See [SETUP.md](SETUP.md). In short:
- `.github/workflows/daily.yml` runs `search.py` every day on GitHub, then `notify.py` emails the team about new trials, trials that now meet the rules, and new papers, and publishes `site/` to GitHub Pages.
- `supabase/schema.sql` creates the shared database and the team list (`members`); `supabase/functions/claude` runs Claude screening/extraction with the project's Anthropic API key.
- `site/config.js` holds the Supabase address; `site/hosted.js` plugs Supabase sign-in and data into the same page. Left empty, the page runs as the claude.ai version.
