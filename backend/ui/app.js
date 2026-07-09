/* ─────────────────────────────────────────────────────────────
   ORACLE V3.0 — App Logic + Network Sphere Canvas
   ───────────────────────────────────────────────────────────── */

// ─── State ───────────────────────────────────────────────────
let selectedRounds = 5;
let selectedMode = 'bayesian';  // 'bayesian' | 'deep_research'
let evtSource = null;
let debateRunning = false;
let fullReportData = null;

// ─── Sphere Canvas ───────────────────────────────────────────
(function initSphere() {
  const canvas = document.getElementById('sphereCanvas');
  if (!canvas) return;
  const ctx = canvas.getContext('2d');

  let W, H, CX, CY, R;
  const N_DOTS = 160;
  const CONNECT_DIST = 0.42; // dot-to-dot connection threshold in sphere units
  let dots = [];
  let rotation = 0;

  function resize() {
    W = canvas.width  = canvas.offsetWidth;
    H = canvas.height = canvas.offsetHeight;
    CX = W / 2; CY = H / 2;
    R  = Math.min(W, H) * 0.28;
    buildDots();
  }

  /* Distribute N points evenly on a unit sphere via Fibonacci lattice */
  function buildDots() {
    dots = [];
    const golden = Math.PI * (3 - Math.sqrt(5));
    for (let i = 0; i < N_DOTS; i++) {
      const y   = 1 - (i / (N_DOTS - 1)) * 2;
      const rad = Math.sqrt(Math.max(0, 1 - y * y));
      const th  = golden * i;
      dots.push({ x: Math.cos(th) * rad, y, z: Math.sin(th) * rad, r: 1.4 + Math.random() * 1.2 });
    }
  }

  /* Project 3-D sphere point → 2-D screen */
  function project(dot, rx) {
    const cosA = Math.cos(rx), sinA = Math.sin(rx);
    const px = dot.x * cosA - dot.z * sinA;
    const pz = dot.x * sinA + dot.z * cosA;
    const py = dot.y;
    const depth = (pz + 1.4) / 2.4;     // 0..1, larger = closer
    return { sx: CX + px * R, sy: CY + py * R, depth, pz };
  }

  function draw() {
    ctx.clearRect(0, 0, W, H);
    rotation += 0.003;

    // Compute projected positions
    const projected = dots.map(d => ({ ...d, ...project(d, rotation) }));

    // Sort back-to-front for painter's algo
    projected.sort((a, b) => a.pz - b.pz);

    // Draw connections
    for (let i = 0; i < projected.length; i++) {
      for (let j = i + 1; j < projected.length; j++) {
        const a = projected[i], b = projected[j];
        const dx = a.x - b.x, dy = a.y - b.y, dz = a.z - b.z;
        if (dx*dx + dy*dy + dz*dz > CONNECT_DIST) continue;
        const avgDepth = (a.depth + b.depth) / 2;
        const alpha = avgDepth * 0.35;
        ctx.beginPath();
        ctx.moveTo(a.sx, a.sy);
        ctx.lineTo(b.sx, b.sy);
        ctx.strokeStyle = `rgba(255,220,160,${alpha})`;
        ctx.lineWidth = 0.6;
        ctx.stroke();
      }
    }

    // Draw dots
    for (const d of projected) {
      const alpha = 0.3 + d.depth * 0.7;
      const size  = d.r * (0.5 + d.depth * 0.8);

      // Glow for front-facing dots
      if (d.depth > 0.75) {
        ctx.beginPath();
        ctx.arc(d.sx, d.sy, size * 3.5, 0, Math.PI * 2);
        const grd = ctx.createRadialGradient(d.sx, d.sy, 0, d.sx, d.sy, size * 3.5);
        grd.addColorStop(0, `rgba(255,140,60,${(d.depth - 0.75) * 0.5})`);
        grd.addColorStop(1, 'rgba(255,140,60,0)');
        ctx.fillStyle = grd;
        ctx.fill();
      }

      ctx.beginPath();
      ctx.arc(d.sx, d.sy, size, 0, Math.PI * 2);
      ctx.fillStyle = `rgba(255,220,160,${alpha})`;
      ctx.fill();
    }

    requestAnimationFrame(draw);
  }

  window.addEventListener('resize', resize);
  resize();
  requestAnimationFrame(draw);
})();

