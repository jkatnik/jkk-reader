# Proposal

## Why

Pliki Markdown otwierają się dziś w Okularze, a EPUB w xreaderze: żaden nie jest kompaktowy ani ładny, a pozycja, historia i zakładki żyją osobno w każdym z nich. Potrzebny jest jeden lekki czytnik obu formatów, który startuje błyskawicznie i nie wymaga dodatkowego środowiska uruchomieniowego.

## What Changes

- Nowy program `jkk-reader` otwierający pliki `.md` i `.epub`, wyłącznie do odczytu.
- Kompaktowe okno: jeden cienki pasek, wysuwany panel boczny, reszta to tekst.
- Otwieranie plików Markdown i EPUB spod adresu URL.
- Motywy jasny, ciemny i sepia oraz wybór kroju i rozmiaru czcionki oraz szerokości kolumny.
- Ciągłe przewijanie całej książki, spis treści, wyszukiwanie w całym dokumencie.
- Historia otwieranych plików z powrotem do ostatniego miejsca czytania.
- Zakładki w dokumentach.
- Treść dokumentów odizolowana: bez skryptów i bez dostępu do sieci.
- Wpis w menu i skojarzenie z plikami `.md` i `.epub`; ustawienie jako program domyślny tylko na wyraźne żądanie.

Poza zakresem: edycja, biblioteka z okładkami, karty, Mermaid, LaTeX, zaznaczenia i notatki, EPUB z DRM, automatyczne odświeżanie po zmianie pliku, podział na strony.

## Capabilities

### New Capabilities

- `document-viewing`: otwieranie i wyświetlanie plików Markdown i EPUB, odnośniki, izolacja treści, obsługa błędów.
- `reading-navigation`: ciągłe przewijanie, spis treści, wyszukiwanie, powrót do poprzedniego miejsca.
- `reading-history`: lista ostatnio otwieranych plików i zapamiętana pozycja czytania.
- `bookmarks`: dodawanie, przeglądanie i usuwanie zakładek w dokumencie.
- `reader-interface`: układ okna, motywy, czcionka, skróty, czas startu.

### Modified Capabilities

Brak.

## Impact

- Nowy kod w pustym repozytorium; brak istniejących API.
- Zależności, wszystkie obecne w systemie (Linux Mint 22.3): Python 3 z PyGObject, GTK 3, WebKitGTK 4.1, libmd4c.
- Pliki użytkownika: stan w `~/.local/state/jkk-reader/`, dowiązanie w `~/.local/bin`, wpis `.desktop` i ikona w `~/.local/share`.
