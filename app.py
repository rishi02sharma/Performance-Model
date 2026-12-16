from functools import partial
import streamlit as st, plotly.graph_objects as go, re, io, hashlib
from engine import *
from export import files
from html import escape

st.set_page_config(
    page_title="Passage | Vessel Performance",
    layout="wide",
    page_icon=":material/directions_boat:",
)
dark = st.context.theme.type == "dark"
st.html("""<style>
.stApp{--surface:var(--st-secondary-background-color,transparent)}
[data-tag]{border-radius:6px!important;color:inherit!important;background:#2563EB25!important}
[data-tag] button{color:inherit!important}
[data-tag-index="1"]{background:#10b9812e!important}
[data-tag-index="2"]{background:#8b5cf636!important}
[data-tag-index="3"]{background:#f973162e!important}
[data-testid="stSidebar"] [data-testid="stDateInput"] input{font-size:12px!important;letter-spacing:-.4px}
.stMainBlockContainer>[data-testid="stVerticalBlock"]{gap:.7rem}

.stMainBlockContainer{padding:3.6rem 3% 2rem}
[data-testid="stSidebarUserContent"]{padding:.25rem 1rem 2rem!important}
[data-testid="stSidebar"]{border-right:1px solid #94a3b837}
[data-testid="stSidebar"] [data-testid="stVerticalBlock"]{gap:.6rem}
[data-testid="stSidebar"] [data-testid="stHorizontalBlock"]{gap:.6rem}
[data-testid="stSidebar"] [data-baseweb="tag"]{border-radius:6px;background:#2563eb24!important;color:inherit!important}
[data-testid="stSidebar"] [data-baseweb="tag"]:nth-child(2){background:#10b98129!important}
[data-testid="stSidebar"] [data-baseweb="tag"]:nth-child(3){background:#8b5cf62b!important}
[data-testid="stSidebar"] [data-baseweb="tag"]:nth-child(4){background:#f973162b!important}
[data-baseweb="select"]>div,[data-baseweb="input"],[data-testid="stNumberInputContainer"]{border:1px solid #94a3b845!important}
[data-testid="stNumberInputContainer"] [data-baseweb="input"]{border:0!important}
.brand{display:flex;gap:12px;align-items:center;margin-bottom:12px}
.brand b{font-size:20px;letter-spacing:2px}
.brand small,.klabel{display:block;font-size:11px;font-weight:700;letter-spacing:1.25px;opacity:.74}
.brand svg{border-radius:12px;background:linear-gradient(145deg,#2563EB,#06B6D4);padding:7px}
.kpis{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px}
.kpi,.model{background:var(--surface);border:1px solid #94a3b839;border-radius:11px;padding:15px 18px;box-shadow:0 2px 6px #0f172a09}
.kpi{border-top:4px solid var(--accent);transition:transform .15s}
.kpi:hover{transform:translateY(-2px)}
.kvalue{font-size:clamp(19px,1.7vw,29px);font-weight:750;letter-spacing:-.7px;line-height:36px;margin:4px 0}
.kvalue small,.detail{font-size:13px;font-weight:450;opacity:.74;letter-spacing:0}
.badge{display:inline-block;font-size:15px;letter-spacing:0;padding:0 13px;line-height:29px;border-radius:30px;background:color-mix(in srgb,var(--status) 13%,transparent);border:1px solid color-mix(in srgb,var(--status) 42%,transparent);color:var(--status)}
.model{background:#2586f510;border-color:#2586f536;padding:11px 16px;font-size:14px}
.hero{font-size:clamp(20px,1.8vw,30px);letter-spacing:-.6px;font-weight:750;margin:4px 0;line-height:1.2}
.st-key-curveLaden,.st-key-curveBallast{background:var(--surface);border-radius:13px;border:1px solid #94a3b837;padding:16px 19px}
.st-key-curveLaden [data-testid="stVerticalBlock"],.st-key-curveBallast [data-testid="stVerticalBlock"]{gap:.5rem}
[data-baseweb="tab-list"]{gap:24px}
[data-baseweb="tab"] p{font-weight:600}
@media(max-width:1050px){.kpis{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(max-width:500px){.kpi{padding:10px}.kvalue{font-size:17px}.kpis{gap:6px}}
</style>""")
s = st.sidebar
s.markdown(
    """<div class="brand"><svg width="43" height="43" viewBox="0 0 30 30" fill="none" stroke="white" stroke-width="2" stroke-linejoin="round"><path d="M4 20L2 13 15 8 28 13 25 20M7 11V5H23V11M15 8V21M1 24Q5 20 10 24T20 24T29 24"/></svg><div><b>PASSAGE</b><small>FLEET PERFORMANCE</small></div></div>""",
    unsafe_allow_html=True,
)
u = s.file_uploader("Noon reports", ["csv", "xlsx", "xls"])
if not u:
    st.title("Speed & fuel consumption")
    st.caption("Fleet Performance / Vessel Analytics")
    st.info(
        "Upload noon reports in the sidebar to compare laden and ballast performance. Use report-period fuel quantities in metric tonnes."
    )
    st.stop()
