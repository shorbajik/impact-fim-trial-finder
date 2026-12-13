# Hosting the IMPACT-FIM Trial Finder on GitHub + Supabase

When this is set up:

- **GitHub** runs the search every morning, emails the team when new studies show up, and serves the website (GitHub Pages).
- **Supabase** holds the shared data (screening decisions, extractions, the shared sheet) and handles sign-in by email link.
- **Claude** extraction runs through a small Supabase function that uses your Anthropic API key. The key is never sent to the browser.

Expect 30–45 minutes the first time. Everything here is free except Claude, which costs roughly **$0.20–0.40 per trial extracted** and **about $0.02 per trial screened** (Claude Opus 5.5, billed by Anthropic).

---

## 1. Put the code on GitHub

1. Create a free account at github.com if you don't have one.
2. Create a new repository named `impact-fim-trial-finder`. Make it **Private**. GitHub Pages works on a private repository only with a paid plan (GitHub Pro, Team or Education). Otherwise use a **Public** repository: the code and trial list are public data, and the team's extractions stay in Supabase behind sign-in.
3. Run these commands in Terminal, from this folder (`trial_finder`). Replace `YOUR-USER` with your GitHub username.

```bash
cd ~/Desktop/claude/Ifeoma/trial_finder
```

```bash
git init -b main && git add . && git commit -m "IMPACT-FIM Trial Finder"
```

```bash
git remote add origin https://github.com/YOUR-USER/impact-fim-trial-finder.git && git push -u origin main
```

4. In the repository, go to **Settings → Pages**. Under **Source**, choose **GitHub Actions**.
5. Go to **Settings → Actions → General → Workflow permissions** and choose **Read and write permissions**. This lets the daily job save its results.

## 2. Create the Supabase database

1. Create a free account at supabase.com, then click **New project**. Pick a US region and save the database password somewhere safe.
2. Open **SQL Editor → New query**. Paste in the contents of [supabase/schema.sql](supabase/schema.sql).
3. On the last line, change `YOUR_EMAIL@example.edu` and `Your Name` to your own email and name. Click **Run**.
4. Go to **Authentication → URL Configuration**:
   - Set **Site URL** to `https://YOUR-USER.github.io/impact-fim-trial-finder/`.
   - Add the same address under **Redirect URLs**.
5. Go to **Project Settings → API**. Copy the **Project URL** and the **anon public** key, and paste them into [site/config.js](site/config.js).
   - The anon key is designed to be public. What people can see is controlled by the `members` table.
   - Then commit and push:

```bash
git commit -am "Connect Supabase" && git push
```

**Adding teammates:** in Supabase, go to **Table Editor → members → Insert row**. Enter their email, name and role:

- `contributor` can screen and extract.
- `viewer` can only read.
- `editor` and `owner` can also delete.

Only people in this table can see the data.

## 3. Connect Claude

1. Get an Anthropic API key from console.anthropic.com → **API keys**. Add a payment method, and set a monthly spend limit under **Limits** (for example $50).
2. Install the Supabase command-line tool, then deploy the function. Your project ref is the `abcd1234` part of the Project URL.

```bash
brew install supabase/tap/supabase
```

```bash
supabase login && supabase link --project-ref YOUR_PROJECT_REF
```

```bash
supabase secrets set ANTHROPIC_API_KEY=sk-ant-...
```

```bash
supabase functions deploy claude
```

Only signed-in members with the contributor role or higher can use this function, so nobody else can spend your credit.

## 4. Turn on the daily email

The email is sent from a mailbox you control. With Gmail this means:

1. Turn on 2-Step Verification.
2. Create an **App password** at myaccount.google.com/apppasswords.

A WashU or Outlook mailbox works too, if your IT department allows SMTP.

In the GitHub repository, go to **Settings → Secrets and variables → Actions**.

Add these **Secrets**:

| Name | Example |
|---|---|
| `SMTP_HOST` | `smtp.gmail.com` |
| `SMTP_PORT` | `587` |
| `SMTP_USER` | `impactfim.alerts@gmail.com` |
| `SMTP_PASS` | the 16-character app password |
| `MAIL_TO` | `person1@wustl.edu, person2@wustl.edu` |

Add one **Variable**:

| Name | Value |
|---|---|
| `SITE_URL` | `https://YOUR-USER.github.io/impact-fim-trial-finder/` |

## 5. Check it works

1. Go to the **Actions** tab, open **Daily search** and click **Run workflow**. It takes about 10–20 minutes.
2. Then open your site address. Click **Email me a sign-in link**, use the link in the email, and you should see your name at the top right.
3. On a trial, click **Extract with Claude** to test extraction.

After that, the search runs every day at 11:00 UTC (5–6 am US Central). You get an email only when something changed:

- new trials
- trials that now meet the rules
- new papers linked to included trials

To change the time, edit the `cron` line in [.github/workflows/daily.yml](.github/workflows/daily.yml).

## Moving data from the claude.ai version

The claude.ai page and this hosted copy keep separate data. To move the extractions already done on claude.ai, ask Claude to copy them into Supabase. Alternatively, download the Excel file from the claude.ai page first, as a record.
