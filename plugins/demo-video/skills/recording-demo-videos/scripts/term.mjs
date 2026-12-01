// Terminal scenes: helpers for a storyboard that drives a CLI (Claude Code, any TUI) inside a browser terminal served by
// ttyd, so record_demo.mjs can film it with the same in-page camera. Import from your storyboard:
//   import { openTerminal, run, type, paste, waitFor, waitPrompt, zoomRows, markRows } from '<plugin>/scripts/term.mjs';
// Serve the shell on loopback only (a writable shell on 0.0.0.0 is a hole):  ttyd -i lo -p 7681 -W bash
// then record with  node record_demo.mjs --url http://127.0.0.1:7681 --storyboard ./storyboard.mjs
// Notes (1.3.0): ttyd's own -t options may be dropped (its JSON breaks), so the page sets xterm options itself; the DOM
// renderer keeps text crisp under the camera zoom; xterm's fit over-estimates columns for some fonts, so the glyph
// advance is measured and the terminal resized; TUI dialogs render at the bottom, so a narrower terminal (cols) keeps
// them inside the zoom; keyboard.type drops Hangul, so text goes through xterm's paste path.
// 1.8.0: xterm 5 (ttyd 1.7.x) has no setOption, so options go through t.options there (start ttyd with
// -t rendererType=dom); lineHeight and padLeft are options (a red box's 8 px border drawn inward covers the first letter
// when the text starts at x 5); rowBoxes() measures rows to box one line each without touching the next, and
// sideNotes() writes a label beside a row (a step number, a count) in the page itself.

export const TERM_URL = 'http://127.0.0.1:7681/';

export async function openTerminal(page, siteUrl = TERM_URL, { fontSize = 22, lineHeight = 1.1, padLeft = 0, cols: wantCols = 0, font = 'NanumGothicCoding, DejaVu Sans Mono, monospace', background = '#0b0f14' } = {}) {
  await page.goto(siteUrl, { waitUntil: 'load' });
  await page.waitForSelector('.xterm', { timeout: 15000 });
  await page.waitForTimeout(1500);
  await page.evaluate(([fs, lh, ff, bg]) => {
    const t = window.term;
    // xterm 4 has setOption; xterm 5 (ttyd 1.7.x) has an options object and takes its renderer from ttyd's -t flag
    const set = (k, v) => (typeof t.setOption === 'function' ? t.setOption(k, v) : (t.options[k] = v));
    if (typeof t.setOption === 'function') set('rendererType', 'dom');
    set('fontSize', fs); set('lineHeight', lh);
    set('fontFamily', ff); set('cursorBlink', false);
    set('theme', { background: bg, foreground: '#e8edf2', cursor: '#e8edf2', selection: '#2a3a55', selectionBackground: '#2a3a55' });
    window.dispatchEvent(new Event('resize'));
  }, [fontSize, lineHeight, font, background]);
  if (padLeft > 0) await page.addStyleTag({ content: `.xterm { padding-left: ${padLeft}px !important; }` });
  await page.waitForTimeout(600);
  await page.evaluate(([wantCols, padLeft]) => {
    const t = window.term; const probe = document.createElement('span');
    const get = k => (typeof t.getOption === 'function' ? t.getOption(k) : t.options[k]);
    probe.style.cssText = 'position:absolute;visibility:hidden;white-space:pre;left:0;top:0';
    probe.style.fontFamily = get('fontFamily'); probe.style.fontSize = get('fontSize') + 'px';
    probe.textContent = 'M'.repeat(100); document.body.appendChild(probe);
    const cw = probe.getBoundingClientRect().width / 100; probe.remove();
    let cols = Math.floor((window.innerWidth - 20 - padLeft) / cw);
    if (wantCols > 0) cols = Math.min(cols, wantCols);
    if (cw > 1 && cols < t.cols) t.resize(cols, t.rows);
    window.__termCols = { cw, cols: t.cols, rows: t.rows };
  }, [wantCols, padLeft]);
  await page.waitForTimeout(500);
  console.log('terminal', JSON.stringify(await page.evaluate(() => window.__termCols)));
}

/** Visible lines (DOM renderer). */
export const screenText = page => page.evaluate(() => [...document.querySelectorAll('.xterm-rows > div')].map(d => d.textContent.replace(/\s+$/, '')).join('\n'));

/** Send text through xterm's paste path (Hangul and other IME text survive; keyboard.type drops them). */
export const paste = (page, text) => page.evaluate(t => window.term.paste(t), text);

/** One shell line: paste, then Enter. */
export async function run(page, line) { await paste(page, line); await page.waitForTimeout(250); await page.keyboard.press('Enter'); }

/** Type slowly like a person (ASCII only). */
export async function type(page, text, delay = 55) { await page.keyboard.type(text, { delay }); }

/** Wait until text shows on screen; returns true/false. */
export async function waitFor(page, needle, timeoutMs = 60000) {
  const t0 = Date.now();
  while (Date.now() - t0 < timeoutMs) {
    if ((await screenText(page)).includes(needle)) return true;
    await page.waitForTimeout(300);
  }
  console.warn(`waitFor timed out: ${JSON.stringify(needle)}`);
  return false;
}

/** Claude Code's input prompt (❯). */
export const waitPrompt = (page, timeoutMs = 90000) => waitFor(page, '❯', timeoutMs);

