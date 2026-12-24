#!/usr/bin/python3
"""Dokumenty i stan, bez okien: ./test.py"""
import ast
import glob
import io
import os
import re
import tempfile
import zipfile

os.environ.update(LC_ALL='pl_PL.UTF-8', LANGUAGE='pl')     # testy czytają polskie komunikaty
from reader import state, texts  # noqa: E402
from reader.epub import Epub  # noqa: E402
from reader.md import Markdown, from_url, render, to_url  # noqa: E402

CONTAINER = '<container><rootfiles><rootfile full-path="O/c.opf"/></rootfiles></container>'
NCX = ('<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/"><navMap><navPoint><navLabel><text>Jeden</text></navLabel>'
       '<content src="a%20b.xhtml"/><navPoint><navLabel><text>Pod</text></navLabel><content src="a%20b.xhtml#x"/>'
       '</navPoint></navPoint></navMap></ncx>')
NAV = ('<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops"><nav epub:type="toc">'
       '<ol><li><a href="a%20b.xhtml">Nav&nbsp;1</a><ol><li><a href="two.xhtml#y">Nav 2</a></li></ol></li></ol></nav></html>')


def book(nav='', ncx='', extra=(), chapter='<html xmlns="http://www.w3.org/1999/xhtml"><head><title/></head><body><p>Ala&nbsp;ma</p></body></html>'):
    opf = ('<package xmlns:dc="http://purl.org/dc/elements/1.1/"><metadata><dc:title>Tytuł</dc:title></metadata><manifest>'
           '<item id="1" href="a%20b.xhtml" media-type="application/xhtml+xml"/><item id="2" href="two.xhtml" media-type="application/xhtml+xml"/>'
           '<item id="n" href="nav.xhtml" properties="nav" media-type="application/xhtml+xml"/><item id="t" href="t.ncx" media-type="application/x-dtbncx+xml"/>'
           '</manifest><spine toc="t"><itemref idref="2"/><itemref idref="1"/></spine></package>')
    if not nav:
        opf = opf.replace('properties="nav" ', '')
    b = io.BytesIO()
    with zipfile.ZipFile(b, 'w') as z:
        for name, data in {'META-INF/container.xml': CONTAINER, 'O/c.opf': opf, 'O/a b.xhtml': chapter,
                           'O/two.xhtml': chapter, 'O/nav.xhtml': nav, 'O/t.ncx': ncx, **dict(extra)}.items():
            z.writestr(name, data)
    b.seek(0)
    return b


def fails(fn, text):
    try:
        fn()
    except ValueError as e:
        assert text in str(e), e
    else:
        raise AssertionError('oczekiwano błędu: ' + text)


def test_markdown():
    html, heads = render('---\ntitle: x\n---\n# Zażółć `gęślą` & co\n\n# Zażółć gęślą co\n\n## Pod\n')
    assert heads == [(1, 'Zażółć gęślą & co', 'zażółć-gęślą--co'), (1, 'Zażółć gęślą co', 'zażółć-gęślą-co'), (2, 'Pod', 'pod')], heads
    assert 'title: x' not in html and '<code>gęślą</code> &amp; co</h1>' in html
    assert [h[2] for h in render('# A\n# A\n')[1]] == ['a', 'a-1']
    for sep in ('|-|:-:|', '|---|:---:|'):
        html = render('|a|b|\n%s\n|1|2|\n' % sep)[0]
        assert '<th>a</th>' in html and '<td style="text-align:center">2</td>' in html, html
    assert '|-|-|' in render('```\n|a|b|\n|-|-|\n```\n')[0]
    html = render('- [x] tak\n- [ ] nie\n')[0]
    assert html.count('type="checkbox"') == 2 and html.count(' checked>') == 1
    html = render('![a *b* <i>](../i%20x.png "t\\"") [l](x.md?a=1&b=2) ~~d~~ `<c>` &copy; https://a.pl\n\n3. trzy\n')[0]
    assert '<img src="../i%20x.png" title="t&quot;" alt="a b ">' in html, html
    assert '<a href="x.md?a=1&amp;b=2" title="">l</a> <del>d</del> <code>&lt;c&gt;</code> &copy; <a href="https://a.pl"' in html, html
    assert '<ol start="3">' in html
    assert '<pre><code>x &lt; y\n</code></pre>' in render('```py\nx < y\n```\n')[0]
    assert render('') == ('', [])


