"""
Tools the agent is allowed to call. Each one is a plain pandas function that
returns (result_dict, Evidence). Nothing here talks to a model.

Adding a tool = adding a capability. The agent cannot invent one.
"""
import os
import pandas as pd
from . import evidence as ev

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                    "dashboard", "data")
REAL = os.path.join(DATA, "dld_transactions.csv")
DEMO = os.path.join(DATA, "dld_demo.csv")

_cache = {}


def load():
    """Load DLD transactions, normalising the two export formats."""
    if "df" in _cache:
        return _cache["df"], _cache["source"]

    if os.path.exists(REAL):
        path, source = REAL, "DLD open data, real sales"
        report = os.path.join(os.path.dirname(DATA), "..", "pipeline", "extract_report.json")
        try:
            import json
            source += f" · pulled {json.load(open(report))['pulled_at'][:10]}"
        except Exception:
            pass
    else:
        path, source = DEMO, "SYNTHETIC demo data — generated, not real transactions"
    df = pd.read_csv(path)
    df.columns = [c.strip().lower() for c in df.columns]

    rename = {"instance_date": "date", "area_name_en": "area", "area_en": "area",
              "actual_worth": "price_aed", "trans_value": "price_aed",
              "procedure_area": "sqm", "reg_type_en": "reg_type",
              "is_offplan_en": "reg_type", "property_type_en": "property_type",
              "prop_type_en": "property_type", "rooms_en": "rooms"}
    for src, dst in rename.items():
        if src in df.columns and dst not in df.columns:
            df = df.rename(columns={src: dst})

    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.dropna(subset=["date", "price_aed"])
    df["area"] = df["area"].str.upper().str.strip()
    df["sqft"] = df.get("sqft", df["sqm"] * 10.7639)
    df["ppsf"] = df["price_aed"] / df["sqft"].replace(0, pd.NA)
    df["ym"] = df["date"].dt.to_period("M")

    _cache["df"], _cache["source"] = df, source
    return df, source


def _window(df):
    return (df["date"].min().to_pydatetime(), df["date"].max().to_pydatetime()) if len(df) else None


def _grade(rows, d, source):
    return ev.grade(rows, _window(d), source, data_ends=load()[0]["date"].max().to_pydatetime())


def _span(df, months, period):
    """(start, end) of what a tool shows: the dates asked for, or the last `months` of the data."""
    if period:
        return pd.Timestamp(period[0]), pd.Timestamp(period[1])
    return df["date"].max() - pd.DateOffset(months=months), df["date"].max()


def _between(df, span):
    return df[(df["date"] >= span[0]) & (df["date"] <= span[1])]


def _trend_span(df, months, period):
    """One month can't show a change, so a one-month trend starts a month earlier."""
    a, z = _span(df, months, period)
    if period and (a.year, a.month) == (z.year, z.month):
        a = (a - pd.DateOffset(months=1)).replace(day=1)
    return a, z


def _say_month_before(d, e, period):
    if period and len(d) and d["date"].min() < pd.Timestamp(period[0]):
        e.caveats.append(f"one month can't show a change, so {d['date'].min():%b %Y} is shown too")


def _offplan_share(d):
    if "reg_type" not in d or d.empty:
        return 0.0
    return (d["reg_type"].astype(str).str.lower().str.contains("off")).mean() * 100


# ── TOOL 1 ────────────────────────────────────────────────────────────────
def compare_communities(months=12, areas=None, period=None):
    """Compare the communities on volume, median price per sqft and momentum."""
    df, source = load()
    areas = areas or sorted(df["area"].unique())
    span = _span(df, months, period)
    recent = _between(df, span)
    # year on year means the same dates a year earlier, never an earlier part of this year
    year_ago = _between(df, [d - pd.DateOffset(years=1) for d in span])

    rows, shares, result = [], {}, {}
    for a in areas:
        d = recent[recent["area"] == a]
        prior = year_ago[year_ago["area"] == a]
        rows.append(len(d))
        shares[a.title()] = _offplan_share(d)
        med_now = d["ppsf"].median()
        med_prev = prior["ppsf"].median() if len(prior) else None
        result[a] = {
            "transactions": len(d),
            "median_ppsf": round(med_now, 1) if pd.notna(med_now) else None,
            "median_price_aed": int(d["price_aed"].median()) if len(d) else None,
            "offplan_share_pct": round(shares[a.title()], 1),
            "yoy_ppsf_pct": round((med_now / med_prev - 1) * 100, 1)
            if med_prev and pd.notna(med_now) else None,
            "prior_period_rows": len(prior),
        }

    e = _grade(rows, recent, source)
    e = ev.check_like_for_like(e, shares)
    for a, r in result.items():
        if r["prior_period_rows"] == 0:
            e.caveats.append(f"{a.title()}: no prior-period rows in this extract "
                             f"(starts {df['date'].min():%b %Y}) — year-on-year not computed")
        elif r["yoy_ppsf_pct"] is not None and r["prior_period_rows"] < ev.MIN_ROWS_ANSWER:
            e.caveats.append(f"{a.title()} year-on-year based on only "
                             f"{r['prior_period_rows']} prior-period rows — directional only")
    return result, e


