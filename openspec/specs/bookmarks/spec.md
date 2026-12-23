# bookmarks Specification

## Purpose
Oznaczanie miejsc w dokumencie, do których użytkownik chce później wrócić.

## Requirements

### Requirement: Dodawanie i usuwanie zakładki
Program SHALL dodawać zakładkę w bieżącym miejscu jednym skrótem lub przyciskiem, a ponowne użycie w tym samym miejscu SHALL ją usuwać.

#### Scenario: Dodanie
- **WHEN** użytkownik naciska Ctrl+D
- **THEN** zakładka pojawia się na liście, a przycisk na pasku pokazuje stan zaznaczony

#### Scenario: Usunięcie
- **WHEN** użytkownik naciska Ctrl+D w miejscu z zakładką
- **THEN** zakładka znika z listy

### Requirement: Zakładka z zaznaczenia
Program SHALL pozwalać dodać zakładkę w miejscu zaznaczonego tekstu z menu kontekstowego, z zaznaczonym tekstem jako opisem.

#### Scenario: Zaznaczony fragment
- **WHEN** użytkownik zaznacza fragment i wybiera „Zakładka w tym miejscu”
- **THEN** zakładka pojawia się na liście z tym fragmentem jako opisem i prowadzi do jego wiersza

### Requirement: Lista zakładek
Program SHALL pokazywać w panelu bocznym zakładki wszystkich dokumentów, pogrupowane pod zwijanymi tytułami, z bieżącym dokumentem na górze i rozwiniętym. Rozwinięta SHALL być najwyżej jedna grupa, a zakładki w niej ułożone w kolejności występowania, z rozdziałem i początkiem oznaczonego tekstu.

#### Scenario: Rozwinięcie innego dokumentu
- **WHEN** użytkownik klika tytuł innego dokumentu
- **THEN** rozwijają się jego zakładki, a poprzednia grupa się zwija

#### Scenario: Zakładka z innego dokumentu
- **WHEN** użytkownik wybiera zakładkę dokumentu, który nie jest otwarty
- **THEN** dokument otwiera się w osobnym oknie w miejscu zakładki, a „wstecz” prowadzi do ostatniego miejsca czytania

#### Scenario: Skok do zakładki
- **WHEN** użytkownik wybiera zakładkę z listy
- **THEN** okno pokazuje oznaczony akapit

#### Scenario: Usunięcie z listy
- **WHEN** użytkownik używa przycisku usuwania przy zakładce
- **THEN** znika tylko ta zakładka

### Requirement: Trwałość zakładek
Zakładki SHALL być dostępne po ponownym otwarciu dokumentu.

#### Scenario: Ponowne uruchomienie
- **WHEN** użytkownik dodaje zakładkę, zamyka program i otwiera dokument ponownie
- **THEN** zakładka jest na liście i prowadzi do tego samego akapitu
