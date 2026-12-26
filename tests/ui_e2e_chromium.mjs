#!/usr/bin/env node
/**
 * Real Headless Chromium UI/UX, E2E, and Visual Screenshot Test Suite (zero npm deps, Node 24 native WebSocket + CDP).
 *
 * Drives `/usr/bin/chromium` against a live `kf serve` instance:
 *   - Verifies zero console errors, zero uncaught exceptions, zero broken static assets, self-hosted fonts loaded
 *   - Verifies zero horizontal overflow on Desktop (1440x900) and Mobile (390x844) for `/` and `/studio`
 *   - Drives interactive clicks across Product Site + all 5 Studio tabs (Rack, Playground/A-B-C/rustc, 4-Way Verifier, Forge, Export)
 *   - Captures real PNG screenshots into `.impeccable/review/` for multimodal visual inspection & blind review
 */
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';

const BASE_URL = process.env.KF_TEST_URL || 'http://127.0.0.1:8765';
const LIVE_GPU = process.env.KF_LIVE_GPU !== '0';
const EXPECT_BRICKS = Number(process.env.KF_EXPECT_BRICKS || 0);
const OUT_DIR = process.env.KF_SHOT_DIR || path.resolve('.impeccable/review');
const CDP_PORT = Number(process.env.KF_CDP_PORT || 19222);

fs.mkdirSync(OUT_DIR, { recursive: true });

function sleep(ms) { return new Promise((r) => setTimeout(r, ms)); }

async function waitForCdp(port) {
  let lastErr = null;
  for (let i = 0; i < 60; i++) {
    try {
      const r = await fetch(`http://127.0.0.1:${port}/json/list`);
      if (r.ok) {
        const list = await r.json();
        const page = list.find((t) => t.type === 'page' && t.webSocketDebuggerUrl);
        if (page) return page.webSocketDebuggerUrl;
      }
    } catch (err) {
      lastErr = err;
    }
    await sleep(200);
  }
  throw new Error(`Timed out waiting for Chromium CDP endpoint (${lastErr ? lastErr.message : 'no page target'})`);
}

class CdpClient {
  constructor(ws) {
    this.ws = ws;
    this.seq = 0;
    this.pending = new Map();
    this.errors = [];
    this.failedReqs = [];
    ws.addEventListener('message', (ev) => {
      const msg = JSON.parse(ev.data);
      if (msg.id && this.pending.has(msg.id)) {
        const { resolve, reject } = this.pending.get(msg.id);
        this.pending.delete(msg.id);
        if (msg.error) reject(new Error(msg.error.message || JSON.stringify(msg.error)));
        else resolve(msg.result);
      } else if (msg.method === 'Runtime.exceptionThrown') {
        this.errors.push(`JS exception: ${JSON.stringify(msg.params.exceptionDetails)}`);
      } else if (msg.method === 'Log.entryAdded' && msg.params.entry.level === 'error') {
        this.errors.push(`Console error: ${msg.params.entry.text}`);
      } else if (msg.method === 'Network.responseReceived') {
        const st = msg.params.response.status;
        const url = msg.params.response.url;
        if (st >= 400 && !url.includes('favicon.ico')) {
          this.failedReqs.push(`${st} ${url}`);
        }
      }
    });
  }

  send(method, params = {}) {
    const id = ++this.seq;
    return new Promise((resolve, reject) => {
      this.pending.set(id, { resolve, reject });
      this.ws.send(JSON.stringify({ id, method, params }));
    });
  }

  async eval(expr) {
    const res = await this.send('Runtime.evaluate', {
      expression: `(async () => { ${expr} })()`,
      awaitPromise: true,
      returnByValue: true,
    });
    if (res.exceptionDetails) {
      throw new Error(`Eval error: ${JSON.stringify(res.exceptionDetails)}`);
    }
    return res.result ? res.result.value : undefined;
  }

  async setViewport(width, height, mobile = false) {
    await this.send('Emulation.setDeviceMetricsOverride', {
      width, height, deviceScaleFactor: mobile ? 2 : 1, mobile,
    });
    await sleep(180);
  }

