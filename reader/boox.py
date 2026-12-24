"""Wysyłka na czytnik Boox przez send2boox. API jest nieoficjalne; opis: github.com/hrw/onyx-send2boox, github.com/Tormen/my-boox.

Funkcje sieciowe blokują, więc wywołuje się je przez background().
"""
import base64
import hashlib
import hmac
import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.request
import uuid
from email.utils import formatdate
from urllib.parse import quote, urlencode

import gi
from gi.repository import GLib

from .texts import tr

SERVERS = (('https://eur.boox.com', 'Europa'), ('https://push.boox.com', 'USA i pozostałe'), ('https://send2boox.com', 'Chiny'))
LIMIT = 200 * 2 ** 20
BAD_CODE = 102001
REASONS = {     # kody ze strony Boox; opis w odpowiedzi serwera bywa pusty
    BAD_CODE: 'Zły kod. Sprawdź go i wpisz ponownie.',
    102002: 'Kod wygasł. Anuluj i poproś o nowy.',
    **dict.fromkeys((10001, 100001, 102003), 'Za dużo prób. Odczekaj chwilę i spróbuj ponownie.'),
    **dict.fromkeys((102025, 190001, 190002), 'Limit kodów na dziś wyczerpany. Spróbuj jutro.'),
    **dict.fromkeys((100012, 102005, 102006, 102007, 102008, 102009, 102035), 'Na tym serwerze nie ma takiego konta. Wybierz inny serwer.'),
    102027: 'Zły format numeru telefonu.',
    102039: 'Boox nie obsługuje tu numerów z tego kraju. Zaloguj się e-mailem.',
    190003: 'Nie udało się wysłać SMS-a. Spróbuj później.',
}


class Error(Exception):
    def __init__(self, text, code=None, detail=''):
        super().__init__(tr(REASONS.get(code, text)))
        self.code, self.detail = code, detail

    def details(self):
        """Opis do schowka: zapytanie i odpowiedź, bez telefonu, kodu i tokenu."""
        return '\n'.join(filter(None, (tr('jkk-reader, wysyłka na Boox'), str(self), self.detail)))


class LoginNeeded(Error):
    pass


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """Przekierowanie zaniosłoby token lub książkę pod inny adres."""
    def redirect_request(self, *_a):
        return None


opener = urllib.request.build_opener(NoRedirect)


def background(work, done):
    """work() w wątku, potem done(wynik, błąd) w pętli GTK."""
    def run():
        try:
            result, error = work(), None
        except Error as e:
            result, error = None, e
        except Exception as e:  # odpowiedzi nieoficjalnego API mogą mieć dowolny kształt
            result, error = None, Error(tr('Nieoczekiwana odpowiedź serwera Boox (%s).') % type(e).__name__)
        if error and str(error):
            print(error.details(), file=sys.stderr)
        GLib.idle_add(lambda: done(result, error) and False)
    threading.Thread(target=run, daemon=True).start()


# --- token w systemowym pęku kluczy, nigdy w pliku

def keyring():
    try:
        gi.require_version('Secret', '1')
        from gi.repository import Secret
    except (ValueError, ImportError):
        raise Error(tr('Brakuje pęku kluczy: sudo apt install gir1.2-secret-1'))
    return Secret, Secret.Schema.new('pl.katnik.JkkReader.Boox', Secret.SchemaFlags.NONE, {'server': Secret.SchemaAttributeType.STRING})


def load_token(server):
    Secret, schema = keyring()
    try:
        return Secret.password_lookup_sync(schema, {'server': server}, None)
    except GLib.Error as e:
        raise Error(tr('Pęk kluczy: ') + e.message)


def save_token(server, token):
    Secret, schema = keyring()
    try:
        Secret.password_store_sync(schema, {'server': server}, Secret.COLLECTION_DEFAULT, tr('Czytnik: konto Boox'), token, None)
    except GLib.Error as e:
        raise Error(tr('Pęk kluczy: ') + e.message)


# --- API

