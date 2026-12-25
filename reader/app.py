"""Okno czytnika: GTK 3 + WebKitGTK."""
import functools
import json
import os
import re
import signal
import string
import sys
import time
from urllib.parse import quote, quote_plus, unquote

import gi
gi.require_version('Gdk', '3.0')
gi.require_version('Gtk', '3.0')
gi.require_version('Soup', '3.0')
gi.require_version('WebKit2', '4.1')
from gi.repository import Gdk, Gio, GLib, Gtk, Pango, Soup, WebKit2 as WK  # noqa: E402

from . import remote, state, texts  # noqa: E402
from .epub import Epub  # noqa: E402
from .md import Markdown, from_url, to_url  # noqa: E402
from .texts import tr  # noqa: E402

THEMES = {
    'light': dict(name='Jasny', scheme='light', bg='#ffffff', fg='#26282c', dim='#6f737b', line='#e3e3e6', soft='#f5f5f6',
                  bar='#f6f6f7', hover='#e7e7ea', link='#1f5fbf', accent='#3b7de0', sel='#e0eafb', mark='#ffe27a', edge='#c9ccd2'),
    'dark': dict(name='Ciemny', scheme='dark', bg='#1e1f22', fg='#d6d8dc', dim='#959aa3', line='#36383d', soft='#2b2d31',
                 bar='#27282c', hover='#383a40', link='#7fb0ff', accent='#5a96f0', sel='#2c3a52', mark='#6b5718', edge='#4c4f57'),
    'sepia': dict(name='Sepia', scheme='light', bg='#f7efdf', fg='#43382a', dim='#7d6d56', line='#e0d2b8', soft='#efe4cf',
                  bar='#efe5d1', hover='#e4d7bd', link='#8a4b14', accent='#b5702c', sel='#e6d3ae', mark='#f0cc70', edge='#c9b48c'),
}
# Pliki książki stykają się ze sobą, a odstęp między rozdziałami dają już marginesy nagłówków.
BOOK_LAYOUT = 'body{padding-top:12px!important;padding-bottom:12px!important}'
# Książki w motywach innych niż jasny: kolory narzucone przez wydawcę byłyby nieczytelne.
BOOK_COLORS = ('body *{color:inherit!important;background-color:transparent!important;border-color:$line!important}'
               'a,a *{color:$link!important}')
# Ciemne ikonki przypisów (np. PNG w indeksie górnym) znikałyby na ciemnym tle.
DARK_ICONS = 'sup img{filter:invert(1) hue-rotate(180deg)}'
# Wybrany krój zastępuje też czcionki wydawcy; kod, wzory i rysunki zostają przy swoich.
FONT = '*:not(pre,pre *,code,code *,kbd,samp,tt,svg,svg *,math,math *){font-family:%s,serif!important}'
SIZE = 18  # domyślny rozmiar tekstu w px; powiększenie 1
CSP = "default-src 'none'; img-src reader: data:; style-src reader: 'unsafe-inline'; font-src reader: data:; frame-src reader:; form-action 'none'"
LOOKUP = (  # menu na zaznaczonym tekście: nazwa, ikona, adres
    ('Wyszukaj w Google', 'edit-find-symbolic', 'https://www.google.pl/search?q='),
    ('Wyszukaj w Wikipedii', 'jkk-wikipedia-symbolic', 'https://pl.wikipedia.org/w/index.php?search='),
    ('Wyszukaj w YouTube', 'jkk-youtube-symbolic', 'https://www.youtube.com/results?search_query='),
    ('Wyszukaj w Google Maps', 'jkk-map-symbolic', 'https://www.google.pl/maps/search/?api=1&query='))
EXTENSIONS = {'.md': Markdown, '.markdown': Markdown, '.epub': Epub}
HERE = os.path.dirname(__file__)


def source(name):
    with open(os.path.join(HERE, name), encoding='utf-8') as f:
        return f.read()


def widget(w, css='', **props):
    for c in css.split():
        w.get_style_context().add_class(c)
    for k, v in props.items():
        w.set_property(k, v)
    return w


def box(*children, vertical=False, css='', **props):
    b = widget(Gtk.Box(orientation=Gtk.Orientation(int(vertical))), css, **props)
    for c in children:
        b.pack_start(c, bool(c.get_hexpand() or vertical and c.get_vexpand()), True, 0)
    return b


def label(text, css='', **props):
    return widget(Gtk.Label(label=text, xalign=0, ellipsize=Pango.EllipsizeMode.END), css, **props)


def button(icon, tip, fn, css='flat-btn'):
    b = widget(Gtk.Button.new_from_icon_name(icon, Gtk.IconSize.MENU), css, tooltip_text=tip, valign=Gtk.Align.CENTER)
    b.get_accessible().set_name(tip)
    b.connect('clicked', lambda _b: fn())
    return b


def copier():
    """Ikonka kopiująca szczegóły błędu; widoczna, gdy jest co kopiować."""
    def copy():
        Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD).set_text(b.details, -1)
        b.get_image().set_from_icon_name('object-select-symbolic', Gtk.IconSize.MENU)

    def offer(error):
        b.details = error.details() if error else ''
        b.get_image().set_from_icon_name('edit-copy-symbolic', Gtk.IconSize.MENU)
        b.set_visible(bool(error))
    b = widget(button('edit-copy-symbolic', tr('Kopiuj szczegóły błędu'), copy), no_show_all=True)
    b.offer = offer
    return b


def toggle_class(w, name, on):
    ctx = w.get_style_context()
    (ctx.add_class if on else ctx.remove_class)(name)


def fonts():
    """Kroje z polskimi znakami, bez maszynowych i matematycznych."""
    ctx = Gtk.Label().get_pango_context()

    def polish(name):
        font = ctx.load_font(Pango.FontDescription.from_string(name + ' 12'))
        cover = font and font.get_coverage(Pango.Language.from_string('pl'))
        return cover and all(cover.get(ord(c)) == Pango.CoverageLevel.EXACT for c in 'ąęłżŚ')
    names = (f.get_name() for f in ctx.list_families() if not f.is_monospace())
    return sorted((n for n in names if not re.search(r'\b(Mono|Math|Nerd)\b|^(Sans|Serif|Monospace|System-ui)$', n) and polish(n)),
                  key=str.casefold)


def clear(container):
    for c in container.get_children():
        c.destroy()


