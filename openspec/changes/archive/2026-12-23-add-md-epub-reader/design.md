# Design

## Context

Motywacja: `proposal.md`, sekcja Why. Komputer docelowy: Linux Mint 22.3, Cinnamon, X11. Zmierzone na nim (ciepły cache, od startu procesu do treści): GTK 3 z polem tekstowym ok. 170–215 ms, GTK 3 + WebKitGTK 4.1 ok. 260–280 ms, GTK 4 + libadwaita ok. 640–720 ms. Import PyGObject z GTK i WebKitem to ok. 60 ms.

## Goals / Non-Goals

**Goals:**
- Start do 400 ms bez procesu rezydentnego.
- Zero instalowanych pakietów i zero kompilacji.
- Jeden mechanizm wyświetlania dla obu formatów.

**Non-Goals:**
- Przenośność poza dystrybucje z PyGObject, WebKitGTK 4.1 i libmd4c.
- Wtyczki, konfigurowalne skróty, własne motywy.

## Decisions

### Python + GTK 3 + WebKitGTK 4.1
EPUB to HTML z CSS i fontami, więc silnik WWW jest nieunikniony; WebKitGTK jest już w systemie. Cinnamon wymaga Pythona i PyGObject, więc nie jest to dodatkowe środowisko.
- C/Rust: zysk najwyżej ok. 60 ms, koszt to pakiety `-dev` i kompilacja.
- GTK 4 + libadwaita: ponad dwa razy wolniejszy start.
- Chrome `--app` + Node: serwer w tle, port i token do pilnowania, Node tylko z nvm, historia i rozszerzenia przeglądarki.

Program uruchamia `/usr/bin/python3`, a nie `env python3`: omija pyenv, co oszczędza ok. 25–40 ms i gwarantuje dostęp do PyGObject. Skrypt startowy jest minimalny, reszta to moduły, dzięki czemu działa cache bajtkodu.

### Własny schemat `reader://`
Każdy dokument ma host (`reader://d1/...`), a ścieżka to nazwa w archiwum EPUB lub ścieżka pliku. Odnośniki względne działają bez przepisywania HTML, a rozdziały i obrazy są czytane z ZIP-a dopiero na żądanie, bez rozpakowywania na dysk.

### Markdown przez libmd4c i ctypes
Parser SAX: 100 KB gęstego Markdownu w ok. 16 ms. Generowanie HTML jest po naszej stronie. Alternatywy: libcmark (bez tabel), python3-markdown (wolniejszy, niezgodny z CommonMark). Wersja 0.4.8 nie rozpoznaje tabel z krótkim separatorem (`|-|-|`), więc jest on wydłużany przed parsowaniem, poza blokami kodu.

### Izolacja treści
Trzy niezależne warstwy: `enable-javascript-markup = false` (skrypty dokumentu nie działają, skrypt czytnika tak), nagłówek CSP dopuszczający tylko `reader:` i `data:`, oraz proxy sieciowe wskazujące martwy port. Nawigację wykonuje wyłącznie program; każde inne przejście jest odrzucane. Z dysku dla Markdown serwowane są tylko obrazy.

### Pozycja jako blok tekstu, nie piksele
Pozycja to: ścieżka rozdziału, numer bloku (akapit, nagłówek, element listy) u góry okna i ułamek jego wysokości. Przeżywa zmianę szerokości, fontu i wielkości tekstu. `ResizeObserver` przywraca miejsce po każdej zmianie układu. Tej samej postaci używają zakładki i stos powrotu. Po edycji pliku Markdown numer może się przesunąć; to akceptowane.

### Stan w jednym pliku JSON
`~/.local/state/jkk-reader/state.json`, kluczem jest bezwzględna ścieżka dokumentu. Zapis przez plik tymczasowy i `os.replace`, 2 s po zmianie oraz przy zamknięciu. `Gtk.Application` gwarantuje jeden proces, więc nie ma wyścigów o plik. SQLite byłby zbędny przy tej ilości danych.

### Książka jako ciąg ramek
Podział EPUB na pliki rzadko pokrywa się z rozdziałami, więc strona-powłoka układa pliki jeden pod drugim: każdy w ramce o wysokości treści, bez własnego przewijania. Style plików się nie mieszają, a odnośniki względne działają bez zmian. Wklejenie wszystkiego do jednej strony odpadło: wymagałoby przepisywania CSS i identyfikatorów. Sąsiednie pliki ładują się od razu, reszta w tle, jeśli HTML książki ma do 3 MB; zmiana wysokości nad oknem jest wyrównywana przewinięciem. Następstwa:
- `vh` w ramce zależałoby od jej wysokości, więc Python zamienia je na zmienną `--jkk-vh`.
- Ramki nie przekazują klawiszy przewijania, więc obsługuje je skrypt czytnika.
- CSP blokuje w ramce adresy zewnętrzne, zanim zobaczy je program, więc każde kliknięcie odnośnika skrypt zgłasza Pythonowi.

