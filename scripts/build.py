#!/usr/bin/env python3
"""Build the gallery and artwork pages from works.json.

    python3 scripts/build.py

Writes:
    everything/index.html          the gallery
    everything/<slug>/index.html   one page per work
    sitemap.xml

Everything it writes is generated — edit works.json and _templates/ instead.
Standard library only; no pip install needed. If ffprobe (part of ffmpeg) is
on your PATH it is used to stamp width/height onto images so pages don't jump
around while they load. Without it, the pages still build fine.
"""

from __future__ import annotations

import html
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATES = ROOT / "_templates"
WORKS_DIR = ROOT / "everything"

VIDEO_TYPES = {
    ".mp4": "video/mp4",
    ".webm": "video/webm",
    ".mov": "video/quicktime",
    ".m4v": "video/mp4",
}


# ---------------------------------------------------------------- helpers ---

def e(value) -> str:
    """Escape a value for use in HTML text or an attribute."""
    return html.escape(str(value if value is not None else ""), quote=True)


def fill(template: str, values: dict) -> str:
    for key, value in values.items():
        template = template.replace("{{%s}}" % key, value)
    return template


def read_template(name: str) -> str:
    path = TEMPLATES / name
    if not path.exists():
        sys.exit(f"Missing template: {path.relative_to(ROOT)}")
    return path.read_text(encoding="utf-8")


def probe_size(path: Path):
    """(width, height) via ffprobe, or None if unavailable."""
    if not path.exists() or not shutil.which("ffprobe"):
        return None
    try:
        out = subprocess.run(
            ["ffprobe", "-v", "error", "-select_streams", "v:0",
             "-show_entries", "stream=width,height", "-of", "csv=p=0:s=x",
             str(path)],
            capture_output=True, text=True, timeout=20, check=True,
        ).stdout.strip()
        w, h = out.split("x")[:2]
        return int(w), int(h)
    except Exception:
        return None


def write_if_changed(path: Path, text: str) -> bool:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.read_text(encoding="utf-8") == text:
        return False
    path.write_text(text, encoding="utf-8")
    return True


def paragraphs(lines, indent="      ") -> str:
    if isinstance(lines, str):
        lines = [lines]
    return "\n".join(f"{indent}<p>{e(line)}</p>" for line in (lines or []))


def link_row(links, indent="      ") -> str:
    """An optional row of links under a work's text, e.g. an email address.

    works.json: "links": [{"text": "Email", "href": "mailto:..."}]
    """
    if not links:
        return ""
    items = "\n".join(
        f'{indent}  <a href="{e(l["href"])}">{e(l["text"])}</a>' for l in links
    )
    return f'{indent}<p class="links">\n{items}\n{indent}</p>'


def plain(lines) -> str:
    """The same copy as one unescaped string, for <meta> descriptions."""
    if isinstance(lines, str):
        lines = [lines]
    return " ".join(lines or [])


# ------------------------------------------------------------- rendering ---

def render_media(item: dict, work_dir: Path, indent="      ") -> str:
    src = item.get("src", "")
    alt = e(item.get("alt", ""))
    caption = item.get("caption")
    kind = item.get("type") or ("video" if Path(src).suffix.lower() in VIDEO_TYPES else "image")

    if kind == "video":
        poster = item.get("poster", "")
        poster_attr = f' poster="{e(poster)}"' if poster else ""
        mime = VIDEO_TYPES.get(Path(src).suffix.lower(), "video/mp4")
        # Autoplay is muted-and-looping by definition — browsers block sound
        # without a click. Set "autoplay": false on anything long, or with
        # sound worth hearing, so phones don't download it unasked.
        auto = ' autoplay muted loop' if item.get("autoplay", True) else ''
        preload = "metadata" if item.get("autoplay", True) else "none"
        body = (
            f'{indent}<video controls playsinline{auto} '
            f'preload="{preload}"{poster_attr} aria-label="{alt}">\n'
            f'{indent}  <source src="{e(src)}" type="{mime}">\n'
            f'{indent}  <p>Your browser cannot play this video. '
            f'<a href="{e(src)}">Download it instead.</a></p>\n'
            f'{indent}</video>'
        )
    else:
        size = probe_size(work_dir / src)
        dims = f' width="{size[0]}" height="{size[1]}"' if size else ""
        body = f'{indent}<img src="{e(src)}" alt="{alt}" loading="lazy" decoding="async"{dims}>'

    if caption:
        return (f"{indent}<figure>\n{body}\n"
                f"{indent}  <figcaption>{e(caption)}</figcaption>\n{indent}</figure>")
    return body


