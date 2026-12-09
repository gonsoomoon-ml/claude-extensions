#!/usr/bin/env python3
"""Deck QA: capture every slide with all build steps shown, check it, and dump the translatable strings.

usage: python3 capture.py <index.html | url> <outdir> [--lang en] [--fonts both|installed|noto] [--noember]
                          [--steps] [--no-phone] [--inventory keys.json]

  --lang en     render the English side (?lang=en)
  --fonts       which font conditions to check. both (default) = the fonts installed here, then "Noto Sans KR" forced for
                Latin too — what a visitor without Amazon Ember sees, where Latin runs wider. --noember = --fonts noto
  --steps       also write sNN-k.png for every build step k of a slide that has builds (the states a presenter clicks through)
  --no-phone    skip the phone pass (390 x 844, the reading view)
  --inventory   write every translatable string (slide, tag, class, key) to a JSON file — the keys of en.json

Writes <outdir>/sNN.png per slide, phone.png and report.json; prints one line per slide plus its issues. Exit 1 on any issue.
Issue kinds, canvas:  past-right / past-bottom (off the 1280x720 canvas), nowrap-clip (a one-line label clipped),
  past-box-right / past-box-bottom (text outside its nearest bordered or filled box),
  small-text (under 20 px, 18 px in English; the --cite size is exempt), too-many-sizes (over three sizes besides --cite),
  img-no-alt, img-broken, embed-no-referrer (a YouTube player without referrerpolicy answers "Error 153"),
  link-broken (a link to "#5", "#5.2" or "#name" with no such slide number or slide id),
  oneline-wrapped / oneline-tight (an element marked data-oneline breaks into two lines, or has under 8 px to spare).
Issue kinds, phone:   phone-not-reading (no reading view), phone-sideways (the page scrolls sideways),
  phone-wide (a block wider than the screen outside a .wide box), phone-small-text (under 14 px outside a .wide box).
An issue found only with the visitor fonts is printed with [noto]. A player embedded from another site cannot be
checked from a file:// page: look at it on the published address.
Needs: python3 with playwright and its Chromium; Noto Sans KR or Noto Sans CJK KR installed.
"""
import json, os, sys
from playwright.sync_api import sync_playwright

W, H = 1280, 720

# Fallback when the page does not expose window.deck.keys (an older deck): leaf elements whose children are only inline tags.
LEAF_JS = r"""
() => {
  if (window.deck && window.deck.keys) return window.deck.keys();
  const INLINE = {SPAN:1,B:1,BR:1,A:1,I:1,EM:1,STRONG:1,SUP:1,SUB:1};
  const norm = h => h.replace(/\s+/g,' ').trim();
  const out = [];
  function walk(root, slide) {
    if (!root || root.id === 'notes' || root.id === 'refs' || root.id === 'lang') return;
    if (root.tagName === 'TEMPLATE') { walk(root.content, slide); return; }
    const kids = root.children || [];
    let allInline = true;
    for (const k of kids) if (!INLINE[k.tagName]) { allInline = false; break; }
    if (allInline && (root.textContent || '').trim()) { out.push({slide, tag: root.tagName, cls: String(root.className || ''), key: norm(root.innerHTML)}); return; }
    for (const k of kids) walk(k, slide);
  }
  document.querySelectorAll('.slide').forEach((s, i) => walk(s, i));
  walk(document.querySelector('.below'), -1);
  return out;
}
"""

