"""Język interfejsu: w kodzie są teksty polskie, tr() podaje je po polsku albo po angielsku.

Kompletność słownika sprawdza test.py. Przy trzecim języku lepszy będzie gettext.
"""
from gi.repository import GLib

EN = {
    # okno, podpowiedzi, skróty
    'Czytnik': 'Reader',
    'Jasny': 'Light',
    'Ciemny': 'Dark',
    'Sepia': 'Sepia',
    'Systemowy': 'System',
    'Menu': 'Menu',
    'Spis treści': 'Contents',
    'Zakładki': 'Bookmarks',
    'Historia': 'History',
    'Spis treści (F9)': 'Contents (F9)',
    'Lista zakładek (Ctrl+B)': 'Bookmark list (Ctrl+B)',
    'Historia (Ctrl+H)': 'History (Ctrl+H)',
    'Otwórz (Ctrl+O)': 'Open (Ctrl+O)',
    'Otwórz adres URL (Ctrl+L)': 'Open URL (Ctrl+L)',
    'Wyślij na Boox': 'Send to Boox',
    'Pełny ekran (F11)': 'Full screen (F11)',
    'Znajdź (Ctrl+F)': 'Find (Ctrl+F)',
    'Dodaj zakładkę (Ctrl+D)': 'Add bookmark (Ctrl+D)',
    'Usuń zakładkę (Ctrl+D)': 'Remove bookmark (Ctrl+D)',
    'Usuń zakładkę': 'Remove bookmark',
    'Ctrl+D dodaje zakładkę': 'Press Ctrl+D to add a bookmark',
    '(obraz)': '(image)',
    'Szukaj w dokumencie': 'Search in document',
    'Poprzednie (Shift+F3)': 'Previous (Shift+F3)',
    'Następne (F3)': 'Next (F3)',
    'Zamknij (Esc)': 'Close (Esc)',
    'Otwórz…': 'Open…',
    'Adres URL…': 'URL…',
    'Ostatnio czytane': 'Recently read',
    'Otwórz plik Markdown lub EPUB, a pojawi się tutaj.': 'Open a Markdown or EPUB file and it will show up here.',
    'Otwórz plik': 'Open file',
    'Otwórz adres URL': 'Open URL',
    'Lista zakładek': 'Bookmark list',
    'Dodaj lub usuń zakładkę': 'Add or remove bookmark',
    'Następna pozycja spisu treści': 'Next contents entry',
    'Poprzednia pozycja spisu treści': 'Previous contents entry',
    'Wróć do poprzedniego miejsca': 'Back to previous place',
    'Dalej, po powrocie': 'Forward, after going back',
    'Znajdź': 'Find',
    'Następne trafienie': 'Next match',
    'Poprzednie trafienie': 'Previous match',
    'Większy tekst': 'Larger text',
    'Mniejszy tekst': 'Smaller text',
    'Domyślna wielkość tekstu': 'Default text size',
    'Węższa kolumna': 'Narrower column',
    'Szersza kolumna': 'Wider column',
    'Zmień motyw': 'Change theme',
    'Pełny ekran': 'Full screen',
    'Skróty': 'Shortcuts',
    'Zamknij przypis, wyszukiwanie, pełny ekran lub panel': 'Close footnote, search, full screen or side panel',
    'Zamknij okno': 'Close window',
    'Rozmiar czcionki; kliknięcie przywraca domyślny': 'Font size; click to reset',
    'Szerokość kolumny; kliknięcie przywraca domyślną': 'Column width; click to reset',
    'Kolumna %d%%': 'Column %d%%',
    'Krój czcionki': 'Font',
    'Czcionka domyślna': 'Default font',
    'Domyślna': 'Default',
    'Skróty klawiszowe': 'Keyboard shortcuts',
    'Kopiuj szczegóły błędu': 'Copy error details',
    # menu zaznaczenia; wyszukiwarki w wersji zgodnej z językiem
    'Kopiuj': 'Copy',
    'Zakładka w tym miejscu': 'Bookmark this place',
    'Kopiuj adres odnośnika': 'Copy link address',
    'Wyszukaj w Google': 'Search Google',
    'Wyszukaj w Wikipedii': 'Search Wikipedia',
    'Wyszukaj w YouTube': 'Search YouTube',
    'Wyszukaj w Google Maps': 'Search Google Maps',
    'https://www.google.pl/search?q=': 'https://www.google.com/search?q=',
    'https://pl.wikipedia.org/w/index.php?search=': 'https://en.wikipedia.org/w/index.php?search=',
    'https://www.youtube.com/results?search_query=': 'https://www.youtube.com/results?search_query=',
    'https://www.google.pl/maps/search/?api=1&query=': 'https://www.google.com/maps/search/?api=1&query=',
    'Zapytaj AI': 'Ask AI',
    'Wyjaśnij zaznaczony tekst.': 'Explain the selected text.',
    'Tytuł': 'Title',
    'Autor': 'Author',
    'Rozdział': 'Chapter',
    'Zaznaczony tekst': 'Selected text',
    'Cały przypis': 'Whole footnote',
    'Otoczenie': 'Surrounding text',
    '[zaznaczony tekst]': '[selected text]',
    # otwieranie i historia
    'Otwórz': 'Open',
    'Anuluj': 'Cancel',
    'Usuń': 'Remove',
    'Markdown i EPUB': 'Markdown and EPUB',
    'Adres pliku Markdown lub EPUB': 'Address of a Markdown or EPUB file',
    'Pobieranie: ': 'Downloading: ',
    'Plik niedostępny: ': 'File not available: ',
    'Usuń z historii': 'Remove from history',
    'Usunąć z historii razem z zakładkami?': 'Remove from history together with bookmarks?',
    'Liczba zakładek: %d. Sam plik zostanie na dysku.': 'Bookmarks: %d. The file itself stays on disk.',
    'Nieobsługiwany format. Czytnik otwiera pliki .md i .epub.': 'Unsupported format. Reader opens .md and .epub files.',
    'Plik nie istnieje.': 'The file does not exist.',
    'Brak uprawnień do odczytu pliku.': 'No permission to read the file.',
    'Widok dokumentu nieoczekiwanie się zakończył. Otwórz plik ponownie.': 'The document view stopped unexpectedly. Open the file again.',
    'Brak zasobu: %s': 'Missing resource: %s',
    'Plik EPUB jest uszkodzony.': 'The EPUB file is damaged.',
    'Plik EPUB jest uszkodzony (%s).': 'The EPUB file is damaged (%s).',
    'Książka jest zabezpieczona DRM, nie można jej otworzyć.': 'The book is DRM-protected and cannot be opened.',
    'Książka nie zawiera żadnych rozdziałów.': 'The book has no chapters.',
    'Rozdział %d': 'Chapter %d',
    'Zasób w książce jest zbyt duży: %s': 'A resource in the book is too large: %s',
    'Nie udało się przetworzyć pliku Markdown.': 'Could not process the Markdown file.',
    'Pod tym adresem jest strona WWW, a nie plik Markdown lub EPUB.': 'This address is a web page, not a Markdown or EPUB file.',
    'Pod tym adresem nie ma pliku Markdown ani EPUB.': 'There is no Markdown or EPUB file at this address.',
    'Nieprawidłowy adres.': 'Invalid address.',
    'Serwer odpowiedział: %d %s': 'The server replied: %d %s',
    'Plik jest za duży.': 'The file is too large.',
    'Nie udało się pobrać: %s': 'Download failed: %s',
    'nieznany układ danych': 'unknown data layout',
    'jkk-reader: uszkodzony plik stanu (%s), kopia: %s': 'jkk-reader: damaged state file (%s), copy: %s',
    'jkk-reader: nie udało się zapisać stanu: %s': 'jkk-reader: could not save state: %s',
    # wysyłka na Boox
    'Wysłano. Książka czeka na czytniku w „Push”.': 'Sent. The book is waiting on your device under “Push”.',
    'Wysyłanie na Boox: ': 'Sending to Boox: ',
    'Konto Boox': 'Boox account',
    'E-mail albo telefon konta Boox': 'Email or phone of your Boox account',
    'Kod z e-maila lub SMS-a': 'Code from the email or text message',
    'Wyślij kod': 'Send code',
    'Wpisz e-mail albo telefon.': 'Enter an email or a phone number.',
    'Wpisz kod z e-maila lub SMS-a.': 'Enter the code from the email or text message.',
    'Wysyłanie kodu…': 'Sending code…',
    'Logowanie…': 'Signing in…',
    'Kod wysłany. Wpisz go poniżej.': 'Code sent. Enter it below.',
    'Zaloguj i wyślij plik': 'Sign in and send file',
    'Plik trafi na serwer producenta czytnika. Zaloguj się na to samo konto i serwer, co na czytniku.':
        'The file goes to the device maker’s server. Sign in to the same account and server as on your device.',
    'Europa': 'Europe',
    'USA i pozostałe': 'USA and others',
    'Chiny': 'China',
    'Zły kod. Sprawdź go i wpisz ponownie.': 'Wrong code. Check it and try again.',
    'Kod wygasł. Anuluj i poproś o nowy.': 'The code has expired. Cancel and request a new one.',
    'Za dużo prób. Odczekaj chwilę i spróbuj ponownie.': 'Too many attempts. Wait a moment and try again.',
    'Limit kodów na dziś wyczerpany. Spróbuj jutro.': 'No more codes today. Try again tomorrow.',
    'Na tym serwerze nie ma takiego konta. Wybierz inny serwer.': 'No such account on this server. Choose another server.',
    'Zły format numeru telefonu.': 'Wrong phone number format.',
    'Boox nie obsługuje tu numerów z tego kraju. Zaloguj się e-mailem.':
        'Boox does not support phone numbers from this country here. Sign in with an email.',
    'Nie udało się wysłać SMS-a. Spróbuj później.': 'Could not send the text message. Try again later.',
    'jkk-reader, wysyłka na Boox': 'jkk-reader, sending to Boox',
    'Nieoczekiwana odpowiedź serwera Boox (%s).': 'Unexpected reply from the Boox server (%s).',
    'Brakuje pęku kluczy: sudo apt install gir1.2-secret-1': 'Keyring support is missing: sudo apt install gir1.2-secret-1',
    'Pęk kluczy: ': 'Keyring: ',
    'Czytnik: konto Boox': 'Reader: Boox account',
    'Zaloguj się ponownie: sesja Boox wygasła.': 'Sign in again: the Boox session has expired.',
    '/(przesyłanie pliku)': '/(file upload)',
    'Serwer Boox odpowiedział: %d %s (%s)': 'The Boox server replied: %d %s (%s)',
    'Brak połączenia z serwerem Boox: %s': 'Cannot connect to the Boox server: %s',
    'Serwer Boox odmówił: %s': 'The Boox server refused: %s',
    'Podaj e-mail albo telefon; zagraniczny z odstępem po kierunkowym, np. +49 1512345678.':
        'Enter an email or a phone number; outside Poland with a country code and a space, e.g. +49 1512345678.',
    'Kod jest zły albo na tym serwerze nie ma konta z tym numerem. Sprawdź kod lub wybierz inny serwer.':
        'The code is wrong or this server has no account with this number. Check the code or choose another server.',
    'Serwer Boox nie przyjął pliku: %s': 'The Boox server did not accept the file: %s',
    'Plik jest za duży, send2boox przyjmuje do 200 MB.': 'The file is too large, send2boox accepts up to 200 MB.',
    'Do tego konta nie jest przypisany żaden czytnik. Zaloguj się na nie na czytniku i wyślij ponownie '
    'albo wybierz tu konto i serwer, których używa czytnik.':
        'No device is linked to this account. Sign in to it on your device and send again, '
        'or choose here the account and server your device uses.',
}


def system():
    """Pierwszy znany z języków systemu, a gdy żadnego nie ma, angielski."""
    return next((n[:2] for n in GLib.get_language_names() if n[:2] in ('pl', 'en')), 'en')


def use(choice):
    """Wybór z menu: 'pl', 'en' albo pusty, czyli język systemu."""
    global lang
    lang = choice if choice in ('pl', 'en') else system()


def tr(text):
    return text if lang == 'pl' else EN.get(text, text)


use(None)
