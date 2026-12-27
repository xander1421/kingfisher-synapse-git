(() => {
  const SYS_REPAIR = 'You are a Rust compiler repair assistant. Fix the Rust code so it compiles cleanly and passes all assertions in `fn main()` without modifying `fn main()`. Output ONLY a single ```rust ... ``` code block containing the complete fixed Rust file.';
  const SYS_DEFAULT = 'You are a concise, precise assistant.';

  const PRESETS = {
    audit_e0515: {
      brick: 'domain_a_linux',
      system: 'repair',
      prompt: `Fix this Rust code:
\`\`\`rust
use std::cell::RefCell;

pub struct AuditTrail {
    entries: RefCell<Vec<String>>,
}

impl AuditTrail {
    pub fn new() -> Self {
        Self { entries: RefCell::new(Vec::new()) }
    }
    pub fn append(&self, msg: &str) {
        self.entries.borrow_mut().push(msg.to_string());
    }
    pub fn first_entry(&self) -> &str {
        &self.entries.borrow()[0]
    }
}

fn main() {
    let a = AuditTrail::new();
    a.append("boot");
    assert_eq!(a.first_entry(), "boot");
}
\`\`\`

Compiler error:
error[E0515]: cannot return value referencing temporary value
  --> src/main.rs:16:9
   |
16 |         &self.entries.borrow()[0]
   |         ^---------------------^^^
   |         ||
   |         |temporary value created here
   |         returns a value referencing data owned by the current function

Return ONLY the complete fixed \`\`\`rust ... \`\`\` code block without changing \`fn main()\`.`
    },
    concurrency_arc: {
      brick: 'domain_c_concurrency',
      system: 'repair',
      prompt: `Fix this Rust code:
\`\`\`rust
use std::sync::{Arc, Mutex};
use std::thread;

pub fn parallel_product_sum(pairs: Vec<(i32, i32)>) -> i32 {
    let acc = Mutex::new(0i32);
    let mut handles = Vec::new();
    for (a, b) in pairs {
        handles.push(thread::spawn(move || {
            *acc.lock().unwrap() += a * b;
        }));
    }
    for h in handles { h.join().unwrap(); }
    *acc.lock().unwrap()
}

fn main() {
    assert_eq!(parallel_product_sum(vec![(2, 3), (4, 5), (1, 7)]), 33);
}
\`\`\`

Compiler error:
error[E0382]: use of moved value: \`acc\`

Return ONLY the complete fixed \`\`\`rust ... \`\`\` code block without changing \`fn main()\`.`
    },
    lifetime_e0106: {
      brick: 'domain_d_traits_lifetimes',
      system: 'repair',
      prompt: `Fix this Rust code:
\`\`\`rust
pub fn shorter(a: &str, b: &str) -> &str {
    if a.len() <= b.len() { a } else { b }
}

fn main() {
    assert_eq!(shorter("brick", "kf"), "kf");
    assert_eq!(shorter("a", "bcd"), "a");
}
\`\`\`

Compiler error:
error[E0106]: missing lifetime specifier

Return ONLY the complete fixed \`\`\`rust ... \`\`\` code block without changing \`fn main()\`.`
    },
    offdomain_paris: {
      system: 'default',
      prompt: 'What is the capital of France? Answer in one word.'
    }
  };

  const DEFAULT_CUSTOM_TASKS = [
    {
      id: 'custom_demo_t1',
      family: 'custom_borrow',
      buggy: 'pub fn longer(a: &str, b: &str) -> &str {\n    if a.len() >= b.len() { a } else { b }\n}\nfn main() { assert_eq!(longer("rust", "go"), "rust"); }\n'
    }
  ];

  let mountedBricks = [];
  let daemonHasModel = false;
  let lastGenText = '';
  let lastAbcRuns = [];
  let forgePollTimer = null;

  async function fetchJson(url, opts, allowOkFalse = false) {
    const r = await fetch(url, opts);
    let data;
    try { data = await r.json(); }
    catch { throw new Error(`HTTP ${r.status} (non-JSON response)`); }
    if (!r.ok || (!allowOkFalse && data.ok === false)) {
      throw new Error(data.error || `HTTP ${r.status}`);
    }
    if (allowOkFalse && data.error) {
      throw new Error(data.error);
    }
    return data;
  }

  const toastEl = document.getElementById('toast');
  let toastTimer = null;
  function showToast(msg, isErr = false) {
    toastEl.textContent = msg;
    toastEl.className = 'toast show' + (isErr ? ' err' : '');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => { toastEl.className = 'toast'; }, 4200);
  }

  function esc(s) {
    return String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  }

  function extractRust(text) {
    const m = /```(?:rust)?\s*\n([\s\S]*?)```/.exec(text || '');
    return m ? m[1] : (text || '');
  }

  const railBtns = Array.from(document.querySelectorAll('.rail-btn'));
  function switchView(name) {
    railBtns.forEach((b) => {
      const on = b.dataset.view === name;
      b.classList.toggle('active', on);
      b.setAttribute('aria-selected', on ? 'true' : 'false');
    });
    document.querySelectorAll('.view').forEach((v) => {
      v.classList.toggle('active', v.id === 'view-' + name);
    });
    if (name === 'export') refreshToml();
    if (name === 'forge') refreshForgeJobs();
  }

  railBtns.forEach((btn, idx) => {
    btn.addEventListener('click', () => switchView(btn.dataset.view));
    btn.addEventListener('keydown', (e) => {
      if (e.key === 'ArrowDown' || e.key === 'ArrowRight' || e.key === 'ArrowUp' || e.key === 'ArrowLeft') {
        e.preventDefault();
        const dir = (e.key === 'ArrowDown' || e.key === 'ArrowRight') ? 1 : -1;
        const next = railBtns[(idx + dir + railBtns.length) % railBtns.length];
        next.focus();
        switchView(next.dataset.view);
      }
    });
  });

  function renderMarginGauge(margin) {
    const v = Number(margin);
    if (margin === null || margin === undefined || !Number.isFinite(v) || v < -900) {
      return '<div class="gauge-wrap"><div class="gauge-track"><span class="gauge-zero"></span></div><span class="gauge-val" style="color:var(--ink-muted);">—</span></div>';
    }
    const clamped = Math.max(-0.20, Math.min(0.20, v));
    const pct = (Math.abs(clamped) / 0.20) * 50;
    const style = clamped >= 0
      ? `left:50%;width:${pct.toFixed(1)}%`
      : `left:${(50 - pct).toFixed(1)}%;width:${pct.toFixed(1)}%`;
    const cls = v > 0 ? 'pos' : 'neg';
    const col = v > 0 ? 'var(--pos)' : 'var(--ink-muted)';
    return `<div class="gauge-wrap" title="L18 cosine margin vs abstain threshold (0.0000)">
      <div class="gauge-track"><span class="gauge-zero"></span><span class="gauge-bar ${cls}" style="${style}"></span></div>
      <span class="gauge-val" style="color:${col};">${v >= 0 ? '+' : ''}${v.toFixed(4)}</span>
    </div>`;
  }

  function syncBrickSelectors() {
    const forceWrap = document.getElementById('pg-force-list');
    const abcSel = document.getElementById('abc-brick-select');
    const prevAbc = abcSel.value;
    if (!mountedBricks.length) {
      forceWrap.innerHTML = '<span style="font-size:13px;color:var(--ink-muted);">No mounted bricks</span>';
      abcSel.innerHTML = '<option value="">No brick mounted</option>';
      return;
    }
    forceWrap.innerHTML = mountedBricks.map((b) => {
      const sg = Number(b.sign);
      return `<label class="check-chip"><input type="checkbox" value="${esc(b.name)}"> ${esc(b.name)} (${sg >= 0 ? '+' + sg : sg})</label>`;
    }).join('');
    abcSel.innerHTML = mountedBricks.map((b) =>
      `<option value="${esc(b.name)}">A/B/C: ${esc(b.name)}</option>`
    ).join('');
    if (prevAbc && mountedBricks.some((b) => b.name === prevAbc)) {
      abcSel.value = prevAbc;
    } else {
      const pBrick = PRESETS[presetSel.value]?.brick;
      if (pBrick && mountedBricks.some((b) => b.name === pBrick)) abcSel.value = pBrick;
    }
  }

  function applyModelAvailability(live) {
    daemonHasModel = live;
    const notice = document.getElementById('nomodel-notice');
    if (notice) notice.classList.toggle('show', !live);
    for (const id of ['pg-run-btn', 'abc-run-btn', 'ver-run-btn', 'ver-local-btn']) {
      const el = document.getElementById(id);
      if (el) el.disabled = !live;
    }
  }

  async function refreshRack() {
    const statusPill = document.getElementById('studio-status-pill');
    try {
      const hr = await fetch('/health');
      const h = await hr.json().catch(() => ({ ok: false, mode: 'unknown' }));
      if (!hr.ok || h.ok === false) {
        applyModelAvailability(false);
        statusPill.className = 'pill pill-neg';
        statusPill.innerHTML = `<span class="dot"></span>Backend Dead (${hr.status})`;
        return;
      }
      const d = await fetchJson('/bricks');
      const live = d.device !== 'no_model';
      applyModelAvailability(live);
      statusPill.className = live ? 'pill pill-pos' : 'pill pill-warn';
      statusPill.innerHTML = `<span class="dot"></span>${live ? 'Live Daemon' : 'Web-Only (--no-model)'}`;
      document.getElementById('kv-model').textContent = `model: ${d.model_id || '—'}`;
      document.getElementById('kv-device').textContent = `device: ${d.device || '—'}`;
      if (d.device === 'mps') {
        const vm = document.getElementById('ver-mac');
        if (vm && vm.value === 'macbox') vm.value = '';
      }
      document.getElementById('kv-gate').textContent = `gate: ${d.gate_mode || 'mean'} (L${d.router_layer ?? 18})`;
      mountedBricks = d.bricks || [];
      document.getElementById('kv-mounted').textContent = `mounted: ${mountedBricks.length}`;
      document.getElementById('rack-count').textContent = String(mountedBricks.length);
      document.getElementById('rail-host-info').textContent = `${window.location.host} · ${d.host || 'local'}`;

      const tbody = document.getElementById('rack-tbody');
      const emptyEl = document.getElementById('rack-empty');
      const wrapEl = document.getElementById('rack-table-wrap');
      if (!mountedBricks.length) {
        emptyEl.style.display = 'block';
        wrapEl.style.display = 'none';
        tbody.innerHTML = '';
      } else {
        emptyEl.style.display = 'none';
        wrapEl.style.display = 'block';
        tbody.innerHTML = mountedBricks.map((b) => {
          const sg = Number(b.sign);
          const mb = b.size_bytes ? (b.size_bytes / (1024 * 1024)).toFixed(1) + ' MB' : '—';
          return `<tr>
            <td data-label="Brick"><strong class="mono">${esc(b.name)}</strong><div style="font-size:12px;color:var(--ink-muted);">${esc(mb)}</div></td>
            <td data-label="Origin Host"><span class="pill ${String(b.source_host).includes('cuda') ? 'pill-ver' : 'pill-pos'}">${esc(b.source_host || 'unknown')}</span></td>
            <td data-label="Shape" class="mono">r${esc(b.rank)} · ${esc(b.n_keys)}k</td>
            <td data-label="SHA-256" class="mono" title="${esc(b.sha256)}">${esc((b.sha256 || '').slice(0, 12))}...</td>
            <td data-label="L18 Margin">${renderMarginGauge(b.last_margin)}</td>
            <td data-label="Sign State">
              <div class="seg-light" role="group" aria-label="Sign toggle for ${esc(b.name)}">
                <button type="button" data-sign-brick="${esc(b.name)}" data-sign="1" class="${sg === 1 ? 'is-pos' : ''}">+1</button>
                <button type="button" data-sign-brick="${esc(b.name)}" data-sign="0" class="${sg === 0 ? 'is-zero' : ''}">0</button>
                <button type="button" data-sign-brick="${esc(b.name)}" data-sign="-1" class="${sg === -1 ? 'is-neg' : ''}">-1</button>
              </div>
            </td>
            <td data-label="Action"><button class="btn btn-sm btn-neg" type="button" data-unmount="${esc(b.name)}">Unmount</button></td>
          </tr>`;
        }).join('');

        tbody.querySelectorAll('button[data-sign-brick]').forEach((btn) => {
          btn.addEventListener('click', async () => {
            const name = btn.dataset.signBrick;
            const sign = Number(btn.dataset.sign);
            btn.disabled = true;
            try {
              const j = await fetchJson('/bricks/sign', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ name, sign }),
              });
              document.getElementById('last-toggle-readout').textContent = `Last toggle: ${name} -> ${sign >= 0 ? '+' + sign : sign} in ${j.toggle_ms} ms`;
              showToast(`${name} set to sign ${sign >= 0 ? '+' + sign : sign} (${j.toggle_ms} ms)`);
              await refreshAll();
            } catch (e) {
              showToast(e.message, true);
              btn.disabled = false;
            }
          });
        });

        tbody.querySelectorAll('button[data-unmount]').forEach((btn) => {
          btn.addEventListener('click', async () => {
            const name = btn.dataset.unmount;
            btn.disabled = true;
            try {
              await fetchJson('/bricks/unmount', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ name }),
              });
              showToast(`Unmounted ${name}`);
              await refreshAll();
            } catch (e) {
              showToast(e.message, true);
              btn.disabled = false;
            }
          });
        });
      }
      syncBrickSelectors();
    } catch (e) {
      applyModelAvailability(false);
      statusPill.className = 'pill pill-neg';
      statusPill.innerHTML = '<span class="dot"></span>Daemon Unreachable';
      showToast(`Daemon error: ${e.message}`, true);
    }
  }

  async function refreshCatalog() {
    try {
      const d = await fetchJson('/api/catalog');
      const items = d.catalog || [];
      document.getElementById('catalog-count').textContent = String(items.length);
      const tbody = document.getElementById('catalog-tbody');
      const emptyEl = document.getElementById('catalog-empty');
      const wrapEl = document.getElementById('catalog-table-wrap');
      if (!items.length) {
        emptyEl.style.display = 'block';
        wrapEl.style.display = 'none';
        tbody.innerHTML = '';
        return;
      }
      emptyEl.style.display = 'none';
      wrapEl.style.display = 'block';
      const mountDis = daemonHasModel ? '' : 'disabled title="Restart kf serve without --no-model to mount"';
      tbody.innerHTML = items.map((it) => {
        const mb = (it.size_bytes / (1024 * 1024)).toFixed(1) + ' MB';
        const itSign = Number(it.sign);
        let prov = `<span class="pill pill-zero">${esc(it.collection)}</span>`;
        if (it.report && it.report.meta) {
          const m = it.report.meta;
          prov = `<span class="pill pill-pos">TEST ${esc(m.gen0_test_ok)}-&gt;${esc(m.brick_test_ok)}/${esc(m.test_total)} · IMM ${esc(m.imm_ok)}/20 · OFF ${esc(m.off_ok)}/10</span>`;
        }
        const actions = it.mounted
          ? `<span class="pill pill-pos">Mounted as ${esc(it.mounted_name)} (${itSign >= 0 ? '+' + itSign : itSign})</span>`
          : `<div style="display:flex;gap:6px;flex-wrap:wrap;">
              <button class="btn btn-sm btn-pos" type="button" ${mountDis} data-mount-path="${esc(it.path)}" data-mount-name="${esc(it.suggested_name)}" data-mount-sha="${esc(it.sha256)}" data-mount-sign="1">Mount +1</button>
              <button class="btn btn-sm btn-neg" type="button" ${mountDis} data-mount-path="${esc(it.path)}" data-mount-name="${esc(it.suggested_name)}" data-mount-sha="${esc(it.sha256)}" data-mount-sign="-1">Mount -1</button>
            </div>`;
        return `<tr>
          <td data-label="Brick File"><strong class="mono">${esc(it.file)}</strong><div style="font-size:12.5px;color:var(--ink-secondary);">${esc(it.domain)}</div></td>
          <td data-label="Size" class="mono">${esc(mb)}</td>
          <td data-label="SHA-256" class="mono" title="${esc(it.sha256)}">${esc(it.sha256.slice(0, 12))}...</td>
          <td data-label="Provenance">${prov}</td>
          <td data-label="Mount">${actions}</td>
        </tr>`;
      }).join('');

      tbody.querySelectorAll('button[data-mount-path]').forEach((btn) => {
        btn.addEventListener('click', async () => {
          btn.disabled = true;
          try {
            const j = await fetchJson('/bricks/mount', {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({
                name: btn.dataset.mountName,
                path: btn.dataset.mountPath,
                sha256: btn.dataset.mountSha,
                sign: Number(btn.dataset.mountSign),
              }),
            });
            showToast(`Mounted ${j.name} (SHA-256 verified, swap ${j.swap_ms} ms)`);
            await refreshAll();
          } catch (e) {
            showToast(e.message, true);
            btn.disabled = false;
          }
        });
      });
    } catch (e) {
      showToast(`Catalog error: ${e.message}`, true);
    }
  }

  async function refreshToml() {
    try {
      const r = await fetch('/api/config/toml');
      if (!r.ok) throw new Error(`HTTP ${r.status}`);
      document.getElementById('live-toml-pre').textContent = await r.text();
    } catch (e) {
      showToast(`TOML refresh failed: ${e.message}`, true);
    }
  }

  async function refreshAll() {
    await refreshRack();
    await refreshCatalog();
    await refreshToml();
  }

  // Playground
  const presetSel = document.getElementById('preset-select');
  const pgPrompt = document.getElementById('pg-prompt');
  const pgSys = document.getElementById('pg-system');
  function loadPreset(key) {
    const p = PRESETS[key];
    if (!p) return;
    pgPrompt.value = p.prompt;
    pgSys.value = p.system;
    const abcSel = document.getElementById('abc-brick-select');
    if (abcSel && p.brick && mountedBricks.some((b) => b.name === p.brick)) {
      abcSel.value = p.brick;
    }
  }
  presetSel.addEventListener('change', () => loadPreset(presetSel.value));
  loadPreset('audit_e0515');

  document.getElementById('pg-run-btn').addEventListener('click', async () => {
    const btn = document.getElementById('pg-run-btn');
    const outEl = document.getElementById('pg-out');
    const metaEl = document.getElementById('pg-meta');
    const rustcBtn = document.getElementById('pg-rustc-btn');
    const rustcRes = document.getElementById('pg-rustc-res');
    btn.disabled = true;
    btn.textContent = 'Generating...';
    rustcRes.innerHTML = '';
    const forced = Array.from(document.querySelectorAll('#pg-force-list input:checked')).map((i) => i.value);
    const body = {
      prompt: pgPrompt.value,
      system: pgSys.value === 'repair' ? SYS_REPAIR : SYS_DEFAULT,
      max_new_tokens: Number(document.getElementById('pg-max-tok').value) || 220,
      temperature: 0.0,
    };
    if (forced.length) body.force_bricks = forced;
    try {
      const d = await fetchJson('/generate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
      });
      lastGenText = d.text || '';
      outEl.textContent = lastGenText;
      const mStr = Object.entries(d.margins || {}).map(([k, v]) => `${k}:${v >= 0 ? '+' : ''}${v}`).join(' · ');
      metaEl.innerHTML = `<span>mode: <strong>${esc(d.gate_mode_used || 'auto')}</strong></span>
        <span>active: <strong>${esc((d.active_bricks || []).join(', ') || 'none (abstained)')}</strong></span>
        <span>speed: <strong>${esc(d.tok_per_s)} tok/s</strong> (${esc(d.elapsed_ms)} ms)</span>
        <span>L18: ${esc(mStr)}</span>`;
      rustcBtn.disabled = false;
      await refreshRack();
    } catch (e) {
      outEl.textContent = `Error: ${e.message}`;
      showToast(e.message, true);
    } finally {
      btn.disabled = false;
      btn.textContent = 'Run Generation';
    }
  });

  async function checkRustc(code) {
    const r = await fetch('/api/rustc_check', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ code }),
    });
    const text = await r.text();
    let d;
    try { d = JSON.parse(text); } catch { return { ok: false, stage: 'http_error', elapsed_ms: 0, message: `HTTP ${r.status}` }; }
    if (!r.ok && d.ok !== false) return { ok: false, stage: 'http_error', elapsed_ms: 0, message: d.error || `HTTP ${r.status}` };
    return d;
  }

  document.getElementById('pg-rustc-btn').addEventListener('click', async () => {
    const btn = document.getElementById('pg-rustc-btn');
    const box = document.getElementById('pg-rustc-res');
    btn.disabled = true;
    btn.textContent = 'Compiling with rustc...';
    try {
      const res = await checkRustc(extractRust(lastGenText));
      if (res.ok) {
        box.innerHTML = `<div class="rustc-banner pass">rustc sandbox_v2 PASSED (stage=${esc(res.stage)}, ${esc(res.elapsed_ms)} ms) — compiled cleanly and passed fn main() assertions.</div>`;
      } else {
        box.innerHTML = `<div class="rustc-banner fail">rustc sandbox_v2 FAILED (stage=${esc(res.stage)}, ${esc(res.elapsed_ms)} ms)\n${esc((res.message || '').slice(0, 600))}</div>`;
      }
    } catch (e) {
      box.innerHTML = `<div class="rustc-banner fail">rustc check error: ${esc(e.message)}</div>`;
    } finally {
      btn.disabled = false;
      btn.textContent = 'Verify Output with rustc';
    }
  });

  // Live A/B/C Comparator
  document.getElementById('abc-run-btn').addEventListener('click', async () => {
    const brick = document.getElementById('abc-brick-select').value;
    if (!brick) { showToast('Mount a brick first', true); return; }
    const btn = document.getElementById('abc-run-btn');
    const panel = document.getElementById('abc-panel');
    const grid = document.getElementById('abc-grid');
    btn.disabled = true;
    btn.textContent = 'Running +1 / 0 / -1...';
    panel.style.display = 'block';
    document.getElementById('abc-brick-title').textContent = brick;
    grid.innerHTML = '<div class="empty-state" style="grid-column:1/-1;">Running 3 live passes (+1 active, 0 dormant, -1 negative memory) on GPU...</div>';
    try {
      const d = await fetchJson('/api/ab_compare', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          brick,
          prompt: pgPrompt.value,
          system: pgSys.value === 'repair' ? SYS_REPAIR : SYS_DEFAULT,
          max_new_tokens: Math.min(220, Number(document.getElementById('pg-max-tok').value) || 200),
        }),
      });
      lastAbcRuns = d.runs || [];
      grid.innerHTML = lastAbcRuns.map((run, idx) => {
        const res = run.result || {};
        const sg = Number(run.sign);
        const pillCls = sg === 1 ? 'pill-pos' : (sg === -1 ? 'pill-neg' : 'pill-zero');
        const label = sg === 1 ? '+1 Active' : (sg === -1 ? '-1 Negative Memory' : '0 Dormant (Base)');
        return `<div class="abc-col">
          <div class="abc-head">
            <span class="pill ${pillCls}">${label}</span>
            <span class="mono num" style="font-size:11.5px;color:var(--ink-muted);">toggle ${esc(run.toggle_ms)} ms · ${esc(res.tok_per_s || 0)} tok/s</span>
          </div>
          <pre class="code-out">${esc(res.text || res.error || '')}</pre>
          <div id="abc-rustc-${idx}"></div>
        </div>`;
      }).join('');
      showToast(`Live A/B/C complete (restored ${brick} -> sign ${d.restored_sign >= 0 ? '+' + d.restored_sign : d.restored_sign})`);
    } catch (e) {
      grid.innerHTML = `<div class="empty-state" style="grid-column:1/-1;color:var(--neg);">${esc(e.message)}</div>`;
      showToast(e.message, true);
    } finally {
      btn.disabled = false;
      btn.textContent = 'Run Live A/B/C (+1 / 0 / -1)';
    }
  });

  document.getElementById('abc-rustc-all-btn').addEventListener('click', async () => {
    const btn = document.getElementById('abc-rustc-all-btn');
    btn.disabled = true;
    btn.textContent = 'Compiling all 3...';
    await Promise.all(lastAbcRuns.map(async (run, idx) => {
      const box = document.getElementById(`abc-rustc-${idx}`);
      if (!box) return;
      const res = await checkRustc(extractRust((run.result || {}).text || ''));
      box.innerHTML = res.ok
        ? `<div class="rustc-banner pass">rustc COMPILE_OK · EXIT 0 (${esc(res.elapsed_ms)} ms)</div>`
        : `<div class="rustc-banner fail">rustc FAIL (${esc(res.stage)}, ${esc(res.elapsed_ms)} ms): ${esc((res.message || '').split('\n')[0])}</div>`;
    }));
    btn.disabled = false;
    btn.textContent = 'Compile All 3 with rustc';
  });

  // 4-Way Cross-ISA Verifier
  async function runVerify(useMac) {
    const btn1 = document.getElementById('ver-run-btn');
    const btn2 = document.getElementById('ver-local-btn');
    const pill = document.getElementById('ver-status-pill');
    const bodyEl = document.getElementById('ver-result-body');
    btn1.disabled = btn2.disabled = true;
    pill.className = 'pill pill-warn';
    pill.textContent = 'Verifying live weights...';
    const mac = useMac ? document.getElementById('ver-mac').value.trim() : '';
    const payload = {
      layer_proj: document.getElementById('ver-layer').value,
      prompt: PRESETS.audit_e0515.prompt,
      system: SYS_REPAIR,
      mac_host: useMac ? mac : '',
    };
    if (useMac && !mac) delete payload.mac_host;
    try {
      const v = await fetchJson('/verify/kflo2', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      }, true);
      const plats = v.platforms || [];
      const modesOk = Number(v.modes_passed) === Number(v.modes_total) && Number(v.modes_total) > 0;
      pill.className = v.ok ? 'pill pill-pos' : 'pill pill-neg';
      pill.textContent = v.ok ? `PASS · ${plats.length}-way memcmp == 0` : `FAIL · ${v.modes_passed}/${v.modes_total} modes`;
      bodyEl.innerHTML = `
        <div class="ver-grid num">
          <div class="ver-cell"><div class="ver-cell-k">Projection</div><div class="ver-cell-v">${esc(v.layer_proj)}</div></div>
          <div class="ver-cell"><div class="ver-cell-k">Modes Bit-Exact</div><div class="ver-cell-v" style="color:${modesOk ? 'var(--pos)' : 'var(--neg)'};">${esc(v.modes_passed)} / ${esc(v.modes_total)}</div></div>
          <div class="ver-cell"><div class="ver-cell-k">Dynamic Integer qx</div><div class="ver-cell-v">qx=${esc(v.qx)} ([${esc(v.x_min)}, ${esc(v.x_max)}])</div></div>
          <div class="ver-cell"><div class="ver-cell-k">Non-Zero L1 Delta</div><div class="ver-cell-v">${esc(v.active_both_l1)}</div></div>
          <div class="ver-cell"><div class="ver-cell-k">Odd Symmetry (-1 == -(+1))</div><div class="ver-cell-v" style="color:${v.odd_symmetry ? 'var(--pos)' : 'var(--neg)'};">${v.odd_symmetry ? 'EXACT' : 'FAIL'}</div></div>
          <div class="ver-cell"><div class="ver-cell-k">Dormant Zero (0 == 0)</div><div class="ver-cell-v" style="color:${v.dormant_zero ? 'var(--pos)' : 'var(--neg)'};">${v.dormant_zero ? 'EXACT' : 'FAIL'}</div></div>
          <div class="ver-cell"><div class="ver-cell-k">1-Bit Header Tamper</div><div class="ver-cell-v" style="color:${v.tamper_header_refused ? 'var(--pos)' : 'var(--neg)'};">${v.tamper_header_refused ? 'REFUSED (rc=2)' : 'FAIL'}</div></div>
          <div class="ver-cell"><div class="ver-cell-k">1-Bit Payload Tamper</div><div class="ver-cell-v" style="color:${v.tamper_payload_refused ? 'var(--pos)' : 'var(--neg)'};">${v.tamper_payload_refused ? 'REFUSED (rc=2)' : 'FAIL'}</div></div>
        </div>
        <div style="margin-top:16px;display:flex;gap:8px;flex-wrap:wrap;align-items:center;">
          ${plats.map((p) => `<span class="pill ${v.ok ? 'pill-ver' : 'pill-neg'}">${esc(p)} · ${v.ok ? 'memcmp == 0' : 'CHECK FAILED'}</span>`).join('')}
        </div>
        <div style="margin-top:14px;font-family:var(--font-mono);font-size:12.5px;color:var(--ink-secondary);word-break:break-all;">
          Output SHA-256: <strong>${esc(v.active_both_sha256)}</strong>
        </div>`;
      if (v.ok) {
        showToast(`Verified ${plats.length}-way memcmp == 0 on ${v.layer_proj}`);
      } else {
        showToast(`Verification FAILED on ${v.layer_proj} (${v.modes_passed}/${v.modes_total} modes)`, true);
      }
    } catch (e) {
      pill.className = 'pill pill-neg';
      pill.textContent = 'FAILED';
      bodyEl.innerHTML = `<div class="rustc-banner fail">${esc(e.message)}</div>`;
      showToast(e.message, true);
    } finally {
      btn1.disabled = btn2.disabled = false;
    }
  }
  document.getElementById('ver-run-btn').addEventListener('click', () => runVerify(true));
  document.getElementById('ver-local-btn').addEventListener('click', () => runVerify(false));

  // Brick Forge
  const fgCorpus = document.getElementById('fg-corpus');
  const fgCustomWrap = document.getElementById('fg-custom-wrap');
  const fgCustomJson = document.getElementById('fg-custom-json');
  fgCustomJson.value = JSON.stringify(DEFAULT_CUSTOM_TASKS, null, 2);
  fgCorpus.addEventListener('change', () => {
    fgCustomWrap.style.display = fgCorpus.value === 'custom' ? 'flex' : 'none';
  });

  async function refreshForgeJobs() {
    try {
      const d = await fetchJson('/api/forge/status');
      const jobs = d.jobs || [];
      const wrap = document.getElementById('fg-jobs-list');
      if (!jobs.length) {
        wrap.innerHTML = '<div class="empty-state">No forge jobs launched in this session yet.</div>';
        return;
      }
      let anyRunning = false;
      wrap.innerHTML = jobs.map((j) => {
        if (j.status === 'running') anyRunning = true;
        const pCls = j.status === 'completed' ? 'pill-pos' : (j.status === 'failed' ? 'pill-neg' : 'pill-warn');
        const mountBtn = (j.status === 'completed' && !j.dry_run && j.sha256 && daemonHasModel)
          ? `<button class="btn btn-sm btn-pos" type="button" data-fg-mount="${esc(j.out_path)}" data-fg-name="${esc(j.brick_name)}" data-fg-sha="${esc(j.sha256)}">Hot-Mount Brick</button>`
          : '';
        return `<div class="forge-job-row">
          <div class="forge-job-head">
            <div><strong class="mono">${esc(j.brick_name)}</strong> <span style="font-size:12.5px;color:var(--ink-muted);">(${esc(j.corpus)}${j.dry_run ? ' · dry-run' : ''})</span></div>
            <div style="display:flex;gap:8px;align-items:center;"><span class="pill ${pCls}">${esc(j.status)}</span>${mountBtn}</div>
          </div>
          <pre class="code-out" style="min-height:90px;max-height:220px;">${esc(j.log_tail || 'Starting...')}</pre>
        </div>`;
      }).join('');

      wrap.querySelectorAll('button[data-fg-mount]').forEach((btn) => {
        btn.addEventListener('click', async () => {
          btn.disabled = true;
          try {
            const j = await fetchJson('/bricks/mount', {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({ name: btn.dataset.fgName, path: btn.dataset.fgMount, sha256: btn.dataset.fgSha, sign: 1 }),
            });
            showToast(`Hot-mounted ${j.name}!`);
            await refreshAll();
          } catch (e) {
            showToast(e.message, true);
            btn.disabled = false;
          }
        });
      });

      clearTimeout(forgePollTimer);
      if (anyRunning) forgePollTimer = setTimeout(refreshForgeJobs, 1500);
    } catch (e) {
      showToast(`Forge poll error: ${e.message}`, true);
    }
  }

  document.getElementById('fg-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const nameInput = document.getElementById('fg-name');
    if (!nameInput.reportValidity()) return;
    const payload = {
      brick_name: nameInput.value.trim(),
      corpus: fgCorpus.value,
      dry_run: document.getElementById('fg-mode').value === 'dry',
      epochs: Number(document.getElementById('fg-epochs').value) || 4,
    };
    if (payload.corpus === 'custom') {
      try { payload.custom_tasks = JSON.parse(fgCustomJson.value); }
      catch (err) { showToast(`Invalid custom JSON: ${err.message}`, true); return; }
    }
    try {
      const d = await fetchJson('/api/forge/start', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
      showToast(`Launched ${d.job_id}`);
      await refreshForgeJobs();
    } catch (err) {
      showToast(err.message, true);
    }
  });
  document.getElementById('fg-refresh-btn').addEventListener('click', refreshForgeJobs);

  document.getElementById('copy-toml-btn').addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(document.getElementById('live-toml-pre').textContent);
      showToast('Copied live kf.toml');
    } catch (err) {
      showToast(`Clipboard unavailable: ${err.message}`, true);
    }
  });
  document.getElementById('refresh-all-btn').addEventListener('click', refreshAll);

  refreshAll();
  setInterval(() => { refreshRack(); }, 10000);
})();
