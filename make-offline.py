#!/usr/bin/env python3
"""Luminary: make the gallery work with NO internet.
Run this ONCE on a PC that has internet, in the same folder as server.py:
    python make-offline.py
It downloads Tailwind, PDF.js, the fonts and the icon font into a 'vendor' folder,
then edits luminary-gallery.html and server.py to use them. Backups are made first.
"""
import os, re, shutil, sys, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
VENDOR = os.path.join(HERE, "vendor")
FONTS = os.path.join(VENDOR, "fonts")
HTML = os.path.join(HERE, "luminary-gallery.html")
SERVER = os.path.join(HERE, "server.py")
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")  # a modern browser, so Google sends woff2 fonts

def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()

def save(path, data, min_size=0):
    if len(data) < min_size:
        raise RuntimeError(f"Download looks wrong (too small): {os.path.basename(path)}")
    with open(path, "wb") as f:
        f.write(data)
    print(f"  saved {os.path.relpath(path, HERE)}  ({len(data)//1024} KB)")

def localize_css(css_url, out_name):
    """Download a Google Fonts stylesheet + every font file it uses, rewrite it to local paths."""
    css = fetch(css_url).decode("utf-8")
    urls = list(dict.fromkeys(re.findall(r"url\((https://[^)]+)\)", css)))
    for i, u in enumerate(urls):
        fname = f"{out_name}-{i}-{u.rsplit('/', 1)[-1].split('?')[0]}"
        save(os.path.join(FONTS, fname), fetch(u), 500)
        css = css.replace(u, "/vendor/fonts/" + fname)
    save(os.path.join(VENDOR, out_name + ".css"), css.encode("utf-8"), 100)

# (what to find in the HTML, what to put there)
HTML_EDITS = [
    ('src="https://cdn.tailwindcss.com?plugins=forms"', 'src="/vendor/tailwind.js"'),
    ('src="https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.min.js"', 'src="/vendor/pdf.min.js"'),
    ("'https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.worker.min.js'", "'/vendor/pdf.worker.min.js'"),
]
FONT_LINKS = [("family=Afacad+Flux", "/vendor/fonts.css"), ("family=Material+Symbols+Outlined", "/vendor/icons.css")]

SERVER_SNIPPET = '''        if path.startswith("/vendor/"):  # offline libraries (added by make-offline.py)
            vroot = os.path.realpath(os.path.join(HERE, "vendor"))
            vfull = os.path.realpath(os.path.join(vroot, urllib.parse.unquote(path[8:])))
            if not vfull.startswith(vroot + os.sep) or not os.path.isfile(vfull):
                return self.send(404, "text/plain", b"Not found")
            vt = {".js": "application/javascript", ".css": "text/css", ".woff2": "font/woff2",
                  ".woff": "font/woff", ".ttf": "font/ttf"}.get(os.path.splitext(vfull)[1].lower(), "application/octet-stream")
            return self.serve_file(vfull, vt)
'''
ANCHOR = '        if path == "/api/list":'

def patch_html(html):
    for old, new in HTML_EDITS:
        html = html.replace(old, new)
    for key, local in FONT_LINKS:
        html = re.sub(r'href="https://fonts\.googleapis\.com/css2\?' + re.escape(key) + r'[^"]*"', f'href="{local}"', html)
    return html

def patch_server(src):
    if "/vendor/" in src:
        return src, False
    if ANCHOR not in src:
        raise RuntimeError("Could not find the place to patch in server.py (was it changed?)")
    return src.replace(ANCHOR, SERVER_SNIPPET + ANCHOR, 1), True

def main():
    for p in (HTML, SERVER):
        if not os.path.isfile(p):
            sys.exit(f"Missing file: {p}\nPut make-offline.py in the same folder as server.py")
    os.makedirs(FONTS, exist_ok=True)
    try:
        print("1/4 Downloading Tailwind and PDF.js ...")
        save(os.path.join(VENDOR, "tailwind.js"), fetch("https://cdn.tailwindcss.com?plugins=forms"), 100000)
        base = "https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/"
        save(os.path.join(VENDOR, "pdf.min.js"), fetch(base + "pdf.min.js"), 100000)
        save(os.path.join(VENDOR, "pdf.worker.min.js"), fetch(base + "pdf.worker.min.js"), 100000)
        print("2/4 Downloading fonts ...")
        localize_css("https://fonts.googleapis.com/css2?family=Afacad+Flux:wght@500;600;700&family=Instrument+Sans:wght@400;500;600&display=swap", "fonts")
        print("3/4 Downloading icon font ...")
        localize_css("https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:wght,FILL@100..700,0..1&display=block", "icons")
    except Exception as e:
        sys.exit(f"\nDOWNLOAD FAILED: {e}\nCheck your internet connection and run this again. Nothing was changed.")

    print("4/4 Updating luminary-gallery.html and server.py ...")
    with open(HTML, encoding="utf-8") as f: html = f.read()
    with open(SERVER, encoding="utf-8") as f: srv = f.read()
    new_html = patch_html(html)
    new_srv, srv_changed = patch_server(srv)
    for p in (HTML, SERVER):
        if not os.path.exists(p + ".bak"):
            shutil.copy2(p, p + ".bak")
    with open(HTML, "w", encoding="utf-8", newline="") as f: f.write(new_html)
    if srv_changed:
        with open(SERVER, "w", encoding="utf-8", newline="") as f: f.write(new_srv)
    left = re.findall(r'(?:src|href)="https?://[^"]+"', new_html)
    print("\nDONE. Restart the gallery (close the black window, run start-gallery.bat).")
    if left:
        print("Note: these external links remain in the HTML:", *left, sep="\n  ")

if __name__ == "__main__":
    main()
