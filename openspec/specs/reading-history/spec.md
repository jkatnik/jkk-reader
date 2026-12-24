# reading-history Specification

## Purpose
Pamiętanie, co i gdzie użytkownik czytał, aby mógł wrócić do lektury jednym kliknięciem.

## Requirements

### Requirement: Lista ostatnio otwieranych
Program uruchomiony bez pliku SHALL pokazywać listę ostatnio otwieranych dokumentów od najnowszego, z tytułem, położeniem i postępem czytania.

#### Scenario: Otwarcie z historii
- **WHEN** użytkownik uruchamia program bez pliku i wybiera pozycję z listy
- **THEN** dokument otwiera się w miejscu, w którym czytanie zostało przerwane

#### Scenario: Plik zniknął
- **WHEN** plik z listy już nie istnieje
- **THEN** pozycja jest oznaczona jako niedostępna i nadal można ją usunąć

#### Scenario: Pusta historia
- **WHEN** żaden dokument nie był jeszcze otwierany
- **THEN** okno zachęca do otwarcia pliku

### Requirement: Historia w panelu bocznym
W trakcie czytania lista ostatnio otwieranych SHALL być kartą panelu bocznego, obok spisu treści i zakładek, dostępną z ikonki na pasku i z klawiatury. Wybrany dokument SHALL otwierać się w tym samym oknie, chyba że jest już otwarty w innym.

#### Scenario: Podgląd historii
- **WHEN** użytkownik w trakcie czytania otwiera i zamyka kartę historii
- **THEN** czytany dokument pozostaje widoczny, w tym samym miejscu

#### Scenario: Niedostępny plik
- **WHEN** użytkownik wybiera z karty historii plik, którego nie da się otworzyć
- **THEN** pojawia się komunikat, a czytany dokument pozostaje otwarty

### Requirement: Zapamiętana pozycja
Program SHALL zapamiętywać pozycję czytania każdego dokumentu i przywracać ją przy ponownym otwarciu, także po zmianie rozmiaru okna lub tekstu.

#### Scenario: Ponowne otwarcie
- **WHEN** użytkownik zamyka dokument w połowie rozdziału i otwiera go ponownie
- **THEN** u góry okna jest ten sam akapit

#### Scenario: Nagłe zakończenie
- **WHEN** program zostaje przerwany bez zamknięcia okna
- **THEN** po ponownym otwarciu pozycja różni się najwyżej o ostatnie kilka sekund czytania

### Requirement: Usuwanie z historii
Program SHALL pozwalać usunąć dokument z historii wraz z pozycją i zakładkami, nie usuwając pliku.

#### Scenario: Dokument z zakładkami
- **WHEN** użytkownik usuwa z historii dokument, który ma zakładki
- **THEN** program prosi o potwierdzenie przed ich usunięciem

### Requirement: Trwałość danych
Program MUST NOT tracić zapisanej historii i zakładek z powodu przerwanego zapisu lub uszkodzonego pliku stanu.

#### Scenario: Uszkodzony plik stanu
- **WHEN** pliku stanu nie da się odczytać
- **THEN** program startuje z pustą historią, a uszkodzony plik zachowuje pod inną nazwą
