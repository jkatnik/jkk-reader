#!/usr/bin/python3
"""Test na prawdziwych oknach (mignie kilka okien): ./test_ui.py [CZĘŚĆ...]; części biegną równolegle."""
import hashlib
import http.server
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import zipfile
from types import SimpleNamespace
from urllib.parse import parse_qs, quote_plus, unquote, urlsplit

TMP = tempfile.mkdtemp(prefix='jkk-reader-test-')
os.environ['XDG_STATE_HOME'] = TMP
os.environ.update(LC_ALL='pl_PL.UTF-8', LANGUAGE='pl')     # testy czytają polskie teksty
os.environ['XDG_CACHE_HOME'] = os.path.join(TMP, 'cache')
from reader import app as A, state, texts  # noqa: E402
from test import CONTAINER  # noqa: E402

app = None


def wait(cond, what, limit=8):
    end = time.time() + limit
    while time.time() < end:
        while A.GLib.MainContext.default().iteration(False):
            pass
        value = cond()
        if value:
            return value
        time.sleep(.005)
    raise AssertionError('nie doczekano się: ' + what)


def pause(t=.4):
    end = time.time() + t
    wait(lambda: time.time() > end, 'pauza')


def js(win, code):
    out = []
    win.web.evaluate_javascript(code, -1, None, None, None, lambda w, r: out.append(w.evaluate_javascript_finish(r).to_string()))
    return wait(lambda: out, code)[0]


def start():
    """Drugie wywołanie udaje ponowne uruchomienie: stan wraca wyłącznie z dysku."""
    global app
    if app:
        app.state = state.load()
        return
    app = A.Reader(A.Gio.ApplicationFlags.NON_UNIQUE)
    app.register(None)


def stop():
    for w in app.get_windows():
        w.close()
    pause(.1)
    app.flush()


def opened(path):
    w = app.open_path(path)
    wait(lambda: w.ready and w.pos, 'otwarcie ' + path)
    pause(.2)
    return w


def mouse(win, number):
    for kind in (A.Gdk.EventType.BUTTON_PRESS, A.Gdk.EventType.BUTTON_RELEASE):
        e = A.Gdk.Event.new(kind)
        e.window = win.web.get_window()
        e.set_device(A.Gdk.Display.get_default().get_default_seat().get_pointer())
        e.button.button, e.button.x, e.button.y = number, 200, 200
        A.Gtk.main_do_event(e)


def part(n):
    return 'jkk.part(%d).doc' % n


def whole(win):
    wait(lambda: js(win, '[0, 1, 2].every(n => jkk.part(n).doc)') == 'true', 'cała książka w tle')
    pause(.2)


