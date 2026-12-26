/* Draws one scene of a film. A scene file calls SCENE(F => { ... }) once and says what is on the picture and when it comes, moves and leaves.
   Every frame is worked out from the time alone, so any moment can be drawn at any time and two runs give the same film.
   Times are seconds from the start of the scene. F.cue('s01-2', 'word') is the moment at which the voice says that word (cues.txt lists them all).
   The whole contract, with an example, is in references/scenes.md. */
const SCENE_ID = new URLSearchParams(location.search).get('scene');
const NS = 'http://www.w3.org/2000/svg';
const stage = document.getElementById('stage'), fixed = document.getElementById('fixed');
const canvas = document.getElementById('under'), brush = canvas.getContext('2d', { willReadFrequently: true });
const clamp = p => Math.min(1, Math.max(0, p));

const F = {
  W: 1920, H: 1080,
  drift: true,              // the picture moves very slowly all the time; false for a scene that must stand still
  open: .35, close: .3,     // seconds in which the scene appears and goes; 0 for none
  effects: new Map(), ticks: [], covers: [], pins: [],

  /* ---------- time ---------- */
  ease: p => { p = clamp(p); return p * p * p * (p * (6 * p - 15) + 10) },      // slow, fast, slow: for things that move
  out: p => 1 - (1 - clamp(p)) ** 3,                                            // fast, then slow: for things that arrive
  mix: (a, b, p) => a + (b - a) * p,
  cue(line, word, edge = 'start', nth = 1) {
    const l = F.scene.lines.find(q => q.id === line);
    if (!l) throw Error(`cue: there is no line ${line} in scene ${SCENE_ID}`);
    if (!word) return l[edge];
    let at = -1, k = 0;
    do at = l.spoken.indexOf(word, at + 1); while (++k < nth && at >= 0);
    if (at < 0) throw Error(`cue: "${word}" is not ${nth > 1 ? `${nth} times ` : ''}in ${line}: ${l.spoken}`);
    if (edge === 'end') at += word.length - 1;
    let from = 0;
    for (const [w, start, end] of l.words) {
      const p = l.spoken.indexOf(w, from);
      if (at < p + w.length) return edge === 'start' ? start : end;
      from = p + w.length;
    }
    return l.end;
  },

  /* ---------- shapes: each returns a piece of SVG as text; F.add puts it on the picture ---------- */
  esc: s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;'),
  text(x, y, words, size = 36, o = {}) {      // o: bold, cls, anchor (start, middle, end), max (width in px that --check watches)
    return `<text x="${x}" y="${y}" font-size="${size}" class="${o.bold ? 'bold ' : ''}${o.cls || ''}" text-anchor="${o.anchor || 'start'}"${o.max ? ` data-max="${o.max}"` : ''}>${F.esc(words)}</text>`;
  },
  lines: (x, y, rows, size = 36, { lh = 1.4, ...o } = {}) => rows.map((s, i) => F.text(x, y + i * size * lh, s, size, o)).join(''),
  rect: (x, y, w, h, cls = 'card', r = 18) => `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" class="${cls}"/>`,
  circle: (x, y, r, cls = 'accent') => `<circle cx="${x}" cy="${y}" r="${r}" class="${cls}"/>`,
  path: (d, cls = 'line') => `<path d="${d}" class="${cls}"/>`,
  image: (href, x, y, w, h) => `<image href="${href}" x="${x}" y="${y}" width="${w}" height="${h}"/>`,
  arrow(x1, y1, x2, y2, cls = 'line', head = 'ink', z = 16) {
    const a = Math.atan2(y2 - y1, x2 - x1), bx = x2 - z * 1.5 * Math.cos(a), by = y2 - z * 1.5 * Math.sin(a);
    return F.path(`M${x1} ${y1}L${bx} ${by}`, cls)
      + `<polygon class="${head}" points="${x2},${y2} ${bx - z * Math.sin(a)},${by + z * Math.cos(a)} ${bx + z * Math.sin(a)},${by - z * Math.cos(a)}"/>`;
  },
  width(words, size, bold) {      // how wide these words will be, in px
    const g = document.createElementNS(NS, 'g');
    g.innerHTML = F.text(0, 0, words, size, { bold });
    stage.append(g);
    const w = g.firstChild.getComputedTextLength();
    g.remove();
    return w;
  },
  letters(cls) {      // the class for words on this surface: white on a dark one, else the color of all other words
    const g = document.createElementNS(NS, 'g');
    g.innerHTML = F.rect(0, 0, 9, 9, cls);
    stage.append(g);
    const dark = light(color(g.firstChild)) <= .3;      // white is then three times as light, or more
    g.remove();
    return dark ? 't-white' : '';
  },
  tag(x, y, words, size = 32, o = {}) {      // words in a filled pill; x is its left edge, or its middle with anchor: 'middle'
    const w = F.width(words, size, true) + 48, h = size * 1.75, left = o.anchor === 'middle' ? x - w / 2 : x;
    return F.rect(left, y, w, h, (o.cls || 'accent') + ' tag', h / 2) + F.text(left + w / 2, y + h / 2 + size * .36, words, size, { bold: true, cls: o.tcls || F.letters(o.cls || 'accent'), anchor: 'middle' });
  },
  number: (x, y, n, r = 32, cls = 'accent') => F.circle(x, y, r, cls) + F.text(x, y + r * .42, n, Math.round(r * 1.2), { bold: true, cls: F.letters(cls), anchor: 'middle' }),

  /* ---------- on the picture ---------- */
  add(svg, o = {}) {      // o.fixed: this part does not move with the slow drift (headings, sources)
    const g = document.createElementNS(NS, 'g');
    g.setAttribute('class', 'item');
    g.innerHTML = svg;
    (o.fixed ? fixed : stage).append(g);
    F.effects.set(g, []);
    return g;
  },
  head(words, at = .1, o = {}) { return F.enter(F.add(F.text(100, 132, words, o.size || 68, { bold: true, max: o.max || 1720 }), { fixed: true }), at, 'up', .5) },
  source(words, at = 1) { return F.enter(F.add(F.text(100, 1034, words, 29, { cls: 't-soft source', max: 1720 }), { fixed: true }), at, 'fade', .4) },

  /* ---------- pictures under the drawing: a 3D scene, a row of photographs. What lies in under/<scene>/ is shown by itself; `points` are places on it that have a name ---------- */
  under: null,
  point(name) {      // where this place is now: x and y in px; state 0 seen, 1 outside the picture, 2 hidden behind something, 3 not there
    if (!F.under) throw Error(`there are no pictures in under/${SCENE_ID}/, so there is no point "${name}"`);
    const i = F.under.points.indexOf(name);
    if (i < 0) throw Error(`there is no point "${name}"; there are: ${F.under.points.filter(p => !/\.(middle|foot)$/.test(p)).join(', ')} (and each with .middle and .foot)`);
    const at = F.under.at[F.under.now];
    return { x: 960 + (at[2 * i] - 960) * F.under.zoom, y: 540 + (at[2 * i + 1] - 540) * F.under.zoom, state: +F.under.seen[F.under.now][i] };
  },
  follow(el, name, dx = 0, dy = 0) {      // this part goes along with a point; draw it around 0, 0
    F.point(name);
    el.dataset.point = name;
    F.effects.get(el).push(() => { const p = F.point(name); return { x: p.x + dx, y: p.y + dy } });
    return el;
  },
  pin(name, words, at = .3, o = {}) {      // a label beside a point, with a line to it. o: dx, dy from the point to the middle of the label, size, until
    const size = o.size || 38, dx = o.dx || 0, dy = o.dy ?? -100, w = F.width(words, size, true) + 48, h = size * 1.75;
    const k = 1 - Math.min(1, w / 2 / Math.max(1, Math.abs(dx)), h / 2 / Math.max(1, Math.abs(dy))), x = dx * k, y = dy * k;      // the line aims at the middle of the label and ends at its edge
    const el = F.add(`<path d="M0 0L${x} ${y}" class="pin"/><circle r="7" class="ink"/>` + F.rect(dx - w / 2, dy - h / 2, w, h, 'card', h / 2) + F.text(dx, dy + size * .36, words, size, { bold: true, anchor: 'middle' }));
    F.enter(F.follow(el, name), at, 'fade', .3);
    F.pins.push({ el, words, name: name.replace(/\.(middle|foot)$/, '') });
    return o.until === undefined ? el : F.leave(el, o.until);
  },
  cover(side, edge, at = 0, until = Infinity, soft = 180) {      // the page color over one side of the pictures below, so that words stand on calm ground
    F.covers.push({ side, edge, at, until, soft });
  },

  /* ---------- motion: any number of effects on one part add up ---------- */
  enter(el, at, how = 'up', d = .5) {      // up, down, left, right, fade, pop, wipe (uncovered from the left), draw (lines are drawn)
    const way = { up: [0, 28], down: [0, -28], left: [28, 0], right: [-28, 0] }[how];
    F.effects.get(el).push(t => {
      const p = (t - at) / d;
      if (p <= 0) return { o: 0 };
      const r = { o: how === 'draw' || how === 'wipe' ? 1 : clamp(p * 1.6) }, rest = 1 - F.out(p);
      if (way) { r.x = way[0] * rest; r.y = way[1] * rest }
      if (how === 'pop') r.s = .55 + .45 * (1 + 2.9 * (clamp(p) - 1) ** 3 + 1.9 * (clamp(p) - 1) ** 2);
      if (how === 'wipe') r.wipe = F.ease(p);
      if (how === 'draw') r.draw = F.ease(p);
      return r;
    });
    return el;
  },
  leave(el, at, how = 'fade', d = .3) {
    const way = { up: [0, -28], down: [0, 28], left: [-28, 0], right: [28, 0] }[how] || [0, 0];
    F.effects.get(el).push(t => { const p = F.ease((t - at) / d); return { o: 1 - p, x: way[0] * p, y: way[1] * p } });
    return el;
  },
  move(el, at, d, to, ease = F.ease) {      // to: {x, y} px from its place, s scale, o opacity, reached d seconds after at
    F.effects.get(el).push(t => {
      const p = ease((t - at) / d);
      return { x: (to.x || 0) * p, y: (to.y || 0) * p, s: 1 + ((to.s ?? 1) - 1) * p, o: 1 + ((to.o ?? 1) - 1) * p };
    });
    return el;
  },
  dim: (el, at, o = .3) => F.move(el, at, .4, { o }),
  undim: (el, at, o = .3) => F.move(el, at, .4, { o: 1 / o }),
  tween(at, d, fn, ease = F.ease) { F.ticks.push(t => fn(ease((t - at) / d), t)) },      // fn(p) with p from 0 to 1
  each(fn) { F.ticks.push(fn) },                                                         // fn(t) for every frame
  count(el, at, d, from, to, write = v => Math.round(v).toLocaleString('en-US')) {        // a number that runs up while it is spoken
    const n = el.querySelector('text');
    F.tween(at, d, p => { n.textContent = write(F.mix(from, to, p)) }, F.out);
  },
  type(el, at, perSecond = 26) {
    const n = el.querySelector('text'), words = n.textContent;
    F.ticks.push(t => { n.textContent = words.slice(0, Math.max(0, Math.floor((t - at) * perSecond))) });
  },
};

