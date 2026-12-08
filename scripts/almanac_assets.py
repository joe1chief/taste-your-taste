"""Generate the versioned gallery tokens and README printing plates."""
from html import escape
import json



def gallery_tokens(tokens):
    colors, fonts = tokens["palette"], tokens["fonts"]
    entries = [*(f"  --{k}: {v};\n" for k, v in colors.items()),
               *(f"  --font-{k}: {v};\n" for k, v in fonts.items()),
               *(f"  --{k}: {v};\n" for k, v in tokens["layout"].items())]
    return '/* Generated from src/almanac-tokens.json; do not edit. */\n:root {\n' + "".join(entries) + "}\n"


def masthead(tokens, engraving, seal, counts):
    p, f = tokens["palette"], tokens["fonts"]
    # Use the same repo-owned vector plate in the gallery and the self-contained README SVG.
    drawing = engraving.split("</desc>", 1)[1].rsplit("</svg>", 1)[0]
    # Seal markup is an independently maintained local SVG, inlined so GitHub's
    # image renderer never needs to resolve a secondary request.
    seal = seal.split("</title>", 1)[1].rsplit("</svg>", 1)[0]
    metrics = [(counts["total"], "TRACKED PROJECTS"), (counts["curated"], "CURATED"),
               (counts["discovered"], "RADAR DISCOVERIES"), (11, "AGENT FORMATS")]
    ledger = "\n".join(
        f'<g transform="translate({366 + i * 142} 0)">'
        f'<path d="M0 183v73" stroke="{p["border-hairline"]}"/>'
        f'<text x="12" y="218" class="figure">{value:,}</text>'
        f'<text x="12" y="238" class="meta">{label}</text></g>'
        for i, (value, label) in enumerate(metrics)
    )
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 300" role="img" aria-labelledby="title desc">
<title id="title">Taste Your Taste</title>
<desc id="desc">An archive of coding-agent rules and engineering practice. {counts["total"]:,} tracked projects, {counts["curated"]:,} curated, {counts["discovered"]:,} Radar discoveries, 11 agent formats.</desc>
<style>
  .meta {{ font:500 10px {f["mono"]}; letter-spacing:.07em; fill:{p["ink-secondary"]}; }}
  .figure {{ font:500 29px {f["serif"]}; font-variant-numeric:tabular-nums; fill:{p["accent-navy"]}; }}
  .name {{ font:500 66px {f["serif"]}; letter-spacing:-.02em; fill:{p["ink-primary"]}; }}
  .deck {{ font:italic 22px {f["serif"]}; fill:{p["ink-primary"]}; }}
</style>
<rect x=".5" y=".5" width="959" height="299" fill="{p["bg-page"]}" stroke="{p["border-strong"]}"/>
<path d="M10 10h940v280H10zM346 22v256" fill="none" stroke="{p["border-hairline"]}"/>
<svg x="25" y="28" width="302" height="220" viewBox="0 0 310 226" aria-hidden="true">{drawing}</svg>
<svg x="296" y="238" width="24" height="24" viewBox="0 0 32 32" aria-hidden="true">{seal}</svg>
<text x="25" y="276" class="meta" style="font-size:9px">PLATE 01 · TRAITÉ ÉLÉMENTAIRE DE CHIMIE, 1789</text>
<text x="366" y="57" class="meta">DEVELOPER ALMANAC · DAILY RADAR</text>
<text x="365" y="126" class="name">Taste Your Taste</text>
<text x="368" y="158" class="deck">An archive of coding-agent rules and engineering practice.</text>
<rect x="366" y="183" width="568" height="73" fill="{p["bg-plate"]}" stroke="{p["border-hairline"]}"/>
{ledger}
</svg>
'''


def badge(tokens, key, value):
    p, f = tokens["palette"], tokens["fonts"]
    split, right = 20 + 7 * len(key), 20 + 7 * len(value)
    width = split + right
    family = escape(f["mono"], quote=True)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="26" viewBox="0 0 {width} 26" role="img" aria-label="{escape(key)}: {escape(value)}">
<rect width="{width}" height="26" fill="{p["accent-slate-soft"]}"/>
<rect width="{split}" height="26" fill="{p["accent-navy"]}"/>
<rect x=".5" y=".5" width="{width - 1}" height="25" fill="none" stroke="{p["border-hairline"]}"/>
<g font-family="{family}" font-size="10" font-weight="600" letter-spacing=".35">
<text x="10" y="17" fill="{p["bg-page"]}">{escape(key)}</text>
<text x="{split + 10}" y="17" fill="{p["ink-primary"]}">{escape(value)}</text>
</g></svg>
'''


def render_assets(root, counts):
    source = root / "src/almanac-tokens.json"
    if not source.is_file():
        return {}  # Alternate roots can run the catalog-only generator.
    tokens = json.loads(source.read_text(encoding="utf-8"))
    engraving = (root / "docs/assets/taste-engraving.svg").read_text(encoding="utf-8")
    seal = (root / "docs/assets/ex-libris.svg").read_text(encoding="utf-8")
    output = {
        root / "docs/almanac-tokens.css": gallery_tokens(tokens),
        root / "assets/almanac/masthead.svg": masthead(tokens, engraving, seal, counts),
    }
    for slug, key, value in (
        ("radar", "RADAR", "DAILY"), ("web", "WEB", "GALLERY"),
        ("npm", "NPM", "TASTE-CODE"), ("license", "LICENSE", "MIT"),
    ):
        output[root / f"assets/almanac/{slug}.svg"] = badge(tokens, key, value)
    return output
