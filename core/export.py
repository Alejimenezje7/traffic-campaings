"""Exporta el calendario con las activaciones por equipo a PNG y PDF (matplotlib)."""
from __future__ import annotations

import io
import textwrap
from datetime import datetime

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.backends.backend_pdf import PdfPages  # noqa: E402
from matplotlib.patches import FancyBboxPatch, Rectangle  # noqa: E402

import pandas as pd  # noqa: E402

from core.catalog import (  # noqa: E402
    CATEGORY_COLORS, MONTHS, PRIORITIES, TEAMS, WEEK_INDEX, WEEK_LABELS, WEEKS, text_color,
)

# Medidas en pulgadas
LEFT = 0.9
COL_W = 1.95
TOP_TITLE = 0.75
MONTH_H = 0.3
WEEK_H = 0.42
PAD = 0.05
GAP = 0.07
NAME_LH = 0.155
BODY_LH = 0.13
CHARS_PER_COL = 36
LEGEND_H = 0.55
BAND_MIN = 0.7


def _team_lines(plan_c: pd.DataFrame, teams: list[str], width_chars: int) -> list[tuple[str, str]]:
    """[(texto, color)] con una o más líneas por equipo que tenga acciones."""
    out = []
    for team in teams:
        acts = plan_c.loc[plan_c.team == team, "action"].tolist()
        if not acts:
            continue
        txt = f"{TEAMS[team]['short']}: " + ", ".join(acts)
        for i, line in enumerate(textwrap.wrap(txt, width_chars, subsequent_indent="   ")):
            out.append((line, TEAMS[team]["color"]))
    return out


def _layout(campaigns: pd.DataFrame, plan: pd.DataFrame, teams: list[str]):
    cards = []
    for _, c in campaigns.iterrows():
        s, e = WEEK_INDEX[c.start_week], WEEK_INDEX[c.end_week]
        span = e - s + 1
        width_chars = int(CHARS_PER_COL * span)
        name_lines = textwrap.wrap(c.campaign, int(width_chars * 0.68)) or [""]
        sub = str(c.date_label) if isinstance(c.date_label, str) else ""
        plan_c = plan[plan.campaign_id == c.campaign_id]
        body = _team_lines(plan_c, teams, width_chars)
        h = PAD * 2 + NAME_LH * len(name_lines) + (BODY_LH if sub else 0)
        h += (BODY_LH * len(body) + PAD) if body else 0
        cards.append(dict(c=c, s=s, e=e, name=name_lines, sub=sub, body=body, h=h))

    bands = {}
    for pr in ["P1", "P2", "P3"]:
        offsets = [0.0] * len(WEEKS)
        placed = []
        for card in sorted((k for k in cards if k["c"].priority == pr),
                           key=lambda k: (k["s"], -len(k["body"]), k["c"].campaign)):
            y = max(offsets[card["s"]: card["e"] + 1])
            card["y"] = y
            placed.append(card)
            for i in range(card["s"], card["e"] + 1):
                offsets[i] = y + card["h"] + GAP
        bands[pr] = (placed, max(BAND_MIN, max(offsets) + GAP))
    return bands


