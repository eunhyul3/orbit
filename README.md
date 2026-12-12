# ORBIT — Beyond the Known

ORBIT is a science-news editorial site starter with a dark, future-facing interface, RSS collection, optional Gemini summaries, GitHub Pages deployment, and optional Supabase account storage.

## What works immediately
- Responsive editorial website and mobile navigation
- Home, daily news, science archive, favorites, profile, article detail, search
- Favorites and preferences saved locally in the current browser
- RSS headline collection from Korea, US, Japan, China, and global queries
- Optional Gemini summaries
- Scheduled GitHub Actions workflow and GitHub Pages deployment
- Support-account copy button

## What requires setup
- Real sign-up/login and cross-device bookmark sync: Supabase project + `config.js` + SQL schema
- AI summaries: GitHub repository secret `GEMINI_API_KEY`
- Browser notifications: permission from the visitor; web push when the site is closed requires a service worker + push provider and is not included in this first foundation
- Truly global popularity ranking: aggregate analytics data source; this version records views to Supabase when configured, but does not claim a global ranking without that data

## Deploy to GitHub Pages
1. Create a new public GitHub repository named `orbit` (or another name).
2. Extract this ZIP locally. Upload the *contents* of this folder to the repository root. Do not upload the ZIP itself.
3. In GitHub, open Settings → Pages → Build and deployment → Source: GitHub Actions.
4. Open Actions → `orbit-news-update` → Run workflow.
5. After a successful run, open the Pages URL shown in the deployment summary.

## Configure Supabase accounts
1. Create a Supabase project.
2. Open SQL Editor and run `supabase/schema.sql`.
3. In Project Settings → API, copy Project URL and anon/public key.
4. Paste them into `config.js` as `SUPABASE_URL` and `SUPABASE_ANON_KEY`.
5. Commit `config.js`. Never put a service_role key in browser code.

## Configure Gemini summaries
GitHub repository → Settings → Secrets and variables → Actions → New repository secret:
- Name: `GEMINI_API_KEY`
- Value: your Gemini API key

The workflow still runs if the key is absent; it uses the public RSS description as the summary fallback.

## Manual local preview
Use a local static server (ES modules do not work reliably from `file://`):
```bash
python -m http.server 8000
```
Then open http://localhost:8000.

## News collection and copyright
The collector retrieves public Google News RSS search results and stores headlines, RSS descriptions, dates, source labels, and links. It does not scrape full article bodies. The publisher's original article remains the authoritative source. Check each publisher's terms and RSS conditions before commercial use.

## Before a public launch
- Add privacy policy, terms, contact details, and a cookie/analytics disclosure.
- Verify publisher permissions and attribution requirements.
- Configure Supabase email confirmation, password recovery, and abuse protections.
- Add a real push notification service if background push is required.
- Add a trusted analytics pipeline before describing a list as "most viewed".