def _partial_last_month(d, e, data_ends):
    """The extract stops mid-month: the last month's sales COUNT is partial and would read as
    a fall. Say so (found 10 Dec: Sep to the 25th looked like a 40% drop in volume)."""
    last = d["date"].max()
    if pd.isna(last) or data_ends.is_month_end or last.to_period("M") != data_ends.to_period("M"):
        return None
    e.caveats.append(f"{last:%b %Y} runs only to {last:%d %b}: its sales count is partial, "
                     "so don't read the last month's volume as a fall")
    return str(last.to_period("M"))


# ── TOOL 2 ────────────────────────────────────────────────────────────────
def price_trend(area=None, months=24, period=None):
    """Monthly median price per sqft, to show direction rather than a single number."""
    df, source = load()
    d = df if area is None else df[df["area"] == area.upper()]
    d = _between(d, _trend_span(d, months, period))
    g = d.groupby("ym").agg(txns=("price_aed", "size"), median_ppsf=("ppsf", "median"))
    volume = {str(k): int(v) for k, v in g["txns"].items()}   # volume keeps every month
    g = g[g["txns"] >= 5]                      # months with <5 deals are noise, dropped from price
    series = {str(k): round(v, 1) for k, v in g["median_ppsf"].items()}

    e = _grade([len(d)], d, source)
    dropped = len(set(d["ym"])) - len(g)
    if dropped:
        e.caveats.append(f"{dropped} month(s) dropped — fewer than 5 transactions, too thin to plot")
    partial = _partial_last_month(d, e, df["date"].max())
    _say_month_before(d, e, period)
    return {"area": area or "all", "monthly_median_ppsf": series, "monthly_sales": volume, "partial_month": partial,
            "first": list(series.values())[0] if series else None,
            "last": list(series.values())[-1] if series else None}, e


# ── TOOL 3 ────────────────────────────────────────────────────────────────
def segment_breakdown(area=None, by="property_type", months=12, sort="txns", period=None):
    """Where the money actually goes: split volume and price by segment.
    sort="ppsf" ranks by median price, but only segments with enough sales to rank."""
    df, source = load()
    d = df if area is None else df[df["area"] == area.upper()]
    d = _between(d, _span(d, months, period))
    if by not in d.columns:
        return {"error": f"cannot split by '{by}'"}, ev.Evidence(
            source=source, refusals=[f"no column '{by}' in this dataset"])

    g = d.groupby(by).agg(txns=("price_aed", "size"),
                          median_ppsf=("ppsf", "median"),
                          value_aed=("price_aed", "sum")).sort_values("txns", ascending=False)
    e = _grade([len(d)], d, source)
    thin = g[g["txns"] < ev.MIN_ROWS_ANSWER].index.tolist()
    if sort == "ppsf":
        # ranking by price on a handful of deals would crown whichever project had one big sale
        g = g[g["txns"] >= ev.MIN_ROWS_ANSWER].sort_values("median_ppsf", ascending=False)
        if thin:
            e.caveats.append(f"ranked by median price/sqft; {len(thin)} segment(s) with fewer than "
                             f"{ev.MIN_ROWS_ANSWER} sales left out of the ranking")
    elif thin:
        shown = ", ".join(map(str, thin[:5])) + (f" and {len(thin) - 5} more" if len(thin) > 5 else "")
        e.caveats.append(f"segments with thin samples, medians unreliable: {shown}")
    if by == "project_en":
        g = g.head(10)
    return {"area": area or "all", "by": by,
            "segments": {str(k): {"txns": int(v.txns),
                                  "median_ppsf": round(v.median_ppsf, 1) if pd.notna(v.median_ppsf) else None,
                                  "value_aed_m": round(v.value_aed / 1e6, 1)}
                         for k, v in g.iterrows()}}, e


# ── TOOL 4 ────────────────────────────────────────────────────────────────
def data_coverage():
    """What this dataset can and cannot speak to. Called before anything else."""
    df, source = load()
    e = _grade([len(df)], df, source)
    return {"rows": len(df),
            "areas": sorted(df["area"].unique().tolist()),
            "from": str(df["date"].min().date()),
            "to": str(df["date"].max().date()),
            "columns_available": sorted(df.columns.tolist()),
            "not_in_source": ["rental yields", "service charges", "handover dates",
                              "population", "mortgage rates", "forward supply"]}, e


