"""Read the scenario sheets out of the V3 scenarios PDF into build/scenarios_v3.json.

Usage: python build/extract_v3.py   (needs pymupdf)
"""
import json
import pathlib
import re

import pymupdf

ROOT = pathlib.Path(__file__).resolve().parent.parent
PDF = ROOT / "v3" / "Scenarios - Uneasy Alliances (3.1.01).pdf"

SCEN = [  # id, name, stars, in sheet order (two per page, side A on odd pages)
    ("spice", "The Spice of Life", 1),
    ("jabba", "Only Jabba Would Be So Bold", 2),
    ("maniac", "The Maniac’s Menagerie", 3),
    ("valarian", "Settling a Score with a Hutt", 4),
    ("ryloth", "Strangling the Ryloth Rebellion", 1),
    ("lothal", "Stamping Out a Rebel Cell on Lothal", 2),
    ("kyber", "A New Source of Kyber", 3),
    ("talon", "Ravages of the Steel Talon", 4),
    ("hope", "The Rebellion’s Shining Hope", 1),
    ("mole", "An Industrious Mole", 2),
    ("naboo", "A Consuming Light on Naboo", 3),
    ("fulcrum", "Fulcrum and Lever", 4),
    ("keeper", "My Brother’s Keeper", 1),
    ("touch", "A Touch of Darkness", 2),
    ("crimson", "A Rising Star in Crimson Dawn", 3),
    ("sunrise", "A Red Sunrise on Ryloth", 4),
]
# mistakes in the 4-player sheets, confirmed by the author: (scenario, players, row) -> changes
ERRATA = {
    ("fulcrum", 4, 1): {"slots": "each"},
    ("naboo", 4, 0): {"text": "Have a combined worth (all players' ships, gear and mods) of at least 120,000 credits."},
    ("naboo", 4, 1): {"text": "Win a combined total of 8 combats."},
}
WHO = r"\((Each Player|Any Players?|All Players|Either Player|Both Players)\)"
LIGATURES = {"ﬀ": "ff", "ﬁ": "fi", "ﬂ": "fl", "ﬃ": "ffi", "ﬄ": "ffl"}
TYPOS = [("sterngth", "strength"), ("hgiher", "higher"), ("Rebels..", "Rebels."), ("#2026", "#206"),
         ("ambition but unsanctioned", "ambitious but unsanctioned"), ("from and ISB Office", "from an ISB Office"),
         ("Mantell(", "Mantell ("), ("Stealth Tactics", "Stealth, Tactics"), ("eliminate to Rebel call", "eliminate the Rebel cell"),
         ("capable Agitators", "capable agitators")]

doc = pymupdf.open(PDF)


def clean(text):
    for k, v in LIGATURES.items():
        text = text.replace(k, v)
    text = re.sub(r"\s+", " ", text.replace("V.3.1.01", "")).strip()
    text = re.sub(r"\(\s+", "(", text)
    for k, v in TYPOS:
        text = text.replace(k, v)
    return re.sub(r"\s+([.,:)])", r"\1", text)


def circles(page, y0):
    boxes = [d["rect"] for d in page.get_drawings()] + [pymupdf.Rect(i["bbox"]) for i in page.get_image_info()]
    out = []
    for r in boxes:
        cx, cy = (r.x0 + r.x1) / 2, (r.y0 + r.y1) / 2
        if cx > 200 and y0 <= cy < y0 + 396 and 40 < r.width < 50 and abs(r.width - r.height) < 5:
            if not any(abs(cx - a) < 12 and abs(cy - b) < 12 for a, b in out):
                out.append((cx, cy))
    return out


def icon_cells(page, y0):
    """The left-hand cell of every goal row; its top and bottom edges delimit the row."""
    cells = {(round(r.y0), round(r.y1), round(r.x1)) for r in (d["rect"] for d in page.get_drawings())
             if 31 < r.x0 < 34 and 75 < r.x1 < 105 and 35 < r.height < 65 and y0 <= r.y0 < y0 + 396}
    return sorted(cells)


def lines(page, y0, dots):
    out = []
    for block in page.get_text("dict")["blocks"]:
        for line in block.get("lines", []):
            for s in line["spans"]:
                x, y = (s["bbox"][0] + s["bbox"][2]) / 2, (s["bbox"][1] + s["bbox"][3]) / 2
                if not s["text"].strip() or not y0 <= y < y0 + 396:
                    continue
                if any(abs(x - a) < 20 and abs(y - b) < 20 for a, b in dots) and len(s["text"].strip()) == 1:
                    continue
                out.append((round(line["bbox"][1], 1), s["bbox"][0], y, s["text"], "Italic" in s["font"] or bool(s["flags"] & 2)))
    out.sort(key=lambda t: (t[0], t[1]))
    return out


