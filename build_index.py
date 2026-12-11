"""
Generates index-preview.html for fiovivor.org — a two-"world" archive browser:

  * EVEREST world  (default): cinematic snowy hero -> intro -> Season 1 archives
  * FIOVIVOR world (slides in): the original S8 / S9 / S10 / The Stage browser

Channel lists are scanned straight from the archive folders on disk, so this can
be re-run any time new seasons/channels are added.

    python build_index.py
"""

import os
import re
import html
from urllib.parse import quote

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "index.html")

# ---- pretty names + ordering -------------------------------------------------

PRETTY = {
    "in-game info": "In-game info",
    "in-game information": "In-game information",
    "tribal councils": "Tribal councils",
    "confessionals": "Confessionals",
    "alliances": "Alliances",
    "1-1s": "1-on-1s",
    "1-1s and alliances": "1-1s & alliances",
    "tribe chat archives": "Tribe chats",
    "lodge twist archives": "Lodge twist",
    "other channels": "Other channels",
    "final tribal council": "Final tribal council",
    "nook auction": "Nook Auction",
    "the mountaintop": "The Mountaintop",
    "audience seating": "Audience seating",
    "submissions": "Submissions",
    "eliminated and twist chats": "Eliminated & twist chats",
    "game channels": "Game channels",
}

EVEREST_ORDER = [
    "in-game info", "tribal councils", "final tribal council", "confessionals",
    "1-1s and alliances", "tribe chat archives", "submissions", "nook auction",
    "lodge twist archives", "the mountaintop", "eliminated and twist chats",
    "other channels",
]
FIO_ORDER = [
    "in-game information", "tribal councils", "confessionals",
    "alliances", "audience seating", "other channels",
]


def pretty(folder):
    return PRETTY.get(folder.lower(), folder.title())


def natkey(s):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", s)]


def channel_display(fname):
    name = fname[:-5] if fname.lower().endswith(".html") else fname
    if name.endswith("-archive"):
        name = name[:-len("-archive")]
    return name


def list_html(folder_abs):
    files = [f for f in os.listdir(folder_abs) if f.lower().endswith(".html")]
    files.sort(key=natkey)
    return files


def category_block(rel_dir_parts, folder_abs):
    """One collapsible category from a folder of html files."""
    files = list_html(folder_abs)
    if not files:
        return None, 0
    folder = rel_dir_parts[-1]
    rows = []
    for f in files:
        href = quote("/".join(rel_dir_parts + [f]))
        disp = html.escape(channel_display(f))
        rows.append(
            f'        <a class="channel-link" href="{href}">'
            f'<span class="hash">#</span> {disp}</a>'
        )
    block = f"""      <div class="category">
        <div class="category-header">
          <div><h3>{html.escape(pretty(folder))}</h3><span class="count">{len(files)}</span></div>
          <svg class="arrow" viewBox="0 0 24 24"><path d="M7.41 8.59L12 13.17l4.59-4.58L18 10l-6 6-6-6z"/></svg>
        </div>
        <div class="channel-list">
{chr(10).join(rows)}
        </div>
      </div>"""
    return block, len(files)


def flat_list(rel_dir_parts, folder_abs):
    """A flat (no category) channel list — used for The Stage."""
    files = list_html(folder_abs)
    rows = []
    for f in files:
        href = quote("/".join(rel_dir_parts + [f]))
        disp = html.escape(channel_display(f))
        rows.append(
            f'      <a class="channel-link" href="{href}">'
            f'<span class="hash">#</span> {disp}</a>'
        )
    return "\n".join(rows), len(files)


def season_categories(base_folder, order):
    """Build ordered category blocks for a season folder. Any folders not in the
    explicit order are appended alphabetically so nothing is silently dropped."""
    base_abs = os.path.join(ROOT, base_folder)
    present = [d for d in os.listdir(base_abs) if os.path.isdir(os.path.join(base_abs, d))]
    ordered = [c for c in order if c in [p.lower() for p in present]]
    # map lower->actual
    lower_to_actual = {p.lower(): p for p in present}
    seen = set(ordered)
    extras = sorted(p.lower() for p in present if p.lower() not in seen)
    blocks, total = [], 0
    for cat in ordered + extras:
        actual = lower_to_actual[cat]
        b, n = category_block([base_folder, actual], os.path.join(base_abs, actual))
        if b:
            blocks.append(b)
            total += n
    return "\n\n".join(blocks), total


# ---- assemble the two worlds -------------------------------------------------

everest_worlds = []
for sid, folder, label in [
    ("everest-s1", "everest survivor 1 archive", "Season 1 &middot; Twin Peaks"),
    ("everest-s2", "everest survivor 2 archive", "Season 2 &middot; New Horizons"),
    ("everest-s3", "everest survivor 3 archive", "Season 3 &middot; The Mushroom Kingdom"),
]:
    cats, total = season_categories(folder, EVEREST_ORDER)
    everest_worlds.append((sid, label, total, cats))

EVEREST_DEFAULT = "everest-s3"
everest_total = sum(t for _, _, t, _ in everest_worlds)

everest_tabs, everest_panels = [], []
for sid, label, total, cats in everest_worlds:
    active = " active" if sid == EVEREST_DEFAULT else ""
    everest_tabs.append(
        f'<button class="tab{active}" data-eseason="{sid}">{label}<span class="n">{total}</span></button>'
    )
    everest_panels.append(
        f'          <div class="season{active}" id="{sid}">\n{cats}\n          </div>'
    )
everest_tabs_html = "\n            ".join(everest_tabs)
everest_panels_html = "\n".join(everest_panels)

# ---- sequesters (a separate format, kept apart from the Survivor seasons) ----
# (id, folder, tab label, livestream url or None), in tab order (oldest first).
SEQUESTERS = [
    ("seq6", "sequesters/sequester 6", "Sequester 6 &middot; Floppa Friday",
     "https://www.youtube.com/live/seL89Atd2u8"),
    ("seq7", "sequesters/sequester 7", "Sequester 7 &middot; Merry Thanksgiving!",
     "https://www.youtube.com/live/BVKXCooF0MY"),
]
SEQ_DEFAULT = "seq7"  # tab that opens first, and the one featured in "Recent activity"
SEQ_BY_ID = {sq[0]: sq for sq in SEQUESTERS}
# Background photo on the Everest side (Wikimedia Commons, needs attribution)
PHOTO = {
    "title": "Mount Everest Peak Rising High Above Dusk Clouds",
    "url": "https://commons.wikimedia.org/wiki/File:Mount_Everest_Peak_Rising_High_Above_Dusk_Clouds.jpg",
    "artist": "Megaurab09",
    "license": "CC BY-SA 4.0",
    "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
}
SEQ_ORDER = ["game channels", "confessionals"]

seq_tabs, seq_panels = [], []
for sid, folder, label, stream in SEQUESTERS:
    active = " active" if sid == SEQ_DEFAULT else ""
    cats, total = season_categories(folder, SEQ_ORDER)
    stream_html = ""
    if stream:
        stream_html = (
            f'            <a class="stream-link" href="{html.escape(stream)}" target="_blank" rel="noopener">'
            '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5v14l11-7z"/></svg>'
            'Watch the livestream</a>\n'
        )
    seq_tabs.append(f'<button class="tab{active}" data-seq="{sid}">{label}<span class="n">{total}</span></button>')
    seq_panels.append(
        f'          <div class="seq-panel{active}" id="{sid}">\n{stream_html}{cats}\n          </div>'
    )
seq_tabs_html = "\n            ".join(seq_tabs)
seq_panels_html = "\n".join(seq_panels)


def youtube_embed(url):
    m = re.search(r"(?:live/|watch\?v=|youtu\.be/|embed/)([\w-]{11})", url)
    return f"https://www.youtube-nocookie.com/embed/{m.group(1)}" if m else url