// ─── Round selector ──────────────────────────────────────────
document.querySelectorAll('.round-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('.round-btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    selectedRounds = parseInt(btn.dataset.rounds, 10);
  });
});

// ─── Mode selector ───────────────────────────────────────────
document.querySelectorAll('.mode-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('.mode-btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    selectedMode = btn.dataset.mode;
    // Swap hint text in hero sub
    const sub = document.querySelector('.hero-sub');
    if (sub) {
      sub.innerHTML = selectedMode === 'deep_research'
        ? 'Enter any topic. Watch 5 full cycles of Research → Debate → Follow-up<br/>converge into a comprehensive AI Handoff Package.'
        : 'Enter any topic. Watch 9 frontier models investigate, debate,<br/>and reach Bayesian consensus — all in real time.';
    }
    // Show correct start label
    document.getElementById('startBtn').textContent =
      selectedMode === 'deep_research' ? '▶  Start Deep Research' : '▶  Start Debate';
  });
});

// ─── Scroll into input on CTA ────────────────────────────────
function scrollToInput() {
  document.getElementById('inputSection').scrollIntoView({ behavior: 'smooth' });
  setTimeout(() => document.getElementById('queryInput').focus(), 600);
}

// ─── Helpers ─────────────────────────────────────────────────
function addLog(text, cls = '') {
  const lb = document.getElementById('logBody');
  const el = document.createElement('span');
  el.className = 'log-line' + (cls ? ' ' + cls : '');
  el.textContent = text;
  lb.appendChild(el);
  lb.appendChild(document.createElement('br'));
  lb.scrollTop = lb.scrollHeight;
}

function clearLog() { document.getElementById('logBody').innerHTML = ''; }

function setPhase(num) {
  document.querySelectorAll('.phase-step').forEach(s => {
    s.classList.remove('active');
    const n = parseInt(s.id.replace('ps', ''), 10);
    if (n < num) s.classList.add('done');
  });
  const cur = document.getElementById('ps' + num);
  if (cur) { cur.classList.add('active'); cur.classList.remove('done'); }

  const names = ['','Hypotheses','Investigate','Market','Aggregate','Debate','Claims','Verify','Council','Synthesis'];
  document.getElementById('statPhase').textContent = names[num] || '—';
}

const AGENT_ROLE_MAP = {
  'director': 'ag-director', 'seat1': 'ag-seat1', 'seat2': 'ag-seat2',
  'seat3': 'ag-seat3', 'seat4': 'ag-seat4',
  'verifier_a': 'ag-verifier_a', 'verifier_b': 'ag-verifier_b',
  'council': 'ag-council', 'judge': 'ag-judge',
};

function setAgent(role, status) {
  const id = AGENT_ROLE_MAP[role];
  if (!id) return;
  const chip = document.getElementById(id);
  if (!chip) return;
  chip.className = 'agent-chip ' + status;
  const sp = chip.querySelector('.ag-status');
  if (sp) { sp.className = 'ag-status ' + status; sp.textContent = status; }
}

function resetAllAgents() {
  Object.values(AGENT_ROLE_MAP).forEach(id => {
    const chip = document.getElementById(id);
    if (!chip) return;
    chip.className = 'agent-chip';
    const sp = chip.querySelector('.ag-status');
    if (sp) { sp.className = 'ag-status idle'; sp.textContent = 'idle'; }
  });
}