# ── TOOL 5 ────────────────────────────────────────────────────────────────
def community_snapshot(area="DUBAI CREEK HARBOUR", period=None):
    """One community at a glance — the answer to "what's going on with X?"."""
    df, source = load()
    d = df[df["area"] == area.upper()]
    d = _between(d, period) if period else d
    monthly = d.groupby("ym").agg(txns=("price_aed", "size"), med=("ppsf", "median"))
    monthly = monthly[monthly["txns"] >= 5]
    first, last = (monthly.iloc[0], monthly.iloc[-1]) if len(monthly) else (None, None)
    rooms = d["rooms"].value_counts(normalize=True).head(3) if "rooms" in d else pd.Series(dtype=float)

    e = _grade([len(d)], d, source)
    if len(monthly) and len(monthly) < len(set(d["ym"])):
        e.caveats.append("months with fewer than 5 sales left out of the trend")
    return {"area": area,
            "transactions": len(d),
            "median_ppsf": round(d["ppsf"].median(), 1) if len(d) else None,
            "median_price_aed": int(d["price_aed"].median()) if len(d) else None,
            "offplan_share_pct": round(_offplan_share(d), 1),
            "trend": {"from_month": str(monthly.index[0]), "to_month": str(monthly.index[-1]),
                      "from_ppsf": round(first["med"], 1), "to_ppsf": round(last["med"], 1),
                      "change_pct": round((last["med"] / first["med"] - 1) * 100, 1)}
            if len(monthly) >= 2 else None,
            "top_bedrooms": {str(k): round(v * 100, 1) for k, v in rooms.items()},
            "busiest_month": str(monthly["txns"].idxmax()) if len(monthly) else None}, e


# ── TOOL 7 ────────────────────────────────────────────────────────────────
def compare_trends(months=24, period=None):
    """Each community's monthly price and volume, side by side — never pooled.
    A pooled line is mostly whichever community sells more, and can move on mix alone."""
    df, source = load()
    d = _between(df, _trend_span(df, months, period))
    out, sizes = {}, []
    for a in sorted(d["area"].unique()):
        g = d[d["area"] == a].groupby("ym").agg(txns=("price_aed", "size"), med=("ppsf", "median"))
        vol = {str(k): int(v) for k, v in g["txns"].items()}
        g = g[g["txns"] >= 5]
        series = {str(k): round(v, 1) for k, v in g["med"].items()}
        vals = list(series.values())
        out[a] = {"monthly_median_ppsf": series, "monthly_sales": vol,
                  "first": vals[0] if vals else None, "last": vals[-1] if vals else None,
                  "change_pct": round((vals[-1] / vals[0] - 1) * 100, 1) if len(vals) >= 2 else None}
        sizes.append(int(g["txns"].sum()))
    e = _grade(sizes, d, source)
    partial = _partial_last_month(d, e, df["date"].max())
    _say_month_before(d, e, period)
    ch = [v["change_pct"] for v in out.values() if v["change_pct"] is not None]
    if len(ch) == 2 and ch[0] * ch[1] < 0:
        e.caveats.append("the two communities moved in opposite directions — a combined "
                         "figure would hide this, which is why none is given")
    return {"communities": out, "partial_month": partial}, e


# ── TOOL 6 ────────────────────────────────────────────────────────────────
def notable_transactions(area=None, kind="recent", n=8, period=None):
    """Individual registered sales: the most recent, or the largest by price."""
    df, source = load()
    scope = df if area is None else df[df["area"] == area.upper()]
    scope = _between(scope, period) if period else scope
    d = scope.sort_values("price_aed" if kind == "largest" else "date", ascending=False).head(n)
    cols = [c for c in ("date", "area", "project_en", "property_type", "rooms", "reg_type",
                        "sqft", "price_aed", "ppsf") if c in d.columns]
    rows = []
    for _, r in d[cols].iterrows():
        rows.append({"date": str(r["date"].date()), "area": r["area"],
                     "project": r.get("project_en", ""), "type": r.get("property_type", ""),
                     "rooms": r.get("rooms", ""), "status": r.get("reg_type", ""),
                     "sqft": int(r["sqft"]) if pd.notna(r["sqft"]) else None,
                     "price_aed": int(r["price_aed"]), "ppsf": round(r["ppsf"], 0)})
    e = _grade([len(scope)], scope, source)
    e.caveats.append("individual sales, shown as registered — single deals are examples, "
                     "not the market; use the medians for that")
    return {"area": area or "all", "kind": kind, "transactions": rows}, e


TOOLS = {
    "compare_trends": compare_trends,
    "notable_transactions": notable_transactions,
    "community_snapshot": community_snapshot,
    "compare_communities": compare_communities,
    "price_trend": price_trend,
    "segment_breakdown": segment_breakdown,
    "data_coverage": data_coverage,
}