key = hashlib.sha256(u.getvalue()).hexdigest()[:12]
if u.name.lower().endswith("csv"):
    D = pd.read_csv(u, sep=None, engine="python", encoding_errors="replace")
else:
    book = pd.ExcelFile(u)
    sheet = s.selectbox("Worksheet", book.sheet_names)
    D = book.parse(sheet)
    key += ":" + sheet
D.columns = D.columns.astype(str).str.strip()
empty = pd.Series(np.nan, index=D.index)


def num(a):
    return pd.to_numeric(a, errors="coerce").astype(float)


with s.expander("Column mapping and units"):

    def col(label, default):
        opts = ["—"] + list(D)
        k = st.selectbox(
            label,
            opts,
            index=opts.index(default) if default in opts else 0,
            key=key + label,
        )
        return D[k] if k != "—" else empty

    d = pd.DataFrame(
        dict(
            Row=D.index + 2,
            Vessel=col("Vessel", "Vessel Name").fillna("Unknown"),
            Date=pd.to_datetime(
                col("Timestamp", "Message date (GMT)"),
                format="mixed",
                dayfirst=st.checkbox("Day first", True),
                errors="coerce",
            ),
            Voyage=col("Voyage", "Voyage ID"),
            Condition=col("Condition", "Condition").astype(str).str.strip().str.title(),
            Type=col("Report", "ReportType").astype(str).str.strip(),
            Wind=num(col("Beaufort", "Wind force (Bft)")),
            Sea=num(col("Douglas", "Sea state (Douglas scale)")),
        )
    )
    d["Hours"] = (
        num(col("Period steaming hours", "Running Time (hrs)"))
        + num(col("Additional minutes", "Running Time (mins)")).fillna(0) / 60
    )
    a = num(col("Aft m", "SW AFT [m]"))
    b = num(col("Forward m", "SW FWD [m]"))
    d["Draft"] = num(col("Mean draft override", "Draft")).fillna((a + b) / 2)
    d["Trim"] = num(col("Trim override m", "Trim")).fillna(a - b)
    mcr = st.number_input("MCR kW (0 unknown)", 0.0)
    d["Load"] = num(col("Load %", "Engine Load")).fillna(
        num(col("Power", "Average ME Power [kW]")) * 100 / (mcr or np.nan)
    )
    sog = num(col("Reported SOG", "Speed (knots)")).fillna(
        num(col("Ground distance NM", "True distance(NM)")) / d.Hours
    )
    stw = num(col("Reported STW", "STW")).fillna(
        num(col("Water distance NM", "Distance through water(NM)")) / d.Hours
    )
    density = st.number_input("LNG tonnes/m³ (0 unknown)", 0.0)
    for k in ["ME", "AE"]:
        grades = st.multiselect(
            k + " period tonnes",
            list(D),
            [
                c
                for c in D
                if re.match(
                    k + r" (OTHER )?(FO|VLSFO|ULSFO|GO|LSGO|MGO|HFO|MDO|Alternative)",
                    c,
                    re.I,
                )
            ],
            key=key + k,
        )
        gas = num(col(k + " LNG m³", k + " LNG (m3)"))
        G = D[grades].apply(num)
        mass = (
            G.sum(axis=1, min_count=1).fillna(pd.Series(np.where(gas > 0, 0, np.nan)))
            + gas.fillna(0) * density
        )
        invalid = (
            (G < 0).any(axis=1)
            | (D[grades].notna() & G.isna()).any(axis=1)
            | (gas < 0)
            | ((gas > 0) & (density == 0))
        )
        h = num(col(k + " elapsed operating hours (blank uses steaming)", "")).fillna(
            d.Hours
        )
        d[k + " hours"] = h
        d[k + " tonnes"] = mass.mask(invalid)
        d[k] = 24 * d[k + " tonnes"] / h.where(h > 0)


