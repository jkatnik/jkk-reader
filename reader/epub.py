"""Odczyt EPUB 2 i 3 wprost z archiwum, bez rozpakowywania na dysk."""
import mimetypes
import posixpath
import re
import zipfile
import xml.etree.ElementTree as ET
from html.entities import name2codepoint
from urllib.parse import unquote

from .md import plain
from .texts import tr

LIMIT = 100 * 1024 * 1024  # rozmiar pojedynczego zasobu po rozpakowaniu (bomby ZIP)
FONT_OBFUSCATION = ('http://www.idpf.org/2008/embedding', 'http://ns.adobe.com/pdf/enc#RC')


def tag(el):
    return el.tag.rpartition('}')[2] if isinstance(el.tag, str) else ''


def find(root, name):
    return [e for e in root.iter() if tag(e) == name]


def label(el):
    return ' '.join(''.join(el.itertext()).split())


def xml(data):
    """XHTML bywa z encjami HTML bez DTD; zamiana na numeryczne działa w każdym kodowaniu zgodnym z ASCII."""
    return re.sub(rb'&([A-Za-z][A-Za-z0-9]*);', lambda m: m[0] if m[1] in (b'amp', b'lt', b'gt', b'quot', b'apos')
                  or m[1].decode() not in name2codepoint else b'&#%d;' % name2codepoint[m[1].decode()], data)


def viewport_units(css):
    """vh w ramce o wysokości treści nie miałoby sensu; page.js podaje wysokość okna w zmiennej."""
    return re.sub(rb'(?<![\w.-])(\d*\.?\d+)[ds]?vh\b', rb'calc(var(--jkk-vh, 1vh) * \1)', css)