def fetch(request):
    try:
        with opener.open(request, timeout=60 if request.get_method() == 'PUT' else 20) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        if e.code in (401, 403) and request.get_header('Authorization', '').startswith('Bearer '):
            raise LoginNeeded(tr('Zaloguj się ponownie: sesja Boox wygasła.'))
        try:
            answer = json.loads(e.read())
            reason, code = answer.get('message') or e.reason, answer.get('result_code')
        except (ValueError, AttributeError, OSError):
            reason, code = e.reason, None
        path = request.selector.partition('?')[0] if request.get_method() != 'PUT' else tr('/(przesyłanie pliku)')
        raise Error(tr('Serwer Boox odpowiedział: %d %s (%s)') % (e.code, reason, path.rpartition('/')[2].strip('()')), code,
                    '%s %s%s: HTTP %d, %s, result_code %s' % (request.get_method(), request.host, path, e.code, reason, code))
    except OSError as e:
        raise Error(tr('Brak połączenia z serwerem Boox: %s') % getattr(e, 'reason', e))


def call(server, name, token=None, data=None, version='1'):
    headers = {'Content-Type': 'application/json;charset=utf-8'}
    if token:
        headers['Authorization'] = 'Bearer ' + token
    answer = json.loads(fetch(urllib.request.Request('%s/api/%s/%s' % (server, version, name), json.dumps(data).encode() if data else None, headers)))
    if answer.get('result_code'):
        # Wygasły token wraca też jako zwykła odpowiedź z kodem błędu; pierwsze zapytanie każdej wysyłki to users/me.
        kind = LoginNeeded if name == 'users/me' else Error
        raise kind(tr('Serwer Boox odmówił: %s') % (answer.get('message') or answer['result_code']), answer['result_code'],
                   '%s/api/%s/%s: result_code %s, %s' % (server, version, name, answer['result_code'], answer.get('message')))
    return answer.get('data')


def account(text):
    """E-mail albo telefon jako pola API; numer bez kierunkowego jest polski."""
    if '@' in text:
        return {'mobi': text}
    m = re.fullmatch(r'(?:(?:\+|00)(48)\s*|(?:\+|00)(\d{1,4})[\s-]+)?(\d[\d\s-]{4,14})', text)
    if not m:
        raise Error(tr('Podaj e-mail albo telefon; zagraniczny z odstępem po kierunkowym, np. +49 1512345678.'))
    return {'mobi': re.sub(r'\D', '', m[3]), 'area_code': '+' + (m[1] or m[2] or '48')}


def request_code(server, who):
    call(server, 'users/sendMobileCode', data=account(who))


def login(server, who, code):
    data, answer = account(who), None
    if 'area_code' in data and server != 'https://send2boox.com':
        # Jak na stronie Boox poza Chinami; signupByPhoneOrEmail dla nieznanego numeru założyłby nowe konto.
        phone = {'account': data['mobi'], 'areaCode': data['area_code']}
        try:
            answer = call(server, 'users/signin', data={**phone, 'code': code}, version='v2')
        except Error as e:
            if e.code != BAD_CODE:
                raise
            # Tak samo serwer odpowiada na zły kod i na nieznany numer.
            if not call(server, 'users/checkRegistrationStatus', data=phone, version='v2')['isRegistered']:
                raise Error(tr('Kod jest zły albo na tym serwerze nie ma konta z tym numerem. Sprawdź kod lub wybierz inny serwer.'), detail=e.detail)
    # Kod wysłało API w wersji 1, więc gdy wersja 2 go nie uznaje, a konto istnieje, rozstrzyga wersja 1.
    answer = answer or call(server, 'users/signupByPhoneOrEmail', data={**data, 'code': code})
    save_token(server, answer['token'])


def upload_url(bucket, endpoint):
    return 'https://%s.%s' % (bucket, endpoint.split('://')[-1])


def write_doc(server, session, doc):
    answer = json.loads(fetch(urllib.request.Request(server + '/neocloud/_bulk_docs', json.dumps(
        {'docs': [doc], 'new_edits': False}).encode(), {'Content-Type': 'application/json', 'Cookie': 'SyncGatewaySession=' + session})))
    if any(a.get('error') for a in answer):
        raise Error(tr('Serwer Boox nie przyjął pliku: %s') % answer[0].get('reason'))


def remove_message(server, session, message):
    old, new = message['rev'].partition('-')[2], uuid.uuid4().hex
    write_doc(server, session, {'_id': message['id'], '_deleted': True, '_rev': '2-' + new, '_revisions': {'start': 2, 'ids': [new, old]}})