// ─── START DEBATE ─────────────────────────────────────────────
async function startDebate() {
  const query = document.getElementById('queryInput').value.trim();
  if (!query) {
    document.getElementById('queryInput').style.animation = 'shake 0.4s';
    setTimeout(() => document.getElementById('queryInput').style.animation = '', 500);
    return;
  }

  if (debateRunning) return;
  debateRunning = true;

  // Show arena
  const arena = document.getElementById('arena');
  arena.style.display = 'block';
  arena.scrollIntoView({ behavior: 'smooth' });

  clearLog();
  resetAllAgents();
  document.getElementById('claimsCard').style.display = 'none';
  document.getElementById('drConfidenceCard').style.display = 'none';
  document.getElementById('claimsList').innerHTML = '';
  document.getElementById('drConfidenceList').innerHTML = '';
  document.getElementById('reportBody').style.display = 'none';
  document.getElementById('reportWaiting').style.display = 'flex';
  document.getElementById('reportBody').innerHTML = '';
  document.getElementById('startBtn').disabled = true;
  document.getElementById('statCost').textContent = '$0.00000';
  document.getElementById('statTime').textContent = '0s';

  // Switch phase rails based on mode
  const railBayesian      = document.getElementById('phaseRailBayesian');
  const railDeepResearch  = document.getElementById('phaseRailDeepResearch');
  if (selectedMode === 'deep_research') {
    railBayesian.style.display      = 'none';
    railDeepResearch.style.display  = 'flex';
    drRoundTracker = 0;
    document.querySelectorAll('.phase-step.dr').forEach(s => {
      s.classList.remove('active', 'done');
    });
  } else {
    railBayesian.style.display      = 'flex';
    railDeepResearch.style.display  = 'none';
  }

  // Nav status
  const nd = document.querySelector('.status-dot');
  const nl = document.getElementById('statusLabel');
  nd.className = 'status-dot running'; nl.textContent = 'Running';

  fullReportData = null;
  setPhase(1);

  // Start SSE
  if (evtSource) { evtSource.close(); evtSource = null; }

  try {
    const resp = await fetch('/api/debate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ query, rounds: selectedRounds, mode: selectedMode }),
    });
    if (!resp.ok) throw new Error('Failed to start debate');
  } catch (err) {
    addLog('❌ Error: ' + err.message, 'error');
    debateRunning = false;
    document.getElementById('startBtn').disabled = false;
    nd.className = 'status-dot idle'; nl.textContent = 'Ready';
    return;
  }

  evtSource = new EventSource('/api/stream');

  evtSource.onmessage = (e) => {
    const msg = JSON.parse(e.data);
    handleEvent(msg.type, msg.data);
  };

  evtSource.onerror = () => {
    if (!debateRunning) return;
    addLog('⚠ Stream connection lost', 'error');
    evtSource.close();
    debateRunning = false;
    document.getElementById('startBtn').disabled = false;
    nd.className = 'status-dot idle'; nl.textContent = 'Error';
  };
}

// ─── EVENT HANDLER ────────────────────────────────────────────
function handleEvent(type, data) {
  switch (type) {

    case 'log': {
      // Server emits {"line": ...} — map to display text
      const text = data.line || data.text || '';
      const cls = text.startsWith('══') || text.startsWith('PHASE')
        ? 'phase-announce' : '';
      addLog(text, cls);
      break;
    }

    case 'phase':
      if (selectedMode === 'deep_research') {
        // num = round number. Mark the 3 step IDs for this round active, prior ones done.
        const rn = data.num;
        const base = (rn - 1) * 3;  // step IDs: base+1 research, base+2 debate, base+3 follow-up
        for (let i = 1; i < base + 1; i++) {
          const el = document.getElementById('dr' + i);
          if (el) { el.classList.remove('active'); el.classList.add('done'); }
        }
        for (let i = base + 1; i <= Math.min(base + 3, 7); i++) {
          const el = document.getElementById('dr' + i);
          if (el) { el.classList.remove('done'); el.classList.add('active'); }
        }
      } else {
        setPhase(data.num);
      }
      addLog(`\n${data.icon || '🔷'} ${data.name}`, 'phase-announce');
      break;

    case 'agent_start':
      setAgent(data.role, 'running');
      break;

    case 'agent_done':
      setAgent(data.role, 'done');
      break;

    case 'claims':
      renderClaims(data.claims || []);
      break;

    case 'cost':
      document.getElementById('statCost').textContent = '$' + (data.total_usd || 0).toFixed(5);
      document.getElementById('statTime').textContent = (data.total_time || 0) + 's';
      break;

    case 'report':
      fullReportData = data;
      if (selectedMode === 'deep_research') {
        renderHandoffPackage(data);
      } else {
        renderReport(data);
      }
      break;

    case 'done': {
      addLog('\n✅ Debate complete!', 'success');
      debateRunning = false;
      document.getElementById('startBtn').disabled = false;
      const ndDone = document.querySelector('.status-dot');
      ndDone.className = 'status-dot idle';
      document.getElementById('statusLabel').textContent = 'Done ✅';
      if (evtSource) { evtSource.close(); evtSource = null; }
      break;
    }

    case 'error':
      addLog('❌ Error: ' + (data.message || 'Unknown error'), 'error');
      if (data.trace) addLog(data.trace, 'dim');
      debateRunning = false;
      document.getElementById('startBtn').disabled = false;
      document.querySelector('.status-dot').className = 'status-dot idle';
      document.getElementById('statusLabel').textContent = 'Error';
      if (evtSource) { evtSource.close(); evtSource = null; }
      break;
  }
}

