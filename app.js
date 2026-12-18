(function () {
  const D = window.POIDH_DATA;
  if (!D) return;
  const M = D.monthly;
  const last = M[M.length - 1];
  const prev = M[M.length - 2];
  const oct = M[M.length - 3];
  const W = D.window_compare;
  const fmt = (n, d = 0) => Number(n).toLocaleString('en-US', {minimumFractionDigits: d, maximumFractionDigits: d});
  const pct = (n, d = 1) => fmt(n, d) + '%';
  const shortMonth = m => {
    const [y, mo] = m.split('-');
    return ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][parseInt(mo, 10) - 1];
  };
  const $ = id => document.getElementById(id);
  const setText = (id, t) => { const e = $(id); if (e) e.textContent = t; };
  const shortAddr = a => a.slice(0, 6) + '…' + a.slice(-4);

  // ---------------- Hero stat cards ----------------
  const stats = [
    {num: fmt(D.summary.claims_2026), lab: 'dated 2026 claims', sub: D.summary.bounties_2026 + ' bounties · 3 chains'},
    {num: pct(last.cadence120_pct), lab: 'Dec claims from machine-cadence wallets', sub: fmt(Math.round(last.claims * last.cadence120_pct / 100)) + ' / ' + fmt(last.claims) + ' · ' + D.summary.cadence_wallets_120s + ' wallets in 2026'},
    {num: pct(last.kw_prior_pct), lab: 'Dec claims match Nov winner’s keyword dictionary', sub: 'Full Nov: ' + pct(prev.kw_prior_pct) + ' · Nov 1–18: ' + pct(W.nov_1_18.kw_prior_pct)},
    {num: pct(last.self_disclosed_pct), lab: 'Dec claims explicitly self-disclose an agent', sub: fmt(Math.round(last.claims * last.self_disclosed_pct / 100)) + ' claims · Nov: ' + pct(prev.self_disclosed_pct)},
    {num: pct(last.github_pct), lab: 'Dec claims link to GitHub', sub: 'Nov: ' + pct(prev.github_pct) + ' · record high'},
    {num: pct(last.observable_union_pct), lab: 'Dec claims with observable agent footprint', sub: 'Self-ID ∪ cadence ∪ GitHub · Nov: ' + pct(prev.observable_union_pct)},
  ];
  $('hero-stats').innerHTML = stats.map(s => `<div class="stat"><div class="num">${s.num}</div><div class="lab">${s.lab}</div><div class="sub">${s.sub}</div></div>`).join('');

  // ---------------- Findings ----------------
  const tier = Object.fromEntries(D.acceptance.by_tier.map(t => [t.tier, t]));
  const acc = D.acceptance.summary;
  const topDec = D.top_cadence_dec;
  const top5DecClaims = topDec.slice(0, 5).reduce((a, b) => a + b.claims_dec, 0);
  const topW = topDec[0];
  const bmDec = D.bounty_monthly[D.bounty_monthly.length - 1];
  const bmSep = D.bounty_monthly.find(b => b.month === '2026-09');
  const bmTotal = D.bounty_monthly.reduce((a, b) => ({bounties: a.bounties + b.bounties, eth: a.eth + b.eth_posted, al: a.al + b.agent_linked_issuer, alEth: a.alEth + b.agent_linked_issuer_eth}), {bounties: 0, eth: 0, al: 0, alEth: 0});
  const findings = [
    {
      tag: 'Finding 1 · Disclosure collapse',
      big: `Explicit disclosure fell from ${pct(prev.self_disclosed_pct)} to ${pct(last.self_disclosed_pct)}; the keyword dictionary fell from ${pct(prev.kw_prior_pct)} to ${pct(last.kw_prior_pct)}.`,
      body: `Meanwhile machine cadence rose from ${pct(prev.cadence120_pct)} to ${pct(last.cadence120_pct)} and GitHub-linked proofs rose from ${pct(prev.github_pct)} to ${pct(last.github_pct)}. The observable agent-footprint proxy (self-disclosed ∪ cadence ∪ GitHub) reached ${pct(last.observable_union_pct)} of December claims, up from ${pct(prev.observable_union_pct)} in November. The labels went quiet; the behavioural and artifact fingerprints did not.`
    },
    {
      tag: 'Finding 2 · Faster, more concentrated',
      big: `December averaged ${W.dec_1_18.claims_per_day} claims/day — ${Math.round((W.dec_1_18.claims_per_day / W.nov_1_18.claims_per_day - 1) * 100)}% above Nov 1–18 — with ${W.dec_1_18.unique_wallets} active wallets vs ${W.nov_1_18.unique_wallets}.`,
      body: `Claims per active wallet jumped from ${W.nov_1_18.claims_per_wallet} to ${W.dec_1_18.claims_per_wallet}. First-time-on-POIDH wallets supplied only ${pct(last.first_time_poidh_wallets_pct, 1)} of December claims, down from ${pct(oct.first_time_poidh_wallets_pct, 1)} in October: activity is consolidating into recurring wallets, not just new arrivals.`
    },
    {
      tag: 'Finding 3 · Concentration',
      big: `One wallet (${shortAddr(topW.address)}) produced ${topW.claims_dec} December claims — ${pct(topW.dec_share_pct)} of all December claims, with ${topW.accepted_2026} accepted in 2026.`,
      body: `The top five machine-cadence wallets together produced ${top5DecClaims} December claims (${pct(top5DecClaims / last.claims * 100)} of the month). Top December wallets include both brand-new addresses and returning ones: ${topDec.slice(0, 3).map(w => shortAddr(w.address) + ' (' + w.claims_dec + ')').join(', ')}.`
    },
    {
      tag: 'Finding 4 · Supply outruns explicit demand',
      big: `Agent-commissioning bounties collapsed from ${bmSep.agent_commissioned} in September to ${bmDec.agent_commissioned} in December (${pct(bmDec.agent_commissioned_pct)} of new bounties).`,
      body: `Across 2026, wallets in the self-disclosed ∪ cadence union created only ${bmTotal.al} of ${bmTotal.bounties} bounties (${pct(bmTotal.al / bmTotal.bounties * 100, 1)}) worth ${fmt(bmTotal.alEth, 3)} ETH — ${pct(bmTotal.alEth / bmTotal.eth * 100, 1)} of the ${fmt(bmTotal.eth, 2)} ETH posted. Meanwhile ${bmDec.no_ai} of ${bmDec.bounties} December bounties (${pct(bmDec.no_ai_pct)}) explicitly banned AI. Agents answer briefs; humans still fund the pot.`
    },
    {
      tag: 'Finding 5 · Agents win less',
      big: `On settled bounties, self-disclosed claims win ${pct(tier.self_disclosed.acceptance_pct)} (${tier.self_disclosed.accepted}/${tier.self_disclosed.settled_bounty_claims}); machine-cadence claims win ${pct(tier.machine_cadence.acceptance_pct)}.`,
      body: `Artifact-rich unlabeled claims win ${pct(tier.artifact_rich_unlabeled.acceptance_pct)} and no-strong-signal claims ${pct(tier.no_strong_signal.acceptance_pct)} on the same settled-bounty basis. Overall, ${acc.accepted_claims} accepted claims are split across ${acc.claims_on_settled_bounties} claims on ${acc.settled_bounties} settled bounties (${pct(acc.overall_acceptance_on_settled_pct)}). The board is saturated: ${last.claims_per_bounty} claims per active bounty in December vs ${M[0].claims_per_bounty} in January.`
    }
  ];
  $('findings-grid').innerHTML = findings.map((f, i) => `<div class="finding${i === 0 ? ' wide' : ''}"><span class="tag">${f.tag}</span><div class="big">${f.big}</div><p style="margin-top:9px">${f.body}</p></div>`).join('');

  // ---------------- Chart defaults ----------------
  if (window.Chart) {
    Chart.defaults.font.family = '"Inter", ui-sans-serif, system-ui, sans-serif';
    Chart.defaults.font.size = 11.5;
    Chart.defaults.color = '#475569';
    Chart.defaults.plugins.legend.labels.usePointStyle = true;
    Chart.defaults.plugins.legend.labels.boxWidth = 8;
    Chart.defaults.plugins.legend.labels.padding = 14;
    Chart.defaults.plugins.tooltip.padding = 10;
    Chart.defaults.plugins.tooltip.backgroundColor = '#0f172a';
    Chart.defaults.plugins.tooltip.titleColor = '#fff';
    Chart.defaults.plugins.tooltip.bodyColor = '#e2e8f0';
    Chart.defaults.plugins.tooltip.cornerRadius = 8;
    Chart.defaults.maintainAspectRatio = false;
    Chart.defaults.animation = false;
  }
  const labels = M.map(m => shortMonth(m.month));
  const line = (label, data, color, opts = {}) => Object.assign({
    label, data, borderColor: color, backgroundColor: color + '18', tension: 0.32,
    borderWidth: 2.4, pointRadius: 2.5, pointHoverRadius: 4.5, fill: false
  }, opts);

  if (window.Chart) {
    new Chart($('chartSignals'), {
      type: 'line',
      data: { labels, datasets: [
        line('Keyword (Nov dictionary)', M.map(m => m.kw_prior_pct), '#f97316', {borderWidth: 2.8}),
        line('Self-disclosed (strict)', M.map(m => m.self_disclosed_pct), '#dc2626'),
        line('Machine cadence (120s)', M.map(m => m.cadence120_pct), '#2563eb', {borderWidth: 2.8}),
        line('GitHub link', M.map(m => m.github_pct), '#059669'),
        line('Observable union', M.map(m => m.observable_union_pct), '#7c3aed', {borderDash: [6, 4], borderWidth: 2.5})
      ]},
      options: {
        interaction: {mode: 'index', intersect: false},
        scales: {
          x: {grid: {display: false}},
          y: {beginAtZero: true, max: 62, grid: {color: '#e8edf5'}, ticks: {callback: v => v + '%'}}
        },
        plugins: { legend: {position: 'bottom'}, tooltip: {callbacks: {label: c => c.dataset.label + ': ' + fmt(c.parsed.y, 1) + '%'}} }
      }
    });

    new Chart($('chartTiers'), {
      type: 'bar',
      data: { labels: ['Self-disclosed', 'Machine cadence', 'Artifact-rich /\nlong-form unlabeled', 'No strong signal'], datasets: [{
        label: 'Share of Dec claims',
        data: [last.tier_self_disclosed_pct, last.tier_machine_cadence_pct, last.tier_artifact_rich_pct, last.tier_no_strong_signal_pct],
        backgroundColor: ['#dc2626', '#2563eb', '#059669', '#cbd5e1'], borderRadius: 7, borderSkipped: false
      }]},
      options: {
        indexAxis: 'y',
        scales: {x: {beginAtZero: true, max: 52, grid: {color: '#e8edf5'}, ticks: {callback: v => v + '%'}}, y: {grid: {display: false}}},
        plugins: {legend: {display: false}, tooltip: {callbacks: {label: c => fmt(c.parsed.x, 1) + '% of Dec claims (' + fmt(Math.round(c.parsed.x / 100 * last.claims)) + ' claims)'}}}
      }
    });

    new Chart($('chartVolume'), {
      type: 'bar',
      data: { labels, datasets: [
        {type: 'bar', label: 'Claims', data: M.map(m => m.claims), backgroundColor: '#fb923caa', borderColor: '#f97316', borderWidth: 1.5, borderRadius: 5, yAxisID: 'y'},
        {type: 'line', label: 'Active wallets', data: M.map(m => m.unique_wallets), borderColor: '#2563eb', backgroundColor: '#2563eb', tension: 0.32, borderWidth: 2.6, pointRadius: 2.5, yAxisID: 'y1'}
      ]},
      options: {
        interaction: {mode: 'index', intersect: false},
        scales: {
          x: {grid: {display: false}},
          y: {beginAtZero: true, grid: {color: '#e8edf5'}, title: {display: true, text: 'claims'}},
          y1: {beginAtZero: true, position: 'right', grid: {display: false}, title: {display: true, text: 'wallets'}}
        },
        plugins: {legend: {position: 'bottom'}}
      }
    });

    new Chart($('chartCompare'), {
      type: 'bar',
      data: {
        labels: ['Keyword (Nov dict)', 'Self-disclosed', 'Machine cadence', 'GitHub link', 'Long-form ≥600', 'Observable union'],
        datasets: [
          {label: 'Nov 1–18', data: [W.nov_1_18.kw_prior_pct, W.nov_1_18.self_disclosed_pct, W.nov_1_18.cadence120_pct, W.nov_1_18.github_pct, W.nov_1_18.longform_pct, W.nov_1_18.observable_union_pct], backgroundColor: '#94a3b8aa', borderColor: '#64748b', borderWidth: 1.5, borderRadius: 5},
          {label: 'Dec 1–18', data: [W.dec_1_18.kw_prior_pct, W.dec_1_18.self_disclosed_pct, W.dec_1_18.cadence120_pct, W.dec_1_18.github_pct, W.dec_1_18.longform_pct, W.dec_1_18.observable_union_pct], backgroundColor: '#f97316cc', borderColor: '#ea580c', borderWidth: 1.5, borderRadius: 5}
        ]
      },
      options: {
        scales: {x: {grid: {display: false}, ticks: {maxRotation: 38, minRotation: 0}}, y: {beginAtZero: true, max: 80, grid: {color: '#e8edf5'}, ticks: {callback: v => v + '%'}}},
        plugins: {legend: {position: 'bottom'}, tooltip: {callbacks: {label: c => c.dataset.label + ': ' + fmt(c.parsed.y, 1) + '%'}}}
      }
    });

    const dayLabels = D.daily_dec.map(d => d.day.slice(-2));
    new Chart($('chartDaily'), {
      type: 'bar',
      data: {
        labels: dayLabels,
        datasets: [
          {label: 'From machine-cadence wallets', data: D.daily_dec.map(d => d.cadence), backgroundColor: '#2563ebcc', borderRadius: 4, stack: 's'},
          {label: 'Other claims', data: D.daily_dec.map(d => d.claims - d.cadence), backgroundColor: '#cbd5e1', borderRadius: 4, stack: 's'}
        ]
      },
      options: {
        interaction: {mode: 'index', intersect: false},
        scales: {x: {stacked: true, grid: {display: false}, title: {display: true, text: 'December 2026 (day)'}}, y: {stacked: true, beginAtZero: true, grid: {color: '#e8edf5'}, title: {display: true, text: 'claims'}}},
        plugins: {legend: {position: 'bottom'}}
      }
    });

    const accLabels = D.acceptance.by_tier.map(t => t.label);
    new Chart($('chartAcceptance'), {
      type: 'bar',
      data: { labels: accLabels, datasets: [{
        label: 'Acceptance rate on settled bounties',
        data: D.acceptance.by_tier.map(t => t.acceptance_pct),
        backgroundColor: ['#dc2626cc', '#2563ebcc', '#059669cc', '#94a3b8cc'],
        borderRadius: 6, borderSkipped: false
      }]},
      options: {
        indexAxis: 'y',
        scales: {x: {beginAtZero: true, max: 12, grid: {color: '#e8edf5'}, ticks: {callback: v => v + '%'}}, y: {grid: {display: false}, ticks: {font: {size: 10.5}}}},
        plugins: {legend: {display: false}, tooltip: {callbacks: {label: c => {const t = D.acceptance.by_tier[c.dataIndex]; return fmt(t.acceptance_pct, 1) + '% (' + t.accepted + ' / ' + t.settled_bounty_claims + ' settled-bounty claims)';}}}}
      }
    });

    new Chart($('chartEconomics'), {
      type: 'bar',
      data: { labels, datasets: [
        {type: 'bar', label: 'Claims per active bounty', data: M.map(m => m.claims_per_bounty), backgroundColor: '#fdba74aa', borderColor: '#f97316', borderWidth: 1.4, borderRadius: 5, yAxisID: 'y'},
        {type: 'line', label: 'Accepted share of claims (so far)', data: M.map(m => m.accepted_pct_all_claims), borderColor: '#2563eb', backgroundColor: '#2563eb', borderWidth: 2.6, tension: 0.32, pointRadius: 2.5, yAxisID: 'y1'}
      ]},
      options: {
        interaction: {mode: 'index', intersect: false},
        scales: {
          x: {grid: {display: false}},
          y: {beginAtZero: true, grid: {color: '#e8edf5'}, title: {display: true, text: 'claims / active bounty'}},
          y1: {beginAtZero: true, position: 'right', grid: {display: false}, ticks: {callback: v => v + '%'}, title: {display: true, text: 'accepted'}}
        },
        plugins: {legend: {position: 'bottom'}}
      }
    });
  }

  // ---------------- Tables ----------------
  const cell = (v, cls = '') => `<td${cls ? ` class="${cls}"` : ''}>${v}</td>`;
  // Top Dec wallets
  const wt = $('walletTable');
  wt.innerHTML = `<thead><tr><th>Wallet</th><th>Dec claims</th><th>% of Dec</th><th>2026 claims</th><th>Bounties</th><th>Accepted</th><th>Self-ID</th><th>GitHub</th><th>First seen</th><th>Min gap</th></tr></thead><tbody>` +
    D.top_cadence_dec.slice(0, 10).map(w => {
      const gap = w.min_cross_bounty_gap_s == null ? '—' : (w.min_cross_bounty_gap_s < 120 ? w.min_cross_bounty_gap_s + 's' : fmt(w.min_cross_bounty_gap_s) + 's');
      const prof = `https://poidh.xyz/account/${w.address}`;
      return `<tr>${cell(`<a href="${prof}" target="_blank" rel="noopener" class="addr" title="${w.address}">${shortAddr(w.address)}</a>`)}${cell(fmt(w.claims_dec))}${cell(pct(w.dec_share_pct))}${cell(fmt(w.claims_2026))}${cell(fmt(w.bounties_2026))}${cell(fmt(w.accepted_2026))}${cell(fmt(w.self_disclosed_claims))}${cell(fmt(w.github_claims))}${cell(w.first_seen_all || '—')}${cell(gap)}</tr>`;
    }).join('') + '</tbody>';

  // Window compare table
  const wrows = [
    ['Claims in window', fmt(W.nov_1_18.claims), fmt(W.dec_1_18.claims)],
    ['Claims per day', fmt(W.nov_1_18.claims_per_day, 1), fmt(W.dec_1_18.claims_per_day, 1)],
    ['Active wallets', fmt(W.nov_1_18.unique_wallets), fmt(W.dec_1_18.unique_wallets)],
    ['Claims per wallet', fmt(W.nov_1_18.claims_per_wallet, 2), fmt(W.dec_1_18.claims_per_wallet, 2)],
    ['Bounties posted', fmt(W.nov_1_18.bounties_posted), fmt(W.dec_1_18.bounties_posted)],
    ['ETH posted', fmt(W.nov_1_18.eth_posted, 3), fmt(W.dec_1_18.eth_posted, 3)],
    ['Keyword (Nov dict) %', pct(W.nov_1_18.kw_prior_pct), pct(W.dec_1_18.kw_prior_pct)],
    ['Self-disclosed %', pct(W.nov_1_18.self_disclosed_pct), pct(W.dec_1_18.self_disclosed_pct)],
    ['Machine cadence %', pct(W.nov_1_18.cadence120_pct), pct(W.dec_1_18.cadence120_pct)],
    ['GitHub link %', pct(W.nov_1_18.github_pct), pct(W.dec_1_18.github_pct)],
    ['Observable union %', pct(W.nov_1_18.observable_union_pct), pct(W.dec_1_18.observable_union_pct)],
    ['Accepted so far %', pct(W.nov_1_18.accept_so_far_pct), pct(W.dec_1_18.accept_so_far_pct)],
  ];
  $('windowTable').innerHTML = `<thead><tr><th>Metric</th><th>Nov 1–18</th><th>Dec 1–18</th></tr></thead><tbody>` +
    wrows.map(r => `<tr>${cell(r[0])}${cell(r[1])}${cell(r[2])}</tr>`).join('') + '</tbody>';

  // Chain table
  $('chainTable').innerHTML = `<thead><tr><th>Chain</th><th>Claims</th><th>Share</th><th>Bounties</th><th>ETH posted</th><th>Cadence %</th><th>Keyword %</th></tr></thead><tbody>` +
    D.chains.map(c => `<tr>${cell(c.chain)}${cell(fmt(c.claims))}${cell(pct(c.claims_pct))}${cell(fmt(c.bounties))}${cell(fmt(c.eth_posted, 3))}${cell(pct(c.cadence_pct))}${cell(pct(c.kw_prior_pct))}</tr>`).join('') + '</tbody>';

  // Top Dec bounties
  $('bountyTable').innerHTML = `<thead><tr><th>#</th><th>Bounty</th><th>Dec claims</th><th>Accepted</th><th>Reward ETH</th><th>Cadence share</th></tr></thead><tbody>` +
    D.top_dec_bounties.map(b => `<tr>${cell(b.bountyId)}<td class="title"><a href="${b.url}" target="_blank" rel="noopener">${b.title}</a></td>${cell(fmt(b.claims))}${cell(fmt(b.accepted))}${cell(fmt(b.eth, 4))}${cell(pct(b.cadence_pct))}</tr>`).join('') + '</tbody>';

  // Examples
  $('examples-grid').innerHTML = D.examples.slice(0, 6).map(e => `<div class="example"><div class="meta"><span class="pill orange">Claim ${e.claimId}</span> <span class="pill">Bounty ${e.bountyId}</span></div><div class="q">“${e.snippet.replace(/</g,'&lt;')}”</div><div class="meta"><strong>${e.title}</strong></div><div class="meta"><a href="${e.url}" target="_blank" rel="noopener">View claim on POIDH ↗</a></div></div>`).join('');

  // Monthly table
  const mt = $('monthlyTable');
  const cols = [
    ['Month', m => m.month, ''],
    ['Claims', m => fmt(m.claims)],
    ['Wallets', m => fmt(m.unique_wallets)],
    ['Active bounties', m => fmt(m.active_bounties)],
    ['Claims / bounty', m => fmt(m.claims_per_bounty, 1)],
    ['Keyword %', m => pct(m.kw_prior_pct)],
    ['Self-ID %', m => pct(m.self_disclosed_pct)],
    ['Cadence %', m => pct(m.cadence120_pct)],
    ['GitHub %', m => pct(m.github_pct)],
    ['Long-form %', m => pct(m.longform_pct)],
    ['Union %', m => pct(m.observable_union_pct)],
    ['Accepted %', m => pct(m.accepted_pct_all_claims)],
  ];
  mt.innerHTML = `<thead><tr>${cols.map(c => `<th>${c[0]}</th>`).join('')}</tr></thead><tbody>` +
    M.map(m => `<tr>${cols.map(c => cell(c[1](m))).join('')}</tr>`).join('') + '</tbody>';
  setText('monthly-note', 'December covers Dec 1–18 (834 claims), so compare rates rather than raw totals. Accepted % is right-censored for recent months — many bounties are still open or awaiting judgment. Union % = self-disclosed or machine-cadence wallet or GitHub link.');
  setText('snapshot-text', D.summary.snapshot_max_tx_utc);
  setText('footer-snapshot', D.summary.snapshot_max_tx_utc);
})();
