# TechTown CMO Command Center

A marketing operating system for TechTown Detroit's five audience streams: Coworking & Office, Life Science & Labs, Early-stage Tech (Start Studio), Tech GTM (Venture313) and Small Business Growth.

## How it stays current

- `scripts/fetch_events.py` reads TechTown's public events feed:
  `https://techtowndetroit.org/wp-json/tribe/events/v1/events`.
  It pulls everything from two weeks ago to three years ahead, sorts each event into a stream and tier, and writes `events.json`.
- `.github/workflows/sync-events.yml` runs the script every morning, and again whenever `data/manual-events.json` changes. It commits only when something changed.
- Add any event that isn't on the website yet (internal program milestones, pitch days) to `data/manual-events.json`. If a manual event matches a website event, the website details win and your stream and tier choices are kept.

## Setup (about 10 minutes)

1. Create a new repository on GitHub, for example `techtown-cmo`.
2. Upload every file in this folder, keeping the folder structure (`.github/workflows/`, `scripts/`, `data/`).
3. **Settings → Actions → General → Workflow permissions:** choose *Read and write permissions* and save.
4. **Settings → Pages:** Source *Deploy from a branch*, Branch `main`, folder `/ (root)`, then save.
5. **Actions tab → Sync TechTown events → Run workflow** to do the first refresh.
6. Open `https://<your-username>.github.io/techtown-cmo/`.

## What's different from the Claude version

| Feature | Claude artifact | GitHub Pages |
|---|---|---|
| Event runway | Live | Live (daily) |
| Tasks, queue, KPIs, ideas | Shared by the whole team | Saved in each browser; use Export/Import, or commit an export as `data/team-data.json` to give everyone the same starting point |
| Drafting, memo, Ask the CMO | Claude answers in the page | Builds the full CMO prompt with live data and copies it, so you can paste it into Claude |

Never put an API key in this repository. If the GitHub version should answer in the page, that needs a small server (for example a serverless function) that holds the key.

## Tuning

- Stream keywords: `STREAM_RULES` in `scripts/fetch_events.py`. A WordPress event category named `cowork`, `labs`, `ideate`, `gtm` or `smb` always wins.
- Flagship keywords: `FLAGSHIP` in the same file.
- How far ahead to pull: `YEARS_AHEAD`.