class Epub:
    kind = 'epub'

    def __init__(self, path):
        try:
            self.zip = zipfile.ZipFile(path)
        except zipfile.BadZipFile:
            raise ValueError(tr('Plik EPUB jest uszkodzony.')) from None
        try:
            self._parse(path)
        except (KeyError, IndexError, ET.ParseError, zipfile.BadZipFile, EOFError, zipfile.zlib.error) as e:
            self.zip.close()
            raise ValueError(tr('Plik EPUB jest uszkodzony (%s).') % e) from None
        except Exception:
            self.zip.close()
            raise

    def _parse(self, path):
        if 'META-INF/encryption.xml' in self.zip.namelist():
            enc = ET.fromstring(self._raw('META-INF/encryption.xml'))
            for data in find(enc, 'EncryptedData'):
                if any(m.get('Algorithm') not in FONT_OBFUSCATION for m in list(data) if tag(m) == 'EncryptionMethod'):
                    raise ValueError(tr('Książka jest zabezpieczona DRM, nie można jej otworzyć.'))
        opf = find(ET.fromstring(self._raw('META-INF/container.xml')), 'rootfile')[0].get('full-path')
        root = ET.fromstring(xml(self._raw(opf)))
        items = {}
        self.mimes = {}
        nav = ncx = None
        for it in find(root, 'item'):
            href = self._join(opf, it.get('href', ''))[0]
            items[it.get('id')] = href
            self.mimes[href] = it.get('media-type', '')
            if 'nav' in it.get('properties', '').split():
                nav = href
            if it.get('media-type') == 'application/x-dtbncx+xml':
                ncx = href
        names = set(self.zip.namelist())
        self.chapters = []
        for ref in find(root, 'itemref'):
            href = items.get(ref.get('idref'))
            if href in names and href not in self.chapters:
                self.chapters.append(href)
        if not self.chapters:
            raise ValueError(tr('Książka nie zawiera żadnych rozdziałów.'))
        self.sizes = [max(1, self.zip.getinfo(c).file_size) for c in self.chapters]
        titles = [label(t) for t in find(root, 'title')]
        self.title = next(filter(None, titles), None) or posixpath.splitext(posixpath.basename(path))[0]
        self.author = ', '.join(filter(None, map(label, find(root, 'creator'))))
        self.toc = []
        guide = next((self._join(opf, r.get('href', ''))[0] for r in find(root, 'reference') if r.get('type') == 'toc'), None)
        for source, parse in ((nav, self._nav), (ncx, self._ncx), (guide, self._nav)):
            if source and not self.toc:
                try:
                    parse(source)
                except (KeyError, ET.ParseError):
                    self.toc = []  # uszkodzony spis nie blokuje czytania
        self.toc = self.toc or [(0, tr('Rozdział %d') % (i + 1), c, '') for i, c in enumerate(self.chapters)]

    def _raw(self, name):
        info = self.zip.getinfo(name)
        if info.file_size > LIMIT:
            raise ValueError(tr('Zasób w książce jest zbyt duży: %s') % name)
        return self.zip.read(info)

    @staticmethod
    def _join(base, href):
        href, _, frag = href.partition('#')
        path = posixpath.normpath(posixpath.join(posixpath.dirname(base), unquote(href))) if href else base
        return path, unquote(frag)

    def _entry(self, depth, text, base, href):
        path, frag = self._join(base, href)
        if text and path in self.chapters:
            self.toc.append((depth, text, path, frag))

    def _nav(self, source):
        root = ET.fromstring(xml(self._raw(source)))
        navs = find(root, 'nav')
        navs = [n for n in navs if 'toc' in ' '.join(n.attrib.values()).split()] or navs[:1]

        for n in navs or find(root, 'body'):  # strona „guide” z EPUB 2 to zwykły HTML z listą odnośników
            self._links(n, -1, source)

    def _links(self, el, depth, source):
        for child in el:
            name = tag(child)
            if name == 'a':
                self._entry(max(depth, 0), label(child), source, child.get('href', ''))
                continue
            if name == 'li':  # „Część 1” bez odnośnika prowadzi do swojej pierwszej podpozycji
                own = [c for c in child if tag(c) not in ('ol', 'ul')]
                hrefs = [a.get('href') for a in find(child, 'a') if a.get('href')]
                if hrefs and not any(find(c, 'a') for c in own):
                    text = ' '.join([child.text or ''] + [label(c) for c in own])
                    self._entry(max(depth, 0), ' '.join(text.split()), source, hrefs[0])
            self._links(child, depth + (name in ('ol', 'ul')), source)

    def _ncx(self, source):
        def walk(el, depth):
            for p in el:
                if tag(p) == 'navPoint':
                    text = [label(c) for c in p if tag(c) == 'navLabel']
                    src = [c.get('src', '') for c in p if tag(c) == 'content']
                    if text and src:
                        self._entry(depth, text[0], source, src[0])
                    walk(p, depth + 1)
        for m in find(ET.fromstring(xml(self._raw(source))), 'navMap'):
            walk(m, 0)

    def read(self, path):
        if not path:  # pusta strona, w której page.js układa ramki z rozdziałami
            return 'text/html', b'<!DOCTYPE html><meta charset="utf-8"><body>'
        data = self._raw(path)
        mime = self.mimes.get(path) or mimetypes.guess_type(path)[0] or 'application/octet-stream'
        if path in self.chapters and mime != 'image/svg+xml' or mime == 'application/xhtml+xml':
            data, mime = xml(data), 'application/xhtml+xml'
            try:
                ET.fromstring(data)
            except ET.ParseError:
                mime = 'text/html'  # tolerancyjny parser zamiast strony z błędem XML
        if mime == 'text/css':
            data = viewport_units(data)
        elif mime in ('application/xhtml+xml', 'text/html'):
            data = re.sub(rb'(?s)<style\b.*?</style|\bstyle\s*=\s*("[^"]*"|\'[^\']*\')', lambda m: viewport_units(m[0]), data)
        return mime, data

    def text(self, i):
        return plain(self._raw(self.chapters[i]).decode('utf-8', 'replace'))

    def close(self):
        self.zip.close()