def side(page_no, half):
    page, y0 = doc[page_no - 1], half * 396
    dots, cells = circles(page, y0), icon_cells(page, y0)
    spans = lines(page, y0, dots)
    rows = [{"icon": [s for s in spans if a <= s[2] < b and s[1] < x1], "body": [s for s in spans if a <= s[2] < b and s[1] >= x1],
             "dots": sum(1 for d in dots if a <= d[1] < b)} for a, b, x1 in cells]
    return [s for s in spans if s[2] < cells[0][0]], rows, spans


def by_line(spans):
    out = {}
    for y, _x, _cy, text, _i in spans:
        out.setdefault(y, []).append(text)
    return [clean("".join(v)) for _y, v in sorted(out.items())]


def side_a(page_no, half, players):
    head, rows, _ = side(page_no, half)
    head = by_line(head)
    result = []
    for r in rows[:-1]:
        icon, body = r["icon"][0], r["body"]
        full = clean(" ".join(s[3] for s in body))
        who = re.search(WHO, full)
        assert who, full
        title = clean(" ".join(s[3] for s in body if s[4]))
        text = clean(re.sub(WHO, "", " ".join(s[3] for s in body if not s[4]))).strip(" .") + "."
        result.append({"icon": {"∞": "inf", "-": "dash", "–": "dash"}.get(icon[3].strip(), icon[3].strip()), "title": title.rstrip("."),
                       "text": text, "who": who[1].replace("Players", "Player") if who[1].startswith("Any") else who[1],
                       "slots": "each" if who[1] == "Each Player" and r["dots"] == players else r["dots"]})
    return head, result, rows[-1]["dots"]  # the fame row carries the four difficulty stars


def job(row):
    text = clean(" ".join(s[3] for s in row["body"]))
    m = re.match(r"(.*?)\s*Destination:\s*(.*?)\s*Encounter:\s*Resolve Card #(\d+)", text)
    assert m, text
    t = re.match(r"(.*?)\s*\(([^)]*)\)\.?$", m[1])
    return {"title": (t[1] if t else m[1]).rstrip("."), "skills": t[2] if t else "", "dest": m[2], "card": int(m[3])}


def side_b(page_no, half):
    head, rows, spans = side(page_no, half)
    whole = clean(" ".join(s[3] for s in spans))
    m = re.search(r"0 markers = (.*?), 1 marker = (.*?), 2 markers = (.*?)\.", whole)
    assert m and len(rows) == 4 and all(r["dots"] == 1 for r in rows), (page_no, half, [r["dots"] for r in rows])
    jobs = [job(r) for r in rows]
    return by_line(head), jobs, list(m.groups())


def fix_seats(jobs, players):
    """Two sheets say "Both"/"All" on the last two jobs where the rest of that player count says otherwise."""
    last = {2: ("Both Players", "Both Players"), 3: ("All Players", "All Players"), 4: ("Three Players", "All Players")}[players]
    for j, seat in zip(jobs[2:], last):
        fixed = re.sub(r"\([A-Za-z]+ +Players?\)", f"({seat})", j["dest"])
        if fixed != j["dest"]:
            print(f"  {players}p #{j['card']}: {j['dest']} -> {fixed}")
        j["dest"] = fixed
    seats = sorted(re.search(r"\((\w+) +Players?\)", j["dest"])[1] for j in jobs[:2])
    assert seats == {2: ["One", "One"], 3: ["One", "Two"], 4: ["Two", "Two"]}[players], (players, seats)


out = []
for i, (sid, name, stars) in enumerate(SCEN):
    scen = {"id": sid, "name": name, "stars": stars, "players": {}}
    for players in (2, 3, 4):
        page, half = (players - 2) * 16 + (i // 2) * 2 + 1, i % 2
        head, rows, star_count = side_a(page, half, players)
        assert head[0].lower().replace("'", "’") == name.lower(), (head[0], name)
        assert star_count == 4 and len(rows) == 4, (sid, players, star_count, len(rows))
        for k, row in enumerate(rows):
            row.update(ERRATA.get((sid, players, k), {}))
        head_b, jobs, markers = side_b(page + 1, half)
        fix_seats(jobs, players)
        base = 101 + 20 * i + 4 * (players - 2)
        assert [j["card"] for j in jobs] == list(range(base, base + 4)), (sid, players, [j["card"] for j in jobs])
        scen["tags"] = head[-1].replace(", ", " · ")
        scen["players"][players] = {
            "A": {"intro": " ".join(head[1:-1]), "rows": rows},
            "B": {"intro": " ".join(head_b[1:]), "jobs": jobs[:2], "markers": markers, "final": jobs[2:]},
        }
    out.append(scen)

(ROOT / "build" / "scenarios_v3.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n")
for s in out:
    print(f"\n## {s['name']} [{s['tags']}]")
    for p, sh in s["players"].items():
        for r in sh["A"]["rows"]:
            print(f" {p}p {r['icon']:4} {r['slots']!s:5}| {r['title']} | {r['text']} | {r['who']}")