def digest(path):
    with open(path, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()


def make_files(port):
    evil = ('<script>document.body.dataset.hacked=1</script><img src="http://127.0.0.1:{0}/img" onerror="document.body.dataset.hacked=1"/>'
            '<link rel="stylesheet" href="http://127.0.0.1:{0}/css"/><link rel="preconnect" href="http://127.0.0.1:{0}"/>'
            '<link rel="dns-prefetch" href="http://127.0.0.1:{0}"/><iframe src="http://127.0.0.1:{0}/frame"></iframe>'
            '<style>@import url(http://127.0.0.1:{0}/imp); p {{ background: url(http://127.0.0.1:{0}/bg) }}</style>').format(port)
    paras = lambda c: ''.join('<p>Rozdział %s akapit %d. %s</p>' % (c, n, 'Słowa płyną dalej i dalej. ' * 12) for n in range(60))
    page = '<html xmlns="http://www.w3.org/1999/xhtml"><head><title/></head><body><h1 id="h">Tytuł %s</h1>%s</body></html>'
    parts = {'1': page % (1, evil + '<p><a id="note" href="c3.xhtml#mid">przypis</a> <a id="www" href="https://example.invalid/">www</a> '
                             '<a id="r1" epub:type="noteref" xmlns:epub="http://www.idpf.org/2007/ops" href="#fn1"><b>?</b></a> <a id="r2" href="c3.xhtml#fn2"><sup>2</sup></a></p>'
                             '<aside id="fn1"><p>Treść pierwsza <a href="#r1">wróć</a></p></aside>' + paras('pierwszy')),
             '2': (page % (2, '<div id="vh" style="height: 50vh"></div>' + paras('drugi'))).replace(
                 '<title/>', '<title/><link rel="stylesheet" href="b.css"/>'),
             '3': page % (3, '<p><a id="fn2" href="c1.xhtml#r2">2</a> Treść druga</p>' + paras('trzeci') + '<h2 id="mid">Środek</h2><p>Unikalna <b>igła</b> w stogu</p>' + paras('dalszy'))}
    opf = ('<package><metadata><title>Książka</title><creator>Jan Ż &amp; S-ka</creator></metadata><manifest>%s<item id="t" href="t.ncx" media-type="application/x-dtbncx+xml"/>'
           '</manifest><spine toc="t">%s</spine></package>') % (
        '<item id="css" href="b.css" media-type="text/css"/>' + ''.join('<item id="c%s" href="c%s.xhtml" media-type="application/xhtml+xml"/>' % (n, n) for n in parts),
        ''.join('<itemref idref="c%s"/>' % n for n in parts))
    ncx = '<ncx><navMap>%s</navMap></ncx>' % ''.join(
        '<navPoint><navLabel><text>%s</text></navLabel><content src="%s"/></navPoint>' % e for e in
        (('Pierwszy', 'c1.xhtml'), ('Drugi', 'c2.xhtml'), ('Trzeci', 'c3.xhtml'), ('Środek', 'c3.xhtml#mid')))
    epub = os.path.join(TMP, 'książka.epub')
    with zipfile.ZipFile(epub, 'w') as z:
        z.writestr('META-INF/container.xml', CONTAINER)
        z.writestr('O/c.opf', opf)
        z.writestr('O/t.ncx', ncx)
        z.writestr('O/b.css', 'body { font-style: italic } #vh { width: 10vh }')
        for n, data in parts.items():
            z.writestr('O/c%s.xhtml' % n, data)
    md = os.path.join(TMP, 'plik ż.md')
    os.mkdir(os.path.join(TMP, 'img'))
    with open(os.path.join(TMP, 'img', 'a b.svg'), 'w') as f:
        f.write('<svg xmlns="http://www.w3.org/2000/svg" width="40" height="40"><rect width="40" height="40"/></svg>')
    with open(md, 'w') as f:
        f.write('# Nagłówek\n\n![logo](img/a%20b.svg)\n\n[dalej](#część-7) [inny](drugi.md)\n\n' + evil + '\n\n' +
                '\n\n'.join('## Część %d\n\n%s' % (n, 'Tekst akapitu. ' * 60) for n in range(20)))
    with open(os.path.join(TMP, 'drugi.md'), 'w') as f:
        f.write('# Drugi\n')
    return epub, md


def top(win):
    pause(.3)
    return win.pos['text'][:40]


def marks(win):
    return [r for r in win.marks.get_children() if r.mark]


def setup():
    hits = []

    class Server(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            hits.append(self.path)
            self.send_error(404)

        def log_message(self, *_a):
            pass

    class Counting(http.server.ThreadingHTTPServer):
        def get_request(self):
            hits.append('połączenie')
            return super().get_request()
    server = Counting(('127.0.0.1', 0), Server)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    epub, md = make_files(server.server_port)
    before = digest(epub), digest(md)
    start()
    return epub, md, before, hits


def finish(epub, md, before, hits):
    stop()
    assert (digest(epub), digest(md)) == before, 'dokumenty bez zmian'
    assert not hits, hits


def markdown(epub, md):
    # izolacja i Markdown
    w = opened(md)
    assert js(w, 'document.body.dataset.hacked') == 'undefined'
    assert js(w, 'document.querySelector("img").naturalWidth > 0') == 'true', 'obraz lokalny'
    assert w.l_title.get_text() == 'Nagłówek' and len(w.toc.get_children()) == 21
    js(w, 'document.querySelector("a[href=\\"#część-7\\"]").click()')
    pause()
    assert top(w) == 'Część 7', w.pos
    w.go_back()
    assert top(w) == 'Nagłówek', w.pos
    js(w, 'document.querySelector("a[href=\\"drugi.md\\"]").click()')
    wait(lambda: len(app.get_windows()) == 2, 'drugie okno z odnośnika')
    next(x for x in app.get_windows() if x is not w).close()
    pause()
    assert app.open_path(md) is w and len(app.get_windows()) == 1, 'ten sam plik nie tworzy okna'


def nawigacja(epub, md):
    w = opened(epub)
    whole(w)
    assert js(w, part(0) + '.body.dataset.hacked') == 'undefined'
    pause(1)  # czas na ewentualne żądania; sprawdza je finish()
    assert w.l_chapter.get_text() == 'Pierwszy' and w.pos['t']
    w.toggle_marks()
    pause()
    assert w.side.get_allocated_width() < 300
    w.escape()
    urls, A.Gtk.show_uri_on_window = [], lambda _w, u, _t: urls.append(u)
    js(w, part(0) + '.getElementById("www").click()')
    wait(lambda: urls == ['https://example.invalid/'], 'odnośnik zewnętrzny')

    # odnośnik, powrót, przyciski myszy
    js(w, 'scrollTo(0, 150)')
    origin = top(w)
    js(w, part(0) + '.getElementById("note").click()')
    wait(lambda: w.path == 'O/c3.xhtml', 'odnośnik do innej części')
    assert top(w) == 'Środek' and w.current == 3, w.pos
    w.go_back()
    wait(lambda: w.path == 'O/c1.xhtml', 'powrót')
    assert top(w) == origin, (w.pos, origin)
    mouse(w, 9)
    wait(lambda: w.path == 'O/c3.xhtml', 'przycisk myszy dalej')
    assert top(w) == 'Środek'
    mouse(w, 8)
    wait(lambda: w.path == 'O/c1.xhtml', 'przycisk myszy wstecz')
    assert top(w) == origin and not w.back
    mouse(w, 8)
    assert top(w) == origin, 'pusta historia niczego nie zmienia'

    # części tworzą jeden ciąg, w obie strony, a ich style się nie mieszają
    gap = 'jkk.part(1).frame.getBoundingClientRect().top - jkk.part(0).frame.getBoundingClientRect().bottom'
    assert js(w, gap) == '0'
    js(w, 'scrollTo(0, scrollY + jkk.part(1).frame.getBoundingClientRect().top - 300)')
    pause()
    assert w.path == 'O/c1.xhtml' and w.l_chapter.get_text() == 'Pierwszy'
    js(w, 'scrollBy(0, 400)')
    pause()
    assert w.path == 'O/c2.xhtml' and w.l_chapter.get_text() == 'Drugi'
    js(w, 'scrollBy(0, -400)')
    pause()
    assert w.path == 'O/c1.xhtml'
    style = 'getComputedStyle(%s.body).fontStyle'
    assert [js(w, style % part(n)) for n in range(3)] == ['normal', 'italic', 'normal']
    assert js(w, 'Math.abs(%s.getElementById("vh").offsetHeight - innerHeight / 2) < 2' % part(1)) == 'true'
    before = float(js(w, 'scrollY'))
    js(w, part(0) + '.dispatchEvent(new KeyboardEvent("keydown", {key: " ", bubbles: true}))')
    assert float(js(w, 'scrollY')) > before + 300, 'spacja w ramce'

    # spis treści
    w.toc.emit('row-activated', w.toc.get_row_at_index(3))
    wait(lambda: w.path == 'O/c3.xhtml', 'spis')
    assert top(w) == 'Środek'
    w.prev()
    pause()
    assert w.current == 2 and w.path == 'O/c3.xhtml'
    w.prev()
    wait(lambda: w.current == 1 and w.path == 'O/c2.xhtml', 'poprzednia pozycja')
    w.next()
    wait(lambda: w.current == 2, 'następna pozycja')


def wyszukiwanie(epub, md):
    w = opened(epub)
    now = lambda: js(w, '[0, 1, 2].map(n => [...(jkk.part(n).win?.CSS.highlights.get("jkk-now") || [])].map(r => n + ":" + r)).flat().join()')
    w.find_open()
    place = top(w), w.path
    w.entry.set_text('nie ma tego')
    w.find_next()
    pause()
    assert w.entry.get_style_context().has_class('error') and (top(w), w.path) == place
    w.entry.set_text('UNIKALNA igła')
    w.find_next()
    wait(lambda: w.path == 'O/c3.xhtml', 'trafienie w trzeciej części, przez granicę znaczników')
    pause()
    assert now() == '2:Unikalna igła', now()
    visible = ('{ const r = %s.querySelector("b").getBoundingClientRect(), y = jkk.part(2).frame.getBoundingClientRect().top; '
               'r.top + y >= 0 && r.bottom + y <= innerHeight }')
    assert js(w, visible % part(2)) == 'true'
    w.entry.set_text('Tytuł')
    seen = []
    for step in (w.find_next, w.find_next, w.find_next, w.find_prev, w.find_prev):
        step()
        pause()
        seen.append(now())
    assert seen == ['0:Tytuł', '1:Tytuł', '2:Tytuł', '1:Tytuł', '0:Tytuł'], seen
    w.escape()
    assert now() == ''


def pozycja(epub, md):
    w = opened(epub)
    # pozycja: wielkość tekstu, rozmiar okna, ponowne otwarcie; zakładki
    w.go('O/c2.xhtml', w.TOP)
    wait(lambda: w.path == 'O/c2.xhtml', 'drugi')
    pause()
    js(w, 'scrollBy(0, %s.querySelectorAll("p")[30].getBoundingClientRect().top + jkk.part(1).frame.getBoundingClientRect().top + 20)' % part(1))
    place = top(w)
    assert place.startswith('Rozdział drugi akapit 30.'), place
    w.toggle_mark()
    assert len(marks(w)) == 1 and w.b_mark.get_style_context().has_class('on')
    w.bigger(), w.bigger(), w.bigger()
    assert top(w) == place, 'po powiększeniu: %s' % w.pos
    w.resize(500, 600)
    assert top(w) == place, 'po zmianie okna: %s' % w.pos
    w.toggle_toc()
    assert top(w) == place, 'po otwarciu panelu: %s' % w.pos
    w.normal()
    w.set_visible(True)
    stop()
    start()
    w = opened(epub)
    assert w.side.get_visible() and w.tabs.get_visible_child_name() == 'toc', 'panel wraca po restarcie'
    w.toggle_marks()
    w.escape()
    assert not w.side.get_visible() and app.state['side'] == ''
    pause()
    assert w.path == 'O/c2.xhtml' and top(w) == place, w.pos
    whole(w)  # wcześniejsze części dochodzą nad oknem
    assert w.path == 'O/c2.xhtml' and top(w) == place, w.pos
    assert len(marks(w)) == 1
    w.go('O/c2.xhtml', w.TOP)
    assert top(w) == 'Tytuł 2'
    w.toggle_mark()
    assert [r.mark['text'][:5] for r in marks(w)] == ['Tytuł', 'Rozdz']
    w.marks.emit('row-activated', marks(w)[1])
    assert top(w) == place
    w.toggle_mark()
    assert [r.mark['text'][:5] for r in marks(w)] == ['Tytuł']


def historia(epub, md):
    # historia i błędy
    opened(md)
    w = opened(os.path.join(TMP, 'drugi.md'))
    opened(epub).toggle_mark()
    for path, text in ((os.path.join(TMP, 'brak.md'), 'nie istnieje'), (__file__, 'Nieobsługiwany')):
        e = app.open_path(path)
        assert text in e.l_error.get_text() and e.l_error.get_visible() and not e.doc
    os.unlink(os.path.join(TMP, 'drugi.md'))
    e.show_start()
    rows = e.recent.get_children()
    assert [os.path.basename(r.file) for r in rows] == ['książka.epub', 'drugi.md', 'plik ż.md'], [r.file for r in rows]
    e.forget(os.path.join(TMP, 'drugi.md'))
    assert len(e.recent.get_children()) == 2
    e.forget(epub)
    assert len(e.recent.get_children()) == 2, 'zakładki wymagają potwierdzenia'
    e.dialog.response(A.Gtk.ResponseType.YES)
    pause(.1)
    assert len(e.recent.get_children()) == 1
    e.escape()
    for name in A.THEMES:
        app.set_theme(name)
    w.show_keys()
    pause()
    w.keys_window.destroy()
    stop()
    assert state.load()['theme'] == 'sepia'


def ostatnie(epub, md):
    """Historia jako karta panelu: otwieranie w tym samym oknie, brak pliku, usuwanie."""
    other = os.path.join(TMP, 'drugi.md')
    opened(other).close()
    opened(md).close()
    w = opened(epub)
    w.go('O/c3.xhtml', {'id': 'mid'})
    wait(lambda: w.path == 'O/c3.xhtml', 'trzeci')
    place = top(w)
    files = lambda: [r.file for r in w.history.get_children()]
    row = lambda path: next(r for r in w.history.get_children() if r.file == path)
    pick = lambda path: w.history.emit('row-activated', row(path))
    w.b_recent.clicked()
    pause()
    assert w.doc and w.side.get_visible() and w.tabs.get_visible_child_name() == 'recent'
    assert files() == [epub, md, other] and w.history.get_selected_row().file == epub, files()
    w.escape()
    assert not w.side.get_visible() and top(w) == place

    w.toggle_toc()
    w.tabs.set_visible_child_name('recent')     # jak klik w kartę
    assert app.state['side'] == 'recent', 'karta wybrana myszą też się zapamiętuje'
    pick(md)
    wait(lambda: w.ready and w.pos, 'drugi dokument')
    pause()
    assert w.file == md and len(app.get_windows()) == 1 and len(w.toc.get_children()) == 21
    assert files()[0] == md == w.history.get_selected_row().file and w.side.get_visible()
    os.unlink(other)
    pick(other)
    assert w.file == md and 'nie istnieje' in w.toast.get_text() and w.toast_box.get_visible()
    assert w.history.get_selected_row().file == md
    w.forget(other)
    assert w.file == md and files() == [md, epub]
    pick(epub)
    wait(lambda: w.ready and w.pos, 'powrót do książki')
    assert w.file == epub and w.path == 'O/c3.xhtml' and top(w) == place, w.pos
    assert app.state['docs'][md]['pos']['path'] == md


def panel(epub, md):
    """Szerokość panelu: chwyt po obu stronach kreski, ciągnięcie prawdziwymi zdarzeniami GTK, zapis."""
    w = opened(epub)
    w.resize(1000, 700)
    w.toggle_toc()
    pause()
    assert w.split.get_position() == 250
    handle, kinds = w.split.get_handle_window(), A.Gdk.EventType
    x, _y = handle.get_position()
    assert x <= 246 and x + handle.get_width() >= 255, ('uchwyt', x, handle.get_width())

    def event(kind, at):
        e = A.Gdk.Event.new(kind)
        e.window = handle
        e.set_device(A.Gdk.Display.get_default().get_default_seat().get_pointer())
        part = e.motion if kind == kinds.MOTION_NOTIFY else e.button
        part.x, part.y = at - handle.get_position()[0], 300
        part.x_root, part.y_root = at, 300
        if kind == kinds.MOTION_NOTIFY:
            part.state = A.Gdk.ModifierType.BUTTON1_MASK
        else:
            part.button = 1
        A.Gtk.main_do_event(e)
    event(kinds.BUTTON_PRESS, 251)
    for at in range(261, 352, 10):
        event(kinds.MOTION_NOTIFY, at)
        pause(.02)
    event(kinds.BUTTON_RELEASE, 351)
    pause()
    assert abs(w.side.get_allocated_width() - 350) < 3, w.side.get_allocated_width()
    width = w.split.get_position()
    stop()
    start()
    w = opened(epub)
    pause()
    assert w.side.get_allocated_width() == width == state.load()['side_width'], 'po ponownym otwarciu'

    # Pełny ekran chowa panel, a zwykłe okno go przywraca, cokolwiek działo się po drodze.
    def full(on):
        w.toggle_full()
        wait(lambda: w.full == on, 'pełny ekran: %s' % on)
        pause()
    w.toc.grab_focus()
    full(True)
    assert not w.side.get_visible() and w.get_focus() is w.web, w.get_focus()
    w.toggle_toc()
    assert w.side.get_visible(), 'F9 na pełnym ekranie'
    w.toggle_toc()
    full(False)
    assert w.side.get_visible() and w.tabs.get_visible_child_name() == 'toc'
    assert w.side.get_allocated_width() == width, w.side.get_allocated_width()
    full(True)
    stop()
    assert state.load()['side'] == 'toc'
    start()
    w = opened(epub)
    wait(lambda: w.full, 'przywrócony pełny ekran')
    pause()
    assert not w.side.get_visible(), 'panel po starcie na pełnym ekranie'
    full(False)
    assert w.side.get_visible()


def przypisy(epub, md):
    w = opened(epub)
    note = 'document.getElementById("jkk-note")?.textContent.replace(/\\s+/g, " ").trim()'
    click = part(0) + '.getElementById("%s").click()'
    js(w, click % 'r1')
    wait(lambda: w.note, 'dymek')
    assert js(w, note) == 'Treść pierwsza', js(w, note)
    assert js(w, 'const r = document.getElementById("jkk-note").getBoundingClientRect(); '
                 'r.left >= 0 && r.top >= 0 && r.right <= innerWidth && r.bottom <= innerHeight') == 'true'
    assert w.path == 'O/c1.xhtml' and w.pos['t'], 'strona zostaje na miejscu'
    w.escape()
    wait(lambda: not w.note, 'Esc zamyka dymek')
    js(w, click % 'r2')
    wait(lambda: w.note, 'przypis z innego rozdziału')
    assert js(w, note).endswith('Treść druga') and w.path == 'O/c1.xhtml'
    js(w, part(0) + '.querySelector("h1").click()')
    wait(lambda: not w.note, 'kliknięcie obok zamyka dymek')
    js(w, click % 'r1')
    wait(lambda: w.note, 'dymek ponownie')
    js(w, 'scrollTo(0, 500)')
    wait(lambda: not w.note, 'przewinięcie zamyka dymek')


def menu(epub, md):
    w = opened(epub)

    def pick(text):
        js(w, '{ const t = %s.querySelectorAll("p")[20].firstChild; %s.getSelection().setBaseAndExtent(t, 30, t, 60) } 1' % (part(0), part(0)))
        chosen = js(w, part(0) + '.getSelection().toString()')
        w._show_context(200, 200, True)
        pause(.2)
        next(b for b in w.context.get_children() if b.get_label() == text).clicked()
        return chosen
    chosen = pick('Zakładka w tym miejscu')
    wait(lambda: marks(w), 'zakładka z zaznaczenia')
    mark = w.record['marks'][0]
    assert mark['text'] == chosen.strip() and w.pos['t'], mark
    w.marks.emit('row-activated', marks(w)[0])
    pause()
    assert abs(float(js(w, part(0) + '.querySelectorAll("p")[20].getBoundingClientRect().top + jkk.part(0).frame.getBoundingClientRect().top')) - 12) < 40
    assert w.pos['i'] == mark['i'] and w.b_mark.get_style_context().has_class('on')
    w.toggle_mark()
    assert not w.record['marks'] and not w.b_mark.get_style_context().has_class('on')
    urls, A.Gtk.show_uri_on_window = [], lambda _w, u, _t: urls.append(u)
    for name, url in (('Google', 'https://www.google.pl/search?q='), ('Wikipedii', 'https://pl.wikipedia.org/w/index.php?search='),
                      ('YouTube', 'https://www.youtube.com/results?search_query='),
                      ('Google Maps', 'https://www.google.pl/maps/search/?api=1&query=')):
        urls.clear()
        chosen = pick('Wyszukaj w ' + name)
        wait(lambda: urls, name)
        assert urls == [url + quote_plus(' '.join(chosen.split()))], urls
    # pytanie do AI: tylko z handlerem ai:, z kontekstem, bez ścieżki pliku
    def ask():
        urls.clear()
        js(w, 'jkk.ask()')
        q = parse_qs(urlsplit(wait(lambda: urls, 'pytanie do AI')[0]).query, strict_parsing=True)
        return q['prompt'][0], q['context'][0]
    handler = []
    A.Gio.AppInfo = SimpleNamespace(get_default_for_uri_scheme=lambda s: s == 'ai' and handler)
    w._show_context(10, 10, True)
    assert 'Zapytaj AI' not in [b.get_label() for b in w.context.get_children()]
    handler.append(1)
    urls.clear()
    chosen = pick('Zapytaj AI').strip()
    wait(lambda: urls, 'pytanie z menu')
    assert urls[0].startswith('ai:/new?prompt=Wyja%C5%9Bnij%20')
    prompt, context = ask()
    lines = context.split('\n')
    assert lines[:5] == ['Tytuł: Książka', 'Autor: Jan Ż & S-ka', 'Rozdział: Pierwszy', 'Zaznaczony tekst:', chosen], lines
    assert lines[5] == 'Otoczenie:' and lines[6][0] == '…' and lines[-1][-1] == '…' and TMP not in context
    full = js(w, part(0) + '.querySelectorAll("p")[20].textContent').strip()
    assert full in lines and 1900 < len(' '.join(lines[6:])) < 2100, 'cały akapit w jednym wierszu'
    w.doc.toc[3] = (1, *w.doc.toc[3][1:])
    js(w, '{ const d = %s, h = d.getElementById("mid"); d.getSelection().selectAllChildren(h) } 1' % part(2))
    js(w, part(0) + '.getSelection().removeAllRanges()')
    assert 'Rozdział: Trzeci › Środek\nZaznaczony tekst:\nŚrodek\n' in ask()[1], ask()[1]
    js(w, part(2) + '.getSelection().selectAllChildren(%s.body)' % part(2))
    context = ask()[1]
    assert '[zaznaczony tekst]' in context and 8000 < len(context) < 13000, len(context)
    js(w, part(2) + '.getSelection().removeAllRanges()')
    w.go('O/c1.xhtml', w.TOP)
    pause()
    js(w, part(0) + '.getElementById("r1").click()')
    wait(lambda: w.note, 'dymek')
    js(w, '{ const t = document.querySelector("#jkk-note p").firstChild; getSelection().setBaseAndExtent(t, 0, t, 5) } 1')
    context = ask()[1]
    assert 'Zaznaczony tekst:\nTreść\nCały przypis:\nTreść pierwsza\nOtoczenie:\n' in context and 'przypis www ?' in context, context
    w.escape()

    w._show_context(10, 10, True)
    w.toggle_toc()
    w.escape()
    assert not w.context, 'Esc zamyka najpierw menu'
    assert w.side.get_visible()


def wiersz(epub, md):
    """Podświetlenie obejmuje wiersz pod kursorem, w ramce i w Markdownie, i nie zmienia układu."""
    move = ('{ const d = %s, r = d.createRange(), t = [...d.querySelectorAll("p")].find(p => p.textContent.length > 300); r.selectNodeContents(t); const b = [...r.getClientRects()][%d];'
            'window.want = b.top + b.height / 2; d.dispatchEvent(new MouseEvent("mousemove", {clientX: b.left + 50, clientY: want, bubbles: true})) } 1')
    band = '(() => { const l = [...%s.querySelectorAll(".jkk-line")].at(-1)?.getBoundingClientRect(); return l ? Math.abs(l.top + l.height / 2 - want) < 3 && l.height < 60 : null })()'
    for path in (epub, md):
        w = opened(path)
        if path == epub:
            whole(w)
        height = js(w, 'document.documentElement.scrollHeight')
        # Prawdziwa mysz nad oknem testu mieszałaby się z udawaną.
        js(w, 'for (const k of ["mousemove", "mouseleave"]) %s.defaultView.addEventListener(k, '
              'e => e.isTrusted && e.stopImmediatePropagation(), true); 1' % part(0))
        js(w, move % (part(0), 0))
        pause(.1)
        js(w, move % (part(0), 1))
        shades = '[...%s.querySelectorAll(".jkk-line")].map(l => +l.ownerDocument.defaultView.getComputedStyle(l).opacity)' % part(0)
        wait(lambda: js(w, '(s => s.filter(o => o > 0 && o < 1).length >= 2)(%s)' % shades) == 'true', 'przenikanie wierszy', 1)
        pause()
        assert js(w, shades) == '1', 'zostaje jeden wiersz: ' + js(w, shades)
        assert js(w, band % part(0)) == 'true', path
        assert js(w, 'document.documentElement.scrollHeight') == height
        w.bigger()
        pause()
        assert js(w, band % part(0)) == 'null', 'po zmianie układu podświetlenie znika'


def kolumna(epub, md):
    """Ciągnięcie brzegu prawdziwymi zdarzeniami GTK, menu, podwójne kliknięcie, zapis."""
    for path in (epub, md):
        w = opened(path)
        w.resize(1400, 800)
        pause()
        if path == epub:
            whole(w)
        n = 0 if path == md else 1
        if n:
            w.go('O/c2.xhtml', w.TOP)
            pause()
        js(w, 'scrollBy(0, %d)' % 900)
        place = top(w)
        wide = lambda k=n: float(js(w, part(k) + '.body.getBoundingClientRect().width'))
        edge = lambda k: float(js(w, 'document.querySelectorAll(".jkk-edge")[%d].getBoundingClientRect().left + 6' % k))

        faking = []

        def event(kind, x):
            e = A.Gdk.Event.new(kind)
            e.window = w.web.get_window()
            e.set_device(A.Gdk.Display.get_default().get_default_seat().get_pointer())
            if kind == A.Gdk.EventType.MOTION_NOTIFY:
                e.motion.x, e.motion.y, e.motion.state = x, 300, A.Gdk.ModifierType.BUTTON1_MASK
            else:
                e.button.button, e.button.x, e.button.y = 1, x, 300
            faking.append(1)
            A.Gtk.main_do_event(e)
            faking.clear()
        kinds = A.Gdk.EventType
        # Prawdziwa mysz nad oknem testu mieszałaby się z udawaną.
        w.web.connect('event', lambda _w, e: not faking and e.type in (kinds.MOTION_NOTIFY, kinds.ENTER_NOTIFY, kinds.LEAVE_NOTIFY))
        first, x = wide(), edge(1)
        assert abs(edge(0) + x - w.web.get_allocated_width()) < 2, 'brzegi symetryczne'
        event(kinds.BUTTON_PRESS, x)
        for step in range(1, 11):
            event(kinds.MOTION_NOTIFY, x + step * 10)
            pause(.02)
        event(kinds.BUTTON_RELEASE, x + 100)
        wait(lambda: app.column > 1.1, 'nowa szerokość')
        assert top(w) == place, (place, w.pos)
        assert abs(wide() - first - 200) < 8 and abs(edge(1) - x - 100) < 5, (first, wide(), x, edge(1))
        if n:
            assert abs(wide(0) - wide()) < 2, 'reszta książki po puszczeniu'
        w.wider()
        assert top(w) == place and wide() > first + 230
        js(w, 'document.querySelector(".jkk-edge").dispatchEvent(new MouseEvent("dblclick"))')
        wait(lambda: app.column == 1, 'podwójne kliknięcie')
        assert top(w) == place and abs(wide() - first) < 2
    w.narrower()
    stop()
    start()
    assert state.load()['column'] == .9
    app.column = .9
    w = opened(md)
    assert wide() < first - 40, 'po ponownym otwarciu'


def adres(epub, md):
    """Dokument spod URL: pobranie, historia, odnośniki względne, błędy."""
    files = {'/a/ż ó.md': ('text/plain', '# Zdalny\n\n[obok](dalej.md#cel) [plik](../LICENSE) www.example.com\n'.encode()),
             '/a/dalej.md': ('text/markdown', ('# Dalej\n\n' + 'Tekst. ' * 3000 + '\n\n## Cel\n\n' + 'Tekst. ' * 3000).encode()),
             '/ksiazka?x=1': ('application/octet-stream', open(epub, 'rb').read()), '/www.md': ('text/html', b'<!DOCTYPE html><p>x')}

    class Server(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            asked.append(self.path)
            kind, data = files.get(unquote(self.path), (None, b''))
            self.send_response(200 if kind else 404)
            self.send_header('Content-Type', kind or 'text/plain')
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *_a):
            pass
    asked, server = [], http.server.ThreadingHTTPServer(('127.0.0.1', 0), Server)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = 'http://127.0.0.1:%d' % server.server_port

    app.do_open([A.Gio.File.new_for_commandline_arg(base + '/a/ż ó.md')], 1, '')
    w = app.get_windows()[0]
    assert 'Pobieranie' in w.l_error.get_text()
    wait(lambda: w.ready and w.pos, 'dokument z adresu')
    assert w.l_title.get_text() == 'Zdalny' and w.file.endswith('/ż ó.md') and w.file.startswith(TMP)
    urls, A.Gtk.show_uri_on_window = [], lambda _w, u, _t: urls.append(u)
    for n in (1, 2):
        js(w, 'document.querySelectorAll("a")[%d].click()' % n)
    wait(lambda: len(urls) == 2, 'odnośniki poza czytnik')
    assert urls == [base + '/LICENSE', 'http://www.example.com/'], urls
    js(w, 'document.querySelector("a").click()')
    wait(lambda: any(x.doc and x.pos and x.doc.title == 'Dalej' for x in app.get_windows()), 'odnośnik względny')
    other = next(x for x in app.get_windows() if x is not w)
    assert top(other) == 'Cel', (other.pos, js(other, '[document.getElementById("cel")?.getBoundingClientRect().top, scrollY, innerHeight, document.documentElement.scrollHeight].join()'))
    assert app.open_url(base + '/a/dalej.md') is other and len(asked) == 2, 'otwarty adres nie pobiera się ponownie'
    other.close()

    for url, text in ((base + '/brak.md', '404'), (base + '/www.md', 'strona WWW'), ('http://127.0.0.1:1/x.md', 'Nie udało się pobrać')):
        e = app.open_url(url)
        wait(lambda: text in e.l_error.get_text(), url)
        assert not e.doc and not e.loading
    e.choose_url()
    e.address.set_text(base + '/ksiazka?x=1')
    e.dialog.response(A.Gtk.ResponseType.OK)
    wait(lambda: e.ready and e.pos, 'EPUB bez rozszerzenia w adresie')
    assert e.doc.kind == 'epub'
    e.go('O/c2.xhtml', e.TOP)
    wait(lambda: e.path == 'O/c2.xhtml', 'drugi')
    copy = e.file
    stop()
    start()
    os.unlink(copy)
    w = A.Window(app)
    w.show_start()
    row = next(r for r in w.recent.get_children() if r.file == copy)
    w.recent.emit('row-activated', row)
    wait(lambda: w.ready and w.pos, 'ponowne pobranie z historii')
    assert w.path == 'O/c2.xhtml' and w.record['url'] == base + '/ksiazka?x=1'
    w.show_start()
    w.forget(copy)
    assert not os.path.exists(copy), 'usunięcie z historii kasuje kopię'
    server.shutdown()


def akordeon(epub, md):
    """Zakładki wszystkich dokumentów, pogrupowane po tytułach."""
    heads = lambda w: [(r.file, r.get_child().get_children()[1].get_text()) for r in w.marks.get_children() if not r.mark]
    pick = lambda w, row: w.marks.emit('row-activated', row)
    m = opened(md)
    m.go(md, {'id': 'część-7'})
    pause()
    m.toggle_mark()
    m.go(md, m.TOP)
    pause()
    w = opened(epub)
    w.toggle_marks()
    w.toggle_mark()
    assert heads(w) == [(epub, 'Książka'), (md, 'Nagłówek')] and [r.file for r in marks(w)] == [epub]
    assert heads(m) == [(md, 'Nagłówek'), (epub, 'Książka')] and [r.file for r in marks(m)] == [md], 'drugie okno też się odświeża'
    pick(w, w.marks.get_row_at_index(0))
    assert not marks(w) and len(heads(w)) == 2, 'zwinięte'
    pick(w, w.marks.get_row_at_index(1))
    assert [r.mark['text'] for r in marks(w)] == ['Część 7'] and [r.file for r in marks(w)] == [md], 'rozwinięty tylko drugi'
    pick(w, marks(w)[0])
    assert top(m) == 'Część 7' and w.file == epub, 'zakładka w otwartym już oknie'
    m.go(md, m.TOP)
    pause()
    m.close()
    pause()
    pick(w, marks(w)[0])
    m = wait(lambda: next((x for x in app.get_windows() if x.file == md and x.ready and x.pos), None), 'otwarcie z zakładki')
    assert top(m) == 'Część 7', m.pos
    m.go_back()
    assert top(m) == 'Nagłówek', 'poprzednie miejsce czytania'
    marks(w)[0].get_child().get_children()[1].clicked()
    assert heads(w) == [(epub, 'Książka')] == heads(m) and not m.record['marks'], 'usunięcie z innego okna'


def wysylka(epub, md):
    """Boox na udawanym serwerze: logowanie kodem, wysłanie pliku, wygasła sesja, błędy; pęk kluczy podmieniony."""
    from reader import boox
    calls, tokens, broken, devices, gate = [], {}, [], [], threading.Event()
    gate.set()

    class Server(http.server.BaseHTTPRequestHandler):
        def answer(self):
            body = self.rfile.read(int(self.headers.get('Content-Length') or 0))
            name, auth = re.sub('^/api/(1|v2)/', '', self.path), self.headers.get('Authorization')
            if self.path.startswith('/api/') and (name in ('users/signin', 'users/checkRegistrationStatus')) != self.path.startswith('/api/v2/'):
                name = 'zła wersja API: ' + self.path   # prawdziwy serwer odpowiada wtedy 404
            calls.append((self.command, name, auth, body))
            gate.wait(10)
            data, status = {}, 200
            if self.command == 'PUT' or name == 'push/saveAndPush' and broken:
                status = 500 if name in broken or self.path.startswith('/magazyn') and 'plik' in broken else 200
            elif name.endswith('/_bulk_docs'):
                data, status = [{}], 201 if self.headers['Cookie'] == 'SyncGatewaySession=sesja' else 401
            elif name == 'users/signin' and json.loads(body)['code'] != '123456':
                data, status = {'result_code': 102001, 'message': ''}, 500
            elif name == 'users/checkRegistrationStatus':
                data = {'data': {'isRegistered': json.loads(body)['account'] == '600100200'}}
            elif name in ('users/signupByPhoneOrEmail', 'users/signin'):
                data = {'data': {'token': 'żeton'}} if json.loads(body)['code'] == '123456' else {'result_code': 9, 'message': 'zły kod'}
            elif name != 'users/sendMobileCode' and auth != 'Bearer dobry':
                status = 401
            else:
                data = {'data': {'users/me': {'uid': 'u1'}, 'users/syncToken': {'session_id': 'sesja'}, 'users/getDevice': devices, 'config/buckets': {'onyx-cloud': {'bucket': 'b', 'aliEndpoint': 'x'}},
                                 'config/stss': {'AccessKeyId': 'i', 'AccessKeySecret': 's', 'SecurityToken': 't'}}.get(name)}
            self.send_response(status)
            self.end_headers()
            self.wfile.write(json.dumps(data if isinstance(data, list) else {'result_code': 0, **data}).encode())
        do_GET = do_POST = do_PUT = answer

        def log_message(self, *_a):
            pass
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Server)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = 'http://127.0.0.1:%d' % server.server_port
    boox.SERVERS = ((base, 'Test'),)
    boox.upload_url = lambda _b, _e: base + '/magazyn'
    boox.load_token, boox.save_token = tokens.get, lambda s, _t: tokens.update({s: 'dobry'})

    w = opened(epub)
    w.send_boox()
    email, code, info = w.boox_fields
    ok = lambda: w.dialog.response(A.Gtk.ResponseType.OK)
    ok()
    assert not calls, 'bez adresu nic nie wychodzi'
    email.set_text('ktoś@example.invalid')
    ok()
    wait(code.get_visible, 'pole na kod')
    code.set_text('000000')
    gate.clear()
    ok()
    button = w.dialog.get_widget_for_response(A.Gtk.ResponseType.OK)
    assert info.get_text() == 'Logowanie…' and not button.get_sensitive() and not code.is_sensitive(), 'praca w toku'
    gate.set()
    wait(lambda: 'zły kod' in info.get_text(), 'zły kod')
    copied = w.boox_copy.details     # bez klikania, żeby test nie nadpisywał schowka użytkownika
    assert w.boox_copy.get_visible() and 'zły kod' in copied and 'ktoś@' not in copied, copied
    assert button.get_sensitive() and code.is_sensitive() and info.get_style_context().has_class('error')
    code.set_text('123456')
    ok()
    wait(lambda: w.dialog and 'nie jest przypisany żaden czytnik' in w.boox_fields[2].get_text(), 'konto bez czytnika')
    assert not any(c[0] == 'PUT' for c in calls), 'bez czytnika książka nie wychodzi z komputera'
    w.dialog.response(A.Gtk.ResponseType.CANCEL)
    devices.append({'model': 'Boox'})
    w.send_boox()
    wait(lambda: 'Wysłano' in w.toast.get_text(), 'wysłane po zalogowaniu')
    put = next(c for c in calls if c[0] == 'PUT')
    with open(epub, 'rb') as f:
        assert put[3] == f.read() and put[2].startswith('OSS i:') and put[1].startswith('/magazyn/u1/push/') and put[1].endswith('.epub')
    last = json.loads(calls[-1][3])['data']
    assert calls[-1][1] == 'push/saveAndPush' and last['name'] == 'książka.epub' and put[1].endswith(last['resourceKey']), last
    doc = json.loads(next(c for c in calls if c[1].endswith('_bulk_docs'))[3])['docs'][0]
    link = json.loads(doc['content'])['storage']['epub']['oss']['url']
    assert json.loads(calls[-1][3])['cbMsg'] == {'id': doc['_id'], 'rev': doc['_rev']} and last['resourceKey'] in link and 'Signature=' in link
    app.flush()
    with open(state.PATH) as f:
        assert 'dobry' not in f.read() and state.load()['boox'] == {'server': base, 'email': 'ktoś@example.invalid'}, 'token poza plikiem stanu'

    broken.append('plik')
    w.send_boox()
    wait(lambda: '500' in w.toast.get_text(), 'błąd wysyłki')
    assert not app.sending
    broken[:] = ['push/saveAndPush']
    w.send_boox()
    wait(lambda: 'saveAndPush' in w.toast.get_text(), 'błąd zgłoszenia')
    gone = json.loads(calls[-1][3])['docs'][0]
    assert gone['_deleted'] and gone['_id'] == json.loads(calls[-2][3])['cbMsg']['id'], 'nieudana wysyłka nie zostawia wpisu'
    broken.clear()
    tokens[base] = 'stary'
    w.send_boox()
    wait(lambda: w.dialog, 'ponowne logowanie')
    assert 'wygasła' in w.boox_fields[2].get_text() and w.boox_fields[0].get_text() == 'ktoś@example.invalid'
    email, code, info = w.boox_fields
    email.set_text('600 100 200')
    ok()
    wait(code.get_visible, 'pole na kod z SMS-a')
    assert json.loads(calls[-1][3]) == {'mobi': '600100200', 'area_code': '+48'}
    code.set_text('123456')
    ok()
    wait(lambda: 'Wysłano' in w.toast.get_text(), 'wysłane po zalogowaniu telefonem')
    assert not w.busy.get_visible(), 'koniec kręciołka'
    assert next(json.loads(c[3]) for c in calls if c[1] == 'users/signin') == {'account': '600100200', 'areaCode': '+48', 'code': '123456'}
    for phone, versions in (('600100200', ['signin', 'checkRegistrationStatus', 'signupByPhoneOrEmail']), ('600100201', ['signin', 'checkRegistrationStatus'])):
        calls.clear()
        try:
            boox.login(base, phone, '000000')
        except boox.Error as e:
            assert ('nie ma konta' in str(e)) == (phone == '600100201'), e
            assert '/api/' in e.details() and phone not in e.details() and '000000' not in e.details(), e.details()
        assert [c[1].rpartition('/')[2] for c in calls] == versions, 'nieznany numer nie zakłada konta'
    m = opened(md)
    m.send_boox()
    wait(lambda: 'Wysłano' in m.toast.get_text(), 'markdown')
    assert json.loads(calls[-1][3])['data']['name'] == 'plik ż.txt'
    server.shutdown()


def czcionka(epub, md):
    w = opened(epub)
    whole(w)
    w.go('O/c2.xhtml', w.TOP)
    wait(lambda: w.path == 'O/c2.xhtml', 'drugi')
    js(w, 'scrollBy(0, %s.querySelectorAll("p")[30].getBoundingClientRect().top + jkk.part(1).frame.getBoundingClientRect().top + 20)' % part(1))
    place = top(w)
    font = 'getComputedStyle(%s.querySelector("p")).fontFamily' % part(1)
    before = js(w, font)
    w.popover.popup()
    w._fill_menu('fonts')
    pause()
    rows = w.popover.get_child().get_children()[-1].get_child().get_child()
    names = [r.font for r in rows.get_children()]
    assert names[0] == '' and len(names) > 1 and rows.get_selected_row().font == '', names

    def point(row):
        e = A.Gdk.Event.new(A.Gdk.EventType.MOTION_NOTIFY if row else A.Gdk.EventType.LEAVE_NOTIFY)
        e.window = rows.get_window()
        e.set_device(A.Gdk.Display.get_default().get_default_seat().get_pointer())
        if row:
            e.motion.x, e.motion.y = 20, rows.get_row_at_index(row).get_allocation().y + 8
        A.Gtk.main_do_event(e)
        pause()
        return js(w, font)
    assert names[2] in point(2) and app.font == '' and top(w) == place, 'podgląd pod kursorem'
    assert point(None) == before and top(w) == place, 'zjechanie z listy cofa podgląd'
    assert names[2] in point(2)
    w.popover.popdown()
    wait(lambda: not w.popover.get_visible(), 'zamknięte menu')
    pause()
    assert js(w, font) == before, 'zamknięcie menu cofa podgląd'
    w.popover.popup()
    w._fill_menu('fonts')
    pause()
    rows = w.popover.get_child().get_children()[-1].get_child().get_child()
    point(1)
    rows.emit('row-activated', rows.get_row_at_index(1))
    assert top(w) == place and names[1] in js(w, font), (w.pos, js(w, font))
    w.bigger()
    assert top(w) == place and app.size == A.SIZE + 1
    assert w.popover.get_child().get_children()[1].get_children()[1].get_label() == '19 px'

    def wheel(direction, ctrl=True, dy=0):
        e = A.Gdk.Event.new(A.Gdk.EventType.SCROLL)
        e.window = w.web.get_window()
        e.set_device(A.Gdk.Display.get_default().get_default_seat().get_pointer())
        e.scroll.x, e.scroll.y, e.scroll.direction, e.scroll.delta_y = 200, 300, direction, dy
        e.scroll.state = A.Gdk.ModifierType.CONTROL_MASK if ctrl else 0
        w.web.event(e)
    way = A.Gdk.ScrollDirection
    wheel(way.UP), wheel(way.UP), wheel(way.DOWN)
    assert app.size == 20 and top(w) == place, 'Ctrl i kółko'
    wheel(way.SMOOTH, dy=.5)
    assert app.size == 20
    wheel(way.SMOOTH, dy=.5)
    assert app.size == 19 and top(w) == place, 'płynne przewijanie'
    y = js(w, 'scrollY')
    wheel(way.DOWN, ctrl=False)
    wait(lambda: js(w, 'scrollY') != y, 'samo kółko przewija')
    assert app.size == 19
    stop()
    start()
    assert state.load()['font'] == names[1] and round(state.load()['zoom'] * A.SIZE) == 19
    app.set_font('')
    w = opened(epub)
    whole(w)
    assert js(w, font) == before


def okno(epub, md):
    w = opened(md)
    size = w.get_size()
    for mode in ('full', 'max'):
        on = lambda x: x.full if mode == 'full' else x.is_maximized()
        w = app.get_windows()[0]
        getattr(w, 'fullscreen' if mode == 'full' else 'maximize')()
        wait(lambda: on(w), mode)
        pause()
        stop()
        assert state.load()['window'] == mode, state.load().get('window')
        start()
        w = opened(md)
        wait(lambda: on(w), 'przywrócone: ' + mode)
        w.unfullscreen() if mode == 'full' else w.unmaximize()
        wait(lambda: not on(w), 'zwykłe okno po ' + mode)
        pause()
        assert w.get_size() == size, (w.get_size(), size)
    stop()
    assert state.load()['window'] == ''


def jezyk(epub, md):
    """Zmiana języka: nowe okna w tym samym miejscu, żadnych polskich tekstów, zapis."""
    def shown(widget):
        out = [widget.get_tooltip_text(), widget.get_accessible().get_name()]
        for get in ('get_label', 'get_text', 'get_placeholder_text', 'get_title'):
            if hasattr(widget, get) and not isinstance(widget, A.Gtk.ComboBox):
                out.append(getattr(widget, get)())
        if isinstance(widget, A.Gtk.Container):
            widget.forall(lambda c: out.extend(shown(c)))
        return [t for t in out if t]

    polish = {k for k, v in texts.EN.items() if k != v}
    clean = lambda widget: not polish & set(shown(widget)) and not [t for t in shown(widget) if re.search('[ąćęłńóśźżŚ]|Kolumna', re.sub(r'[Kk]siążka|Tytuł \d|Środek', '', t))]
    w, m = opened(epub), opened(md)
    w.toggle_mark()
    w.go('O/c3.xhtml', {'id': 'mid'})
    wait(lambda: w.path == 'O/c3.xhtml', 'trzeci')
    place = top(w)
    w.present()
    w.popover.popup()
    pause()
    assert not clean(w) and not clean(w.popover), 'test widzi polskie teksty'
    next(b for b in w.popover.get_child().get_children()[1].get_children() if b.get_label() == 'English').clicked()
    wait(lambda: not {w, m} & set(app.get_windows()), 'nowe okna')
    e, m = (next(x for x in app.get_windows() if x.file == f) for f in (epub, md))
    wait(lambda: e.ready and e.pos and m.ready and m.pos, 'dokumenty w nowych oknach')
    assert len(app.get_windows()) == 2 and e.path == 'O/c3.xhtml' and top(e) == place and len(e.back) == 1, (e.pos, place)
    m.set_title('x'), m.l_title.set_text('x'), clear_rows(m)     # tytuły dokumentów zostają w oryginale
    assert clean(e) and clean(m), (polish & set(shown(e) + shown(m)), shown(e), shown(m))
    e.popover.popup()
    pause()
    assert clean(e.popover), shown(e.popover)
    e.popover.popdown()
    e.show_keys()
    assert clean(e.keys_window), shown(e.keys_window)
    e.keys_window.destroy()
    A.Gio.AppInfo = SimpleNamespace(get_default_for_uri_scheme=lambda _s: True)
    e._show_context(10, 10, True, 'https://example.invalid/')
    assert clean(e.context) and 'Ask AI' in shown(e.context), shown(e.context)
    urls, A.Gtk.show_uri_on_window = [], lambda _w, u, _t: urls.append(u)
    js(e, '{ const d = %s; d.getSelection().selectAllChildren(d.getElementById("mid")) } 1' % part(2))
    next(b for b in e.context.get_children() if b.get_label() == 'Search Wikipedia').clicked()
    wait(lambda: urls, 'wyszukiwanie')
    assert urls.pop().startswith('https://en.wikipedia.org/')
    js(e, 'jkk.ask()')
    query = parse_qs(urlsplit(wait(lambda: urls, 'pytanie')[0]).query)
    assert query['prompt'] == ['Explain the selected text.'] and query['context'][0].startswith('Title: Książka\nAuthor: '), query
    e._boox_login()
    assert clean(e.dialog), shown(e.dialog)
    e.dialog.response(A.Gtk.ResponseType.CANCEL)
    e.choose_url()
    assert clean(e.dialog), shown(e.dialog)
    e.dialog.response(A.Gtk.ResponseType.CANCEL)
    stop()
    assert state.load()['lang'] == 'en'
    texts.use('pl')
    code = 'import sys; from reader import app, texts; r = app.Reader(app.Gio.ApplicationFlags.NON_UNIQUE); r.register(None); print(texts.lang)'
    assert subprocess.check_output([sys.executable, '-c', code], cwd=os.path.dirname(os.path.abspath(__file__)), text=True).strip() == 'en', 'po restarcie'
    texts.use('en')
    s = A.Window(app)
    s.show_start()
    assert s.get_title() == 'Reader'
    clear_rows(s)
    assert clean(s), shown(s)
    app.set_language('')
    s = wait(lambda: next((x for x in app.get_windows() if x is not s), None), 'okno startowe po zmianie')
    assert s.get_title() == 'Czytnik' and texts.lang == 'pl', 'systemowy'


def clear_rows(w):
    for rows in (w.toc, w.recent, w.history):
        A.clear(rows)


PARTS = {f.__name__: f for f in (jezyk, ostatnie, panel, wysylka, akordeon, adres, kolumna, wiersz, czcionka, okno, markdown, nawigacja, menu, przypisy, wyszukiwanie, pozycja, historia)}

if __name__ == '__main__':
    try:
        if len(sys.argv) == 2:
            epub, md, before, hits = setup()
            PARTS[sys.argv[1]](epub, md)
            finish(epub, md, before, hits)
            print('ok', sys.argv[1])
        else:
            runs = [subprocess.Popen([sys.executable, __file__, p]) for p in sys.argv[1:] or PARTS]
            sys.exit(any([r.wait() for r in runs]))
    finally:
        shutil.rmtree(TMP)