class Window(Gtk.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title=tr('Czytnik'), icon_name='jkk-reader')
        self.app = app
        self.doc = self.web = self.path = self.pos = self.host = self.file = None
        self.back, self.forward, self.query = [], [], ''
        self.preview, self.preview_timer = None, 0
        self.loading, self.wheel, self.group = None, 0, None
        self.ready = self.full = self.note = self.closing = False
        self.set_default_size(*app.state.get('size', (860, 900)))
        toggle_class(self, 'jkk', True)
        self._build()
        self._shortcuts()
        self.connect('delete-event', self._closing)
        self.connect('button-press-event', self._pressed)
        self.connect('window-state-event', self._window_state)
        restore = {'full': self.fullscreen, 'max': self.maximize}.get(app.state.get('window'))
        if restore:
            # Dopiero po pokazaniu: wcześniej GTK dolicza do rozmiaru okna cień, a okno traci fokus.
            # Jednorazowo, bo map-event przychodzi też po przywróceniu z minimalizacji.
            def shown(*_a):
                self.disconnect(handler)
                restore()
            handler = self.connect('map-event', shown)

    # --- budowa okna

    def _build(self):
        self.b_side = button('view-list-symbolic', tr('Spis treści (F9)'), self.toggle_toc)
        self.b_find = button('edit-find-symbolic', tr('Znajdź (Ctrl+F)'), self.find_open)
        self.b_marks = button('jkk-bookmarks-symbolic', tr('Lista zakładek (Ctrl+B)'), self.toggle_marks)
        self.b_mark = button('jkk-bookmark-add-symbolic', tr('Dodaj zakładkę (Ctrl+D)'), self.toggle_mark)
        self.b_recent = button('document-open-recent-symbolic', tr('Historia (Ctrl+H)'), self.toggle_recent)
        self.b_boox = button('document-send-symbolic', tr('Wyślij na Boox'), self.send_boox)
        menu = widget(Gtk.MenuButton(image=Gtk.Image.new_from_icon_name('open-menu-symbolic', Gtk.IconSize.MENU)),
                      'flat-btn', tooltip_text=tr('Menu'), valign=Gtk.Align.CENTER)
        menu.get_accessible().set_name(tr('Menu'))
        self.context = None
        self.popover = Gtk.Popover()
        self.popover.connect('show', lambda _p: self._fill_menu())
        self.popover.connect('hide', lambda _p: self._preview(None))
        menu.set_popover(self.popover)
        self.l_title, self.l_chapter, self.l_pct = label(tr('Czytnik'), 'title'), label('', 'dim'), label('', 'dim', ellipsize=Pango.EllipsizeMode.NONE)
        bar = Gtk.HeaderBar(show_close_button=True, has_subtitle=False, spacing=4,
                            decoration_layout=':minimize,maximize,close',
                            custom_title=box(self.l_title, self.l_chapter, self.l_pct, spacing=10))
        for w in (self.b_side, self.b_marks, self.b_recent, Gtk.Separator(orientation=Gtk.Orientation.VERTICAL),
                  button('document-open-symbolic', tr('Otwórz (Ctrl+O)'), self.choose),
                  button('jkk-link-symbolic', tr('Otwórz adres URL (Ctrl+L)'), self.choose_url), self.b_boox):
            bar.pack_start(w)
        for w in (menu, self.b_mark, self.b_find, button('view-fullscreen-symbolic', tr('Pełny ekran (F11)'), self.toggle_full)):
            bar.pack_end(w)
        self.set_titlebar(bar)

        self.toc, self.marks = Gtk.ListBox(), Gtk.ListBox()
        self.toc.connect('row-activated', lambda _l, r: self._go_toc(r.get_index()))
        self.marks.connect('row-activated', lambda _l, r: self._pick_mark(r))
        self.marks.set_placeholder(label(tr('Ctrl+D dodaje zakładkę'), 'dim', margin=16, visible=True))
        self.history = Gtk.ListBox()
        self.history.connect('row-activated', lambda _l, r: self._pick_recent(r))
        self.history.connect('map', self._fill_recent)     # postęp w innych oknach mógł się zmienić
        self.tabs = Gtk.Stack(vexpand=True)
        for name, title, w in (('toc', tr('Spis treści'), self.toc), ('marks', tr('Zakładki'), self.marks), ('recent', tr('Historia'), self.history)):
            sw = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER)
            sw.add(w)
            self.tabs.add_titled(sw, name, title)
        self.tabs.connect('notify::visible-child-name', self._tab_changed)
        self.side = box(Gtk.StackSwitcher(stack=self.tabs, halign=Gtk.Align.START), self.tabs,
                        vertical=True, css='side', width_request=180, no_show_all=True)

        self.entry = Gtk.SearchEntry(width_chars=24, placeholder_text=tr('Szukaj w dokumencie'))
        self.entry.connect('activate', lambda _e: self.find_next())
        self.entry.connect('changed', lambda _e: toggle_class(self.entry, 'error', False))
        self.find = box(self.entry, button('go-up-symbolic', tr('Poprzednie (Shift+F3)'), self.find_prev),
                        button('go-down-symbolic', tr('Następne (F3)'), self.find_next),
                        button('window-close-symbolic', tr('Zamknij (Esc)'), self.escape), css='find', spacing=4,
                        halign=Gtk.Align.END, valign=Gtk.Align.START, margin_end=16, no_show_all=True)
        self.progress = Gtk.ProgressBar(valign=Gtk.Align.END)
        self.view = Gtk.Overlay(hexpand=True)
        self.view.add_overlay(self.find)
        self.view.add_overlay(self.progress)
        self.view.set_overlay_pass_through(self.progress, True)
        self.toast, self.toast_timer = label('', wrap=True, ellipsize=Pango.EllipsizeMode.NONE), 0
        self.busy = Gtk.Spinner(no_show_all=True)
        self.toast_copy = copier()
        self.toast_box = box(self.busy, self.toast, self.toast_copy, css='toast', spacing=8, halign=Gtk.Align.CENTER, valign=Gtk.Align.END, margin=24, no_show_all=True)
        self.view.add_overlay(self.toast_box)

        self.l_error = label('', 'error', no_show_all=True, wrap=True, ellipsize=Pango.EllipsizeMode.NONE)
        opener = widget(Gtk.Button(label=tr('Otwórz…')), 'primary', valign=Gtk.Align.CENTER)
        opener.connect('clicked', lambda _b: self.choose())
        address = widget(Gtk.Button(label=tr('Adres URL…')), 'secondary', valign=Gtk.Align.CENTER, tooltip_text=tr('Otwórz adres URL (Ctrl+L)'))
        address.connect('clicked', lambda _b: self.choose_url())
        self.recent = widget(Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE), 'recent')
        self.recent.connect('row-activated', lambda _l, r: self._pick_recent(r))
        self.recent.set_placeholder(label(tr('Otwórz plik Markdown lub EPUB, a pojawi się tutaj.'), 'dim', margin=24, visible=True))
        sw = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, vexpand=True)
        sw.add(self.recent)
        start = box(self.l_error, box(label(tr('Ostatnio czytane'), 'head', hexpand=True), address, opener, spacing=8), sw,
                    vertical=True, spacing=14, margin=20)
        self.pages = Gtk.Stack()
        self.pages.add_named(start, 'start')
        split = Gtk.Paned(position=self.app.state.get('side_width', 250))
        split.pack1(self.side, False, False)
        split.pack2(self.view, True, False)
        split.connect('notify::position', self._side_resized)
        self.split = split
        self.pages.add_named(split, 'doc')
        self.add(self.pages)
        self.show_all_but_window()

    def show_all_but_window(self):
        self.pages.show_all()
        self.get_titlebar().show_all()

    KEYS = (  # skróty, opis, metoda; to samo źródło dla klawiszy i okna F1
        ('<Primary>o', 'Otwórz plik', 'choose'), ('<Primary>l', 'Otwórz adres URL', 'choose_url'),
        ('<Primary>h', 'Historia', 'toggle_recent'),
        ('F9', 'Spis treści', 'toggle_toc'), ('<Primary>b', 'Lista zakładek', 'toggle_marks'),
        ('<Primary>d', 'Dodaj lub usuń zakładkę', 'toggle_mark'),
        ('<Primary>Page_Down', 'Następna pozycja spisu treści', 'next'), ('<Primary>Page_Up', 'Poprzednia pozycja spisu treści', 'prev'),
        ('<Alt>Left', 'Wróć do poprzedniego miejsca', 'go_back'), ('<Alt>Right', 'Dalej, po powrocie', 'go_forward'),
        ('<Primary>f', 'Znajdź', 'find_open'), ('F3', 'Następne trafienie', 'find_next'),
        ('<Shift>F3', 'Poprzednie trafienie', 'find_prev'),
        ('<Primary>plus <Primary>equal <Primary>KP_Add', 'Większy tekst', 'bigger'),
        ('<Primary>minus <Primary>KP_Subtract', 'Mniejszy tekst', 'smaller'),
        ('<Primary>0 <Primary>KP_0', 'Domyślna wielkość tekstu', 'normal'),
        ('<Primary>bracketleft', 'Węższa kolumna', 'narrower'), ('<Primary>bracketright', 'Szersza kolumna', 'wider'),
        ('<Primary>t', 'Zmień motyw', 'cycle_theme'), ('F11', 'Pełny ekran', 'toggle_full'), ('F1', 'Skróty', 'show_keys'),
        ('Escape', 'Zamknij przypis, wyszukiwanie, pełny ekran lub panel', 'escape'), ('<Primary>w', 'Zamknij okno', 'close'))

    def _shortcuts(self):
        group = Gtk.AccelGroup()
        for keys, _text, name in self.KEYS:
            for key in keys.split():
                group.connect(*Gtk.accelerator_parse(key), 0, lambda *_a, n=name: getattr(self, n)() or True)
        self.add_accel_group(group)

    def _fill_menu(self, page='main'):
        self._preview(None)
        old = self.popover.get_child()
        if old:
            old.destroy()

        def item(text, fn, css='', **props):
            b = widget(Gtk.Button(label=text), css, **props)
            b.connect('clicked', lambda _b: fn())
            return b

        themes = box(*(item(tr(t['name']), lambda n=n: (self.app.set_theme(n), self._fill_menu()),
                            'on' if n == self.app.theme else '', hexpand=True) for n, t in THEMES.items()), spacing=2)
        chosen = self.app.state.get('lang') or ''
        languages = box(*(item(text, lambda n=n: self.app.set_language(n), 'on' if n == chosen else '', hexpand=True)
                          for n, text in (('', tr('Systemowy')), ('pl', 'Polski'), ('en', 'English'))), spacing=2)
        size = item('', self.normal, hexpand=True, tooltip_text=tr('Rozmiar czcionki; kliknięcie przywraca domyślny'))
        width = item('', lambda: self.app.set_column(1), hexpand=True, tooltip_text=tr('Szerokość kolumny; kliknięcie przywraca domyślną'))

        def show_size():
            size.set_label('%d px' % self.app.size)
            width.set_label(tr('Kolumna %d%%') % round(self.app.column * 100))
        self.show_size = show_size
        show_size()
        widths = box(item('−', self.narrower, tooltip_text=tr('Węższa kolumna')), width,
                     item('+', self.wider, tooltip_text=tr('Szersza kolumna')), spacing=2)
        sizes = box(item('−', self.smaller, tooltip_text=tr('Mniejszy tekst')), size,
                    item('+', self.bigger, tooltip_text=tr('Większy tekst')), spacing=2)
        if page == 'fonts':
            back = self._menu_row(tr('Krój czcionki'), lambda: None, self._fill_menu, 'go-previous-symbolic')
            content = box(back, sizes, Gtk.Separator(), self._font_list(), vertical=True, spacing=4)
            content.show_all()
            return self.popover.add(content)
        font = self._menu_row(self.app.font or tr('Czcionka domyślna'), lambda: None, lambda: self._fill_menu('fonts'), 'go-next-symbolic')
        font.set_image_position(Gtk.PositionType.RIGHT)
        font.set_tooltip_text(tr('Krój czcionki'))
        keys = self._menu_row(tr('Skróty klawiszowe'), self.popover.popdown, self.show_keys)
        content = box(themes, languages, font, sizes, widths, Gtk.Separator(), keys, vertical=True, spacing=4)
        content.show_all()
        self.popover.add(content)

    def _font_list(self):
        rows = Gtk.ListBox()
        for name in ['', *self.app.fonts]:
            text = label(name or tr('Domyślna'), ellipsize=Pango.EllipsizeMode.NONE)
            if name:
                attrs = Pango.AttrList()
                attrs.insert(Pango.attr_family_new(name))
                text.set_attributes(attrs)
            row = Gtk.ListBoxRow()
            row.font = name
            row.add(text)
            rows.add(row)
            if name == self.app.font:
                rows.select_row(row)
                GLib.idle_add(lambda r=row: r.get_mapped() and r.grab_focus() and False)  # przewija listę do wybranej
        rows.connect('row-activated', lambda _l, r: (self._preview(None, False), self.app.set_font(r.font)))

        def moved(_l, event):
            row = rows.get_row_at_y(int(event.y))
            self._preview_soon(row.font if row else None)
        rows.connect('motion-notify-event', moved)
        rows.connect('leave-notify-event', lambda *_a: self._preview_soon(None))
        sw = widget(Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, propagate_natural_height=True,
                                       max_content_height=320), 'fonts')
        sw.add(rows)
        return sw

    def _preview_soon(self, name):
        """Krój spod kursora na próbę; z opóźnieniem, żeby szybki ruch po liście nie przeliczał książki co wiersz."""
        if self.preview_timer:
            GLib.source_remove(self.preview_timer)

        def show():
            self.preview_timer = 0
            self._preview(name)
        self.preview_timer = GLib.timeout_add(80, show)

    def _preview(self, name, apply=True):
        if self.preview_timer:
            GLib.source_remove(self.preview_timer)
            self.preview_timer = 0
        old, self.preview = self.font, name
        if apply and self.font != old:
            self.apply_theme()

    @property
    def font(self):
        return self.app.font if self.preview is None else self.preview

    # --- wysyłka na czytnik Boox

    def say(self, text, seconds=5, error=None):
        """Krótki komunikat nad tekstem; seconds=0 to trwająca praca: kręciołek i komunikat zostają do następnego."""
        if self.toast_timer:
            GLib.source_remove(self.toast_timer)
            self.toast_timer = 0
        self.toast.set_text(text)
        self.toast.show()
        self.busy.set_visible(not seconds)
        self.busy.set_property('active', not seconds)
        self.toast_copy.offer(error)
        self.toast_box.show()

        def hide():
            self.toast_timer = 0
            self.toast_box.hide()
        if seconds:
            self.toast_timer = GLib.timeout_add_seconds(seconds, hide)

    def send_boox(self):
        from . import boox   # dopiero tu: urllib spowalniałby start
        if self.app.sending or not self.doc:
            return
        path, server = self.file, self.app.state.get('boox', {}).get('server')
        if not server:
            return self._boox_login()

        def done(_result, error):
            self.app.sending = False
            self.app.release()
            win = self      # po zmianie języka plik jest już w innym oknie
            if self.closing:
                win = next((w for w in self.app.get_windows() if isinstance(w, Window) and w.file == path), None)
            if not win:
                return
            if isinstance(error, boox.LoginNeeded):
                win.toast_box.hide()
                win._boox_login(error)
            else:
                win.say(str(error) if error else tr('Wysłano. Książka czeka na czytniku w „Push”.'), 12 if error else 6, error)
        self.app.sending = True
        self.app.hold()     # zamknięcie okna nie przerywa wysyłania
        self.say(tr('Wysyłanie na Boox: ') + os.path.basename(path), 0)
        boox.background(lambda: boox.send(server, path), done)

    def _boox_login(self, error=None):
        from . import boox
        known = self.app.state.get('boox', {})
        dialog = widget(Gtk.Dialog(title=tr('Konto Boox'), transient_for=self, modal=True, use_header_bar=0), 'jkk')
        info = label('', wrap=True, ellipsize=Pango.EllipsizeMode.NONE, max_width_chars=52)
        servers = Gtk.ComboBoxText()
        for url, name in boox.SERVERS:
            servers.append(url, '%s (%s)' % (tr(name), url.split('//')[1]))
        servers.set_active_id(known.get('server') or boox.SERVERS[0][0])
        email = Gtk.Entry(text=known.get('email', ''), activates_default=True, placeholder_text=tr('E-mail albo telefon konta Boox'))
        code = Gtk.Entry(activates_default=True, placeholder_text=tr('Kod z e-maila lub SMS-a'), no_show_all=True)
        fields, busy = box(servers, email, code, vertical=True, spacing=8), Gtk.Spinner(no_show_all=True)
        copy = copier()
        dialog.get_content_area().add(box(box(busy, info, copy, spacing=8), fields, vertical=True, spacing=8, margin=14))
        dialog.add_button(tr('Anuluj'), Gtk.ResponseType.CANCEL)
        ok = widget(dialog.add_button(tr('Wyślij kod'), Gtk.ResponseType.OK), 'primary')
        dialog.set_default_response(Gtk.ResponseType.OK)

        def status(text, css='dim', working=False, error=None):
            info.set_text(text)
            copy.offer(error)
            toggle_class(info, 'dim', css == 'dim')
            toggle_class(info, 'error', css == 'error')
            busy.set_visible(working)
            busy.set_property('active', working)
            fields.set_sensitive(not working)
            ok.set_sensitive(not working)

        def respond(_d, response):
            if response != Gtk.ResponseType.OK:
                self.dialog = None
                return dialog.destroy()
            server, who, digits = servers.get_active_id(), email.get_text().strip(), code.get_text().strip()
            asking = not code.get_visible()
            if not who or not asking and not digits:
                return status(tr('Wpisz e-mail albo telefon.') if asking else tr('Wpisz kod z e-maila lub SMS-a.'), 'error')
            status(tr('Wysyłanie kodu…') if asking else tr('Logowanie…'), working=True)

            def done(_result, error):
                if self.dialog is not dialog:   # anulowane w trakcie
                    return
                if error:
                    status(str(error), 'error', error=error)
                    (email if asking else code).grab_focus()
                elif asking:
                    status(tr('Kod wysłany. Wpisz go poniżej.'))
                    for w in (servers, email):
                        w.set_sensitive(False)
                    code.show()
                    code.grab_focus()
                    ok.set_label(tr('Zaloguj i wyślij plik'))
                else:
                    self.app.state['boox'] = {'server': server, 'email': who}
                    self.app.touch()
                    self.dialog = None
                    dialog.destroy()
                    self.send_boox()
            boox.background((lambda: boox.request_code(server, who)) if asking else (lambda: boox.login(server, who, digits)), done)
        if error and str(error):
            status(str(error), 'error', error=error)
        else:
            status(tr('Plik trafi na serwer producenta czytnika. Zaloguj się na to samo konto i serwer, co na czytniku.'))
        dialog.connect('response', respond)
        dialog.show_all()
        self.dialog, self.boox_fields, self.boox_copy = dialog, (email, code, info), copy

    # --- widok startowy i otwieranie

    def show_start(self, error=''):
        self._drop_doc()
        self.pages.set_visible_child_name('start')
        self.l_error.set_text(error)
        self.l_error.set_visible(bool(error))
        self.set_title(tr('Czytnik'))
        self.l_title.set_text(tr('Czytnik'))
        self.l_chapter.set_text('')
        self.l_pct.set_text('')
        for b in (self.b_side, self.b_marks, self.b_recent, self.b_boox, self.b_find, self.b_mark):
            b.set_sensitive(False)
        self._fill_recent(self.recent)

    def _fill_recent(self, rows):
        """Ta sama lista na ekranie startowym i w panelu; w panelu z wyróżnionym bieżącym dokumentem."""
        clear(rows)
        docs = sorted(self.app.state['docs'].items(), key=lambda d: -d[1]['opened'])
        home = os.path.expanduser('~')
        for path, d in docs[:50]:
            exists, url = os.path.exists(path), d.get('url')
            folder = os.path.dirname(path)
            if folder == home or folder.startswith(home + '/'):
                folder = '~' + folder[len(home):]
            text = box(label(d['title']), label(url or (folder if exists else tr('Plik niedostępny: ') + path), 'dim'),
                       vertical=True, hexpand=True, spacing=2)
            row = Gtk.ListBoxRow(tooltip_text=url or path)
            row.file = path
            line = box(text, label('%d%%' % round(100 * d.get('pct', 0)), 'dim'), spacing=10)
            if path != self.file:   # bieżący i tak zaraz by wrócił
                line.pack_start(button('window-close-symbolic', tr('Usuń z historii'), lambda p=path: self.forget(p)), False, True, 0)
            row.add(line)
            if not exists and not url:
                text.set_opacity(.6)
            rows.add(row)
            if path == self.file:
                rows.select_row(row)
        rows.show_all()

    def _pick_recent(self, row):
        self.app.open_recent(row.file, self, replace=True)
        if self.doc:    # zaznaczenie wraca na bieżący, także gdy wybrany jest w innym oknie albo się nie otworzył
            self._fill_recent(self.history)
            self.web.grab_focus()

    def forget(self, path):
        def remove():
            if self.app.state['docs'].pop(path, {}).get('url') and path.startswith(remote.CACHE + os.sep) and os.path.exists(path):
                os.unlink(path)
            self.app.marks_changed()
            if self.doc:
                self._fill_recent(self.history)
            else:
                self.show_start()
        marks = len(self.app.state['docs'][path]['marks'])
        if not marks:
            return remove()
        dialog = Gtk.MessageDialog(transient_for=self, modal=True, message_type=Gtk.MessageType.QUESTION,
                                   text=tr('Usunąć z historii razem z zakładkami?'),
                                   secondary_text=tr('Liczba zakładek: %d. Sam plik zostanie na dysku.') % marks)
        dialog.add_button(tr('Anuluj'), Gtk.ResponseType.CANCEL)
        dialog.add_button(tr('Usuń'), Gtk.ResponseType.YES)
        dialog.connect('response', lambda d, r: (d.destroy(), r == Gtk.ResponseType.YES and remove()))
        dialog.show()
        self.dialog = dialog

    def choose_url(self):
        dialog = widget(Gtk.Dialog(title=tr('Otwórz adres URL'), transient_for=self, modal=True, use_header_bar=0), 'jkk')
        entry = Gtk.Entry(width_chars=56, activates_default=True, placeholder_text='https://…', input_purpose=Gtk.InputPurpose.URL)
        clip = (Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD).wait_for_text() or '').strip()
        if remote.is_url(clip) and not re.search(r'\s', clip):
            entry.set_text(clip)
        dialog.get_content_area().add(box(label(tr('Adres pliku Markdown lub EPUB')), entry, vertical=True, spacing=8, margin=14))
        dialog.add_button(tr('Anuluj'), Gtk.ResponseType.CANCEL)
        widget(dialog.add_button(tr('Otwórz'), Gtk.ResponseType.OK), 'primary')
        dialog.set_default_response(Gtk.ResponseType.OK)

        def done(d, response):
            url = entry.get_text().strip()
            d.destroy()
            self.dialog = None
            if response == Gtk.ResponseType.OK and url:
                self.app.open_url(url if '://' in url else 'https://' + url, self)
        dialog.connect('response', done)
        dialog.show_all()
        self.dialog, self.address = dialog, entry

    def choose(self):
        dialog = Gtk.FileChooserNative(title=tr('Otwórz'), transient_for=self, action=Gtk.FileChooserAction.OPEN, modal=True)
        f = Gtk.FileFilter()
        f.set_name(tr('Markdown i EPUB'))
        for e in EXTENSIONS:
            f.add_pattern('*' + e)
            f.add_pattern('*' + e.upper())
        dialog.add_filter(f)
        if self.file:
            dialog.set_current_folder(os.path.dirname(self.file))

        def done(d, response):
            self.dialog = None
            if response == Gtk.ResponseType.ACCEPT:
                self.app.open_path(d.get_filename(), self)
        dialog.connect('response', done)
        dialog.show()
        self.dialog = dialog  # bez referencji dialog natywny znika

    def _failed(self, text):
        if self.doc:    # nieudany wybór z historii nie zabiera czytanego dokumentu
            self.say(text, 8)
        else:
            self.show_start(text)

    def open(self, path, frag=''):
        kind = EXTENSIONS.get(os.path.splitext(path)[1].lower())
        try:
            if not kind:
                raise ValueError(tr('Nieobsługiwany format. Czytnik otwiera pliki .md i .epub.'))
            if not self.web:
                self._webview()  # proces WebKita startuje równolegle z parsowaniem
            doc = kind(path)
        except FileNotFoundError:
            return self._failed(path + '\n' + tr('Plik nie istnieje.'))
        except PermissionError:
            return self._failed(path + '\n' + tr('Brak uprawnień do odczytu pliku.'))
        except (OSError, ValueError) as e:
            return self._failed('%s\n%s' % (path, getattr(e, 'strerror', None) or e))
        self._drop_doc()
        self.doc, self.file, self.group = doc, path, path
        self.host = self.app.add_doc(doc)
        old = self.app.state['docs'].get(path, {})
        self.app.state['docs'][path] = {'marks': [], 'pct': 0, **old, 'title': doc.title, 'opened': time.time()}
        self.app.touch()
        pos = old.get('pos') or {}
        if frag:
            self._load(doc.chapters[0], {'id': frag})
        elif pos.get('path') in doc.chapters:
            self._load(pos['path'], pos)
        else:
            self._load(doc.chapters[0], self.TOP)
        self.set_title(doc.title)
        self.l_title.set_text(doc.title)
        for b in (self.b_side, self.b_marks, self.b_recent, self.b_boox, self.b_find, self.b_mark):
            b.set_sensitive(True)
        self.pages.set_visible_child_name('doc')
        self._show_side('' if self.full else self.app.state.get('side'))
        self.web.grab_focus()

    @property
    def record(self):
        return self.app.state['docs'].setdefault(
            self.file, {'title': self.doc.title, 'opened': time.time(), 'marks': [], 'pct': 0})

    def _drop_doc(self):
        if self.doc:
            self.app.docs.pop(self.host, None)
            self.doc.close()
        self.doc = self.pos = self.path = self.file = None
        self.back, self.forward, self.query, self.ready = [], [], '', False
        self.note = False
        if self.context:
            self.context.destroy()
            self.context = None
        self.side.hide()
        self.find.hide()
        clear(self.toc)
        clear(self.marks)

    # --- WebView

    TOP = {'i': 0, 'f': 0, 't': True}

    def _webview(self):
        self.content = WK.UserContentManager()
        self.content.register_script_message_handler('reader')
        self.content.connect('script-message-received::reader', self._message)
        settings = WK.Settings(enable_javascript_markup=False, enable_smooth_scrolling=False, enable_page_cache=False,
                               enable_webgl=False, enable_webaudio=False, enable_media=False, zoom_text_only=True,
                               default_font_family='Noto Serif', default_font_size=SIZE, default_monospace_font_size=16)
        self.web = WK.WebView(web_context=self.app.context, user_content_manager=self.content, settings=settings,
                              zoom_level=self.app.zoom)
        self.web.connect('decide-policy', self._policy)
        self.web.connect('context-menu', self._context_menu)
        self.web.connect('button-press-event', self._pressed)
        self.web.connect('scroll-event', self._scrolled)
        self.web.connect('web-process-terminated',
                         lambda *_a: self.show_start(tr('Widok dokumentu nieoczekiwanie się zakończył. Otwórz plik ponownie.')))
        self.view.add(self.web)
        self.web.show()

    def apply_theme(self):
        if not self.web:
            return
        theme = THEMES[self.app.theme]
        rgba = Gdk.RGBA()
        rgba.parse(theme['bg'])
        self.web.set_background_color(rgba)
        self.content.remove_all_style_sheets()
        if self.doc:
            css = self.app.page_css + (self.app.md_css if self.doc.kind == 'md' else BOOK_LAYOUT + (
                BOOK_COLORS if self.app.theme != 'light' else '')) + (
                DARK_ICONS if theme['scheme'] == 'dark' else '')
            css = string.Template(css).substitute(theme)
            if self.font:
                css += FONT % json.dumps(self.font, ensure_ascii=False)
            self.content.add_style_sheet(WK.UserStyleSheet(
                css, WK.UserContentInjectedFrames.ALL_FRAMES, WK.UserStyleLevel.USER, None, None))

    def _load(self, path, target):
        self.path, self.ready, self.note = path, False, False
        self.apply_theme()
        chapters, frames = self.doc.chapters, self.doc.kind == 'epub'
        index = {c: n for n, c in enumerate(chapters)}
        self.urls = [to_url(self.host, c) for c in chapters]
        self.page = to_url(self.host, '') if frames else self.urls[0]
        book = {'column': self.app.column, 'picked': tr('[zaznaczony tekst]'), 'parts': self.urls, 'sizes': self.doc.sizes, 'frames': frames,
                'start': {**target, 'n': index[path]}, 'toc': [[index[e[2]], e[3]] for e in self.doc.toc]}
        self.content.remove_all_scripts()
        self.content.add_script(WK.UserScript(self.app.page_js.replace('__BOOK__', json.dumps(book), 1),
                                              WK.UserContentInjectedFrames.ALL_FRAMES, WK.UserScriptInjectionTime.END, None, None))
        self.web.load_uri(self.page)

    def _js(self, code):
        self.web.evaluate_javascript(code, -1, None, None, None, None)

    def _message(self, _m, result):
        if not self.doc:
            return
        msg = json.loads(result.get_js_value().to_string())
        if msg['book'] != self.urls[0]:     # spóźniona wiadomość z poprzedniego dokumentu w tym oknie
            return
        if 'pos' in msg:
            self._moved(msg['pos'])
        elif 'mark' in msg:
            self._add_mark(self._with_path(msg['mark']))
        elif 'lookup' in msg:
            Gtk.show_uri_on_window(self, tr(LOOKUP[msg['lookup']][2]) + quote_plus(msg['text']), Gdk.CURRENT_TIME)
        elif 'ask' in msg:
            self._ask(**msg['ask'])
        elif 'note' in msg:
            self.note = msg['note']
        elif 'follow' in msg:
            self.follow(msg['follow'])
        elif 'column' in msg:
            self.app.set_column(msg['column'])
        elif 'nohit' in msg:
            toggle_class(self.entry, 'error', True)
        elif 'ready' in msg:
            self.ready = True
            if os.environ.get('JKK_READER_TIMING'):
                print(time.time_ns(), flush=True)
                self.app.quit()
            if not self.toc.get_children():
                GLib.idle_add(self._fill_side)

    def _ask(self, text, note, toc, around):
        """Pytanie do asystenta AI wybranego w systemie (schemat ai:); użytkownik sam je wysyła i może zmienić."""
        chapter, level = [], float('inf')
        for depth, name, *_place in reversed(self.doc.toc[:toc + 1]):   # razem z nadrzędnymi: „Część 2 › Rozdział 1”
            if depth < level:
                chapter.insert(0, name)
                level = depth
        head = ((tr('Tytuł'), self.doc.title), (tr('Autor'), self.doc.author), (tr('Rozdział'), ' › '.join(chapter)),
                (tr('Zaznaczony tekst'), '\n' + text), (tr('Cały przypis'), '\n' + note if note else ''), (tr('Otoczenie'), '\n' + around))
        context = '\n'.join('%s:%s%s' % (k, '' if v[0] == '\n' else ' ', v) for k, v in head if v)
        Gtk.show_uri_on_window(self, 'ai:/new?prompt=%s&context=%s' % (quote(tr('Wyjaśnij zaznaczony tekst.'), safe=''), quote(context, safe='')),
                               Gdk.CURRENT_TIME)

    def _with_path(self, pos):
        return {'path': self.doc.chapters[pos.pop('n')], **pos}

    def _moved(self, pos):
        n, part, end, self.current = pos['n'], pos.pop('part'), pos.pop('end'), pos.pop('toc')
        self.pos = self._with_path(pos)
        self.path = self.pos['path']
        sizes = self.doc.sizes
        pct = 1 if end else (sum(sizes[:n]) + part * sizes[n]) / sum(sizes)
        self.record.update(pos=self.pos, pct=pct)
        self.app.touch()
        self.l_pct.set_text('%d%%' % round(100 * pct))
        self.progress.set_fraction(pct)
        self.l_chapter.set_text(self.doc.toc[self.current][1] if self.doc.kind == 'epub' and self.current >= 0 else '')
        self._sync()

    def _sync(self):
        """Wyróżnienie bieżącej pozycji spisu i stan przycisku zakładki."""
        here = bool(self._here())
        toggle_class(self.b_mark, 'on', here)
        self.b_mark.get_image().set_from_icon_name('jkk-bookmark-%s-symbolic' % ('on' if here else 'add'), Gtk.IconSize.MENU)
        self.b_mark.set_tooltip_text(tr('Usuń zakładkę (Ctrl+D)') if here else tr('Dodaj zakładkę (Ctrl+D)'))
        row = self.toc.get_row_at_index(self.current) if self.current >= 0 else None
        if row and row is not self.toc.get_selected_row():
            self.toc.select_row(row)
            a = row.get_allocation()
            adj = self.toc.get_parent().get_parent().get_vadjustment()
            adj.clamp_page(a.y - 40, a.y + a.height + 40)

    def _policy(self, _w, decision, kind):
        if kind == WK.PolicyDecisionType.RESPONSE:
            return False
        action = decision.get_navigation_action()
        uri = action.get_request().get_uri()
        clicked = action.get_navigation_type() == WK.NavigationType.LINK_CLICKED
        if kind == WK.PolicyDecisionType.NAVIGATION_ACTION and not clicked and self.doc and (
                uri == self.page or uri in self.urls):
            decision.use()
        else:
            decision.ignore()
            if clicked and self.doc:
                self.follow(uri)
        return True

    def follow(self, uri):
        if uri.startswith('reader://'):
            _host, path, frag = from_url(uri)
            path = '/' + path if self.doc.kind == 'md' else path
            if path in self.doc.chapters:
                self.go(path, {'id': frag} if frag else self.TOP)
            elif self.doc.kind == 'md' and os.path.splitext(path)[1].lower() in EXTENSIONS:
                self._follow_file(path, frag)
            elif self.doc.kind == 'md' and self.record.get('url'):
                self._follow_file(path, frag)
        elif uri.partition(':')[0] in ('http', 'https', 'mailto'):
            Gtk.show_uri_on_window(self, uri, Gtk.get_current_event_time())

    def _follow_file(self, path, frag):
        """Odnośnik do innego pliku; w dokumencie z sieci prowadzi do sieci."""
        url = self.record.get('url')
        if not url:
            return self.app.open_path(path, self, frag)
        target = remote.relative(url, self.file, path)
        if os.path.splitext(path)[1].lower() in EXTENSIONS:
            self.app.open_url(target, self, frag)
        else:
            Gtk.show_uri_on_window(self, target, Gtk.get_current_event_time())

    def _context_menu(self, _w, _menu, event, hit):
        """Własny dymek zamiast menu WebKita: Gtk.Menu przechwytuje klawiaturę i blokuje globalne skróty, np. Print Screen."""
        link = hit.get_link_uri() if hit.context_is_link() else ''
        _ok, x, y = event.get_coords() if event else (False, 0, 0)
        self._show_context(x, y, hit.context_is_selection(), link)
        return True

    def _show_context(self, x, y, selected, link=''):
        rows = []
        if selected:
            rows += [(tr('Kopiuj'), 'edit-copy-symbolic', lambda: self.web.execute_editing_command('Copy')),
                     (tr('Zakładka w tym miejscu'), 'jkk-bookmark-add-symbolic', lambda: self._js('jkk.markSelection()'))]
            if Gio.AppInfo.get_default_for_uri_scheme('ai'):
                rows.append((tr('Zapytaj AI'), 'jkk-ai-symbolic', lambda: self._js('jkk.ask()')))
            rows += [(tr(name), icon, lambda n=n: self._js('jkk.lookup(%d)' % n))
                     for n, (name, icon, _url) in enumerate(LOOKUP)]
        if link and not link.startswith('reader:'):
            rows.append((tr('Kopiuj adres odnośnika'), 'edit-copy-symbolic',
                         lambda: Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD).set_text(link, -1)))
        self._hide_context()
        if not rows:
            return
        # Zwykły widżet w nakładce: Gtk.Popover na X11 zasłania też pas tekstu wokół siebie.
        self.context = box(*(self._menu_row(t, self._hide_context, fn, icon) for t, icon, fn in rows), vertical=True, css='menu',
                           halign=Gtk.Align.START, valign=Gtk.Align.START)
        self.context.show_all()
        size, area = self.context.get_preferred_size()[1], self.view.get_allocation()
        self.context.set_margin_start(max(0, min(int(x), area.width - size.width - 4)))
        self.context.set_margin_top(max(0, min(int(y) + 4, area.height - size.height - 4)))
        self.view.add_overlay(self.context)
        self.context.get_children()[0].grab_focus()

    def _hide_context(self):
        if self.context:
            self.context.destroy()
            self.context = None
            self.web.grab_focus()

    @staticmethod
    def _menu_row(text, close, fn, icon=None):
        b = Gtk.Button(label=text, xalign=0)
        if icon:
            b.set_image(Gtk.Image.new_from_icon_name(icon, Gtk.IconSize.MENU))
            b.set_always_show_image(True)
        b.connect('clicked', lambda _b: (close(), fn()))
        return b

    def _pressed(self, _w, event):
        """Boczne przyciski myszy: wstecz i dalej; każdy inny klik poza menu tylko je zamyka."""
        if event.button in (8, 9):
            (self.go_back if event.button == 8 else self.go_forward)()
            return True
        self._hide_context()
        return False

    def _scrolled(self, _w, event):
        """Ctrl i kółko: rozmiar czcionki. Płynne przewijanie przychodzi w ułamkach, więc zbiera się do pełnego ząbka."""
        self._hide_context()
        if not event.state & Gdk.ModifierType.CONTROL_MASK:
            self.wheel = 0
            return False
        smooth, _dx, dy = event.get_scroll_deltas()
        self.wheel += dy if smooth else {Gdk.ScrollDirection.UP: -1, Gdk.ScrollDirection.DOWN: 1}.get(event.direction, 0)
        steps = int(self.wheel)
        if steps:
            self.wheel -= steps
            self.app.set_size(self.app.size - steps)
        return True

    # --- poruszanie się

    def go(self, path, target, push=True):
        if not self.doc or path not in self.doc.chapters:
            return
        if push:
            self._remember()
        if self.ready:
            self._js('jkk.go(%s)' % json.dumps({**target, 'n': self.doc.chapters.index(path)}))
        else:
            self._load(path, target)

    def go_back(self):
        self._travel(self.back, self.forward)

    def go_forward(self):
        self._travel(self.forward, self.back)

    def _travel(self, source, other):
        if self.doc and self.pos and source:
            other.append(self.pos)
            pos = source.pop()
            self.go(pos['path'], pos, push=False)

    def _remember(self):
        if self.pos:
            self.back, self.forward = self.back[-99:] + [self.pos], []

    def _go_toc(self, k):
        # Numer pozycji jedzie z celem: dwie pozycje mogą leżeć na tej samej wysokości
        _depth, _text, path, frag = self.doc.toc[k]
        self.go(path, {**({'id': frag} if frag else self.TOP), 'toc': k})

    def _step(self, by):
        if self.doc:
            toc = self.doc.toc
            here = toc[self.current][2:] if self.current >= 0 else None
            k = self.current + by
            while 0 <= k < len(toc) and toc[k][2:] == here:  # „Część 1” i jej „Rozdział 1” to często to samo miejsce
                k += by
            if 0 <= k < len(toc):
                self._go_toc(k)

    def next(self):
        self._step(1)

    def prev(self):
        self._step(-1)

    def _fill_side(self):
        if not self.doc or self.toc.get_children():
            return
        for entry in self.doc.toc:
            row = Gtk.ListBoxRow(tooltip_text=entry[1])
            row.add(label(entry[1], margin_start=14 * min(entry[0], 5)))
            self.toc.add(row)
        self.toc.show_all()
        self._fill_marks()
        if self.pos:
            GLib.idle_add(lambda: self.doc and self._sync() and False)

    def _panel(self, name):
        if not self.doc:
            return
        hide = self.side.get_visible() and self.tabs.get_visible_child_name() == name
        self._show_side('' if hide else name)
        (self.web if hide else {'toc': self.toc, 'marks': self.marks, 'recent': self.history}[name]).grab_focus()

    def _show_side(self, name):
        """Panel 'toc', 'marks' lub 'recent'; pusta nazwa go chowa. Stan wraca przy następnym otwarciu.

        Na pełnym ekranie panel jest chwilowy: zapamiętany zostaje ten ze zwykłego okna."""
        if not self.full:
            self.app.state['side'] = name
            self.app.touch()
        if name:
            self.side.set_no_show_all(False)
            self.side.show_all()
            self.tabs.set_visible_child_name(name)
        else:
            self.side.hide()

    def _tab_changed(self, tabs, _prop):
        if self.side.get_visible() and not self.full:
            self.app.state['side'] = tabs.get_visible_child_name()
            self.app.touch()

    def _side_resized(self, split, _prop):
        if self.side.get_visible():
            self.app.state['side_width'] = split.get_position()
            self.app.touch()

    def toggle_toc(self):
        self._panel('toc')

    def toggle_marks(self):
        self._panel('marks')

    def toggle_recent(self):
        self._panel('recent')

    # --- zakładki

    def _here(self):
        """Zakładki bieżącego bloku, od najbliższej; w długim akapicie może być ich kilka."""
        marks = self.app.state['docs'].get(self.file, {}).get('marks', ())  # bez record: odświeżenie nie przywraca usuniętych z historii
        return self.pos and sorted((m for m in marks if (m['path'], m['i']) == (self.pos['path'], self.pos['i'])),
                                   key=lambda m: abs(m['f'] - self.pos['f']))

    def toggle_mark(self):
        if not self.pos:
            return
        marks, here = self.record['marks'], self._here()
        if here:
            marks.remove(here[0])
            self._marks_changed()
        else:
            self._add_mark(self.pos)

    def _add_mark(self, pos):
        marks = self.record['marks']
        if not any((m['path'], m['i'], m['f']) == (pos['path'], pos['i'], pos['f']) for m in marks):
            marks.append({**pos, 'chapter': self.doc.toc[self.current][1] if self.current >= 0 else ''})
            self.group = self.file
            self._marks_changed()
        toggle_class(self.b_marks, 'on', True)  # mignięcie: zakładka dodana, choć lista bywa ukryta
        GLib.timeout_add(900, lambda: toggle_class(self.b_marks, 'on', False))

    def _marks_changed(self):
        order = {c: n for n, c in enumerate(self.doc.chapters)}
        self.record['marks'].sort(key=lambda m: (order.get(m['path'], len(order)), m['i'], m['f']))
        self.app.marks_changed()

    def _fill_marks(self):
        """Akordeon: dokumenty z zakładkami, bieżący na górze; rozwinięty najwyżej jeden."""
        clear(self.marks)
        docs = [(path, d) for path, d in self.app.state['docs'].items() if d['marks']]
        for path, d in sorted(docs, key=lambda e: (e[0] != self.file, -e[1]['opened'])):
            shown = path == self.group
            head = widget(Gtk.ListBoxRow(tooltip_text=d.get('url') or path, selectable=False), 'group')
            head.file, head.mark = path, None
            head.add(box(Gtk.Image.new_from_icon_name('pan-%s-symbolic' % ('down' if shown else 'end'), Gtk.IconSize.MENU),
                         label(d['title'], hexpand=True), label(str(len(d['marks'])), 'dim'), spacing=4))
            self.marks.add(head)
            for m in d['marks'] if shown else ():
                row = Gtk.ListBoxRow(tooltip_text=m['text'])
                row.file, row.mark = path, m
                row.add(box(box(label(m['text'] or tr('(obraz)')), label(m['chapter'], 'dim'), vertical=True, hexpand=True),
                            button('window-close-symbolic', tr('Usuń zakładkę'),
                                   lambda marks=d['marks'], m=m: (marks.remove(m), self.app.marks_changed())), margin_start=20))
                self.marks.add(row)
        self.marks.show_all()

    def _pick_mark(self, row):
        if row.mark:
            return self.app.open_mark(row.file, row.mark, self)
        self.group = None if self.group == row.file else row.file
        path = row.file
        self._fill_marks()
        next(r for r in self.marks.get_children() if r.file == path).grab_focus()

    # --- wyszukiwanie: Python wskazuje części książki z tekstem, trafienia w nich obsługuje page.js

    def find_open(self):
        if self.doc:
            self.find.set_no_show_all(False)
            self.find.show_all()
            self.entry.grab_focus()

    def find_next(self):
        self.search(self.entry.get_text(), 1)

    def find_prev(self):
        self.search(self.entry.get_text(), -1)

    def search(self, text, step):
        text = ' '.join(text.split())
        if not self.doc or not text:
            return
        if text != self.query:
            wanted = text.casefold()
            hits = [i for i in range(len(self.doc.chapters)) if wanted in self.doc.text(i).casefold()]
            toggle_class(self.entry, 'error', not hits)
            if not hits:
                return self._find_clear()
            self.query, self.hits = text, hits
            self._remember()
        self._js('jkk.find(%s, %d, %s)' % (json.dumps(self.query), step, json.dumps(self.hits)))

    def _find_clear(self):
        self.query = ''
        self._js('jkk.clear()')

    # --- wygląd i okno

    def bigger(self):
        self.app.set_size(self.app.size + 1)

    def smaller(self):
        self.app.set_size(self.app.size - 1)

    def normal(self):
        self.app.set_size(SIZE)

    def narrower(self):
        self.app.set_column(self.app.column - .1)

    def wider(self):
        self.app.set_column(self.app.column + .1)

    def cycle_theme(self):
        names = list(THEMES)
        self.app.set_theme(names[(names.index(self.app.theme) + 1) % len(names)])

    def toggle_full(self):
        (self.unfullscreen if self.full else self.fullscreen)()

    def _window_state(self, _w, event):
        states = Gdk.WindowState
        self.full = bool(event.new_window_state & states.FULLSCREEN)
        if event.changed_mask & (states.FULLSCREEN | states.MAXIMIZED) and not self.closing:
            self.app.state['window'] = 'full' if self.full else 'max' if event.new_window_state & states.MAXIMIZED else ''
            self.app.touch()
        if event.changed_mask & states.FULLSCREEN and self.doc and not self.closing:
            focused = self.side.get_focus_child()
            self._show_side('' if self.full else self.app.state.get('side'))
            if self.full and focused:
                self.web.grab_focus()

    def escape(self):
        if self.popover.get_visible():
            self.popover.popdown()
        elif self.context:
            self._hide_context()
        elif self.note:
            self._js('jkk.closeNote()')
        elif self.find.get_visible():
            self.find.hide()
            self._find_clear()
            self.web.grab_focus()
        elif self.full:
            self.unfullscreen()
        elif self.side.get_visible():
            self._show_side('')
            self.web.grab_focus()

    def show_keys(self):
        grid = Gtk.Grid(row_spacing=7, column_spacing=24, margin=20)
        for n, (keys, text, _name) in enumerate(self.KEYS):
            grid.attach(label(Gtk.accelerator_get_label(*Gtk.accelerator_parse(keys.split()[0])), 'dim'), 0, n, 1, 1)
            grid.attach(label(tr(text)), 1, n, 1, 1)
        win = widget(Gtk.Window(title=tr('Skróty klawiszowe'), transient_for=self, resizable=False, destroy_with_parent=True,
                                type_hint=Gdk.WindowTypeHint.DIALOG), 'jkk')
        win.connect('key-press-event', lambda w, e: e.keyval in (Gdk.KEY_Escape, Gdk.KEY_F1) and (w.destroy() or True))
        win.add(grid)
        win.show_all()
        self.keys_window = win

    def _closing(self, *_a):
        if self.loading:
            self.loading.cancel()
        self.closing = True  # zamykanie też zmienia stan okna, tego już nie zapamiętujemy
        if not self.is_maximized() and not self.full:
            self.app.state['size'] = list(self.get_size())
            self.app.touch()
        self._drop_doc()


