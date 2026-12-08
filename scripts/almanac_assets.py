"""Generate the versioned gallery tokens and README printing plates."""
from hashlib import sha256
from html import escape
import json
from math import ceil



def gallery_tokens(tokens):
    colors, fonts = tokens["palette"], tokens["fonts"]
    entries = [*(f"  --{k}: {v};\n" for k, v in colors.items()),
               *(f"  --font-{k}: {v};\n" for k, v in fonts.items()),
               *(f"  --{k}: {v};\n" for k, v in tokens["layout"].items())]
    return '/* Generated from src/almanac-tokens.json; do not edit. */\n:root {\n' + "".join(entries) + "}\n"


COVER_START = "<!-- TASTE:COVER:START -->"
COVER_END = "<!-- TASTE:COVER:END -->"
DESKTOP_COVER = "assets/almanac/masthead.svg"
MOBILE_COVER = "assets/almanac/masthead-compact.svg"


def cover_metrics(catalog):
    counts = catalog["counts"]
    return (
        (counts["total"], "TRACKED PROJECTS"),
        (counts["curated"], "CURATED"),
        (counts["discovered"], "RADAR DISCOVERIES"),
        (len(catalog.get("skills", [])), "SKILL PLAYBOOKS"),
    )


def metric_description(metrics):
    singular = {
        "TRACKED PROJECTS": "tracked project",
        "RADAR DISCOVERIES": "Radar discovery",
        "SKILL PLAYBOOKS": "skill playbook",
    }
    return ", ".join(f"{value:,} {singular.get(label, label.lower()) if value == 1 else label.lower()}"
                     for value, label in metrics)


def refresh_readme_cover(text, catalog, assets, root):
    if not assets and COVER_START not in text and COVER_END not in text:
        return text  # Minimal catalog-only roots do not publish a cover.
    if text.count(COVER_START) != 1 or text.count(COVER_END) != 1:
        raise ValueError("README must contain exactly one generated cover marker pair")
    before, tail = text.split(COVER_START)
    _, after = tail.split(COVER_END)

    def versioned(path):
        # A changed image gets a new URL in README; an identical rebuild does not.
        digest = sha256(assets[root / path].encode("utf-8")).hexdigest()[:16]
        return f"{path}?v={digest}"

    alt = escape(f"Taste Your Taste: {metric_description(cover_metrics(catalog))}. "
                 "Illustrated with Planche VI from Lavoisier’s 1789 chemistry treatise.", quote=True)
    return before + COVER_START + f'''
<p align="center">
  <picture>
    <source media="(max-width: 680px)" srcset="{versioned(MOBILE_COVER)}">
    <img src="{versioned(DESKTOP_COVER)}" alt="{alt}" width="820">
  </picture>
</p>
''' + COVER_END + after


def masthead(tokens, engraving, metrics, *, compact=False):
    p, f = tokens["palette"], tokens["fonts"]
    # Reference the same public-domain scan bytes for both covers and Pages.
    drawing = engraving.split("</desc>", 1)[1].rsplit("</svg>", 1)[0]
    if compact:
        width, height = 480, 493
        plate = (73, 119, 334, 244)
        grid = (20, 382, 440, 94)
        border = "M8 8h464v477H8z"
        name_size = 49
        meta_size = 11
        content = '''
<text x="20" y="33" class="meta">DEVELOPER ALMANAC · DAILY RADAR</text>
<text x="20" y="83" class="name">Taste Your Taste</text>
<text x="20" y="111" class="deck">An archive of coding-agent rules and engineering practice.</text>'''
    else:
        width, height = 960, 300
        plate = (25, 28, 302, 220)
        grid = (366, 183, 568, 73)
        border = "M10 10h940v280H10zM346 22v256"
        name_size = 66
        meta_size = 11
        content = '''
<text x="378" y="57" class="meta">DEVELOPER ALMANAC · DAILY RADAR</text>
<text x="378" y="126" class="name">Taste Your Taste</text>
<text x="378" y="158" class="deck">An archive of coding-agent rules and engineering practice.</text>'''
    gx, gy, gw, gh = grid
    px, py, pw, ph = plate
    columns, rows = (2, 2) if compact else (4, 1)
    cw, ch = gw // columns, gh // rows
    ledger = "\n".join(
        f'<g transform="translate({gx + (i % columns) * cw} {gy + (i // columns) * ch})" '
        f'data-metric="{label.lower().replace(" ", "-")}">'
        f'<text x="12" y="{27 if compact else 35}" class="figure">{value:,}</text>'
        f'<text x="{86 if compact else 12}" y="{27 if compact else 55}" class="meta">{label}</text></g>'
        for i, (value, label) in enumerate(metrics)
    )
    divisions = "".join(f"M{gx + i * cw} {gy}v{gh}" for i in range(1, columns))
    divisions += "".join(f"M{gx} {gy + i * ch}h{gw}" for i in range(1, rows))
    # Show the print's attribution outside the SVG in the README at both widths.
    # Desktop retains its in-image edition line; the compact image keeps it in the heading cap.
    caption = (
        '<text x="20" y="376" class="meta">PLATE 01 · TRAITÉ ÉLÉMENTAIRE DE CHIMIE, 1789</text>'
        if compact else '<text x="25" y="276" class="meta" style="font-size:9px">'
        'PLATE 01 · TRAITÉ ÉLÉMENTAIRE DE CHIMIE, 1789</text>'
    )
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">
<title id="title">Taste Your Taste</title>
<desc id="desc">An archive of coding-agent rules and engineering practice. {metric_description(metrics)}.</desc>
<style>
  .meta {{ font:500 {meta_size}px {f["mono"]}; letter-spacing:.07em; fill:{p["ink-muted"]}; }}
  .figure {{ font:400 29px {f["lining"]}; font-variant-numeric:lining-nums tabular-nums; font-feature-settings:"lnum" 1,"tnum" 1; fill:{p["ink-primary"]}; }}
  .name {{ font:400 {name_size}px {f["serif"]}; letter-spacing:-.02em; fill:{p["ink-primary"]}; }}
  .deck {{ font:italic {16 if compact else 18}px {f["serif"]}; letter-spacing:-.008em; fill:{p["ink-secondary"]}; }}