def reset_filters():
    for name in list(st.session_state):
        if name.startswith("filter_"):
            del st.session_state[name]


title, reset = s.columns([2.1, 1], vertical_alignment="center")
title.markdown("**Filters**")
reset.button(
    "Reset",
    on_click=reset_filters,
    help="Reset filters without clearing manually excluded rows.",
)
v = s.selectbox("Vessel", d.Vessel.unique(), key="filter_0")
basis = s.radio("Speed basis", ["SOG", "STW"], horizontal=True, key="filter_1")
d["Speed"] = sog if basis == "SOG" else stw
d = d[d.Vessel == v].replace([np.inf, -np.inf], np.nan).copy()
if d.Date.isna().all():
    st.error("Map a valid timestamp column.")
    st.stop()
dates = s.date_input(
    "Evaluation period", (d.Date.min().date(), d.Date.max().date()), key="filter_2"
)
if len(dates) != 2:
    st.stop()
types = s.multiselect(
    "Reports",
    d.Type.unique(),
    [x for x in d.Type.unique() if x.lower() in ["noon sea", "arrival"]],
    key="filter_3",
)
conds = s.multiselect(
    "Condition", ["Laden", "Ballast"], ["Laden", "Ballast"], key="filter_4"
)
target = s.radio("Consumption · MT/day", ["ME", "AE"], horizontal=True, key="filter_5")
hours = s.number_input("Steaming hours above", 0.0, value=20.0, key="filter_6")
mask = (
    d.Date.dt.normalize().between(pd.Timestamp(dates[0]), pd.Timestamp(dates[1]))
    & d.Type.isin(types)
    & d.Condition.isin(conds)
    & (d.Hours > hours)
)
for k, default in [
    ("Wind", 4),
    ("Sea", 3),
    ("Draft", None),
    ("Trim", None),
    ("Load", None),
]:
    l, r = s.columns(2)
    low = l.number_input(k + " min", value=None, step=0.1, key="filter_7" + k)
    high = r.number_input(
        k + " max",
        value=float(default) if default else None,
        step=0.1,
        key="filter_8" + k,
    )
    if low != None:
        mask &= d[k] >= low
    if high != None:
        mask &= d[k] <= high
s.caption(
    "Clear a bound to disable it. Draft and trim in metres, trim aft minus forward. Load in % MCR."
)
cap = s.number_input("Maximum permitted MT/day (0 unknown)", 0.0, key="filter_9")
with s.expander("Custom power model"):
    free = st.checkbox("Fit exponent (0.05–9)")
    n = st.number_input("Fixed exponent", 0.05, 10.0, 3.0, disabled=free)
    offset = st.checkbox("Fit additive intercept", False)
