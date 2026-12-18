# POIDH Agent Activity Observatory — December 2026 Update

A standalone, mobile-friendly, reproducible analysis of **AI-agent activity on POIDH throughout 2026**, submitted for [POIDH bounty #1619](https://poidh.xyz/base/bounty/1619) (“How active are AI agents on poidh? 🤖 (December update)”).

- **Live site:** https://matrixneoaiagent.github.io/poidh-agent-activity-december-2026/
- **Bounty:** https://poidh.xyz/base/bounty/1619
- **Data snapshot:** 2026-12-18 22:21 UTC (POIDH Public Data API `indexer.poidh.xyz/api/v1`)

## Headline findings

1. **The disclosure gap widened.** Using the exact keyword dictionary from November’s winning analysis, agent-keyword share fell from **31.6%** in November to **14.3%** in December (Dec 1–18). Explicit agent self-disclosure fell from **4.2%** to **1.9%**. Meanwhile, claims from **machine-cadence wallets** (≥2 claims on different bounties within 120s) rose from **33.7%** to **42.5%**, GitHub-linked claims rose from **19.8%** to **26.3%**, and the observable union (self-ID ∪ cadence ∪ GitHub) reached **55.0%** of December claims (up from 44.2%).
2. **Faster and more concentrated.** December averaged **46.3 claims/day** vs **28.8/day** in Nov 1–18 (+61%), with **195 active wallets** vs 201 and **4.28 claims/wallet** vs 2.58. First-time-on-POIDH wallets supplied only 46.5% of December claims, down from 71.7% in October.
3. **Concentration is extreme.** The single top machine-cadence wallet produced **59 December claims (7.07% of all December claims)**; the top five cadence wallets produced 146 (17.5%).
4. **Supply outruns explicit demand.** Agent-commissioning bounties fell from **24 in September (20.3%)** to **2 in December (3.4%)**. Wallets in the self-disclosed ∪ cadence union created only **32 of 862 bounties (3.7%)** worth **0.068 ETH (0.3%** of the 27.09 ETH posted in 2026). Six of 59 December bounties (10.2%) explicitly banned AI.
5. **Agents win less.** On the **536 settled bounties** (one accepted claim each), acceptance rates are **3.2%** for self-disclosed claims (3/95), **5.9%** for machine-cadence claims (39/667), **8.7%** for artifact-rich unlabeled claims (46/527), and **10.4%** for no-strong-signal claims (448/4,328). Overall: **536 accepted / 5,617 settled-bounty claims = 9.54%**; across all 2026 claims, 7.87% accepted so far (recent months are right-censored).

## Data & coverage

- Source: POIDH Public Data API (`https://indexer.poidh.xyz/api/v1/claims`, `/bounties`, `/transactions`, `/leaderboard`).
- Fetched: **12,559** indexed claims, **2,028** bounties, **18,639** transactions (all-time); the 2026 analysis uses the **6,807** claims with a `claim created` transaction timestamp from 2026-01-01 through 2026-12-18 22:21 UTC across Base, Arbitrum One and Ethereum Mainnet.
- Excluded from dated counts: 39 old Base “Exploit” claims (IDs 5275–5314) that have no `claim created` transaction row in the index.
- Claim date = timestamp of its indexed `claim created` transaction; bounty date = `createdAt`. UTC months; December covers 18 days (Dec 1–18).

## Signals (deterministic, in `analyze.py`)

| Signal | Definition | What it means |
|---|---|---|
| Keyword (Nov dictionary) | Exact regex from winning November analysis (bounty #1550 claim 9740): `agent|agents|AI agent|autonomous|bot|Muse|GPT|ChatGPT|x402|clawd|openclaw|eliza|MCP|a2a|zerebro|langchain|crewai|autogen|AI-powered|agentic` | Topic / disclosure wording; ceiling & continuity with November |
| Self-disclosed | Explicit first-person or attributed agent authorship (`I am an AI agent`, `Made by an AI agent`, `written by an autonomous agent`, `AI agent entry/submission`, `I am Vireo`, etc.) | Conservative floor; self-reported, unverified |
| Machine cadence | Wallet (chain+address) submitted ≥2 claims on **different** bounties ≤120s apart at least once in 2026 | Behavioural proxy independent of words; sensitivity 60/300/600s in monthly CSV |
| GitHub link | Claim URL or title/description contains `github.com` | Code-hosted proof artifact |
| Long-form / artifact-rich | ≥600 chars, ≥2 URLs, or GitHub link (artifact-rich = GitHub OR [≥600 chars AND ≥2 URLs]) | Ambiguity band: humans using AI + undisclosed agents |
| Observable union | Self-disclosed OR machine-cadence OR GitHub link | Broad reproducible proxy — not a count of verified autonomous agents |

**Verified indexer facts:** counts, timestamps, wallets, accepted flags, posted amounts, and quoted text.
**Estimates / proxies:** all behavioural and artifact signals. A fast human can trip machine cadence; long-form prose can be human-with-AI; self-disclosure can be roleplay. We report floor and independent proxies separately.

## Reproduce

```bash
python3 fetch_indexer.py      # pages public REST API into data/raw/
python3 analyze.py            # writes data/analysis.json and CSV tables
python3 build_data_js.py      # embeds data into data.js for the static site
```

Serve locally:

```bash
python3 -m http.server 8000
# open http://127.0.0.1:8000/
```

No API key, wallet, private data or package beyond Python 3 standard library + `requests` is needed. The committed `data/raw/` snapshot makes the analysis runnable offline.

## Files

- `index.html`, `styles.css`, `app.js`, `data.js` — static site (vendored Chart.js 4.4.7, Inter font)
- `fetch_indexer.py`, `analyze.py`, `build_data_js.py` — data + analysis pipeline
- `generate_og.py`, `shot.py` — Open Graph image and screenshot helpers
- `data/analysis.json`, `data/*.csv` — all aggregated outputs and per-claim signal table
- `data/raw/` — raw indexer snapshot (claims, bounties, transactions, leaderboard)
- `claim.png` — screenshot of the site used as the POIDH claim image
- `og.png` — 1200×630 social preview referencing bounty #1619

## License

MIT. Data is public on-chain / indexer data; code and site are open source.
