# Spec Delta

## ADDED Requirements

### Requirement: Język interfejsu
Interfejs SHALL być dostępny po polsku i po angielsku. Domyślnie SHALL obowiązywać język systemu, a gdy program go nie zna, angielski. Użytkownik SHALL móc wybrać w menu język systemowy, polski lub angielski.

#### Scenario: Pierwsze uruchomienie w polskim systemie
- **WHEN** językiem systemu jest polski, a użytkownik niczego nie wybierał
- **THEN** interfejs jest po polsku

#### Scenario: Pierwsze uruchomienie w innym systemie
- **WHEN** językiem systemu jest angielski albo język, którego program nie zna
- **THEN** interfejs jest po angielsku, bez polskich tekstów

#### Scenario: Zmiana języka
- **WHEN** użytkownik wybiera w menu inny język
- **THEN** wszystkie okna od razu pokazują go, z tym samym dokumentem w tym samym miejscu, a wybór obowiązuje po ponownym uruchomieniu

## MODIFIED Requirements

### Requirement: Menu kontekstowe
Program SHALL pokazywać na zaznaczonym tekście menu z kopiowaniem, dodaniem zakładki oraz wyszukaniem w Google, Wikipedii, YouTube i Google Maps. Google i Wikipedia SHALL być w wersji zgodnej z językiem interfejsu: google.pl i polska Wikipedia albo google.com i angielska Wikipedia. Otwarte menu MUST NOT blokować globalnych skrótów systemu.

#### Scenario: Wyszukiwanie zaznaczenia
- **WHEN** użytkownik wybiera jeden z serwisów, np. „Wyszukaj w Wikipedii”
- **THEN** domyślna przeglądarka otwiera w nim wyniki dla zaznaczonego tekstu

#### Scenario: Wyszukiwanie po angielsku
- **WHEN** interfejs jest po angielsku, a użytkownik wybiera „Search Wikipedia”
- **THEN** otwiera się angielska Wikipedia

#### Scenario: Zrzut ekranu z otwartym menu
- **WHEN** menu jest otwarte, a użytkownik naciska Print Screen
- **THEN** działa systemowy skrót zrzutu ekranu

### Requirement: Pytanie do asystenta AI
Menu kontekstowe SHALL pozwalać zapytać o zaznaczony tekst domyślnego asystenta AI przez schemat `ai:`, w języku interfejsu, przekazując tytuł, autora, rozdział, zaznaczenie i jego najbliższe otoczenie. Program MUST NOT przekazywać całego dokumentu, ścieżki pliku ani adresu, z którego pochodzi. Bez programu obsługującego `ai:` pozycji SHALL nie być w menu.

#### Scenario: Pytanie o słowo
- **WHEN** użytkownik zaznacza słowo i wybiera „Zapytaj AI”
- **THEN** otwiera się asystent z prośbą o wyjaśnienie i kontekstem, a użytkownik sam zatwierdza wysłanie

#### Scenario: Zaznaczenie w przypisie
- **WHEN** zaznaczony tekst jest w dymku przypisu
- **THEN** kontekst zawiera cały przypis i miejsce w tekście, z którego prowadzi

### Requirement: Integracja z pulpitem
Instalacja SHALL dodawać program do menu i do listy „Otwórz za pomocą” dla Markdown i EPUB, a programem domyślnym SHALL czynić go tylko na wyraźne żądanie. Wpis w menu i komunikaty instalatora SHALL być po polsku w polskim systemie, a w każdym innym po angielsku.

#### Scenario: Zwykła instalacja
- **WHEN** użytkownik uruchamia instalację bez dodatkowych opcji
- **THEN** czytnik jest w menu, a dotychczasowe programy domyślne pozostają bez zmian

#### Scenario: Szukanie pod polską nazwą
- **WHEN** system jest po angielsku, a użytkownik wpisuje w menu „czytnik”
- **THEN** znajduje program „Reader”
