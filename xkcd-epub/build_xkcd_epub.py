#!/usr/bin/env python3
"""Build Kindle-ready EPUB(s) of every xkcd comic (CC BY-NC 2.5, Randall Munroe).

Usage: python3 build_xkcd_epub.py
Caches JSON + images in ./xkcd-cache; writes EPUB(s) to ~/Downloads/xkcd-epub/.
"""
import datetime, html, io, json, math, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from ebooklib import epub
from PIL import Image

CACHE = Path("xkcd-cache")
OUT = Path.home() / "Downloads" / "xkcd-epub"
MAX_W = 1300                      # downscale images wider than this
LIMIT = 48_000_000                # max bytes per EPUB file (under the 50 MB Kindle limit)
HEADERS = {"User-Agent": "xkcd-epub-builder/1.0 (personal use)"}
CSS = ("body{font-family:serif;text-align:center}h2{margin:.3em 0}"
       ".date{color:#555;margin:0 0 .8em}img{max-width:100%}.alt{font-style:italic;margin-top:.8em}")
Image.MAX_IMAGE_PIXELS = None     # a few comics are enormous; they're trusted


def fetch(url, tries=4):
    """GET url, retrying transient failures with exponential backoff (404s raise at once)."""
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=60) as r:
                return r.read()
        except Exception as e:
            if (isinstance(e, urllib.error.HTTPError) and e.code == 404) or i == tries - 1:
                raise
            time.sleep(2 ** i)


def cached(path, url):
    """Return the bytes at path, downloading url into it first if it's not cached yet."""
    if not path.exists():
        path.write_bytes(fetch(url))
    return path.read_bytes()


def download(n):
    """Fetch comic n's metadata and raw image (both cached); image is None if unusable."""
    meta = json.loads(cached(CACHE / f"{n}.json", f"https://xkcd.com/{n}/info.0.json"))
    ext = meta["img"].rsplit(".", 1)[-1].lower()
    if ext not in ("png", "jpg", "jpeg", "gif"):          # interactive comics with no image
        return meta, None
    try:
        return meta, cached(CACHE / f"{n}.{ext}", meta["img"])
    except Exception as e:
        print(f"  #{n}: image download failed ({e}); using a link page")
        return meta, None


def process(raw):
    """Shrink and re-encode an image for Kindle; return (bytes, ext, is_animated)."""
    im = Image.open(io.BytesIO(raw))
    fmt, animated = im.format, getattr(im, "n_frames", 1) > 1
    im.seek(0)                                            # first frame of animated GIFs
    if im.width > MAX_W:
        rgba = im.convert("RGBA")                         # flatten transparency onto white
        im = Image.new("RGB", im.size, "white")
        im.paste(rgba, mask=rgba.getchannel("A"))
        im = im.resize((MAX_W, round(im.height * MAX_W / im.width)), Image.LANCZOS)
    elif fmt == "JPEG":
        return raw, "jpg", animated                       # small JPEGs pass through untouched
    buf = io.BytesIO()
    if fmt == "JPEG":
        im.save(buf, "JPEG", quality=85, optimize=True)
        return buf.getvalue(), "jpg", animated
    im.save(buf, "PNG", optimize=True)
    out = buf.getvalue()
    if fmt == "PNG" and len(raw) < len(out) and im.width <= MAX_W and not animated:
        out = raw                                         # original PNG was already smaller
    return out, "png", animated


def page(meta, img_name, needs_link):
    """Return the XHTML body for one comic page (all text HTML-escaped)."""
    n, e = meta["num"], html.escape
    date = datetime.date(int(meta["year"]), int(meta["month"]), int(meta["day"]))
    parts = [f"<h2>#{n}: {e(meta['safe_title'])}</h2>",
             f'<p class="date">{date:%B} {date.day}, {date.year}</p>']
    if img_name:
        parts.append(f'<p><img src="{img_name}" alt="{e(meta["safe_title"])}"/></p>')
    parts.append(f'<p class="alt">{e(meta["alt"])}</p>')
    if needs_link:
        parts.append(f'<p>Interactive or animated: see <a href="https://xkcd.com/{n}/">xkcd.com/{n}</a></p>')
    return "".join(parts)