// ─── CLAIMS RENDERING ─────────────────────────────────────────
function renderClaims(claims) {
  const card = document.getElementById('claimsCard');
  const list = document.getElementById('claimsList');
  card.style.display = 'block';
  list.innerHTML = '';

  claims.forEach(c => {
    const div = document.createElement('div');
    div.className = 'claim-item';
    const pct = Math.round((c.confidence || 0) * 100);
    const unc = c.uncertainty ? ` ± ${c.uncertainty}` : '';
    div.innerHTML = `
      <div class="claim-verdict ${c.status}">${c.status.replace('_', ' ')}</div>
      <div class="claim-text">${c.statement}</div>
      <div class="claim-bar-wrap">
        <div class="claim-bar ${c.status}" style="width:${pct}%"></div>
      </div>
      <div class="claim-meta">
        <span>P = ${(c.confidence||0).toFixed(3)}${unc}</span>
        <span>α=${(c.alpha||0).toFixed(2)} β=${(c.beta||0).toFixed(2)}</span>
      </div>`;
    list.appendChild(div);
  });
}

// ─── REPORT RENDERING ─────────────────────────────────────────
function renderReport(data) {
  const waiting = document.getElementById('reportWaiting');
  const body    = document.getElementById('reportBody');
  waiting.style.display = 'none';
  body.style.display = 'block';
  body.innerHTML = '';

  // ── Query header
  section(body, `
    <h2>🔍 Research Query</h2>
    <p><strong>${escHtml(data.query || '')}</strong></p>
    <p style="margin-top:6px;font-size:10px;opacity:0.5;">
      ${data.debate_rounds || 0} debate round(s) · Cost: $${(data.total_cost||0).toFixed(5)}
    </p>
  `);

  // ── Bayesian market summary
  if (data.market_summary?.length) {
    let html = '<h2>📊 Evidence Market Results</h2>';
    data.market_summary.forEach(m => {
      const pct = Math.round((m.confidence || 0) * 100);
      html += `
        <div class="market-row">
          <div>
            <span class="market-verdict ${m.status}">${m.status.replace('_',' ')}</span>
            <div class="market-stat">P=${(m.confidence||0).toFixed(3)} ± ${(m.uncertainty||0).toFixed(3)} &nbsp;·&nbsp; α=${(m.alpha||0).toFixed(2)} β=${(m.beta||0).toFixed(2)}</div>
          </div>
          <div class="market-text">${escHtml(m.statement)}</div>
        </div>`;
    });
    section(body, html);
  }

  // ── Hypotheses
  if (data.hypotheses?.length) {
    let html = '<h2>🧪 Hypotheses Investigated</h2>';
    data.hypotheses.forEach(h => {
      html += `<h3>${escHtml(h.id)}: ${escHtml(h.statement)}</h3><p><em>Prediction:</em> ${escHtml(h.prediction)}</p>`;
    });
    section(body, html);
  }

  // ── Council output
  if (data.council_output) {
    section(body, `<h2>🏛️ Research Council Assessment</h2>${markdownToHtml(data.council_output)}`);
  }

  // ── Final judge report
  if (data.final_report) {
    section(body, `<h2>⚡ Judge Synthesis & Final Recommendation</h2>${markdownToHtml(data.final_report)}`);
  }

  // ── Disclaimer
  section(body, `
    <p style="font-size:10px;opacity:0.35;text-align:center;margin-top:4px;">
      ORACLE V3.0 · AWS Bedrock · Generated by 9 AI models via Bayesian Evidence Market.
      Verify all claims independently before use in formal policy or academic contexts.
    </p>
  `);
}