  async goto(url) {
    await this.send('Page.navigate', { url });
    await sleep(700);
    await this.eval(`await document.fonts.ready; return true;`);
  }

  async waitFor(predicateExpr, timeoutMs = 45000) {
    const start = Date.now();
    while (Date.now() - start < timeoutMs) {
      const ok = await this.eval(`return Boolean(${predicateExpr});`);
      if (ok) return true;
      await sleep(300);
    }
    throw new Error(`Timed out waiting for: ${predicateExpr}`);
  }

  async shot(filename, fullPage = true) {
    const params = { format: 'png', captureBeyondViewport: fullPage };
    if (fullPage) {
      const metrics = await this.send('Page.getLayoutMetrics');
      const sz = metrics.cssContentSize || metrics.contentSize;
      params.clip = { x: 0, y: 0, width: Math.ceil(sz.width), height: Math.ceil(Math.min(sz.height, 4200)), scale: 1 };
    }
    const { data } = await this.send('Page.captureScreenshot', params);
    const out = path.join(OUT_DIR, filename);
    fs.writeFileSync(out, Buffer.from(data, 'base64'));
    console.log(`  [shot] ${out} (${(fs.statSync(out).size / 1024).toFixed(1)} KiB)`);
    return out;
  }
}

const chrome = spawn('/usr/bin/chromium', [
  '--headless=new',
  '--disable-gpu',
  '--no-sandbox',
  `--remote-debugging-port=${CDP_PORT}`,
  '--window-size=1440,900',
  'about:blank',
], { stdio: 'ignore' });

