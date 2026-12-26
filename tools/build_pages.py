"""Rebuilds the browse pages from cards.json and marketing/x-posts/posts.csv:
    python tools/build_pages.py
Writes browse/*.md, cards/README.md, marketing/README.md, marketing/x-posts/README.md and one README per month.
Run it after adding cards or posts. If you replace a Set 1 image, delete its copy in browse/thumbs first. Set "generated" in cards.json to the day of the update first: it fills in the front page's "Last updated" line.
The rest of the main README and the card pages are edited by hand."""
import csv, html, json, os, re
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CARDS = json.load(open(os.path.join(ROOT, "cards.json"), encoding="utf-8"))["cards"]
MONTHS = "January February March April May June July August September October November December".split()
SAME_ARTIST = {"Divebound Studio": "Divebound", "Envar Studio": "Envar", "CD Projekt Red": "CD PROJEKT RED",
               "Jesus Hervás": "Jesús Hervás", "Lukasz Wiktorzak": "Łukasz Wiktorzak", "Luke Poller": "Łukasz Poller"}  # credited two ways
PROMO_SETS = ["Set 1 Promos", "Box Toppers - Retail", "Pre-Release Beta", "Pre-Release Retail",
              "Night City Brawl S 1", "Night City Showdown S1", "Edgerunner Open S 1"]
esc = html.escape


