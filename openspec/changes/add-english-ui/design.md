# Design

## Context

Teksty są wpisane na sztywno po polsku, część w stałych liczonych przy imporcie, zanim znane są ustawienia. Program działa wprost z katalogu repozytorium, bez kroku budowania. Motywacja: proposal.md.

## Goals / Non-Goals

**Goals:** brak tekstu, który po cichu zostaje po polsku; brak kosztu przy starcie; czytelne polskie teksty w kodzie.

**Non-Goals:** infrastruktura na wiele języków i liczbę mnogą.

## Decisions

- **Słownik polski → angielski w jednym module** i funkcja `tr()`; kluczem jest polski tekst z kodu. Gettext wymaga kompilowania i trzymania plików `.mo`; przy dwóch językach nie daje nic w zamian. Przy trzecim języku warto do niego wrócić.
- **Tłumaczenie przy użyciu, nie przy imporcie.** Stałe (motywy, skróty, serwery Boox) trzymają polski tekst, a `tr()` działa w chwili pokazania, więc zmiana języka nie wymaga restartu.
- **Język systemu z `GLib.get_language_names()`**: pierwszy z listy, który program zna; gdy żadnego, angielski. To ta sama kolejność, której używa GTK.
- **Adresy wyszukiwarek są w tym samym słowniku** co teksty.
- **Zmiana języka otwiera okna na nowo** w tym samym miejscu ekranu i dokumentu. Podmienianie tekstów w istniejących widżetach wymagałoby rejestru wszystkich etykiet. Przerwane pobieranie rusza od nowa, a wynik trwającej wysyłki na Boox trafia do nowego okna.
- **Nazwa pliku `dokument` w pamięci podręcznej nie jest tłumaczona**, bo ścieżka kopii identyfikuje dokument w historii.
- **Kompletność pilnują dwa testy**: statyczny (każdy tekst z kodu ma tłumaczenie z tymi samymi wstawkami) i okienkowy (w angielskim oknie nie ma polskich tekstów).

## Risks / Trade-offs

- [Zmiana języka zamyka trwające wyszukiwanie] → rzadka czynność; miejsce czytania i „wstecz” zostają.
- [Brakujące tłumaczenie] → pokazuje się polski tekst, program działa dalej; wykrywa to test.
- [Dwa pliki README się rozjadą] → wzajemne odnośniki na górze i ten sam układ rozdziałów.
