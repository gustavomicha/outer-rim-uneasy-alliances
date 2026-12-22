"""What the builds share: image encoding, the rulebook look, fonts, icons and page assembly."""
import base64
import hashlib
import io
import json
import pathlib

import pymupdf
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
RULEBOOK = ROOT / "sw07_outerrim_rulebook_v2-compressed.pdf"
FONTS = ROOT / "build" / "assets" / "fonts"
QUALITY = 72


def encode(im, quality=QUALITY):
    buf = io.BytesIO()
    im.save(buf, "WEBP", quality=quality, method=6)
    return "data:image/webp;base64," + base64.b64encode(buf.getvalue()).decode()


def rulebook_frame():
    """The metal page frame image behind page 2 of the Unfinished Business rulebook."""
    rb = pymupdf.open(RULEBOOK)
    info = max(rb[1].get_image_info(xrefs=True), key=lambda i: pymupdf.Rect(i["bbox"]).get_area())
    pix = pymupdf.Pixmap(rb, info["xref"])
    if pix.n - pix.alpha > 3:
        pix = pymupdf.Pixmap(pymupdf.csRGB, pix)
    im = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    buf = io.BytesIO()
    im.save(buf, "WEBP", quality=82, method=6)
    return "data:image/webp;base64," + base64.b64encode(buf.getvalue()).decode()


def favicon():
    """Tab icon: the four-pointed fame star over a starfield."""
    svg = (ROOT / "build" / "assets" / "favicon.svg").read_bytes()
    return "data:image/svg+xml;base64," + base64.b64encode(svg).decode()


def app_icon(size=180, ss=4):
    """The same icon as a PNG for 'add to home screen'. Drawn here rather than converted from the
    SVG, because the SVG converter drops gradients."""
    from PIL import ImageDraw, ImageOps

    n = size * ss
    space = ImageOps.colorize(Image.radial_gradient("L").resize((n, n)), (40, 64, 95), (7, 12, 22))
    corners = Image.new("L", (n, n), 0)
    ImageDraw.Draw(corners).rounded_rectangle((0, 0, n - 1, n - 1), radius=int(n * 0.2), fill=255)
    icon = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    icon.paste(space, (0, 0), corners)

    draw = ImageDraw.Draw(icon)
    for x, y, r, a in [(17, 20, 1.5, 230), (80, 16, 1.1, 180), (86, 45, 1.6, 215), (14, 62, 1.2, 165),
                       (30, 85, 1.5, 205), (70, 82, 1.1, 155), (52, 12, 1.0, 130)]:
        x, y, r = x / 100 * n, y / 100 * n, r / 100 * n
        draw.ellipse((x - r, y - r, x + r, y + r), fill=(219, 231, 245, a))

    def bezier(p0, c0, c1, p1, steps=40):
        for i in range(steps):
            t = i / steps
            u = 1 - t
            yield tuple((u ** 3 * a + 3 * u * u * t * b + 3 * u * t * t * c + t ** 3 * d) / 100 * n
                        for a, b, c, d in zip(p0, c0, c1, p1))

    tips = [(50, 8), (92, 50), (50, 92), (8, 50)]
    ctrl = [((54.5, 37), (62, 45.5)), ((62, 54.5), (54.5, 63)), ((45.5, 63), (38, 54.5)), ((38, 45.5), (45.5, 37))]
    points = []
    for i, (c0, c1) in enumerate(ctrl):
        points += list(bezier(tips[i], c0, c1, tips[(i + 1) % 4]))

    gold = Image.new("RGBA", (n, n))
    gd = ImageDraw.Draw(gold)
    for y in range(n):  # top-to-bottom gold gradient
        t = y / n
        gd.line([(0, y), (n, y)], fill=(int(255 - 79 * t), int(234 - 107 * t), int(169 - 146 * t), 255))
    star = Image.new("L", (n, n), 0)
    ImageDraw.Draw(star).polygon(points, fill=255)
    icon.paste(gold, (0, 0), star)
    draw.line(points + [points[0]], fill=(109, 77, 10, 255), width=max(2, int(n * 0.014)), joint="curve")

    buf = io.BytesIO()
    icon.resize((size, size), Image.LANCZOS).save(buf, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


FONT_FACES = [  # family, file, weight range, style
    ("Saira Condensed", "SairaCondensed-600.woff2", "600", "normal"),
    ("Saira Condensed", "SairaCondensed-700.woff2", "700", "normal"),
    ("Source Sans 3", "SourceSans3-var.woff2", "300 700", "normal"),
    ("Source Sans 3", "SourceSans3-400i.woff2", "400", "italic"),
    ("Montserrat", "Montserrat-var.woff2", "300 800", "normal"),
]


def font_css():
    out = []
    for family, file, weight, style in FONT_FACES:
        b64 = base64.b64encode((FONTS / file).read_bytes()).decode()
        out.append(f"@font-face {{ font-family: '{family}'; src: url(data:font/woff2;base64,{b64}) format('woff2'); "
                   f"font-weight: {weight}; font-style: {style}; font-display: block; }}")
    return "\n".join(out)


def write_page(template, out, data=None, images=None):
    html = template.read_text()
    if data is not None:
        html = html.replace("/*__DATA__*/null", json.dumps(data))
        html = html.replace("/*__IMAGES__*/null", json.dumps(images))
    for key, value in {"/*__FONTS__*/": font_css(), "__FRAME__": rulebook_frame(),
                       "__FAVICON__": favicon(), "__TOUCHICON__": app_icon()}.items():
        html = html.replace(key, value)
    out.write_text(html)
    print(f"-> {out.name} {out.stat().st_size / 1e6:.1f} MB")


def write_pwa_files(pages):
    """A manifest, two icons and a service worker, so browsers offer to install the app and it
    keeps working offline. The pages stay self-contained; these only add the install."""
    for px in (192, 512):
        raw = base64.b64decode(app_icon(px, ss=2).split(",")[1])
        (ROOT / f"icon-{px}.png").write_bytes(raw)
    manifest = {
        "name": "Outer Rim Coop",
        "short_name": "Outer Rim Coop",
        "description": "Playable version of the Uneasy Alliances fan-made cooperative expansion for Star Wars: Outer Rim.",
        "start_url": "./",
        "scope": "./",
        "display": "standalone",
        "orientation": "any",
        "background_color": "#101a2e",
        "theme_color": "#101a2e",
        "icons": [
            {"src": "icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any"},
            {"src": "icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any"},
            {"src": "icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
        ],
    }
    (ROOT / "manifest.webmanifest").write_text(json.dumps(manifest, indent=2) + "\n")
    version = hashlib.sha256("".join(p.read_text() for p in pages).encode()).hexdigest()[:12]
    sw = (ROOT / "build" / "assets" / "sw.js").read_text().replace("__CACHE__", f"uneasy-alliances-{version}")
    (ROOT / "sw.js").write_text(sw)
    print(f"-> manifest.webmanifest, sw.js (cache uneasy-alliances-{version}), icon-192.png, icon-512.png")