/* ---------- a name that does not exist is a mistake in the scene file. Passed over in silence it draws something else than was meant ---------- */
const WAYS = 'up down left right fade pop wipe draw';
const NAMES = {      // function: which argument, and what it can be: the names of options, or the values themselves
  text: [4, 'bold cls anchor max'], lines: [4, 'bold cls anchor max lh'], tag: [4, 'anchor cls tcls'], add: [1, 'fixed'], head: [2, 'size max'],
  pin: [3, 'dx dy size until'], move: [3, 'x y s o'], enter: [2, WAYS], leave: [2, 'up down left right fade'], cover: [0, 'left right top bottom'],
};
for (const [name, [at, names]] of Object.entries(NAMES)) {
  const work = F[name], known = names.split(' ');
  F[name] = (...given) => {
    const it = given[at], used = typeof it === 'object' ? Object.keys(it || {}) : it === undefined ? [] : [it], odd = used.find(k => !known.includes(k));
    if (odd !== undefined) throw Error(`F.${name} does not know "${odd}"; it knows ${known.join(', ')}` + (/colou?r|fill/.test(odd) ? ". A color is a class: cls: 'red'" : ''));
    return work(...given);
  };
}

let build;
const SCENE = fn => { build = fn };

const drifted = t => {      // nearer and back within 14 s: scale, and how far to the right and down
  const w = 2 * Math.PI * t / 14, s = F.drift ? 1 + .008 * (1 - Math.cos(w)) : 1;
  return F.drift ? [s, 960 * (1 - s) + 8 * Math.sin(w), 560 * (1 - s) - 3 * Math.sin(w)] : [1, 0, 0];
};