CHECK_JS = r"""
([floor, countSizes]) => {
  const W = 1280, H = 720;
  const s = document.querySelector('.slide.active');
  const st = document.getElementById('stage').getBoundingClientRect();
  const cs = e => getComputedStyle(e);
  const isBox = e => { const c = cs(e); return parseFloat(c.borderTopWidth) > 0 || parseFloat(c.borderLeftWidth) > 0 || (c.backgroundColor !== 'rgba(0, 0, 0, 0)' && !e.classList.contains('slide')); };
  const rel = r => ({l: r.left - st.left, t: r.top - st.top, r: r.right - st.left, b: r.bottom - st.top});
  const name = e => e.tagName + (e.className ? '.' + String(e.className).split(' ').join('.') : '') + ' "' + (e.textContent || '').trim().slice(0, 40) + '"';
  const cite = parseFloat(cs(document.documentElement).getPropertyValue('--cite')) || 13.3;
  const scale = st.width / W || 1;
  const out = [], sizes = new Set();
  for (const e of s.querySelectorAll('*')) {
    if (e.tagName === 'svg' || e.closest('svg') || e.tagName === 'TEMPLATE') continue;
    if (!(e.textContent || '').trim()) continue;
    const c = cs(e); if (c.visibility === 'hidden' || c.display === 'none') continue;
    const r = rel(e.getBoundingClientRect());
    const label = name(e);
    if (r.r > W + 1) out.push({kind: 'past-right', el: label, by: Math.round(r.r - W)});
    if (r.b > H - 21) out.push({kind: 'past-bottom', el: label, by: Math.round(r.b - (H - 22))});
    if (c.whiteSpace === 'nowrap' && e.scrollWidth > e.clientWidth + 1 && c.overflow !== 'visible') out.push({kind: 'nowrap-clip', el: label, by: e.scrollWidth - e.clientWidth});
    let a = e.parentElement;
    while (a && a !== s && !isBox(a)) a = a.parentElement;
    if (a && a !== s) {
      const ar = rel(a.getBoundingClientRect()); const ac = cs(a);
      const padB = parseFloat(ac.paddingBottom), padR = parseFloat(ac.paddingRight);
      const box = a.tagName + '.' + String(a.className).split(' ').join('.');
      if (r.b > ar.b - padB + 2) out.push({kind: 'past-box-bottom', el: label, box, by: Math.round(r.b - (ar.b - padB))});
      if (r.r > ar.r - padR + 2) out.push({kind: 'past-box-right', el: label, box, by: Math.round(r.r - (ar.r - padR))});
    }
    // type rules: read the size where the words are, on elements that hold text of their own
    if ([...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) {
      const px = Math.round(parseFloat(c.fontSize) * 10) / 10;
      if (Math.abs(px - cite) < 0.2) continue;
      sizes.add(px);
      if (px < floor - 0.2) out.push({kind: 'small-text', el: label, px});
    }
  }
  if (countSizes && sizes.size > 3) out.push({kind: 'too-many-sizes', sizes: [...sizes].sort((a, b) => a - b)});
  for (const im of s.querySelectorAll('img')) {
    const label = 'IMG ' + (im.getAttribute('src') || '');
    if (!im.hasAttribute('alt')) out.push({kind: 'img-no-alt', el: label});
    if (im.complete && im.naturalWidth === 0) out.push({kind: 'img-broken', el: label});
  }
  for (const f of s.querySelectorAll('iframe')) {
    if (/youtube(-nocookie)?\.com\/embed/.test(f.src) && !f.hasAttribute('referrerpolicy')) out.push({kind: 'embed-no-referrer', el: 'IFRAME ' + f.src});
  }
  // links inside the deck: "#5", "#5.2" (a slide number and a build step) or "#name" (a slide's id)
  const all = [...document.querySelectorAll('.slide')], ids = new Set(all.map(x => x.id).filter(Boolean));
  for (const a of s.querySelectorAll('a[href^="#"]')) {
    const href = a.getAttribute('href');
    let target = href.slice(1); try { target = decodeURIComponent(target); } catch (err) {}
    target = target.replace(/\.\d+$/, '');
    const ok = /^\d+$/.test(target) ? +target >= 1 && +target <= all.length : ids.has(target);
    if (!ok) out.push({kind: 'link-broken', el: name(a), href});
  }
  // data-oneline: the words must fit on one line with 8 px to spare (the visitor fonts run wider than these)
  for (const e of s.querySelectorAll('[data-oneline]')) {
    const c = cs(e); if (c.visibility === 'hidden' || c.display === 'none') continue;
    const room = e.getBoundingClientRect().width / scale - parseFloat(c.paddingLeft) - parseFloat(c.paddingRight)
                 - parseFloat(c.borderLeftWidth) - parseFloat(c.borderRightWidth);
    const ws = e.style.whiteSpace; e.style.whiteSpace = 'nowrap';
    const rg = document.createRange(); rg.selectNodeContents(e);
    const need = rg.getBoundingClientRect().width / scale;
    e.style.whiteSpace = ws;
    if (need > room + 0.5) out.push({kind: 'oneline-wrapped', el: name(e), by: Math.ceil(need - room)});
    else if (room - need < 8) out.push({kind: 'oneline-tight', el: name(e), spare: Math.floor(room - need)});
  }
  return out;
}
"""