# ---- recent activity ----------------------------------------------------------
RECENT = {
    "title": "Sequester 7: Merry Thanksgiving!",
    "facts": [("Winner", "Emmet"), ("Runner-up", "Ayla"), ("Cast", "19 players")],
    "video": SEQ_BY_ID[SEQ_DEFAULT][3],
    "archive": SEQ_DEFAULT,
}
recent_facts_html = "".join(
    f"<div><dt>{html.escape(k)}</dt><dd>{html.escape(v)}</dd></div>" for k, v in RECENT["facts"]
)

fio_worlds = []
for sid, folder, label in [
    ("s8", "fiovivor 8 archive", "Season 8"),
    ("s9", "fiovivor 9 archive", "Season 9"),
    ("s10", "fiovivor 10 archive", "Season 10"),
]:
    cats, total = season_categories(folder, FIO_ORDER)
    fio_worlds.append((sid, label, total, cats))

stage_rows, stage_total = flat_list(["the stage"], os.path.join(ROOT, "the stage"))

# fiovivor tabs
fio_tabs = []
for sid, label, total, _ in fio_worlds:
    active = " active" if sid == "s10" else ""
    fio_tabs.append(f'<button class="tab{active}" data-season="{sid}">{label}</button>')
fio_tabs.append('<button class="tab" data-season="stage">The Stage</button>')
fio_tabs_html = "\n      ".join(fio_tabs)

# fiovivor season panels
fio_panels = []
for sid, label, total, cats in fio_worlds:
    active = " active" if sid == "s10" else ""
    fio_panels.append(f"""    <div class="season{active}" id="{sid}">
{cats}
    </div>""")
fio_panels.append(f"""    <div class="season" id="stage">
      <div class="channel-list flat">
{stage_rows}
      </div>
    </div>""")
fio_panels_html = "\n".join(fio_panels)

fio_grand_total = sum(t for _, _, t, _ in fio_worlds) + stage_total

# ---- template (raw string; tokens replaced below) ----------------------------

TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Everest</title>
<meta name="description" content="Now casting Everest Season 4: Leonida. A Discord ORG community home to competitive Survivor, Sequesters, Big Brother and more.">
<meta property="og:site_name" content="fiovivor.org">
<meta property="og:title" content="Everest &middot; Now casting Season 4: Leonida">
<meta property="og:description" content="Step into the sun-soaked state of Leonida in the classic game of Survivor! Stack up on cash, dodge the cops, and pull off the heist of a lifetime for an unforgettable adventure through the Keys!">
<meta property="og:type" content="website">
<meta property="og:url" content="https://fiovivor.org/">
<meta property="og:image" content="https://fiovivor.org/embed-leonida.jpg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Everest Season 4: Leonida logo">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="Everest &middot; Now casting Season 4: Leonida">
<meta name="twitter:description" content="Step into the sun-soaked state of Leonida in the classic game of Survivor! Stack up on cash, dodge the cops, and pull off the heist of a lifetime for an unforgettable adventure through the Keys!">
<meta name="twitter:image" content="https://fiovivor.org/embed-leonida.jpg">
<meta name="theme-color" content="#d63384">
<link rel="icon" type="image/png" href="everestlogo.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,400..800&family=Hanken+Grotesk:wght@400;500;600;700&family=JetBrains+Mono:wght@400&display=swap" rel="stylesheet">
<style>
:root{
  --night:#0a0818; --night-2:#100d22; --panel:#141129; --panel-2:#1c1836;
  --line:#2d2750; --snow:#f3eefb; --ice:#c9b8f0; --muted:#938ab3;
  --accent:#d63384; --accent-soft:rgba(214,51,132,.14); --pink:#ff8fc8;
  --text-2:#b8b0cf; --hairline:rgba(234,241,255,.08);
  --mono:'JetBrains Mono',ui-monospace,SFMono-Regular,Menlo,monospace;
  --ease:cubic-bezier(.22,1,.36,1);
}
*{margin:0;padding:0;box-sizing:border-box}
html{scroll-behavior:smooth}
body{
  font-family:'Hanken Grotesk',system-ui,sans-serif;
  background:linear-gradient(180deg,#140d26 0%,var(--night) 70%) fixed,var(--night); color:var(--snow);
  -webkit-font-smoothing:antialiased; overflow:hidden;
}
a{color:inherit;text-decoration:none}

/* ---------- world slider ---------- */
.viewport{width:100vw;height:100vh;overflow:hidden;position:relative;z-index:1}
/* track holds [fiovivor | everest]; Everest (2nd panel) is the default view */
.track{display:flex;width:200vw;height:100vh;transform:translateX(-100vw);transition:transform .8s cubic-bezier(.76,0,.24,1)}
.track.show-fio{transform:translateX(0)}
.world{width:100vw;min-width:0;height:100vh;overflow-y:auto;overflow-x:hidden;position:relative;scroll-behavior:smooth}
.world::-webkit-scrollbar{width:10px}
.world::-webkit-scrollbar-thumb{background:#2d2750;border-radius:6px}

/* ---------- EVEREST ---------- */
/* snow falls behind the content: canvas at z 0, viewport at z 1, Everest world transparent */
#everest{background:transparent}
#snow{position:fixed;inset:0;pointer-events:none;z-index:0}
.everest-inner{position:relative}

.hero{min-height:100vh;display:flex;flex-direction:column;align-items:center;justify-content:center;
  text-align:center;padding:96px 24px 80px;position:relative;animation:enter .5s var(--ease) both}
/* top navigation */
.nav{position:sticky;top:0;z-index:10;height:64px;margin-bottom:-64px;display:flex;align-items:center;gap:32px;
  padding:0 40px;border-bottom:1px solid transparent;
  transition:background-color .2s var(--ease),border-color .2s var(--ease)}
.nav.scrolled{background:rgba(10,8,24,.92);border-bottom-color:var(--hairline)}
.nav-brand{display:flex;align-items:center;gap:10px;font-family:'Bricolage Grotesque',sans-serif;font-weight:600;font-size:18px;letter-spacing:-.01em}
.nav-brand img{height:26px;width:auto}
.nav-links{display:flex;gap:4px;margin-left:8px}
.nav-links a{height:32px;display:flex;align-items:center;padding:0 10px;border-radius:6px;font-size:14px;font-weight:500;color:var(--text-2);
  transition:color .15s var(--ease),background-color .15s var(--ease)}
.nav-links a:hover{color:var(--snow);background:rgba(243,238,251,.06)}
.nav-cta{margin-left:auto;height:34px;display:flex;align-items:center;padding:0 14px;border-radius:8px;font-size:14px;font-weight:600;
  background:var(--snow);color:#140d26;transition:background-color .15s var(--ease)}
.nav-cta:hover{background:#fff}
#everest [id]{scroll-margin-top:80px}

/* announcement chip above the headline */
.announce{display:inline-flex;align-items:center;gap:12px;height:42px;padding:4px 12px 4px 4px;border-radius:10px;
  border:1px solid rgba(243,238,251,.14);background:rgba(10,8,24,.55);font-size:14px;line-height:20px;color:var(--text-2);
  transition:border-color .15s var(--ease),background-color .15s var(--ease)}
.announce img{display:block;width:52px;height:32px;object-fit:cover;border-radius:6px}
.announce b{font-weight:600;color:var(--snow)}
.announce svg{display:block;width:16px;height:16px;fill:var(--pink);transition:transform .15s var(--ease)}
.announce:hover{border-color:rgba(255,143,200,.45);background:rgba(20,12,40,.7)}
.announce:hover svg{transform:translateX(2px)}

/* season 4 feature */
.s4{perspective:1400px;margin-top:24px}
.s4-card{display:grid;grid-template-columns:minmax(0,1.45fr) minmax(0,1fr);border-radius:16px;padding:1px;
  background:linear-gradient(135deg,#5b4fd6 0%,#c43cb0 45%,#ff7a9a 75%,#ffae6b 100%);
  transform:rotateX(var(--rx,0deg)) rotateY(var(--ry,0deg));transition:transform .4s var(--ease);will-change:transform}
.s4-card.tilting{transition:transform .08s linear}
.s4-art{position:relative;overflow:hidden;border-radius:15px 0 0 0;background:#2a1a4a}
.s4-art img{display:block;width:100%;height:100%;object-fit:cover;transform:scale(1.02);transition:transform .6s var(--ease)}
.s4-card:hover .s4-art img{transform:scale(1.05)}
.s4-art::after{content:"";position:absolute;inset:0;pointer-events:none;opacity:0;transition:opacity .3s var(--ease);
  background:radial-gradient(600px circle at var(--mx,50%) var(--my,50%),rgba(255,255,255,.18),transparent 45%)}
.s4-card:hover .s4-art::after{opacity:1}
.s4-info{display:flex;flex-direction:column;justify-content:center;padding:32px;border-radius:0 15px 0 0;
  background:linear-gradient(160deg,#21143f 0%,#1a1030 55%,#2a1230 100%)}
/* season 4 timeline strip */
.s4-tl{grid-column:1/-1;list-style:none;display:grid;grid-template-columns:repeat(5,1fr);padding:24px 32px 22px;
  border-radius:0 0 15px 15px;background:#150d29;border-top:1px solid rgba(255,143,200,.18)}
.s4-tl li{position:relative;padding-top:22px}
.s4-tl li::before{content:"";position:absolute;top:5px;left:0;right:0;height:2px;background:rgba(243,238,251,.12)}
.s4-tl li:first-child::before{left:5px}
.s4-tl li:last-child::before{right:auto;width:6px}
.s4-tl li.done::before,.s4-tl li.now::before{background:linear-gradient(90deg,#c43cb0,#ff7a9a)}
.s4-tl li.now::before{right:auto;width:6px}
.s4-tl .dot{position:absolute;top:0;left:0;width:12px;height:12px;border-radius:50%;background:#150d29;border:2px solid rgba(243,238,251,.3)}
.s4-tl li.done .dot{background:#d63384;border-color:#d63384}
.s4-tl li.now .dot{background:var(--pink);border-color:var(--pink);box-shadow:0 0 0 4px rgba(255,143,200,.2)}
.s4-tl .lbl{display:block;font-size:13px;line-height:18px;color:var(--muted)}
.s4-tl time{display:block;margin-top:2px;font-family:var(--mono);font-size:14px;line-height:20px;color:var(--text-2);font-variant-numeric:tabular-nums}
.s4-tl li.now .lbl{color:var(--pink)}
.s4-tl li.now time{color:var(--snow)}
.s4-title{font-family:'Bricolage Grotesque',sans-serif;font-weight:600;font-size:clamp(2.25rem,4vw,3rem);line-height:1.05;
  letter-spacing:-.025em;color:var(--snow)}
.s4-sub{font-size:15px;color:var(--text-2);margin-top:4px}
.s4-copy{font-size:16px;line-height:1.6;color:#cdc6e0;margin-top:16px}
.s4-actions{margin-top:24px;display:flex;flex-wrap:wrap;gap:12px}
@media(max-width:760px){
  .s4-card{grid-template-columns:1fr}
  .s4-art{border-radius:15px 15px 0 0;aspect-ratio:1.5625}
  .s4-info{border-radius:0;padding:24px}
  .s4-tl{grid-template-columns:1fr;padding:20px 24px;gap:0}
  .s4-tl li{padding:0 0 16px 26px;display:flex;justify-content:space-between;align-items:baseline;gap:12px}
  .s4-tl li:last-child{padding-bottom:0}
  .s4-tl li::before,.s4-tl li:first-child::before,.s4-tl li.now::before{top:12px;bottom:-2px;left:5px;right:auto;width:2px;height:auto}
  .s4-tl li:last-child::before{display:none}
  .s4-tl li.now::before{background:rgba(243,238,251,.12)}
  .s4-tl .dot{top:3px}
  .s4-tl time{margin-top:0}
}
.wordmark{font-family:'Bricolage Grotesque',sans-serif;font-weight:600;font-size:clamp(4.5rem,12vw,9rem);
  line-height:.95;letter-spacing:-.035em;color:var(--snow);margin-top:24px}
.wordmark .dot{background:linear-gradient(180deg,#ff5fa8 20%,#ff9a5a 95%);-webkit-background-clip:text;background-clip:text;color:transparent}
.tagline{max-width:36rem;color:var(--text-2);font-size:19px;line-height:30px;margin-top:24px}
.hero-btns{margin-top:32px;display:flex;flex-wrap:wrap;justify-content:center;gap:12px}
.btn{display:inline-flex;align-items:center;gap:8px;height:46px;padding:0 20px;border-radius:10px;
  font-weight:600;font-size:15px;transition:background-color .15s var(--ease),border-color .15s var(--ease),transform .12s var(--ease)}
.btn:active{transform:scale(.98)}
.btn svg{width:18px;height:18px;fill:currentColor}
.btn-primary{background:var(--snow);color:#140d26;box-shadow:inset 0 1px 0 rgba(255,255,255,.5)}
.btn-primary:hover{background:#fff}
.btn-secondary{background:var(--panel);color:var(--snow);border:1px solid var(--line)}
.btn-secondary:hover{background:var(--panel-2)}
.scroll-cue{position:absolute;bottom:32px;left:50%;transform:translateX(-50%);color:var(--muted);transition:color .15s var(--ease)}
.scroll-cue:hover{color:var(--snow)}
.scroll-cue svg{display:block;width:24px;height:24px;fill:currentColor}
#everest a:focus-visible,#everest button:focus-visible,#everest input:focus-visible{outline:2px solid var(--pink);outline-offset:2px}

/* sections share one heading style */
.section{max-width:940px;margin:0 auto;padding:64px 24px 0}
.section-h{font-family:'Bricolage Grotesque',sans-serif;font-weight:600;font-size:clamp(1.75rem,3.5vw,2.25rem);
  line-height:1.15;letter-spacing:-.02em;color:var(--snow);display:flex;align-items:center;gap:16px}
.section-h::after{content:"";flex:1;height:1px;background:var(--line)}
.section-sub{color:var(--text-2);font-size:15px;line-height:22px;margin-top:8px}

/* about */
.about-block+.about-block{margin-top:48px;padding-top:48px;border-top:1px solid var(--hairline)}
.about p{color:#cdc6e0;font-size:17px;line-height:1.75;margin-top:16px;max-width:780px}
.about b{color:var(--snow);font-weight:600}
.about .name{color:var(--pink);font-weight:600}

/* ---------- archive browser (shared look) ---------- */
.browser{max-width:820px;margin:1.5rem auto;padding:0 1.2rem 6rem}
.season-head{font-weight:700;text-transform:uppercase;letter-spacing:.14em;
  font-size:.74rem;color:var(--ice);text-align:center;margin:1.5rem 0 1.2rem}
.season-head b{color:var(--accent)}
.search-bar{position:relative;max-width:520px;margin:0 auto 1.4rem}
.search-bar input{width:100%;padding:.7rem 1rem .7rem 2.5rem;border:1px solid var(--line);border-radius:10px;
  background:#0a1120;color:var(--snow);font-size:.95rem;font-family:inherit;outline:none;transition:border-color .2s}
.search-bar input:focus{border-color:var(--accent)}
.search-bar svg{position:absolute;left:.85rem;top:50%;transform:translateY(-50%);width:16px;height:16px;fill:#4a5c7e}
.tabs{display:flex;justify-content:center;flex-wrap:wrap;gap:.4rem;margin:0 auto 1.4rem}
.tab{padding:.55rem 1.4rem;background:transparent;border:1px solid var(--line);color:var(--muted);
  cursor:pointer;font-size:.9rem;font-weight:600;font-family:inherit;border-radius:8px;transition:background-color .18s,color .18s,border-color .18s}
.tab:hover:not(.active){background:var(--panel-2);color:var(--snow)}
.tab.active{background:var(--accent);border-color:var(--accent);color:#fff}

.season{display:none}
.season.active{display:block}
.category{margin-bottom:.5rem;border:1px solid var(--line);border-radius:10px;overflow:hidden;background:var(--panel)}
.category-header{display:flex;align-items:center;justify-content:space-between;padding:.85rem 1rem;cursor:pointer;user-select:none;transition:background .15s}
.category-header:hover{background:var(--panel-2)}
.category-header h3{font-size:.9rem;font-weight:700;text-transform:uppercase;letter-spacing:.05em;color:#d4deef}
.category-header .count{font-size:.7rem;color:var(--ice);background:#0a1120;padding:.15rem .55rem;border-radius:10px;margin-left:.5rem}
.category-header .arrow{transition:transform .2s;fill:#4a5c7e;width:18px;height:18px;flex-shrink:0}
.category.open .arrow{transform:rotate(180deg)}
.channel-list{display:none;padding:.25rem .5rem .5rem}
.category.open .channel-list{display:block}
.channel-list.flat{display:block;padding:.5rem;border:1px solid var(--line);border-radius:10px;background:var(--panel)}
.channel-link{display:flex;align-items:center;gap:.5rem;padding:.5rem .65rem;color:#aebbd2;border-radius:6px;font-size:.9rem;transition:background .12s,color .12s}
.channel-link:hover{background:var(--panel-2);color:#fff}
.channel-link .hash{color:var(--accent);font-weight:700;font-size:1.05rem;flex-shrink:0}
.no-results{display:none;text-align:center;color:var(--muted);padding:3rem 1rem}

/* ---------- Everest archive browser ---------- */
#everest .browser{max-width:940px;margin:0 auto;padding:64px 24px 0}
#sequester-browser{padding-bottom:80px!important}
#everest .tabs{justify-content:flex-start;gap:8px;margin:24px 0 12px}
#everest .tab{display:inline-flex;align-items:center;gap:10px;height:36px;padding:0 14px;border-radius:8px;
  font-weight:500;font-size:14px;color:var(--text-2);background:transparent;border:1px solid var(--line);
  transition:background-color .15s var(--ease),color .15s var(--ease),border-color .15s var(--ease)}
#everest .tab:hover:not(.active){background:var(--panel);color:var(--snow)}
#everest .tab.active{background:var(--accent);border-color:var(--accent);color:#fff}
#everest .tab .n{font-family:var(--mono);font-size:12px;color:var(--muted);font-variant-numeric:tabular-nums}
#everest .tab.active .n{color:rgba(255,255,255,.78)}
#everest .search-bar{max-width:none;margin:0 0 12px}
#everest .search-bar input{height:40px;padding:0 12px 0 36px;font-size:14px;background:var(--panel);border-radius:8px}
#everest .search-bar svg{left:12px;fill:var(--muted)}
#everest .category{margin-bottom:8px;border-radius:12px}
#everest .category-header{height:48px;padding:0 16px}
#everest .category-header>div{display:flex;align-items:baseline;gap:10px}
#everest .category-header h3{font-size:15px;font-weight:500;text-transform:none;letter-spacing:0;color:var(--snow)}
#everest .count{font-family:var(--mono);font-size:12px;color:var(--muted);background:none;padding:0;margin:0;font-variant-numeric:tabular-nums}
#everest .category-header .arrow{fill:var(--muted)}
#everest .channel-list{padding:0 8px 8px}
#everest .channel-link{height:36px;padding:0 10px;font-size:14px;color:var(--text-2)}
#everest .channel-link .hash{color:var(--muted);font-weight:500;font-size:15px}
#fiovivor .count{display:none}

/* ---------- recent activity ---------- */
.recent-card{display:grid;grid-template-columns:minmax(0,1.55fr) minmax(0,1fr);margin-top:24px;
  border:1px solid var(--line);border-radius:14px;overflow:hidden;background:var(--panel)}
.video-frame{position:relative;min-height:300px;background:#000}
.video-frame iframe{position:absolute;inset:0;width:100%;height:100%;border:0}
.recent-info{display:flex;flex-direction:column;padding:24px;border-left:1px solid var(--line)}
.recent-title{font-family:'Bricolage Grotesque',sans-serif;font-weight:600;font-size:clamp(1.5rem,3vw,1.875rem);
  line-height:1.15;letter-spacing:-.02em;color:var(--snow)}
.recent-facts{margin-top:20px;border-top:1px solid var(--hairline)}
.recent-facts div{display:flex;justify-content:space-between;gap:16px;padding:10px 0;border-bottom:1px solid var(--hairline);font-size:14px}
.recent-facts dt{color:var(--muted)}
.recent-facts dd{color:var(--snow);font-weight:500;font-variant-numeric:tabular-nums}
.recent-actions{margin-top:auto;padding-top:24px;display:flex;flex-wrap:wrap;align-items:center;gap:8px 16px}
.recent-btn{cursor:pointer;border:none;font-family:inherit;background:var(--accent);color:#fff;font-weight:600;font-size:14px;
  height:40px;padding:0 16px;border-radius:8px;transition:background-color .15s var(--ease),transform .12s var(--ease)}
.recent-btn:hover{background:#e0459a}
.recent-btn:active{transform:scale(.98)}
.recent-yt{color:var(--text-2);font-size:14px;font-weight:500;transition:color .15s var(--ease)}
.recent-yt:hover{color:var(--snow)}
@media(max-width:760px){
  .recent-card{grid-template-columns:1fr}
  .video-frame{min-height:0;aspect-ratio:16/9}
  .recent-info{border-left:none;border-top:1px solid var(--line)}
}

/* ---------- sequester archives ---------- */
.seq-panel{display:none}
.seq-panel.active{display:block}
.stream-link{display:flex;align-items:center;gap:10px;margin-bottom:8px;height:48px;padding:0 16px;
  border:1px solid var(--line);border-radius:12px;background:var(--panel);color:var(--snow);font-weight:500;font-size:15px;
  transition:background-color .15s var(--ease)}
.stream-link:hover{background:var(--panel-2)}
.stream-link svg{width:16px;height:16px;fill:var(--muted)}

/* ---------- FIOVIVOR (restored original blurple design) ---------- */
#fiovivor{background:#1a1a2e;color:#e0e0e0}
#fiovivor .fio-header{text-align:center;padding:2rem 1rem 1.5rem;background:linear-gradient(180deg,#16213e 0%,#1a1a2e 100%);border-bottom:1px solid #2a2a4a}
#fiovivor .fio-logo{max-width:150px;height:auto;margin-bottom:.5rem}
#fiovivor .fio-title{font-size:1.8rem;font-weight:700;color:#e0e0e0;letter-spacing:.02em}
#fiovivor .fio-header p{color:#888;font-size:.9rem;margin-top:.25rem}
#fiovivor .season-head{color:#8a8aa8}
#fiovivor .search-bar input{background:#0f0f23;border-color:#2a2a4a;border-radius:8px}
#fiovivor .search-bar input:focus{border-color:#5865f2}
#fiovivor .search-bar svg{fill:#666}
#fiovivor .tabs{gap:0}
#fiovivor .tab{padding:.7rem 2rem;border:1px solid #2a2a4a;color:#888;border-radius:0}
#fiovivor .tab:first-child{border-radius:8px 0 0 8px}
#fiovivor .tab:last-child{border-radius:0 8px 8px 0}
#fiovivor .tab:not(:first-child){border-left:none}
#fiovivor .tab.active{background:#5865f2;border-color:#5865f2;color:#fff}
#fiovivor .tab:hover:not(.active){background:#2a2a4a;color:#e0e0e0}
#fiovivor .category{background:#16213e;border-color:#2a2a4a}
#fiovivor .category-header:hover{background:#1e2d4d}
#fiovivor .category-header h3{color:#ccc}
#fiovivor .category-header .count{color:#888;background:#0f0f23}
#fiovivor .category-header .arrow{fill:#666}
#fiovivor .channel-link{color:#b0b0c0}
#fiovivor .channel-link:hover{background:#2a2a4a;color:#fff}
#fiovivor .channel-link .hash{color:#5865f2}
#fiovivor .channel-list.flat{background:#16213e;border-color:#2a2a4a}
#fiovivor .no-results{color:#666}

/* ---------- world nav flags ---------- */
.flag{position:fixed;top:50%;transform:translateY(-50%);z-index:30;cursor:pointer;
  display:flex;align-items:center;gap:.6rem;padding:1rem .9rem;border:1px solid var(--line);
  background:var(--night-2);color:var(--text-2);
  font-weight:500;font-size:13px;
  transition:background .2s,border-color .2s,transform .35s cubic-bezier(.76,0,.24,1),opacity .35s}
.flag:hover{background:var(--panel-2);color:var(--snow)}
.flag svg{width:16px;height:16px;fill:currentColor;flex-shrink:0}
.flag-left{left:0;border-left:none;border-radius:0 12px 12px 0;writing-mode:vertical-rl;text-orientation:mixed}
.flag-left:hover{transform:translateY(-50%) translateX(3px)}
.flag-right{right:0;border-right:none;border-radius:12px 0 0 12px;writing-mode:vertical-rl;text-orientation:mixed}
.flag-right:hover{transform:translateY(-50%) translateX(-3px)}
.flag-left .lbl,.flag-right .lbl{writing-mode:vertical-rl}
.flag-icon{display:none}
.flag-left.hidden{transform:translateY(-50%) translateX(-115%);pointer-events:none}
.flag-right.hidden{transform:translateY(-50%) translateX(115%);pointer-events:none}

/* ---------- viewer overlay ---------- */
.viewer{display:none;position:fixed;inset:0;z-index:100;background:var(--night);flex-direction:column}
.viewer.active{display:flex}
.viewer-bar{display:flex;align-items:center;gap:.75rem;padding:.6rem 1rem;background:var(--panel);border-bottom:1px solid var(--line);flex-shrink:0}
.viewer-back{display:flex;align-items:center;gap:.4rem;padding:.45rem .95rem;background:var(--accent);color:#fff;border:none;border-radius:7px;cursor:pointer;font-size:.85rem;font-weight:700;font-family:inherit}
.viewer-back:hover{filter:brightness(1.08)}
.viewer-back svg{width:15px;height:15px;fill:currentColor}
.viewer-title{color:#d9d2ea;font-size:.9rem;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.viewer-title .hash{color:var(--accent);font-weight:700;margin-right:.25rem}
.viewer iframe{flex:1;border:none;width:100%}
body.viewing{overflow:hidden}

#snow{transition:opacity .6s ease}

/* ---------- mountain backdrop: fixed photo that descends, drifts and turns with scroll ---------- */
.mtn{position:fixed;inset:0;z-index:0;overflow:hidden;pointer-events:none;transition:opacity .6s ease}
.mtn-img{position:absolute;left:-9%;right:-9%;top:-6vh;height:190vh;
  background:var(--night) url("everest-bg-large.jpg") 64% 0 / cover no-repeat;
  filter:brightness(.62) saturate(.9);will-change:transform,opacity;transform-origin:50% 30%;
  transform:translate3d(calc(var(--p,0) * -5%),calc(var(--p,0) * -80vh),0) scale(calc(1.12 - var(--p,0) * .12)) rotate(calc(-2deg + var(--p,0) * 4deg));
  opacity:var(--o,1)}
/* Leonida sunset: pink/purple grade over the sky and snow */
.mtn::before{content:"";position:absolute;inset:0;z-index:1;opacity:var(--o,1);mix-blend-mode:color;
  background:linear-gradient(180deg,rgba(92,44,190,.7) 0%,rgba(196,52,150,.6) 38%,rgba(255,110,120,.45) 62%,rgba(92,44,190,.5) 100%)}
.mtn::after{content:"";position:absolute;inset:0;z-index:2;
  background:linear-gradient(180deg,rgba(10,8,24,.1) 0%,rgba(10,8,24,.35) 55%,rgba(10,8,24,.72) 100%)}
@media(max-width:900px){ .mtn-img{background-image:url("everest-bg-small.jpg");background-position:66% 0} }
.photo-credit{max-width:940px;margin:0 auto;padding:0 24px 32px;color:var(--muted);font-size:12px;line-height:16px}
.photo-credit a{text-decoration:underline;text-underline-offset:2px}
.photo-credit a:hover{color:var(--snow)}
.toast{position:fixed;left:50%;bottom:2.4rem;transform:translateX(-50%) translateY(20px);z-index:200;
  background:rgba(14,22,38,.97);border:1px solid var(--line);color:var(--snow);
  padding:.85rem 1.5rem;border-radius:14px;font-weight:600;font-size:.95rem;
  box-shadow:0 14px 44px rgba(0,0,0,.55);opacity:0;pointer-events:none;transition:opacity .3s,transform .3s}
.toast.show{opacity:1;transform:translateX(-50%) translateY(0)}

@keyframes enter{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}

@media(max-width:600px){
  .flag-left,.flag-right{writing-mode:horizontal-tb;padding:.4rem;gap:0}
  .flag-left{border-radius:0 14px 14px 0}
  .flag-right{border-radius:14px 0 0 14px}
  .flag-left .lbl,.flag-right .lbl,.flag-left>svg,.flag-right>svg{display:none}
  .flag .flag-icon{display:block;width:30px;height:30px;object-fit:contain;border-radius:6px}
  .flag{top:auto;bottom:20px;transform:none}
  .flag-left:hover{transform:translateX(3px)}
  .flag-right:hover{transform:translateX(-3px)}
  .flag-left.hidden{transform:translateX(-115%)}
  .flag-right.hidden{transform:translateX(115%)}
  .hero{padding:96px 16px 72px}
  .nav{padding:0 16px;gap:16px}
  .nav-links{display:none}
  .announce{font-size:13px;gap:10px}
  .wordmark{font-size:clamp(3.5rem,18vw,5rem)}
  .tagline{font-size:17px;line-height:26px}
  .section,#everest .browser{padding:48px 16px 0}
  #sequester-browser{padding-bottom:64px!important}
}
@media(prefers-reduced-motion:reduce){
  *{animation:none!important;transition:none!important}
  html{scroll-behavior:auto}
}
</style>
</head>
<body>

<div class="mtn" id="mtn" aria-hidden="true"><div class="mtn-img" id="mtn-img"></div></div>
<canvas id="snow"></canvas>

<div class="viewport">
  <div class="track" id="track">

    <!-- ============ FIOVIVOR WORLD ============ -->
    <section class="world" id="fiovivor">
      <div class="fio-header">
        <img class="fio-logo" src="fiovivorlogo.png" alt="Fiovivor logo">
        <h1 class="fio-title">Fiovivor Archive</h1>
        <p>Fiovivor channel archives from Seasons 8, 9 &amp; 10</p>
      </div>
      <div class="browser">
        <div class="search-bar">
          <svg viewBox="0 0 24 24"><path d="M15.5 14h-.79l-.28-.27A6.47 6.47 0 0 0 16 9.5 6.5 6.5 0 1 0 9.5 16c1.61 0 3.09-.59 4.23-1.57l.27.28v.79l5 4.99L20.49 19l-4.99-5zm-6 0C7.01 14 5 11.99 5 9.5S7.01 5 9.5 5 14 7.01 14 9.5 11.99 14 9.5 14z"/></svg>
          <input type="text" class="search" placeholder="Search Fiovivor channels..." autocomplete="off">
        </div>
        <div class="tabs">
      __FIO_TABS__
        </div>
__FIO_PANELS__
        <div class="no-results">No channels found.</div>
      </div>
    </section>

    <!-- ============ EVEREST WORLD ============ -->
    <section class="world" id="everest">
      <div class="everest-inner">

        <header class="nav" id="nav">
          <a class="nav-brand" href="#top"><img src="everestlogo.png" alt="">Everest</a>
          <nav class="nav-links" aria-label="Sections">
            <a href="#season-4">Season 4</a>
            <a href="#recent-activity">Recent</a>
            <a href="#about">About</a>
            <a href="#everest-archives">Seasons</a>
            <a href="#sequester-browser">Sequesters</a>
            <a href="https://everestpedia.org" target="_blank" rel="noopener">Wiki</a>
          </nav>
          <a class="nav-cta" href="https://discord.gg/everest-org" target="_blank" rel="noopener">Join the server</a>
        </header>

        <div class="hero" id="top">
          <a class="announce" href="#season-4"><img src="s4-leonida-thumb.jpg" alt=""><span>Now casting <b>Season 4: Leonida</b></span><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9.3 6.3 8 7.6l4.4 4.4L8 16.4l1.3 1.3 5.7-5.7z"/></svg></a>
          <h1 class="wordmark">Everest<span class="dot">.</span></h1>
          <p class="tagline">An official spinoff of the Fiovivor series, running competitive Survivor seasons, sequesters and side games on Discord.</p>
          <div class="hero-btns">
            <a class="btn btn-primary" href="https://discord.gg/everest-org" target="_blank" rel="noopener">
              <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M19.3 5.3A17.5 17.5 0 0 0 15 4l-.2.4a16 16 0 0 1 3.8 1.2 15 15 0 0 0-12.9 0A16 16 0 0 1 9.5 4.4L9.3 4A17.5 17.5 0 0 0 5 5.3C2.3 9.3 1.6 13.2 2 17a17.7 17.7 0 0 0 5.3 2.7l.4-.6a11.5 11.5 0 0 1-1.8-.9l.4-.3a12.6 12.6 0 0 0 10.8 0l.4.3a11.5 11.5 0 0 1-1.8.9l.4.6A17.7 17.7 0 0 0 22 17c.5-4.5-.7-8.4-2.7-11.7zM8.9 14.8c-.9 0-1.6-.8-1.6-1.8s.7-1.8 1.6-1.8 1.6.8 1.6 1.8-.7 1.8-1.6 1.8zm6.2 0c-.9 0-1.6-.8-1.6-1.8s.7-1.8 1.6-1.8 1.6.8 1.6 1.8-.7 1.8-1.6 1.8z"/></svg>
              Join the server
            </a>
            <a class="btn btn-secondary" href="https://everestpedia.org" target="_blank" rel="noopener">
              <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 6.2C10.4 5 8.3 4.4 6 4.4c-1 0-2 .1-2.9.4-.4.1-.6.4-.6.8v12.1c0 .3.1.5.3.7.2.1.5.2.7.1.8-.2 1.6-.3 2.5-.3 2.1 0 4 .6 5.4 1.7.2.2.6.2.9 0 1.4-1.1 3.3-1.7 5.4-1.7.9 0 1.7.1 2.5.3.3.1.5 0 .7-.1.2-.2.3-.4.3-.7V5.6c0-.4-.2-.7-.6-.8-.9-.3-1.9-.4-2.9-.4-2.3 0-4.4.6-6 1.8zm-1.1 11.5c-1.4-.8-3.1-1.2-4.9-1.2-.6 0-1.2 0-1.8.1V6.2c.6-.1 1.2-.1 1.8-.1 2 0 3.7.5 4.9 1.4v10.2zm10-1.1c-.6-.1-1.2-.1-1.8-.1-1.8 0-3.5.4-4.9 1.2V7.5c1.2-.9 2.9-1.4 4.9-1.4.6 0 1.2 0 1.8.1v10.4z"/></svg>
              Read the wiki
            </a>
          </div>
          <a class="scroll-cue" href="#recent-activity" aria-label="Scroll to recent activity">
            <svg viewBox="0 0 24 24"><path d="M7.41 8.59L12 13.17l4.59-4.58L18 10l-6 6-6-6z"/></svg>
          </a>
        </div>

        <section class="section" id="season-4">
          <h2 class="section-h">Season 4</h2>
          <div class="s4">
            <div class="s4-card" id="s4-card">
              <div class="s4-art"><img src="s4-leonida.jpg" alt="Everest Season 4: Leonida logo" loading="lazy"></div>
              <div class="s4-info">
                <h3 class="s4-title">Leonida</h3>
                <p class="s4-sub">Everest Survivor, Season 4</p>
                <p class="s4-copy">Step into the sun-soaked state of Leonida in the classic game of Survivor! Stack up on cash, dodge the cops, and pull off the heist of a lifetime for an unforgettable adventure through the Keys!</p>
                <div class="s4-actions">
                  <a class="btn btn-primary" href="https://discord.gg/everest-org" target="_blank" rel="noopener">Join the server to apply</a>
                </div>
              </div>
              <ol class="s4-tl" id="s4-tl" aria-label="Season 4 timeline">
                <li data-date="2026-12-01"><span class="dot"></span><span class="lbl">Apps open</span><time datetime="2026-12-01">Dec 1</time></li>
                <li data-date="2027-01-13"><span class="dot"></span><span class="lbl">Apps close</span><time datetime="2027-01-13">Jan 13</time></li>
                <li data-date="2027-01-14"><span class="dot"></span><span class="lbl">Casting</span><time datetime="2027-01-14">Jan 14</time></li>
                <li data-date="2027-01-15"><span class="dot"></span><span class="lbl">Marooning</span><time datetime="2027-01-15">Jan 15</time></li>
                <li data-date="2027-02-25"><span class="dot"></span><span class="lbl">FTC / Reunion</span><time datetime="2027-02-25">Feb 25</time></li>
              </ol>
            </div>
          </div>
        </section>

        <section class="section" id="recent-activity">
          <h2 class="section-h">Recent activity</h2>
          <div class="recent-card">
            <div class="video-frame">
              <iframe src="__RECENT_EMBED__" title="__RECENT_TITLE__ livestream" loading="lazy"
                allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share"
                referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>
            </div>
            <div class="recent-info">
              <h3 class="recent-title">__RECENT_TITLE__</h3>
              <dl class="recent-facts">__RECENT_FACTS__</dl>
              <div class="recent-actions">
                <button class="recent-btn" data-open-seq="__RECENT_ARCHIVE__">Browse the archive</button>
                <a class="recent-yt" href="__RECENT_VIDEO__" target="_blank" rel="noopener">Watch on YouTube &#8599;</a>
              </div>
            </div>
          </div>
        </section>

        <div class="section about" id="about">
          <div class="about-block">
            <h2 class="section-h">What is Everest</h2>
            <p><b>Everest</b> is a collaborative ORG server founded by <span class="name">Fio</span>, alongside executive producers <span class="name">fishpog</span> and <span class="name">Mike</span>.</p>
            <p>At its core, Everest exists to create <b>high quality, competitive, and genuinely fun ORG experiences</b> that preserve what makes these games exciting in the first place. It also serves as an official spinoff and evolution of the Fiovivor series, building on that foundation while expanding what we are able to do as a team.</p>
          </div>
          <div class="about-block">
            <h2 class="section-h">What happens here</h2>
            <p>The <b>main focus</b> of Everest is our <b>Survivor ORG series</b>. These are long term, fully developed seasons where players compete socially, strategically and physically for the title of Sole Survivor, with a strong emphasis on structure and engaging gameplay.</p>
            <p>Each season is led by a designated <b>Season Lead</b>, who takes on the primary host role for that installment. While one person leads, <b>all hosts collaborate</b> behind the scenes to ensure each season is as polished and enjoyable as possible.</p>
            <p>Outside of Survivor, Everest also features <b>side projects</b> (ie: Sequesters, Minecraft Survivors, The Traitors) hosted by our team. These are designed to be more flexible and accessible for people who may not be able to commit to a full length ORG, while still keeping the same level of creativity and effort.</p>
            <p>Hosts are encouraged to <b>bring their own ideas to life,</b> meaning the server will continue to grow with new formats, experiments, and experiences over time.</p>
          </div>
        </div>

        <div class="browser" id="everest-browser">
          <h2 class="section-h" id="everest-archives">Season archives</h2>
          <div class="tabs everest-tabs">
            __EVEREST_TABS__
          </div>
          <div class="search-bar">
            <svg viewBox="0 0 24 24"><path d="M15.5 14h-.79l-.28-.27A6.47 6.47 0 0 0 16 9.5 6.5 6.5 0 1 0 9.5 16c1.61 0 3.09-.59 4.23-1.57l.27.28v.79l5 4.99L20.49 19l-4.99-5zm-6 0C7.01 14 5 11.99 5 9.5S7.01 5 9.5 5 14 7.01 14 9.5 11.99 14 9.5 14z"/></svg>
            <input type="text" class="search" placeholder="Search channels" autocomplete="off">
          </div>
__EVEREST_PANELS__
          <div class="no-results">No channels found.</div>
        </div>

        <div class="browser" id="sequester-browser">
          <h2 class="section-h">Sequester archives</h2>
          <p class="section-sub">Shorter games played live on stream, kept apart from the Survivor seasons</p>
          <div class="tabs seq-tabs">
            __SEQ_TABS__
          </div>
__SEQ_PANELS__
        </div>

        <p class="photo-credit">Background photo: <a href="__PHOTO_URL__" target="_blank" rel="noopener">__PHOTO_TITLE__</a> by __PHOTO_ARTIST__, <a href="__PHOTO_LICENSE_URL__" target="_blank" rel="noopener">__PHOTO_LICENSE__</a>, cropped and recolored</p>

      </div>
    </section>

  </div>
</div>

<!-- world nav flags -->
<button class="flag flag-left" id="to-fio" title="See Fiovivor archives">
  <svg viewBox="0 0 24 24"><path d="M14 7l-5 5 5 5V7z"/></svg>
  <span class="lbl">Also see our Fiovivor archives</span>
  <img class="flag-icon" src="fiovivorlogo.png" alt="Fiovivor">
</button>
<button class="flag flag-right" id="to-everest" title="Back to Everest" style="display:none">
  <span class="lbl">Back to Everest</span>
  <svg viewBox="0 0 24 24"><path d="M10 17l5-5-5-5v10z"/></svg>
  <img class="flag-icon" src="everestlogo.png" alt="Everest">
</button>

<div class="toast" id="toast"></div>

<!-- shared viewer -->
<div class="viewer" id="viewer">
  <div class="viewer-bar">
    <button class="viewer-back" id="viewer-back">
      <svg viewBox="0 0 24 24"><path d="M20 11H7.83l5.59-5.59L12 4l-8 8 8 8 1.41-1.41L7.83 13H20v-2z"/></svg>
      Back
    </button>
    <div class="viewer-title" id="viewer-title"></div>
  </div>
  <iframe id="viewer-frame" src="" title="Archive viewer"></iframe>
</div>

<script>
// ---------- world sliding ----------
var track = document.getElementById('track');
var toFio = document.getElementById('to-fio');
var toEverest = document.getElementById('to-everest');
var snowEl = document.getElementById('snow'), mtnEl = document.getElementById('mtn');
function showFio(){ track.classList.add('show-fio'); toFio.style.display='none'; toEverest.style.display='flex'; toEverest.classList.remove('hidden'); snowEl.style.opacity='0'; mtnEl.style.opacity='0'; }
function showEverest(){ track.classList.remove('show-fio'); toEverest.style.display='none'; toFio.style.display='flex'; toFio.classList.remove('hidden'); snowEl.style.opacity='1'; mtnEl.style.opacity='1'; }
toFio.addEventListener('click', showFio);
toEverest.addEventListener('click', showEverest);

// hide the side flag while scrolling down within a world, reveal on scroll up
function attachFlagAutohide(world, flag){
  var last = 0;
  world.addEventListener('scroll', function(){
    var y = world.scrollTop;
    if (y < 120) flag.classList.remove('hidden');
    else if (y > last + 6) flag.classList.add('hidden');
    else if (y < last - 6) flag.classList.remove('hidden');
    last = y;
  }, {passive:true});
}
attachFlagAutohide(document.getElementById('everest'), toFio);
(function(){
  // mark finished steps and the current one on the Season 4 timeline
  var items = document.querySelectorAll('#s4-tl li'), today = new Date(), cur = -1;
  items.forEach(function(li, i){ var d = new Date(li.dataset.date + 'T00:00:00'); if(d <= today) cur = i; });
  items.forEach(function(li, i){ if(i < cur) li.classList.add('done'); else if(i === cur) li.classList.add('now'); });
})();
(function(){
  var card = document.getElementById('s4-card');
  if(!card || matchMedia('(prefers-reduced-motion: reduce)').matches || !matchMedia('(hover: hover)').matches) return;
  card.addEventListener('pointermove', function(e){
    var r = card.getBoundingClientRect(), x = (e.clientX - r.left) / r.width, y = (e.clientY - r.top) / r.height;
    card.classList.add('tilting');
    card.style.setProperty('--ry', ((x - .5) * 6).toFixed(2) + 'deg');
    card.style.setProperty('--rx', ((.5 - y) * 6).toFixed(2) + 'deg');
    card.style.setProperty('--mx', (x * 100).toFixed(1) + '%');
    card.style.setProperty('--my', (y * 100).toFixed(1) + '%');
  });
  card.addEventListener('pointerleave', function(){
    card.classList.remove('tilting'); card.style.setProperty('--rx','0deg'); card.style.setProperty('--ry','0deg');
  });
})();
(function(){
  var w = document.getElementById('everest'), nav = document.getElementById('nav');
  function f(){ nav.classList.toggle('scrolled', w.scrollTop > 8); }
  w.addEventListener('scroll', f, {passive:true}); f();
})();
attachFlagAutohide(document.getElementById('fiovivor'), toEverest);

// toast + everest season tabs
function showToast(msg){
  var t = document.getElementById('toast');
  t.textContent = msg; t.classList.add('show');
  clearTimeout(t._timer); t._timer = setTimeout(function(){ t.classList.remove('show'); }, 2600);
}
document.querySelectorAll('.everest-tabs .tab').forEach(function(tab){
  tab.addEventListener('click', function(){
    document.querySelectorAll('.everest-tabs .tab').forEach(function(t){ t.classList.remove('active'); });
    tab.classList.add('active');
    document.querySelectorAll('#everest .season').forEach(function(sn){ sn.classList.remove('active'); });
    document.getElementById(tab.dataset.eseason).classList.add('active');
  });
});

// ---------- sequester tabs + recent activity ----------
function openSeq(id){
  document.querySelectorAll('.seq-tabs .tab').forEach(function(t){ t.classList.toggle('active', t.dataset.seq === id); });
  document.querySelectorAll('.seq-panel').forEach(function(p){ p.classList.toggle('active', p.id === id); });
}
document.querySelectorAll('.seq-tabs .tab').forEach(function(tab){
  tab.addEventListener('click', function(){ openSeq(tab.dataset.seq); });
});
document.querySelectorAll('[data-open-seq]').forEach(function(btn){
  btn.addEventListener('click', function(){
    openSeq(btn.dataset.openSeq);
    document.getElementById('sequester-browser').scrollIntoView({behavior:'smooth', block:'start'});
  });
});

// ---------- accordions ----------
document.querySelectorAll('.category-header').forEach(function(h){
  h.addEventListener('click', function(){ h.parentElement.classList.toggle('open'); });
});

// ---------- fiovivor tabs ----------
document.querySelectorAll('#fiovivor .tab').forEach(function(tab){
  tab.addEventListener('click', function(){
    document.querySelectorAll('#fiovivor .tab').forEach(function(t){t.classList.remove('active');});
    document.querySelectorAll('#fiovivor .season').forEach(function(s){s.classList.remove('active');});
    tab.classList.add('active');
    document.getElementById(tab.dataset.season).classList.add('active');
  });
});

// ---------- viewer ----------
var viewer = document.getElementById('viewer');
var viewerFrame = document.getElementById('viewer-frame');
var viewerTitle = document.getElementById('viewer-title');
var viewerBack = document.getElementById('viewer-back');
document.querySelectorAll('.channel-link').forEach(function(link){
  link.addEventListener('click', function(e){
    e.preventDefault();
    var name = link.textContent.trim().replace(/^#\s*/, '');
    viewerTitle.innerHTML = '<span class="hash">#</span> ' + name;
    viewerFrame.src = link.getAttribute('href');
    viewer.classList.add('active');
    document.body.classList.add('viewing');
  });
});
viewerBack.addEventListener('click', function(){
  viewer.classList.remove('active'); document.body.classList.remove('viewing'); viewerFrame.src='';
});
document.addEventListener('keydown', function(e){
  if(e.key==='Escape' && viewer.classList.contains('active')) viewerBack.click();
});

// ---------- per-world search ----------
document.querySelectorAll('.world').forEach(function(world){
  var input = world.querySelector('.search');
  if(!input) return;
  var noResults = world.querySelector('.no-results');
  var tabsEl = world.querySelector('.tabs');
  input.addEventListener('input', function(){
    var q = input.value.toLowerCase().trim();
    var anyVisible = false;
    world.querySelectorAll('.season').forEach(function(season){
      var seasonHas = false;
      season.querySelectorAll('.category').forEach(function(cat){
        var catHas = false;
        cat.querySelectorAll('.channel-link').forEach(function(link){
          var m = !q || link.textContent.toLowerCase().indexOf(q) !== -1;
          link.style.display = m ? '' : 'none';
          if(m) catHas = true;
        });
        cat.style.display = catHas ? '' : 'none';
        if(q && catHas) cat.classList.add('open');
        if(catHas) seasonHas = true;
      });
      season.querySelectorAll(':scope > .channel-list .channel-link').forEach(function(link){
        var m = !q || link.textContent.toLowerCase().indexOf(q) !== -1;
        link.style.display = m ? '' : 'none';
        if(m) seasonHas = true;
      });
      if(q){ season.style.display = seasonHas ? 'block' : 'none'; if(seasonHas) anyVisible = true; }
      else { season.style.display=''; anyVisible = true; }
    });
    if(tabsEl) tabsEl.style.display = q ? 'none' : '';
    if(q){
      world.querySelectorAll('.season').forEach(function(s){ if(s.style.display!=='none') s.classList.add('active'); });
    } else {
      var activeTab = world.querySelector('.tab.active');
      if(activeTab){
        world.querySelectorAll('.season').forEach(function(s){s.classList.remove('active');});
        document.getElementById(activeTab.dataset.season || activeTab.dataset.eseason).classList.add('active');
      }
    }
    if(noResults) noResults.style.display = (!anyVisible && q) ? 'block' : 'none';
  });
});

// ---------- mountain backdrop ----------
(function(){
  var world = document.getElementById('everest'), img = document.getElementById('mtn');
  var end = document.getElementById('everest-browser'), still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  var ticking = false;
  function update(){
    ticking = false;
    var span = Math.max(1, end.offsetTop - world.clientHeight * .35);
    var p = Math.min(1, Math.max(0, world.scrollTop / span));
    var o = 1 - Math.min(1, Math.max(0, (p - .55) / .45));
    o = o * o * (3 - 2 * o);
    if(!still) img.style.setProperty('--p', p.toFixed(4));
    img.style.setProperty('--o', o.toFixed(3));
  }
  world.addEventListener('scroll', function(){ if(!ticking){ ticking = true; requestAnimationFrame(update); } }, {passive:true});
  addEventListener('resize', update);
  update();
})();

// ---------- snow ----------
(function(){
  var c = document.getElementById('snow'), x = c.getContext('2d');
  var flakes = [], W, H;
  function resize(){ W=c.width=innerWidth; H=c.height=innerHeight; }
  resize(); addEventListener('resize', resize);
  var N = Math.min(70, Math.floor(W/20));
  for(var i=0;i<N;i++) flakes.push({x:Math.random()*W,y:Math.random()*H,r:Math.random()*1.6+0.5,d:Math.random()*0.7+0.3,o:Math.random()*0.35+0.15});
  function draw(){
    x.clearRect(0,0,W,H);
    for(var i=0;i<flakes.length;i++){
      var f=flakes[i];
      x.beginPath(); x.arc(f.x,f.y,f.r,0,6.283);
      x.fillStyle='rgba(234,241,255,'+f.o+')'; x.fill();
      f.y+=f.d; f.x+=Math.sin(f.y/40)*0.4;
      if(f.y>H){ f.y=-5; f.x=Math.random()*W; }
    }
    requestAnimationFrame(draw);
  }
  if(!matchMedia('(prefers-reduced-motion: reduce)').matches) draw();
})();
</script>
</body>
</html>
"""

out = (TEMPLATE
       .replace("__EVEREST_TABS__", everest_tabs_html)
       .replace("__EVEREST_PANELS__", everest_panels_html)
       .replace("__EVEREST_TOTAL__", f"{everest_total:,}")
       .replace("__FIO_TABS__", fio_tabs_html)
       .replace("__FIO_PANELS__", fio_panels_html)
       .replace("__FIO_TOTAL__", f"{fio_grand_total:,}")
       .replace("__SEQ_TABS__", seq_tabs_html)
       .replace("__PHOTO_URL__", PHOTO["url"])
       .replace("__PHOTO_TITLE__", html.escape(PHOTO["title"]))
       .replace("__PHOTO_ARTIST__", html.escape(PHOTO["artist"]))
       .replace("__PHOTO_LICENSE_URL__", PHOTO["license_url"])
       .replace("__PHOTO_LICENSE__", html.escape(PHOTO["license"]))
       .replace("__SEQ_PANELS__", seq_panels_html)
       .replace("__RECENT_TITLE__", html.escape(RECENT["title"]))
       .replace("__RECENT_EMBED__", youtube_embed(RECENT["video"]))
       .replace("__RECENT_ARCHIVE__", RECENT["archive"])
       .replace("__RECENT_FACTS__", recent_facts_html)
       .replace("__RECENT_VIDEO__", html.escape(RECENT["video"])))

with open(OUT, "w", encoding="utf-8") as f:
    f.write(out)

print(f"Wrote {OUT}")
for sid, label, total, _ in everest_worlds:
    print(f"  {sid}: {total} channels")
print(f"  Fiovivor:   {fio_grand_total} channels (S8/S9/S10 + Stage)")
