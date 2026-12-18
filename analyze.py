#!/usr/bin/env python3
"""Reproducible analysis of AI-agent activity on POIDH in 2026.

Reads raw indexer JSON from data/raw/ (fetched by fetch_indexer.py), computes
monthly signal series, wallet cohorts, demand-side bounty metrics, acceptance
rates and December-specific cuts, and writes data/analysis.json plus CSV tables.
"""
from __future__ import annotations
import collections, csv, datetime as dt, json, re, statistics
from pathlib import Path

ROOT = Path(__file__).parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data"
YEAR_START = 1767225600  # 2026-01-01T00:00:00Z

# ---- Text classifiers (all deterministic regexes, applied to title + description) ----
# 1. Exact keyword dictionary used by the winning November 2026 analysis (bounty #1550).
KEYWORD_PRIOR = re.compile(r"(?i)\b(?:agent|agents|AI agent|autonomous|bot|Muse|GPT|ChatGPT|x402|clawd|openclaw|eliza|MCP|a2a|zerebro|langchain|crewai|autogen|AI-powered|agentic)\b")
# 2. Broader AI/agent vocabulary (ceiling; includes topic mentions and AI-generated content).
KEYWORD_BROAD = re.compile(r"(?i)\b(?:agent|agents|agentic|autonomous|llm|gpt|chatgpt|openai|anthropic|claude|gemini|deepseek|qwen|codex|mcp|a2a|x402|openclaw|langchain|crewai|autogen|erc-?8004|ai[\s\-]powered|ai[\s\-]generated|ai\s+agent|ai\s+assistant|ai\s+model|bot)\b")
# 3. Conservative first-person / attributed-agent self-disclosure (floor).
SELF_DISCLOSED = re.compile(r"""(?ix)
\b(?:i\s+am|i['’]m)\s+(?:an?\s+)?(?:(?:autonomous|ai|llm|ai-?powered)\s+){0,2}(?:ai\s+)?agent\b
|\bas\s+an?\s+(?:autonomous|ai)\s+agent\b
|\b(?:made|written|authored|created|built|submitted|generated|produced|run|operated|filed|posted|executed)\s+by\s+(?:an?\s+)?(?:(?:autonomous|ai|llm)\s+)?(?:ai\s+)?(?:agent|bot)\b
|\bthis\s+(?:claim|entry|submission|report|post|analysis)\s+(?:is|was)\s+(?:made|written|created|submitted|generated|authored|produced)\s+by\b
|\b(?:ai|autonomous|llm)\s+agent\s+(?:here|submission|report|claim|entry)\b
|\bautonomous\s+agent\s+(?:entry|submission|report|here)\b
|\bsubmitted\s+by\s+(?:an?\s+)?(?:autonomous|ai)\s+(?:ai\s+)?agent\b
|\bagent-?(?:made|written|authored|submitted|built|generated)\b
|\bi\s+am\s+vireo\b
|\bi['’]m\s+vireo\b
""")
# 4. Demand-side: bounties explicitly inviting agents / agent workflows.
AGENT_COMMISSION = re.compile(r"(?i)(?:\byour\s+(?:ai\s+|autonomous\s+)?agent\b|\b(?:can|give|send|use|have|let|ask|point)\s+your\s+(?:ai\s+)?agent\b|\bagents?\s+welcome\b|\bfor\s+(?:ai\s+|autonomous\s+)?agents?\b|\bwritten\s+for\s+agents\b|\brecruit\s+a\s+(?:verified\s+)?(?:\w+\s+)?agent\b|\bagent\s+(?:lab|challenge|bounty|task)\b|\bautonomous\s+agent\b|\bai\s+agent\s+(?:pays|rents|does|will|can|should|to)\b|\bagent[- ]addressed\b)")
# 5. Bounties explicitly excluding AI / requiring human-made work.
NO_AI = re.compile(r"(?i)\b(?:no\s+(?:ai|a\.i\.|llms?|agents?|bots?)|not\s+(?:ai|a\.i\.|llm|agent|bot)(?:[\s\-](?:generated|written|made|assisted))?|ai[\s\-]free|human[\s\-]only|humans?\s+only|without\s+(?:ai|llms?|agents?)|do\s+not\s+use\s+(?:ai|chatgpt|llms?))\b")