EMBEDS_JS = "() => [...document.querySelectorAll('.slide.active iframe')].map(f => f.src)"

PHONE_JS = r"""
(vw) => {   // the device width, passed in: a mobile browser widens window.innerWidth to fit a page that overflows
  const out = [];
  const name = e => e.tagName + (e.className ? '.' + String(e.className).split(' ').join('.') : '') + ' "' + (e.textContent || '').trim().slice(0, 40) + '"';
  if (!document.body.classList.contains('read')) return [{kind: 'phone-not-reading', el: 'a 390 px screen gets the scaled canvas: 20 px text draws at about 6 px'}];
  if (document.documentElement.scrollWidth > vw + 1) out.push({kind: 'phone-sideways', by: document.documentElement.scrollWidth - vw});
  document.querySelectorAll('.slide').forEach((s, i) => {
    for (const e of s.querySelectorAll('*')) {
      if (e.closest('svg') || e.tagName === 'TEMPLATE' || e.closest('.wide')) continue;
      const c = getComputedStyle(e); if (c.display === 'none' || c.visibility === 'hidden') continue;
      const r = e.getBoundingClientRect();
      if (r.width > 0 && r.right > vw + 1 && !(e.parentElement && e.parentElement !== s && e.parentElement.getBoundingClientRect().right > vw + 1))
        out.push({kind: 'phone-wide', slide: i + 1, el: name(e), by: Math.round(r.right - vw)});   // the outermost block that runs past the right edge
      if ([...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim()) && parseFloat(c.fontSize) < 13.9 && Math.abs(parseFloat(c.fontSize) - 13) > 0.5)
        out.push({kind: 'phone-small-text', slide: i + 1, el: name(e), px: parseFloat(c.fontSize)});
    }
  });
  return out;
}
"""

HEIGHTS_JS = r"""
() => {
  const s = document.querySelector('.slide.active');
  const st = document.getElementById('stage').getBoundingClientRect();
  const out = [];
  s.querySelectorAll('*').forEach(e => {
    if (e.closest('svg') || e.tagName === 'TEMPLATE') return;
    if (!(e.textContent || '').trim()) return;
    const r = e.getBoundingClientRect();
    out.push([e.tagName + '.' + String(e.className).split(' ').join('.'), Math.round(r.top - st.top), Math.round(r.bottom - st.top), Math.round(r.right - st.left)]);
  });
  return out;
}
"""


NOTO_CSS = 'body{font-family:"Noto Sans KR","Noto Sans CJK KR",sans-serif !important}'


def opt(flag, default=None):
    return sys.argv[sys.argv.index(flag) + 1] if flag in sys.argv else default