def test_markdown_file():
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, 'plik.md')
        with open(p, 'w') as f:
            f.write('## Tylko drugi\n')
        doc = Markdown(p)
        assert doc.title == 'plik' and doc.toc == [(0, 'Tylko drugi', p, 'tylko-drugi')]
        try:
            doc.read('/etc/passwd')
        except KeyError:
            pass
        else:
            raise AssertionError('spoza obrazów nic nie może być serwowane')
    assert from_url(to_url('d1', '/a b/ż#.md', 'x y')) == ('d1', 'a b/ż#.md', 'x y')


def test_epub():
    doc = Epub(book(ncx=NCX))
    assert doc.title == 'Tytuł' and doc.chapters == ['O/two.xhtml', 'O/a b.xhtml']
    assert doc.toc == [(0, 'Jeden', 'O/a b.xhtml', ''), (1, 'Pod', 'O/a b.xhtml', 'x')], doc.toc
    assert Epub(book(nav=NAV, ncx=NCX)).toc == [(0, 'Nav 1', 'O/a b.xhtml', ''), (1, 'Nav 2', 'O/two.xhtml', 'y')]
    guide = '<html><body><h2>Spis</h2><ul><li>Część 1<ul><li><a href="two.xhtml#q">Raz</a></li></ul></li></ul></body></html>'
    opf = zipfile.ZipFile(book()).read('O/c.opf').decode()
    opf = opf.replace('</package>', '<guide><reference type="toc" href="g.xhtml#z"/></guide></package>')
    assert Epub(book(extra={'O/c.opf': opf, 'O/g.xhtml': guide}.items())).toc == [
        (0, 'Część 1', 'O/two.xhtml', 'q'), (1, 'Raz', 'O/two.xhtml', 'q')]
    assert [t[1] for t in Epub(book()).toc] == ['Rozdział 1', 'Rozdział 2']
    mime, data = doc.read('O/two.xhtml')
    assert mime == 'application/xhtml+xml' and b'Ala&#160;ma' in data
    assert doc.text(0) == 'Ala ma', doc.text(0)
    assert Epub(book(chapter='<p>a<br>b')).read('O/two.xhtml')[0] == 'text/html'


def test_epub_errors():
    enc = '<encryption><EncryptedData><EncryptionMethod Algorithm="%s"/></EncryptedData></encryption>'
    fails(lambda: Epub(book(extra={'META-INF/encryption.xml': enc % 'http://www.w3.org/2001/04/xmlenc#aes128-cbc'}.items())), 'DRM')
    Epub(book(extra={'META-INF/encryption.xml': enc % 'http://www.idpf.org/2008/embedding'}.items()))
    fails(lambda: Epub(io.BytesIO(b'to nie zip')), 'uszkodzony')
    empty = io.BytesIO()
    zipfile.ZipFile(empty, 'w').close()
    fails(lambda: Epub(empty), 'uszkodzony')
    fails(lambda: Epub(book(extra={'O/c.opf': '<package'}.items())), 'uszkodzony')


def test_state():
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, 'x', 'state.json')
        assert state.load(p) == {'docs': {}}
        data = {'docs': {'/ż': {'title': 'ż', 'opened': 1, 'marks': []}}}
        state.save(data, p)
        assert state.load(p) == data and os.listdir(os.path.dirname(p)) == ['state.json']
        for bad in ('{"docs": {', '[]', '{"docs": {"/a": 1}}'):
            with open(p, 'w') as f:
                f.write(bad)
            assert state.load(p) == {'docs': {}} and not os.path.exists(p)
            backup, = os.listdir(os.path.dirname(p))
            with open(os.path.join(os.path.dirname(p), backup)) as f:
                assert f.read() == bad
            os.unlink(os.path.join(os.path.dirname(p), backup))


