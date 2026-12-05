#!/usr/bin/env python3
"""Luminary Photos & Videos server. No installs needed (Python 3.7+).
Run:  python server.py     then open  http://localhost:8000
"""
import os, re, json, zipfile, webbrowser, urllib.parse
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

# ============ EDIT THIS SECTION ============
PHOTO_FOLDER = r"D:\OffGrid-Resources\plex\media\Images"   # top folder of your photos
VIDEO_FOLDER = r"D:\OffGrid-Resources\plex\media\Videos"   # top folder of your videos (change me)
PDF_FOLDER   = r"D:\OffGrid-Resources\plex\media\PDFs"     # image subfolders and .cbz files = PDFs (change me)
REELS_FOLDER = r"D:\OffGrid-Resources\plex\media\Reels"    # top folder of your reels (change me)
PORT = 8000
# ===========================================

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.realpath(PHOTO_FOLDER)
VROOT = os.path.realpath(VIDEO_FOLDER)
PROOT = os.path.realpath(PDF_FOLDER)
RROOT = os.path.realpath(REELS_FOLDER)
name_of = lambda r, d: os.path.basename(r.rstrip("\\/")) or d
ROOT_NAME, VROOT_NAME = name_of(ROOT, "Images"), name_of(VROOT, "Videos")
PROOT_NAME, RROOT_NAME = name_of(PROOT, "PDFs"), name_of(RROOT, "Reels")

IMG_MIME = {"JPG": "image/jpeg", "PNG": "image/png", "GIF": "image/gif", "WEBP": "image/webp", "BMP": "image/bmp",
            "AVIF": "image/avif", "HEIC": "image/heic", "TIFF": "image/tiff", "ICO": "image/x-icon", "SVG": "image/svg+xml"}
IMG_EXT = {"jpg": "JPG", "jpeg": "JPG", "jfif": "JPG", "png": "PNG", "gif": "GIF", "webp": "WEBP", "bmp": "BMP", "avif": "AVIF",
           "heic": "HEIC", "heif": "HEIC", "tif": "TIFF", "tiff": "TIFF", "ico": "ICO", "svg": "SVG"}
VID_MIME = {"MP4": "video/mp4", "M4V": "video/mp4", "MOV": "video/mp4", "WEBM": "video/webm", "MKV": "video/x-matroska",
            "AVI": "video/x-msvideo", "OGV": "video/ogg", "WMV": "video/x-ms-wmv", "FLV": "video/x-flv",
            "MPG": "video/mpeg", "3GP": "video/3gpp", "TS": "video/mp2t"}
VID_EXT = {"mp4": "MP4", "m4v": "M4V", "mov": "MOV", "webm": "WEBM", "mkv": "MKV", "avi": "AVI", "ogv": "OGV", "wmv": "WMV",
           "flv": "FLV", "mpg": "MPG", "mpeg": "MPG", "3gp": "3GP", "ts": "TS"}
MIME = {**IMG_MIME, **VID_MIME, "PDF": "application/pdf"}

def head(path, n=256):
    try:
        with open(path, "rb") as f:
            return f.read(n)
    except OSError:
        return b""

def detect_image(path):
    return image_type(head(path), path)

def image_type(b, path):
    """Real image format from the first bytes, falling back to the extension."""
    if b[:3] == b"\xff\xd8\xff": return "JPG"
    if b[:8] == b"\x89PNG\r\n\x1a\n": return "PNG"
    if b[:4] == b"GIF8": return "GIF"
    if b[:4] == b"RIFF" and b[8:12] == b"WEBP": return "WEBP"
    if b[:2] == b"BM": return "BMP"
    if b[4:8] == b"ftyp":
        if b[8:12] in (b"avif", b"avis"): return "AVIF"
        if b[8:12] in (b"heic", b"heix", b"mif1", b"msf1", b"hevc"): return "HEIC"
    if b[:4] in (b"II*\x00", b"MM\x00*"): return "TIFF"
    if b[:4] == b"\x00\x00\x01\x00": return "ICO"
    if b"<svg" in b.lower(): return "SVG"
    return IMG_EXT.get(os.path.splitext(path)[1].lstrip(".").lower())

