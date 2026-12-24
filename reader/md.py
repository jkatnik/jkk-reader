"""Markdown -> HTML przez systemową libmd4c (parser SAX, ctypes)."""
import ctypes as C
import os
import re
from html import escape, unescape
from urllib.parse import quote, unquote

from .texts import tr

IMAGES = {'.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.gif': 'image/gif',
          '.webp': 'image/webp', '.svg': 'image/svg+xml', '.avif': 'image/avif', '.bmp': 'image/bmp'}

# Układ struktur i stałe według md4c.h 0.4.8.
BLOCK = C.CFUNCTYPE(C.c_int, C.c_int, C.c_void_p, C.c_void_p)
TEXT = C.CFUNCTYPE(C.c_int, C.c_int, C.POINTER(C.c_char), C.c_uint, C.c_void_p)


class Parser(C.Structure):
    _fields_ = [('abi', C.c_uint), ('flags', C.c_uint), ('enter_block', BLOCK), ('leave_block', BLOCK),
                ('enter_span', BLOCK), ('leave_span', BLOCK), ('text', TEXT),
                ('debug', C.c_void_p), ('syntax', C.c_void_p)]


class Attr(C.Structure):
    _fields_ = [('text', C.c_void_p), ('size', C.c_uint), ('types', C.c_void_p), ('offsets', C.c_void_p)]

    def __str__(self):
        return escape(unescape(C.string_at(self.text, self.size).decode()) if self.size else '')


class Li(C.Structure):
    _fields_ = [('is_task', C.c_int), ('mark', C.c_char)]


class Two(C.Structure):  # kod: info, lang; odnośnik: href, title; obraz: src, title
    _fields_ = [('a', Attr), ('b', Attr)]


FLAGS = 0x0004 | 0x0008 | 0x0400 | 0x0100 | 0x0200 | 0x0800  # autolinki (także www.), tabele, przekreślenia, zadania
QUOTE, UL, OL, LI, HR, H, CODE, HTML, P, TABLE, THEAD, TBODY, TR, TH, TD = range(1, 16)
TAGS = {QUOTE: 'blockquote', UL: 'ul', P: 'p', TABLE: 'table', THEAD: 'thead', TBODY: 'tbody', TR: 'tr'}
SPANS = {0: 'em', 1: 'strong', 4: 'code', 5: 'del', 9: 'u'}
A, IMG = 2, 3
ALIGN = ('', ' style="text-align:left"', ' style="text-align:center"', ' style="text-align:right"')


def uint(p):
    return C.cast(p, C.POINTER(C.c_uint))[0]


def fix_tables(src):
    """md4c 0.4.8 wymaga trzech kresek w separatorze tabeli, GFM jednej."""
    out, fence = [], None
    for line in src.split('\n'):
        m = re.match(r' {0,3}(`{3,}|~{3,})', line)
        if m and (fence is None or (line.strip().startswith(fence) and not line.strip().strip(fence[0]))):
            fence = m[1] if fence is None else None
        elif fence is None and '|' in line and '-' in line and re.fullmatch(r'[\s>|:-]+', line):
            line = re.sub(r'-+', lambda d: d[0].ljust(3, '-'), line)
        out.append(line)
    return '\n'.join(out)


