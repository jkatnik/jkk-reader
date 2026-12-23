# document-viewing Specification

## Purpose
Otwieranie i bezpieczne wyświetlanie plików Markdown i EPUB w trybie tylko do odczytu.

## Requirements

### Requirement: Otwieranie dokumentów
Program SHALL otwierać pliki Markdown (`.md`, `.markdown`) i EPUB podane w wierszu poleceń, wybrane w oknie wyboru pliku lub otwarte z menedżera plików.

#### Scenario: Plik z wiersza poleceń
- **WHEN** użytkownik uruchamia `jkk-reader książka.epub`
- **THEN** otwiera się okno z treścią książki i jej tytułem na pasku

#### Scenario: Program już działa
- **WHEN** użytkownik otwiera drugi plik, a program jest uruchomiony
- **THEN** plik otwiera się w nowym oknie działającego programu

#### Scenario: Ten sam plik drugi raz
- **WHEN** użytkownik otwiera plik, który ma już otwarte okno
- **THEN** program pokazuje istniejące okno zamiast tworzyć drugie

### Requirement: Wyświetlanie Markdown
Program SHALL wyświetlać Markdown zgodny z CommonMark oraz tabele, listy zadań, przekreślenia i lokalne obrazy; nagłówek YAML na początku pliku SHALL być pominięty.

#### Scenario: Tabela i lista zadań
- **WHEN** plik zawiera tabelę i listę zadań
- **THEN** tabela ma wiersze i kolumny, a zadania pola zaznaczone zgodnie z treścią

#### Scenario: Obraz względny
- **WHEN** plik odwołuje się do obrazu ścieżką względną
- **THEN** obraz jest wyświetlony i dopasowany do szerokości tekstu

### Requirement: Wyświetlanie EPUB
Program SHALL wyświetlać rozdziały EPUB 2 i EPUB 3 w kolejności książki, z zachowaniem stylów, obrazów i osadzonych fontów.

#### Scenario: Książka z własnym fontem
- **WHEN** książka zawiera osadzony font i obrazy
- **THEN** rozdział używa tego fontu, a obrazy są widoczne

### Requirement: Tylko odczyt
Program MUST NOT modyfikować otwieranych dokumentów.

#### Scenario: Czytanie i zakładki
- **WHEN** użytkownik czyta dokument, dodaje zakładki i zamyka okno
- **THEN** zawartość pliku pozostaje bajt w bajt taka sama

### Requirement: Izolacja treści
Program MUST NOT wykonywać skryptów zawartych w dokumencie ani pobierać na jego potrzeby zasobów z sieci.

#### Scenario: Dokument ze skryptem i zdalnym obrazem
- **WHEN** dokument zawiera skrypt, zdalny obraz i zdalny arkusz stylów
- **THEN** skrypt się nie wykonuje, a program nie wysyła żadnego żądania sieciowego

### Requirement: Odnośniki
Program SHALL otwierać odnośniki wewnętrzne w tym samym oknie, odnośniki do lokalnych plików Markdown i EPUB w czytniku, a adresy `http`, `https` i `mailto` w domyślnym programie systemu, wyłącznie po kliknięciu.

#### Scenario: Odnośnik do innego rozdziału
- **WHEN** użytkownik klika odnośnik prowadzący w inne miejsce książki
- **THEN** okno pokazuje to miejsce

#### Scenario: Adres internetowy
- **WHEN** użytkownik klika adres `https`
- **THEN** adres otwiera się w domyślnej przeglądarce, a dokument pozostaje na miejscu

### Requirement: Przypisy w dymku
Program SHALL pokazywać treść przypisu EPUB w dymku przy odnośniku, bez zmiany miejsca czytania, także gdy przypis jest w innym rozdziale. Dymek SHALL zamykać się klawiszem Esc, kliknięciem obok lub przewinięciem.

#### Scenario: Kliknięcie znaku przypisu
- **WHEN** użytkownik klika znak przypisu w tekście
- **THEN** obok pojawia się dymek z treścią przypisu, a tekst się nie przewija

#### Scenario: Zamknięcie
- **WHEN** dymek jest otwarty, a użytkownik naciska Esc
- **THEN** dymek znika, a miejsce czytania pozostaje bez zmian

### Requirement: Czytelne błędy
Program SHALL wyświetlić zrozumiały komunikat, gdy pliku nie da się otworzyć, i działać dalej.

#### Scenario: Plik uszkodzony lub nieistniejący
- **WHEN** plik nie istnieje, jest uszkodzony lub ma nieobsługiwany format
- **THEN** okno pokazuje przyczynę i pozwala wybrać inny plik

#### Scenario: Książka z DRM
- **WHEN** treść książki jest zaszyfrowana
- **THEN** okno informuje, że książka jest zabezpieczona DRM

### Requirement: Otwieranie adresu URL
Program SHALL otwierać plik Markdown lub EPUB spod adresu http lub https podanego w wierszu poleceń albo w oknie programu. Sieci SHALL używać tylko na wyraźne żądanie użytkownika; sam dokument nadal MUST NOT mieć do niej dostępu.

#### Scenario: Plik z sieci
- **WHEN** użytkownik podaje adres pliku Markdown lub EPUB, także adres strony tego pliku w GitHub
- **THEN** program pobiera go i pokazuje, a w historii zapisuje pod tym adresem

#### Scenario: Odnośnik względny
- **WHEN** użytkownik klika w takim dokumencie odnośnik względny do pliku Markdown
- **THEN** otwiera się plik spod adresu policzonego względem adresu dokumentu

#### Scenario: Adres bez dokumentu
- **WHEN** adres prowadzi do strony WWW, nie istnieje lub nie odpowiada
- **THEN** okno pokazuje przyczynę

### Requirement: Wysyłanie na czytnik Boox
Program SHALL wysyłać otwarty plik na czytnik Boox przez usługę send2boox, po zalogowaniu kodem z e-maila lub SMS-a. Token logowania MUST być przechowywany w systemowym pęku kluczy, a nie w pliku.

#### Scenario: Pierwsza wysyłka
- **WHEN** użytkownik wybiera „Wyślij na Boox” i nie jest zalogowany
- **THEN** program prosi o e-mail albo telefon i kod, a po zalogowaniu wysyła plik i potwierdza to komunikatem

#### Scenario: Trwająca operacja
- **WHEN** program wysyła kod, loguje lub przesyła plik
- **THEN** pokazuje kręciołek z opisem, a przycisk i pola logowania są zablokowane do końca operacji

#### Scenario: Nieudane logowanie
- **WHEN** serwer nie uznaje kodu albo nie zna numeru telefonu
- **THEN** okno logowania pokazuje przyczynę wyróżnionym tekstem i nie zakłada nowego konta

#### Scenario: Wygasła sesja
- **WHEN** serwer odrzuca token
- **THEN** program prosi o ponowne zalogowanie, a potem wysyła plik

#### Scenario: Konto bez czytnika
- **WHEN** do konta na wybranym serwerze nie jest przypisany żaden czytnik
- **THEN** program mówi o tym przed przesłaniem pliku i pozwala wybrać inne konto lub serwer

#### Scenario: Błąd wysyłki
- **WHEN** serwer nie odpowiada lub zwraca błąd
- **THEN** okno pokazuje przyczynę, a dokument pozostaje otwarty
- **AND** ikonka obok komunikatu kopiuje do schowka szczegóły błędu, bez danych logowania
