# jkk-reader

[Polska wersja](README.pl.md)

A fast, compact reader for Markdown and EPUB files. Read-only.

![Reader window: contents on the left, book text with an illustration and a menu on the selected word](docs/screenshot.png)

- a whole book as one continuous text, no switching between chapters
- subtle highlight of the line under the pointer
- table of contents, search in the whole document
- bookmarks from all documents, grouped by title
- footnotes in a bubble, without jumping around the book
- history that returns to the last reading place
- column and side panel width changed by dragging the edge
- opening files from a URL, including GitHub and GitLab file pages
- sending the open file to a Boox e-reader over the internet
- light, dark and sepia themes, choice of font and font size (menu)
- interface in English and Polish: follows the system, can be changed in the menu
- scripts in documents do not run and documents have no network access, so remote images are not shown

## Installation

```bash
curl -fsSL https://raw.githubusercontent.com/jkatnik/jkk-reader/main/install.sh | bash
```

Installs for the current user, without `sudo`: the program goes to `~/.local/share/jkk-reader`, to the menu and to “Open with”. The same command updates the program to the latest version. Options go after `bash -s --`:

```bash
# also make it the default program for .md and .epub
curl -fsSL https://raw.githubusercontent.com/jkatnik/jkk-reader/main/install.sh | bash -s -- --default

# remove the program; history and bookmarks stay
curl -fsSL https://raw.githubusercontent.com/jkatnik/jkk-reader/main/install.sh | bash -s -- --remove
```

You can read the script first: [install.sh](install.sh). You can also install from a copy of the repository; the program then runs directly from it:

```bash
git clone https://github.com/jkatnik/jkk-reader.git && cd jkk-reader && ./install.sh
```

Requires packages that come with a standard Linux Mint 22 Cinnamon: Python 3 with PyGObject, GTK 3, WebKitGTK 4.1, libmd4c. The installer checks for them.

## Usage

```bash
jkk-reader book.epub notes.md
jkk-reader https://example.com/README.md
jkk-reader              # recently read
```

## Shortcuts

| Key | Action |
|---|---|
| Ctrl+O | open file |
| Ctrl+L | open URL |
| Ctrl+H | history |
| F9 | table of contents |
| Ctrl+B | bookmark list |
| Ctrl+D | add or remove bookmark |
| right button on a selection | copy, bookmark, ask AI, search Google, Wikipedia, YouTube, Google Maps |
| Space, Page Down, Page Up | scroll through the whole book |
| Ctrl+Page Down, Ctrl+Page Up | next, previous contents entry |
| Alt+Left, Alt+Right or side mouse buttons | back, forward |
| Ctrl+F, F3, Shift+F3 | find, next, previous |
| Ctrl+plus, Ctrl+minus, Ctrl+0, Ctrl+mouse wheel | font size: larger, smaller, default |
| Ctrl+[, Ctrl+] or dragging the edge | narrower, wider column; double-click on the edge resets it |
| Ctrl+T | change theme |
| F11 | full screen |
| F1 | list of shortcuts |
| Esc, Ctrl+W | close panel, close window |

## Ask AI

Right button on a selection → “Ask AI” opens the default assistant with a ready question asking for an explanation. It includes the title, author, chapter, the selection and up to 1000 characters of text before and after it. Nothing is sent on its own: you can change the question, and you confirm it in the assistant’s window.

The item is in the menu only when the system has a program that handles `ai:` addresses (`xdg-mime query default x-scheme-handler/ai`).

## Sending to Boox

The “Send to Boox” icon in the toolbar sends the open EPUB through the send2boox service; on the device the book shows up under “Push”. A Markdown file is sent as `.txt`, without images. The first time, enter the email or phone number of your Boox account and the code you receive. The device must be signed in to the same account, on the same server.

- The file goes to the device maker’s servers. The limit is 200 MB.
- The login token is kept in the system keyring (the “Reader: Boox account” entry); removing the entry signs you out. The `gir1.2-secret-1` package is needed.
- The API is unofficial, so the maker may change it. It was described by the [onyx-send2boox](https://github.com/hrw/onyx-send2boox) and [my-boox](https://github.com/Tormen/my-boox) projects.

## Data

History, bookmarks and settings: `~/.local/state/jkk-reader/state.json`. Copies of documents from the web: `~/.cache/jkk-reader/`.

## Tests

```bash
./test.py      # documents, state, translations
./test_ui.py   # real windows, about 8 s
```

## License

Copyright © 2026 Jarosław Kątnik

[GNU GPL version 3](LICENSE) (`GPL-3.0-only`): you may use, change and distribute the program for any purpose, and whoever distributes a changed version makes its source available under the same license. The program comes with no warranty.