class Reader(Gtk.Application):
    def __init__(self, flags=Gio.ApplicationFlags.HANDLES_OPEN):
        super().__init__(application_id='pl.katnik.JkkReader', flags=flags)
        self.docs, self.count, self.timer, self.sending = {}, 0, 0, False

    def do_startup(self):
        Gtk.Application.do_startup(self)
        self.state = state.load()
        texts.use(self.state.get('lang'))
        GLib.set_application_name(tr('Czytnik'))
        self.zoom, self.font = self.state.get('zoom', 1), self.state.get('font', '')
        self.column = self.state.get('column', 1)
        self.theme = self.state.get('theme')
        if self.theme not in THEMES:
            self.theme = 'dark' if self._system_dark() else 'light'
        self.context = WK.WebContext.new_ephemeral()
        self.context.set_cache_model(WK.CacheModel.DOCUMENT_VIEWER)
        self.context.register_uri_scheme('reader', self._serve)
        # Druga linia obrony obok CSP: cały ruch sieciowy trafia w martwy port.
        self.context.get_website_data_manager().set_network_proxy_settings(
            WK.NetworkProxyMode.CUSTOM, WK.NetworkProxySettings.new('http://127.0.0.1:9', None))
        self.context.connect('download-started', lambda _c, d: d.cancel())
        Gtk.IconTheme.get_default().append_search_path(os.path.join(HERE, 'icons'))
        self.page_css, self.md_css, self.page_js = source('page.css'), source('md.css'), source('page.js')
        self.ui_css = string.Template(source('ui.css'))
        self.provider = Gtk.CssProvider()
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), self.provider,
                                                 Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 1)
        self._apply_theme()
        for sig in (signal.SIGTERM, signal.SIGINT):
            GLib.unix_signal_add(GLib.PRIORITY_HIGH, sig, self.quit)

    def do_activate(self):
        win = next((w for w in self.get_windows() if isinstance(w, Window) and not w.doc), None) or Window(self)
        win.show_start()
        win.present()

    def do_open(self, files, _n, _hint):
        for f in files:
            (self.open_url if remote.is_url(f.get_uri()) else self.open_path)(f.get_path() or f.get_uri())

    def do_shutdown(self):
        self.flush()
        Gtk.Application.do_shutdown(self)

    def open_path(self, path, window=None, frag='', replace=False):
        """replace: w podanym oknie, nawet gdy ma już dokument."""
        path = os.path.abspath(path)
        windows = [w for w in self.get_windows() if isinstance(w, Window)]
        same = next((w for w in windows if w.file == path), None)
        if same:
            if frag:
                same.go(same.doc.chapters[0], {'id': frag})
        else:
            free = window if window and (replace or not window.doc) else next((w for w in windows if not w.doc), None)
            same = free or Window(self)
            same.open(path, frag)
        same.present()
        return same

    def open_recent(self, path, window, replace=False):
        url = self.state['docs'].get(path, {}).get('url')
        if url and not os.path.exists(path):    # kopia zniknęła z pamięci podręcznej
            return self.open_url(url, window)
        return self.open_path(path, window, replace=replace)

    def open_mark(self, path, mark, window):
        """Zakładka z dowolnego dokumentu; dotychczasowe miejsce czytania zostaje pod „wstecz”."""
        win = next((w for w in self.get_windows() if isinstance(w, Window) and w.file == path), None)
        if win:
            win.go(mark['path'], mark)
            return win.present()
        d = self.state['docs'][path]
        place = d.get('pos')
        if os.path.exists(path) or d.get('url'):
            d['pos'] = dict(mark)
        win = self.open_recent(path, window)
        if win.doc and place:
            win.back = [place]

    def marks_changed(self):
        self.touch()
        for w in self.get_windows():
            if isinstance(w, Window) and w.doc and w.pos:
                w._fill_marks()
                w._sync()

    def open_url(self, url, window=None, frag=''):
        """Pobiera świeżą kopię; miejsce czytania i zakładki zostają, bo ścieżka kopii zależy tylko od adresu."""
        url, _, anchor = url.partition('#')
        frag = frag or unquote(anchor)
        windows = [w for w in self.get_windows() if isinstance(w, Window)]
        same = next((w for w in windows if w.doc and w.record.get('url') == url), None)
        if same:
            return self.open_path(same.file, same, frag)
        win = next((w for w in [window, *windows] if w and not w.doc and not w.loading), None) or Window(self)
        win.show_start(tr('Pobieranie: ') + url)

        def done(path, error):
            win.loading = None
            if error:
                return win.doc or win.show_start('%s\n%s' % (url, error))
            opened = self.open_path(path, win, frag)
            if opened.doc:
                opened.record['url'] = url
                self.touch()
        win.loading, win.pending = remote.fetch(url, done), (url, frag)
        win.present()
        return win

    def add_doc(self, doc):
        self.count += 1
        self.docs['d%d' % self.count] = doc
        return 'd%d' % self.count

    def _serve(self, request):
        try:
            host, path, _frag = from_url(request.get_uri())
            doc = self.docs[host]
            mime, data = doc.read('/' + path if doc.kind == 'md' else path)
        except Exception as e:  # treść dokumentu jest niezaufana; brak zasobu nie może wywrócić programu
            return request.finish_error(GLib.Error(tr('Brak zasobu: %s') % e))
        response = WK.URISchemeResponse.new(Gio.MemoryInputStream.new_from_bytes(GLib.Bytes.new(data)), len(data))
        response.set_content_type(mime)
        headers = Soup.MessageHeaders.new(Soup.MessageHeadersType.RESPONSE)
        headers.append('Content-Security-Policy', CSP)
        response.set_http_headers(headers)
        request.finish_with_response(response)

    # --- ustawienia i zapis

    @staticmethod
    def _system_dark():
        if 'dark' in Gtk.Settings.get_default().get_property('gtk-theme-name').lower():
            return True
        schema = Gio.SettingsSchemaSource.get_default().lookup('org.gnome.desktop.interface', True)
        return bool(schema and schema.has_key('color-scheme') and
                    Gio.Settings.new('org.gnome.desktop.interface').get_string('color-scheme') == 'prefer-dark')

    def _apply_theme(self):
        theme = THEMES[self.theme]
        Gtk.Settings.get_default().set_property('gtk-application-prefer-dark-theme', theme['scheme'] == 'dark')
        self.provider.load_from_data(self.ui_css.substitute(theme).encode())
        for w in self.get_windows():
            if isinstance(w, Window):
                w.apply_theme()

    def set_theme(self, name):
        self.theme = self.state['theme'] = name
        self._apply_theme()
        self.touch()

    def set_language(self, name):
        """Okna otwierają się na nowo w tym samym miejscu; teksty są wpisane w widżety przy ich tworzeniu."""
        self.state['lang'] = name
        self.touch()
        old = texts.lang
        texts.use(name)

        def reopen():   # dopiero po obsłużeniu kliknięcia, bo menu znika razem z oknem
            for w in reversed(self.get_windows()):      # od najdawniej używanego, więc bieżące zostaje na wierzchu
                if not isinstance(w, Window):
                    continue
                path, pending, back, forward = w.file, w.loading and w.pending, w.back, w.forward
                place = w.get_position()
                w._closing()
                new = Window(self)
                new.move(*place)
                if path:
                    new.open(path)
                    new.back, new.forward = back, forward
                else:
                    new.show_start()
                if pending:
                    self.open_url(pending[0], new, pending[1])
                new.present()
                w.destroy()
        if texts.lang != old:
            GLib.idle_add(reopen)
        else:
            for w in self.get_windows():
                if isinstance(w, Window) and w.popover.get_visible():
                    w._fill_menu()

    def set_font(self, name):
        self.font = self.state['font'] = name
        for w in self.get_windows():
            if isinstance(w, Window):
                w.apply_theme()
        self.touch()

    @functools.cached_property
    def fonts(self):
        return fonts()

    @property
    def size(self):
        return round(self.zoom * SIZE)

    def set_size(self, px):
        self.zoom = self.state['zoom'] = min(54, max(9, px)) / SIZE
        for w in self.get_windows():
            if isinstance(w, Window) and w.web:
                w.web.set_zoom_level(self.zoom)
            if isinstance(w, Window) and w.popover.get_visible():
                w.show_size()
        self.touch()

    def set_column(self, width):
        """Szerokość kolumny względem domyślnych 64 znaków."""
        self.column = self.state['column'] = round(min(3, max(.4, width)), 2)
        for w in self.get_windows():
            if isinstance(w, Window) and w.doc:
                w._js('window.jkk?.column(%s)' % self.column)
                if w.popover.get_visible():
                    w.show_size()
        self.touch()

    def touch(self):
        """Zapis najpóźniej 2 s po zmianie."""
        if not self.timer:
            self.timer = GLib.timeout_add(2000, self.flush)

    def flush(self):
        if self.timer:
            GLib.source_remove(self.timer)
            self.timer = 0
            try:
                state.save(self.state)
            except OSError as e:
                print(tr('jkk-reader: nie udało się zapisać stanu: %s') % e, file=sys.stderr)
        return False


def main(argv):
    GLib.set_prgname('jkk-reader')
    return Reader().run(argv)
