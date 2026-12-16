"""Generate docs/index.html: a self-contained interactive static dashboard."""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

HTML_TEMPLATE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Embedded SW Job Tracker — Israel</title>
<style>
 :root {
   --bg: #0b1120; --panel: #111a2e; --panel-2: #17233b; --panel-hover: #1e2d4a;
   --border: #263554; --text: #f1f5f9; --muted: #94a3b8;
   --accent: #38bdf8; --accent-soft: rgba(56,189,248,.14);
   --green: #22c55e; --green-soft: rgba(34,197,94,.16);
   --amber: #f59e0b; --amber-soft: rgba(245,158,11,.16);
   --purple: #a855f7; --purple-soft: rgba(168,85,247,.16);
   --rose: #fb7185; --rose-soft: rgba(251,113,133,.15);
 }
 * { box-sizing: border-box; }
 body {
   margin: 0; font-family: Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
   background: var(--bg); color: var(--text); line-height: 1.5;
 }
 .wrap { max-width: 1400px; margin: 0 auto; padding: 1.5rem 1.5rem 4rem; }
 header {
   display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-end;
   gap: 1rem; padding-bottom: 1.25rem; border-bottom: 1px solid var(--border);
 }
 h1 { margin: 0; font-size: 1.6rem; font-weight: 700; letter-spacing: -0.02em; }
 .subtitle { color: var(--muted); font-size: .9rem; margin-top: .25rem; }
 .updated {
   background: var(--panel); border: 1px solid var(--border); padding: .45rem .85rem;
   border-radius: 999px; font-size: .82rem; color: var(--muted);
 }

 .kpis {
   display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
   gap: .9rem; margin: 1.25rem 0;
 }
 .kpi {
   background: var(--panel); border: 1px solid var(--border); border-radius: 12px;
   padding: .9rem 1.15rem;
 }
 .kpi .label { color: var(--muted); font-size: .76rem; text-transform: uppercase; letter-spacing: .05em; }
 .kpi .val { font-size: 1.7rem; font-weight: 700; margin-top: .15rem; }
 .kpi.green .val { color: var(--green); }
 .kpi.accent .val { color: var(--accent); }
 .kpi.amber .val { color: var(--amber); }
 .kpi.purple .val { color: #d8b4fe; }

 .toolbar {
   background: var(--panel); border: 1px solid var(--border); border-radius: 12px;
   padding: .9rem 1rem; margin-bottom: 1.25rem; display: flex; flex-direction: column; gap: .75rem;
 }
 .toolbar-row {
   display: flex; flex-wrap: wrap; gap: .65rem; align-items: center; justify-content: space-between;
 }
 .tabs { display: flex; gap: .4rem; flex-wrap: wrap; }
 .tab, .pill {
   background: transparent; color: var(--muted); border: 1px solid var(--border);
   padding: .4rem .85rem; border-radius: 8px; cursor: pointer; font-size: .84rem; font-weight: 600;
   transition: all .15s;
 }
 .tab:hover, .pill:hover { color: var(--text); border-color: var(--accent); }
 .tab.active { background: var(--accent-soft); color: var(--accent); border-color: var(--accent); }
 .pills { display: flex; gap: .4rem; flex-wrap: wrap; align-items: center; }
 .pills-label { font-size: .76rem; color: var(--muted); text-transform: uppercase; letter-spacing: .05em; margin-right: .2rem; }
 .pill { border-radius: 999px; font-size: .78rem; padding: .3rem .75rem; }
 .pill.active { background: var(--purple-soft); color: #e9d5ff; border-color: var(--purple); }
 .controls { display: flex; gap: .6rem; flex-wrap: wrap; align-items: center; flex: 1; justify-content: flex-end; }
 input[type="search"], select {
   background: var(--bg); color: var(--text); border: 1px solid var(--border);
   padding: .48rem .8rem; border-radius: 8px; font-size: .86rem; outline: none;
 }
 input[type="search"] { min-width: 260px; flex: 1; max-width: 380px; }
 input[type="search"]:focus, select:focus { border-color: var(--accent); }

 .workspace {
   display: grid; grid-template-columns: minmax(320px, 420px) 1fr; gap: 1.1rem; align-items: start;
 }
 @media (max-width: 960px) {
   .workspace { grid-template-columns: 1fr; }
 }

 .panel-box {
   background: var(--panel); border: 1px solid var(--border); border-radius: 12px; overflow: hidden;
 }
 .panel-head {
   padding: .8rem 1rem; border-bottom: 1px solid var(--border); background: rgba(15,23,42,.45);
   display: flex; justify-content: space-between; align-items: center; gap: .5rem;
 }
 .panel-head h2 { margin: 0; font-size: .95rem; font-weight: 700; }
 .panel-meta { font-size: .78rem; color: var(--muted); }

 .company-grid {
   display: grid; grid-template-columns: repeat(auto-fill, minmax(175px, 1fr));
   gap: .65rem; padding: .85rem; max-height: 75vh; overflow-y: auto;
 }
 .comp-card {
   background: var(--panel-2); border: 1px solid var(--border); border-radius: 10px;
   padding: .75rem; cursor: pointer; transition: all .15s; text-align: left; color: var(--text);
   display: flex; flex-direction: column; gap: .45rem;
 }
 .comp-card:hover { background: var(--panel-hover); border-color: rgba(56,189,248,.5); transform: translateY(-1px); }
 .comp-card.active {
   background: var(--panel-hover); border-color: var(--accent);
   box-shadow: 0 0 0 1px var(--accent) inset;
 }
 .comp-top { display: flex; justify-content: space-between; align-items: center; gap: .5rem; }
 .monogram {
   position: relative; width: 36px; height: 36px; border-radius: 9px; display: inline-flex;
   align-items: center; justify-content: center; flex-shrink: 0; overflow: hidden;
 }
 .monogram svg { width: 18px; height: 18px; display: block; }
 .comp-logo {
   position: absolute; inset: 0; width: 100%; height: 100%; object-fit: contain;
   background: #fff; padding: 4px; border-radius: 9px;
 }
 .comp-score {
   font-size: .76rem; font-weight: 700; padding: .15rem .45rem; border-radius: 6px;
 }
 .comp-name { font-weight: 700; font-size: .9rem; line-height: 1.25; }
 .comp-sub { font-size: .75rem; color: var(--muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
 .comp-foot { display: flex; justify-content: space-between; align-items: center; font-size: .74rem; color: var(--muted); margin-top: auto; }
 .role-count { color: var(--accent); font-weight: 600; }

 .inspector-body { padding: .9rem; display: flex; flex-direction: column; gap: .85rem; max-height: 75vh; overflow-y: auto; }
 .role-card {
   background: var(--panel-2); border: 1px solid var(--border); border-radius: 10px;
   padding: 1rem; display: flex; flex-direction: column; gap: .65rem;
 }
 .role-head { display: flex; justify-content: space-between; align-items: flex-start; gap: .8rem; }
 .role-left { display: flex; gap: .75rem; align-items: flex-start; }
 .score {
   display: inline-flex; align-items: center; justify-content: center;
   min-width: 44px; height: 32px; padding: 0 .5rem; border-radius: 8px; font-weight: 700; font-size: .92rem; flex-shrink: 0;
 }
 .score.high, .comp-score.high { background: var(--green-soft); color: var(--green); border: 1px solid rgba(34,197,94,.35); }
 .score.mid, .comp-score.mid { background: var(--accent-soft); color: var(--accent); border: 1px solid rgba(56,189,248,.35); }
 .score.low, .comp-score.low { background: var(--amber-soft); color: var(--amber); border: 1px solid rgba(245,158,11,.35); }

 .job-title { color: var(--text); font-weight: 650; font-size: 1rem; text-decoration: none; line-height: 1.3; }
 .job-title:hover { color: var(--accent); text-decoration: underline; }
 .badges { display: flex; flex-wrap: wrap; gap: .35rem; margin-top: .25rem; align-items: center; }
 .badge-new {
   padding: .1rem .45rem; border-radius: 999px; font-size: .68rem; font-weight: 700;
   background: var(--green-soft); color: var(--green); border: 1px solid rgba(34,197,94,.4);
 }
 .badge-status {
   padding: .1rem .45rem; border-radius: 999px; font-size: .68rem; font-weight: 600;
   background: var(--amber-soft); color: var(--amber);
 }
 .badge-company {
   padding: .1rem .5rem; border-radius: 999px; font-size: .7rem; font-weight: 650;
   background: rgba(56,189,248,.12); color: var(--accent); border: 1px solid rgba(56,189,248,.28);
 }
 .role-meta { font-size: .82rem; color: var(--muted); }
 .chips { display: flex; flex-wrap: wrap; gap: .3rem; }
 .chip {
   font-size: .74rem; padding: .14rem .5rem; border-radius: 6px;
   background: rgba(148,163,184,.12); color: var(--muted); border: 1px solid rgba(148,163,184,.2);
 }
 .chip.skill { background: var(--accent-soft); color: var(--accent); border-color: rgba(56,189,248,.28); }
 .chip.title-kw { background: var(--purple-soft); color: #d8b4fe; border-color: rgba(168,85,247,.3); }

 .llm-box {
   font-size: .82rem; padding: .45rem .7rem; border-radius: 8px;
   background: rgba(168,85,247,.1); border: 1px solid rgba(168,85,247,.28); color: #e9d5ff;
 }
 .llm-box.no { background: var(--rose-soft); border-color: rgba(251,113,133,.3); color: #fecdd3; }

 .role-actions {
   display: flex; flex-wrap: wrap; gap: .55rem; align-items: center; justify-content: space-between;
   padding-top: .5rem; border-top: 1px solid rgba(38,53,84,.7);
 }
 .btn-group { display: flex; gap: .5rem; flex-wrap: wrap; align-items: center; }
 .btn {
   display: inline-flex; align-items: center; gap: .3rem; padding: .38rem .75rem; border-radius: 7px;
   font-size: .82rem; font-weight: 600; text-decoration: none; cursor: pointer; transition: all .15s;
 }
 .btn-primary {
   color: var(--accent); background: var(--accent-soft); border: 1px solid rgba(56,189,248,.35);
 }
 .btn-primary:hover { background: var(--accent); color: #0b1120; }
 .btn-pitch {
   color: #e9d5ff; background: var(--purple-soft); border: 1px solid rgba(168,85,247,.35);
 }
 .btn-pitch:hover { background: var(--purple); color: #fff; }
 .btn-dismiss {
   color: var(--muted); background: transparent; border: 1px solid var(--border);
 }
 .btn-dismiss:hover { color: var(--rose); border-color: rgba(251,113,133,.5); background: var(--rose-soft); }
 .btn-dismiss.restore { color: var(--green); border-color: rgba(34,197,94,.4); background: var(--green-soft); }
 .tracker-select {
   font-size: .8rem; padding: .34rem .6rem; border-radius: 7px; font-weight: 600;
 }
 .tracker-select[data-state="Saved"] { border-color: var(--accent); color: var(--accent); }
 .tracker-select[data-state="Applied"] { border-color: var(--green); color: var(--green); }
 .tracker-select[data-state="Interviewing"] { border-color: var(--purple); color: #d8b4fe; }

 .empty { text-align: center; padding: 2.5rem 1rem; color: var(--muted); font-size: .92rem; }

 /* Modal */
 .modal-backdrop {
   position: fixed; inset: 0; background: rgba(2,6,23,.75); backdrop-filter: blur(3px);
   display: none; align-items: center; justify-content: center; padding: 1rem; z-index: 50;
 }
 .modal-backdrop.open { display: flex; }
 .modal {
   background: var(--panel); border: 1px solid var(--border); border-radius: 14px;
   max-width: 680px; width: 100%; padding: 1.25rem; box-shadow: 0 24px 60px rgba(0,0,0,.55);
   display: flex; flex-direction: column; gap: .9rem;
 }
 .modal-head { display: flex; justify-content: space-between; align-items: center; gap: 1rem; }
 .modal-head h3 { margin: 0; font-size: 1.05rem; }
 .close-btn {
   background: transparent; border: 1px solid var(--border); color: var(--muted);
   border-radius: 7px; padding: .25rem .6rem; cursor: pointer; font-size: .9rem;
 }
 .close-btn:hover { color: var(--text); border-color: var(--accent); }
 textarea.pitch-text {
   width: 100%; min-height: 230px; background: var(--bg); color: var(--text);
   border: 1px solid var(--border); border-radius: 9px; padding: .85rem;
   font-family: inherit; font-size: .88rem; line-height: 1.55; resize: vertical;
 }
 .modal-foot { display: flex; justify-content: space-between; align-items: center; gap: .75rem; }
 .copy-status { font-size: .82rem; color: var(--green); font-weight: 600; }
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div>
      <h1>Embedded &amp; Real-Time Job Tracker</h1>
      <div class="subtitle">Tel Aviv &amp; Israel · C / C++ / RTOS / Firmware / Avionics · Mid-Level (3–6 yrs)</div>
    </div>
    <div class="updated">Last checked: <b>__UPDATED__</b></div>
  </header>

  <section class="kpis">
    <div class="kpi green"><div class="label">Strong Matches (≥50)</div><div class="val">__MATCH_COUNT__</div></div>
    <div class="kpi accent"><div class="label">New This Run</div><div class="val">__NEW_COUNT__</div></div>
    <div class="kpi amber"><div class="label">Borderline (30–49)</div><div class="val">__BORDER_COUNT__</div></div>
    <div class="kpi purple"><div class="label">Tracked (Saved / Applied)</div><div class="val" id="kpiTracked">0</div></div>
    <div class="kpi"><div class="label">Total Active Scanned</div><div class="val">__TOTAL_SCANNED__</div></div>
  </section>

  <div class="toolbar">
    <div class="toolbar-row">
      <div class="tabs" id="statusTabs">
        <button class="tab active" data-tab="all">All (__ALL_COUNT__)</button>
        <button class="tab" data-tab="match">Match (__MATCH_COUNT__)</button>
        <button class="tab" data-tab="borderline">Borderline (__BORDER_COUNT__)</button>
        <button class="tab" data-tab="tracked">Saved / Applied (<span id="tabTrackedCount">0</span>)</button>
        <button class="tab" data-tab="hidden">Hidden (<span id="tabHiddenCount">0</span>)</button>
      </div>
      <div class="controls">
        <select id="dateFilter" aria-label="Filter by date window">
          <option value="0">All Dates</option>
          <option value="1">Last 24 Hours</option>
          <option value="3">Last 3 Days</option>
          <option value="7">Last 7 Days</option>
          <option value="30">Last 30 Days</option>
        </select>
        <select id="expFilter" aria-label="Filter by experience">
          <option value="">All Experience</option>
          <option value="0-4">0–4 Years / Unspecified</option>
          <option value="5+">5+ Years</option>
        </select>
        <select id="sourceFilter" aria-label="Filter by ATS source">
          <option value="">All Sources</option>
        </select>
        <select id="sortSelect" aria-label="Sort roles">
          <option value="score_desc">Sort Roles: Highest Score</option>
          <option value="newest">Sort Roles: Newest First (Date)</option>
          <option value="exp_asc">Sort Roles: Lowest Experience</option>
          <option value="company_az">Sort Roles: Company (A–Z)</option>
        </select>
        <button class="pill" id="resetFiltersBtn" type="button" style="display:none">Reset Filters</button>
        <input type="search" id="q" placeholder="Search title, skill (VxWorks, RTOS, C++), company, city...">
      </div>
    </div>
    <div class="toolbar-row">
      <div class="pills" id="regionPills">
        <span class="pills-label">Region:</span>
        <button class="pill active" data-region="">All Regions</button>
        <button class="pill" data-region="north">North</button>
        <button class="pill" data-region="center">Center</button>
        <button class="pill" data-region="jerusalem">Jerusalem</button>
        <button class="pill" data-region="south">Rehovot / South</button>
      </div>
    </div>
    <div class="toolbar-row">
      <div class="pills" id="skillPills">
        <span class="pills-label">Skills:</span>
        <button class="pill" data-skill="cpp">C/C++</button>
        <button class="pill" data-skill="rtos">RTOS</button>
        <button class="pill" data-skill="linux">Embedded Linux</button>
        <button class="pill" data-skill="bsp">BSP / Drivers</button>
        <button class="pill" data-skill="net">TCP/IP &amp; UDP</button>
        <button class="pill" data-skill="hwsw">HW/SW Integration</button>
      </div>
      <span class="panel-meta" id="filterSummary"></span>
    </div>
  </div>

  <div class="workspace">
    <section class="panel-box">
      <div class="panel-head">
        <h2>Companies</h2>
        <div class="btn-group">
          <select id="companySortSelect" class="tracker-select" aria-label="Sort companies">
            <option value="top_score">Sort: Top Score</option>
            <option value="newest">Sort: Newest Role</option>
            <option value="most_roles">Sort: Most Roles</option>
            <option value="az">Sort: A–Z</option>
          </select>
          <span class="panel-meta" id="companyCountMeta">0 companies</span>
          <button class="pill" id="clearCompanyLeftBtn" type="button" style="display:none">All Companies</button>
        </div>
      </div>
      <div class="company-grid" id="companyGrid"></div>
    </section>

    <section class="panel-box">
      <div class="panel-head">
        <div class="btn-group">
          <span id="inspectorAvatar"></span>
          <h2 id="inspectorTitle">All Companies</h2>
        </div>
        <div class="btn-group">
          <span class="panel-meta" id="inspectorMeta"></span>
          <button class="pill" id="clearCompanyBtn" type="button" style="display:none">Clear Selection</button>
        </div>
      </div>
      <div class="inspector-body" id="inspectorBody"></div>
    </section>
  </div>
</div>

<div class="modal-backdrop" id="pitchModal" role="dialog" aria-modal="true" aria-labelledby="pitchModalTitle">
  <div class="modal">
    <div class="modal-head">
      <h3 id="pitchModalTitle">Tailored Outreach Pitch</h3>
      <button class="close-btn" id="closeModalBtn" type="button">✕</button>
    </div>
    <textarea class="pitch-text" id="pitchText"></textarea>
    <div class="modal-foot">
      <span class="copy-status" id="copyStatus"></span>
      <div class="btn-group">
        <button class="btn btn-primary" id="copyPitchBtn" type="button">Copy to Clipboard</button>
      </div>
    </div>
  </div>
</div>

<script id="jobs-data" type="application/json">__JOBS_JSON__</script>
<script>
(() => {
  const STORAGE_KEY = 'job_tracker_app_status_v1';
  const TRACKED_STATES = new Set(['Saved', 'Applied', 'Interviewing']);
  const ALL_STATES = ['Not Tracked', 'Saved', 'Applied', 'Interviewing'];
  const SKILL_RULES = {
    cpp: ['c++', 'c/c++', '(c)', 'in c', 'c software', 'c developer', 'c engineer'],
    rtos: ['rtos', 'vxworks', 'ucos', 'uc/os', 'freertos', 'real-time', 'real time', 'realtime'],
    linux: ['embedded linux', 'linux kernel', 'yocto', 'u-boot', 'bootloader', 'kernel', 'linux'],
    bsp: ['bsp', 'driver', 'drivers', 'hal', 'board bring-up', 'bring-up', 'bringup', 'device drivers', 'spi', 'i2c', 'uart', 'pcie'],
    net: ['tcp/ip', 'udp', 'ethernet', 'networking', 'network software', 'packet', 'rdma', 'mavlink'],
    hwsw: ['hw/sw', 'integration', 'hardware', 'fpga', 'jtag', 'oscilloscope', 'logic analyzer', 'silicon validation', 'post-silicon', 'pre-silicon', 'bare-metal']
  };
  const BADGE_COLORS = [
    ['rgba(56,189,248,.18)', '#38bdf8'],
    ['rgba(34,197,94,.18)', '#22c55e'],
    ['rgba(168,85,247,.20)', '#d8b4fe'],
    ['rgba(245,158,11,.18)', '#fbbf24'],
    ['rgba(251,113,133,.18)', '#fda4af']
  ];

  const GENERATED_AT_MS = Date.parse('__GENERATED_AT__') || Date.now();
  const jobs = JSON.parse(document.getElementById('jobs-data').textContent || '[]');
  let trackerState = {};
  try {
    trackerState = JSON.parse(localStorage.getItem(STORAGE_KEY) || '{}') || {};
  } catch (_) {
    trackerState = {};
  }

  let activeTab = 'all';
  let activeRegion = '';
  let activeSkills = new Set();
  let selectedCompany = null;

  (function populateSources() {
    const sel = document.getElementById('sourceFilter');
    const sources = [...new Set(jobs.map((j) => (j.source || '').toLowerCase()).filter(Boolean))].sort();
    for (const s of sources) {
      const opt = document.createElement('option');
      opt.value = s;
      opt.textContent = s.toUpperCase();
      sel.appendChild(opt);
    }
  })();

  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
  }[c]));

  function saveTracker() {
    try { localStorage.setItem(STORAGE_KEY, JSON.stringify(trackerState)); } catch (_) {}
  }

  function getStatus(fp) {
    return trackerState[fp] || 'Not Tracked';
  }

  const COMPANY_DOMAINS = {
    'apple israel': 'apple.com',
    'nvidia israel': 'nvidia.com',
    'intel israel': 'intel.com',
    'cisco israel': 'cisco.com',
    'johnson & johnson medtech': 'jnj.com',
    'applied materials israel': 'appliedmaterials.com',
    'kla israel': 'kla.com',
    'marvell israel': 'marvell.com',
    'cadence israel': 'cadence.com',
    'general motors israel': 'gm.com',
    'elbit systems': 'elbitsystems.com',
    'mobileye': 'mobileye.com',
    'bright machines': 'brightmachines.com',
    'wayve': 'wayve.ai',
    'arago': 'arago.ai',
    'augury': 'augury.com',
    'cato networks': 'catonetworks.com',
    'astera labs': 'asteralabs.com',
    'aitech systems': 'aitechsystems.com',
    'regulus cyber': 'regulus.com',
    'xtend': 'xtend.me',
    'airobotics': 'airoboticsdrones.com',
    'skana robotics': 'skanarobotics.com',
    'kela technologies': 'kela.io',
    'arbe robotics': 'arberobotics.com',
    'innoviz technologies': 'innoviz.tech',
    'ceva': 'ceva-ip.com',
    'nextsilicon': 'nextsilicon.com',
    'xsight labs': 'xsightlabs.com',
    'proteantecs': 'proteantecs.com',
    'samsung israel (sirc)': 'samsung.com',
    'wiliot': 'wiliot.com',
    'quantum machines': 'quantum-machines.co',
    'trieye': 'trieye.tech',
    'lumus': 'lumusvision.com',
    'imagry': 'imagry.co',
    'foretellix': 'foretellix.com',
    'percepto': 'percepto.co',
    'neureality': 'neureality.ai',
    'drivenets': 'drivenets.com',
    'ceragon networks': 'ceragon.com',
    'gilat satellite networks': 'gilat.com',
    'audiocodes': 'audiocodes.com',
    'allot': 'allot.com',
    'upstream security': 'upstream.auto',
    'paragon': 'paragon-cyber.com',
    'abra r&d': 'abra-it.com',
    'commit': 'comm-it.com'
  };
  const ATS_HOSTS = ['comeet.com', 'lever.co', 'ashbyhq.com', 'greenhouse.io', 'myworkdayjobs.com'];
  const FALLBACK_SVGS = {
    chip: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="6" y="6" width="12" height="12" rx="2"/><rect x="9" y="9" width="6" height="6"/><path d="M9 1v3M15 1v3M9 20v3M15 20v3M20 9h3M20 14h3M1 9h3M1 14h3"/></svg>',
    uav: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2L15 9l7 3-7 3-3 7-3-7-7-3 7-3z"/></svg>',
    radar: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="4"/><path d="M12 3v3M12 18v3M3 12h3M18 12h3"/></svg>',
    medtech: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 3h6v6h6v6h-6v6H9v-6H3V9h6z"/></svg>',
    code: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/></svg>'
  };

  function companyDomain(name, roles) {
    const key = (name || '').trim().toLowerCase();
    if (COMPANY_DOMAINS[key]) return COMPANY_DOMAINS[key];
    for (const r of roles || []) {
      try {
        const host = new URL(r.url).hostname.replace(/^www\./, '');
        if (host && !ATS_HOSTS.some((a) => host.endsWith(a))) return host;
      } catch (_) {}
    }
    return '';
  }

  function fallbackSvg(name, roles) {
    const text = `${name} ${(roles || []).slice(0, 3).map((r) => `${r.title} ${r.reasons}`).join(' ')}`.toLowerCase();
    if (/johnson|medtech|medical|surgical|biosense/.test(text)) return FALLBACK_SVGS.medtech;
    if (/elbit|airobotics|xtend|percepto|regulus|kela|gilat|aitech|uav|drone|avionics|flight|aerospace|satellite/.test(text)) return FALLBACK_SVGS.uav;
    if (/mobileye|wayve|arbe|innoviz|trieye|imagry|foretellix|skana|bright machines|autonom|radar|lidar|robot/.test(text)) return FALLBACK_SVGS.radar;
    if (/nvidia|intel|apple|marvell|cadence|kla|applied materials|ceva|nextsilicon|xsight|proteantecs|neureality|astera|samsung|wiliot|quantum|silicon|fpga|soc/.test(text)) return FALLBACK_SVGS.chip;
    return FALLBACK_SVGS.code;
  }

  function companyAvatarHtml(name, roles, bg, fg) {
    const domain = companyDomain(name, roles);
    const logoUrl = domain ? `https://www.google.com/s2/favicons?domain=${encodeURIComponent(domain)}&sz=64` : '';
    const img = logoUrl
      ? `<img class="comp-logo" src="${logoUrl}" alt="" loading="lazy" onload="if(this.naturalWidth<=16)this.remove()" onerror="this.remove()">`
      : '';
    return `<span class="monogram" style="background:${bg};color:${fg}">${fallbackSvg(name, roles)}${img}</span>`;
  }

  function colorFor(name) {
    let h = 0;
    for (let i = 0; i < name.length; i++) h = (h * 31 + name.charCodeAt(i)) >>> 0;
    return BADGE_COLORS[h % BADGE_COLORS.length];
  }

  function tierClass(score) {
    return score >= 70 ? 'high' : (score >= 50 ? 'mid' : 'low');
  }

  function matchesSkill(job, skillKey) {
    const terms = SKILL_RULES[skillKey] || [];
    const hay = (job.title + ' ' + job.reasons).toLowerCase();
    return terms.some((t) => hay.includes(t));
  }

  const REGION_RULES = {
    north: ['haifa', 'yokneam', 'tirat carmel', 'caesarea', 'migdal', 'karmi', 'carmiel', 'nazareth', 'north', 'afula', 'matam', 'akko', 'acre', 'qiryat', 'kiryat ata', 'nesher', 'tiberias', 'zichron'],
    center: ['tel aviv', 'ramat gan', 'givatayim', 'petah tikva', 'herzliya', 'ra\'anana', 'raanana', 'kfar saba', 'hod hasharon', 'holon', 'bnei brak', 'rishon', 'netanya', 'yehud', 'or yehuda', 'lod', 'airport city', 'center', 'sharon', 'rosh haayin', 'rosh ha-ayin', 'kiryat ono', 'bat yam', 'giv\'at'],
    jerusalem: ['jerusalem', 'modiin', 'modi\'in', 'beit shemesh'],
    south: ['rehovot', 'nes ziona', 'ness ziona', 'be\'er sheva', 'beersheba', 'beer sheva', 'ashdod', 'ashkelon', 'south', 'omer', 'kiryat gat', 'eilat']
  };

  function matchesRegion(job, region) {
    if (!region) return true;
    const loc = (job.location || '').toLowerCase();
    const terms = REGION_RULES[region] || [];
    return terms.some((t) => loc.includes(t));
  }

  function updateTrackedKpis() {
    const trackedCount = jobs.filter((j) => TRACKED_STATES.has(getStatus(j.fingerprint))).length;
    const hiddenCount = jobs.filter((j) => getStatus(j.fingerprint) === 'Hidden').length;
    document.getElementById('kpiTracked').textContent = trackedCount;
    document.getElementById('tabTrackedCount').textContent = trackedCount;
    document.getElementById('tabHiddenCount').textContent = hiddenCount;
  }

  function jobDateMs(job) {
    const raw = job.posted_at || job.first_seen || job.last_seen || '';
    const ms = Date.parse(raw);
    return Number.isFinite(ms) ? ms : 0;
  }

  function requiredYears(job) {
    const m = /(\d+)\s*yrs required/i.exec(job.reasons || '');
    return m ? parseInt(m[1], 10) : null;
  }

  function filteredJobs() {
    const q = document.getElementById('q').value.trim().toLowerCase();
    const src = document.getElementById('sourceFilter').value;
    const days = parseInt(document.getElementById('dateFilter').value || '0', 10) || 0;
    const exp = document.getElementById('expFilter').value;
    const cutoffMs = days ? (GENERATED_AT_MS - days * 86400000) : 0;
    return jobs.filter((j) => {
      const appSt = getStatus(j.fingerprint);
      const isHidden = appSt === 'Hidden';
      if (activeTab === 'hidden') {
        if (!isHidden) return false;
      } else {
        if (isHidden) return false;
        if (activeTab === 'match' && j.status !== 'match') return false;
        if (activeTab === 'borderline' && j.status !== 'borderline') return false;
        if (activeTab === 'tracked' && !TRACKED_STATES.has(appSt)) return false;
      }
      if (src && (j.source || '').toLowerCase() !== src) return false;
      if (cutoffMs && jobDateMs(j) < cutoffMs) return false;
      if (exp) {
        const yrs = requiredYears(j);
        if (exp === '0-4' && yrs !== null && yrs > 4) return false;
        if (exp === '5+' && (yrs === null || yrs < 5)) return false;
      }
      if (!matchesRegion(j, activeRegion)) return false;
      for (const sk of activeSkills) {
        if (!matchesSkill(j, sk)) return false;
      }
      if (q) {
        const hay = `${j.title} ${j.company} ${j.location} ${j.reasons} ${j.llm_verdict} ${j.source}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
  }

  function sortRoles(list) {
    const mode = document.getElementById('sortSelect').value;
    const arr = [...list];
    arr.sort((a, b) => {
      if (mode === 'newest') return (jobDateMs(b) - jobDateMs(a)) || (b.score - a.score);
      if (mode === 'exp_asc') {
        const ya = requiredYears(a);
        const yb = requiredYears(b);
        const ka = ya === null ? 0 : ya;
        const kb = yb === null ? 0 : yb;
        return (ka - kb) || (b.score - a.score);
      }
      if (mode === 'company_az') return (a.company || '').localeCompare(b.company || '') || (b.score - a.score);
      return (b.score - a.score) || (jobDateMs(b) - jobDateMs(a));
    });
    return arr;
  }

  function groupCompanies(list) {
    const map = new Map();
    for (const j of list) {
      const c = j.company || 'Unknown';
      if (!map.has(c)) map.set(c, []);
      map.get(c).push(j);
    }
    const groups = [];
    for (const [company, roles] of map.entries()) {
      roles.sort((a, b) => b.score - a.score);
      const topScore = roles[0]?.score || 0;
      const newestMs = Math.max(...roles.map(jobDateMs));
      const locs = [...new Set(roles.map((r) => r.location).filter(Boolean))];
      const sources = [...new Set(roles.map((r) => (r.source || '').toUpperCase()).filter(Boolean))];
      groups.push({
        company,
        roles,
        topScore,
        newestMs,
        locSummary: locs.slice(0, 2).join(' · ') || 'Israel',
        sourceSummary: sources.join(', ')
      });
    }
    const cMode = document.getElementById('companySortSelect').value;
    groups.sort((a, b) => {
      if (cMode === 'newest') return (b.newestMs - a.newestMs) || (b.topScore - a.topScore);
      if (cMode === 'most_roles') return (b.roles.length - a.roles.length) || (b.topScore - a.topScore);
      if (cMode === 'az') return a.company.localeCompare(b.company);
      return (b.topScore - a.topScore) || (b.roles.length - a.roles.length) || a.company.localeCompare(b.company);
    });
    return groups;
  }

  function renderChips(reasons) {
    const out = [];
    for (const part of (reasons || '').split('; ')) {
      if (part.startsWith('title: ')) {
        for (const kw of part.slice(7).split(', ')) {
          if (kw) out.push(`<span class="chip title-kw">${esc(kw)}</span>`);
        }
      } else if (part.startsWith('skills: ')) {
        for (const kw of part.slice(8).split(', ')) {
          if (kw) out.push(`<span class="chip skill">${esc(kw)}</span>`);
        }
      } else if (part) {
        out.push(`<span class="chip">${esc(part)}</span>`);
      }
    }
    return out.join('');
  }

  function renderRoleCard(j) {
    const appSt = getStatus(j.fingerprint);
    const newBadge = j.is_new ? '<span class="badge-new">NEW</span>' : '';
    const borderBadge = j.status === 'borderline' ? '<span class="badge-status">BORDERLINE</span>' : '';
    const llmHtml = j.llm_verdict
      ? `<div class="llm-box ${j.llm_verdict.startsWith('no') ? 'no' : ''}"><b>Gemini verdict:</b> ${esc(j.llm_verdict)}</div>`
      : '';
    const opts = ALL_STATES.map((st) => `<option value="${st}"${st === appSt ? ' selected' : ''}>${st}</option>`).join('');
    const isHidden = appSt === 'Hidden';
    const dismissBtn = isHidden
      ? `<button class="btn btn-dismiss restore" type="button" data-dismiss-fp="${esc(j.fingerprint)}">Restore</button>`
      : `<button class="btn btn-dismiss" type="button" data-dismiss-fp="${esc(j.fingerprint)}">Hide</button>`;
    return `
      <article class="role-card">
        <div class="role-head">
          <div class="role-left">
            <span class="score ${tierClass(j.score)}">${j.score}</span>
            <div>
              <a class="job-title" href="${esc(j.url)}" target="_blank" rel="noopener">${esc(j.title)}</a>
              <div class="badges">
                <span class="badge-company">${esc(j.company)}</span>${newBadge}${borderBadge}
                <span class="role-meta">${esc(j.location || 'Israel')} · ${esc((j.first_seen || '').slice(0, 10))} · ${esc((j.source || '').toUpperCase())}</span>
              </div>
            </div>
          </div>
        </div>
        <div class="chips">${renderChips(j.reasons)}</div>
        ${llmHtml}
        <div class="role-actions">
          <div class="btn-group">
            <a class="btn btn-primary" href="${esc(j.url)}" target="_blank" rel="noopener">Open Posting ↗</a>
            <button class="btn btn-pitch" type="button" data-pitch-id="${esc(j.id)}">Tailor Pitch</button>
            ${dismissBtn}
          </div>
          <select class="tracker-select" data-fp="${esc(j.fingerprint)}" data-state="${esc(appSt)}" aria-label="Application status">
            ${opts}
          </select>
        </div>
      </article>`;
  }

  function openPitchModal(job) {
    const pitch = [
      `Hi ${job.company} Hiring Team,`,
      '',
      `I am reaching out regarding the ${job.title} position at ${job.company}.`,
      '',
      'I am an Embedded & Real-Time Software Engineer (B.Sc. Computer Science, 4+ years of experience at Elbit Systems) specializing in C/C++, RTOS (VxWorks, uC/OS), and Embedded Linux / BSP development for mission-critical UAV Ground Control Stations:',
      '• C/C++ RTOS & BSP: 4+ years building deterministic real-time firmware, low-level drivers, and hardware/software integration.',
      '• Tooling & Debugging: Built a custom C# memory inspection tool that cut low-level debugging and integration time by 50%.',
      '• Networking & Telemetry: Designed and optimized TCP/IP & UDP telemetry protocols under strict latency and reliability constraints.',
      '• Safety-Critical Standards: Experienced with DO-178C workflows, SRS/SDD/STD documentation, and lab bring-up.',
      '',
      `I would welcome the opportunity to discuss how my background aligns with the ${job.title} role.`,
      '',
      'Best regards,'
    ].join('\n');
    document.getElementById('pitchModalTitle').textContent = `Tailor Pitch — ${job.company} (${job.title})`;
    document.getElementById('pitchText').value = pitch;
    document.getElementById('copyStatus').textContent = '';
    document.getElementById('pitchModal').classList.add('open');
  }

  function render() {
    updateTrackedKpis();
    const hasExtraFilters = Boolean(
      document.getElementById('q').value.trim() ||
      document.getElementById('dateFilter').value !== '0' ||
      document.getElementById('expFilter').value ||
      document.getElementById('sourceFilter').value ||
      activeRegion || activeSkills.size || selectedCompany
    );
    document.getElementById('resetFiltersBtn').style.display = hasExtraFilters ? '' : 'none';
    const list = filteredJobs();
    const groups = groupCompanies(list);
    document.getElementById('filterSummary').textContent = `${list.length} role${list.length === 1 ? '' : 's'} shown`;
    document.getElementById('companyCountMeta').textContent = `${groups.length} compan${groups.length === 1 ? 'y' : 'ies'}`;

    const grid = document.getElementById('companyGrid');
    const clearBtn = document.getElementById('clearCompanyBtn');
    const clearLeftBtn = document.getElementById('clearCompanyLeftBtn');
    if (!groups.length) {
      selectedCompany = null;
      clearBtn.style.display = 'none';
      clearLeftBtn.style.display = 'none';
      document.getElementById('inspectorAvatar').innerHTML = '';
      grid.innerHTML = '<div class="empty" style="grid-column:1/-1">No companies match the active filters.</div>';
      document.getElementById('inspectorTitle').textContent = 'No matching roles';
      document.getElementById('inspectorMeta').textContent = '';
      document.getElementById('inspectorBody').innerHTML = '<div class="empty">Adjust search, status tab, or skill pills to view roles.</div>';
      return;
    }

    if (selectedCompany && !groups.some((g) => g.company === selectedCompany)) {
      selectedCompany = null;
    }

    grid.innerHTML = groups.map((g) => {
      const [bg, fg] = colorFor(g.company);
      const isActive = g.company === selectedCompany ? ' active' : '';
      return `
        <button class="comp-card${isActive}" type="button" data-company="${esc(g.company)}" aria-pressed="${g.company === selectedCompany}">
          <div class="comp-top">
            ${companyAvatarHtml(g.company, g.roles, bg, fg)}
            <span class="comp-score ${tierClass(g.topScore)}">${g.topScore}</span>
          </div>
          <div class="comp-name">${esc(g.company)}</div>
          <div class="comp-sub" title="${esc(g.locSummary)}">${esc(g.locSummary)}</div>
          <div class="comp-foot">
            <span class="role-count">${g.roles.length} role${g.roles.length === 1 ? '' : 's'}</span>
            <span>${esc(g.sourceSummary)}</span>
          </div>
        </button>`;
    }).join('');

    if (selectedCompany) {
      const activeGroup = groups.find((g) => g.company === selectedCompany);
      const [bg, fg] = colorFor(activeGroup.company);
      const sortedRoles = sortRoles(activeGroup.roles);
      clearBtn.style.display = '';
      clearLeftBtn.style.display = '';
      document.getElementById('inspectorAvatar').innerHTML = companyAvatarHtml(activeGroup.company, activeGroup.roles, bg, fg);
      document.getElementById('inspectorTitle').textContent = activeGroup.company;
      document.getElementById('inspectorMeta').textContent = `${sortedRoles.length} open role${sortedRoles.length === 1 ? '' : 's'} · ${activeGroup.locSummary}`;
      document.getElementById('inspectorBody').innerHTML = sortedRoles.map(renderRoleCard).join('');
    } else {
      clearBtn.style.display = 'none';
      clearLeftBtn.style.display = 'none';
      document.getElementById('inspectorAvatar').innerHTML = '';
      const sortedRoles = sortRoles(list);
      document.getElementById('inspectorTitle').textContent = 'All Companies';
      document.getElementById('inspectorMeta').textContent = `${sortedRoles.length} open role${sortedRoles.length === 1 ? '' : 's'} across ${groups.length} compan${groups.length === 1 ? 'y' : 'ies'}`;
      document.getElementById('inspectorBody').innerHTML = sortedRoles.map(renderRoleCard).join('');
    }
  }

  document.getElementById('statusTabs').addEventListener('click', (e) => {
    const btn = e.target.closest('.tab');
    if (!btn) return;
    activeTab = btn.dataset.tab;
    document.querySelectorAll('#statusTabs .tab').forEach((b) => b.classList.remove('active'));
    btn.classList.add('active');
    render();
  });

  document.getElementById('skillPills').addEventListener('click', (e) => {
    const pill = e.target.closest('.pill');
    if (!pill) return;
    const sk = pill.dataset.skill;
    if (activeSkills.has(sk)) {
      activeSkills.delete(sk);
      pill.classList.remove('active');
    } else {
      activeSkills.add(sk);
      pill.classList.add('active');
    }
    render();
  });

  document.getElementById('regionPills').addEventListener('click', (e) => {
    const pill = e.target.closest('.pill');
    if (!pill) return;
    activeRegion = pill.dataset.region || '';
    document.querySelectorAll('#regionPills .pill').forEach((p) => p.classList.remove('active'));
    pill.classList.add('active');
    render();
  });

  document.getElementById('q').addEventListener('input', render);
  document.getElementById('dateFilter').addEventListener('change', render);
  document.getElementById('expFilter').addEventListener('change', render);
  document.getElementById('sourceFilter').addEventListener('change', render);
  document.getElementById('sortSelect').addEventListener('change', render);
  document.getElementById('companySortSelect').addEventListener('change', (e) => {
    if (e.target.value === 'newest') {
      document.getElementById('sortSelect').value = 'newest';
    }
    render();
  });
  document.getElementById('resetFiltersBtn').addEventListener('click', () => {
    document.getElementById('q').value = '';
    document.getElementById('dateFilter').value = '0';
    document.getElementById('expFilter').value = '';
    document.getElementById('sourceFilter').value = '';
    activeRegion = '';
    activeSkills.clear();
    selectedCompany = null;
    document.querySelectorAll('#regionPills .pill').forEach((p, idx) => p.classList.toggle('active', idx === 0));
    document.querySelectorAll('#skillPills .pill').forEach((p) => p.classList.remove('active'));
    render();
  });

  document.getElementById('companyGrid').addEventListener('click', (e) => {
    const card = e.target.closest('.comp-card');
    if (!card) return;
    const comp = card.dataset.company;
    selectedCompany = selectedCompany === comp ? null : comp;
    render();
  });

  document.getElementById('clearCompanyBtn').addEventListener('click', () => {
    selectedCompany = null;
    render();
  });
  document.getElementById('clearCompanyLeftBtn').addEventListener('click', () => {
    selectedCompany = null;
    render();
  });

  document.getElementById('inspectorBody').addEventListener('change', (e) => {
    const sel = e.target.closest('.tracker-select');
    if (!sel) return;
    const fp = sel.dataset.fp;
    const val = sel.value;
    if (val === 'Not Tracked') delete trackerState[fp];
    else trackerState[fp] = val;
    sel.dataset.state = val;
    saveTracker();
    updateTrackedKpis();
    if (activeTab === 'tracked') render();
  });

  document.getElementById('inspectorBody').addEventListener('click', (e) => {
    const dismissBtn = e.target.closest('[data-dismiss-fp]');
    if (dismissBtn) {
      const fp = dismissBtn.dataset.dismissFp;
      if (getStatus(fp) === 'Hidden') delete trackerState[fp];
      else trackerState[fp] = 'Hidden';
      saveTracker();
      render();
      return;
    }
    const btn = e.target.closest('[data-pitch-id]');
    if (!btn) return;
    const job = jobs.find((j) => j.id === btn.dataset.pitchId);
    if (job) openPitchModal(job);
  });

  const modal = document.getElementById('pitchModal');
  document.getElementById('closeModalBtn').addEventListener('click', () => modal.classList.remove('open'));
  modal.addEventListener('click', (e) => {
    if (e.target === modal) modal.classList.remove('open');
  });
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') modal.classList.remove('open');
  });
  document.getElementById('copyPitchBtn').addEventListener('click', async () => {
    const text = document.getElementById('pitchText').value;
    try {
      await navigator.clipboard.writeText(text);
      document.getElementById('copyStatus').textContent = 'Copied to clipboard!';
    } catch (_) {
      document.getElementById('pitchText').select();
      document.execCommand('copy');
      document.getElementById('copyStatus').textContent = 'Copied!';
    }
  });

  render();
})();
</script>
</body>
</html>
"""


def _col(row, key: str, default=""):
    if isinstance(row, dict):
        return row.get(key, default)
    try:
        val = row[key]
        return default if val is None else val
    except (KeyError, IndexError):
        return default


def _serialize_job(row, new_ids: set[str]) -> dict:
    job_id = str(_col(row, "id", ""))
    return {
        "id": job_id,
        "fingerprint": str(_col(row, "fingerprint", job_id)),
        "source": str(_col(row, "source", "")),
        "company": str(_col(row, "company", "")),
        "title": str(_col(row, "title", "")),
        "location": str(_col(row, "location", "")),
        "url": str(_col(row, "url", "#")),
        "posted_at": str(_col(row, "posted_at", "")),
        "first_seen": str(_col(row, "first_seen", "")),
        "last_seen": str(_col(row, "last_seen", "")),
        "score": int(_col(row, "score", 0) or 0),
        "status": str(_col(row, "status", "match")),
        "reasons": str(_col(row, "reasons", "")),
        "llm_verdict": str(_col(row, "llm_verdict", "")),
        "is_new": job_id in new_ids,
    }


def render(matches, new_ids: set[str] | None = None, borderline=None, total_scanned: int = 0) -> str:
    new_ids = new_ids or set()
    borderline = list(borderline or [])
    matches = list(matches or [])
    all_items = matches + borderline
    payload = [_serialize_job(m, new_ids) for m in all_items]
    safe_json = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    out = HTML_TEMPLATE
    replacements = {
        "__UPDATED__": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "__GENERATED_AT__": datetime.now().astimezone().isoformat(),
        "__MATCH_COUNT__": str(len(matches)),
        "__NEW_COUNT__": str(len(new_ids)),
        "__BORDER_COUNT__": str(len(borderline)),
        "__ALL_COUNT__": str(len(all_items)),
        "__TOTAL_SCANNED__": str(total_scanned or len(all_items)),
        "__JOBS_JSON__": safe_json,
    }
    for key, val in replacements.items():
        out = out.replace(key, val)
    return out


def write(path: Path, matches, new_ids: set[str] | None = None, borderline=None, total_scanned: int = 0) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render(matches, new_ids, borderline, total_scanned), encoding="utf-8")