def write_message(server, session, uid, name, ext, key, size, link):
    """Wpis w bazie, z którą synchronizuje się czytnik, w postaci takiej jak ze strony send2boox. Zwraca id i wersję."""
    doc, rev, now = uuid.uuid4().hex, uuid.uuid4().hex, int(time.time() * 1000)
    content = {'_id': doc, 'guid': doc, 'ownerId': uid, 'name': name, 'title': name, 'size': size, 'md5': '', 'formats': [ext],
               'distributeChannel': 'onyx', 'createdAt': now, 'updatedAt': now,
               'storage': {ext: {'oss': {'provider': 'oss', 'displayName': name, 'key': key, 'size': size, 'expires': 0, 'url': link}}}}
    message = {'_id': doc, 'uniqueId': doc, '_rev': '1-' + rev, '_revisions': {'start': 1, 'ids': [rev]}, 'dbId': uid + '-MESSAGE',
               'user': uid, 'name': name, 'size': size, 'msgType': 2, 'contentType': 'digital_content', 'content': json.dumps(content),
               'createdAt': now, 'updatedAt': now}
    write_doc(server, session, message)
    return {'id': doc, 'rev': '1-' + rev}


def sign(secret, verb, md5, kind, date, headers, resource):
    """Podpis OSS w wersji 1."""
    lines = [verb, md5, kind, date] + ['%s:%s' % (k.lower(), v) for k, v in sorted(headers.items(), key=lambda h: h[0].lower())]
    return base64.b64encode(hmac.new(secret.encode(), '\n'.join(lines + [resource]).encode(), hashlib.sha1).digest()).decode()


def send(server, path):
    token = load_token(server)
    if not token:
        raise LoginNeeded('')
    size = os.path.getsize(path)
    if size > LIMIT:
        raise Error(tr('Plik jest za duży, send2boox przyjmuje do 200 MB.'))
    name, ext = os.path.splitext(os.path.basename(path))
    if ext.lower() != '.epub':
        ext = '.txt'    # czytnik nie zna Markdownu, a to czytelny tekst
    name, ext = name + ext, ext[1:].lower()
    uid = call(server, 'users/me', token)['uid']
    if not call(server, 'users/getDevice', token):     # push kończyłby się błędem 500 „Push error”
        raise LoginNeeded(tr('Do tego konta nie jest przypisany żaden czytnik. Zaloguj się na nie na czytniku i wyślij ponownie '
                             'albo wybierz tu konto i serwer, których używa czytnik.'))
    store = call(server, 'config/buckets', token)['onyx-cloud']
    keys = call(server, 'config/stss', token)
    key = '%s/push/%s.%s' % (uid, uuid.uuid4(), ext)
    with open(path, 'rb') as f:
        md5 = hashlib.md5()
        while block := f.read(2 ** 20):
            md5.update(block)
        f.seek(0)
        md5, date, kind = base64.b64encode(md5.digest()).decode(), formatdate(usegmt=True), 'application/octet-stream'
        url = '%s/%s' % (upload_url(store['bucket'], store['aliEndpoint']), quote(key))
        extra = {'x-oss-security-token': keys['SecurityToken']}
        signature = sign(keys['AccessKeySecret'], 'PUT', md5, kind, date, extra, '/%s/%s' % (store['bucket'], key))
        fetch(urllib.request.Request(url, f, {
            'Content-Length': str(size), 'Content-MD5': md5, 'Content-Type': kind, 'Date': date,
            'Authorization': 'OSS %s:%s' % (keys['AccessKeyId'], signature), **extra}, method='PUT'))
    # Adres, spod którego czytnik pobierze plik; ważny 3 godziny.
    expires, query = str(int(time.time()) + 3 * 3600), {'response-content-disposition': 'attachment', 'security-token': keys['SecurityToken']}
    resource = '/%s/%s?%s' % (store['bucket'], key, '&'.join('%s=%s' % q for q in query.items()))
    link = '%s?%s' % (url, urlencode({'OSSAccessKeyId': keys['AccessKeyId'], 'Expires': expires, **query,
                                     'Signature': sign(keys['AccessKeySecret'], 'GET', '', '', expires, {}, resource)}))
    session = call(server, 'users/syncToken', token)['session_id']
    message = write_message(server, session, uid, name, ext, key, size, link)
    data = {
        'bucket': 'onyx-cloud', 'name': name, 'parent': None, 'resourceDisplayName': name,
        'resourceKey': key, 'resourceType': ext, 'title': name}
    try:
        call(server, 'push/saveAndPush', token, {'cbMsg': message, 'data': data})
    except Error:
        remove_message(server, session, message)    # tak jak strona send2boox: nieudana wysyłka nie zostawia wpisu
        raise
