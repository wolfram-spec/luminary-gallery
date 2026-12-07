# Luminary Photos & Videos

**A private, self-hosted media gallery for your own computer.** Point it at your folders and browse your photos, videos, PDFs / comics and short-form "reels" in a fast, dark, Google-Photos-style web app. No database, no cloud, no installs: just Python and your browser. $\color{red}{\text{Keep these files in the same folder. Change the folder 
location}}$$\color{red}{\text{s in the server.py to your desired Photos/Videos location and then run the make-offline.bat file to downloads everything the page loads from the internet the run the start-gallery and you're good to go.}}$

## Features

- **Photos**: grid view, album/folder browsing with an expandable folder tree, format filters, search, and a lightbox with zoom, next/previous and arrow-key navigation.
- **Slideshow**: play a slideshow of all photos or of a single album (4.5 seconds per photo by default).
- **Videos**: custom player with seeking, volume, speed, theater mode and fullscreen. **Random video** plays something from the whole library or a single folder.
- **Reels**: vertical, phone-shaped, scroll-snap feed for short clips, with like, mute and a progress bar.
- **PDFs & comics**: opens real `.pdf` files (via PDF.js), `.cbz` comic archives, and **any folder of images treated as a document** with pages sorted naturally (1, 2, 3 … 10).
- **Favorites & Likes**: star or like any item. Saved in your browser's `localStorage`.
- **Smart format detection**: file type is read from the file's first bytes, so files with wrong or missing extensions still work. Format filters appear for what you actually have.
- **Streaming with seeking**: the server supports HTTP Range requests, so large videos start instantly and can be scrubbed.
- **Folder-safe**: path traversal is blocked, and the server listens on `127.0.0.1` only (not exposed to your network).

### Supported formats

| Type | Formats |
|---|---|
| Images | JPG/JPEG/JFIF, PNG, GIF, WEBP, BMP, AVIF, HEIC/HEIF, TIFF, ICO, SVG |
| Video / Reels | MP4, M4V, MOV, WEBM, MKV, AVI, OGV, WMV, FLV, MPG/MPEG, 3GP, TS |
| Documents | PDF, CBZ, image folders |

> Actual playback depends on your browser's codecs. For example, HEIC, TIFF, MKV, AVI or WMV may not display in every browser.

## Project files

| File | Purpose |
|---|---|
| `server.py` | Python web server: scans folders, serves files and a JSON API |
| `luminary-gallery.html` | The entire front end (single file, vanilla JS + Tailwind) |
| `start-gallery.bat` | Windows launcher; runs `server.py` using `python` or the `py` launcher |

Keep all three in the same folder.

## Requirements

- **Python 3.7+** (standard library only, nothing to `pip install`)
- A modern browser (Chrome, Edge, Firefox, Safari)
- **Internet connection on first load / each load**: the UI pulls Tailwind CSS, PDF.js, Google Fonts and Material Symbols from CDNs. The media itself never leaves your machine.

## Setup

1. Open `server.py` and edit the block at the top:

   ```python
   PHOTO_FOLDER = r"C:\Photoss"
   VIDEO_FOLDER = r"C:\Videos"
   PDF_FOLDER   = r"C:\PDFs"
   REELS_FOLDER = r"C:\Reels"
   PORT = 8000
   ```

2. Run it:
   - **Windows**: double-click `start-gallery.bat`
   - **Any OS**: `python server.py`
3. Your browser opens `http://localhost:8000` automatically (if not, open it yourself).

Any folder that doesn't exist is skipped with a warning in the console, so you can use just the sections you need. Click **Reload folder** in the sidebar after adding new files; no restart is required.

## How content is organized

- **Photos / Videos / Reels**: scanned recursively. Subfolders become albums and appear in the folder tree.
- **Reels folder**: if it sits inside your video folder, its contents are automatically excluded from Videos.
- **PDFs**:
  - each `.pdf` file is one document
  - each `.cbz` file is one document
  - each folder that directly contains images is one document (pages sorted naturally)

## Keyboard shortcuts

| Where | Keys |
|---|---|
| Photo lightbox | `←` `→` navigate, `Esc` close, `Space` play/pause slideshow |
| Video player | `Space` / `K` play-pause, `←` `→` seek, `↑` `↓` volume, `M` mute, `F` fullscreen, `T` theater mode, `N` / `P` next / previous |
| PDF / comic viewer | `←` `→` pages, `Home` / `End` first / last page, `Esc` close |

## Configuration

- **Slideshow speed**: change `SLIDE_MS` near the top of the script in `luminary-gallery.html`.
- **Port**: change `PORT` in `server.py`.
- **Allow other devices on your network** (phone, TV): change `"127.0.0.1"` to `"0.0.0.0"` at the bottom of `server.py`. Only do this on a trusted network, as there is no login.

## Privacy & security notes

- Everything runs locally; the server only reads the folders you configure.
- Favorites and likes are stored in your browser (`lum_favs`, `lum_likes`), so they are per browser and per device, and clearing site data removes them.
- There is no authentication. Don't expose the port to the internet.

## Troubleshooting

| Problem | Fix |
|---|---|
| "Folders not found" | Check the paths at the top of `server.py` (keep the `r"..."` prefix on Windows paths) |
| `python` not recognized | Install Python from python.org and tick **Add to PATH**, or use `py server.py` |
| Port already in use | Change `PORT` in `server.py` |
| Page looks unstyled | You're offline; the UI needs CDN access for Tailwind and fonts |
| A video won't play | The browser may not support its codec; try converting to MP4 (H.264/AAC) |
| New files don't appear | Click **Reload folder** |

## License

Personal project. Add a license of your choice before sharing.