// The rows containing the needles (first..last), through the camera's own mapping: 'aim' gives them in the camera's
// untransformed page coordinates, 'frame' gives { rect } where the frame shows them. Measured and mapped in one page
// call, so a camera move under way cannot come between the two. null when the first needle is not on screen.
const measureRows = (page, firstNeedle, lastNeedle, how) => page.evaluate(([a, b, how]) => {
  const rows = [...document.querySelectorAll('.xterm-rows > div')];
  const i = rows.findIndex(r => r.textContent.includes(a));
  let j = rows.length - 1;
  for (let k = rows.length - 1; k >= 0; k--) if (rows[k].textContent.includes(b)) { j = k; break; }
  if (i < 0) return null;
  const ra = rows[i].getBoundingClientRect(), rb = rows[Math.max(i, j)].getBoundingClientRect();
  const client = { left: ra.left, top: ra.top, right: ra.right, bottom: rb.bottom };
  if (how !== 'frame') return window.__cam.fromClient(client);
  const text = rows.slice(i, Math.max(i, j) + 1).map(r => r.textContent.replace(/\s+$/, '')).join('\n');
  return { rect: window.__cam.frameRect(window.__cam.fromClient(client, true)), text };
}, [firstNeedle, lastNeedle, how]);

/** Rows containing the needles (first..last) as a page rectangle, in the camera's untransformed page coordinates (as
 *  window.__cam.rect gives an element's: layout px under --layout). Needs the camera (rec.install()). */
export async function rowsRect(page, firstNeedle, lastNeedle) { return measureRows(page, firstNeedle, lastNeedle, 'aim'); }

/** Zoom the camera onto the rows between two needles; falls back to a wide shot when the text is not on screen. */
export async function zoomRows(rec, page, key, firstNeedle, lastNeedle, opts = {}, label) {
  const r = await rowsRect(page, firstNeedle, lastNeedle);
  if (!r) { console.warn(`zoomRows: ${firstNeedle} not on screen`); return rec.reset(key, label); }
  const w = Math.min(r.w, opts.maxW ?? 1900);  // never crop the right edge of wrapped lines
  return rec.region(key, r.x, r.y, w, r.h, { pad: opts.pad ?? 28, kmax: opts.kmax ?? 1.6, anchorTop: true }, label);
}

/** Say where the rows between two needles are on the frame, moving nothing (rec.mark for terminal rows): a "mark"
 *  entry with "rect" in the camlog, and the rows' own text in the take's frame text. The text not on screen →
 *  missing: true, a warning, and null. */
export async function markRows(rec, page, key, firstNeedle, lastNeedle, label) {
  const found = await measureRows(page, firstNeedle, lastNeedle, 'frame');
  if (!found) return rec.markRect(key, null, label, `${firstNeedle} not on screen`);
  return rec.markRect(key, found.rect ?? undefined, label, undefined, undefined, found.text);   // off the frame: no rect
}

/** One highlight box per terminal row, in frame pixels, for a clip script's "box" (1.8.0). specs: [[needle, nth], ...]
 *  (nth counts the rows that contain the needle, from 1, so two identical lines can be told apart). Each box runs from
 *  x 14 to 14 px past the row's last letter and from 1 px above the row to 1 px below it plus `grow`, so the border,
 *  drawn 8 px inward, sits in the gap between rows: give the terminal lineHeight >= 1.5 and padLeft >= 24 for that gap.
 *  Measure with the camera at rest and unzoomed (rec.reset()), where page pixels are frame pixels. A spec whose row is not
 *  on screen comes back with missing: true and no box. */
export const rowBoxes = (page, specs, { grow = 0 } = {}) => page.evaluate(([specs, grow]) => {
  const rows = [...document.querySelectorAll('.xterm-rows > div')];
  return specs.map(([needle, nth = 1]) => {
    const r = rows.filter(x => x.textContent.includes(needle))[nth - 1];
    if (!r) return { needle, nth, missing: true };
    const range = document.createRange(); range.selectNodeContents(r);
    const right = Math.max(...[...range.getClientRects()].filter(x => x.width > 0).map(x => x.right));
    const b = r.getBoundingClientRect();
    return { needle, nth, text: r.textContent.replace(/\s+$/, ''), row: { top: b.top, bottom: b.bottom, right },
             box: [14, Math.round(b.top) - 1, Math.round(right), Math.round(b.bottom - b.top) + 2 + grow] };
  });
}, [specs, grow]);

/** Labels beside rows, drawn in the page so the camera films them (1.8.0): items [{needle, nth, text, color}], all at
 *  one x (default: 70 px past the widest of those rows). Replaces the labels shown before; sideNotes(page, []) clears. */
export const sideNotes = (page, items, { x = null, font = 'bold 30px NanumSquare, NanumGothic, sans-serif' } = {}) =>
  page.evaluate(([items, x, font]) => {
    document.querySelectorAll('.demo-side-note').forEach(e => e.remove());
    const rows = [...document.querySelectorAll('.xterm-rows > div')];
    const found = items.map(it => ({ it, r: rows.filter(x => x.textContent.includes(it.needle))[(it.nth || 1) - 1] }))
      .filter(f => f.r);
    const rightOf = r => { const g = document.createRange(); g.selectNodeContents(r);
      return Math.max(...[...g.getClientRects()].filter(q => q.width > 0).map(q => q.right)); };
    const left = x ?? Math.round(Math.max(0, ...found.map(f => rightOf(f.r))) + 70);
    for (const { it, r } of found) {
      const b = r.getBoundingClientRect(), d = document.createElement('div');
      d.className = 'demo-side-note'; d.textContent = it.text;
      d.style.cssText = `position:fixed;left:${left}px;top:${b.top}px;height:${b.height}px;line-height:${b.height}px;` +
        `font:${font};white-space:nowrap;z-index:50;color:${it.color || '#ffd60a'}`;
      document.body.appendChild(d);
    }
    return { x: left, shown: found.length, missing: items.length - found.length };
  }, [items, x, font]);