def main():
    if len(sys.argv) < 3:
        print(__doc__); sys.exit(2)
    url, outdir = sys.argv[1], sys.argv[2]
    lang = 'en' if opt('--lang') == 'en' else 'ko'
    fonts = 'noto' if '--noember' in sys.argv else opt('--fonts', 'both')
    if fonts not in ('both', 'installed', 'noto'):
        sys.exit(f"--fonts {fonts}: use both, installed or noto")
    passes = ['installed', 'noto'] if fonts == 'both' else [fonts]
    steps, phone, inv = '--steps' in sys.argv, '--no-phone' not in sys.argv, opt('--inventory')
    floor = 18 if lang == 'en' else 20
    os.makedirs(outdir, exist_ok=True)
    if not url.startswith('http'):
        url = 'file://' + os.path.abspath(url)
    base = url + (('&' if '?' in url else '?') + 'lang=en' if lang == 'en' else '')
    report, embeds = {}, {}
    with sync_playwright() as p:
        b = p.chromium.launch()
        for k, cond in enumerate(passes):
            pg = b.new_page(viewport={'width': W, 'height': H + 90}, device_scale_factor=1)   # scale = 1 → canvas px = screen px
            pg.goto(base); pg.wait_for_load_state('networkidle')
            if cond == 'noto':
                pg.add_style_tag(content=NOTO_CSS)
            pg.evaluate('document.fonts.ready')
            n = pg.evaluate('document.querySelectorAll(".slide").length')
            if inv and k == 0:
                json.dump(pg.evaluate(LEAF_JS), open(inv, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            for i in range(n):
                pg.evaluate(f'location.hash = "#{i + 1}.99"')        # .99 = every build step on
                pg.wait_for_timeout(120)
                pg.evaluate('document.fonts.ready')
                found = pg.evaluate(CHECK_JS, [floor, lang == 'ko'])
                if k == 0:
                    title = pg.evaluate('document.querySelector(".slide.active").dataset.title')
                    pg.locator('#frame').screenshot(path=f'{outdir}/s{i + 1:02d}.png')
                    nsteps = pg.evaluate('Math.max(0, ...[...document.querySelectorAll(".slide.active [data-step]")].map(e => parseInt(e.dataset.step, 10) || 0))')
                    report[i + 1] = {'title': title, 'lang': pg.evaluate('document.documentElement.lang'), 'issues': [],
                                     'heights': pg.evaluate(HEIGHTS_JS),
                                     'steps': pg.evaluate('document.querySelectorAll(".slide.active [data-step]").length')}
                    embeds[i + 1] = pg.evaluate(EMBEDS_JS)
                    if steps and nsteps:
                        for st in range(nsteps + 1):
                            pg.evaluate(f'location.hash = "#{i + 1}.{st}"'); pg.wait_for_timeout(120)
                            pg.locator('#frame').screenshot(path=f'{outdir}/s{i + 1:02d}-{st}.png')
                seen = {json.dumps({a: v for a, v in x.items() if a != 'font'}, sort_keys=True, ensure_ascii=False) for x in report[i + 1]['issues']}
                fresh = [dict(x, font=cond) for x in found if json.dumps(x, sort_keys=True, ensure_ascii=False) not in seen]
                if fresh and k > 0:                                  # only the visitor fonts show it: keep a picture of that state
                    pg.locator('#frame').screenshot(path=f'{outdir}/s{i + 1:02d}.{cond}.png')
                report[i + 1]['issues'] += fresh
            pg.close()
        if phone:
            ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
            pg = ctx.new_page(); pg.goto(base); pg.wait_for_load_state('networkidle'); pg.evaluate('document.fonts.ready')
            pg.wait_for_timeout(200)
            report['phone'] = {'issues': pg.evaluate(PHONE_JS, 390)}
            pg.screenshot(path=f'{outdir}/phone.png', full_page=True)
            ctx.close()
        b.close()
    report['fonts'] = passes
    json.dump(report, open(f'{outdir}/report.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    bad = 0
    for k, v in report.items():
        if not isinstance(k, int): continue
        bad += len(v['issues'])
        print(f"s{k:02d} {v['lang']} steps={v['steps']} issues={len(v['issues'])} {v['title']}")
        for x in v['issues'][:12]:
            tag = '[noto] ' if x.get('font') == 'noto' and len(passes) > 1 else ''
            print('   ', tag + str({a: b_ for a, b_ in x.items() if a != 'font'}))
        if any('youtube' in src or src.startswith('http') for src in embeds.get(k, [])):
            print(f"    note: s{k:02d} embeds a player from another site; a file:// capture cannot show it — look at it on the published address")
    if phone:
        pi = report['phone']['issues']; bad += len(pi)
        print(f"phone 390x844 issues={len(pi)} (reading view; picture: phone.png)")
        for x in pi[:12]:
            print('   ', x)
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