def test_boox_sign():
    """Przykład z dokumentacji Aliyun OSS (podpis w wersji 1)."""
    from reader import boox
    assert boox.sign('OtxrzxIsfpFjA7SwPzILwy8Bw21TLhquhboDYROV', 'PUT', 'ODBGOERFMDMzQTczRUY3NUE3NzA5QzdFNUYzMDQxNEM=', 'text/html',
                     'Thu, 17 Nov 2005 18:49:58 GMT', {'X-OSS-Meta-Author': 'foo@bar.com', 'X-OSS-Magic': 'abracadabra'},
                     '/oss-example/nelson') == '26NBxoKdsyly4EDv6inkoDft/yA='


def test_boox_account():
    from reader import boox
    for text, want in (('ż@x.pl', {'mobi': 'ż@x.pl'}), ('600 100 200', {'mobi': '600100200', 'area_code': '+48'}),
                       ('+48600100200', {'mobi': '600100200', 'area_code': '+48'}), ('0048 600-100-200', {'mobi': '600100200', 'area_code': '+48'}),
                       ('+49 1512345678', {'mobi': '1512345678', 'area_code': '+49'})):
        assert boox.account(text) == want, text
    for bad in ('+491512345678', 'jan', ''):
        try:
            boox.account(bad)
        except boox.Error:
            continue
        raise AssertionError(bad)



def test_language():
    env = {k: os.environ[k] for k in ('LC_ALL', 'LANGUAGE')}
    try:
        for locale, languages, want in (('pl_PL.UTF-8', '', 'pl'), ('en_US.UTF-8', '', 'en'), ('de_DE.UTF-8', '', 'en'), ('C', '', 'en'),
                                        ('en_US.UTF-8', 'pl', 'pl'), ('de_DE.UTF-8', 'de:pl:en', 'pl'), ('pl_PL.UTF-8', 'en_US', 'en')):
            os.environ.update(LC_ALL=locale, LANGUAGE=languages)
            texts.use(None)
            assert texts.lang == want, (locale, languages, texts.lang)
        texts.use('pl')
        assert texts.tr('Kopiuj') == 'Kopiuj'
        texts.use('en')
        assert texts.tr('Kopiuj') == 'Copy' and texts.tr('nieznany') == 'nieznany'
    finally:
        os.environ.update(env)
        texts.use(None)


def test_translations():
    """Każdy tekst z kodu ma tłumaczenie z tymi samymi wstawkami, a słownik nie ma zbędnych."""
    polish = re.compile('[ąćęłńóśźżĄĆĘŁŃÓŚŹŻ„]')
    allowed = {'ąęłżŚ'}     # próbka znaków dla listy czcionek
    used = set()
    for path in glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'reader', '*.py')):
        if path.endswith('texts.py'):
            continue
        with open(path, encoding='utf-8') as f:
            tree = ast.parse(f.read())
        docs = {id(n.body[0].value) for n in ast.walk(tree) if isinstance(n, (ast.Module, ast.ClassDef, ast.FunctionDef))
                and n.body and isinstance(n.body[0], ast.Expr)}
        for n in ast.walk(tree):
            if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in docs:
                used.add(n.value)
                assert n.value in texts.EN or n.value in allowed or not polish.search(n.value), (path, n.lineno, n.value)
            if isinstance(n, ast.Call) and getattr(n.func, 'id', '') == 'tr' and isinstance(n.args[0], ast.Constant):
                assert n.args[0].value in texts.EN, (path, n.lineno, n.args[0].value)
    from reader import app, boox
    tables = ([t['name'] for t in app.THEMES.values()] + [k[1] for k in app.Window.KEYS] + [t for name, _i, url in app.LOOKUP for t in (name, url)]
              + [name for _u, name in boox.SERVERS] + list(boox.REASONS.values()))
    assert set(tables) <= set(texts.EN), set(tables) - set(texts.EN)
    assert set(texts.EN) <= used, set(texts.EN) - used
    for pl, en in texts.EN.items():
        assert re.findall('%.', pl) == re.findall('%.', en) and not polish.search(en.replace('„', '')), (pl, en)
        assert (pl[-1:] in ' …') == (en[-1:] in ' …'), (pl, en)


if __name__ == '__main__':
    for name, fn in list(globals().items()):
        if name.startswith('test_'):
            fn()
            print('ok', name)