def render(src):
    """Zwraca (html, [(poziom, tekst, kotwica)])."""
    src = re.sub(r'\A---[ \t]*\r?\n.*?\n(?:---|\.\.\.)[ \t]*(?:\r?\n|\Z)', '', src, flags=re.S)
    out, heads, ids = [], [], {}
    add = out.append
    img = []         # stos otwartych obrazów: w środku zbieramy tylko tekst alternatywny
    head = [0]       # indeks w out, od którego zaczyna się treść nagłówka

    def enter_block(t, d, _):
        if t == LI:
            li = C.cast(d, C.POINTER(Li))[0]
            add('<li class="task"><input type="checkbox" disabled%s> ' % (
                ' checked' if li.mark in b'xX' else '') if li.is_task else '<li>')
        elif t == OL:
            add('<ol start="%d">' % uint(d))
        elif t == HR:
            add('<hr>')
        elif t == H:
            head[0] = len(out)
        elif t == CODE:
            add('<pre><code>')
        elif t in (TH, TD):
            add('<%s%s>' % ('th' if t == TH else 'td', ALIGN[uint(d)]))
        elif t in TAGS:
            add('<%s>' % TAGS[t])
            if t == TABLE:
                out[-1] = '<div class="table"><table>'
        return 0

    def leave_block(t, d, _):
        if t == H:
            body = ''.join(out[head[0]:])
            text = unescape(re.sub(r'<[^>]*>', '', body)).strip()
            slug = re.sub(r'\s', '-', re.sub(r'[^\w\s-]', '', text.lower()))
            n = ids[slug] = ids.get(slug, -1) + 1
            slug += '-%d' % n if n else ''
            heads.append((uint(d), text, slug))
            out[head[0]:] = ['<h%d id="%s">%s</h%d>\n' % (uint(d), escape(slug), body, uint(d))]
        elif t == CODE:
            add('</code></pre>\n')
        elif t == TABLE:
            add('</table></div>\n')
        elif t in (OL, LI, TH, TD):
            add('</%s>' % {OL: 'ol', LI: 'li', TH: 'th', TD: 'td'}[t])
        elif t in TAGS:
            add('</%s>\n' % TAGS[t])
        return 0

    def enter_span(t, d, _):
        if t == IMG:
            two = C.cast(d, C.POINTER(Two))[0]
            img.append((str(two.a), str(two.b)))
            if len(img) == 1:
                add('<img src="%s" title="%s" alt="' % img[0])
        elif not img:
            if t == A:
                two = C.cast(d, C.POINTER(Two))[0]
                add('<a href="%s" title="%s">' % (two.a, two.b))
            else:
                add('<%s>' % SPANS.get(t, 'span'))
        return 0

    def leave_span(t, d, _):
        if t == IMG:
            img.pop()
            if not img:
                add('">')
        elif not img:
            add('</a>' if t == A else '</%s>' % SPANS.get(t, 'span'))
        return 0

    def text(t, s, n, _):
        if t == 0 or t == 5:
            add(escape(C.string_at(s, n).decode()))
        elif t == 1:
            add('\ufffd')
        elif t == 2:
            add(' ' if img else '<br>')
        elif t == 3:
            add('\n')
        elif not (img and t == 6):  # encje i surowy HTML; skrypty blokuje WebView
            add(C.string_at(s, n).decode())
        return 0

    parser = Parser(0, FLAGS, BLOCK(enter_block), BLOCK(leave_block), BLOCK(enter_span), BLOCK(leave_span),
                    TEXT(text), None, None)
    data = fix_tables(src).encode()
    if C.CDLL('libmd4c.so.0').md_parse(data, C.c_uint(len(data)), C.byref(parser), None):
        raise ValueError(tr('Nie udało się przetworzyć pliku Markdown.'))
    return ''.join(out), heads


class Markdown:
    kind, author = 'md', ''

    def __init__(self, path):
        with open(path, encoding='utf-8-sig', errors='replace') as f:
            self.html, heads = render(f.read())
        self.main = path
        self.chapters = [path]
        self.sizes = [1]
        self.title = next((t for level, t, _ in heads if level == 1 and t), None) or \
            os.path.splitext(os.path.basename(path))[0]
        top = min((h[0] for h in heads), default=1)
        self.toc = [(level - top, t, path, slug) for level, t, slug in heads if t]

    def read(self, path):
        if path == self.main:
            return 'text/html', ('<!DOCTYPE html><meta charset="utf-8"><title></title><body>' + self.html).encode()
        mime = IMAGES.get(os.path.splitext(path)[1].lower())
        if not mime:
            raise KeyError(path)
        with open(path, 'rb') as f:
            return mime, f.read()

    def text(self, _i):
        return plain(self.html)

    def close(self):
        pass


def plain(html):
    html = re.sub(r'(?is)<(script|style|head)\b.*?</\1\s*>|<!--.*?-->', '', html)
    return ' '.join(unescape(re.sub(r'<[^>]*>', '', html)).split())


def to_url(host, path, frag=''):
    return 'reader://%s/%s%s' % (host, quote(path.lstrip('/')), '#' + quote(frag) if frag else '')


def from_url(url):
    """reader://host/ścieżka#frag -> (host, ścieżka bez początkowego /, frag)"""
    rest, _, frag = url[len('reader://'):].partition('#')
    host, _, path = rest.partition('?')[0].partition('/')
    return host, unquote(path), unquote(frag)