def detect_video(path):
    """Real video container from the file's first bytes, falling back to the extension."""
    b = head(path)
    if b[4:8] == b"ftyp" and b[8:12] not in (b"avif", b"avis", b"heic", b"heix", b"mif1", b"msf1", b"hevc"):
        return "MOV" if b[8:12] == b"qt  " else ("M4V" if b[8:12] == b"M4V " else "MP4")
    if b[:4] == b"\x1aE\xdf\xa3": return "WEBM" if b"webm" in b else "MKV"
    if b[:4] == b"RIFF" and b[8:12] == b"AVI ": return "AVI"
    if b[:4] == b"OggS": return "OGV"
    if b[:4] == b"0&\xb2u": return "WMV"
    if b[:3] == b"FLV": return "FLV"
    return VID_EXT.get(os.path.splitext(path)[1].lstrip(".").lower())

def detect_pdf(path):
    if b"%PDF-" in head(path, 1024): return "PDF"
    return "PDF" if path.lower().endswith(".pdf") else None

def natkey(s):
    """Natural sort: 1, 2, 3 ... 10 (not 1, 10, 2)."""
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", s.lower())]

_cbz_cache = {}
def cbz_entries(full):
    """Sorted list of image names inside a .cbz (zip) file."""
    key = (full, os.path.getmtime(full))
    if key not in _cbz_cache:
        with zipfile.ZipFile(full) as zf:
            names = [i.filename for i in zf.infolist()
                     if not i.is_dir() and not i.filename.startswith("__MACOSX")
                     and not os.path.basename(i.filename).startswith(".")
                     and IMG_EXT.get(os.path.splitext(i.filename)[1].lstrip(".").lower())]
        names.sort(key=natkey)
        _cbz_cache[key] = names
    return _cbz_cache[key]

def scan_docs(root, root_name):
    """Every folder that directly contains images is one PDF-like document (pages sorted 1, 2, 3 ...).
    Real .pdf files are listed too."""
    out = []
    if not os.path.isdir(root):
        return out
    for d, dirs, files in os.walk(root):
        dirs.sort(key=natkey)
        pages = []
        for name in sorted(files, key=natkey):
            full = os.path.join(d, name)
            rel = os.path.relpath(full, root).replace(os.sep, "/")
            if name.lower().endswith(".cbz"):
                try:
                    n = len(cbz_entries(full))
                except (zipfile.BadZipFile, OSError):
                    n = 0
                if n:
                    q = urllib.parse.quote(rel)
                    pg = [f"/cbz/{q}?i={i}" for i in range(n)]
                    out.append({"path": root_name + "/" + rel, "url": pg[0], "format": "CBZ", "pages": pg})
            elif detect_image(full):
                pages.append("/pdf/" + urllib.parse.quote(rel))
            elif detect_pdf(full):
                out.append({"path": root_name + "/" + rel, "url": "/pdf/" + urllib.parse.quote(rel), "format": "PDF"})
        if pages:
            rel_dir = os.path.relpath(d, root).replace(os.sep, "/")
            out.append({"path": root_name if rel_dir == "." else root_name + "/" + rel_dir,
                        "url": pages[0], "format": "IMG", "pages": pages})
    out.sort(key=lambda p: natkey(p["path"]))
    return out

def inside(path, roots):
    for r in roots:
        try:
            if os.path.commonpath([path, r]) == r:
                return True
        except ValueError:
            pass
    return False

