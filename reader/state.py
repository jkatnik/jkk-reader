"""Historia, pozycje, zakładki i ustawienia w jednym pliku JSON."""
import json
import os
import sys
import time

from .texts import tr

PATH = os.path.join(os.environ.get('XDG_STATE_HOME') or os.path.expanduser('~/.local/state'),
                    'jkk-reader', 'state.json')


def valid(data):
    return isinstance(data, dict) and isinstance(data.get('docs'), dict) and all(
        isinstance(d, dict) and isinstance(d.get('title'), str) and isinstance(d.get('opened'), (int, float))
        and isinstance(d.get('marks'), list) for d in data['docs'].values())


def load(path=PATH):
    try:
        with open(path, encoding='utf-8') as f:
            data = json.load(f)
        if valid(data):
            return data
        raise ValueError(tr('nieznany układ danych'))
    except FileNotFoundError:
        pass
    except ValueError as e:
        backup = '%s.uszkodzony-%d' % (path, time.time())
        os.replace(path, backup)
        print(tr('jkk-reader: uszkodzony plik stanu (%s), kopia: %s') % (e, backup), file=sys.stderr)
    return {'docs': {}}


def save(data, path=PATH):
    os.makedirs(os.path.dirname(path), mode=0o700, exist_ok=True)
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)