// ─── HANDOFF PACKAGE RENDERER (Deep Research Mode) ────────────────
function renderHandoffPackage(data) {
  const waiting = document.getElementById('reportWaiting');
  const body    = document.getElementById('reportBody');
  waiting.style.display = 'none';
  body.style.display = 'block';
  body.innerHTML = '';

  // Parse JSON string if needed
  let pkg = {};
  try {
    pkg = typeof data.final_report === 'string'
      ? JSON.parse(data.final_report)
      : (data.final_report || {});
  } catch (_) {
    pkg = { executive_summary: String(data.final_report || 'No data.') };
  }

  // Header
  section(body, `
    <div class="dr-header">
      <div class="dr-badge">🔬 Deep Research Mode</div>
      <h2>📦 AI Handoff Package</h2>
      <p><strong>${escHtml(data.query || '')}</strong></p>
      <p class="dr-meta">${data.debate_rounds || 5} rounds completed · $${(data.total_cost||0).toFixed(5)} total cost</p>
    </div>
  `);

  // Executive Summary
  if (pkg.executive_summary) {
    section(body, `<h2>🎩 Executive Summary</h2>${markdownToHtml(String(pkg.executive_summary))}`);
  }

  // Round-by-Round Findings (embedded from round_findings list)
  const findings = pkg.round_findings || [];
  if (findings.length) {
    let html = '<h2>🔄 Round-by-Round Findings</h2>';
    findings.forEach(r => {
      html += `
        <div class="dr-round-block">
          <div class="dr-round-title">Round ${r.round}</div>
          <div class="dr-phase-block">
            <div class="dr-phase-label">🔬 Phase A — Research</div>${markdownToHtml(r.research || '')}
          </div>
          <div class="dr-phase-block">
            <div class="dr-phase-label">💬 Phase B — Debate (Advocate / Skeptic / Risk / Domain)</div>${markdownToHtml(r.debate || '')}
          </div>
          <div class="dr-phase-block">
            <div class="dr-phase-label">🔁 Phase C — Follow-up Research</div>${markdownToHtml(r.follow_up || '')}
          </div>
        </div>`;
    });
    section(body, html);
  }

  // Evidence Repository
  if (pkg.evidence_repository?.length) {
    let html = '<h2>🗂️ Evidence Repository</h2><ul>';
    pkg.evidence_repository.forEach(e => { html += `<li>${escHtml(String(e))}</li>`; });
    section(body, html + '</ul>');
  }

  // Contradictions
  if (pkg.contradictions_found?.length) {
    let html = '<h2>⚠️ Contradictions Found</h2><ul>';
    pkg.contradictions_found.forEach(c => { html += `<li>${escHtml(String(c))}</li>`; });
    section(body, html + '</ul>');
  }

  // Risks & Uncertainties
  if (pkg.risks_and_uncertainties?.length) {
    let html = '<h2>🛡️ Risks &amp; Uncertainties</h2><ul>';
    pkg.risks_and_uncertainties.forEach(r => { html += `<li>${escHtml(String(r))}</li>`; });
    section(body, html + '</ul>');
  }

  // Assumptions
  if (pkg.assumptions?.length) {
    let html = '<h2>🤔 Assumptions</h2><ul>';
    pkg.assumptions.forEach(a => { html += `<li>${escHtml(String(a))}</li>`; });
    section(body, html + '</ul>');
  }

  // Confidence Assessment — main report + side panel
  if (pkg.confidence_assessment?.length) {
    const sideCard = document.getElementById('drConfidenceCard');
    const sideList = document.getElementById('drConfidenceList');
    if (sideCard && sideList) {
      sideCard.style.display = 'block';
      sideList.innerHTML = '';
    }

    let html = '<h2>🎯 Confidence Assessment</h2>';
    pkg.confidence_assessment.forEach(c => {
      const score = Number(c.confidence_score) || 0;
      const color = score >= 75 ? 'var(--clr-ok)' : score >= 50 ? 'var(--clr-warn)' : 'var(--clr-reject)';
      html += `
        <div class="dr-confidence-block">
          <div class="dr-conf-header">
            <span class="dr-conf-score" style="color:${color}">${score}%</span>
            <span class="dr-conf-title">${escHtml(String(c.conclusion || ''))}</span>
          </div>
          <div class="dr-conf-bar-wrap"><div class="dr-conf-bar" style="width:${score}%;background:${color}"></div></div>
          <div class="dr-conf-detail">
            <div><strong>Supporting:</strong> ${escHtml(String(c.supporting_evidence || ''))}</div>
            <div><strong>Counter:</strong> ${escHtml(String(c.counter_evidence || ''))}</div>
            <div><strong>Unknown:</strong> ${escHtml(String(c.remaining_unknowns || ''))}</div>
          </div>
        </div>`;

      // Side panel pill
      if (sideList) {
        const pill = document.createElement('div');
        pill.className = 'dr-conf-pill';
        pill.innerHTML = `
          <div class="dr-conf-pill-score" style="color:${color}">${score}%</div>
          <div class="dr-conf-pill-label">${escHtml(String(c.conclusion||'').slice(0,70))}…</div>
          <div class="dr-conf-bar-wrap"><div class="dr-conf-bar" style="width:${score}%;background:${color}"></div></div>`;
        sideList.appendChild(pill);
      }
    });
    section(body, html);
  }

  section(body, `
    <p style="font-size:10px;opacity:0.35;text-align:center;margin-top:4px;">
      ORACLE V3.0 · Deep Research Mode · 5-Round (Research → Debate → Follow-up) · AWS Bedrock
    </p>
  `);
}

