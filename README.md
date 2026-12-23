# jkk-reader

Szybki, kompaktowy czytnik plików Markdown i EPUB. Tylko do odczytu.

- książka jako jeden ciągły tekst, bez przełączania rozdziałów
- delikatne podświetlenie wiersza pod kursorem
- spis treści, wyszukiwanie w całym dokumencie
- zakładki ze wszystkich dokumentów, pogrupowane po tytułach
- przypisy w dymku, bez skakania po książce
- historia z powrotem do ostatniego miejsca czytania
- szerokość kolumny zmieniana przeciąganiem jej brzegu
- otwieranie plików spod adresu URL, także ze stron plików w GitHub i GitLab
- motywy jasny, ciemny i sepia, wybór kroju i rozmiaru czcionki (menu)
- skrypty w dokumentach nie działają, a dokumenty nie mają dostępu do sieci, więc zdalne obrazy się nie pokażą

## Instalacja

```bash
git clone https://github.com/jkatnik/jkk-reader.git && cd jkk-reader
./install.sh            # menu i „Otwórz za pomocą”
./install.sh --default  # dodatkowo jako program domyślny dla .md i .epub
./install.sh --remove
```

Wymaga pakietów, które są w standardowym Linux Mint 22 Cinnamon: Python 3 z PyGObject, GTK 3, WebKitGTK 4.1, libmd4c. Instalator sprawdza ich obecność.

```bash
jkk-reader książka.epub notatki.md
jkk-reader https://example.com/README.md
jkk-reader              # ostatnio czytane
```

## Skróty

| Klawisz | Działanie |
|---|---|
| Ctrl+O | otwórz plik |
| Ctrl+L | otwórz adres URL |
| Ctrl+H | ostatnio czytane |
| F9 | spis treści |
| Ctrl+B | lista zakładek |
| Ctrl+D | dodaj lub usuń zakładkę |
| prawy przycisk na zaznaczeniu | kopiuj, zakładka, szukaj w Google, Wikipedii, YouTube, Google Maps |
| Spacja, Page Down, Page Up | przewijanie całej książki |
| Ctrl+Page Down, Ctrl+Page Up | następna, poprzednia pozycja spisu treści |
| Alt+Lewo, Alt+Prawo lub boczne przyciski myszy | wstecz, dalej |
| Ctrl+F, F3, Shift+F3 | znajdź, następne, poprzednie |
| Ctrl+plus, Ctrl+minus, Ctrl+0, Ctrl+kółko myszy | rozmiar czcionki: większy, mniejszy, domyślny |
| Ctrl+[, Ctrl+] lub przeciągnięcie brzegu | węższa, szersza kolumna; dwuklik na brzegu przywraca domyślną |
| Ctrl+T | zmień motyw |
| F11 | pełny ekran |
| F1 | lista skrótów |
| Esc, Ctrl+W | zamknij panel, zamknij okno |

## Dane

Historia, zakładki i ustawienia: `~/.local/state/jkk-reader/state.json`. Kopie dokumentów z sieci: `~/.cache/jkk-reader/`.

## Testy

```bash
./test.py      # dokumenty i stan
./test_ui.py   # prawdziwe okna, ok. 5 s
```

## Licencja

- Używać programu może każdy i do wszystkiego, także w firmie.
- Zmieniać kod i rozpowszechniać program wolno tylko w celach niekomercyjnych.

Wiążąca treść: [LICENSE.md](LICENSE.md) (PolyForm Noncommercial 1.0.0 z dodatkową zgodą na użytek komercyjny bez zmian w kodzie).

Required Notice: Copyright 2026 Jarosław Kątnik (https://github.com/jkatnik/jkk-reader)