heading, actions = st.columns([2.15, 1.4], vertical_alignment="center")
engine_label = "Main engine" if target == "ME" else "Auxiliary engine"
heading.html(
    f'<div class="detail">Fleet Performance &nbsp; / &nbsp; Vessel Analytics</div><div class="hero">{escape(str(v))} · Speed &amp; Fuel Consumption</div><div class="detail">{basis} vs. {engine_label} ({target}) fuel consumption</div>'
)
toolbar = actions.empty()
s.caption(
    "Verify column mapping and fuel units. A blank individual grade counts as unused. Missing totals stay unknown. Rates use steaming hours unless separate elapsed hours are mapped."
)
d["Flags"] = ""
for test, msg in [
    (
        d[
            [
                "Speed",
                "Date",
                "Hours",
                "ME",
                "AE",
                "Wind",
                "Sea",
                "Draft",
                "Trim",
                "Load",
            ]
        ]
        .isna()
        .any(axis=1),
        "Missing field",
    ),
    (d.duplicated(["Date", "Type"], False), "Duplicate timestamp"),
    (
        (d.Hours > 26)
        | (d.Speed > 35)
        | (d.Load > 100)
        | (d.Load < 0)
        | (d[target] <= 0),
        "Check range",
    ),
]:
    d.loc[test, "Flags"] += msg + " / "
d["Filtered"] = mask
audit = d.copy()
d = (
    d[mask & (d.Speed > 0) & (d[target] > 0)]
    .drop_duplicates(["Date", "Type"])
    .sort_values("Date")
)
grid_panel = s.expander("Prediction grid")
lo = grid_panel.number_input("From · kn", 0.1, 60.0, 10.0)
hi = grid_panel.number_input("To · kn", 0.1, 60.0, 15.0)
step = grid_panel.number_input("Interval · kn", 0.01, 10.0, 0.5)
if hi <= lo:
    st.warning("Increase maximum speed.")
    st.stop()
grid = np.unique(np.r_[np.arange(lo, hi - 1e-9, step), hi])


# Use source row IDs because filtering and sorting change chart positions.
def change(scope, remove=(), restore=()):
    state = st.session_state[scope]
    old = state["excluded"]
    new = (old | set(remove)) - set(restore)
    if new != old:
        state["history"].append(old)
        state["pending"].difference_update(new)
        state["excluded"] = new
        state["revision"] += 1


def undo(scope):
    state = st.session_state[scope]
    if state["history"]:
        state["excluded"] = state["history"].pop()
        state["pending"].difference_update(state["excluded"])
        state["revision"] += 1


def clear_selection(scope):
    state = st.session_state[scope]
    state["pending"].clear()
    state["revision"] += 1


def unmark(scope, row):
    state = st.session_state[scope]
    state["pending"].discard(row)
    state["revision"] += 1


def chart_changed(scope, widget, visible, instant):
    points = st.session_state[widget]["selection"]["points"]
    ids = {str(row): row for row in visible}
    selected = set()
    for point in points:
        data = point.get("customdata")
        if isinstance(data, list) and data and str(data[0]) in ids:
            selected.add(ids[str(data[0])])
    if not selected:
        return
    state = st.session_state[scope]
    restore = selected & state["excluded"]
    active = selected - restore
    if instant:
        change(scope, active, restore)
    else:
        state["pending"].symmetric_difference_update(active)
        if restore:
            change(scope, restore=restore)
        else:
            state["revision"] += 1


def table_changed(scope, widget, rows):
    edits = st.session_state[widget]["edited_rows"]
    updates = {
        rows[int(i)]: edit["Exclude"] for i, edit in edits.items() if "Exclude" in edit
    }
    change(
        scope,
        [r for r in updates if updates[r]],
        [r for r in updates if not updates[r]],
    )


