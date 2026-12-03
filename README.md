# Everything Is Coming Back

The site at <https://www.everythingiscomingback.com/>. Plain HTML and CSS, served
by GitHub Pages. No framework, no npm, nothing to install.

## Adding a new artwork

Say the piece is called *Tidewater*.

**1. Make a folder and put the media in it.**

```
everything/Tidewater/
```

Drop in whatever you have — a photo, a screenshot, a `.mov`, a `.mp4`.

**2. Make the web-sized images.**

```bash
python3 scripts/generate_thumbnails.py everything/Tidewater
```

This finds the biggest image in the folder and writes `image.jpg` (1200px),
`image-thumb.jpg` (600px) and `image.webp` next to it. It uses Pillow if you
have it, ffmpeg otherwise.

For video, commit the `.mov` and the GitHub Action in
`.github/workflows/convert-mov-to-mp4.yml` will convert it to `.mp4` and push
that back to the repo. Only the `.mp4` is used by the site.

**3. Add an entry to `works.json`.**

```json
{
  "slug": "Tidewater",
  "title": "Tidewater",
  "meta": "In progress",
  "summary": "One line, used as the link preview when someone shares it.",
  "thumb": "image-thumb.jpg",
  "media": [
    { "type": "image", "src": "image.jpg", "alt": "Describe what is in the picture." }
  ],
  "description": [
    "One paragraph per line in this list.",
    "Seeking collaborators."
  ]
}
```

`slug` must match the folder name — it becomes the URL. For video, use
`{ "type": "video", "src": "clip.mp4", "poster": "image-thumb.jpg", "alt": "..." }`.
Any media item can also take `"caption": "..."` to print a line underneath it.

**4. Build and push.**

```bash
python3 scripts/build.py
```

```bash
git add -A && git commit -m "Add Tidewater" && git push
```

GitHub Pages picks it up a minute later.

## What is generated and what is hand-written

`scripts/build.py` writes these from `works.json` and the `_templates/` files.
Editing them directly is pointless — the next build overwrites them:

- `everything/index.html` (the gallery)
- `everything/<Slug>/index.html` (one per artwork)
- `sitemap.xml`

These you edit by hand:

- `index.html` — the homepage, the animated title
- `collaborate.html` — the collaborate text
- `404.html`
- `style.css` — **all** styling for the whole site lives here. Pages don't carry
  their own `<style>` blocks; if a page needs a new look, add a class here.
- `_templates/*.html` — the shape of the generated pages. `head.html` is the
  shared `<head>`, included in both.

## Previewing locally

Run this from inside the repo folder — it serves the folder *above* this one,
so the site sits at `/everything/` exactly as it does on GitHub Pages:

```bash
python3 -m http.server 8000 --directory ..
```

Then open <http://localhost:8000/everything/>. Serving this folder directly at
`/` also mostly works, but `404.html` will look unstyled, because its links are
absolute (they have to be — that page is served for missing URLs at any depth).

## Checking the build

`scripts/build.py` exits non-zero and prints a list if `works.json` points at a
file that isn't on disk, so a typo in a filename shows up before it becomes a
broken image on the live site.