def render_card(work: dict, indent="      ") -> str:
    slug = work["slug"]
    thumb = work.get("thumb")
    meta = work.get("meta")

    # A work with no thumbnail yet — announced but not yet documented — gets an
    # outlined empty frame rather than a black rectangle that reads as a
    # broken image.
    if thumb:
        size = probe_size(WORKS_DIR / slug / thumb)
        dims = f' width="{size[0]}" height="{size[1]}"' if size else ""
        frame_class = "art-card__frame"
        frame = (f'{indent}      <img src="{e(slug)}/{e(thumb)}" alt="" '
                 f'loading="lazy" decoding="async"{dims}>')
    else:
        frame_class = "art-card__frame art-card__frame--empty"
        frame = f"{indent}      <!-- no documentation yet -->"

    meta_html = f'\n{indent}      <span class="art-card__meta">{e(meta)}</span>' if meta else ""

    return (
        f"{indent}<li>\n"
        f'{indent}  <a class="art-card" href="{e(slug)}/">\n'
        f'{indent}    <span class="{frame_class}">\n'
        f"{frame}\n"
        f"{indent}    </span>\n"
        f'{indent}    <span class="art-card__label">\n'
        f'{indent}      <span class="art-card__title">{e(work["title"])}</span>'
        f"{meta_html}\n"
        f"{indent}    </span>\n"
        f"{indent}  </a>\n"
        f"{indent}</li>"
    )


def build_head(head_tpl, *, title, description, canonical, root, site_name, og_image, og_type):
    return fill(head_tpl, {
        "title": e(title),
        "description": e(description),
        "canonical": e(canonical),
        "root": root,
        "site_name": e(site_name),
        "og_image": e(og_image),
        "og_type": og_type,
    })


# ------------------------------------------------------------------ main ---

def main() -> int:
    data = json.loads((ROOT / "works.json").read_text(encoding="utf-8"))
    site = data.get("site", {})
    gallery = data.get("gallery", {})
    works = data.get("works", [])

    site_name = site.get("name", "Everything Is Coming Back")
    base = site.get("url", "").rstrip("/")
    og_image = f"{base}/og.jpg"

    head_tpl = read_template("head.html")
    gallery_tpl = read_template("gallery.html")
    work_tpl = read_template("work.html")

    written = []

    # --- the gallery -------------------------------------------------------
    intro = gallery.get("intro", [])
    gallery_page = fill(gallery_tpl, {
        "head": build_head(
            head_tpl,
            title=f"{gallery.get('title', 'Everything')} — {site_name}",
            description=plain(intro),
            canonical=f"{base}/everything/",
            root="../",
            site_name=site_name,
            og_image=og_image,
            og_type="website",
        ),
        "gallery_title": e(gallery.get("title", "EVERYTHING")),
        "intro": paragraphs(intro),
        "cards": "\n".join(render_card(w) for w in works),
        "root": "../",
    })
    if write_if_changed(WORKS_DIR / "index.html", gallery_page):
        written.append("everything/index.html")

    # --- one page per work -------------------------------------------------
    for work in works:
        slug = work["slug"]
        work_dir = WORKS_DIR / slug
        description = work.get("description", [])
        meta = work.get("meta")

        # A work announced before it is documented has no media at all; skip
        # the wrapper entirely rather than leaving an empty box and its margin.
        media_items = work.get("media", [])
        media_html = ""
        if media_items:
            rendered = "\n".join(render_media(m, work_dir) for m in media_items)
            media_html = f'    <div class="work__media">\n{rendered}\n    </div>\n'

        page = fill(work_tpl, {
            "head": build_head(
                head_tpl,
                title=f"{work['title']} — {site_name}",
                description=work.get("summary") or plain(description),
                canonical=f"{base}/everything/{slug}/",
                root="../../",
                site_name=site_name,
                og_image=(f"{base}/everything/{slug}/{work['thumb']}"
                          if work.get("thumb") else og_image),
                og_type="article",
            ),
            "work_title": e(work["title"]),
            "work_meta": f'      <p class="work__meta">{e(meta)}</p>' if meta else "",
            "media": media_html,
            "description": paragraphs(description),
            "links": link_row(work.get("links")),
            "root": "../../",
        })
        if write_if_changed(work_dir / "index.html", page):
            written.append(f"everything/{slug}/index.html")

    # --- sitemap -----------------------------------------------------------
    urls = [f"{base}/", f"{base}/collaborate.html", f"{base}/everything/"]
    urls += [f"{base}/everything/{w['slug']}/" for w in works]
    sitemap = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"  <url><loc>{e(u)}</loc></url>\n" for u in urls)
        + "</urlset>\n"
    )
    if write_if_changed(ROOT / "sitemap.xml", sitemap):
        written.append("sitemap.xml")

    # --- report ------------------------------------------------------------
    print(f"{len(works)} work(s) in works.json.")
    if written:
        for name in written:
            print("  wrote", name)
    else:
        print("  everything already up to date.")

    # Warn about files referenced but missing, so a typo surfaces here rather
    # than as a broken image on the live site.
    missing = []
    for work in works:
        work_dir = WORKS_DIR / work["slug"]
        if not work_dir.is_dir():
            missing.append(f"{work['slug']}/  (folder does not exist)")
            continue
        refs = [work.get("thumb")] + [m.get("src") for m in work.get("media", [])]
        refs += [m.get("poster") for m in work.get("media", [])]
        for ref in filter(None, refs):
            if not (work_dir / ref).exists():
                missing.append(f"{work['slug']}/{ref}")
    if missing:
        print("\nReferenced but not found on disk:")
        for name in missing:
            print("  !", name)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