try {
  const wsUrl = await waitForCdp(CDP_PORT);
  const ws = new WebSocket(wsUrl);
  await new Promise((res, rej) => { ws.addEventListener('open', res); ws.addEventListener('error', rej); });
  const cdp = new CdpClient(ws);
  await cdp.send('Page.enable');
  await cdp.send('Runtime.enable');
  await cdp.send('Network.enable');
  await cdp.send('Log.enable');

  // --- 1. PRODUCT WEBSITE (/) DESKTOP & MOBILE ---
  console.log('=== 1. Testing Product Website (/) ===');
  await cdp.setViewport(1440, 900, false);
  await cdp.goto(`${BASE_URL}/`);
  await cdp.waitFor(`document.querySelector('#bench-bricks .bench-row') !== null`);

  const siteMetrics = await cdp.eval(`
    const fonts = Array.from(document.fonts).filter(f => f.status === 'loaded').map(f => f.family);
    const h1 = document.querySelector('h1').getBoundingClientRect();
    const cta = document.querySelector('.opening-actions a').getBoundingClientRect();
    return {
      overflow: document.documentElement.scrollWidth - window.innerWidth,
      fonts: Array.from(new Set(fonts)),
      h1Bottom: Math.round(h1.bottom),
      ctaBottom: Math.round(cta.bottom),
      daemonPill: document.querySelector('#nav-daemon-pill').textContent.trim(),
    };
  `);
  console.log('  Site desktop metrics:', JSON.stringify(siteMetrics));
  if (siteMetrics.overflow > 1) throw new Error(`Site desktop horizontal overflow: ${siteMetrics.overflow}px`);
  if (siteMetrics.ctaBottom > 900) throw new Error(`Primary CTA below fold at 900px: ${siteMetrics.ctaBottom}`);
  if (siteMetrics.fonts.length < 2) throw new Error(`Expected self-hosted fonts loaded, got: ${siteMetrics.fonts}`);

  // Interactive MCP tab switching
  await cdp.eval(`document.querySelector('[data-tab="codex"]').click();`);
  const codexTxt = await cdp.eval(`return document.querySelector('#snippet-code').textContent;`);
  if (!codexTxt.includes('[mcp_servers.kingfisher]')) throw new Error('Codex tab did not switch');
  await cdp.eval(`document.querySelector('[data-tab="toml"]').click();`);
  const tomlTxt = await cdp.eval(`return document.querySelector('#snippet-code').textContent;`);
  if (!tomlTxt.includes('[anchor]')) throw new Error('kf.toml tab did not load');
  await cdp.eval(`document.querySelector('[data-tab="agy"]').click();`);

  await cdp.shot('site-desktop-fold.png', false);
  await cdp.shot('site-desktop-full.png', true);

  await cdp.setViewport(390, 844, true);
  await sleep(250);
  const siteMobOv = await cdp.eval(`return document.documentElement.scrollWidth - window.innerWidth;`);
  console.log('  Site mobile overflow:', siteMobOv);
  if (siteMobOv > 1) throw new Error(`Site mobile horizontal overflow: ${siteMobOv}px`);
  await cdp.shot('site-mobile-fold.png', false);

  // --- 2. BRICK STUDIO (/studio) DESKTOP & MOBILE ---
  console.log('=== 2. Testing Live Brick Studio (/studio) ===');
  await cdp.setViewport(1440, 900, false);
  await cdp.goto(`${BASE_URL}/studio`);
  await cdp.waitFor(`Number(document.querySelector('#catalog-count').textContent) >= 1`);

  const rackInfo = await cdp.eval(`return {
    status: document.querySelector('#studio-status-pill').textContent.trim(),
    mounted: Number(document.querySelector('#rack-count').textContent),
    catalog: Number(document.querySelector('#catalog-count').textContent),
    overflow: document.documentElement.scrollWidth - window.innerWidth,
  };`);
  console.log('  Studio rack info:', JSON.stringify(rackInfo));
  if (rackInfo.overflow > 1) throw new Error(`Studio desktop overflow: ${rackInfo.overflow}px`);
  if (EXPECT_BRICKS > 0 && rackInfo.mounted < EXPECT_BRICKS) {
    throw new Error(`Expected >= ${EXPECT_BRICKS} mounted bricks, got ${rackInfo.mounted}`);
  }

  // Live sign toggle in Rack if GPU is attached
  if (LIVE_GPU && rackInfo.mounted > 0) {
    await cdp.eval(`document.querySelector('button[data-sign-brick][data-sign="-1"]').click();`);
    await cdp.waitFor(`document.querySelector('#last-toggle-readout').textContent.includes('-1')`);
    const togTxt = await cdp.eval(`return document.querySelector('#last-toggle-readout').textContent;`);
    console.log('  Live UI sign toggle:', togTxt);
    // Restore +1
    await cdp.eval(`document.querySelector('button[data-sign-brick][data-sign="1"]').click();`);
    await cdp.waitFor(`document.querySelector('#last-toggle-readout').textContent.includes('+1')`);
  }
  await cdp.shot('studio-rack-desktop.png', false);

  // --- 3. PLAYGROUND + LIVE RUSTC + A/B/C ---
  console.log('=== 3. Testing Playground, rustc Sandbox & A/B/C ===');
  await cdp.eval(`document.querySelector('[data-view="playground"]').click();`);
  await sleep(200);
  if (LIVE_GPU && rackInfo.mounted > 0) {
    await cdp.eval(`document.querySelector('#pg-run-btn').click();`);
    await cdp.waitFor(`!document.querySelector('#pg-run-btn').disabled && document.querySelector('#pg-meta').textContent.includes('tok/s')`, 45000);
    const pgMeta = await cdp.eval(`return document.querySelector('#pg-meta').textContent.trim();`);
    console.log('  Playground live gen:', pgMeta);

    await cdp.eval(`document.querySelector('#pg-rustc-btn').click();`);
    await cdp.waitFor(`document.querySelector('#pg-rustc-res').textContent.includes('sandbox_v2')`, 30000);
    const rRes = await cdp.eval(`return document.querySelector('#pg-rustc-res').textContent.trim();`);
    console.log('  Playground rustc:', rRes.split('\n')[0]);
    if (!rRes.includes('PASSED')) throw new Error(`Expected AuditTrail rustc PASS, got: ${rRes}`);

    // Live A/B/C (+1 vs 0 vs -1) + compile all 3
    await cdp.eval(`document.querySelector('#abc-run-btn').click();`);
    await cdp.waitFor(`!document.querySelector('#abc-run-btn').disabled && document.querySelectorAll('#abc-grid .abc-col').length === 3`, 90000);
    await cdp.eval(`document.querySelector('#abc-rustc-all-btn').click();`);
    await cdp.waitFor(`!document.querySelector('#abc-rustc-all-btn').disabled && [0,1,2].every(i => document.querySelector('#abc-rustc-' + i).textContent.includes('rustc'))`, 30000);
    const abcChecks = await cdp.eval(`return [0,1,2].map(i => document.querySelector('#abc-rustc-' + i).textContent.trim());`);
    console.log('  Live A/B/C rustc:', JSON.stringify(abcChecks));
    if (!abcChecks[0].includes('COMPILE_OK')) throw new Error(`A/B/C +1 failed: ${abcChecks[0]}`);
    if (!abcChecks[1].includes('FAIL') || !abcChecks[2].includes('FAIL')) {
      throw new Error(`Expected 0 & -1 to fail rustc dissociation, got: ${JSON.stringify(abcChecks)}`);
    }
  }
  await cdp.shot('studio-playground-desktop.png', true);

  // --- 4. 4-WAY ZERO-FP VERIFIER ---
  console.log('=== 4. Testing Cross-ISA Verifier Tab ===');
  await cdp.eval(`document.querySelector('[data-view="verify"]').click();`);
  await sleep(200);
  if (LIVE_GPU && rackInfo.mounted > 0) {
    await cdp.eval(`document.querySelector('#ver-run-btn').click();`);
    await cdp.waitFor(`document.querySelector('#ver-status-pill').textContent.includes('PASS')`, 45000);
    const vPill = await cdp.eval(`return document.querySelector('#ver-status-pill').textContent.trim();`);
    console.log('  Live Verifier result:', vPill);
  }
  await cdp.shot('studio-verify-desktop.png', false);

  // --- 5. BRICK FORGE (DRY-RUN SANDBOX_V2 LIVE JOB) ---
  console.log('=== 5. Testing Brick Forge Job Runner ===');
  await cdp.eval(`document.querySelector('[data-view="forge"]').click();`);
  await sleep(200);
  await cdp.eval(`
    document.querySelector('#fg-name').value = 'ui_verified_brick';
    document.querySelector('#fg-corpus').value = 'concurrency';
    document.querySelector('#fg-mode').value = 'dry';
    document.querySelector('#fg-start-btn').click();
  `);
  await cdp.waitFor(`document.querySelector('#fg-jobs-list').textContent.includes('completed') && document.querySelector('#fg-jobs-list').textContent.includes('11 anti-cheat gates')`, 30000);
  console.log('  Brick Forge live sandbox_v2 dry-run job COMPLETED in UI!');
  await cdp.shot('studio-forge-desktop.png', false);

  // --- 6. EXPORT TAB + MOBILE STUDIO ---
  console.log('=== 6. Testing Export Tab & Mobile Studio (390x844) ===');
  await cdp.eval(`document.querySelector('[data-view="export"]').click();`);
  await cdp.waitFor(`document.querySelector('#live-toml-pre').textContent.includes('[anchor]')`);
  await cdp.setViewport(390, 844, true);
  await cdp.eval(`document.querySelector('[data-view="rack"]').click();`);
  await sleep(250);
  const stMobOv = await cdp.eval(`return document.documentElement.scrollWidth - window.innerWidth;`);
  console.log('  Studio mobile overflow:', stMobOv);
  if (stMobOv > 1) throw new Error(`Studio mobile overflow: ${stMobOv}px`);
  await cdp.shot('studio-mobile-rack.png', false);

  if (cdp.errors.length > 0) throw new Error(`Browser console/JS errors:\n${cdp.errors.join('\n')}`);
  if (cdp.failedReqs.length > 0) throw new Error(`Failed HTTP requests:\n${cdp.failedReqs.join('\n')}`);
  console.log('=== ALL CHROMIUM UI/UX & LIVE E2E TESTS PASSED (0 errors, 0 failed requests, 0 overflow) ===');
  ws.close();
} finally {
  chrome.kill('SIGTERM');
}