def scan(root, root_name, detect, prefix, skip=()):
    out = []
    if not os.path.isdir(root):
        return out
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if not inside(os.path.realpath(os.path.join(d, x)), skip)]
        for name in files:
            full = os.path.join(d, name)
            fmt = detect(full)
            if fmt:
                rel = os.path.relpath(full, root).replace(os.sep, "/")
                out.append({"path": root_name + "/" + rel, "url": prefix + urllib.parse.quote(rel), "format": fmt})
    out.sort(key=lambda p: p["path"].lower())
    return out

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def send(self, code, ctype, data, cache="no-cache"):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", cache)
        self.end_headers()
        self.wfile.write(data)

    def serve_file(self, full, ctype):
        """Static file with HTTP Range support (needed for seeking in videos)."""
        size = os.path.getsize(full)
        start, end, code = 0, size - 1, 200
        rng = self.headers.get("Range")
        if rng and rng.startswith("bytes=") and size:
            a, _, b = rng[6:].split(",")[0].partition("-")
            try:
                if a == "":
                    start = max(0, size - int(b))
                else:
                    start = int(a)
                    end = int(b) if b else size - 1
            except ValueError:
                start, end = 0, size - 1
            end = min(end, size - 1)
            if start > end:
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{size}")
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            code = 206
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(end - start + 1))
        if code == 206:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.send_header("Cache-Control", "max-age=3600")
        self.end_headers()
        try:
            with open(full, "rb") as f:
                f.seek(start)
                left = end - start + 1
                while left > 0:
                    chunk = f.read(min(262144, left))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    left -= len(chunk)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass

    def do_GET(self):
        path = urllib.parse.urlparse(self.path).path
        if path in ("/", "/index.html"):
            with open(os.path.join(HERE, "luminary-gallery.html"), "rb") as f:
                return self.send(200, "text/html; charset=utf-8", f.read())
        if path == "/api/list":
            if not any(os.path.isdir(r) for r in (ROOT, VROOT, PROOT, RROOT)):
                return self.send(404, "application/json", json.dumps({"error": "Folders not found"}).encode())
            data = {"root": ROOT_NAME, "photos": scan(ROOT, ROOT_NAME, detect_image, "/files/"),
                    "videoRoot": VROOT_NAME, "videos": scan(VROOT, VROOT_NAME, detect_video, "/video/", skip=(RROOT,)),
                    "pdfRoot": PROOT_NAME, "pdfs": scan_docs(PROOT, PROOT_NAME),
                    "reelRoot": RROOT_NAME, "reels": scan(RROOT, RROOT_NAME, detect_video, "/reel/")}
            return self.send(200, "application/json", json.dumps(data).encode())
        if path.startswith("/cbz/"):
            try:
                full = os.path.realpath(os.path.join(PROOT, urllib.parse.unquote(path[5:])))
                if os.path.commonpath([full, PROOT]) != PROOT or not os.path.isfile(full):
                    raise ValueError
                i = int(urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query).get("i", ["0"])[0])
                names = cbz_entries(full)
                with zipfile.ZipFile(full) as zf:
                    data = zf.read(names[i])
            except (ValueError, IndexError, OSError, KeyError, zipfile.BadZipFile):
                return self.send(404, "text/plain", b"Not found")
            return self.send(200, IMG_MIME.get(image_type(data[:256], names[i]), "application/octet-stream"), data, "max-age=3600")
        for prefix, root, detect in (("/files/", ROOT, detect_image), ("/video/", VROOT, detect_video),
                                     ("/pdf/", PROOT, lambda f: detect_pdf(f) or detect_image(f)), ("/reel/", RROOT, detect_video)):
            if path.startswith(prefix):
                full = os.path.realpath(os.path.join(root, urllib.parse.unquote(path[len(prefix):])))
                try:
                    inside = os.path.commonpath([full, root]) == root
                except ValueError:
                    inside = False
                if not inside or not os.path.isfile(full):
                    return self.send(404, "text/plain", b"Not found")
                return self.serve_file(full, MIME.get(detect(full), "application/octet-stream"))
        self.send(404, "text/plain", b"Not found")

if __name__ == "__main__":
    for label, r in (("Photo folder", ROOT), ("Video folder", VROOT), ("PDF folder", PROOT), ("Reels folder", RROOT)):
        if not os.path.isdir(r):
            print(f"WARNING: {label} not found: {r}\n         Edit it at the top of server.py")
    url = f"http://localhost:{PORT}"
    print("Luminary running at", url, "(Ctrl+C to stop)\nPhotos:", ROOT, "\nVideos:", VROOT, "\nPDFs:", PROOT, "\nReels:", RROOT)
    try:
        webbrowser.open(url)
    except Exception:
        pass
    ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