const loaded = new Map();
function photograph(n) {      // the last few stay, so that a check that looks twice loads once
  if (!loaded.has(n)) {
    const i = new Image();
    i.src = `/under/${SCENE_ID}/${String(n).padStart(5, '0')}.jpg`;
    loaded.set(n, i.decode().then(() => i, () => { throw Error(`under/${SCENE_ID}/${String(n).padStart(5, '0')}.jpg is missing; render the pictures of this scene again`) }));
    if (loaded.size > 4) loaded.delete(loaded.keys().next().value);
  }
  return loaded.get(n);
}

async function lay(t) {      // the picture under the drawing. It drifts with the drawing, a little enlarged so that its edge never shows
  const u = F.under, [s, x, y] = drifted(t), z = s * u.zoom;
  u.now = Math.min(u.count - 1, Math.max(0, Math.floor(t * u.fps / u.step + 1e-6)));
  const i = await photograph(u.now);
  brush.setTransform(z, 0, 0, z, x + s * 960 * (1 - u.zoom), y + s * 540 * (1 - u.zoom));
  brush.drawImage(i, 0, 0, 1920, 1080);
  brush.setTransform(1, 0, 0, 1, 0, 0);
  for (const c of F.covers) {
    const o = Math.min(F.ease((t - c.at) / .4 + (c.at <= 0 ? 1 : 0)), 1 - F.ease((t - c.until) / .4)), flat = c.side === 'left' || c.side === 'right', away = c.side === 'left' || c.side === 'top' ? -1 : 1;
    if (o <= 0) continue;
    const g = flat ? brush.createLinearGradient(c.edge, 0, c.edge + away * c.soft, 0) : brush.createLinearGradient(0, c.edge, 0, c.edge + away * c.soft);
    g.addColorStop(0, F.page + '00');
    g.addColorStop(1, F.page);
    brush.globalAlpha = o;
    brush.fillStyle = g;
    brush.fillRect(flat && away > 0 ? c.edge : 0, !flat && away > 0 ? c.edge : 0, flat ? (away > 0 ? 1920 - c.edge : c.edge) : 1920, flat ? 1080 : away > 0 ? 1080 - c.edge : c.edge);
    brush.globalAlpha = 1;
  }
}

