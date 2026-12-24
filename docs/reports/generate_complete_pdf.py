"""Generate the complete Kisan AI Functionality, User Guide & Business Model PDF."""
from __future__ import annotations

from pathlib import Path
from playwright.sync_api import sync_playwright

OUT_DIR = Path(__file__).resolve().parent
HTML_PATH = OUT_DIR / "KISAN_AI_COMPLETE_GUIDE_AND_BUSINESS_MODEL.html"
PDF_PATH = OUT_DIR / "KISAN_AI_COMPLETE_GUIDE_AND_BUSINESS_MODEL.pdf"

HTML_CONTENT = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>Kisan AI — Complete Functionality, User Guide &amp; Business Model</title>
<style>
  @page {
    size: A4;
    margin: 18mm 15mm 18mm 15mm;
    @bottom-left {
      content: "Kisan AI · Local-First Agricultural Decision Support · Punjab, Pakistan";
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      font-size: 8pt;
      color: #65736A;
    }
    @bottom-right {
      content: "Page " counter(page) " of " counter(pages);
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      font-size: 8pt;
      color: #65736A;
    }
  }
  @page :first {
    margin: 0;
    @bottom-left { content: none; }
    @bottom-right { content: none; }
  }
  * { box-sizing: border-box; }
  body {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
    color: #1D2A23;
    background: #FFFFFF;
    line-height: 1.5;
    font-size: 9.8pt;
    margin: 0;
    padding: 0;
  }
  .cover {
    width: 210mm;
    height: 297mm;
    background: linear-gradient(155deg, #143E30 0%, #1E5440 58%, #2C6E52 100%);
    color: #F5F7F3;
    padding: 28mm 22mm 22mm 22mm;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    page-break-after: always;
  }
  .cover-badge {
    display: inline-block;
    background: rgba(193, 220, 145, 0.18);
    border: 1px solid #C1DC91;
    color: #C1DC91;
    padding: 6px 14px;
    border-radius: 999px;
    font-size: 8.5pt;
    font-weight: 700;
    letter-spacing: 0.12em;
    text-transform: uppercase;
  }
  .cover h1 {
    font-size: 38pt;
    line-height: 1.08;
    margin: 18px 0 14px;
    letter-spacing: -0.03em;
    color: #FFFFFF;
  }
  .cover .subtitle {
    font-size: 14.5pt;
    line-height: 1.45;
    color: #E2ECE0;
    max-width: 150mm;
    margin: 0 0 24px;
  }
  .cover-stats {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 12px;
    margin-top: 26px;
  }
  .cover-stat {
    background: rgba(255, 255, 255, 0.08);
    border: 1px solid rgba(255, 255, 255, 0.16);
    border-radius: 14px;
    padding: 14px 16px;
  }
  .cover-stat .num {
    font-size: 20pt;
    font-weight: 800;
    color: #C1DC91;
    margin-bottom: 2px;
  }
  .cover-stat .lbl {
    font-size: 8.5pt;
    color: #DCE6DA;
  }
  .cover-footer {
    border-top: 1px solid rgba(255, 255, 255, 0.22);
    padding-top: 14px;
    font-size: 8.8pt;
    color: #DCE6DA;
    display: flex;
    justify-content: space-between;
  }
  h2 {
    color: #143E30;
    font-size: 16pt;
    margin: 16px 0 8px;
    padding-bottom: 4px;
    border-bottom: 2px solid #C1DC91;
    letter-spacing: -0.02em;
    page-break-after: avoid;
  }
  h3 {
    color: #1E5440;
    font-size: 11.5pt;
    margin: 13px 0 5px;
    page-break-after: avoid;
  }
  p { margin: 0 0 7px; }
  ul, ol { margin: 4px 0 8px; padding-left: 18px; }
  li { margin-bottom: 3px; }
  code {
    font-family: "SF Mono", Menlo, Monaco, Consolas, monospace;
    font-size: 8.5pt;
    background: #EEF2EB;
    padding: 1px 4px;
    border-radius: 4px;
    color: #143E30;
  }
  pre {
    background: #143E30;
    color: #F5F7F3;
    padding: 10px 12px;
    border-radius: 8px;
    font-family: "SF Mono", Menlo, Monaco, Consolas, monospace;
    font-size: 8.2pt;
    line-height: 1.45;
    overflow-x: auto;
    margin: 6px 0 10px;
    page-break-inside: avoid;
  }
  table {
    width: 100%;
    border-collapse: collapse;
    margin: 7px 0 12px;
    font-size: 8.6pt;
    page-break-inside: auto;
  }
  thead { display: table-header-group; }
  tr { page-break-inside: avoid; }
  th {
    background: #143E30;
    color: #FFFFFF;
    text-align: left;
    padding: 6px 7px;
    font-weight: 650;
  }
  td {
    border-bottom: 1px solid #E1E7DF;
    padding: 5.5px 7px;
    vertical-align: top;
  }
  tbody tr:nth-child(even) { background: #F7FAF5; }
  .callout {
    background: #E8F0E3;
    border-left: 4px solid #143E30;
    border-radius: 0 8px 8px 0;
    padding: 9px 12px;
    margin: 8px 0 11px;
    font-size: 9pt;
    page-break-inside: avoid;
  }
  .warn {
    background: #FFF6E5;
    border-left: 4px solid #B7791F;
    border-radius: 0 8px 8px 0;
    padding: 9px 12px;
    margin: 8px 0 11px;
    font-size: 9pt;
    page-break-inside: avoid;
  }
  .grid-2 {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 10px;
    margin: 8px 0;
    page-break-inside: avoid;
  }
  .grid-3 {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 9px;
    margin: 8px 0;
    page-break-inside: avoid;
  }
  .card {
    background: #F5F7F3;
    border: 1px solid #DCE5D8;
    border-radius: 10px;
    padding: 9px 11px;
  }
  .card h4 {
    color: #143E30;
    font-size: 9.4pt;
    margin: 0 0 4px;
  }
  .card p, .card ul {
    font-size: 8.4pt;
    margin: 0;
    line-height: 1.4;
  }
  .pill {
    display: inline-block;
    font-size: 7.4pt;
    font-weight: 700;
    padding: 1.5px 6px;
    border-radius: 999px;
    white-space: nowrap;
  }
  .pill-ok { background: #E6F3E2; color: #20543D; }
  .pill-warn { background: #FEF3C7; color: #92400E; }
  .pill-no { background: #FEE2E2; color: #991B1B; }
  .page-break { page-break-before: always; }
</style>
</head>
<body>

<!-- ==================== COVER ==================== -->
<section class="cover">
  <div>
    <span class="cover-badge">🌿 Kisan AI · Complete Platform Blueprint</span>
    <h1>Kisan AI</h1>
    <p class="subtitle">
      Complete Functionality Guide, Step-by-Step User Manual, Security &amp; Voice Architecture,
      Open-Source Licensing Matrix, and Business Model for Climate-Informed Farming in Punjab, Pakistan.
    </p>
    <div class="cover-stats">
      <div class="cover-stat">
        <div class="num">M01–M11</div>
        <div class="lbl">Integrated Modules + D01–D05 Hardening</div>
      </div>
      <div class="cover-stat">
        <div class="num">3 Languages</div>
        <div class="lbl">English · اردو · پنجابی (Shahmukhi)</div>
      </div>
      <div class="cover-stat">
        <div class="num">543 Passed</div>
        <div class="lbl">Unit &amp; Integration Tests (0 Failed)</div>
      </div>
    </div>
  </div>

  <div>
    <div class="cover-stats" style="margin-bottom:20px;">
      <div class="cover-stat">
        <div class="num">3 Districts</div>
        <div class="lbl">Sheikhupura · Faisalabad · Bahawalpur</div>
      </div>
      <div class="cover-stat">
        <div class="num">20 Years</div>
        <div class="lbl">NASA POWER Historical Climate (2006–2025)</div>
      </div>
      <div class="cover-stat">
        <div class="num">Local-First</div>
        <div class="lbl">No Cloud Lock-in · Zero Mandatory Paid APIs</div>
      </div>
    </div>
    <div class="cover-footer">
      <div><strong>Target Hardware:</strong> Apple MacBook Air M4 · 16 GB RAM · Python 3.13.9</div>
      <div><strong>Version:</strong> Base Commit <code>5f0cfc3</code> + M11 (Dec 2026)</div>
    </div>
  </div>
</section>

<!-- ==================== 1. EXECUTIVE SUMMARY ==================== -->
<h2>1. Executive Summary &amp; Vision</h2>
<p>
  <strong>Kisan AI</strong> is a local-first, evidence-based agricultural decision-support platform designed for
  smallholder farmers, agricultural extension workers, and rural cooperatives in <strong>Punjab, Pakistan</strong>.
  Instead of generating opaque "AI guesses" or forcing farmers to pay for cloud subscriptions, Kisan AI combines
  validated farm profiles, 20-year historical climate records, sourced crop catalogs, transparent crop-rotation
  constraints, indicative farm economics, a grounded local <code>Qwen2.5:7b</code> explanation assistant,
  PDF reporting, and a multilingual voice accessibility foundation (Urdu &amp; Pakistani Punjabi Shahmukhi).
</p>

<div class="grid-3">
  <div class="card">
    <h4>🎯 The Problem</h4>
    <p>Smallholder farmers face erratic rainfall, rising input costs, low literacy barriers, and fragmented advice that lacks local transparency, privacy, or financial breakdown.</p>
  </div>
  <div class="card">
    <h4>💡 Our Solution</h4>
    <p>One unified Streamlit web application running locally on consumer hardware (M4 MacBook Air, 16 GB RAM) with strict evidence grounding, honest abstentions, and RTL Urdu/Punjabi UX.</p>
  </div>
  <div class="card">
    <h4>🛡️ Core Principles</h4>
    <p><strong>Evidence-first</strong> (no invented rankings), <strong>Privacy-first</strong> (owner-isolated SQLite, ephemeral audio), <strong>Offline-capable</strong> (local snapshots &amp; deterministic fallbacks).</p>
  </div>
</div>

<div class="callout">
  <strong>Scientific &amp; Honesty Boundary:</strong> Kisan AI supports exploration and structured planning. It does
  <em>not</em> claim to be a validated agronomic suitability predictor or guarantee yields/market prices. When evidence
  is incomplete or stale, the platform explicitly abstains and explains the missing prerequisites.
</div>

<h2>2. Complete Platform Functionality (M01–M11 &amp; D01–D05)</h2>
<table>
  <thead>
    <tr>
      <th style="width:10%;">Module</th>
      <th style="width:20%;">Capability</th>
      <th style="width:43%;">What It Does</th>
      <th style="width:27%;">Current Status</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><strong>M01</strong></td>
      <td>Overview &amp; Shell</td>
      <td>Local system readiness cards (SQLite, Ollama, model, Python runtime), pilot scope summary, EN/UR/PA language switcher, quick navigation grid.</td>
      <td><span class="pill pill-ok">Implemented &amp; Verified</span></td>
    </tr>
    <tr>
      <td><strong>M02</strong></td>
      <td>Farm Profile</td>
      <td>Create, edit, activate, and delete farm profiles (district, acres, previous crop, season, irrigation, soil texture, budget PKR, optional pH &amp; coordinates). Strict validation; persistent SQLite.</td>
      <td><span class="pill pill-ok">Implemented</span><br><small>1 pre-existing E2E UI lag at delete</small></td>
    </tr>
    <tr>
      <td><strong>M03</strong></td>
      <td>Crop Knowledge Base</td>
      <td>Offline evidence-traceable catalog for 6 crops (wheat, chickpea, mustard, rice, maize, mung bean) with registered sources, sowing windows, and global FAO caveats.</td>
      <td><span class="pill pill-ok">Implemented &amp; Verified</span></td>
    </tr>
    <tr>
      <td><strong>M04</strong></td>
      <td>Climate Intelligence</td>
      <td>2006–2025 NASA POWER daily historical observations (annual/monthly/Rabi/Kharif charts), offline verified district snapshots, and separate 7-day Open-Meteo forecast with consent gating.</td>
      <td><span class="pill pill-ok">Implemented &amp; Verified</span></td>
    </tr>
    <tr>
      <td><strong>M05</strong></td>
      <td>Crop Rotation</td>
      <td>Evidence-first crop comparison that preserves abstentions when scoring is unsupported, plus opt-in explicitly acknowledged hypothetical arithmetic scenario mode with SHA-256 freshness fingerprinting.</td>
      <td><span class="pill pill-ok">Implemented &amp; Verified</span></td>
    </tr>
    <tr>
      <td><strong>M06</strong></td>
      <td>Farm Economics</td>
      <td>Cultivated acreage, yield, price, budget, and 10 cost categories. Computes total cost, revenue, profit, ROI %, break-even price/yield, budget balance, and adverse/sensitivity scenarios.</td>
      <td><span class="pill pill-ok">Implemented &amp; Verified</span></td>
    </tr>
    <tr>
      <td><strong>M07</strong></td>
      <td>Grounded AI Assistant</td>
      <td>Local Ollama <code>qwen2.5:7b</code> assistant restricted to validated evidence contracts (<code>build_current_evidence()</code> &amp; <code>explain()</code>). Rejects private data/injections; deterministic offline fallback.</td>
      <td><span class="pill pill-ok">Implemented &amp; Verified</span></td>
    </tr>
    <tr>
      <td><strong>M08</strong></td>
      <td>Planning Dashboard</td>
      <td>Read-only consolidated view of current farm, climate, rotation, and economic evidence with explicit stale/missing prerequisite indicators.</td>
      <td><span class="pill pill-ok">Implemented &amp; Verified</span></td>
    </tr>
    <tr>
      <td><strong>M09</strong></td>
      <td>Farm PDF Report</td>
      <td>Playwright/Chromium PDF export in EN/UR/PA (Noto Nastaliq Urdu font bundled) that omits private farm names, exact coordinates, and internal IDs.</td>
      <td><span class="pill pill-ok">Implemented &amp; Verified</span></td>
    </tr>
    <tr>
      <td><strong>M10</strong></td>
      <td>Release Integration</td>
      <td>Cross-module packaging, runtime dependency classification, reproducible tests, and verification documentation.</td>
      <td><span class="pill pill-ok">Implemented &amp; Verified</span></td>
    </tr>
    <tr>
      <td><strong>D01–D05</strong></td>
      <td>Auth &amp; Hardening</td>
      <td>Schema v3 SQLite with user accounts, salted <code>scrypt</code> passwords, opaque SHA-256 session tokens, login lockout, per-user active farm isolation, per-user conversation history, assistant rate limiting, and loopback-hardened Streamlit config.</td>
      <td><span class="pill pill-ok">Implemented &amp; Verified</span></td>
    </tr>
    <tr>
      <td><strong>M11-A</strong></td>
      <td>Voice Foundation &amp; UI</td>
      <td>Mobile-first RTL Voice Assistant page, <code>st.audio_input</code> push-to-talk, playback/replay/retry/cancel, pure-Python WAV validator (silence/duration/size/PCM), owner isolation, duplicate guard, <code>KISAN_VOICE_ENABLED</code> flag.</td>
      <td><span class="pill pill-ok">Verified (94/100 internal)</span><br><small>Physical device pending</small></td>
    </tr>
    <tr>
      <td><strong>M11-B–E</strong></td>
      <td>ASR, TTS, Dialogue &amp; Orchestration</td>
      <td>Provider-independent ASR/TTS protocols, verified license registry, Urdu/Shahmukhi entity parser (acres/kanal/PKR/ambiguity), deterministic farm-profile state machine, and M02–M09 evidence orchestration.</td>
      <td><span class="pill pill-warn">Code Complete</span><br><small>Weights &amp; native audio pending</small></td>
    </tr>
  </tbody>
</table>

<!-- ==================== 3. HOW TO USE ==================== -->
<h2 class="page-break">3. How to Use Kisan AI — Step-by-Step Guide</h2>

<h3>3.1 Local Setup &amp; Startup</h3>
<pre># 1. Clone / open repository and activate the Python 3.13 ARM64 virtual environment
source .venv/bin/activate

# 2. (Optional) Start local Ollama with Qwen2.5 7B for generative explanations
ollama pull qwen2.5:7b

# 3. Launch Kisan AI (default: http://127.0.0.1:8501)
export KISAN_VOICE_ENABLED=true
python -m streamlit run app.py

# Disable voice page cleanly if desired:
export KISAN_VOICE_ENABLED=false</pre>

<h3>3.2 User Accounts &amp; Authentication</h3>
<ul>
  <li><strong>Self-registration (local demo default):</strong> Use the <em>Create account</em> tab on the sign-in screen (password ≥ 8 chars, stored with salted <code>scrypt</code> hashing).</li>
  <li><strong>CLI provisioning (recommended for shared/controlled deployments):</strong>
    <code>python scripts/manage_users.py create-user demo_farmer --display-name "Demo Farmer"</code></li>
  <li><strong>Lockout &amp; reset:</strong> 5 failed logins trigger a 15-minute lockout. Reset with <code>python scripts/manage_users.py reset-password &lt;username&gt;</code>.</li>
  <li><strong>Legacy migration:</strong> Inspect or claim v2 unowned profiles using <code>list-legacy-farms</code> / <code>claim-legacy-farms &lt;username&gt;</code>.</li>
</ul>

<h3>3.3 End-to-End Farming Workflow (All 9 Pages)</h3>
<table>
  <thead>
    <tr>
      <th style="width:18%;">Page</th>
      <th style="width:82%;">Step-by-Step Action</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><strong>1. Overview</strong></td>
      <td>Check local SQLite, Ollama, model, and Python readiness cards. Switch between English, اردو, and پنجابی in the sidebar.</td>
    </tr>
    <tr>
      <td><strong>2. Farm Profile</strong></td>
      <td>Click <strong>Create new farm</strong>. Enter label, pilot district (<em>Sheikhupura, Faisalabad, or Bahawalpur</em>), acreage, previous crop, next season (Rabi/Kharif), irrigation, soil texture, total seasonal budget (PKR), and optional soil pH / coordinates. Save and click <strong>Set as active</strong>.</td>
    </tr>
    <tr>
      <td><strong>3. Climate Intelligence</strong></td>
      <td>Enable <strong>Offline / cached-data-only mode</strong> and click <strong>Load historical data</strong> for instant verified 2006–2025 district snapshots. Explore annual, monthly, Rabi, and Kharif charts. When online, use <strong>Refresh 7-day forecast</strong> separately.</td>
    </tr>
    <tr>
      <td><strong>4. Crop Rotation</strong></td>
      <td>Select intended crop (e.g., Wheat) and run <strong>Evidence-first</strong> comparison. Inspect candidate facts, limitations, and why rankings abstain when evidence is insufficient. Expand the Crop Knowledge Library to inspect source citations.</td>
    </tr>
    <tr>
      <td><strong>5. Farm Economics</strong></td>
      <td>Enter cultivated acreage (≤ total farm area), expected yield, unit, selling price, budget, and cost categories. Click <strong>Calculate economics</strong> to review profit, ROI, break-even thresholds, budget balance, and adverse/sensitivity scenarios.</td>
    </tr>
    <tr>
      <td><strong>6. AI Farm Assistant</strong></td>
      <td>Requires current Farm, Climate, Rotation, and Economics evidence. Ask one focused question at a time (e.g., <em>"What is the historical rainfall?"</em> or <em>"تاریخی بارش کتنی ہے؟"</em>). Check whether output is labeled <em>generated</em> (validated local model) or <em>fallback</em> (deterministic evidence summary).</td>
    </tr>
    <tr>
      <td><strong>7. Voice Assistant</strong></td>
      <td>Choose spoken language (<strong>اردو</strong> or <strong>پنجابی شاہ مکھی</strong>). Tap the native microphone control to record, stop, listen back, confirm, retry, or cancel. Audio is validated in memory (WAV PCM, duration, size, silence) and never written to disk.</td>
    </tr>
    <tr>
      <td><strong>8. Planning Dashboard</strong></td>
      <td>Read-only consolidated snapshot verifying all module outputs are fresh and bound to the active farm. If stale warnings appear, rerun the highlighted module.</td>
    </tr>
    <tr>
      <td><strong>9. Farm Report</strong></td>
      <td>Select English, Urdu, or Punjabi, click <strong>Prepare PDF report</strong>, and download a privacy-scrubbed PDF report ready for sharing with extension workers or advisors.</td>
    </tr>
  </tbody>
</table>

<h3>3.4 Worked Synthetic Example (Wheat — 3.5 Acres, Sheikhupura)</h3>
<div class="grid-2">
  <div class="card">
    <h4>Illustrative Inputs (PKR / Acre)</h4>
    <ul>
      <li>Cultivated area: <strong>3.5 acres</strong> · Budget: <strong>300,000 PKR</strong></li>
      <li>Expected yield: <strong>35 maund/acre</strong> · Price: <strong>3,000 PKR/maund</strong></li>
      <li>Seed 8,000 · Fertilizer 20,000 · Irrigation 12,000</li>
      <li>Land prep 7,000 · Labour 8,000 · Protection 5,000</li>
      <li>Harvesting 10,000 · Transport 5,000 · Rent/Other 0</li>
    </ul>
  </div>
  <div class="card">
    <h4>Authoritative Calculated Outputs</h4>
    <ul>
      <li>Total cost: <strong>262,500 PKR</strong> (75,000 PKR/acre)</li>
      <li>Total production: <strong>122.5 maund</strong></li>
      <li>Gross revenue: <strong>367,500 PKR</strong></li>
      <li>Net profit: <strong>105,000 PKR</strong> (<strong>40% ROI</strong>)</li>
      <li>Break-even: <strong>2,142.86 PKR/maund</strong> · <strong>25 maund/acre</strong></li>
      <li>Budget balance: <strong>+37,500 PKR</strong> (indicative only)</li>
    </ul>
  </div>
</div>

<!-- ==================== 4. ARCHITECTURE & SECURITY ==================== -->
<h2 class="page-break">4. Security, Privacy &amp; Voice Architecture</h2>

<div class="grid-2">
  <div class="card">
    <h4>🔒 Authentication &amp; Multi-User Isolation (D01)</h4>
    <ul>
      <li>SQLite <strong>schema v3</strong> with <code>users</code>, <code>user_sessions</code>, <code>user_settings</code>, <code>user_conversations</code>, and <code>rate_limit_events</code>.</li>
      <li>Passwords hashed with OpenSSL <code>hashlib.scrypt</code> (unique 16-byte salt).</li>
      <li>Opaque session tokens stored only as SHA-256 digests; revoked on logout.</li>
      <li>Every farm query and active-farm pointer is strictly scoped to <code>owner_id</code>.</li>
      <li>Per-user sliding-window rate limiter (default: 20 assistant calls / 60 s).</li>
    </ul>
  </div>
  <div class="card">
    <h4>🎙️ Voice Privacy &amp; Safety (M11)</h4>
    <ul>
      <li><strong>Ephemeral audio:</strong> WAV bytes remain in memory only; never saved to disk or logged.</li>
      <li><strong>Owner purge:</strong> Switching user or logging out immediately clears <code>kisan_voice_state</code> and replay flags.</li>
      <li><strong>Duplicate guard:</strong> SHA-256 audio digest prevents accidental duplicate confirmations.</li>
      <li><strong>Bounded reads:</strong> Audio payloads capped at <code>VOICE_MAX_BYTES</code> (default 10 MB) and duration <code>0.4–60 s</code>.</li>
      <li><strong>Graceful degradation:</strong> App starts cleanly even when ML voice packages or microphones are absent.</li>
    </ul>
  </div>
</div>

<h3>4.1 Deployment Hardening (<code>.streamlit/config.toml</code>)</h3>
<ul>
  <li>Binds strictly to loopback <code>127.0.0.1:8501</code> (never exposed directly without TLS/auth proxy).</li>
  <li><code>enableXsrfProtection = true</code>, <code>enableCORS = true</code>, max upload size capped at <strong>5 MB</strong>, and internal stack traces hidden from clients.</li>
  <li>For external controlled demos, place behind <strong>Cloudflare Zero Trust Access</strong> (<code>cloudflared tunnel</code>) and set <code>KISAN_ALLOW_SELF_REGISTRATION=false</code>.</li>
</ul>

<!-- ==================== 5. BUSINESS MODEL ==================== -->
<h2>5. Business Model &amp; Sustainability Plan</h2>
<p>
  Kisan AI is intentionally built on open-source, local-first software with zero mandatory cloud API fees so that
  operating costs stay near zero during rural pilots and scale sustainably through institutional and ecosystem partnerships.
</p>

<h3>5.1 Business Model Canvas</h3>
<table>
  <thead>
    <tr>
      <th style="width:22%;">Canvas Block</th>
      <th style="width:78%;">Strategy for Punjab, Pakistan</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><strong>Customer Segments</strong></td>
      <td>
        <strong>1. Primary End-Users:</strong> Smallholder farmers (1–12.5 acres) in Punjab, including low-literacy Urdu and Punjabi (Shahmukhi) speakers.<br>
        <strong>2. Paying / Anchor Customers:</strong> Agricultural cooperatives, NGOs, university extension programs, provincial agriculture departments, microfinance institutions (MFIs), and agri-fintech lenders.
      </td>
    </tr>
    <tr>
      <td><strong>Value Propositions</strong></td>
      <td>
        <strong>For Farmers:</strong> Transparent cost/profit/break-even planning, 20-year local climate context, voice-first accessibility, and private records in their own language.<br>
        <strong>For Institutions:</strong> Audit-ready evidence contracts, zero hallucinated crop recommendations, privacy-scrubbed PDF reports, and low-cost offline deployment in rural areas.
      </td>
    </tr>
    <tr>
      <td><strong>Channels</strong></td>
      <td>Field extension officers &amp; Markaz hubs, farmer cooperatives, district agriculture offices, WhatsApp-shareable PDF reports, local NGO literacy programs, and mobile web browser links.</td>
    </tr>
    <tr>
      <td><strong>Customer Relationships</strong></td>
      <td>Assisted onboarding via extension workers, seasonal check-ins (pre-Rabi / pre-Kharif), community trust through transparent "why we abstain" explanations, and native-language voice feedback.</td>
    </tr>
    <tr>
      <td><strong>Revenue Streams</strong></td>
      <td>
        <strong>1. B2C Freemium (Core Free):</strong> Basic farm profile, climate snapshots, economics calculator, and offline assistant remain free for individual smallholders.<br>
        <strong>2. B2B / Cooperative SaaS:</strong> Per-officer or per-cooperative subscription for multi-farm dashboards, custom district datasets, and bulk PDF reporting.<br>
        <strong>3. B2G / NGO Grants &amp; Programs:</strong> Climate-adaptation program licensing, localization contracts, and impact-measurement deployments.<br>
        <strong>4. Institutional / MFI Integrations (Neutral):</strong> Paid risk-transparency API/report exports (strictly consent-based, privacy-scrubbed) for seasonal crop-loan underwriting — <em>never</em> hidden commissions on biased input recommendations.<br>
        <strong>5. Certified Training &amp; White-Label Deployments:</strong> Fee-based setup, agronomy rule-pack curation, and staff training for universities and agri-enterprises.
      </td>
    </tr>
    <tr>
      <td><strong>Key Resources</strong></td>
      <td>Validated crop &amp; climate datasets, local-first codebase (M01–M11), evidence-contract verification engine, Urdu/Shahmukhi UI &amp; voice localization assets, and agronomic advisor network.</td>
    </tr>
    <tr>
      <td><strong>Key Activities</strong></td>
      <td>Agronomy evidence curation, local climate snapshot updates, native-speaker voice QA, field pilot evaluation, security hardening, and institutional partner onboarding.</td>
    </tr>
    <tr>
      <td><strong>Key Partnerships</strong></td>
      <td>Punjab Agriculture Department / extension services, agricultural universities (e.g., UAF, LUMS), rural NGOs, meteorological/open-data providers (NASA POWER, Open-Meteo), and farmer cooperatives.</td>
    </tr>
    <tr>
      <td><strong>Cost Structure</strong></td>
      <td>
        <strong>Fixed / Core:</strong> Engineering &amp; agronomy curation, native-speaker recording &amp; QA sessions, legal/licensing review.<br>
        <strong>Variable (Near Zero Locally):</strong> Optional hosting for managed cooperative deployments, periodic offline snapshot refresh, and device support. <strong>No per-token cloud LLM fees</strong> when running local Ollama.
      </td>
    </tr>
  </tbody>
</table>

<h3>5.2 Phased Go-to-Market Roadmap</h3>
<div class="grid-3">
  <div class="card">
    <h4>Phase 1: Pilot (0–6 Months)</h4>
    <p>3 pilot districts (Sheikhupura, Faisalabad, Bahawalpur). 50–150 farmers via extension partner. Collect consented Urdu/Shahmukhi recordings, complete physical mobile QA, and validate agronomic usefulness.</p>
  </div>
  <div class="card">
    <h4>Phase 2: Cooperative Scale (6–18 Months)</h4>
    <p>Expand to 8–12 Punjab districts and 6+ additional crops with peer-reviewed local thresholds. Launch B2B cooperative subscriptions and optional managed cloud/edge deployment with strict tenant isolation.</p>
  </div>
  <div class="card">
    <h4>Phase 3: Institutional Platform (18–36 Months)</h4>
    <p>Province-wide multi-district coverage, commercial-licensed dynamic Urdu/Punjabi TTS, consent-based MFI/insurance reporting, and white-label deployments across South Asia.</p>
  </div>
</div>

<!-- ==================== 6. LICENSING, RISKS & QA ==================== -->
<h2 class="page-break">6. Open-Source Licensing, Risk Matrix &amp; QA Summary</h2>

<h3>6.1 Verified Model &amp; Component Licenses</h3>
<table>
  <thead>
    <tr>
      <th style="width:34%;">Component / Model</th>
      <th style="width:18%;">Purpose</th>
      <th style="width:15%;">License</th>
      <th style="width:13%;">Commercial?</th>
      <th style="width:20%;">Local Status</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><code>openai/whisper-small</code></td>
      <td>Urdu ASR</td>
      <td>Apache-2.0</td>
      <td><span class="pill pill-ok">Yes</span></td>
      <td>Weights not bundled (~466 MB)</td>
    </tr>
    <tr>
      <td><code>whisper.cpp</code> (<code>whisper-cli</code>)</td>
      <td>Fast local ASR runtime</td>
      <td>MIT</td>
      <td><span class="pill pill-ok">Yes</span></td>
      <td>Binary not installed yet</td>
    </tr>
    <tr>
      <td><code>Ghost3454/translynx-pakistani-punjabi-whisper-small</code></td>
      <td>Pakistani Punjabi (Shahmukhi) ASR</td>
      <td>Apache-2.0</td>
      <td><span class="pill pill-ok">Yes</span></td>
      <td>Native-speaker eval pending</td>
    </tr>
    <tr>
      <td><code>facebook/mms-tts-urd-script_arabic</code></td>
      <td>Urdu dynamic TTS</td>
      <td><strong>CC-BY-NC-4.0</strong></td>
      <td><span class="pill pill-no">NO (NC only)</span></td>
      <td>Research/demo only; not installed</td>
    </tr>
    <tr>
      <td><code>assets/voice/{ur,pa}/*.wav</code></td>
      <td>Prerecorded fallback prompts</td>
      <td>Consent required</td>
      <td><span class="pill pill-warn">Pending</span></td>
      <td>Awaiting native recordings</td>
    </tr>
    <tr>
      <td><code>Noto Nastaliq Urdu</code></td>
      <td>RTL PDF &amp; UI font</td>
      <td>SIL OFL</td>
      <td><span class="pill pill-ok">Yes</span></td>
      <td>Bundled in <code>assets/fonts/</code></td>
    </tr>
  </tbody>
</table>

<div class="warn">
  <strong>Licensing &amp; Script Warning:</strong> Commercial deployments must <strong>not</strong> bundle or serve
  <code>facebook/mms-tts-urd-script_arabic</code> (CC-BY-NC-4.0). Additionally, Eastern Punjabi <strong>Gurmukhi</strong>
  models must never be represented as Pakistani Punjabi <strong>Shahmukhi</strong> support.
</div>

<h3>6.2 Key Risks &amp; Mitigations</h3>
<table>
  <thead>
    <tr>
      <th style="width:22%;">Risk</th>
      <th style="width:12%;">Severity</th>
      <th style="width:66%;">Mitigation Built Into Kisan AI</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td>Hallucinated crop advice</td>
      <td><span class="pill pill-no">High</span></td>
      <td>Strict evidence-contract gating, deterministic fallback, and explicit abstention when data are incomplete/stale.</td>
    </tr>
    <tr>
      <td>Cross-user data leakage</td>
      <td><span class="pill pill-no">High</span></td>
      <td>Schema v3 <code>owner_id</code> isolation, session token hashing, logout state wipe, and automated isolation tests.</td>
    </tr>
    <tr>
      <td>ASR errors on rural accents</td>
      <td><span class="pill pill-warn">Medium–High</span></td>
      <td>Uncertainty/hallucination flagging, ambiguity checks (never guessing conflicting numbers), mandatory confirmation before saving farm profiles.</td>
    </tr>
    <tr>
      <td>Noncommercial TTS misuse</td>
      <td><span class="pill pill-warn">Medium</span></td>
      <td>License registry explicitly marks <code>commercial_use_allowed = False</code> for CC-BY-NC-4.0 models; prerecorded fallback supported.</td>
    </tr>
    <tr>
      <td>Device / connectivity limits</td>
      <td><span class="pill pill-warn">Medium</span></td>
      <td>Offline historical district snapshots, deterministic assistant fallback, <code>KISAN_VOICE_ENABLED</code> feature flag, low memory footprint.</td>
    </tr>
  </tbody>
</table>

<h3>6.3 Verification Results &amp; Apple M4 Performance Benchmarks</h3>
<table>
  <thead>
    <tr>
      <th style="width:42%;">Verification Check</th>
      <th style="width:28%;">Result</th>
      <th style="width:30%;">Notes</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td>Unit &amp; integration regression suite (M11-F)</td>
      <td><strong>543 passed, 0 failed</strong></td>
      <td>17.17 s · Python 3.13.9 · <code>pip check</code> clean</td>
    </tr>
    <tr>
      <td>Playwright E2E suite (captured at M11-A)</td>
      <td><strong>13 passed, 1 failed</strong></td>
      <td>Pre-existing M02 delete selectbox <code>aria-label</code> lag</td>
    </tr>
    <tr>
      <td>Independent M11-A code review (subagent)</td>
      <td><strong>94 / 100 — APPROVE</strong></td>
      <td>0 blockers, 0 major; 3 minor fixes applied</td>
    </tr>
    <tr>
      <td>Simulated-mic browser voice flows</td>
      <td><strong>9 / 9 passed</strong></td>
      <td>Chromium fake device; physical device pending</td>
    </tr>
    <tr>
      <td>WAV validation latency (1 s / 5 s / 15 s / 60 s)</td>
      <td><strong>28 / 137 / 410 / 548 ms</strong></td>
      <td>Peak Python mem: 35 KB – 1.88 MB (M4)</td>
    </tr>
    <tr>
      <td>Intent parsing latency (600 runs)</td>
      <td><strong>0.024 ms median</strong></td>
      <td>0.030 ms p95 (deterministic parser only)</td>
    </tr>
  </tbody>
</table>

<div class="callout">
  <strong>Human Gates Remaining Before Production Release:</strong> (1) Consented native-speaker Urdu &amp; Pakistani
  Punjabi Shahmukhi recordings for real ASR WER/CER benchmarking and prerecorded prompts, (2) physical Android/iOS
  browser microphone testing, (3) native-speaker linguistic review of UI/voice wording, (4) external architectural
  approval, and (5) explicit owner deployment authorization.
</div>

</body>
</html>
"""

def main() -> None:
    HTML_PATH.write_text(HTML_CONTENT, encoding="utf-8")
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto(HTML_PATH.resolve().as_uri(), wait_until="networkidle")
        page.pdf(
            path=str(PDF_PATH),
            format="A4",
            print_background=True,
            prefer_css_page_size=True,
        )
        browser.close()
    print(f"Generated PDF: {PDF_PATH} ({PDF_PATH.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
