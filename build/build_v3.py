"""Cut every card out of the Uneasy Alliances V3 PDFs and bundle them into index.html, the main page.

Usage: python build/build_v3.py   (needs pymupdf + pillow; run extract_v3.py first if the sheets changed)
"""
import base64
import io
import json
import re

import pymupdf
from PIL import Image

from common import ROOT, encode, write_page

SRC = ROOT / "v3"
CARD_DPI = 140
QUALITY = 45

# 3x3 cards per page (points): the odd pages are backs, mirrored left to right
GX, CARD_W, CARD_H = (8, 212, 416), 188, 264


def pdf(name):
    return pymupdf.open(SRC / f"{name} - Uneasy Alliances (3.1.01).pdf")


EVENTS, BANK, JOBS = pdf("Cooperative Event Deck"), pdf("Data Bank"), pdf("Cooperative Jobs")


def cell_rect(r, c):
    return pymupdf.Rect(GX[c] + 1, r * CARD_H + 1, GX[c] + CARD_W - 1, (r + 1) * CARD_H - 1)


def pixmap(doc, page_no, r, c, dpi=CARD_DPI):
    pix = doc[page_no - 1].get_pixmap(dpi=dpi, clip=cell_rect(r, c))
    return Image.frombytes("RGB", (pix.width, pix.height), pix.samples)


def cell(doc, page_no, r, c):
    return encode(pixmap(doc, page_no, r, c), QUALITY)


def slots(first_page, count):
    """Card positions in print order, starting on a fronts page."""
    for i in range(count):
        yield first_page + 2 * (i // 9), i % 9 // 3, i % 3


scenarios = json.loads((ROOT / "build" / "scenarios_v3.json").read_text())
images = {"BACK-event": cell(EVENTS, 1, 0, 0), "BACK-job": cell(JOBS, 1, 0, 0)}

# ---------------------------------------------------------------- co-op event deck
BASE, SET3, SET4 = 54, 25, 25  # base cards, then the ones added for 3 and for 4 players
THEMED = [  # (top half scenario, bottom half scenario, copies)
    ("keeper", "hope", 3), ("ryloth", "spice", 3), ("mole", "lothal", 5), ("jabba", "touch", 5),
    ("kyber", "crimson", 7), ("maniac", "naboo", 7), ("sunrise", "valarian", 9), ("talon", "fulcrum", 9),
]
themes = [(top, bottom) for top, bottom, n in THEMED for _ in range(n)]
events = []
for i, (page, r, c) in enumerate(slots(2, BASE + SET3 + SET4 + len(themes))):
    printed = re.search(r"CED(\d{3})", EVENTS[page - 1].get_text("text", clip=cell_rect(r, c)))
    assert printed is None or int(printed[1]) == i + 1, (i + 1, printed[1])
    card = {"id": f"E{i + 1:03d}", "kind": "event"}
    if i < BASE + SET3 + SET4:
        card["min"] = 2 if i < BASE else 3 if i < BASE + SET3 else 4
    else:
        card["top"], card["bottom"] = themes[i - BASE - SET3 - SET4]
    images[card["id"]] = cell(EVENTS, page, r, c)
    events.append(card)
for s in scenarios:
    n = sum(1 for e in events if s["id"] in (e.get("top"), e.get("bottom")))
    assert n == 2 * s["stars"] + 1, (s["name"], n)

# ---------------------------------------------------------------- data bank (numbered cards)
numbered = []
for page in range(1, len(BANK), 2):
    for r in range(3):
        for c in range(3):
            back = BANK[page - 1].get_text("text", clip=cell_rect(r, c)).strip()
            if not back.isdigit():
                continue
            num = int(back)
            cid = f"N{num}{'ab'[sum(1 for x in numbered if x['num'] == num)]}"
            images[cid] = cell(BANK, page + 1, r, 2 - c)
            numbered.append({"id": cid, "kind": "num", "num": num})
numbered.sort(key=lambda x: x["id"])
assert sorted({x["num"] for x in numbered}) == list(range(101, 421))
assert len(numbered) == 352, len(numbered)

# ---------------------------------------------------------------- co-op job market
jobs = []
for i, (page, r, c) in enumerate(slots(2, 32)):
    card = {"id": f"J{i + 1:02d}", "kind": "job", "min": 2 if i < 12 else 3 if i < 24 else 4}
    text = JOBS[page - 1].get_text("text", clip=cell_rect(r, c))
    card["nums"] = sorted({int(n) for n in re.findall(r"#\s*(\d{3})", text)})
    assert card["nums"], (page, r, c, text)
    images[card["id"]] = cell(JOBS, page, r, c)
    jobs.append(card)


def handshake_icon():
    """The black handshake printed on the scenario sheets, as a transparent PNG mask."""
    pix = pdf("Scenarios")[1].get_pixmap(dpi=300, clip=pymupdf.Rect(34, 90, 98, 134))
    im = Image.frombytes("RGB", (pix.width, pix.height), pix.samples).convert("L")
    alpha = im.point(lambda v: max(0, min(255, (170 - v) * 2)))
    alpha = alpha.crop(alpha.getbbox())
    mask = Image.new("LA", alpha.size, 0)
    mask.putalpha(alpha)
    buf = io.BytesIO()
    mask.save(buf, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


data = {"scenarios": scenarios, "events": events, "numbered": numbered, "jobs": jobs, "icons": {"handshake": handshake_icon()}}
print(f"events={len(events)} numbered={len(numbered)} jobs={len(jobs)} images={sum(map(len, images.values())) / 1e6:.1f} MB")
write_page(ROOT / "build" / "app_v3.html", ROOT / "index.html", data, images)
