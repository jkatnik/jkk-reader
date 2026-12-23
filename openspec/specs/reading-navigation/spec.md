# reading-navigation Specification

## Purpose
Szybkie poruszanie się po dokumencie: ciągłe przewijanie, spis treści, wyszukiwanie i powrót.

## Requirements

### Requirement: Spis treści
Program SHALL pokazywać spis treści w panelu bocznym: z nagłówków w Markdown i ze spisu książki w EPUB, z zachowaniem zagnieżdżenia i wyróżnieniem bieżącego miejsca.

#### Scenario: Przejście do pozycji
- **WHEN** użytkownik wybiera pozycję spisu
- **THEN** okno pokazuje odpowiadające jej miejsce

#### Scenario: Książka bez spisu
- **WHEN** EPUB nie zawiera spisu treści
- **THEN** panel pokazuje listę rozdziałów w kolejności książki

### Requirement: Ciągłe przewijanie książki
Program SHALL wyświetlać cały EPUB jako jeden ciągły tekst, przewijany w obu kierunkach bez przycisków i bez widocznych granic plików. Skróty Ctrl+Page Down i Ctrl+Page Up SHALL prowadzić do następnej i poprzedniej pozycji spisu treści.

#### Scenario: Przewijanie przez granicę pliku
- **WHEN** użytkownik przewija poza koniec lub początek pliku książki kółkiem albo klawiaturą
- **THEN** tekst płynie dalej do sąsiedniego pliku, a wyróżniona pozycja spisu zmienia się razem z miejscem czytania

#### Scenario: Doczytywanie w tle
- **WHEN** wcześniejsze części książki ładują się nad oknem
- **THEN** tekst przed oczami użytkownika nie przesuwa się

#### Scenario: Skok po spisie
- **WHEN** użytkownik naciska Ctrl+Page Up
- **THEN** okno pokazuje poprzednią pozycję spisu treści, także gdy leży w tym samym pliku

### Requirement: Wyszukiwanie w dokumencie
Program SHALL wyszukiwać tekst w całym dokumencie bez rozróżniania wielkości liter, podświetlać trafienia i przechodzić między nimi w obu kierunkach.

#### Scenario: Trafienie w innym rozdziale
- **WHEN** w bieżącym rozdziale nie ma dalszych trafień, a są w kolejnym
- **THEN** okno przewija się do trafienia w kolejnym rozdziale i je podświetla

#### Scenario: Brak trafień
- **WHEN** tekst nie występuje w dokumencie
- **THEN** pole wyszukiwania sygnalizuje brak wyników, a miejsce czytania się nie zmienia

### Requirement: Powrót do poprzedniego miejsca
Program SHALL pozwalać wrócić do miejsca sprzed skoku wywołanego odnośnikiem, spisem treści, zakładką, wyszukiwaniem lub zmianą rozdziału, a potem przejść ponownie dalej, klawiaturą i bocznymi przyciskami myszy.

#### Scenario: Powrót z przypisu
- **WHEN** użytkownik po kliknięciu odnośnika naciska Alt+Lewo
- **THEN** okno wraca do miejsca, w którym był odnośnik

#### Scenario: Boczne przyciski myszy
- **WHEN** użytkownik po skoku naciska przycisk „wstecz”, a potem „dalej”
- **THEN** okno wraca do miejsca sprzed skoku, a następnie do miejsca po skoku