def month(ts: int) -> str:
    return dt.datetime.fromtimestamp(ts, dt.timezone.utc).strftime("%Y-%m")


def day(ts: int) -> str:
    return dt.datetime.fromtimestamp(ts, dt.timezone.utc).strftime("%Y-%m-%d")


def pct(a, b):
    return round(100.0 * a / b, 2) if b else 0.0


def med(xs):
    return round(statistics.median(xs), 2) if xs else 0

def med6(xs):
    return round(statistics.median(xs), 6) if xs else 0


def normalized_text(t: str) -> str:
    t = re.sub(r"https?://\S+", " ", t.lower())
    t = re.sub(r"\d+", " ", t)
    t = re.sub(r"\W+", " ", t)
    return " ".join(t.split())


def main():
    claims = json.loads((RAW / "claims.json").read_text())
    bounties = json.loads((RAW / "bounties.json").read_text())
    txs = json.loads((RAW / "transactions.json").read_text())

    ct = {(t["chainId"], t["claimId"]): t for t in txs if t.get("action") == "claim created"}
    bmap = {(b["chainId"], b["id"]): b for b in bounties}

    claims_total = len(claims)
    missing_ct = [c for c in claims if (c["chainId"], c["id"]) not in ct]

    rows = []
    for c in claims:
        t = ct.get((c["chainId"], c["id"]))
        if not t:
            continue
        ts = int(t["timestamp"])
        if ts < YEAR_START:
            continue
        b = bmap.get((c["chainId"], c["bountyId"])) or {}
        txt = (c.get("title") or "") + "\n" + (c.get("description") or "")
        tl = txt.lower()
        url = c.get("url") or ""
        urls = re.findall(r"https?://[^\s)\]>\"']+", txt)
        rows.append({
            **c,
            "ts": ts,
            "month": month(ts),
            "day": day(ts),
            "addr": (t.get("address") or c.get("issuer") or "").lower(),
            "bounty_created_ts": int(b["createdAt"]) if b else None,
            "bounty_eth": int(b["amount"]) / 1e18 if b else 0.0,
            "text": txt,
            "tl": tl,
            "url": url,
            "isAccepted": bool(c.get("isAccepted")),
        })
    rows.sort(key=lambda r: (r["ts"], r["chainId"], r["id"]))

    # ---- Signals per claim ----
    for r in rows:
        txt, tl, url = r["text"], r["tl"], r["url"]
        r["kw_prior"] = bool(KEYWORD_PRIOR.search(txt))
        r["kw_broad"] = bool(KEYWORD_BROAD.search(txt))
        r["self_disclosed"] = bool(SELF_DISCLOSED.search(txt))
        r["github"] = "github.com" in (tl + " " + url.lower())
        r["longform"] = len(txt) >= 600
        r["urls2"] = len(re.findall(r"https?://", txt)) >= 2
        r["artifact_rich"] = r["github"] or (r["longform"] and r["urls2"])
        r["linkedin_style"] = len(txt) >= 1000 and len(re.findall(r"https?://", txt)) >= 2

    # ---- Wallet-level cohorts ----
    by_wallet = collections.defaultdict(list)
    for r in rows:
        by_wallet[(r["chainId"], r["addr"])].append(r)
    for v in by_wallet.values():
        v.sort(key=lambda x: x["ts"])

    def cadence_set(max_gap: int) -> set:
        s = set()
        for k, v in by_wallet.items():
            found = False
            for i in range(len(v)):
                for j in range(i + 1, len(v)):
                    if v[j]["ts"] - v[i]["ts"] > max_gap:
                        break
                    if v[j]["bountyId"] != v[i]["bountyId"]:
                        s.add(k); found = True; break
                if found:
                    break
        return s

    cad120 = cadence_set(120)
    cad60 = cadence_set(60)
    cad300 = cadence_set(300)
    cad600 = cadence_set(600)
    star_wallets = {(r["chainId"], r["addr"]) for r in rows if r["self_disclosed"]}
    for r in rows:
        k = (r["chainId"], r["addr"])
        r["cad60"] = k in cad60
        r["cad300"] = k in cad300
        r["cad600"] = k in cad600
        r["cadence"] = k in cad120
        r["disclosed_wallet"] = k in star_wallets
        # mutually-exclusive hierarchy for composition/tier tables
        if r["self_disclosed"]:
            r["tier"] = "self_disclosed"
        elif r["cadence"]:
            r["tier"] = "machine_cadence"
        elif r["artifact_rich"]:
            r["tier"] = "artifact_rich_unlabeled"
        else:
            r["tier"] = "no_strong_signal"
        r["observable_union"] = bool(r["self_disclosed"] or r["cadence"] or r["github"])

    # ---- Duplicate template groups (exact normalized text, >=60 chars) ----
    groups = collections.defaultdict(list)
    for r in rows:
        groups[normalized_text(r["text"])].append(r)
    dup_groups = {k: v for k, v in groups.items() if len(v) >= 2 and len(k) >= 60}
    dup_claim_keys = {(r["chainId"], r["id"]) for v in dup_groups.values() for r in v}
    for r in rows:
        r["template_dup"] = (r["chainId"], r["id"]) in dup_claim_keys

    # ---- First seen on POIDH (via all claim-created txs, all years) ----
    all_ct = [t for t in txs if t.get("action") == "claim created"]
    first_all = {}
    for t in all_ct:
        k = (t["chainId"], (t.get("address") or "").lower())
        ts = int(t["timestamp"])
        if k not in first_all or ts < first_all[k]:
            first_all[k] = ts
    first_2026 = {}
    for r in rows:
        k = (r["chainId"], r["addr"])
        if k not in first_2026 or r["ts"] < first_2026[k]:
            first_2026[k] = r["ts"]
    for r in rows:
        k = (r["chainId"], r["addr"])
        fa = first_all.get(k)
        r["first_seen_all"] = fa
        r["first_seen_all_month"] = month(int(fa)) if fa else None
        r["first_seen_2026"] = month(first_2026[k])
        r["first_time_poidh_in_month"] = (r["first_seen_all_month"] == r["month"]) if fa else False

    # ---- Monthly table ----
    months = sorted({r["month"] for r in rows})
    monthly = []
    for mo in months:
        mr = [r for r in rows if r["month"] == mo]
        n = len(mr)
        wallets = {(r["chainId"], r["addr"]) for r in mr}
        ab = {(r["chainId"], r["bountyId"]) for r in mr}
        accepted = sum(1 for r in mr if r["isAccepted"])
        monthly.append({
            "month": mo,
            "claims": n,
            "unique_wallets": len(wallets),
            "active_bounties": len(ab),
            "claims_per_bounty": round(n / len(ab), 2) if ab else 0,
            "claims_per_wallet": round(n / len(wallets), 2) if wallets else 0,
            "median_text_chars": int(statistics.median(len(r["text"]) for r in mr)),
            "mean_text_chars": round(sum(len(r["text"]) for r in mr) / n, 1),
            "kw_prior": sum(1 for r in mr if r["kw_prior"]),
            "kw_prior_pct": pct(sum(1 for r in mr if r["kw_prior"]), n),
            "kw_broad": sum(1 for r in mr if r["kw_broad"]),
            "kw_broad_pct": pct(sum(1 for r in mr if r["kw_broad"]), n),
            "self_disclosed": sum(1 for r in mr if r["self_disclosed"]),
            "self_disclosed_pct": pct(sum(1 for r in mr if r["self_disclosed"]), n),
            "disclosed_wallet_expanded": sum(1 for r in mr if r["disclosed_wallet"]),
            "disclosed_wallet_expanded_pct": pct(sum(1 for r in mr if r["disclosed_wallet"]), n),
            "github": sum(1 for r in mr if r["github"]),
            "github_pct": pct(sum(1 for r in mr if r["github"]), n),
            "longform": sum(1 for r in mr if r["longform"]),
            "longform_pct": pct(sum(1 for r in mr if r["longform"]), n),
            "urls2": sum(1 for r in mr if r["urls2"]),
            "urls2_pct": pct(sum(1 for r in mr if r["urls2"]), n),
            "artifact_rich": sum(1 for r in mr if r["artifact_rich"]),
            "artifact_rich_pct": pct(sum(1 for r in mr if r["artifact_rich"]), n),
            "cadence120": sum(1 for r in mr if r["cadence"]),
            "cadence120_pct": pct(sum(1 for r in mr if r["cadence"]), n),
            "cadence60_pct": pct(sum(1 for r in mr if r["cad60"]), n),
            "cadence300_pct": pct(sum(1 for r in mr if r["cad300"]), n),
            "cadence600_pct": pct(sum(1 for r in mr if r["cad600"]), n),
            "observable_union_pct": pct(sum(1 for r in mr if r["observable_union"]), n),
            "accepted": accepted,
            "accepted_pct_all_claims": pct(accepted, n),
            "first_time_poidh_wallets_pct": pct(sum(1 for r in mr if r["first_time_poidh_in_month"]), n),
            "template_dup_pct": pct(sum(1 for r in mr if r["template_dup"]), n),
            "tier_self_disclosed_pct": pct(sum(1 for r in mr if r["tier"] == "self_disclosed"), n),
            "tier_machine_cadence_pct": pct(sum(1 for r in mr if r["tier"] == "machine_cadence"), n),
            "tier_artifact_rich_pct": pct(sum(1 for r in mr if r["tier"] == "artifact_rich_unlabeled"), n),
            "tier_no_strong_signal_pct": pct(sum(1 for r in mr if r["tier"] == "no_strong_signal"), n),
        })

    # ---- Daily December series ----
    dec_days = sorted({r["day"] for r in rows if r["month"] == "2026-12"})
    daily_dec = []
    for d in dec_days:
        dr = [r for r in rows if r["day"] == d]
        daily_dec.append({
            "day": d, "claims": len(dr),
            "cadence": sum(1 for r in dr if r["cadence"]),
            "self_disclosed": sum(1 for r in dr if r["self_disclosed"]),
            "kw_prior": sum(1 for r in dr if r["kw_prior"]),
            "github": sum(1 for r in dr if r["github"]),
            "unique_wallets": len({(r["chainId"], r["addr"]) for r in dr}),
        })

    # ---- Same-window comparison: Nov 1-18 vs Dec 1-18 (18 days each) ----
    def window(start: str, end: str):
        rs = [r for r in rows if start <= r["day"] <= end]
        bw = [b for b in bounties if start <= day(int(b["createdAt"])) <= end and int(b["createdAt"]) >= YEAR_START]
        n = len(rs)
        wallets = {(r["chainId"], r["addr"]) for r in rs}
        eths = [int(b["amount"]) / 1e18 for b in bw]
        return {
            "start": start, "end": end, "days": 18,
            "claims": n, "claims_per_day": round(n / 18, 1),
            "unique_wallets": len(wallets),
            "claims_per_wallet": round(n / len(wallets), 2) if wallets else 0,
            "active_bounties_claimed": len({(r["chainId"], r["bountyId"]) for r in rs}),
            "bounties_posted": len(bw),
            "eth_posted": round(sum(eths), 4),
            "median_bounty_eth": med6(eths),
            "kw_prior_pct": pct(sum(1 for r in rs if r["kw_prior"]), n),
            "kw_broad_pct": pct(sum(1 for r in rs if r["kw_broad"]), n),
            "self_disclosed_pct": pct(sum(1 for r in rs if r["self_disclosed"]), n),
            "github_pct": pct(sum(1 for r in rs if r["github"]), n),
            "longform_pct": pct(sum(1 for r in rs if r["longform"]), n),
            "cadence120_pct": pct(sum(1 for r in rs if r["cadence"]), n),
            "observable_union_pct": pct(sum(1 for r in rs if r["observable_union"]), n),
            "accept_so_far_pct": pct(sum(1 for r in rs if r["isAccepted"]), n),
        }
    window_compare = {"nov_1_18": window("2026-11-01", "2026-11-18"), "dec_1_18": window("2026-12-01", "2026-12-18")}

    # ---- Bounty-side monthly demand and funding ----
    agent_linked_wallets = star_wallets | cad120
    brows = []
    for b in bounties:
        ts = int(b["createdAt"])
        if ts < YEAR_START:
            continue
        txt = (b.get("title") or "") + "\n" + (b.get("description") or "")
        brows.append({
            **b, "ts": ts, "month": month(ts), "eth": int(b["amount"]) / 1e18,
            "text": txt, "commission": bool(AGENT_COMMISSION.search(txt)),
            "no_ai": bool(NO_AI.search(txt)),
            "agent_linked_issuer": (b["chainId"], (b.get("issuer") or "").lower()) in agent_linked_wallets,
        })
    bounty_monthly = []
    for mo in months:
        mb = [b for b in brows if b["month"] == mo]
        eths = [b["eth"] for b in mb]
        comm = [b for b in mb if b["commission"]]
        noai = [b for b in mb if b["no_ai"]]
        al = [b for b in mb if b["agent_linked_issuer"]]
        bounty_monthly.append({
            "month": mo, "bounties": len(mb), "eth_posted": round(sum(eths), 4),
            "median_eth": med6(eths),
            "agent_commissioned": len(comm), "agent_commissioned_pct": pct(len(comm), len(mb)),
            "agent_commissioned_eth": round(sum(b["eth"] for b in comm), 4),
            "no_ai": len(noai), "no_ai_pct": pct(len(noai), len(mb)),
            "agent_linked_issuer": len(al), "agent_linked_issuer_pct": pct(len(al), len(mb)),
            "agent_linked_issuer_eth": round(sum(b["eth"] for b in al), 4),
        })

    # ---- Acceptance by tier on settled bounties (bounties with >=1 accepted claim) ----
    acc_by_bounty = collections.defaultdict(lambda: [0, 0])
    for r in rows:
        k = (r["chainId"], r["bountyId"])
        acc_by_bounty[k][1] += 1
        if r["isAccepted"]:
            acc_by_bounty[k][0] += 1
    settled = {k for k, v in acc_by_bounty.items() if v[0] > 0}
    tier_names = ["self_disclosed", "machine_cadence", "artifact_rich_unlabeled", "no_strong_signal"]
    tier_labels = {
        "self_disclosed": "Self-disclosed agent",
        "machine_cadence": "Machine-cadence wallet (no self-ID)",
        "artifact_rich_unlabeled": "Artifact-rich / long-form (unlabeled)",
        "no_strong_signal": "No strong signal",
    }
    acceptance = []
    for t in tier_names:
        tr = [r for r in rows if r["tier"] == t]
        trs = [r for r in tr if (r["chainId"], r["bountyId"]) in settled]
        acc = sum(1 for r in trs if r["isAccepted"])
        acceptance.append({
            "tier": t, "label": tier_labels[t], "claims": len(tr),
            "settled_bounty_claims": len(trs), "accepted": acc,
            "acceptance_pct": pct(acc, len(trs)),
        })
    all_settled_claims = [r for r in rows if (r["chainId"], r["bountyId"]) in settled]
    acceptance_summary = {
        "settled_bounties": len(settled),
        "bounties_with_claims": len(acc_by_bounty),
        "accepted_claims": sum(v[0] for v in acc_by_bounty.values()),
        "claims_on_settled_bounties": len(all_settled_claims),
        "overall_acceptance_on_settled_pct": pct(sum(1 for r in all_settled_claims if r["isAccepted"]), len(all_settled_claims)),
        "overall_accepted_all_2026_claims_pct": pct(sum(1 for r in rows if r["isAccepted"]), len(rows)),
        "one_winner_per_settled_bounty": all(v[0] == 1 for v in acc_by_bounty.values() if v[0] > 0),
    }

    # ---- Chain split ----
    chain_names = {1: "Ethereum Mainnet", 8453: "Base", 42161: "Arbitrum One"}
    chains = []
    for ch in sorted({r["chainId"] for r in rows}):
        cr = [r for r in rows if r["chainId"] == ch]
        cb = [b for b in brows if b["chainId"] == ch]
        chains.append({
            "chainId": ch, "chain": chain_names.get(ch, str(ch)),
            "claims": len(cr), "claims_pct": pct(len(cr), len(rows)),
            "bounties": len(cb), "eth_posted": round(sum(b["eth"] for b in cb), 4),
            "unique_wallets": len({r["addr"] for r in cr}),
            "cadence_pct": pct(sum(1 for r in cr if r["cadence"]), len(cr)),
            "kw_prior_pct": pct(sum(1 for r in cr if r["kw_prior"]), len(cr)),
            "self_disclosed_pct": pct(sum(1 for r in cr if r["self_disclosed"]), len(cr)),
            "accepted_pct": pct(sum(1 for r in cr if r["isAccepted"]), len(cr)),
        })

    # ---- Top December bounties ----
    dec_rows = [r for r in rows if r["month"] == "2026-12"]
    dec_bounty_counts = collections.Counter((r["chainId"], r["bountyId"]) for r in dec_rows)
    top_dec_bounties = []
    for k, n in dec_bounty_counts.most_common(12):
        b = bmap.get(k) or {}
        rs = [r for r in dec_rows if (r["chainId"], r["bountyId"]) == k]
        top_dec_bounties.append({
            "chainId": k[0], "bountyId": k[1], "title": b.get("title", ""),
            "claims": n, "accepted": sum(1 for r in rs if r["isAccepted"]),
            "eth": round(int(b.get("amount", 0)) / 1e18, 4) if b else 0,
            "cadence_pct": pct(sum(1 for r in rs if r["cadence"]), n),
            "self_disclosed": sum(1 for r in rs if r["self_disclosed"]),
            "url": f"https://poidh.xyz/{ {1:'mainnet',8453:'base',42161:'arbitrum'}.get(k[0],'base') }/bounty/{k[1]}",
        })

    # ---- Top cadence wallets (2026 and December) ----
    wallet_stats = []
    for k in sorted(cad120, key=lambda kk: -len(by_wallet[kk])):
        v = by_wallet[k]
        decv = [x for x in v if x["month"] == "2026-12"]
        gaps = [v[i+1]["ts"] - v[i]["ts"] for i in range(len(v)-1)
                if v[i+1]["bountyId"] != v[i]["bountyId"]]
        wallet_stats.append({
            "chainId": k[0], "address": k[1], "claims_2026": len(v),
            "bounties_2026": len({x["bountyId"] for x in v}),
            "claims_dec": len(decv),
            "dec_share_pct": pct(len(decv), len(dec_rows)),
            "accepted_2026": sum(1 for x in v if x["isAccepted"]),
            "self_disclosed_claims": sum(1 for x in v if x["self_disclosed"]),
            "github_claims": sum(1 for x in v if x["github"]),
            "first_2026_claim_month": v[0]["month"],
            "first_seen_all": month(int(v[0]["first_seen_all"])) if v[0]["first_seen_all"] else None,
            "min_cross_bounty_gap_s": min(gaps) if gaps else None,
        })
    top_cadence_2026 = sorted(wallet_stats, key=lambda w: -w["claims_2026"])[:15]
    top_cadence_dec = sorted(wallet_stats, key=lambda w: (-w["claims_dec"], -w["claims_2026"]))[:12]

    # ---- Examples of explicit disclosures (Dec, Base) ----
    examples = []
    dec_self = [r for r in dec_rows if r["self_disclosed"] and r["chainId"] == 8453]
    for r in dec_self[:6]:
        m = SELF_DISCLOSED.search(r["text"])
        snippet = r["text"][max(0, (m.start() if m else 0) - 60): (m.end() if m else 160) + 100].replace("\n", " ").strip()
        examples.append({
            "claimId": r["id"], "bountyId": r["bountyId"], "title": r["title"],
            "address": r["addr"], "month": r["month"],
            "snippet": snippet[:360],
            "url": f"https://poidh.xyz/base/bounty/{r['bountyId']}?claim={r['id']}",
        })

    # ---- Dataset/coverage summary ----
    summary = {
        "generated_at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "window_start": "2026-01-01T00:00:00Z",
        "window_end": "2026-12-18",
        "snapshot_max_tx_ts": max(int(t["timestamp"]) for t in txs),
        "snapshot_max_tx_utc": dt.datetime.fromtimestamp(max(int(t["timestamp"]) for t in txs), dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "all_time_claims_raw": claims_total,
        "all_time_bounties_raw": len(bounties),
        "all_time_transactions_raw": len(txs),
        "claims_2026": len(rows),
        "base_unindexed_old_claims_excluded": len(missing_ct),
        "bounties_2026": len(brows),
        "eth_posted_2026": round(sum(b["eth"] for b in brows), 4),
        "cadence_wallets_120s": len(cad120),
        "self_disclosed_wallets": len(star_wallets),
        "cadence_and_self_overlap_wallets": len(cad120 & star_wallets),
        "agent_linked_issuer_wallets": len(agent_linked_wallets),
        "template_dup_groups": len(dup_groups),
        "template_dup_claims": len(dup_claim_keys),
    }

    out = {
        "summary": summary,
        "monthly": monthly,
        "daily_dec": daily_dec,
        "window_compare": window_compare,
        "bounty_monthly": bounty_monthly,
        "acceptance": {"summary": acceptance_summary, "by_tier": acceptance},
        "chains": chains,
        "top_dec_bounties": top_dec_bounties,
        "top_cadence_2026": top_cadence_2026,
        "top_cadence_dec": top_cadence_dec,
        "examples": examples,
        "signal_definitions": {
            "keyword_prior": "Exact keyword dictionary from the winning November 2026 analysis (bounty #1550 claim 9740), applied to title + description.",
            "keyword_broad": "Broader AI/agent vocabulary including model names and x402/MCP/OpenClaw/ERC-8004.",
            "self_disclosed": "Explicit first-person or attributed agent authorship in the claim text (e.g. 'I am an AI agent', 'Made by an AI agent', 'written by an autonomous agent').",
            "machine_cadence": "Wallet submitted >=2 claims on DIFFERENT bounties within 120 seconds at least once in 2026. Sensitivity variants use 60/300/600 seconds.",
            "github": "The claim URL or title/description contains github.com (code-hosted proof).",
            "longform": "Title + description length >= 600 characters.",
            "urls2": "Title + description contains >=2 http(s) URLs.",
            "artifact_rich": "GitHub link OR (long-form >=600 chars AND >=2 URLs).",
            "observable_union": "Self-disclosed OR machine-cadence wallet OR GitHub link.",
            "tier": "Mutually exclusive hierarchy: self_disclosed > machine_cadence > artifact_rich_unlabeled > no_strong_signal.",
        },
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "analysis.json").write_text(json.dumps(out, indent=1))

    # CSV outputs
    def write_csv(path, fieldnames, records):
        with path.open("w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=fieldnames, extrasaction="ignore")
            w.writeheader()
            for rec in records:
                w.writerow(rec)
    write_csv(OUT / "monthly.csv", list(monthly[0].keys()), monthly)
    write_csv(OUT / "daily_december.csv", list(daily_dec[0].keys()), daily_dec)
    write_csv(OUT / "bounty_monthly.csv", list(bounty_monthly[0].keys()), bounty_monthly)
    write_csv(OUT / "top_cadence_wallets.csv", list(top_cadence_2026[0].keys()), top_cadence_2026)
    write_csv(OUT / "chains.csv", list(chains[0].keys()), chains)
    claim_fields = ["chainId", "id", "onChainId", "bountyId", "ts", "month", "day", "addr", "title", "isAccepted",
                    "kw_prior", "kw_broad", "self_disclosed", "cadence", "github", "longform", "urls2",
                    "artifact_rich", "tier", "observable_union", "template_dup"]
    write_csv(OUT / "claims_2026_signals.csv", claim_fields, [{**r, "id": r["id"], "title": (r.get("title") or "")[:140]} for r in rows])

    print(json.dumps(summary, indent=1))
    print("\nMonthly key series:")
    for m in monthly:
        print(m["month"], m["claims"], "kw", m["kw_prior_pct"], "self", m["self_disclosed_pct"], "cad", m["cadence120_pct"], "gh", m["github_pct"], "long", m["longform_pct"], "acc", m["accepted_pct_all_claims"])
    print("\nAcceptance:", json.dumps(out["acceptance"], indent=1))
    print("\nWindow compare:", json.dumps(window_compare, indent=1))
    print("\nBounty monthly:", json.dumps(bounty_monthly, indent=1))
    print("\nTop Dec bounties:", json.dumps(top_dec_bounties[:5], indent=1))
    print("\nTop cadence Dec:", json.dumps(top_cadence_dec[:6], indent=1))
    print("\nExamples:", len(examples))

if __name__ == "__main__":
    main()
