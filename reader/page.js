// Skrypt czytnika (skrypty dokumentu są wyłączone).
// Markdown to jedna część: sam dokument. EPUB to pusta strona, w której każdy plik książki jest ramką o wysokości
// swojej treści, więc całość przewija się jak jeden tekst, a style plików się nie mieszają.
// Pozycja = część + numer bloku u góry okna + ułamek jego wysokości; przeżywa zmianę szerokości i fontu.
(() => {
  if (self !== top) return top.jkk?.attach(self);

  const BOOK = __BOOK__;       // {parts: [url], sizes: [bajty], toc: [[część, id]], start: cel, column: szerokość, frames: bool, picked: tekst}
  const EDGE = 12;
  const NEAR = 3;              // tyle części po obu stronach jest wczytanych zawsze...
  const BUDGET = 3e6;          // ...a dalsze w tle, dopóki książka mieści się w tylu bajtach HTML
  const SEL = 'p,li,h1,h2,h3,h4,h5,h6,pre,blockquote,tr,img,svg,figure,div,dt,dd,hr';
  const root = document.documentElement;
  const parts = BOOK.parts.map((url, n) => ({n, url, size: BOOK.sizes[n], els: [], h: 0}));
  const post = m => window.webkit.messageHandlers.reader.postMessage(JSON.stringify({...m, book: BOOK.parts[0]}));
  const clean = s => s.replace(/\s+/g, ' ').trim();
  const shell = {doc: document, win: window};      // strona z ramkami; w niej jest dymek przypisu
  const max = () => root.scrollHeight - innerHeight;
  const loaded = () => parts.filter(p => p.doc);
  const byId = (p, id) => p.doc.getElementById(id) || p.doc.getElementsByName(id)[0];
  const shift = p => p.frame ? p.frame.getBoundingClientRect().top : 0;     // z układu ramki do układu okna
  const start = p => p.frame ? shift(p) : -scrollY;
  let target = BOOK.start, expected = -1, timer = 0, busy = false, ready = false, width = BOOK.column;

  // --- części

  function load(p) {
    p.wait ??= new Promise(done => {
      p.done = done;
      p.frame = document.createElement('iframe');
      p.frame.setAttribute('scrolling', 'no');
      p.frame.addEventListener('load', done);    // także gdy część się nie wczyta
      p.frame.src = p.url;
      document.body.insertBefore(p.frame, parts.slice(p.n + 1).find(q => q.frame)?.frame ?? null);
    });
    return p.wait;
  }

  function open(p, win) {
    p.win = win;
    p.doc = win.document;
    const body = p.doc.body || p.doc.documentElement;
    p.els = [...body.querySelectorAll(SEL)];
    viewport(p);
    p.doc.addEventListener('click', e => clicked(p, e), true);
    p.doc.addEventListener('mousedown', () => loaded().forEach(q => q !== p && q.doc.getSelection().removeAllRanges()));
    p.doc.addEventListener('mousemove', e => { requestAnimationFrame(() => hover(p, e)); near(e); }, {passive: true});
    p.doc.documentElement.addEventListener('mouseleave', fade);
    if (BOOK.frames) p.doc.addEventListener('keydown', keys);
    if (query && hits.includes(p.n)) collect(p);
    fit(p);
    sizes.observe(p.doc.documentElement);
    p.done?.();
  }

  // vh w ramce liczyłoby się od wysokości ramki; Python zamienia je na tę zmienną
  const viewport = p => {
    p.doc.documentElement.style.setProperty('--jkk-vh', innerHeight / 100 + 'px');
    p.doc.documentElement.style.setProperty('--jkk-col', width);
  };

  function fit(p) {
    if (!p.frame) return;
    const h = Math.ceil(p.doc.documentElement.getBoundingClientRect().height), d = h - p.h;
    if (!d) return;
    const above = shift(p) + p.h <= EDGE;
    p.h = h;
    p.frame.style.height = h + 'px';
    if (above) move(d);     // część nad oknem urosła: tekst przed oczami ma stać w miejscu
  }

  const sizes = new ResizeObserver(entries => {
    for (const e of entries) {
      const p = parts.find(q => q.doc === e.target.ownerDocument);
      if (p) fit(p);
      if (line?.ownerDocument === e.target.ownerDocument) { line.remove(); line = null; }
    }
    if (!timer) { apply(); report(); }
  });

  function current() {
    const all = loaded();
    return all.find(p => !p.frame || shift(p) + p.h > EDGE) || all[all.length - 1] || parts[target.n];
  }

  // Doczytywanie w tle, po jednej części, od najbliższych; w trakcie przewijania nad oknem tylko to, co konieczne.
  function pump() {
    if (busy || !ready || !BOOK.frames) return;
    const here = current().n, total = parts.reduce((s, p) => s + (p.wait ? p.size : 0), 0);
    let best = null, cost = Infinity;
    for (const p of parts) {
      const far = Math.abs(p.n - here), c = far + (p.n < here) / 2;
      if (!p.wait && c < cost && (far <= NEAR || total < BUDGET) && (!timer || p.n > here || far === 1)) [best, cost] = [p, c];
    }
    if (!best) return;
    busy = true;
    load(best).then(() => { busy = false; setTimeout(pump); });
  }

  // --- pozycja

  function move(d) {
    scrollTo({top: scrollY + d, behavior: 'instant'});
    expected = scrollY;
  }

  function locate() {
    for (const p of loaded()) {
      const y = shift(p);
      if (p.frame && y + p.h <= EDGE) continue;
      let at = null, box = null, i = -1;
      for (let n = 0; n < p.els.length; n++) {
        const r = p.els[n].getBoundingClientRect();
        if (r.bottom + y <= EDGE || !r.height) continue;
        if (at && !at.contains(p.els[n])) break;
        [at, box, i] = [p.els[n], r, n];
      }
      if (at) return {n: p.n, i, f: Math.max(0, (EDGE - box.top - y) / box.height), t: start(p) >= -1, text: clean(at.textContent).slice(0, 90)};
    }
    const p = current();
    return {n: p.n, i: 0, f: 0, t: true, text: ''};
  }

  function apply() {
    const p = parts[target.n];
    if (!p.doc) return;
    let y = start(p);
    const el = target.id ? byId(p, target.id) : target.t ? null : p.els[target.i];
    if (target.end) y = max() - scrollY;
    else if (el) {
      const r = el.getBoundingClientRect();
      y = r.top + shift(p) + (target.id ? 0 : target.f * r.height) - EDGE;
    }
    move(y);
  }

  // Pozycja spisu: ostatnia, która zaczyna się nad podaną wysokością; domyślnie w górnej ćwiartce okna.
  function section(at, line = innerHeight / 4) {
    const tops = BOOK.toc.map(([n, id]) => {
      if (n !== at.n) return n < at.n ? (n - at.n) * 1e9 : Infinity;
      const el = id && byId(parts[n], id);
      return el ? el.getBoundingClientRect().top + shift(parts[n]) : start(parts[n]);
    });
    let best = -1;
    tops.forEach((y, k) => { if (y <= line && (best < 0 || y >= tops[best])) best = k; });
    // Początek części, a jej pierwszy śródtytuł jest tuż niżej: to już on jest bieżący.
    const first = BOOK.toc.findIndex(([n]) => n === at.n);
    if (at.t && first >= 0 && tops[first] > line && tops[first] < innerHeight) best = tops.lastIndexOf(tops[first]);
    return best;
  }

  function report() {
    place();
    const at = locate(), p = parts[at.n];
    const end = parts[parts.length - 1].doc && scrollY >= max() - 2;
    const part = p.frame ? -shift(p) / (p.h || 1) : scrollY / (max() || 1);
    post({pos: {...at, part: Math.min(1, Math.max(0, part)), end: !!end, toc: target.toc ?? section(at)}});
  }

  async function go(to) {
    closeNote();
    clearTimeout(timer);
    timer = 0;
    target = to;
    if (!parts[to.n].doc) await load(parts[to.n]);
    if (target !== to) return;
    apply();
    report();
    pump();
  }

  addEventListener('scroll', () => {
    pump();
    if (Math.abs(scrollY - expected) < 1) return;
    closeNote();
    clearTimeout(timer);
    timer = setTimeout(() => { timer = 0; target = locate(); expected = scrollY; report(); pump(); }, 100);
  }, {passive: true});
  addEventListener('resize', () => { closeNote(); loaded().forEach(viewport); });

  // Ramka nie oddaje klawiszy przewijania oknu, więc robi to skrypt.
  function keys(e) {
    if (e.ctrlKey || e.altKey || e.metaKey) return;
    const page = innerHeight - 60;
    const by = {' ': e.shiftKey ? -page : page, PageDown: page, PageUp: -page, ArrowDown: 40, ArrowUp: -40}[e.key];
    if (by) scrollBy({top: by, behavior: 'instant'});
    else if (e.key === 'Home') go({n: 0, i: 0, f: 0, t: true});
    else if (e.key === 'End') go({n: parts.length - 1, end: true});
    else return;
    e.preventDefault();
  }

  // --- wyszukiwanie (własne zamiast FindController: ten zaznacza na żółto także jasny tekst)

  let query = '', hits = [], cursor = null;

  function collect(p) {
    const nodes = [], starts = [], walker = p.doc.createTreeWalker(p.doc.body || p.doc.documentElement, NodeFilter.SHOW_TEXT);
    let text = '';
    for (let n = walker.nextNode(); n; n = walker.nextNode()) {
      if (n.parentElement.closest('script,style,#jkk-note')) continue;
      nodes.push(n);
      starts.push(text.length);
      text += n.data;
    }
    let k = 0;
    const point = at => {
      while (k + 1 < starts.length && starts[k + 1] <= at) k++;
      return [nodes[k], at - starts[k]];
    };
    const words = query.split(' ').map(w => w.replace(/[\\^$.*+?()[\]{}|]/g, '\\$&'));
    p.found = [...text.matchAll(new RegExp(words.join('\\s+'), 'gi'))].map(m => {
      const range = p.doc.createRange();
      range.setStart(...point(m.index));
      const [node, offset] = point(m.index + m[0].length - 1);
      range.setEnd(node, offset + 1);
      return range;
    });
    p.win.CSS.highlights.set('jkk-hits', new p.win.Highlight(...p.found));
  }

  async function found(n) {
    const p = parts[n];
    if (!p.doc) await load(p);
    if (p.doc && !p.found) collect(p);
    return p.found || [];
  }

  // where: numery części, w których Python znalazł tekst
  async function find(text, step, where) {
    if (text !== query) {
      clear();
      [query, hits] = [text, where];
      loaded().filter(p => hits.includes(p.n)).forEach(collect);
      const here = locate().n;
      const n = step > 0 ? hits.find(h => h >= here) ?? hits[0] : hits.findLast(h => h <= here) ?? hits[hits.length - 1];
      const list = await found(n), y = r => r.getBoundingClientRect().top + shift(parts[n]);
      if (query !== text) return;
      const k = n !== here ? (step > 0 ? 0 : list.length - 1)
        : step > 0 ? list.findIndex(r => y(r) >= 0) : list.findLastIndex(r => y(r) < innerHeight);
      cursor = {n, k: k < 0 && step > 0 ? list.length : k};
    } else if (cursor) {
      cursor.k += step;
    } else {
      return;
    }
    for (let tries = 0; !parts[cursor.n].found?.[cursor.k]; tries++) {
      if (tries > hits.length) return post({nohit: true});
      const n = hits[(hits.indexOf(cursor.n) + step + hits.length) % hits.length], list = await found(n);
      if (query !== text) return;
      cursor = {n, k: step > 0 ? 0 : list.length - 1};
    }
    const p = parts[cursor.n], range = p.found[cursor.k];
    loaded().forEach(q => q.win.CSS.highlights.delete('jkk-now'));
    p.win.CSS.highlights.set('jkk-now', new p.win.Highlight(range));
    const y = range.getBoundingClientRect().top + shift(p);
    if (y < 60 || y > innerHeight - 60) {
      move(y - innerHeight / 3);
      target = locate();
      report();
    }
    pump();
  }

  function clear() {
    [query, hits, cursor] = ['', [], null];
    for (const p of loaded()) {
      p.found = null;
      p.win.CSS.highlights.clear();
    }
  }

  // --- przypisy w dymku

  let bubble = null, source = null;
  const BLOCKS = 'aside,li,p,dd,td,div,section,blockquote';
  const kind = el => (el.getAttribute('epub:type') || el.getAttributeNS('http://www.idpf.org/2007/ops', 'type') || '') +
    ' ' + (el.getAttribute('role') || '');

  function isNote(a) {
    if (!a.hash) return false;
    if (/noteref/.test(kind(a))) return true;
    // Starsze książki bez oznaczeń: indeks górny, [1] lub *, ale nie na początku bloku (tam stoi odnośnik powrotny).
    if (!a.closest('sup') && !a.querySelector('sup') && !/^\s*([[(]?\d+[\])]?|\*+)\s*$/.test(a.textContent)) return false;
    const block = a.closest(BLOCKS);
    if (!block) return false;
    const before = a.ownerDocument.createRange();
    before.setStart(block, 0);
    before.setEndBefore(a);
    return before.toString().trim() !== '';
  }

  function closeNote() {
    if (!bubble) return;
    bubble.remove();
    bubble = null;
    post({note: false});
  }

  function showNote(from, p, id) {
    let el = p.doc && id && byId(p, id);
    if (el && !el.matches(BLOCKS)) el = el.closest(BLOCKS);
    if (!el || !el.textContent.trim()) return false;
    const copy = document.importNode(el, true), images = el.querySelectorAll('img');
    copy.querySelectorAll('img').forEach((img, n) => { img.src = images[n].src; });
    for (const a of copy.querySelectorAll('a')) {
      if (/backlink/.test(kind(a)) || source.id && a.hash === '#' + source.id || /^\s*[↩↑⏎^]\ufe0e?\s*$/.test(a.textContent)) a.remove();
    }
    for (const e of copy.querySelectorAll('script,style')) e.remove();
    for (const e of copy.querySelectorAll('[id]')) e.removeAttribute('id');
    closeNote();
    bubble = document.createElement('div');
    bubble.id = 'jkk-note';
    bubble.setAttribute('role', 'note');
    const inner = bubble.appendChild(document.createElement('div'));
    inner.append(...copy.childNodes);
    document.body.appendChild(bubble);
    const at = source.getBoundingClientRect(), y = shift(from), box = bubble.getBoundingClientRect(), mid = at.left + at.width / 2;
    const left = Math.max(12, Math.min(mid - box.width / 2, root.clientWidth - box.width - 12));
    const above = at.bottom + y + box.height + 20 > innerHeight && at.top + y > box.height + 20;
    bubble.className = above ? 'above' : 'below';
    bubble.style.left = left + 'px';
    bubble.style.top = (above ? at.top + y - box.height - 10 : at.bottom + y + 10) + 'px';
    bubble.style.setProperty('--tip', Math.max(14, Math.min(mid - left, box.width - 14)) + 'px');
    post({note: true});
    return true;
  }

  function clicked(p, e) {
    const a = e.target.closest?.('a[href]');
    if (bubble && bubble.contains(e.target) && !a) return;
    const again = bubble && a === source;
    closeNote();
    if (!a) return;
    e.preventDefault();     // wszystkie odnośniki otwiera Python; w ramce CSP zatrzymałby je wcześniej
    if (again) return;
    const href = new URL(a.getAttribute('href'), a.baseURI).href, url = decodeURI(href.split('#')[0]);
    const to = isNote(a) && parts.find(q => decodeURI(q.url) === url);
    if (!to) return post({follow: href});
    source = a;
    load(to).then(() => showNote(p, to, decodeURIComponent(a.hash.slice(1))) || post({follow: href}));
  }

  // --- wiersz pod kursorem

  let line = null;
  const calm = matchMedia('(prefers-reduced-motion: reduce)');
  const animate = (el, from, to, ms) => el.animate({opacity: [from, to]}, {duration: calm.matches ? 0 : ms, easing: 'ease-out', fill: 'forwards'});

  // Stary wiersz gaśnie od bieżącej jasności, więc przy szybkim ruchu nic nie błyska.
  function fade() {
    if (!line) return;
    const old = line;
    line = null;
    animate(old, old.ownerDocument.defaultView.getComputedStyle(old).opacity, 0, 350).onfinish = () => old.remove();
  }

  function hover(p, e) {
    if (e.buttons) return fade();
    const y = e.clientY, old = line?.ownerDocument === p.doc && line.getBoundingClientRect();
    if (old && y >= old.top && y < old.bottom && e.clientX >= old.left && e.clientX < old.right) return;
    const at = p.doc.caretRangeFromPoint(e.clientX, y), text = at?.startContainer;
    let best = null, off = Infinity;
    // Znak przed i za karetką: na złamaniu wiersza leżą w różnych wierszach.
    for (const k of text?.nodeType === 3 ? [at.startOffset - 1, at.startOffset] : []) {
      if (k < 0 || k >= text.length) continue;
      at.setStart(text, k);
      at.setEnd(text, k + 1);
      const r = at.getBoundingClientRect(), d = Math.abs(r.top + r.height / 2 - y);
      if (r.height && d < off) [best, off] = [r, d];
    }
    if (!best) return fade();
    let block = text.parentElement;
    while (/^(inline|contents|ruby)/.test(p.win.getComputedStyle(block).display)) block = block.parentElement;
    const box = block.getBoundingClientRect(), h = Math.max(best.height, parseFloat(p.win.getComputedStyle(block).lineHeight) || 0);
    if (off > h / 2 + 2) return fade();      // odstęp między akapitami
    fade();
    line = p.doc.createElement('div');
    line.className = 'jkk-line';
    line.style.cssText = `left:${box.left + p.win.scrollX - 6}px;top:${best.top + best.height / 2 - h / 2 + p.win.scrollY}px;width:${box.width + 12}px;height:${h}px`;
    p.doc.documentElement.append(line);
    animate(line, 0, 1, 200);
  }

  // --- szerokość kolumny: 1 = 64 znaki; uchwyty na obu brzegach, bo kolumna jest wyśrodkowana

  const edges = [0, 1].map(() => document.createElement('div'));
  const half = () => parseFloat(root.style.getPropertyValue('--jkk-edge'));
  const near = e => root.classList.toggle('jkk-near', Math.abs(Math.abs(e.clientX - root.clientWidth / 2) - half()) < 90);

  function place() {
    const box = current().doc?.body?.getBoundingClientRect();
    if (box) root.style.setProperty('--jkk-edge', Math.min(box.width / 2 - 12, root.clientWidth / 2 - 20) + 'px');   // przy krawędzi okna leży suwak
  }

  // W trakcie ciągnięcia zmienia się tylko to, co widać; reszta książki po puszczeniu.
  function column(w, all = true) {
    width = w;
    loaded().filter(p => all || !p.frame || shift(p) < innerHeight && shift(p) + p.h > 0).forEach(viewport);
    place();
  }

  for (const edge of edges) {
    edge.className = 'jkk-edge';
    let unit = 0, next = 0;
    edge.addEventListener('pointerdown', e => {
      const doc = current().doc, probe = doc.createElement('div');
      if (e.button || !doc.body) return;
      e.preventDefault();
      probe.style.cssText = 'position:absolute;visibility:hidden;width:64ch';
      doc.body.append(probe);
      unit = probe.getBoundingClientRect().width;
      probe.remove();
      edge.setPointerCapture(e.pointerId);
      root.classList.add('jkk-drag');
    });
    edge.addEventListener('pointermove', e => {
      if (!unit) return;
      const w = (Math.abs(e.clientX - root.clientWidth / 2) - 12) * 2 / unit;
      if (!next) requestAnimationFrame(() => { column(next, false); next = 0; });
      next = Math.round(Math.min(3, Math.max(.4, w)) * 100) / 100;
    });
    edge.addEventListener('lostpointercapture', () => {
      if (unit) requestAnimationFrame(() => post({column: width}));
      unit = 0;
      root.classList.remove('jkk-drag');
    });
    edge.addEventListener('dblclick', () => post({column: 1}));
  }
  root.append(...edges);

  // --- zaznaczenie

  function selection() {
    for (const p of [...loaded(), shell]) {
      const s = p.doc.getSelection();
      if (s.rangeCount && s.toString().trim()) return {p, range: s.getRangeAt(0), text: clean(s.toString())};
    }
    return null;
  }

  // Zakładka w miejscu zaznaczenia: blok, w którym się zaczyna, i wysokość wiersza w tym bloku.
  function markSelection() {
    const s = selection();
    if (!s) return;
    let {p, range} = s, from = range.startContainer;
    if (bubble && bubble.contains(from)) [from, p] = [source, parts.find(q => q.doc === source.ownerDocument)];
    const i = p.els.findLastIndex(el => el.contains(from));
    if (i < 0) return;
    const box = p.els[i].getBoundingClientRect(), y = from === source ? box.top : (range.getClientRects()[0] || box).top;
    post({mark: {n: p.n, i, f: Math.min(1, Math.max(0, (y - box.top) / (box.height || 1))), t: false, text: s.text.slice(0, 90)}});
  }
  const lookup = n => { const s = selection(); if (s) post({lookup: n, text: s.text.slice(0, 500)}); };

  // Zaznaczenie z rozdziałem i otoczeniem, żeby pytanie było zrozumiałe bez książki. Handler ai: mieści ok. 13 tys. znaków.
  function ask() {
    const s = selection();
    if (!s) return;
    let {p, range} = s, note = '', block = null;
    if (bubble && bubble.contains(range.startContainer)) {      // otoczeniem przypisu jest miejsce, z którego prowadzi
      note = clean(bubble.textContent);
      p = parts.find(q => q.doc === source.ownerDocument);
      range = p.doc.createRange();
      range.selectNode(source);
    }
    const text = (from, i, to, j) => {
      const r = p.doc.createRange(), walk = p.doc.createTreeWalker(p.doc.body, NodeFilter.SHOW_TEXT);
      let out = '';
      r.setStart(from, i);
      r.setEnd(to, j);
      while (walk.nextNode()) {
        const node = walk.currentNode, own = node.parentElement.closest(SEL);
        if (!r.intersectsNode(node) || node.parentElement.closest('script,style')) continue;
        if (own !== block) out += '\n';
        block = own;
        out += node.data.slice(node === from ? i : 0, node === to ? j : undefined).replace(/\s+/g, ' ');
      }
      return out;
    };
    const tidy = t => t.split('\n').map(clean).filter(Boolean).join('\n');
    const cut = (t, max) => t.length > max ? t.slice(0, max) + '…' : t;
    const {startContainer: a, startOffset: i, endContainer: b, endOffset: j} = range, body = p.doc.body;
    const before = text(body, 0, a, i), picked = text(a, i, b, j), after = text(b, j, body, body.childNodes.length);
    const box = range.getClientRects()[0] || range.getBoundingClientRect();
    post({ask: {
      text: cut(note ? s.text : tidy(picked), 8000), note: cut(note, 1000), toc: section({n: p.n}, box.bottom + shift(p)),
      around: tidy((before.length > 1000 ? '…' + before.slice(-1000) : before) +
                   (picked.length > 200 ? ` ${BOOK.picked} ` : picked) + cut(after, 1000)),
    }});
  }

  window.jkk = {
    go, find, clear, closeNote, markSelection, lookup, ask, column, part: n => parts[n],
    attach(win) {
      const p = parts.find(q => q.frame?.contentWindow === win);
      if (p && !p.doc) open(p, win);
    },
  };

  const first = parts[target.n];
  if (BOOK.frames) {
    document.body.id = 'jkk-book';
    document.addEventListener('keydown', keys);
    document.addEventListener('click', e => clicked(shell, e), true);
    document.addEventListener('mousedown', () => loaded().forEach(p => p.doc.getSelection().removeAllRanges()));
  } else {
    first.wait = Promise.resolve();
    open(first, window);
  }
  load(first).then(() => {
    apply();
    report();
    requestAnimationFrame(() => requestAnimationFrame(() => { ready = true; post({ready: true}); pump(); }));
  });
})();