function section(parent, html) {
  const d = document.createElement('div');
  d.className = 'report-section';
  d.innerHTML = html;
  parent.appendChild(d);
}

/* Minimal markdown → HTML converter */
function markdownToHtml(md) {
  if (!md) return '';
  let html = escHtml(md)
    // Headers
    .replace(/^#{4,} (.+)$/gm, '<h3>$1</h3>')
    .replace(/^### (.+)$/gm, '<h3>$1</h3>')
    .replace(/^## (.+)$/gm, '<h2>$1</h2>')
    .replace(/^# (.+)$/gm, '<h2>$1</h2>')
    // Bold / italic
    .replace(/\*\*\*(.+?)\*\*\*/g, '<strong><em>$1</em></strong>')
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/\*(.+?)\*/g, '<em>$1</em>')
    // URLs
    .replace(/\[([^\]]+)\]\((https?:\/\/[^\)]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>')
    .replace(/(https?:\/\/[^\s<>"]+)/g, '<a href="$1" target="_blank" rel="noopener">$1</a>')
    // Lists
    .replace(/^[\s]*[-\*\+] (.+)$/gm, '<li>$1</li>')
    .replace(/(<li>.*<\/li>\n?)+/g, m => '<ul>' + m + '</ul>')
    // Numbered lists
    .replace(/^[\s]*\d+\. (.+)$/gm, '<li>$1</li>')
    // Horizontal rules
    .replace(/^[-=]{3,}$/gm, '<hr style="border:none;border-top:1px solid rgba(255,106,26,0.15);margin:10px 0;">')
    // Line breaks → paragraphs
    .replace(/\n{2,}/g, '</p><p>')
    .replace(/\n/g, '<br>');

  return '<p>' + html + '</p>';
}

function escHtml(str) {
  return String(str)
    .replace(/&/g,'&amp;')
    .replace(/</g,'&lt;')
    .replace(/>/g,'&gt;')
    .replace(/"/g,'&quot;');
}

// ─── COPY REPORT ──────────────────────────────────────────────
function copyReport() {
  if (!fullReportData) return;
  const txt = [
    `ORACLE V3.0 Research Report`,
    `Query: ${fullReportData.query}`,
    ``,
    `=== Evidence Market Results ===`,
    ...(fullReportData.market_summary || []).map(m =>
      `[${m.status}] P=${m.confidence.toFixed(3)} ± ${m.uncertainty.toFixed(3)}\n${m.statement}`
    ),
    ``,
    `=== Research Council Assessment ===`,
    fullReportData.council_output || '',
    ``,
    `=== Judge Synthesis & Final Recommendation ===`,
    fullReportData.final_report || '',
  ].join('\n');

  navigator.clipboard.writeText(txt).then(() => {
    const btn = document.getElementById('copyReportBtn');
    if (btn) { const orig = btn.textContent; btn.textContent = '✓ Copied!'; setTimeout(() => btn.textContent = orig, 2000); }
  });
}

// ─── EXPAND REPORT ────────────────────────────────────────────
function toggleReportExpand() {
  const card = document.getElementById('reportCard');
  card.classList.toggle('expanded');
  const body = document.getElementById('reportBody');
  body.style.maxHeight = card.classList.contains('expanded')
    ? 'calc(100vh - 120px)' : '700px';
}
