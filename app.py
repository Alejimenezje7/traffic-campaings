"""Co-Creation Q1 2027 · Planner de activaciones de tráfico (SEO, Performance Media, CRM)."""
from __future__ import annotations

import html
from pathlib import Path

import pandas as pd
import streamlit as st

from core.catalog import (
    CATEGORY_COLORS, MARKETS, MONTHS, PRIORITIES, TEAMS, WEEK_INDEX, WEEK_LABELS, WEEKS,
    action_lookup, action_names, text_color,
)
from core.export import build_exports
from core.storage import get_store

st.set_page_config(page_title="Co-Creation Q1 · Activaciones", page_icon="🗓️", layout="wide")

DATA = Path(__file__).parent / "data" / "campaigns.csv"


# ------------------------------------------------------------------ datos
@st.cache_data
def load_campaigns() -> pd.DataFrame:
    df = pd.read_csv(DATA, dtype=str).fillna("")
    df["w"] = df.start_week.map(WEEK_INDEX)
    return df.sort_values(["w", "priority", "campaign"]).reset_index(drop=True)


store = get_store()


@st.cache_data(ttl=20, show_spinner=False)
def load_plan(_label: str) -> pd.DataFrame:
    return store.load()


def refresh_plan():
    load_plan.clear()


def week_span(c) -> str:
    return c.start_week if c.start_week == c.end_week else f"{c.start_week}–{c.end_week}"


def campaign_label(c) -> str:
    date = f" · {c.date_label}" if c.date_label else ""
    return f"{week_span(c)} · {c.priority} · {c.campaign}{date}"


campaigns_all = load_campaigns()
plan_all = load_plan(store.label)

# ------------------------------------------------------------------ sidebar
with st.sidebar:
    st.markdown("### 🗓️ Co-Creation Q1 2027")
    market = st.selectbox("Mercado", MARKETS, index=0)
    team = st.radio("Mi equipo", list(TEAMS), format_func=lambda t: f"{TEAMS[t]['icon']} {t}")
    owner = st.text_input("Responsable", placeholder="Nombre de quien carga")
    st.divider()
    st.caption("Prioridades")
    for p, d in PRIORITIES.items():
        st.caption(f"**{p}** — {d}")
    st.divider()
    st.caption(f"Almacenamiento: {store.label}")
    if st.button("↻ Recargar datos", width="stretch"):
        refresh_plan()
        st.rerun()

camps = campaigns_all[campaigns_all.market == market].copy()
plan = plan_all[plan_all.market == market].copy()

st.title(f"Calendario Co-Creation Q1 · {market}")
n_with = plan.campaign_id.nunique()
k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Campañas", len(camps))
k2.metric("Con activaciones", n_with)
for col, t in zip([k3, k4, k5], TEAMS):
    col.metric(f"{TEAMS[t]['icon']} {t}", f"{plan[plan.team == t].campaign_id.nunique()} camp.",
               help=f"{(plan.team == t).sum()} acciones cargadas")

tab_cal, tab_plan, tab_team, tab_exp = st.tabs(
    ["📅 Calendario", "✍️ Activar estrategias", "👥 Plan de mi equipo", "📥 Resumen y descarga"]
)