async function seek(t) {      // the picture at the moment t
  if (F.under) await lay(t);
  for (const f of F.ticks) f(t);
  for (const [el, list] of F.effects) {
    let o = 1, x = 0, y = 0, s = 1, wipe = null, draw = null;
    for (const f of list) {
      const r = f(t);
      o *= r.o ?? 1; x += r.x || 0; y += r.y || 0; s *= r.s ?? 1;
      wipe = r.wipe ?? wipe; draw = r.draw ?? draw;
    }
    el.style.opacity = Math.min(1, o);
    el.style.visibility = o <= .001 ? 'hidden' : '';
    el.style.transform = x || y || s !== 1 ? `translate(${x}px,${y}px) scale(${s})` : '';
    if (wipe !== null) el.style.clipPath = wipe >= 1 ? '' : `inset(-20px ${(1 - wipe) * 100}% -20px 0) fill-box`;
    if (draw !== null) for (const e of el.querySelectorAll('path')) {
      e.setAttribute('pathLength', 1);
      e.style.strokeDasharray = '1 1';
      e.style.strokeDashoffset = 1 - draw;
      e.style.visibility = draw <= .001 ? 'hidden' : '';
    }
    if (draw !== null) for (const e of el.querySelectorAll('polygon')) e.style.opacity = clamp(draw * 5 - 4);      // the head of an arrow comes when its line arrives
  }
  if (F.drift) {      // the turn of .03 degrees cannot be seen; without it a browser moves letters in whole pixels and they tremble
    const [s, x, y] = drifted(t);
    stage.style.transform = `translate(${x}px,${y}px) scale(${s}) rotate(.03deg)`;
  }
  const cover = Math.max(F.open ? 1 - F.out(t / F.open) : 0, F.close ? F.ease((t - F.scene.seconds + F.close) / F.close) : 0);
  F.veil.style.opacity = cover;
  return true;
}

