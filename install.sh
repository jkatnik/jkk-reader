#!/bin/bash
# install.sh            instaluje dla bieżącego użytkownika, bez zmiany programów domyślnych
# install.sh --default  dodatkowo ustawia czytnik jako domyślny dla Markdown i EPUB
# install.sh --remove   usuwa program; historia i zakładki zostają w ~/.local/state/jkk-reader
set -euo pipefail
here=$(dirname "$(realpath "$0")")
data=${XDG_DATA_HOME:-$HOME/.local/share}
bin=$HOME/.local/bin/jkk-reader
desktop=$data/applications/jkk-reader.desktop
icon=$data/icons/hicolor/scalable/apps/jkk-reader.svg
types=(text/markdown application/epub+zip)

refresh() {
  update-desktop-database -q "$data/applications" || true
  gtk-update-icon-cache -qtf "$data/icons/hicolor" 2>/dev/null || true
}

case ${1:-} in
  --remove) rm -f "$bin" "$desktop" "$icon"; refresh; echo "Usunięto."; exit ;;
  ''|--default) ;;
  *) sed -n '2,4s/^# //p' "$0"; exit 1 ;;
esac

/usr/bin/python3 - <<'PY' || { echo "Brakuje zależności: sudo apt install python3-gi gir1.2-gtk-3.0 gir1.2-webkit2-4.1 libmd4c0"; exit 1; }
import ctypes, gi
gi.require_version('Gtk', '3.0'); gi.require_version('Soup', '3.0'); gi.require_version('WebKit2', '4.1')
ctypes.CDLL('libmd4c.so.0')
PY

declare -A before
for t in "${types[@]}"; do before[$t]=$(xdg-mime query default "$t"); done
mkdir -p "$(dirname "$bin")" "$(dirname "$desktop")" "$(dirname "$icon")"
ln -sfn "$here/jkk-reader" "$bin"
cp "$here/jkk-reader.svg" "$icon"
sed "s|@BIN@|$bin|" "$here/jkk-reader.desktop" > "$desktop"
refresh
for t in "${types[@]}"; do
  if [[ ${1:-} == --default ]]; then
    xdg-mime default jkk-reader.desktop "$t"
  elif [[ -n ${before[$t]} && $(xdg-mime query default "$t") != "${before[$t]}" ]]; then
    xdg-mime default "${before[$t]}" "$t"  # sam wpis .desktop nie może przejąć typu pliku
  fi
  echo "$t: $(xdg-mime query default "$t")"
done
echo "Zainstalowano: $bin"
