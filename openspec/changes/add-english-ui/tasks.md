# Tasks

## 1. Przygotowanie

- [x] 1.1 Commit „Zapytaj AI” na gałęzi `historia-w-panelu`; `git show --stat` pokazuje tylko tę zmianę

## 2. Tłumaczenie programu

- [x] 2.1 Moduł ze słownikiem, `tr()` i wykrywaniem języka systemu; `test.py` sprawdza polski, angielski, niemiecki i listę z kilkoma językami
- [x] 2.2 Wszystkie teksty programu przez `tr()`, razem z wyszukiwarkami i pytaniem do AI; `test.py` sprawdza, że każdy tekst ma tłumaczenie z tymi samymi wstawkami
- [x] 2.3 Przełącznik w menu działający od razu i zapamiętywany; `test_ui.py jezyk` sprawdza brak polskich tekstów w angielskim oknie, to samo miejsce czytania i stan po ponownym uruchomieniu
- [x] 2.4 Istniejące testy biegną po polsku niezależnie od języka systemu; całe `test.py` i `test_ui.py` przechodzą

## 3. Instalacja i dokumentacja

- [x] 3.1 `install.sh` i `jkk-reader.desktop` w dwóch językach; próba w tymczasowym katalogu domowym w obu językach i `desktop-file-validate`
- [x] 3.2 `README.md` po angielsku ze zrzutem angielskiego okna i `README.pl.md` po polsku, z odnośnikami; oba mają te same rozdziały

## 4. Całość

- [x] 4.1 Zrzuty angielskiego okna, menu i listy skrótów obejrzane: nic się nie ucina; `openspec validate --strict` bez błędów
- [x] 4.2 Mediana startu z pięciu uruchomień nadal do 400 ms
