#!/bin/bash
# Uruchomiony z katalogu projektu podpina program z tego katalogu;
# uruchomiony przez curl | bash pobiera go do ~/.local/share/jkk-reader.
set -euo pipefail

# say POLSKI ANGIELSKI: komunikat w języku systemu
language=${LANGUAGE:-${LC_ALL:-${LC_MESSAGES:-${LANG:-}}}}
say() { if [[ $language == pl* ]]; then echo "$1"; else echo "$2"; fi; }

usage='install.sh            instaluje dla bieżącego użytkownika, bez zmiany programów domyślnych
install.sh --default  dodatkowo ustawia czytnik jako domyślny dla Markdown i EPUB
install.sh --remove   usuwa program; historia i zakładki zostają w ~/.local/state/jkk-reader'
usage_en='install.sh            installs for the current user, default programs stay unchanged
install.sh --default  also makes the reader the default program for Markdown and EPUB
install.sh --remove   removes the program; history and bookmarks stay in ~/.local/state/jkk-reader'
archive=https://github.com/jkatnik/jkk-reader/archive/refs/heads/main.tar.gz
data=${XDG_DATA_HOME:-$HOME/.local/share}
app=$data/jkk-reader
bin=$HOME/.local/bin/jkk-reader
desktop=$data/applications/jkk-reader.desktop
icon=$data/icons/hicolor/scalable/apps/jkk-reader.svg
types=(text/markdown application/epub+zip)
self=${BASH_SOURCE[0]:-}  # puste, gdy skrypt przychodzi potokiem; w funkcji miałoby inną wartość

refresh() {
  update-desktop-database -q "$data/applications" || true
  gtk-update-icon-cache -qtf "$data/icons/hicolor" 2>/dev/null || true
}

# xdg-mime query źle odpowiada dla application/epub+zip; menedżery plików pytają Gio.
default_app() {
  /usr/bin/python3 -c 'import sys; from gi.repository import Gio; a = Gio.AppInfo.get_default_for_type(sys.argv[1], False); print(a.get_id() if a else "")' "$1"
}

drop_copy() {
  if [[ -f $app/reader/app.py ]]; then rm -rf "$app"; fi
}

download() {
  local tmp
  mkdir -p "$data"
  tmp=$(mktemp -d "$data/jkk-reader.XXXXXX")
  if ! curl -fsSL "$archive" | tar -xz -C "$tmp" --strip-components=1 || [[ ! -f $tmp/reader/app.py ]]; then
    rm -rf "$tmp"
    say "Nie udało się pobrać programu: $archive" "Could not download the program: $archive" >&2
    exit 1
  fi
  drop_copy
  mv -T "$tmp" "$app"
  chmod 755 "$app"
}

# Całość w funkcji: przerwane pobieranie przez curl | bash niczego nie uruchomi.
main() {
  case ${1:-} in
    --remove) rm -f "$bin" "$desktop" "$icon"; drop_copy; refresh; say "Usunięto." "Removed."; exit ;;
    ''|--default) ;;
    *) say "$usage" "$usage_en"; exit 1 ;;
  esac

  local packages='sudo apt install python3-gi gir1.2-gtk-3.0 gir1.2-webkit2-4.1 libmd4c0'
  /usr/bin/python3 - <<'PY' || { say "Brakuje zależności: $packages" "Missing dependencies: $packages"; exit 1; }
import ctypes, gi
gi.require_version('Gtk', '3.0'); gi.require_version('Soup', '3.0'); gi.require_version('WebKit2', '4.1')
ctypes.CDLL('libmd4c.so.0')
PY

  local here t
  if [[ -n $self ]]; then
    here=$(dirname "$(realpath "$self")")
  else
    download
    here=$app
  fi

  declare -A before
  for t in "${types[@]}"; do before[$t]=$(default_app "$t"); done
  mkdir -p "$(dirname "$bin")" "$(dirname "$desktop")" "$(dirname "$icon")"
  ln -sfn "$here/jkk-reader" "$bin"
  cp "$here/jkk-reader.svg" "$icon"
  sed "s|@BIN@|$bin|" "$here/jkk-reader.desktop" > "$desktop"
  refresh
  for t in "${types[@]}"; do
    if [[ ${1:-} == --default ]]; then
      xdg-mime default jkk-reader.desktop "$t"
    elif [[ -n ${before[$t]} && $(default_app "$t") != "${before[$t]}" ]]; then
      xdg-mime default "${before[$t]}" "$t"  # sam wpis .desktop nie może przejąć typu pliku
    fi
    echo "$t: $(default_app "$t")"
  done
  say "Zainstalowano: $bin" "Installed: $bin"
  [[ :$PATH: == *:$HOME/.local/bin:* ]] || say "Polecenie jkk-reader zadziała w terminalu po ponownym zalogowaniu; w menu program jest od razu." \
    "The jkk-reader command will work in the terminal after you log in again; the program is in the menu right away."
}

main "$@"