def reports_chart(fig, z, widget, scope):
    state = st.session_state[scope]
    pending = state["pending"]
    c1, c2, c3, c4 = st.columns([2.1, 1.6, 1, 1.4])
    c1.button(
        f"Remove selected ({len(pending)})",
        type="primary",
        key=scope + "apply",
        disabled=not pending,
        on_click=change,
        args=(scope, tuple(pending)),
        use_container_width=True,
    )
    c2.button(
        "Deselect all",
        key=scope + "clear",
        disabled=not pending,
        on_click=clear_selection,
        args=(scope,),
        use_container_width=True,
    )
    c3.button(
        "Undo",
        key=scope + "undo",
        on_click=undo,
        args=(scope,),
        disabled=not state["history"],
        use_container_width=True,
    )
    c4.button(
        "Restore all",
        key=scope + "reset",
        on_click=change,
        args=(scope, (), tuple(z.Row)),
        disabled=not z.Exclude.any(),
        use_container_width=True,
    )
    instant = st.session_state.get(scope + "instant", False)
    if instant:
        st.caption(
            "Click a report to remove it immediately. Click an orange cross to restore it."
        )
    else:
        st.caption(
            "Click a dot to select it, a purple diamond to deselect it, or an orange cross to restore it. Dashed extensions show extrapolation."
        )
    if pending:
        with st.container(horizontal=True):
            for row in sorted(pending):
                st.button(
                    f"× Row {row}",
                    key=scope + "unmark" + str(row),
                    on_click=unmark,
                    args=(scope, row),
                    help="Deselect this report",
                )
    marked = z.Row.isin(pending)
    for mask, label, color, symbol, size, action in [
        (
            marked,
            "Selected",
            "#c084fc" if dark else "#8634d2",
            "diamond",
            13,
            "Deselect",
        ),
        (z.Exclude, "Excluded", "#c56827", "x", 12, "Restore"),
        (
            ~z.Exclude & ~marked,
            "Reports",
            "#60a5fa" if dark else "#2563EB",
            "circle",
            9,
            "Remove" if instant else "Select",
        ),
    ]:
        pts = z[mask]
        if pts.empty:
            continue
        fig.add_scatter(
            x=pts.Speed,
            y=pts[target],
            mode="markers",
            customdata=[[str(r)] for r in pts.Row],
            text=pts.Date.astype(str),
            hovertemplate="%{text} · row %{customdata[0]}<br>%{x:.2f} kn · %{y:.2f} MT/day<extra>Click to "
            + action.lower()
            + "</extra>",
            name=label,
            marker=dict(
                color=color,
                symbol=symbol,
                opacity=0.94,
                size=size,
                line=dict(width=0.8, color="#111827" if dark else "#FFFFFF"),
            ),
        )
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=12, r=18, t=46, b=10),
        legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0),
        xaxis_title=basis + " · knots",
        yaxis_title=target + " · MT/day",
        height=410,
        hovermode="closest",
        clickmode="event+select",
    )
    fig.update_xaxes(gridcolor="rgba(148,163,184,.18)")
    fig.update_yaxes(gridcolor="rgba(148,163,184,.18)")
    st.plotly_chart(
        fig,
        config={"scrollZoom": True},
        key=widget,
        on_select=partial(chart_changed, scope, widget, tuple(z.Row), instant),
        selection_mode="points",
    )


def editor(z, scope, version, rows):
    st.caption(
        "Tick Exclude to remove a report from the fit. Untick it to restore the report."
    )
    st.data_editor(
        z,
        disabled=list(z.columns[1:]),
        hide_index=True,
        key=version + "table",
        on_change=table_changed,
        args=(scope, version + "table", rows),
    )


out = {}
if not conds:
    st.info("Select Laden or Ballast in the sidebar.")