# ------------------------------------------------------------------ calendario
def calendar_html(df: pd.DataFrame, pl: pd.DataFrame) -> str:
    counts = pl.groupby(["campaign_id", "team"]).size().unstack(fill_value=0)
    cols = len(WEEKS)
    head = "".join(
        f'<div class="m" style="grid-column:{WEEK_INDEX[a]+2}/{WEEK_INDEX[b]+3}">{m}</div>'
        for m, a, b in MONTHS
    )
    head += "".join(
        f'<div class="w" style="grid-column:{i+2}"><b>{w}</b><span>{WEEK_LABELS[w]}</span></div>'
        for i, w in enumerate(WEEKS)
    )
    bands = ""
    for pr in ["P1", "P2", "P3"]:
        cards = ""
        for _, c in df[df.priority == pr].iterrows():
            s, e = WEEK_INDEX[c.start_week] + 1, WEEK_INDEX[c.end_week] + 2
            bg = CATEGORY_COLORS.get(c.category, "#999")
            badges = ""
            if c.campaign_id in counts.index:
                for t, meta in TEAMS.items():
                    n = int(counts.loc[c.campaign_id].get(t, 0))
                    if n:
                        badges += (f'<span class="b" style="background:{meta["color"]}">'
                                   f'{meta["short"]} {n}</span>')
            acts = pl[pl.campaign_id == c.campaign_id]
            tip = " | ".join(f"{t}: " + ", ".join(acts[acts.team == t].action)
                             for t in TEAMS if (acts.team == t).any()) or "Sin activaciones"
            cards += (
                f'<div class="c" title="{html.escape(tip)}" style="grid-column:{s}/{e};'
                f'background:{bg};color:{text_color(c.category)}">'
                f'<div class="n">{html.escape(c.campaign)}</div>'
                f'<div class="d">{html.escape(c.date_label)}</div>'
                f'<div class="bs">{badges}</div></div>'
            )
        bands += (f'<div class="band"><div class="p">{pr}</div>'
                  f'<div class="g">{cards}</div></div>')
    return f"""
<style>
.cal {{font-family: 'Helvetica Neue', Arial, sans-serif; overflow-x:auto}}
.cal .hd {{display:grid; grid-template-columns:48px repeat({cols}, minmax(104px,1fr)); gap:3px;}}
.cal .m {{background:#111;color:#fff;text-align:center;font-weight:700;font-size:12px;
  padding:4px 0;letter-spacing:.08em}}
.cal .w {{grid-row:2;text-align:center;font-size:11px;line-height:1.2;padding:4px 0}}
.cal .w span {{display:block;color:#888;font-size:9.5px}}
.cal .band {{display:grid;grid-template-columns:48px 1fr;border-top:2px solid #222;
  min-height:70px}}
.cal .band:nth-child(even) {{background:#f6f6f6}}
.cal .p {{font-weight:800;font-size:18px;display:flex;align-items:flex-start;
  justify-content:center;padding-top:8px}}
.cal .g {{display:grid;grid-template-columns:repeat({cols}, minmax(104px,1fr));gap:3px;
  grid-auto-flow:row dense;padding:5px 0;
  background-image:linear-gradient(90deg,#ddd 1px,transparent 1px);
  background-size:calc(100%/{cols}) 100%}}
.cal .c {{border-radius:5px;padding:5px 6px;font-size:10.5px;line-height:1.2;
  box-shadow:0 1px 2px rgba(0,0,0,.15);cursor:default;min-width:0}}
.cal .n {{font-weight:700;overflow-wrap:anywhere}}
.cal .d {{font-size:9px;opacity:.85}}
.cal .bs {{margin-top:3px;display:flex;flex-wrap:wrap;gap:2px}}
.cal .b {{color:#fff;font-size:9px;font-weight:700;border-radius:8px;padding:1px 5px;
  border:1px solid rgba(255,255,255,.7)}}
</style>
<div class="cal"><div class="hd">{head}</div>{bands}</div>"""


with tab_cal:
    f1, f2 = st.columns([3, 1])
    cats = f1.multiselect("Categorías", list(CATEGORY_COLORS), placeholder="Todas")
    only_active = f2.toggle("Solo con activaciones", value=False)
    view = camps
    if cats:
        view = view[view.category.isin(cats)]
    if only_active:
        view = view[view.campaign_id.isin(plan.campaign_id)]
    st.html(calendar_html(view, plan))
    st.caption("Pasa el cursor sobre una campaña para ver las acciones. Badges: "
               + " · ".join(f"**{m['short']}** = {t}" for t, m in TEAMS.items())
               + " (número de acciones).")
    legend = " ".join(
        f'<span style="display:inline-block;margin:2px 8px 2px 0;font-size:12px">'
        f'<span style="display:inline-block;width:10px;height:10px;background:{c};'
        f'margin-right:4px;border-radius:2px"></span>{k}</span>'
        for k, c in CATEGORY_COLORS.items()
    )
    st.html(legend)