function shown(e) {
  let o = 1;
  for (let p = e; p && p.id !== 'film'; p = p.parentNode) {
    const c = getComputedStyle(p);
    if (c.visibility === 'hidden' || c.display === 'none') return false;
    o *= +c.opacity;
  }
  return o > .6;
}

const numbers = s => (s.match(/\d+(?:[.,:]\d+)*/g) || []).map(n => n.replace(/,/g, '')).filter(n => n.length > 1);

function unsaid() {      // numbers on the picture that no line of the script holds, and whether the picture says that they are an example
  const words = [...document.querySelectorAll('svg text')].filter(shown);
  return {
    found: [...new Set(words.filter(e => !e.classList.contains('source')).flatMap(e => numbers(e.textContent)))].filter(n => !F.said.has(n)),
    example: words.some(e => /예입니다|예시|가상|지어낸|\bexample|made up|illustrat|fiction/i.test(e.textContent)),
  };
}

function partlyHidden(e) {      // do shapes drawn later cover a piece of these words? Words that are covered whole were replaced on purpose
  const b = e.getBoundingClientRect(), columns = clamp(b.width / 1200) * 34 + 6;
  let under = 0, all = 0;
  for (let i = .5; i < columns; i++) for (const q of [.1, .33, .56, .78]) {      // from the top of the letters to their foot
    const stack = document.elementsFromPoint(b.left + b.width * i / columns, b.top + b.height * q), at = stack.indexOf(e);
    if (at < 0) continue;
    all++;
    if (stack.slice(0, at).some(s => s.ownerSVGElement && s.tagName !== 'text' && getComputedStyle(s).fill !== 'none' && shown(s))) under++;
  }
  return under > 1 && under / all < .92;
}

const light = c => { const [r, g, b] = c.map(v => (v /= 255) <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4); return .2126 * r + .7152 * g + .0722 * b };

const color = e => (getComputedStyle(e).fill.match(/[\d.]+/g) || []).slice(0, 3).map(Number);

function faint(a) {      // on what are these words hard to read? On a shape or a page of nearly their color, or on a piece of the picture below that is too much like them
  const box = a.e.getBoundingClientRect(), stack = document.elementsFromPoint(box.left + box.width / 2, box.top + box.height / 2), ink = light(color(a.e));
  const near = l => (Math.max(ink, l) + .05) / (Math.min(ink, l) + .05) < 3;
  const ground = stack.slice(stack.indexOf(a.e) + 1).find(s => s.ownerSVGElement && s.tagName !== 'text' && getComputedStyle(s).fill !== 'none' && shown(s));
  if (ground) return ground.tagName !== 'image' && getComputedStyle(ground).fillOpacity > .9 && near(light(color(ground))) ? 'on the color behind it' : '';
  if (!F.under) return near(light(F.page.match(/\w\w/g).map(v => parseInt(v, 16)))) ? 'on the color of the page' : '';
  const x = Math.max(0, a.x), y = Math.max(0, a.y), w = Math.min(1920, a.r) - x, h = Math.min(1080, a.b) - y;
  if (w < 1 || h < 1) return '';
  const px = brush.getImageData(x, y, w, h).data;
  let bad = 0, all = 0;
  for (let i = 0; i < px.length; i += 4 * 5) {
    all++;
    if (near(light([px[i], px[i + 1], px[i + 2]]))) bad++;
  }
  return bad / all > .05 ? 'on the picture below' : '';
}

const pen = document.createElement('canvas').getContext('2d');

