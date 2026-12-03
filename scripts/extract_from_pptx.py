"""Extrae las campañas del PPTX "Calendario Co-Creation" a data/campaigns.csv.

Uso:
    python scripts/extract_from_pptx.py "ruta/Calendario Co-Creation Q1 2027.pptx"

Cada slide de calendario ("SS27 Q1 <mercado> digital calendar") se lee así:
- Columnas de semana: textos "W53 (28-3)", "W1 (4-10)", ...
- Filas de prioridad: líneas horizontales largas (P1 arriba, P2 medio, P3 abajo).
- Campañas: auto-shapes con texto y relleno de color; el color define la categoría
  según la leyenda inferior del slide.
"""
from __future__ import annotations

import csv
import re
import sys
import unicodedata
from pathlib import Path

from pptx import Presentation

# Leyenda del PPTX (color de relleno -> categoría)
LEGEND = {
    "9E1E29": "Basketball",
    "AA306C": "Sportswear",
    "007FC7": "Originals / Skate",
    "3D7953": "Outdoor",
    "E7CF00": "Football",
    "E8A200": "Running",
    "D6008B": "SPSP",
    "D60018": "Motorsport",
    "92D050": "Statement",
    "FF576C": "Training",
    "D9D7DA": "Cross-Category",
    "000000": "Statement",
}

MARKETS = {
    "lam": "LAM",
    "argentina": "Argentina",
    "brazil": "Brasil",
    "chile": "Chile",
    "colombia": "Colombia",
    "mexico": "México",
    "peru": "Perú",
}

WEEK_RE = re.compile(r"^W(\d+)\s*\(")


def hex_to_rgb(h: str) -> tuple[int, int, int]:
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def nearest_category(hex_color: str | None) -> str:
    if not hex_color:
        return "Statement"
    r, g, b = hex_to_rgb(hex_color)
    best, best_d = "Cross-Category", 1e9
    for h, cat in LEGEND.items():
        r2, g2, b2 = hex_to_rgb(h)
        d = (r - r2) ** 2 + (g - g2) ** 2 + (b - b2) ** 2
        if d < best_d:
            best, best_d = cat, d
    return best


def fill_hex(shape) -> str | None:
    try:
        if shape.fill.type == 1:  # solid
            try:
                return str(shape.fill.fore_color.rgb)
            except Exception:
                return "000000"  # color de tema (texto oscuro)
    except Exception:
        pass
    return None


def clean(text: str) -> str:
    text = text.replace("\x0b", " ").replace("–", "-").replace("—", "-")
    text = text.replace("�", "-")
    return re.sub(r"\s+", " ", text).strip(" |")


def parse_slide(slide):
    title = ""
    weeks = []  # (left, week_label)
    for sh in slide.shapes:
        if not sh.has_text_frame:
            continue
        t = sh.text_frame.text.strip()
        if "digital calend" in t.lower():
            title = t
        if WEEK_RE.match(t):
            weeks.append((sh.left + sh.width / 2, t))
    if not title or len(weeks) < 10:
        return None
    market_key = next((k for k in MARKETS if k in title.lower()), None)
    if not market_key:
        return None
    weeks.sort()
    centers = [c for c, _ in weeks]
    labels = [w for _, w in weeks]

    # líneas horizontales largas = límites de prioridad
    h_lines = sorted(
        sh.top for sh in slide.shapes if sh.height == 0 and sh.width > 10_000_000
    )
    # h_lines[0] = línea bajo encabezado, [1] = P1/P2, [2] = P2/P3
    b12 = h_lines[1] if len(h_lines) > 1 else 3_258_699
    b23 = h_lines[2] if len(h_lines) > 2 else 5_525_447

    def week_idx(x: float) -> int:
        return min(range(len(centers)), key=lambda i: abs(centers[i] - x))

    col_w = (centers[-1] - centers[0]) / (len(centers) - 1)
    rows = []
    for sh in slide.shapes:
        if not sh.name.startswith("Object15") or not sh.has_text_frame:
            continue
        raw = sh.text_frame.text
        if not raw.strip():
            continue
        parts = [clean(p) for p in raw.replace("\x0b", "\n").split("\n") if clean(p)]
        name = parts[0]
        date_label = " ".join(parts[1:])
        # "A-CLUBS BRINGBACKS FEB TBC" -> sin separador
        m = re.match(r"^(.*?)\s+((?:JAN|FEB|MAR|APR|DEC)\b.*)$", name)
        if not date_label and m:
            name, date_label = m.group(1), m.group(2)
        start = week_idx(sh.left + col_w * 0.35)
        end = week_idx(sh.left + sh.width - col_w * 0.35)
        end = max(start, end)
        mid_y = sh.top + sh.height / 2
        priority = "P1" if mid_y < b12 else ("P2" if mid_y < b23 else "P3")
        color = fill_hex(sh)
        rows.append(
            {
                "market": MARKETS[market_key],
                "campaign": re.sub(r"\s*-\s*TBC$", "", name),
                "week_idx": start,
                "date_label": date_label,
                "priority": priority,
                "category": nearest_category(color),
                "start_week": labels[start].split(" ")[0],
                "end_week": labels[end].split(" ")[0],
                "y": sh.top,
            }
        )
    return MARKETS[market_key], rows


def main(pptx_path: str, out_path: str):
    prs = Presentation(pptx_path)
    seen_markets = set()
    out = []
    for slide in prs.slides:
        res = parse_slide(slide)
        if not res:
            continue
        market, rows = res
        # Colombia tiene varias versiones del mismo calendario: tomamos la primera
        if market in seen_markets:
            continue
        seen_markets.add(market)
        rows.sort(key=lambda r: (r["priority"], r["week_idx"], r["y"]))
        out.extend(rows)

    # id estable por mercado + nombre
    used = set()
    for r in out:
        ascii_name = unicodedata.normalize("NFKD", f"{r['market']}-{r['campaign']}")
        ascii_name = ascii_name.encode("ascii", "ignore").decode()
        base = re.sub(r"[^a-z0-9]+", "-", ascii_name.lower()).strip("-")
        cid, n = base, 2
        while cid in used:
            cid, n = f"{base}-{n}", n + 1
        used.add(cid)
        r["campaign_id"] = cid
        del r["y"], r["week_idx"]

    fields = ["campaign_id", "market", "campaign", "date_label", "priority",
              "category", "start_week", "end_week"]
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(out)
    print(f"{len(out)} campañas en {len(seen_markets)} mercados -> {out_path}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    here = Path(__file__).resolve().parent.parent
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else str(here / "data" / "campaigns.csv"))