def _draw_calendar(campaigns, plan, teams, title, subtitle):
    bands = _layout(campaigns, plan, teams)
    width = LEFT + COL_W * len(WEEKS) + 0.2
    grid_top = TOP_TITLE + MONTH_H + WEEK_H
    height = grid_top + sum(h for _, h in bands.values()) + LEGEND_H + 0.2

    fig = plt.figure(figsize=(width, height), dpi=100)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, width)
    ax.set_ylim(height, 0)
    ax.axis("off")

    ax.text(0.2, 0.38, title, fontsize=20, fontweight="bold", va="center")
    ax.text(0.2, 0.62, subtitle, fontsize=9, color="#555", va="center")

    # Meses y semanas
    for month, w0, w1 in MONTHS:
        x0 = LEFT + COL_W * WEEK_INDEX[w0]
        x1 = LEFT + COL_W * (WEEK_INDEX[w1] + 1)
        ax.add_patch(Rectangle((x0, TOP_TITLE), x1 - x0, MONTH_H, color="#111", lw=0))
        ax.text((x0 + x1) / 2, TOP_TITLE + MONTH_H / 2, month, color="white",
                fontsize=10, fontweight="bold", ha="center", va="center")
    for i, w in enumerate(WEEKS):
        x = LEFT + COL_W * i
        ax.text(x + COL_W / 2, TOP_TITLE + MONTH_H + 0.14, w, fontsize=9,
                fontweight="bold", ha="center", va="center")
        ax.text(x + COL_W / 2, TOP_TITLE + MONTH_H + 0.31, WEEK_LABELS[w], fontsize=6.5,
                color="#666", ha="center", va="center")

    # Bandas de prioridad
    y0 = grid_top
    for pr in ["P1", "P2", "P3"]:
        placed, bh = bands[pr]
        shade = {"P1": "#F4F4F4", "P2": "#FAFAFA", "P3": "#FFFFFF"}[pr]
        ax.add_patch(Rectangle((0.1, y0), width - 0.2, bh, color=shade, lw=0, zorder=0))
        ax.plot([0.1, width - 0.1], [y0, y0], color="#999", lw=0.8)
        ax.text(0.5, y0 + 0.25, pr, fontsize=16, fontweight="bold", ha="center", va="center")
        ax.text(0.5, y0 + 0.5, "\n".join(textwrap.wrap(PRIORITIES[pr].split("·")[0], 12)),
                fontsize=5.5, color="#666", ha="center", va="top")
        for card in placed:
            _draw_card(ax, card, y0)
        y0 += bh
    for i in range(len(WEEKS) + 1):
        x = LEFT + COL_W * i
        ax.plot([x, x], [TOP_TITLE + MONTH_H, y0], color="#DDD", lw=0.6, zorder=0.5)
    ax.plot([0.1, width - 0.1], [y0, y0], color="#999", lw=0.8)

    # Leyenda
    ly = y0 + 0.3
    x = 0.2
    ax.text(x, ly, "Equipos:", fontsize=8, fontweight="bold", va="center")
    x += 0.65
    for team in TEAMS:
        ax.add_patch(Rectangle((x, ly - 0.06), 0.12, 0.12, color=TEAMS[team]["color"]))
        short = TEAMS[team]["short"]
        ax.text(x + 0.18, ly, team if short == team else f"{short} = {team}", fontsize=8, va="center")
        x += 1.9
    x += 0.4
    ax.text(x, ly, "Categorías:", fontsize=8, fontweight="bold", va="center")
    x += 0.8
    for cat, col in CATEGORY_COLORS.items():
        ax.add_patch(Rectangle((x, ly - 0.06), 0.12, 0.12, color=col))
        ax.text(x + 0.18, ly, cat, fontsize=7.5, va="center")
        x += 0.25 + len(cat) * 0.075
    return fig


def _draw_card(ax, card, band_y):
    c = card["c"]
    x = LEFT + COL_W * card["s"] + 0.05
    w = COL_W * (card["e"] - card["s"] + 1) - 0.1
    y = band_y + GAP + card["y"]
    col = CATEGORY_COLORS.get(c.category, "#999")
    head_h = PAD * 2 + NAME_LH * len(card["name"]) + (BODY_LH if card["sub"] else 0)
    ax.add_patch(FancyBboxPatch((x, y), w, card["h"], boxstyle="round,pad=0,rounding_size=0.04",
                                fc="white", ec=col, lw=1.2, zorder=2))
    ax.add_patch(FancyBboxPatch((x, y), w, head_h, boxstyle="round,pad=0,rounding_size=0.04",
                                fc=col, ec=col, lw=1.2, zorder=3))
    tc = text_color(c.category)
    ty = y + PAD + NAME_LH / 2
    for line in card["name"]:
        ax.text(x + 0.06, ty, line, fontsize=7, fontweight="bold", color=tc, va="center", zorder=4)
        ty += NAME_LH
    if card["sub"]:
        ax.text(x + 0.06, ty - 0.02, card["sub"][:60], fontsize=5.8, color=tc, va="center", zorder=4)
    ty = y + head_h + PAD / 2 + BODY_LH / 2
    for line, tcol in card["body"]:
        ax.text(x + 0.06, ty, line, fontsize=6, color=tcol, fontweight="bold", va="center", zorder=4)
        ty += BODY_LH


