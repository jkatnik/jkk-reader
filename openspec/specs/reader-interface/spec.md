# reader-interface Specification

## Purpose
Kompaktowy, nowoczesny interfejs, który startuje szybko i oddaje miejsce treści.

## Requirements

### Requirement: Kompaktowe okno
Okno SHALL składać się z jednego paska o wysokości do 40 px i treści; panel boczny i pole wyszukiwania SHALL być ukryte, dopóki użytkownik ich nie wywoła.

#### Scenario: Otwarty dokument
- **WHEN** dokument zostaje otwarty
- **THEN** widoczny jest tylko pasek i tekst, bez paska menu, narzędzi i stanu

#### Scenario: Pełny ekran
- **WHEN** użytkownik naciska F11
- **THEN** treść zajmuje cały ekran bez paska i panelu bocznego

#### Scenario: Powrót z pełnego ekranu
- **WHEN** użytkownik wychodzi z pełnego ekranu, a wcześniej miał otwarty panel boczny
- **THEN** panel wraca na tej samej karcie i o tej samej szerokości

### Requirement: Zapamiętany tryb okna
Program SHALL zapamiętywać, czy okno było na pełnym ekranie lub zmaksymalizowane, i otwierać się w tym samym trybie.

#### Scenario: Zamknięcie na pełnym ekranie
- **WHEN** użytkownik zamyka czytnik na pełnym ekranie i otwiera go ponownie
- **THEN** okno otwiera się na pełnym ekranie, a F11 przywraca zwykły rozmiar

### Requirement: Zapamiętany panel boczny
Program SHALL zapamiętywać, czy panel boczny był widoczny i na której karcie, i przywracać go przy otwarciu dokumentu.

#### Scenario: Ponowne uruchomienie
- **WHEN** użytkownik zamyka czytnik z otwartym spisem treści i uruchamia go ponownie
- **THEN** dokument otwiera się ze spisem treści w panelu

### Requirement: Szerokość panelu bocznego
Program SHALL pozwalać zmieniać szerokość panelu przeciąganiem jego brzegu i zapamiętywać ją po ponownym uruchomieniu.

#### Scenario: Przeciągnięcie brzegu panelu
- **WHEN** użytkownik przeciąga brzeg panelu
- **THEN** panel zmienia szerokość na bieżąco, a u góry okna pozostaje ten sam akapit

### Requirement: Wiersz pod kursorem
Program SHALL delikatnie podświetlać wiersz tekstu pod kursorem myszy, bez zmiany układu tekstu.

#### Scenario: Ruch myszy po tekście
- **WHEN** użytkownik przesuwa kursor na inny wiersz
- **THEN** podświetlenie płynnie gaśnie na starym wierszu i pojawia się na nowym, a poza tekstem znika

### Requirement: Czytelny skład
Tekst SHALL domyślnie mieć ograniczoną szerokość wiersza i być wyśrodkowany w szerokim oknie.

#### Scenario: Szerokie okno
- **WHEN** okno jest zmaksymalizowane
- **THEN** wiersz nie przekracza około 75 znaków, a marginesy są równe

### Requirement: Szerokość kolumny
Program SHALL pozwalać zmieniać szerokość kolumny przeciąganiem jej brzegu, w menu i z klawiatury, zachowując miejsce czytania i zapamiętując ustawienie po ponownym uruchomieniu.

#### Scenario: Przeciągnięcie brzegu
- **WHEN** użytkownik przeciąga jeden z brzegów kolumny
- **THEN** oba brzegi rozsuwają się lub zsuwają symetrycznie, a tekst układa się na bieżąco

#### Scenario: Szerokość domyślna
- **WHEN** użytkownik klika brzeg dwukrotnie
- **THEN** wraca szerokość domyślna

### Requirement: Motywy
Program SHALL oferować motywy jasny, ciemny i sepia dla okna i treści obu formatów; wybór SHALL być zapamiętany, a przed pierwszym wyborem zgodny z systemem.

#### Scenario: Zmiana motywu
- **WHEN** użytkownik wybiera motyw ciemny
- **THEN** pasek, panel i treść zmieniają kolory od razu, także po ponownym uruchomieniu

#### Scenario: Książka z własnymi kolorami
- **WHEN** książka narzuca czarny tekst, a motyw jest ciemny
- **THEN** tekst pozostaje czytelny

