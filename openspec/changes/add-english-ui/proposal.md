# Proposal

## Why

Program jest publiczny, ale cały interfejs, instalator i README są wyłącznie po polsku, więc nikt spoza Polski go nie znajdzie, nie zainstaluje i nie zrozumie.

## What Changes

- Interfejs po polsku albo po angielsku: okna, menu, podpowiedzi, komunikaty i błędy.
- Język z ustawień systemu, z przełącznikiem w menu; wybór jest zapamiętywany i działa od razu.
- Wyszukiwarki i pytanie do asystenta AI idą za językiem programu.
- Wpis w menu systemu i instalator po polsku albo po angielsku, zależnie od języka systemu. **Widoczna zmiana:** w systemie innym niż polski „Czytnik” nazywa się „Reader”.
- `README.md` po angielsku, polska wersja w `README.pl.md`.

Poza zakresem: inne języki, tłumaczenie dokumentów, komentarzy w kodzie i specyfikacji oraz własne teksty GTK (np. okno wyboru pliku), które zawsze idą za systemem.

## Capabilities

### New Capabilities

Brak.

### Modified Capabilities

- `reader-interface`: nowe wymaganie o języku interfejsu; menu kontekstowe, pytanie do asystenta AI i integracja z pulpitem zależą od języka.

## Impact

- Kod: nowy moduł ze słownikiem oraz ok. 150 miejsc z tekstem w `reader/`.
- `install.sh`, `jkk-reader.desktop`, `README.md`, `README.pl.md`, zrzut angielskiego okna.
- Plik stanu dostaje opcjonalne pole z językiem; starsze pliki działają bez zmian. Brak nowych zależności.