function check() {      // what a viewer would stumble over at this moment
  const found = [], parts = [...document.querySelectorAll('.item > *')].filter(shown);
  if (!parts.length && !F.under) found.push('nothing on the picture');
  for (const e of document.querySelectorAll('.item[data-point]')) if (e.firstChild && shown(e.firstChild)) {
    const { state } = F.point(e.dataset.point), words = e.querySelector('text')?.textContent || 'a part';
    if (state) found.push(`"${words}" points at "${e.dataset.point}", which is ${[, 'outside the picture', 'hidden behind something', 'not there'][state]}`);
  }
  const texts = [...document.querySelectorAll('svg text')].filter(e => e.textContent.trim() && shown(e)).map(e => {
    const b = e.getBoundingClientRect(), m = e.getScreenCTM(), at = n => +e.getAttribute(n) || 0, foot = m.b * at('x') + m.d * at('y') + m.f;
    pen.font = getComputedStyle(e).font;
    const ink = pen.measureText(e.textContent);      // from the top of the highest letter to the foot of the lowest
    return { e, s: e.textContent, x: b.left, r: b.right, y: foot - ink.actualBoundingBoxAscent * m.d, b: foot + ink.actualBoundingBoxDescent * m.d, px: parseFloat(getComputedStyle(e).fontSize) * m.d, max: +e.dataset.max || 0, w: e.getComputedTextLength() };
  });
  texts.forEach((a, i) => {
    if (a.x < 40 || a.r > 1880 || a.y < 36 || a.b > 1056) found.push(`near or over the edge: "${a.s}"`);
    const where = faint(a);
    if (where) found.push(`hard to read ${where}: "${a.s}"`);
    if (a.px < 27.5) found.push(`too small to read (${a.px.toFixed(0)} px): "${a.s}"`);
    if (partlyHidden(a.e)) found.push(`words partly under a shape: "${a.s}"`);
    if (a.max && a.w > a.max) found.push(`wider than its place by ${Math.round(a.w - a.max)} px: "${a.s}"`);
    for (const c of texts.slice(i + 1))
      if (Math.min(a.r, c.r) - Math.max(a.x, c.x) > 3 && Math.min(a.b, c.b) - Math.max(a.y, c.y) > -2) found.push(`words on words: "${a.s}" and "${c.s}"`);
  });
  return found;
}

const solid = e => e.ownerSVGElement && e.tagName !== 'text' && e !== F.veil && getComputedStyle(e).fill !== 'none' && shown(e);
const mark = (e, name) => [name, name + '.middle', name + '.foot'].includes(e.closest('.item')?.dataset.point);      // it belongs to this thing: a tick, a label

const edges = e => { const b = e.getBoundingClientRect(); return [b.left, b.top, b.right, b.bottom] }, area = ([l, t, r, b]) => Math.max(0, r - l) * Math.max(0, b - t);
const common = (a, b) => [Math.max(a[0], b[0]), Math.max(a[1], b[1]), Math.min(a[2], b[2]), Math.min(a[3], b[3])];
const boxOf = i => F.under.boxes[F.under.now].slice(4 * i, 4 * i + 4).map((v, k) => { const m = k % 2 ? 540 : 960; return Math.min(2 * m, Math.max(0, m + (v - m) * F.under.zoom)) });

function remarks() {      // what disturbs when it stays: a card before its words, a thing of the picture below under a shape, a label in the wrong place
  const found = [], middle = e => { const b = e.getBoundingClientRect(); return [b.left + b.width / 2, b.top + b.height / 2, b.width * b.height] };
  const parts = [...document.querySelectorAll('.item :not(g)')].filter(e => shown(e) && (e.tagName !== 'text' || e.textContent.trim()));
  for (const e of parts) if (e.tagName === 'rect' && e.classList.contains('card')) {
    const b = e.getBoundingClientRect();
    if (b.width < 240 || b.height < 120) continue;
    if (!parts.some(q => { const [x, y, size] = middle(q); return q !== e && size < b.width * b.height && x > b.left && x < b.right && y > b.top && y < b.bottom }))
      found.push(`a card of ${e.getAttribute('width')} x ${e.getAttribute('height')} px stands empty: let it come together with its first words`);
  }
  for (const [i, name] of (F.under?.things || []).entries()) {
    if (F.point(name + '.middle').state) continue;
    const [l, t, r, b] = boxOf(i), told = F.pins.some(p => p.name === name && shown(p.el.querySelector('rect'))), n = told ? 10 : 6;      // what has a label is looked at: less of it may be covered
    let under = 0;
    for (let x = .5; x < n; x++) for (let y = .5; y < n; y++) if (document.elementsFromPoint(l + (r - l) * x / n, t + (b - t) * y / n).some(e => solid(e) && !mark(e, name))) under++;
    if (under > n * n / (told ? 5 : 3)) found.push(`"${name}" of the picture below lies under what is drawn over it: move one of the two`);
  }
  for (const [i, { el, words, name }] of F.pins.entries()) {
    const own = el.querySelector('rect'), thing = F.under.things?.indexOf(name) ?? -1;
    if (!shown(own)) continue;
    const label = edges(own), on = thing < 0 ? 0 : area(common(label, boxOf(thing)));
    if (on > area(label) / 2 && on > area(boxOf(thing)) / 8) found.push(`the label "${words}" lies on "${name}" itself: lead it out, up with dy: -100 or to the side with dx`);
    for (const e of parts) if (e.tagName === 'rect' && !F.pins.slice(0, i + 1).some(p => p.el.contains(e))) {
      const other = edges(e), [l, t, r, b] = common(label, other);
      if (r - l > 6 && b - t > 6 && area([l, t, r, b]) < .98 * Math.min(area(label), area(other)))
        found.push(`the label "${words}" touches ${e.closest('.item').textContent.trim() ? `"${e.closest('.item').textContent.trim().slice(0, 30)}"` : 'a shape'}: move one of the two`);
    }
  }
  const tags = parts.filter(e => e.classList.contains('tag')), said = e => (e.nextElementSibling?.textContent || '').trim().slice(0, 30);
  for (const [i, a] of tags.entries()) for (const b of tags.slice(i + 1)) {
    const [l, t, r, u] = common(edges(a), edges(b));
    if (r - l > -6 && u - t > -6) found.push(`the tags "${said(a)}" and "${said(b)}" touch: leave 16 px or more between them. A tag is 1.75 times as high as its letters`);
  }
  const side = F.under?.free?.filter(([at]) => at <= F.under.now * F.under.step / F.under.fps).pop()?.[1];
  const free = { left: (x, y) => x < 768, right: (x, y) => x > 1152, top: (x, y) => y < 324, bottom: (x, y) => y > 778 }[side];
  if (free && !parts.some(e => e.tagName === 'text' && !e.classList.contains('source') && !F.pins.some(p => p.el.contains(e)) && free(...middle(e))))
    found.push(`the ${side} of the picture is kept free for words (free="${side}"), and none but labels stand there: put the heading or a number there, or take free= out and the things become larger`);
  return found;
}