</style>
<rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="2" fill="{p["bg-page"]}" stroke="{p["border-hairline"]}"/>
<path d="{border}" fill="none" stroke="{p["border-grid"]}"/>
<svg x="{px}" y="{py}" width="{pw}" height="{ph}" viewBox="0 0 310 226" aria-hidden="true">{drawing}</svg>
{caption}
{content}
<rect x="{gx}" y="{gy}" width="{gw}" height="{gh}" fill="{p["bg-surface"]}" stroke="{p["border-hairline"]}"/>
<path d="{divisions}" fill="none" stroke="{p["border-grid"]}"/>
{ledger}
</svg>
'''



def badge(tokens, key, value):
    p, f = tokens["palette"], tokens["fonts"]
    split, right = (8 + ceil(6.4 * len(label)) for label in (key, value))
    width = split + right
    family = escape(f["mono"], quote=True)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="26" viewBox="0 0 {width} 26" role="img" aria-label="{escape(key)}: {escape(value)}">
<rect x=".5" y=".5" width="{width - 1}" height="25" rx="2" fill="{p["bg-plate"]}"/>
<path d="M{split} .5H2.5a2 2 0 0 0-2 2v21a2 2 0 0 0 2 2H{split}Z" fill="{p["accent-cobalt"]}"/>
<rect x=".5" y=".5" width="{width - 1}" height="25" rx="2" fill="none" stroke="{p["border-hairline"]}"/>
<g font-family="{family}" font-size="10" font-weight="600" text-anchor="middle" letter-spacing=".2" style='font-variant-numeric:lining-nums tabular-nums;font-feature-settings:"lnum" 1,"tnum" 1'>
<text x="{split / 2:g}" y="17" fill="{p["bg-page"]}">{escape(key)}</text>
<text x="{split + right / 2:g}" y="17" fill="{p["ink-primary"]}">{escape(value)}</text>
</g></svg>
'''


def render_assets(root, catalog):
    source = root / "src/almanac-tokens.json"
    if not source.is_file():
        return {}  # Alternate roots can run the catalog-only generator.
    tokens = json.loads(source.read_text(encoding="utf-8"))
    engraving = (root / "docs/assets/taste-engraving.svg").read_text(encoding="utf-8")
    output = {
        root / "docs/almanac-tokens.css": gallery_tokens(tokens),
        root / DESKTOP_COVER: masthead(tokens, engraving, cover_metrics(catalog)),
        root / MOBILE_COVER: masthead(tokens, engraving, cover_metrics(catalog), compact=True),
    }
    for slug, key, value in (
        ("radar", "RADAR", "DAILY"), ("web", "WEB", "GALLERY"),
        ("npm", "NPM", "TASTE-CODE"), ("license", "LICENSE", "MIT"),
    ):
        output[root / f"assets/almanac/{slug}.svg"] = badge(tokens, key, value)
    return output