def build(comics, path, title):
    """Write one EPUB holding the given comics [(meta, img_bytes, ext, animated)] to path."""
    book = epub.EpubBook()
    book.set_identifier(f"xkcd-{comics[0][0]['num']}-{comics[-1][0]['num']}")
    book.set_title(title)
    book.set_language("en")
    book.add_author("Randall Munroe")
    css = epub.EpubItem(uid="css", file_name="style.css", media_type="text/css", content=CSS)
    book.add_item(css)

    # Title and credits pages
    front = []
    for name, body in [("title", f"<h1>{html.escape(title)}</h1><p>by Randall Munroe</p>"),
                       ("credits", '<h2>Credits</h2><p>All comics by Randall Munroe, from '
                        '<a href="https://xkcd.com/">xkcd.com</a>.</p><p>Licensed under '
                        '<a href="https://creativecommons.org/licenses/by-nc/2.5/">Creative Commons '
                        'Attribution-NonCommercial 2.5</a>.</p>')]:
        p = epub.EpubHtml(title=name.title(), file_name=f"{name}.xhtml", lang="en", content=body)
        p.add_item(css)
        book.add_item(p)
        front.append(p)

    # One page per comic, plus its image
    pages = []
    for meta, img, ext, animated in comics:
        n = meta["num"]
        img_name = f"img/{n}.{ext}" if img else None
        if img:
            book.add_item(epub.EpubImage(uid=f"img{n}", file_name=img_name,
                                         media_type=f"image/{'jpeg' if ext == 'jpg' else ext}", content=img))
        p = epub.EpubHtml(title=f"#{n}: {meta['safe_title']}", file_name=f"c{n}.xhtml", lang="en",
                          content=page(meta, img_name, not img or animated or "extra_parts" in meta))
        p.add_item(css)
        book.add_item(p)
        pages.append((n, p))

    # TOC grouped in blocks of 100 (1–100, 101–200, …)
    toc = list(front)
    for start in range(1, pages[-1][0] + 1, 100):
        block = [p for n, p in pages if start <= n < start + 100]
        if block:
            toc.append((epub.Section(f"{start}–{start + 99}", href=block[0].file_name), block))
    book.toc = toc
    book.add_item(epub.EpubNcx())
    book.add_item(epub.EpubNav())
    book.spine = [front[0], "nav", front[1]] + [p for _, p in pages]
    epub.write_epub(str(path), book)


def split(comics):
    """Split comics into the fewest size-balanced volumes estimated to fit under LIMIT."""
    sizes = [len(c[1] or b"") + 2000 for c in comics]     # image bytes + ~2 KB per page
    k = math.ceil(sum(sizes) / (LIMIT * 0.95))
    vols, cur, acc, target = [], [], 0, sum(sizes) / k
    for c, s in zip(comics, sizes):                       # cut whenever a volume reaches its share
        if cur and acc + s > target * (len(vols) + 1) and len(vols) < k - 1:
            vols.append(cur)
            cur = []
        cur.append(c)
        acc += s
    return vols + [cur]


def main():
    """Download everything, process images, and write the EPUB volume(s)."""
    CACHE.mkdir(exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    latest = json.loads(fetch("https://xkcd.com/info.0.json"))["num"]
    nums = [n for n in range(1, latest + 1) if n != 404]
    print(f"Fetching {len(nums)} comics (cached ones are skipped)…")
    with ThreadPoolExecutor(4) as pool:                   # a few polite requests at a time
        raw = list(pool.map(download, nums))
    print("Processing images…")
    with ThreadPoolExecutor() as pool:
        done = list(pool.map(lambda r: process(r[1]) if r[1] else (None, None, False), raw))
    comics = [(meta, *d) for (meta, _), d in zip(raw, done)]

    vols = split(comics)
    for i, vol in enumerate(vols, 1):                     # write each volume and report its size
        a, b = vol[0][0]["num"], vol[-1][0]["num"]
        if len(vols) == 1:
            name, title = f"xkcd - 1-{b}.epub", f"xkcd: The Complete Comics, 1–{b}"
        else:
            name, title = f"xkcd Vol {i} - {a}-{b}.epub", f"xkcd: The Complete Comics, Vol {i}: {a}–{b}"
        build(vol, OUT / name, title)
        size = (OUT / name).stat().st_size
        print(f"{name}: {len(vol)} comics, {size / 1e6:.1f} MB")
        assert size < LIMIT, f"{name} is over the size limit"


if __name__ == "__main__":
    main()
