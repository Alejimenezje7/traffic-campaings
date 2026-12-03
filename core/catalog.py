"""Catálogo fijo: semanas del Q1, categorías y acciones por equipo de tráfico."""
from __future__ import annotations

from dataclasses import dataclass

# ---------------------------------------------------------------- Semanas Q1 2027
WEEKS = ["W53", "W1", "W2", "W3", "W4", "W5", "W6", "W7", "W8", "W9", "W10", "W11", "W12", "W13"]
WEEK_LABELS = {
    "W53": "28 dic – 3 ene", "W1": "4–10 ene", "W2": "11–17 ene", "W3": "18–24 ene",
    "W4": "25–31 ene", "W5": "1–7 feb", "W6": "8–14 feb", "W7": "15–21 feb",
    "W8": "22–28 feb", "W9": "1–7 mar", "W10": "8–14 mar", "W11": "15–21 mar",
    "W12": "22–28 mar", "W13": "29 mar – 4 abr",
}
MONTHS = [("ENERO", "W53", "W4"), ("FEBRERO", "W5", "W8"), ("MARZO", "W9", "W13")]
WEEK_INDEX = {w: i for i, w in enumerate(WEEKS)}

MARKETS = ["LAM", "Argentina", "Brasil", "Chile", "Colombia", "México", "Perú"]

PRIORITIES = {
    "P1": "Large banner en homepage · journey premium ecom & app · alta frecuencia NSL + PN",
    "P2": "Presencia en homepage · journey específico · frecuencia media NSL + PN",
    "P3": "Solo touchpoints tácticos",
}

# ---------------------------------------------------------------- Categorías (leyenda PPT)
CATEGORY_COLORS = {
    "Basketball": "#9E1E29",
    "Sportswear": "#9F3D73",
    "Originals / Skate": "#007FC7",
    "Outdoor": "#3D7953",
    "Football": "#E7CF00",
    "Running": "#E8A200",
    "SPSP": "#D6008B",
    "Motorsport": "#C00000",
    "Statement": "#1F1F1F",
    "Training": "#FF576C",
    "Cross-Category": "#BDBDBD",
}
LIGHT_CATEGORIES = {"Football", "Cross-Category", "Running"}  # texto oscuro encima


def text_color(category: str) -> str:
    return "#111111" if category in LIGHT_CATEGORIES else "#FFFFFF"


# ---------------------------------------------------------------- Equipos y acciones
@dataclass(frozen=True)
class Action:
    name: str
    description: str = ""
    formats: str = ""


TEAMS: dict[str, dict] = {
    "SEO": {
        "short": "SEO",
        "color": "#2E7D32",
        "icon": "🔎",
        "actions": [
            Action("Full On-site optimization",
                   "H1, Title, Metadescription, Above the fold copy, Below the fold copy, Linkstacks"),
            Action("H1"),
            Action("Title"),
            Action("Metadescription"),
            Action("ATF", "Above the fold copy"),
            Action("BTF", "Below the fold copy"),
            Action("In App Event"),
            Action("ASO"),
            Action("Backlinks"),
            Action("Linkstacks"),
            Action("Quicklinks"),
        ],
    },
    "Performance Media": {
        "short": "PM",
        "color": "#1565C0",
        "icon": "📣",
        "actions": [
            Action("Social – Meta", "Facebook e Instagram", "Feed, Stories y Reels · JPG / MP4"),
            Action("Social – TikTok", "TikTok Ads", "Video vertical 9:16 MP4"),
            Action("Google Ads – Search", "Anuncios de búsqueda basados en palabras clave",
                   "Anuncios de texto"),
            Action("Google Ads – PMax",
                   "Campañas automatizadas con presencia en diferentes inventarios de Google",
                   "Imágenes horizontales, cuadradas y verticales, videos y assets de texto"),
            Action("Google Ads – Demand Gen",
                   "Campañas orientadas a generar demanda en superficies visuales de Google",
                   "Imágenes, carruseles y videos"),
            Action("RankMyApp (RMA)", "Adquisición de usuarios y tráfico hacia App Stores",
                   "Banners JPG y GIF"),
            Action("RocketLab (RL)", "Publicidad de performance", "Banners estáticos y video MP4"),
            Action("Affiliates", "Publicidad mediante redes de afiliados",
                   "Banners display en múltiples dimensiones"),
        ],
    },
    "CRM": {
        "short": "CRM",
        "color": "#E65100",
        "icon": "✉️",
        "actions": [
            Action("NSL", "Newsletter"),
            Action("Push Notification"),
            Action("WhatsApp"),
            Action("App Inbox"),
            Action("In App Message"),
        ],
    },
}


def action_names(team: str) -> list[str]:
    return [a.name for a in TEAMS[team]["actions"]]


def action_lookup(team: str) -> dict[str, Action]:
    return {a.name: a for a in TEAMS[team]["actions"]}
