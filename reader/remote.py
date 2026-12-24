"""Dokumenty spod adresu URL: pobranie do pamięci podręcznej, dalej to zwykłe pliki."""
import hashlib
import os
import re
from urllib.parse import quote, unquote, urljoin, urlsplit

import gi
gi.require_version('Soup', '3.0')
from gi.repository import Gio, GLib, Soup  # noqa: E402

from .texts import tr  # noqa: E402

CACHE = os.path.join(os.environ.get('XDG_CACHE_HOME') or os.path.expanduser('~/.cache'), 'jkk-reader')
LIMIT = 200 * 2 ** 20


def is_url(text):
    return bool(re.match(r'https?://[^/\s]+', text, re.I))


def direct(url):
    """Strona pliku w serwisie GitHub lub GitLab → sam plik; polskie znaki i spacje zakodowane."""
    url = re.sub(r'^(https?://(?:www\.)?git(?:hub|lab)\.com/[^?#]+?)/blob/', r'\1/raw/', url.partition('#')[0])
    return quote(url, safe="%/:?=&+,;@!$'()*~[]")


def local_path(url, mime, data):
    """Miejsce w pamięci podręcznej; ValueError, gdy to nie jest dokument."""
    name = re.sub(r'[^\w .-]', '_', unquote(urlsplit(url).path).rpartition('/')[2]).lstrip('.')[-120:]
    known = os.path.splitext(name)[1].lower()
    if data[:4] == b'PK\3\4':
        ext = '.epub'
    elif mime == 'text/html' or re.match(rb'\s*<(!doctype html|html)', data[:200], re.I):
        raise ValueError(tr('Pod tym adresem jest strona WWW, a nie plik Markdown lub EPUB.'))
    elif known in ('.md', '.markdown') or (mime or '').startswith('text/'):
        ext = '.md'
    else:
        raise ValueError(tr('Pod tym adresem nie ma pliku Markdown ani EPUB.'))
    if known not in (('.epub',) if ext == '.epub' else ('.md', '.markdown')):
        name = (name or 'dokument') + ext
    return os.path.join(CACHE, hashlib.sha256(url.encode()).hexdigest()[:16], name)


def relative(url, file, path):
    """Adres, na który wskazuje odnośnik względny; path to cel policzony względem kopii na dysku."""
    return urljoin(url, quote(os.path.relpath(path, os.path.dirname(file))))


def fetch(url, done):
    """Pobiera w tle; na koniec done(ścieżka, błąd). Zwraca Gio.Cancellable."""
    cancel, session = Gio.Cancellable(), Soup.Session(timeout=30, user_agent='Reader/1.0')
    size = 0
    try:
        message = Soup.Message.new('GET', direct(url))
    except TypeError:   # konstruktor zwrócił NULL
        message = None
    if not message:
        GLib.idle_add(lambda: done(None, tr('Nieprawidłowy adres.')) and False)
        return cancel

    def chunk(_m, n):
        nonlocal size
        size += n
        if size > LIMIT:
            cancel.cancel()
    message.connect('got-body-data', chunk)

    def finished(s, result):
        try:
            data = s.send_and_read_finish(result).get_data() or b''
            status = message.get_status()
            if status != 200:
                raise ValueError(tr('Serwer odpowiedział: %d %s') % (int(status), message.get_reason_phrase() or ''))
            path = local_path(url, message.get_response_headers().get_content_type()[0], data)
            os.makedirs(os.path.dirname(path), mode=0o700, exist_ok=True)
            with open(path + '.tmp', 'wb') as f:
                f.write(data)
            os.replace(path + '.tmp', path)
        except GLib.Error as e:
            if size > LIMIT:
                done(None, tr('Plik jest za duży.'))
            elif not e.matches(Gio.io_error_quark(), Gio.IOErrorEnum.CANCELLED):
                done(None, tr('Nie udało się pobrać: %s') % e.message)
        except (OSError, ValueError) as e:
            done(None, str(e))
        else:
            done(path, None)
    session.send_and_read_async(message, GLib.PRIORITY_DEFAULT, cancel, finished)
    return cancel
