# Print assets

## portland-2003-qr.svg / .png

Encodes exactly:

```
https://www.everythingiscomingback.com/everything/Portland-2003/
```

Verified by decoding the generated file with `zbarimg` — it reads back
character for character.

- Error correction **level H** (the highest): the code still scans with roughly
  a third of it obscured by rain, dirt or a torn corner.
- 45 × 45 modules.
- **Use the SVG for printing.** It's vector, so it stays sharp at any size. The
  PNG is for screens and quick checks.

### Printing it

Rule of thumb: a QR scans from about **ten times its own width**. So:

| Printed width | Scans from about |
|---|---|
| 4 in | 3 ft |
| 8 in | 6–7 ft |
| 12 in | 10 ft |

Keep the white border that's already in the file — that quiet zone is part of
the spec, and codes trimmed flush to the edge fail on many phones.

Print it **black on white**. An inverted code matching the site's black
background fails on a meaningful share of phone cameras, and nobody will be
there to explain why.

Print the URL in plain text underneath. Scanning fails; reading doesn't.

### Regenerating

```bash
qrencode -l H -t SVG -m 4 -o print/portland-2003-qr.svg "https://www.everythingiscomingback.com/everything/Portland-2003/"
```

```bash
zbarimg --quiet --raw print/portland-2003-qr.png
```

**Never regenerate a code that has already been printed and installed.** Change
what's on the page instead — the URL is permanent once it's on a wall.