# ------------------------------------------------------------------ activar
with tab_plan:
    st.subheader(f"{TEAMS[team]['icon']} {team} · ¿Qué vas a activar?")
    c1, c2, c3 = st.columns([2, 1, 1])
    q = c1.text_input("Buscar campaña", placeholder="Ej: Adizero, Clubs, Hot Sale…")
    prio_f = c2.multiselect("Prioridad", ["P1", "P2", "P3"], placeholder="Todas")
    pending = c3.toggle("Solo pendientes de mi equipo", value=False)

    opts = camps
    if q:
        opts = opts[opts.campaign.str.contains(q, case=False) | opts.date_label.str.contains(q, case=False)]
    if prio_f:
        opts = opts[opts.priority.isin(prio_f)]
    if pending:
        done = plan[plan.team == team].campaign_id.unique()
        opts = opts[~opts.campaign_id.isin(done)]

    if opts.empty:
        st.info("No hay campañas con esos filtros.")
    else:
        labels = {r.campaign_id: campaign_label(r) for r in opts.itertuples()}
        cid = st.selectbox("Campaña", list(labels), format_func=labels.get)
        c = camps.set_index("campaign_id").loc[cid]
        current = plan[(plan.campaign_id == cid) & (plan.team == team)]

        color = CATEGORY_COLORS.get(c.category, "#999")
        st.html(
            f'<div style="border-left:8px solid {color};padding:8px 14px;background:#fafafa;'
            f'border-radius:6px;font-family:Arial"><div style="font-size:20px;font-weight:800">'
            f'{html.escape(c.campaign)}</div><div style="color:#555">{c.priority} · {c.category}'
            f' · {week_span(c)} ({WEEK_LABELS[c.start_week]}) · {html.escape(c.date_label)}</div></div>'
        )

        lookup = action_lookup(team)
        with st.form(f"form_{market}_{cid}_{team}"):
            chosen = st.pills(
                "Acciones a activar",
                action_names(team),
                selection_mode="multi",
                default=[a for a in current.action if a in lookup],
                help="Selecciona una o varias. Guardar reemplaza lo que tu equipo tenía en esta campaña.",
            )
            if team == "Performance Media":
                st.caption("Formatos por canal:")
                st.dataframe(
                    pd.DataFrame([{"Canal": a.name, "Acción": a.description, "Formatos": a.formats}
                                  for a in TEAMS[team]["actions"]]),
                    hide_index=True, width="stretch",
                )
            elif team == "SEO":
                st.caption(f"**Full On-site optimization** = {lookup['Full On-site optimization'].description}")
            notes = st.text_area("Notas (opcional)",
                                 value=current.notes.iloc[0] if len(current) else "",
                                 placeholder="URL, keyword foco, fechas de envío, audiencias…")
            saved = st.form_submit_button("💾 Guardar activaciones", type="primary")

        if saved:
            if not owner.strip():
                st.warning("Escribe tu nombre en **Responsable** (barra lateral) antes de guardar.")
            else:
                store.save_team_plan(market, cid, team, chosen or [], notes, owner.strip())
                refresh_plan()
                st.toast(f"Guardado: {len(chosen or [])} acciones de {team} en {c.campaign}", icon="✅")
                st.rerun()

        others = plan[(plan.campaign_id == cid)]
        if not others.empty:
            st.markdown("**Plan actual de esta campaña (todos los equipos)**")
            for t in TEAMS:
                rows = others[others.team == t]
                if rows.empty:
                    continue
                note = f" — _{rows.notes.iloc[0]}_" if rows.notes.iloc[0] else ""
                st.markdown(f"{TEAMS[t]['icon']} **{t}**: {', '.join(rows.action)}{note}  \n"
                            f"<small>por {rows.owner.iloc[0]} · {rows.updated_at.iloc[0]}</small>",
                            unsafe_allow_html=True)