### Requirement: Czcionka
Program SHALL pozwalać wybrać w menu krój czcionki i jej rozmiar w pikselach dla obu formatów, zachowując miejsce czytania i zapamiętując ustawienie. Lista SHALL zawierać zainstalowane kroje z polskimi znakami. Domyślnie SHALL obowiązywać czcionka wydawcy książki.

#### Scenario: Powiększenie
- **WHEN** użytkownik naciska Ctrl i plus albo z wciśniętym Ctrl kręci kółkiem myszy w górę
- **THEN** tekst rośnie, a u góry okna pozostaje ten sam akapit

#### Scenario: Wybór kroju
- **WHEN** użytkownik wybiera krój z listy
- **THEN** tekst zmienia się od razu, także w książce z własną czcionką, a kod zachowuje krój maszynowy

#### Scenario: Podgląd kroju
- **WHEN** użytkownik najeżdża na krój na liście, ale go nie klika
- **THEN** dokument pokazuje się tym krojem, a po zjechaniu z listy lub zamknięciu menu wraca do wybranego

#### Scenario: Powrót do domyślnej
- **WHEN** użytkownik wybiera „Domyślna”
- **THEN** wraca czcionka wydawcy książki

### Requirement: Obsługa klawiaturą
Wszystkie funkcje SHALL być dostępne z klawiatury, a program SHALL pokazywać listę skrótów.

#### Scenario: Lista skrótów
- **WHEN** użytkownik naciska F1
- **THEN** pojawia się lista skrótów

### Requirement: Menu kontekstowe
Program SHALL pokazywać na zaznaczonym tekście menu z kopiowaniem, dodaniem zakładki oraz wyszukaniem w Google (google.pl), polskiej Wikipedii, YouTube i Google Maps. Otwarte menu MUST NOT blokować globalnych skrótów systemu.

#### Scenario: Wyszukiwanie zaznaczenia
- **WHEN** użytkownik wybiera jeden z serwisów, np. „Wyszukaj w Wikipedii”
- **THEN** domyślna przeglądarka otwiera w nim wyniki dla zaznaczonego tekstu

#### Scenario: Zrzut ekranu z otwartym menu
- **WHEN** menu jest otwarte, a użytkownik naciska Print Screen
- **THEN** działa systemowy skrót zrzutu ekranu

### Requirement: Pytanie do asystenta AI
Menu kontekstowe SHALL pozwalać zapytać o zaznaczony tekst domyślnego asystenta AI przez schemat `ai:`, przekazując tytuł, autora, rozdział, zaznaczenie i jego najbliższe otoczenie. Program MUST NOT przekazywać całego dokumentu, ścieżki pliku ani adresu, z którego pochodzi. Bez programu obsługującego `ai:` pozycji SHALL nie być w menu.

#### Scenario: Pytanie o słowo
- **WHEN** użytkownik zaznacza słowo i wybiera „Zapytaj AI”
- **THEN** otwiera się asystent z prośbą o wyjaśnienie i kontekstem, a użytkownik sam zatwierdza wysłanie

#### Scenario: Zaznaczenie w przypisie
- **WHEN** zaznaczony tekst jest w dymku przypisu
- **THEN** kontekst zawiera cały przypis i miejsce w tekście, z którego prowadzi

### Requirement: Szybki start
Program SHALL pokazać treść pliku Markdown do 200 KB lub rozdziału książki EPUB w medianie do 400 ms od uruchomienia, przy plikach systemowych w pamięci podręcznej, na komputerze docelowym.

#### Scenario: Pomiar startu
- **WHEN** program jest uruchamiany pięć razy z tym samym dokumentem
- **THEN** mediana czasu do wyświetlenia treści nie przekracza 400 ms

### Requirement: Integracja z pulpitem
Instalacja SHALL dodawać program do menu i do listy „Otwórz za pomocą” dla Markdown i EPUB, a programem domyślnym SHALL czynić go tylko na wyraźne żądanie.

#### Scenario: Zwykła instalacja
- **WHEN** użytkownik uruchamia instalację bez dodatkowych opcji
- **THEN** czytnik jest w menu, a dotychczasowe programy domyślne pozostają bez zmian