def write(path, text):
    full = os.path.join(ROOT, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8", newline="\n") as f:
        f.write(text.rstrip() + "\n")


def title(card):
    return card["name"].replace(" - ", ": ", 1)


def grid(cells, per_row=4):
    """cells: (folder link, image, name, small text)"""
    out = ["<table>"]
    for i in range(0, len(cells), per_row):
        out.append("<tr>")
        for link, img, name, small in cells[i:i + per_row]:
            out.append(f'<td align="center" valign="top" width="{100 // per_row}%"><a href="{link}"><img src="{img}" width="200" '
                       f'alt="{esc(name)}"></a><br><b>{esc(name)}</b><br><sub>{esc(small)}</sub></td>')
        out.append("</tr>")
    return "\n".join(out + ["</table>"])


def images(pattern):
    """(card, image, match) for every image whose printing matches."""
    return [(c, i, m) for c in CARDS for i in c["images"] if (m := re.search(pattern, i["printing"]))]


BACK = "[← Back to the gallery](../README.md)\n\n"

# Welcome to Night City: Iconics by printing, then the art both printings share, then art previews
from PIL import Image  # pip install pillow; this page has over 300 images, so it shows small copies


def thumb(path):
    out = "browse/thumbs/" + path.removeprefix("cards/").replace("/", "--").rsplit(".", 1)[0] + ".webp"
    if not os.path.exists(os.path.join(ROOT, out)):
        os.makedirs(os.path.join(ROOT, "browse/thumbs"), exist_ok=True)
        im = Image.open(os.path.join(ROOT, path)).convert("RGBA")
        im.thumbnail((400, 600))
        im.save(os.path.join(ROOT, out), quality=80)
    return "../" + out


def cell(c, i, small):
    used.add((c["path"], i["file"]))
    return f"../{c['path']}", thumb(f"{c['path']}/{i['file']}"), title(c), small


GROUPS = (("Iconic Legend", "Iconic Legends"), ("Iconic Other", "Iconic Others"), ("Iconic Secret", "Iconic Secrets"))
PREVIEWS = (("Shared art", r"^Set 1 art preview, shared #(\w+)$"), ("Beta Iconic art", r"^Set 1 art preview, Beta Iconic #(\w+)$"),
            ("Retail Iconic art", r"^Set 1 art preview, Retail Iconic #(\w+)$"), ("Promo and starter deck art", r"^Set 1 art preview, (promo|starter deck)$"))
anchor = lambda h: h.lower().replace(" ", "-")
used = set()
out = [f"# Welcome to Night City\n\n{BACK}Set 1. Iconics first, then [the art both printings share](#art-shared-across-both-printings), then [art previews](#art-previews).\n\n"
       + "\n\n".join(f"**{kind} Iconics:** " + " · ".join(f"[{h.removeprefix('Iconic ')}](#{kind.lower()}-{anchor(h)})" for _, h in GROUPS)
                     for kind in ("Beta", "Retail"))
       + "\n\n**Art previews:** " + " · ".join(f"[{h}](#{anchor(h)})" for h, _ in PREVIEWS)]
for kind in ("Beta", "Retail"):
    out.append(f"## {kind} Iconics")
    for rarity, head in GROUPS:
        found = sorted((x for x in images(rf"^{kind} Iconic #(\d+)") if x[0]["rarity"] == rarity), key=lambda x: x[2][1])
        out.append(f"### {kind} {head}\n\n" + grid([cell(c, i, f"{rarity} {'β' if kind == 'Beta' else ''}{m[1]}") for c, i, m in found]))
found = sorted(images(r"^Welcome to Night City (.+) #(\w+) \(beta and retail\)$"), key=lambda x: x[2][2])
out.append("## Art shared across both printings\n\nCards 001–140 have the same art in beta and retail, so each is shown once.\n\n"
           + grid([cell(c, i, f"{m[1]} {m[2]}") for c, i, m in found]))
out.append("## Art previews\n\nOfficial art reveals for Set 1 cards.")
for head, pattern in PREVIEWS:
    found = sorted(images(pattern), key=lambda x: (x[2][1], title(x[0])))
    out.append(f"### {head}\n\n" + grid([cell(c, i, m[1].capitalize() if m[1][0].isalpha() else m[1]) for c, i, m in found]))
write("browse/welcome-to-night-city.md", "\n\n".join(out))

# Nova promos, by the set they came from
groups = defaultdict(list)
for c, i, m in images(r"^Nova Rare (.+) \((.+)\)$"):
    groups[m[2]].append((m[1], c, i))
    used.add((c["path"], i["file"]))
names = [s for s in PROMO_SETS if s in groups] + sorted(set(groups) - set(PROMO_SETS))
slug = lambda s: re.sub(r"[^\w\- ]", "", s.lower()).replace(" ", "-")
out = ["# Nova Promos\n\n" + BACK + "Grouped by where each promo came from.\n\n**Jump to:** " + " · ".join(f"[{s}](#{slug(s)})" for s in names)]
for s in names:
    out.append(f"## {s}\n\n" + grid([(f"../{c['path']}", f"../{c['path']}/{i['file']}", title(c), "Nova " + n)
                                     for n, c, i in sorted(groups[s], key=lambda x: x[0])]))
write("browse/nova-promos.md", "\n\n".join(out))

# Edgerunners: Burn Bright and Judge Promos
for path, head, intro, pattern, small in (
        ("burn-bright", "Edgerunners: Burn Bright", "Set 2. Full cards first, then [art previews](#art-previews).", r"^Edgerunners: Burn Bright (.+) #(\d+)$", lambda m: f"{m[1]} {m[2]}"),
        ("judge-promos", "Judge Promos", "Cards with the JUDGE stamp, from the Judge Promos, Night City Brawl and Night City Showdown sets.", r"^Judge Promo (\d+) \((.+)\)", lambda m: f"{m[2]} {m[1]}")):
    found = sorted(images(pattern), key=lambda x: x[2].groups()[::-1] if path == "judge-promos" else x[2][2])
    used |= {(c["path"], i["file"]) for c, i, _ in found}
    write(f"browse/{path}.md", f"# {head}\n\n{BACK}{intro}\n\n" + grid(
        [(f"../{c['path']}", f"../{c['path']}/{i['file']}", title(c), small(m)) for c, i, m in found]))

# Burn Bright art shown before the full cards, oldest first (added under the full cards)
previews = sorted(images(r"^Burn Bright art preview( \(Iconic\))?$"), key=lambda x: x[0]["reveals"][0]["date"])
used |= {(c["path"], i["file"]) for c, i, _ in previews}
with open(os.path.join(ROOT, "browse/burn-bright.md"), "a", encoding="utf-8", newline="\n") as f:
    f.write("\n## Art previews\n\nOfficial art for cards that haven't been shown in full yet.\n\n" + grid(
        [(f"../{c['path']}", f"../{c['path']}/{i['file']}", title(c), "Iconic art" if m[1] else "Art") for c, i, m in previews]) + "\n")

# Serialized Edgerunner Open cards. 028 and 029-054 are numbered; some of them are also listed as Nova promos
found = sorted(((c, i, m) for c, i, m in images(r"^(?:Serialized /99|Nova Rare) (\d+) \(Edgerunner Open S 1\)$") if "028" <= m[1] <= "054"), key=lambda x: x[2][1])
used |= {(c["path"], i["file"]) for c, i, _ in found}
write("browse/edgerunner-open-serialized.md", f"# Edgerunner Open Serialized Cards\n\n{BACK}Serialized Cards from EOR events\n\n" + grid(
    [(f"../{c['path']}", f"../{c['path']}/{i['file']}", title(c), f"{m[1]}, numbered /{200 if m[1] == '028' else 99}") for c, i, m in found]))

# Starter deck exclusives
out = [f"# Starter Deck Exclusives\n\n{BACK}Cards found only in the starter decks. Beta and retail have the same art, so each is shown once."]
for deck in ("Embracing Power", "The Heist"):
    found = sorted(images(rf"^{deck} Starter Deck (.+) #(\d+) \(beta and retail\)$"), key=lambda x: x[2][2])
    used |= {(c["path"], i["file"]) for c, i, _ in found}
    out.append(f"## {deck}\n\n" + grid([(f"../{c['path']}", f"../{c['path']}/{i['file']}", title(c), f"{m[1]} {m[2]}") for c, i, m in found]))
write("browse/starter-deck-exclusives.md", "\n\n".join(out))

# Pre-release promos. 011 in each set is a Nova promo, so it's also on that page
out = [f"# Pre-Release Promos\n\n{BACK}Cards from the Welcome to Night City pre-release events. Beta cards have a β stamp and retail cards have a WTNC 2026 stamp.\n\n**Jump to:** [Beta](#beta) · [Welcome to Night City - Pre-Release](#welcome-to-night-city---pre-release)"]
for kind, head in (("Beta", "Beta"), ("Retail", "Welcome to Night City - Pre-Release")):
    found = sorted([(c, i, m[2], m[1]) for c, i, m in images(rf"^Pre-Release {kind} (.+) #(\d+)$")]
                   + [(c, i, m[1], "Nova") for c, i, m in images(rf"^Nova Rare (\d+) \(Pre-Release {kind}\)$")], key=lambda x: x[2])
    used |= {(c["path"], i["file"]) for c, i, _, _ in found}
    out.append(f"## {head}\n\n" + grid([(f"../{c['path']}", f"../{c['path']}/{i['file']}", title(c), f"{r} {n}") for c, i, n, r in found]))
write("browse/pre-release-promos.md", "\n\n".join(out))

# Prize and event stamps
STAMPS = (("Night City Brawl Champ", r"^Brawl Champ (\d+)"), ("Night City Showdown Champ", r"^Showdown Champ (\d+)"),
          ("Edgerunner Open Regional", r"^Regional stamp (\d+)"), ("Edgerunner Open Finalist", r"^Finalist (\d+)"),
          ("Edgerunner Open Champion", r"^Champion (\d+)"))
out = [f"# Prize Stamped Cards\n\n{BACK}Promos with a prize or event stamp on art that's also on the regular promo.\n\n**Jump to:** "
       + " · ".join(f"[{h}](#{slug(h)})" for h, _ in STAMPS)]
for head, pattern in STAMPS:
    found = sorted(images(pattern), key=lambda x: x[2][1])
    used |= {(c["path"], i["file"]) for c, i, _ in found}
    out.append(f"## {head}\n\n" + grid([(f"../{c['path']}", f"../{c['path']}/{i['file']}", title(c), m[1]) for c, i, m in found]))
write("browse/prize-stamps.md", "\n\n".join(out))

missing = [(c["path"], i["file"]) for c in CARDS for i in c["images"] if (c["path"], i["file"]) not in used]
if missing:
    raise SystemExit(f"These images aren't on any browse page: {missing}")

# Art links
rows = [f"| [{title(c)}](../{c['path']}) | {', '.join(c['artists'])} | " + " · ".join(f"[ArtStation {n}]({u})" if len(c["artstation"]) > 1 else f"[ArtStation]({u})"
        for n, u in enumerate(c["artstation"], 1)) + " |" for c in sorted(CARDS, key=title) if c["artstation"]]
write("browse/art-links.md", f"# Full art on ArtStation\n\n{BACK}The artists' own posts of the full artwork. It's linked here, not copied.\n\n"
      "| Card | Artist | Full art |\n|---|---|---|\n" + "\n".join(rows))

# Artists
by = defaultdict(set)
for c in CARDS:
    for a in c["artists"]:
        by[SAME_ARTIST.get(a, a)].add((title(c), c["path"]))
write("browse/artists.md", f"# Artists\n\n{BACK}Everyone credited in the gallery and the cards they worked on.\n\n| Artist | Cards |\n|---|---|\n" + "\n".join(
    f"| **{a}** | " + "<br>".join(f"[{t}](../{p})" for t, p in sorted(by[a])) + " |" for a in sorted(by, key=lambda a: a.lower().replace("ł", "l"))))

# A-Z, shown under the folder list in cards/
rows = []
for c in sorted(CARDS, key=lambda c: title(c).lstrip("(").lower()):
    link = c["path"].removeprefix("cards/")
    img = f'<a href="{link}"><img src="{link}/{c["images"][0]["file"]}" width="70" alt=""></a>' if c["images"] else "link only"
    rows.append(f"| {img} | [{title(c)}]({link}) | {c['type'] or ''} | {'<br>'.join((c['printings'] or 'Art links').split('; '))} |")
write("cards/README.md", "# All cards, A to Z\n\n[← Back to the gallery](../README.md)\n\nEach folder is a character or card name.\n\n"
      "| | Card | Type | Printings |\n|---|---|---|---|\n" + "\n".join(rows))

# X posts, by month
posts = list(csv.DictReader(open(os.path.join(ROOT, "marketing/x-posts/posts.csv"), encoding="utf-8")))
shows = defaultdict(list)
for c in CARDS:
    for r in c["reveals"]:
        shows[r["id"]].append(c)
months = defaultdict(list)
for p in posts:
    months[p["date"][:7]].append(p)
label = lambda m: f"{MONTHS[int(m[5:]) - 1]} {m[:4]}"
for m, ps in months.items():
    rows = []
    for p in sorted(ps, key=lambda p: (p["date"], p["post_id"])):
        cap = re.sub(r"\s*https?:\S*$|\s+http?s?$", "", " ".join(p["caption_start"].split()))
        cap = re.sub(r"([|*_\[\]`<>])", r"\\\1", cap)
        rows.append(f"| {p['date']} | {cap}{'…' if len(p['caption_start']) >= 115 else ''} | "
                    + "<br>".join(f"[{title(c)}](../../../{c['path']})" for c in shows[p["post_id"]])
                    + f" | [{p['images']} image{'s' if p['images'] != '1' else ''}]({os.path.basename(p['folder'])}) · [X]({p['source_url']}) |")
    write(f"marketing/x-posts/{m}/README.md", f"# X posts: {label(m)}\n\n[← All months](../README.md)\n\n"
          "| Date | Post | Card | Links |\n|---|---|---|---|\n" + "\n".join(rows))
order = sorted(months, reverse=True)
write("marketing/x-posts/README.md", f"# Official X posts\n\n[← Back to marketing](../README.md)\n\nImages from {len(posts)} posts by "
      "[@Cyberpunk_TCG](https://x.com/Cyberpunk_TCG), sorted by month. From October 25, 2026 on, only the card art reveals are saved. The full list is in [posts.csv](posts.csv).\n\n| Month | Posts |\n|---|---|\n"
      + "\n".join(f"| [{label(m)}]({m}) | {len(months[m])} |" for m in order))
write("marketing/README.md", "# Official marketing images\n\n[← Back to the gallery](../README.md)\n\n| Folder | What's in it |\n|---|---|\n"
      f"| [X posts](x-posts) | {len(posts)} posts from the official account, {label(order[-1])} to {label(order[0])}, by month |\n"
      "| [Kickstarter](kickstarter/SOURCES.md) | Campaign page images and backer updates |\n"
      "| [Official site](official-site/SOURCES.md) | Blog art, wallpapers, logos, product renders and store assets |")
# The "Last updated" line on the front page, from the "generated" date in cards.json
y, m, d = json.load(open(os.path.join(ROOT, "cards.json"), encoding="utf-8"))["generated"].split("-")
front = open(os.path.join(ROOT, "README.md"), encoding="utf-8").read()
write("README.md", re.sub(r"(?m)^\*\*Last updated:\*\* .*$", f"**Last updated:** {MONTHS[int(m) - 1]} {int(d)}, {y}", front, count=1))
print("Pages rebuilt.")