### Czcionka
Krój narzuca arkusz użytkownika z `!important` na wszystkich elementach poza kodem, wzorami i rysunkami, bo książki ustawiają czcionki także na akapitach. Rozmiar to `zoom_level` z samym tekstem, więc proporcje nagłówków zostają. Lista pochodzi z Pango: tylko kroje z polskimi znakami, bez maszynowych; powstaje przy pierwszym otwarciu, żeby nie spowalniać startu.

### Wyszukiwanie
Python wskazuje pliki książki zawierające tekst, a skrypt czytnika znajduje w nich trafienia i podświetla je przez CSS Custom Highlight API. `FindController` z WebKita odpadł: zawsze podświetla na żółto, więc jasny tekst w motywie ciemnym był nieczytelny.

### Przypisy
Za przypis uznawany jest odnośnik oznaczony `noteref`, a w książkach bez oznaczeń indeks górny, numer lub gwiazdka wewnątrz akapitu. Dymek buduje skrypt czytnika z kopii elementu docelowego, bez odnośnika powrotnego. Jeśli przypis jest w niewczytanym jeszcze pliku, skrypt najpierw go ładuje. Gdy celu nie ma, zostaje zwykłe przejście.

### Menu kontekstowe w nakładce
Menu WebKita to `Gtk.Menu`, które w X11 przechwytuje klawiaturę, więc Cinnamon nie dostaje Print Screen. Własne menu jest zwykłym widżetem w `Gtk.Overlay` i chwytu nie zakłada (sprawdzone próbą `XGrabKeyboard` z drugiego połączenia). `Gtk.Popover` też nie, ale na X11 zasłania pas tekstu wokół siebie.

### Adresy URL
Pobiera je libsoup, który i tak jest wczytany, do `~/.cache/jkk-reader/<skrót adresu>/`; dalej to zwykły plik, więc izolacja się nie zmienia. Ścieżka zależy tylko od adresu, więc miejsce czytania i zakładki zostają po ponownym pobraniu. Limit 200 MB. Obrazy względne z sieci się nie pokazują, tak jak każde inne zdalne.

### Wysyłanie na Boox
send2boox nie ma oficjalnego API; kolejność jest taka jak na stronie eur.boox.com: `users/me`, `users/getDevice`, `config/buckets`, `config/stss`, jeden `PUT` do Aliyun OSS z podpisem w wersji 1, wpis w `/neocloud/` i `push/saveAndPush`. Bez przypisanego czytnika serwer odpowiada tylko „500 Push error”, więc program sprawdza to przed przesłaniem pliku. Nieudane zgłoszenie usuwa wpis. Wystarcza biblioteka standardowa, w osobnym wątku. Moduł ładuje się dopiero przy wysyłce, żeby nie spowalniać startu. Przekierowania są wyłączone, bo zaniosłyby token pod inny adres. Token trzyma libsecret; bez niego wysyłka jest niedostępna, a nie zapisuje tokenu w pliku.

### Szerokość kolumny
Zmienna CSS `--jkk-col` mnoży domyślne 64 znaki, więc zmiana nie wymaga wymiany arkusza. Podczas przeciągania przelicza się tylko widoczna część książki, reszta po puszczeniu.

### Interfejs
Makieta: `mockup.svg`. Pasek to `Gtk.HeaderBar` z tytułem, więc nie ma osobnej belki okna. Widok startowy jest z widżetów GTK, bez uruchamiania WebKita. Kolory okna i treści pochodzą z jednej tabeli motywów. Jedna tabela skrótów zasila obsługę klawiszy i okno F1.

## Risks / Trade-offs

- [Pamięć: ponad 130 MB plus procesy pomocnicze WebKita] → model pamięci podręcznej „przeglądarka dokumentów”; reszta akceptowana.
- [Złośliwy EPUB: bomba ZIP] → limit rozmiaru pojedynczego zasobu.
- [Błąd w WebKicie wykorzystany przez dokument] → brak skryptów i sieci; aktualizacje WebKita z systemu.
- [Układ struktur libmd4c zadeklarowany ręcznie] → test sprawdza wynik dla każdej używanej struktury.
- [Zdalne obrazy, np. plakietki w README, nie są widoczne] → świadoma cena izolacji; widoczny jest tekst alternatywny.
- [Duży Markdown: 1 MB otwiera się ok. 570 ms, z czego większość to układ strony w WebKicie] → limit czasu startu dotyczy plików do 200 KB.
- [Zaznaczenie nie przechodzi przez granicę pliku książki] → akceptowane, cena ramek.
- [Przeniesienie pliku gubi historię] → akceptowane.

## Migration Plan

`install.sh` tworzy dowiązanie, wpis `.desktop` i ikonę; `install.sh --default` dodatkowo ustawia program jako domyślny. Uruchomiony przez `curl … | bash` najpierw pobiera archiwum gałęzi `main` do `~/.local/share/jkk-reader`. Wycofanie: `install.sh --remove`.
