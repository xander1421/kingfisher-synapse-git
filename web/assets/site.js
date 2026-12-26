(() => {
  const SNIPPETS = {
    agy: `{
  "mcpServers": {
    "kingfisher": {
      "command": "kf-mcp",
      "env": { "KF_URL": "http://127.0.0.1:8765" }
    }
  }
}`,
    codex: `[mcp_servers.kingfisher]
command = "kf-mcp"
env = { KF_URL = "http://127.0.0.1:8765" }`,
    claude: `{
  "mcpServers": {
    "kingfisher": {
      "type": "stdio",
      "command": "kf-mcp",
      "args": [],
      "env": { "KF_URL": "http://127.0.0.1:8765" }
    }
  }
}`,
    toml: `[anchor]
model_id = "Qwen/Qwen3-4B"
device = "auto"
gate_mode = "mean"

[[bricks]]
name = "domain_a_linux"
path = "v21_bricks/brick_A_v21_s42_linux_cuda.kfbrick"
sha256 = "57b89df25d8d9e2f898f96400fa12f7cebb9fefc7936b25d93f4fd6f1a954ed5"
sign = 1

[[bricks]]
name = "domain_b_mac"
path = "v21_bricks/brick_B_v21_s42_mac_mps.kfbrick"
sha256 = "f4fd7e94497406ef35a6fb4b93110684942bdbb1adefde5cead8275eadb1b30e"
sign = 1

[[bricks]]
name = "domain_c_concurrency"
path = "bricks/brick_C_concurrency_mac_mps.kfbrick"
sha256 = "7eaa8bde42692e513850a3c95f04cf5064e3d0f5581484352aaf758f5ab24705"
sign = 1

[[bricks]]
name = "domain_d_traits_lifetimes"
path = "bricks/brick_D_traits_lifetimes_mac_mps.kfbrick"
sha256 = "4ef0eba942f07de3c064e65ac2cc38c494af583f74183e06fded379c7724a608"
sign = 1`
  };

  const DEFAULT_AUDIT_PROMPT = `Fix this Rust code:
\`\`\`rust
use std::cell::RefCell;

pub struct AuditTrail {
    entries: RefCell<Vec<String>>,
}

impl AuditTrail {
    pub fn new() -> Self { Self { entries: RefCell::new(Vec::new()) } }
    pub fn append(&self, msg: &str) { self.entries.borrow_mut().push(msg.to_string()); }
    pub fn first_entry(&self) -> &str { &self.entries.borrow()[0] }
}

fn main() {
    let a = AuditTrail::new();
    a.append("boot");
    assert_eq!(a.first_entry(), "boot");
}
\`\`\`

Compiler error:
error[E0515]: cannot return value referencing temporary value
  --> src/main.rs:11:41

Return ONLY the complete fixed \`\`\`rust ... \`\`\` code block without changing \`fn main()\`.`;

  const DEFAULT_SYS = 'You are a Rust compiler repair assistant. Fix the Rust code so it compiles cleanly and passes all assertions in `fn main()` without modifying `fn main()`. Output ONLY a single ```rust ... ``` code block containing the complete fixed Rust file.';

  let daemonLive = false;
  let activeTab = 'agy';

  const navPill = document.getElementById('nav-daemon-pill');
  const benchTitleText = document.getElementById('bench-title-text');
  const benchBadge = document.getElementById('bench-source-badge');
  const benchBricks = document.getElementById('bench-bricks');
  const benchStatus = document.getElementById('bench-toggle-status');
  const benchIsaGrid = document.getElementById('bench-isa-grid');
  const benchDigest = document.getElementById('bench-digest');
  const heroVerifyBtn = document.getElementById('hero-verify-btn');
  const snippetCode = document.getElementById('snippet-code');
  const snippetPanel = document.getElementById('snippet-panel');
  const copyBtn = document.getElementById('copy-snippet-btn');

  function esc(s) {
    return String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  }

  const tabBtns = Array.from(document.querySelectorAll('.tab-btn'));
  function renderSnippet(key) {
    activeTab = key;
    snippetCode.textContent = SNIPPETS[key] || '';
    if (snippetPanel) snippetPanel.setAttribute('aria-labelledby', 'tab-' + key);
    tabBtns.forEach((btn) => {
      const on = btn.dataset.tab === key;
      btn.classList.toggle('active', on);
      btn.setAttribute('aria-selected', on ? 'true' : 'false');
    });
  }

  tabBtns.forEach((btn, idx) => {
    btn.addEventListener('click', () => renderSnippet(btn.dataset.tab));
    btn.addEventListener('keydown', (e) => {
      if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') {
        e.preventDefault();
        const next = tabBtns[(idx + (e.key === 'ArrowRight' ? 1 : -1) + tabBtns.length) % tabBtns.length];
        next.focus();
        renderSnippet(next.dataset.tab);
      }
    });
  });

  copyBtn.addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(snippetCode.textContent);
      copyBtn.textContent = 'Copied';
      setTimeout(() => { copyBtn.textContent = 'Copy'; }, 1400);
    } catch {
      copyBtn.textContent = 'Select & Copy';
    }
  });

  function renderBricks(bricks, live) {
    if (!bricks || !bricks.length) {
      benchBricks.innerHTML = `<div class="bench-row"><div class="bench-brick-meta"><span class="bench-brick-name">No bricks mounted</span><span class="bench-brick-sub">Open Brick Studio to mount from disk catalog</span></div></div>`;
      return;
    }
    benchBricks.innerHTML = bricks.map((b) => {
      const sha = (b.sha256 || '').slice(0, 12);
      const sg = Number(b.sign);
      const dis = live ? '' : 'disabled';
      return `<div class="bench-row">
        <div class="bench-brick-meta">
          <span class="bench-brick-name">${esc(b.name)}</span>
          <span class="bench-brick-sub num">${esc(b.source_host || 'unknown')} · r${esc(b.rank || 16)} · ${esc(b.n_keys || 0)} keys · ${esc(sha)}...</span>
        </div>
        <div class="sign-seg" role="group" aria-label="Sign toggle for ${esc(b.name)}">
          <button type="button" data-brick="${esc(b.name)}" data-sign="1" class="${sg === 1 ? 'is-pos' : ''}" ${dis}>+1</button>
          <button type="button" data-brick="${esc(b.name)}" data-sign="0" class="${sg === 0 ? 'is-zero' : ''}" ${dis}>0</button>
          <button type="button" data-brick="${esc(b.name)}" data-sign="-1" class="${sg === -1 ? 'is-neg' : ''}" ${dis}>-1</button>
        </div>
      </div>`;
    }).join('');

    if (live) {
      benchBricks.querySelectorAll('button[data-brick]').forEach((btn) => {
        btn.addEventListener('click', async () => {
          const name = btn.dataset.brick;
          const sign = Number(btn.dataset.sign);
          benchStatus.textContent = `toggling ${name}...`;
          try {
            const r = await fetch('/bricks/sign', {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({ name, sign }),
            });
            const data = await r.json();
            if (data.ok) {
              benchStatus.textContent = `${name} -> sign ${sign >= 0 ? '+' + sign : sign} in ${data.toggle_ms} ms`;
              await refreshLiveDaemon();
            } else {
              benchStatus.textContent = data.error || 'sign toggle failed';
            }
          } catch (e) {
            benchStatus.textContent = `toggle error: ${e.message}`;
          }
        });
      });
    }
  }

  async function refreshLiveDaemon() {
    try {
      const r = await fetch('/bricks');
      if (!r.ok) throw new Error(`HTTP ${r.status}`);
      const data = await r.json();
      if (!data.ok) throw new Error(data.error || 'unhealthy');
      daemonLive = data.device !== 'no_model';
      navPill.className = daemonLive ? 'pill pill-pos' : 'pill pill-warn';
      navPill.innerHTML = `<span class="dot"></span><span>${daemonLive ? esc(data.device.toUpperCase()) + ' live · ' + (data.bricks || []).length + ' bricks' : 'Web-only preview'}</span>`;
      if (benchTitleText) benchTitleText.textContent = daemonLive ? 'Live Calibration Bench' : 'Calibration Receipt (Read-Only)';
      benchBadge.className = daemonLive ? 'bench-badge live' : 'bench-badge';
      benchBadge.textContent = daemonLive ? `Live · ${data.model_id} (${data.device})` : 'Verified receipt · --no-model';
      heroVerifyBtn.disabled = !daemonLive;
      heroVerifyBtn.title = daemonLive ? 'Pack live mounted weights and verify cross-ISA memcmp == 0' : 'Start kf serve without --no-model to run live GPU verification';
      if (daemonLive) {
        renderBricks(data.bricks || [], true);
      } else {
        renderBricks([
          { name: 'domain_a_linux', source_host: 'linux_x86_64_cuda', rank: 16, n_keys: 15, sha256: '57b89df25d8d9e2f', sign: 1 },
          { name: 'domain_b_mac', source_host: 'darwin_arm64_mps', rank: 16, n_keys: 17, sha256: 'f4fd7e94497406ef', sign: 1 },
          { name: 'domain_c_concurrency', source_host: 'darwin_arm64_mps', rank: 16, n_keys: 4, sha256: '7eaa8bde42692e51', sign: 1 },
          { name: 'domain_d_traits_lifetimes', source_host: 'darwin_arm64_mps', rank: 16, n_keys: 7, sha256: '4ef0eba942f07de3', sign: 1 },
        ], false);
      }
      // Also refresh live kf.toml snippet
      try {
        const tr = await fetch('/api/config/toml');
        if (tr.ok) {
          SNIPPETS.toml = await tr.text();
          if (activeTab === 'toml') renderSnippet('toml');
        }
      } catch (err) {
        console.debug('kf.toml snippet fetch skipped:', err);
      }
    } catch {
      daemonLive = false;
      navPill.className = 'pill pill-zero';
      navPill.innerHTML = '<span class="dot"></span><span>Offline receipt</span>';
      if (benchTitleText) benchTitleText.textContent = 'Calibration Receipt (Read-Only)';
      benchBadge.className = 'bench-badge';
      benchBadge.textContent = 'Verified receipt · 477eefd';
      heroVerifyBtn.disabled = true;
      heroVerifyBtn.title = 'Start kf serve locally to run live cross-ISA proof';
      renderBricks([
        { name: 'domain_a_linux', source_host: 'linux_x86_64_cuda', rank: 16, n_keys: 15, sha256: '57b89df25d8d9e2f', sign: 1 },
        { name: 'domain_b_mac', source_host: 'darwin_arm64_mps', rank: 16, n_keys: 17, sha256: 'f4fd7e94497406ef', sign: 1 },
        { name: 'domain_c_concurrency', source_host: 'darwin_arm64_mps', rank: 16, n_keys: 4, sha256: '7eaa8bde42692e51', sign: 1 },
        { name: 'domain_d_traits_lifetimes', source_host: 'darwin_arm64_mps', rank: 16, n_keys: 7, sha256: '4ef0eba942f07de3', sign: 1 },
      ], false);
    }
  }

  heroVerifyBtn.addEventListener('click', async () => {
    if (!daemonLive) {
      window.location.href = '/studio';
      return;
    }
    heroVerifyBtn.disabled = true;
    const origHtml = heroVerifyBtn.innerHTML;
    heroVerifyBtn.textContent = 'Verifying cross-ISA...';
    benchStatus.textContent = 'packing real L35_down_proj activations...';
    try {
      const r = await fetch('/verify/kflo2', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ layer_proj: 'L35_down_proj', prompt: DEFAULT_AUDIT_PROMPT, system: DEFAULT_SYS }),
      });
      const v = await r.json();
      if (v.ok) {
        const plats = v.platforms || [];
        benchIsaGrid.innerHTML = plats.map((p) => `<div class="isa-cell"><strong>${esc(p)}</strong><span>memcmp == 0</span></div>`).join('');
        benchDigest.innerHTML = `<span>qx=<strong>${esc(v.qx)}</strong> · range <strong>[${esc(v.x_min)}, ${esc(v.x_max)}]</strong> · ${esc(v.modes_passed)}/${esc(v.modes_total)} modes · L1=${esc(v.active_both_l1)}</span><span>sha256 <strong>${esc((v.active_both_sha256 || '').slice(0, 16))}...</strong></span>`;
        benchStatus.textContent = `VERIFIED LIVE (${plats.length}-way memcmp == 0, tamper rc=2)`;
      } else {
        benchStatus.textContent = v.error || 'verification failed';
      }
    } catch (e) {
      benchStatus.textContent = `verify error: ${e.message}`;
    } finally {
      heroVerifyBtn.innerHTML = origHtml;
      heroVerifyBtn.disabled = false;
    }
  });

  renderSnippet('agy');
  refreshLiveDaemon();
})();