# ------------------------------------------------------------------ mi equipo
with tab_team:
    mine = plan[plan.team == team]
    if mine.empty:
        st.info(f"{team} aún no tiene activaciones en {market}.")
    else:
        g = (mine.groupby("campaign_id")
             .agg(acciones=("action", ", ".join), notas=("notes", "first"),
                  responsable=("owner", "first"), actualizado=("updated_at", "first"))
             .reset_index())
        g = g.merge(camps[["campaign_id", "campaign", "priority", "category", "start_week", "w"]],
                    on="campaign_id").sort_values(["w", "priority"])
        st.dataframe(
            g[["start_week", "priority", "campaign", "category", "acciones", "notas",
               "responsable", "actualizado"]].rename(columns={
                   "start_week": "Semana", "priority": "Prio", "campaign": "Campaña",
                   "category": "Categoría", "acciones": "Acciones", "notas": "Notas",
                   "responsable": "Responsable", "actualizado": "Actualizado"}),
            hide_index=True, width="stretch",
        )
        cnt = mine.action.value_counts().rename_axis("Acción").reset_index(name="Campañas")
        st.bar_chart(cnt, x="Acción", y="Campañas", horizontal=True, color=TEAMS[team]["color"])


# ------------------------------------------------------------------ export
with tab_exp:
    e1, e2, e3 = st.columns([2, 1, 1])
    teams_sel = e1.multiselect("Equipos a incluir", list(TEAMS), default=list(TEAMS))
    prio_sel = e2.multiselect("Prioridad", ["P1", "P2", "P3"], default=["P1", "P2", "P3"],
                              key="exp_prio")
    only_act = e3.toggle("Solo campañas con activaciones", value=True)

    pl = plan[plan.team.isin(teams_sel)]
    ex = camps[camps.priority.isin(prio_sel)]
    if only_act:
        ex = ex[ex.campaign_id.isin(pl.campaign_id)]

    matrix = ex[["campaign_id", "start_week", "priority", "campaign", "category"]].copy()
    for t in teams_sel:
        m = pl[pl.team == t].groupby("campaign_id").action.agg(", ".join)
        matrix[t] = matrix.campaign_id.map(m).fillna("")
    st.dataframe(matrix.drop(columns="campaign_id").rename(columns={
        "start_week": "Semana", "priority": "Prio", "campaign": "Campaña", "category": "Categoría"}),
        hide_index=True, width="stretch")

    if not teams_sel:
        st.warning("Selecciona al menos un equipo.")
    else:
        key = (market, tuple(teams_sel), tuple(prio_sel), only_act, len(pl), pl.updated_at.max())
        if st.button("🖼️ Generar imagen y PDF", type="primary"):
            with st.spinner("Dibujando calendario…"):
                st.session_state.export = (key, *build_exports(ex, pl, teams_sel, market))
        exp = st.session_state.get("export")
        if exp and exp[0] == key:
            _, png, pdf = exp
            fname = f"cocreation_q1_{market.lower()}_activaciones"
            d1, d2, d3 = st.columns(3)
            d1.download_button("⬇️ Descargar PNG", png, f"{fname}.png", "image/png",
                               width="stretch")
            d2.download_button("⬇️ Descargar PDF", pdf, f"{fname}.pdf", "application/pdf",
                               width="stretch")
            d3.download_button("⬇️ Descargar CSV", matrix.to_csv(index=False).encode("utf-8-sig"),
                               f"{fname}.csv", "text/csv", width="stretch")
            st.image(png, caption="Vista previa", width="stretch")
        elif exp:
            st.caption("Los filtros o datos cambiaron: vuelve a generar.")
