"""Rebuild the public Matryoshka page from the vault, keeping every source the canvas shows.

    python build_public.py        (then commit and push this folder)

Uses DisinfoVault's export script (Share 1), then rewrites the wording for strangers:
an intro and short version, Matryoshka-only examples in card text, no vault jargon or file paths.
Sources are never removed: every card keeps all of its sources, and All sources lists them all.
"""
import re
import sys
from pathlib import Path

VAULT = Path(r"C:\Users\Public\Documents\Research\DisinfoVault")
sys.path.insert(0, str(VAULT / "_system" / "scripts"))
import export_canvas as ec  # noqa: E402

HERE = Path(__file__).resolve().parent
CANVAS = VAULT / "Canvases" / "Deep Dives" / "Matryoshka.canvas"
TOPIC = re.compile(r"matryoshka|storm-1679|operation overload", re.I)

story = ec.build(CANVAS)
cards = [(s, c) for s in story["sections"] for c in s["cards"]]


def topic_examples(c):
    ex = [f"{g['title']} ({g['date']})" for g in c.get("groups", []) if TOPIC.search(g["title"])]
    return ex


for s, c in cards:
    groups = c.get("groups", [])
    body = c["body"]
    if "In the vault:" in body:
        head = body.split("In the vault:")[0].strip()
        ex = topic_examples(c)
        txt = ("Matryoshka examples: " + "; ".join(ex[:4]) + ".") if ex else "Shown on the Matryoshka evidence board."
        off = [g for g in groups if not TOPIC.search(g["title"])]
        if off:
            txt += (f" This card covers all {len(groups)} incidents in the research notes connected to it, so most of the "
                    f"sources listed under it are about other campaigns, not Matryoshka.")
        c["body"] = (head + "\n\n" + txt).strip()
    c["body"] = re.sub(r"\bIn the vault\b", "In the research notes", c["body"])

# Specific fixes for readers
for s, c in cards:
    t = c["title"]
    if c.get("kicker") == "operation" and t == "Matryoshka":
        c["title"] = "Matryoshka (Operation Overload, Storm-1679)"
        prof = ec.raw_body(ec.Notes().find("Operations/Matryoshka.md"))
        m = re.search(r"> \[!abstract\][^\n]*\n((?:>.*\n?)+)", prof)
        about = ec.plain(m.group(1)) if m else c["body"]
        n_inc = len(c.get("groups", []))
        c["body"] = about + (f"\n\nThe sources below cover all {n_inc} incidents linked to Matryoshka in the research notes.")
        about_card = c
    if "antibot4navalny" in t.casefold() and c.get("kicker") == "channel":
        c["title"] = "Antibot4Navalny (researchers)"
        c["body"] = "Volunteer researchers who track Russian bot networks on X. They helped expose Matryoshka."
    if c.get("kicker") == "digest":
        c["title"] = "Background: an early news digest from this project (Oct 6-13, 2026)"
        c["body"] = ("A week of disinformation news collected at the start of this research. Its sources cover many "
                     "campaigns, not only Matryoshka.")
for s in story["sections"]:
    if s["title"].startswith("Sources"):
        s["title"] = s["nav"] = "Source documents"
    if s["title"] == "Other cards":
        s["title"], s["nav"] = "More", "More"
    if s["title"] == "Items":
        s["title"] = s["nav"] = "What it did"
    if s["title"] == "Targets":
        s["title"] = s["nav"] = "Who it targeted"
    s["kicker"] = "Matryoshka"

# "What it did": every incident filed under Matryoshka in the research notes, oldest first, plus one related
# incident from a different operation, clearly labeled. The "Newer incidents" section is folded into this
# (its other incidents' sources stay listed under the Matryoshka profile card and in All sources).
notes = ec.Notes()
# Related = incidents of other campaigns that the Matryoshka note lists (they name Matryoshka as a player),
# plus the Doppelgänger midterms incident.
# (only the incidents that name Matryoshka; its "Same campaign" list stays in the profile card's sources, labeled)
_prof = ec.raw_body(VAULT / "Operations" / "Matryoshka.md").split("## Same campaign")[0]
listed = {m.group(2).strip() for m in ec.ITEM_LINE.finditer(_prof)}
mine, related = [], []
for p in sorted((VAULT / "Items").rglob("*.md")):
    fm = ec.read_note(p)[0]
    if str(fm.get("type", "")) != "item":
        continue
    if TOPIC.search(str(fm.get("operation", "") or "")):
        mine.append((str(fm.get("date", "")), p))
    elif p.stem in listed or p.stem.startswith("US-2026-10-20-01 Doppelg"):
        related.append((str(fm.get("date", "")), p))
