# TRISHAKTI AI — Business & Income Agent (Gate 1)

A zero-cost, offline-first business planning workbench for Android and desktop browsers.

## What this first gate delivers
- Business idea scoring worksheet (demand, skill fit, startup cost, time-to-first-sale).
- Revenue, expense, and profit calculator.
- Marketing copy generator from user-provided product details.
- Lead and task tracker stored locally in the browser.
- JSON export/import for user-owned backups.
- Installable PWA shell and offline cache.

## Honest capability boundary
Gate 1 is a deterministic, local-first business assistant, not a trained LLM and not an autonomous agent. It does not promise income, scrape websites, send messages, make purchases, access bank accounts, or call paid APIs. Its recommendations are planning aids; users must validate demand and costs.

## Run
Open `index.html` in a modern browser for basic use. For installability/offline PWA features, serve this folder from a secure origin (HTTPS or localhost). GitHub Pages can host a public static site at no charge, subject to GitHub's current terms and limits.

## Privacy
Data is stored in this browser's localStorage on this device/profile. It is not synced between phone and computer. Export JSON to move a backup manually. Do not enter passwords, bank credentials, Aadhaar, PAN, or other sensitive data.

## Gate 1 acceptance checks
1. App opens without API keys or paid services.
2. Idea scoring returns a transparent score and assumptions.
3. Profit calculator handles zero/negative values safely.
4. Copy generator uses only supplied inputs.
5. Leads/tasks persist locally and can be exported/imported.
6. Service worker caches the app shell when served from HTTPS/localhost.
7. No external network calls are made by app logic.
