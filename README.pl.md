# jkk-reader

[English version](README.md)

Szybki, kompaktowy czytnik plików Markdown i EPUB. Tylko do odczytu.

![Okno czytnika: spis treści z lewej, obok tekst książki z ilustracją i menu na zaznaczonym słowie](docs/zrzut.png)

- książka jako jeden ciągły tekst, bez przełączania rozdziałów
- delikatne podświetlenie wiersza pod kursorem
- spis treści, wyszukiwanie w całym dokumencie
- zakładki ze wszystkich dokumentów, pogrupowane po tytułach
- przypisy w dymku, bez skakania po książce
- historia z powrotem do ostatniego miejsca czytania
- szerokość kolumny i panelu bocznego zmieniana przeciąganiem brzegu
- otwieranie plików spod adresu URL, także ze stron plików w GitHub i GitLab
- wysyłanie otwartego pliku na czytnik Boox przez internet
- motywy jasny, ciemny i sepia, wybór kroju i rozmiaru czcionki (menu)
- interfejs po polsku i po angielsku: zgodny z systemem, do zmiany w menu
- skrypty w dokumentach nie działają, a dokumenty nie mają dostępu do sieci, więc zdalne obrazy się nie pokażą

## Instalacja

```bash
curl -fsSL https://raw.githubusercontent.com/jkatnik/jkk-reader/main/install.sh | bash
```

Instaluje dla bieżącego użytkownika, bez `sudo`: program trafia do `~/.local/share/jkk-reader`, do menu i do „Otwórz za pomocą”. To samo polecenie aktualizuje program do najnowszej wersji. Opcje podaje się po `bash -s --`:

```bash
# dodatkowo jako program domyślny dla .md i .epub
curl -fsSL https://raw.githubusercontent.com/jkatnik/jkk-reader/main/install.sh | bash -s -- --default

# usunięcie programu; historia i zakładki zostają
curl -fsSL https://raw.githubusercontent.com/jkatnik/jkk-reader/main/install.sh | bash -s -- --remove
```

Skrypt można najpierw przeczytać: [install.sh](install.sh). Można też zainstalować z kopii repozytorium; program działa wtedy wprost z niej:

```bash
git clone https://github.com/jkatnik/jkk-reader.git && cd jkk-reader && ./install.sh
```

Wymaga pakietów, które są w standardowym Linux Mint 22 Cinnamon: Python 3 z PyGObject, GTK 3, WebKitGTK 4.1, libmd4c. Instalator sprawdza ich obecność.

## Uruchamianie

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
| Ctrl+H | historia |
| F9 | spis treści |
| Ctrl+B | lista zakładek |
| Ctrl+D | dodaj lub usuń zakładkę |
| prawy przycisk na zaznaczeniu | kopiuj, zakładka, zapytaj AI, szukaj w Google, Wikipedii, YouTube, Google Maps |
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

## Zapytaj AI

Prawy przycisk na zaznaczeniu → „Zapytaj AI” otwiera domyślnego asystenta z gotowym pytaniem o wyjaśnienie. Dołącza tytuł, autora, rozdział, zaznaczenie i do 1000 znaków tekstu przed nim i po nim. Nic nie wysyła się samo: pytanie można zmienić, a zatwierdza się je w oknie asystenta.

Pozycja jest w menu tylko wtedy, gdy w systemie jest program obsługujący adresy `ai:` (`xdg-mime query default x-scheme-handler/ai`).

## Wysyłanie na Boox

Ikonka „Wyślij na Boox” na pasku wysyła otwarty EPUB przez usługę send2boox; na czytniku książka pojawia się w „Push”. Plik Markdown idzie jako tekst `.txt`, bez obrazów. Za pierwszym razem trzeba podać e-mail albo telefon konta Boox i kod, który przyjdzie. Czytnik musi być zalogowany na to samo konto, na tym samym serwerze.

- Plik trafia na serwery producenta czytnika. Limit to 200 MB.
- Token logowania jest w systemowym pęku kluczy (wpis „Czytnik: konto Boox”); usunięcie wpisu wylogowuje. Potrzebny jest pakiet `gir1.2-secret-1`.
- API jest nieoficjalne, więc producent może je zmienić. Opisały je projekty [onyx-send2boox](https://github.com/hrw/onyx-send2boox) i [my-boox](https://github.com/Tormen/my-boox).

## Dane

Historia, zakładki i ustawienia: `~/.local/state/jkk-reader/state.json`. Kopie dokumentów z sieci: `~/.cache/jkk-reader/`.

## Testy

```bash
./test.py      # dokumenty, stan, tłumaczenia
./test_ui.py   # prawdziwe okna, ok. 8 s
```

## Licencja

Copyright © 2026 Jarosław Kątnik

[GNU GPL w wersji 3](LICENSE) (`GPL-3.0-only`): programu wolno używać, zmieniać go i rozpowszechniać w dowolnym celu, a kto rozpowszechnia zmienioną wersję, udostępnia jej źródła na tej samej licencji. Program jest bez gwarancji.