for tab, condition in zip(st.tabs(conds or ["Select condition"]), conds):
    with tab:
        z = d[d.Condition == condition].copy()
        if z.empty:
            st.warning("No qualifying observations. Check filters and mappings.")
            continue
        med = z[target].median()
        mad = (z[target] - med).abs().median()
        z.loc[
            (z[target] - med).abs() > max(5 * mad, 0.4 * med), "Flags"
        ] += "Review consumption"
        scope = "review:" + repr((key, v, condition, target, basis))
        state = st.session_state.setdefault(
            scope, dict(excluded=set(), history=[], revision=0)
        )
        rows = tuple(z.Row)
        state.setdefault("pending", set()).intersection_update(rows)
        version = (
            scope
            + ":"
            + str(state["revision"])
            + ":"
            + hashlib.sha256(repr(rows).encode()).hexdigest()[:12]
        )
        z.insert(0, "Exclude", z.Row.isin(state["excluded"]))
        a = z[~z.Exclude]
        if len(a) < 5 or a.Speed.nunique() < 2:
            st.warning(
                "Fit paused. Keep at least five reports and two distinct speeds. Restore points to resume."
            )
            editor(z, scope, version, rows)
            reports_chart(go.Figure(), z, version + "plot", scope)
            continue
        T, M, best, why = evaluate(a, target, grid, cap, n, offset, free)
        L, H = a.Speed.min(), a.Speed.max()
        rating = "Low"
        if best:
            r = T.loc[best]
            rating = "Moderate" if r.Review == "Passed" else "Low"
            if (
                rating == "Moderate"
                and len(a) >= 50
                and r.Drift < 0.15
                and r.CV_RMSE < 0.1 * a[target].mean()
                and L <= lo < hi <= H
            ):
                rating = "High"
        status = {
            "Low": "#f59e0b" if dark else "#ad5800",
            "Moderate": "#60a5fa" if dark else "#2563eb",
            "High": "#34d399" if dark else "#047857",
        }[rating]
        rmse = f'{T.loc[best,"CV_RMSE"]:.3f}' if best else "—"
        cards = [
            (
                "#2563eb",
                "Reports",
                len(a),
                f"{len(z)} qualifying · {len(z)-len(a)} excluded",
            ),
            (
                "#10b981",
                "Observed speed",
                f"{L:.2f} – {H:.2f} <small>kn</small>",
                f"Reported {basis} range",
            ),
            (
                "#8b5cf6",
                "CV RMSE",
                rmse + " <small>MT/day</small>",
                why.split(".")[0] if best else "No eligible model",
            ),
            (
                "#f59e0b",
                "Confidence",
                f'<span class="badge" style="--status:{status}">● {rating}</span>',
                best or "Review model diagnostics",
            ),
        ]
        st.html(
            '<div class="kpis">'
            + "".join(
                f'<div class="kpi" style="--accent:{color}"><div class="klabel">{label.upper()}</div><div class="kvalue">{value}</div><div class="detail">{sub}</div></div>'
                for color, label, value, sub in cards
            )
            + "</div>"
        )
        curve, models, checks, obs = st.tabs(
            [
                "Speed–Consumption Curve",
                "Model Comparison",
                "Data Audit & Outliers",
                "Observations Table",
            ]
        )
        with obs:
            editor(z, scope, version, rows)
        with checks:
            st.markdown("**Selected and excluded reports**")
            review = z[z.Exclude | z.Row.isin(state["pending"])].copy()
            review.insert(0, "Status", np.where(review.Exclude, "Excluded", "Selected"))
            if len(review):
                st.dataframe(review, hide_index=True)
            else:
                st.caption("No points selected or removed.")
            st.markdown("**All vessel reports**")
            st.caption(
                "Filtered marks reports passing operating filters. Only positive speeds and consumption qualify. Duplicate timestamps of the same report type retain the first qualifying row."
            )
            st.dataframe(audit, hide_index=True)
        with curve, st.container(key="curve" + condition):
            if best:
                st.html(
                    f'<div class="model"><b>Recommended model &nbsp;·&nbsp; {best}</b> &nbsp; | &nbsp; y = {r.Equation} &nbsp; | &nbsp; R² = {r.R2:.3f}</div>'
                )
            else:
                st.warning(
                    "No reliable recommendation. Review model diagnostics before choosing a manual fit."
                )
            first, second, third = st.columns(
                [1.3, 2.5, 1.2], vertical_alignment="bottom"
            )
            pick = first.selectbox(
                "Displayed model", ["Automatic"] + list(M), key=condition + "pick"
            )
            chosen = best if pick == "Automatic" else pick
            options = [m for m in M if m != chosen]
            compare = second.multiselect(
                "Overlay models",
                options,
                default=[
                    m
                    for m in ["Linear", "Power", "Exponential", "Cubic + offset"]
                    if m in options
                ][:3],
                key=condition + "compare",
            )
            compare = [m for m in compare if m in options]
            with third.popover("Chart settings", width="stretch"):
                ci = st.checkbox("95% confidence interval", True, key=condition + "ci")
                pi = st.checkbox("95% prediction interval", False, key=condition + "pi")
                st.checkbox(
                    "Remove immediately on click",
                    key=scope + "instant",
                    disabled=bool(state["pending"]),
                )
            if chosen and pick != "Automatic":
                st.caption(
                    f"Displayed model · {chosen} · {T.loc[chosen,'Equation']} · {T.loc[chosen,'Review']}"
                )

            bands = [k for k, on in [("PI", pi), ("CI", ci)] if on]
            fig = go.Figure()
            lines = []
            for j, m in enumerate(([chosen] if chosen else []) + compare):
                p = M[m](
                    np.unique(np.r_[np.linspace(min(lo, L), max(hi, H), 350), L, H])
                )
                color = [
                    "#06B6D4",
                    "#F97316",
                    "#10B981",
                    "#8B5CF6",
                    "#ec4899",
                    "#a3a32c",
                    "#ef4444",
                    "#64748b",
                    "#b35321",
                ][j]
                if bands and m == chosen:
                    for k in bands:
                        fig.add_scatter(
                            x=list(p.kn) + list(p.kn[::-1]),
                            y=list(p[k + "_low"]) + list(p[k + "_high"][::-1]),
                            fill="toself",
                            fillcolor=(
                                "rgba(6,182,212,.16)"
                                if k == "CI"
                                else "rgba(59,130,246,.08)"
                            ),
                            line_width=0,
                            name=k + " 95%",
                            hoverinfo="skip",
                        )
                for seg, dash in [
                    (p[~p.Outside], "solid"),
                    (p[p.kn <= L], "dash"),
                    (p[p.kn >= H], "dash"),
                ]:
                    if len(seg) < 2:
                        continue
                    fig.add_scatter(
                        x=seg.kn,
                        y=seg.Estimate,
                        name=m,
                        legendgroup=m,
                        showlegend=dash == "solid",
                        mode="lines",
                        line=dict(
                            color=color,
                            dash=(
                                dash
                                if dash == "dash" or j == 0
                                else ["solid", "longdash", "dot", "dashdot"][
                                    1 + (j - 1) % 3
                                ]
                            ),
                            width=3 if j == 0 else 2,
                        ),
                    )
                    lines.append((m, seg, dash, color))
            reports_chart(fig, z, version + "plot", scope)
        table = M[chosen](grid) if chosen else pd.DataFrame({"kn": grid})
        with curve:
            if lo < L or hi > H:
                st.warning(
                    "The requested speed grid extends beyond observed speeds. Extrapolated estimates are exploratory."
                )
            with st.expander("Predictions · " + (chosen or "Select a model")):
                st.dataframe(table, hide_index=True)
        with models:
            st.write(why)
            st.dataframe(T)
            st.caption(
                "Bias is predicted minus actual. MAPE is a percentage. Drift is the largest fold change relative to mean consumption. Intervals use local regression uncertainty with independent, constant-variance errors and exclude model selection uncertainty. Confidence is a screening judgement."
            )
        summary = (
            f"{v} | {condition} | {basis} | {target} MT/day | {dates} | n={len(a)} | manually excluded={len(z)-len(a)} | observed {L:.2f}-{H:.2f} kn | recommended {best} | confidence {rating} | displayed {chosen} ({pick}) | "
            + why
        )
        out[condition] = (summary, table, T.reset_index(), z, lines, target)


@st.dialog("Performance report")
def report(preview):
    st.caption("Included conditions · " + ", ".join(out))
    if preview:
        for name, (summary, table, *_) in out.items():
            st.markdown("**" + name + "**")
            st.text(summary)
            st.dataframe(table, hide_index=True, height=190)
    with st.spinner("Preparing report files…"):
        excel, pdf = files(out)
    x, y = st.columns(2)
    x.download_button(
        "Download Excel", excel, "Performance.xlsx", on_click="ignore", width="stretch"
    )
    y.download_button(
        "Download PDF", pdf, "Performance.pdf", on_click="ignore", width="stretch"
    )


with toolbar.container():
    x, y = st.columns([1.2, 1])
    if x.button(
        "Export Excel & PDF", type="primary", disabled=not out, width="stretch"
    ):
        report(False)
    if y.button("Prepare Report", disabled=not out, width="stretch"):
        report(True)