related.sort()
did = []
for d, p in sorted(mine):
    c = ec.note_card(p, notes)
    did.append(c)
for d, p in related:
    c = ec.note_card(p, notes)
    op = str(ec.read_note(p)[0].get("operation", "") or "another campaign")
    c["title"] = f"Related ({op}, not a Matryoshka operation): " + c["title"]
    did.append(c)
COUNTS = (f"{len(mine)} Matryoshka operations, plus {len(related)} related incidents from other campaigns")
for s in story["sections"]:
    if s["title"] in ("What it did", "Items"):
        s["cards"] = did
        s["title"] = s["nav"] = "What it did"
        s["question"] = (f"{COUNTS}, each with its own sources. Matryoshka operations come first, oldest first; "
                         "the related incidents follow.")
about_card["body"] = re.sub(r"The sources below cover all \d+ incidents linked to Matryoshka in the research notes\.",
                            f"The research notes link {len(mine) + len(related)} incidents to Matryoshka: {COUNTS}. "
                            "All are shown under What it did.", about_card["body"])
for s, c in cards:  # vault incident IDs mean nothing to readers
    c["body"] = re.sub(r"\s*\((?:GL|US|NH)-\d{4}-\d\d-\d\d-W?\d+\)", "", c["body"])
story["sections"] = [s for s in story["sections"] if not s["title"].startswith("Newer incidents")]

# move the profile to the top
for s in story["sections"]:
    if about_card in s["cards"]:
        s["cards"].remove(about_card)
story["sections"] = [s for s in story["sections"] if s["cards"]]
story["sections"].insert(0, {"id": "about", "kicker": "Start here", "nav": "What is it?", "title": "What is Matryoshka?",
                             "question": "", "answer": "", "conf": "context", "cards": [about_card]})

story["title"] = "Matryoshka: a Russian network that fakes news videos"
story["subtitle"] = ("An evidence map of one disinformation campaign: what it is, what it did, who it targeted and how it "
                     "works, with every source behind it.")
story["bottom_line"] = [
    ["What it is", "A Kremlin-linked network, also called Operation Overload or Storm-1679, that makes short fake videos "
                   "dressed up as real news outlets and spreads them with bot accounts on X, Bluesky and TikTok."],
    ["What it did in the 2026 US midterms", "Fake CNN-style videos, some with AI-cloned voices of Hollywood actors, smeared "
                   "Democratic Senate candidates including Chris Pappas, Jon Ossoff and James Talarico."],
    ["Its signature move", "Turning reality upside down: one video, falsely credited to NewsGuard, claimed that real footage "
                   "of a French missile test was AI-generated."],
    ["How sure is this?", "Each card has a label showing how well it is established, and every source is listed under the "
                   "card that uses it and under All sources. Shared themes show alignment, not proof of coordination."],
]
story["method"] = [
    "Made from an evidence board in an independent research notebook on disinformation and influence operations, "
    f"on {story['updated']}.",
] + story["method"][1:]

out = HERE / "index.html"
ec.write_html(story, out)
desc = "What the Kremlin-linked Matryoshka network is, what it did in the 2026 US midterms, and how it works, with every source."
page = out.read_text(encoding="utf-8")
page = page.replace("</title>", "</title>" + f'<meta name="description" content="{desc}">'
                    f'<meta property="og:title" content="{story["title"]}"><meta property="og:description" content="{desc}">'
                    '<meta property="og:type" content="article">', 1)
out.write_text(page, encoding="utf-8")
total, missing = ec.check_complete(CANVAS, out)
print(f"wrote {out}")
print(f"source check: {total - len(missing)} of {total} canvas sources on the public page")
for m in missing:
    print("  MISSING", m)
for x in ("In the vault", "DisinfoVault", "Canvases/", "_system"):
    if x in page:
        print("  still contains:", x, page.count(x))