def _table_pages(pdf, campaigns, plan, teams, title):
    rows = []
    for _, c in campaigns.iterrows():
        pc = plan[plan.campaign_id == c.campaign_id]
        cells = [", ".join(pc.loc[pc.team == t, "action"]) or "—" for t in teams]
        rows.append([c.start_week if c.start_week == c.end_week else f"{c.start_week}–{c.end_week}",
                     c.priority, c.campaign, c.category] + cells)
    headers = ["Semana", "Prio", "Campaña", "Categoría"] + teams
    widths = [0.8, 0.5, 2.6, 1.4] + [3.4] * len(teams)
    page_w, page_h = 11.69 + max(0, sum(widths) - 10.9), 8.27
    wraps = [10, 5, 32, 16] + [44] * len(teams)

    def wrapped(r):
        return [textwrap.wrap(str(v), wraps[i]) or [""] for i, v in enumerate(r)]

    i = 0
    page = 1
    while i < len(rows) or page == 1:
        fig = plt.figure(figsize=(page_w, page_h))
        ax = fig.add_axes([0, 0, 1, 1])
        ax.set_xlim(0, page_w)
        ax.set_ylim(page_h, 0)
        ax.axis("off")
        ax.text(0.4, 0.45, f"{title} — detalle por campaña", fontsize=13, fontweight="bold")
        y = 0.8
        x = 0.4
        ax.add_patch(Rectangle((0.35, y - 0.05), sum(widths) + 0.1, 0.3, color="#111"))
        for h, wdt in zip(headers, widths):
            ax.text(x, y + 0.1, h, fontsize=8, color="white", fontweight="bold", va="center")
            x += wdt
        y += 0.32
        while i < len(rows):
            cells = wrapped(rows[i])
            rh = 0.15 * max(len(c) for c in cells) + 0.08
            if y + rh > page_h - 0.3:
                break
            if i % 2 == 0:
                ax.add_patch(Rectangle((0.35, y - 0.04), sum(widths) + 0.1, rh, color="#F3F3F3", lw=0))
            x = 0.4
            for j, (lines, wdt) in enumerate(zip(cells, widths)):
                color = "#111"
                if j == 3:
                    ax.add_patch(Rectangle((x - 0.03, y + 0.01), 0.08, 0.1,
                                           color=CATEGORY_COLORS.get(rows[i][3], "#999")))
                    x_t = x + 0.1
                else:
                    x_t = x
                if j >= 4:
                    color = TEAMS[teams[j - 4]]["color"]
                ax.text(x_t, y + 0.06, "\n".join(lines), fontsize=7, color=color, va="top",
                        linespacing=1.25)
                x += wdt
            y += rh
            i += 1
        if not rows:
            ax.text(0.4, 1.4, "Sin campañas para los filtros seleccionados.", fontsize=10)
        pdf.savefig(fig)
        plt.close(fig)
        page += 1
        if not rows:
            break


def build_exports(campaigns: pd.DataFrame, plan: pd.DataFrame, teams: list[str],
                  market: str) -> tuple[bytes, bytes]:
    """Devuelve (png_bytes, pdf_bytes)."""
    campaigns = campaigns.copy()
    campaigns["_w"] = campaigns.start_week.map(WEEK_INDEX)
    campaigns = campaigns.sort_values(["_w", "priority", "campaign"])
    title = f"CO-CREATION Q1 2027 · {market.upper()} · Activaciones de tráfico"
    subtitle = (f"Equipos: {', '.join(teams)}  ·  {len(campaigns)} campañas  ·  "
                f"generado {datetime.now().strftime('%d/%m/%Y %H:%M')}")

    fig = _draw_calendar(campaigns, plan, teams, title, subtitle)
    png = io.BytesIO()
    fig.savefig(png, format="png", dpi=110)
    pdf = io.BytesIO()
    with PdfPages(pdf) as pp:
        pp.savefig(fig)
        _table_pages(pp, campaigns, plan, teams, title)
    plt.close(fig)
    return png.getvalue(), pdf.getvalue()
