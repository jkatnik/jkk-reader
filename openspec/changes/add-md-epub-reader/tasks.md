# Tasks

## 1. Dokumenty

- [x] 1.1 Renderowanie Markdown (tabele, zadania, nagłówki z kotwicami, YAML, obrazy); `test.py` sprawdza wynik dla każdego elementu
- [x] 1.2 Czytanie EPUB 2/3 (kolejność, spis, tytuł, zasoby, DRM, uszkodzone pliki); `test.py` sprawdza na książkach budowanych w pamięci
- [x] 1.3 Stan: zapis atomowy, uszkodzony plik; `test.py` sprawdza oba przypadki

## 2. Okno i czytanie

- [x] 2.1 Aplikacja jednoprocesowa, okno, schemat `reader://`, izolacja; `test_ui.py` potwierdza brak skryptów i żądań sieciowych
- [x] 2.2 Pozycja, przywracanie, postęp; `test_ui.py` potwierdza ten sam akapit po ponownym otwarciu i zmianie wielkości tekstu
- [x] 2.3 Rozdziały, spis treści, odnośniki, powrót; `test_ui.py` sprawdza każde przejście
- [x] 2.4 Wyszukiwanie w całym dokumencie; `test_ui.py` sprawdza trafienie w innym rozdziale i brak trafień
- [x] 2.5 Zakładki: dodanie, usunięcie, lista, skok; `test_ui.py` sprawdza trwałość po ponownym otwarciu

## 3. Interfejs

- [x] 3.1 Widok startowy z historią, usuwaniem i komunikatem błędu; `test_ui.py` sprawdza brakujący plik i usuwanie
- [x] 3.2 Motywy, wielkość tekstu, menu, skróty i F1, pełny ekran; zrzuty wszystkich motywów obejrzane i zgodne z makietą
- [x] 3.3 README ze skrótami i instalacją; opisane polecenia działają

## 4. Integracja

- [x] 4.1 `install.sh` z wpisem `.desktop` i ikoną; domyślne programy bez zmian po zwykłej instalacji
- [x] 4.2 Pomiar startu: mediana z pięciu uruchomień do 400 ms dla MD i EPUB
- [x] 4.3 Próba na prawdziwej książce i `openspec validate --strict` bez błędów

## 5. Przypisy

- [x] 5.1 Przypisy EPUB w dymku, także z innego rozdziału; `test_ui.py przypisy` sprawdza treść, brak przewinięcia i zamykanie

## 6. Zakładki i menu

- [x] 6.1 Ikony listy, dodawania i istniejącej zakładki; obejrzane na zrzutach
- [x] 6.2 Menu kontekstowe zaznaczenia bez przechwytywania klawiatury; `test_ui.py menu` i próba chwytu X11
- [x] 6.3 Wstecz i dalej klawiaturą i bocznymi przyciskami myszy; `test_ui.py nawigacja` wysyła zdarzenia przycisków 8 i 9
- [x] 6.4 Zapamiętany pełny ekran i maksymalizacja; `test_ui.py okno`

## 7. Ciągła książka, wyszukiwarki, czcionka

- [x] 7.1 Cała książka jako jeden przewijany tekst; `test_ui.py nawigacja` i `pozycja` sprawdzają brak przerw, style, spis i stałe miejsce przy doczytywaniu
- [x] 7.2 Wyszukiwanie zaznaczenia w Google, Wikipedii, YouTube i Google Maps; `test_ui.py menu` sprawdza adresy
- [x] 7.3 Wybór kroju i rozmiaru czcionki; `test_ui.py czcionka` sprawdza zmianę, miejsce czytania, zapis i powrót do domyślnej
- [x] 7.4 Zapamiętany panel boczny; `test_ui.py pozycja`
- [x] 7.5 Podświetlenie wiersza pod kursorem; `test_ui.py wiersz` i zrzuty trzech motywów
- [x] 7.6 Podgląd kroju po najechaniu; `test_ui.py czcionka` sprawdza podgląd, cofnięcie i miejsce czytania
- [x] 7.7 Szerokość kolumny: przeciąganie brzegu, menu, skróty, zapis; `test_ui.py kolumna`
- [x] 7.8 Otwieranie adresu URL z historią, odnośnikami względnymi i błędami; `test_ui.py adres` i próba na GitHub i Project Gutenberg
- [x] 7.9 Ctrl i kółko myszy zmieniają rozmiar czcionki; `test_ui.py czcionka`
- [x] 7.10 Zakładki wszystkich dokumentów w akordeonie; `test_ui.py akordeon`
- [x] 7.11 Instalacja przez `curl … | bash`; próba w tymczasowym katalogu domowym: instalacja, aktualizacja, `--default`, `--remove`
- [x] 7.12 Wysyłanie na Boox: logowanie, pęk kluczy, błędy; `test_ui.py wysylka` na udawanym serwerze, `test.py` sprawdza podpis
- [x] 7.13 Próba wysyłki na prawdziwe konto i czytnik