const looks = () => [stage.innerHTML + fixed.innerHTML, F.under ? F.under.now : null];      // all that is drawn at this moment, without the slow drift, and which picture lies below

const ready = (async () => {
  const load = async name => { const r = await fetch(name); if (!r.ok) throw Error(`${name} is missing`); return r.json() };
  const film = await load('/film.json'), timeline = await load('/timeline.json');
  F.film = film;
  F.scene = timeline.scenes[SCENE_ID];
  if (!F.scene) throw Error(`${SCENE_ID} is not in timeline.json; run timing.py`);
  F.said = new Set(numbers([film.title || '', ...Object.values(timeline.scenes).flatMap(s => s.lines).flatMap(l => [l.text, l.spoken])].join(' ')));
  for (const [name, color] of Object.entries(film.colors || {})) document.documentElement.style.setProperty('--' + name, color);
  brush.fillStyle = getComputedStyle(document.documentElement).getPropertyValue('--bg').trim();
  F.page = brush.fillStyle;      // as #rrggbb
  for (const [weight, file] of Object.entries(film.fonts || {})) document.fonts.add(await new FontFace('Film', `url("/${file}")`, { weight }).load().catch(() => { throw Error(`the font ${file} that film.json names is missing or cannot be read`) }));
  await new Promise((ok, no) => {
    const s = document.createElement('script');
    s.src = `/scenes/${SCENE_ID}.js`;
    s.onload = ok;
    s.onerror = () => no(Error(`scenes/${SCENE_ID}.js is missing`));
    document.body.append(s);
  });
  const u = await fetch(`/under/${SCENE_ID}/frames.json`);
  if (u.ok) F.under = { now: 0, zoom: 1.012, ...await u.json() };
  if (!build) throw Error(`scenes/${SCENE_ID}.js did not call SCENE(...); look for a mistake in its syntax`);
  build(F);
  if (F.under && !F.drift) F.under.zoom = 1;
  F.veil = document.createElementNS(NS, 'rect');
  for (const [k, v] of Object.entries({ x: 0, y: 0, width: 1920, height: 1080, class: 'bg' })) F.veil.setAttribute(k, v);
  fixed.append(F.veil);
  await Promise.all([...document.querySelectorAll('image')].map(e => { const i = new Image(), name = i.src = e.getAttribute('href'); return i.decode().catch(() => { throw Error(`the picture ${name} is missing or cannot be read`) }) }));
  await seek(0);
  return { seconds: F.scene.seconds };
})();
