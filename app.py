import dash
from dash import html, dcc
from dash.dependencies import Input, Output
import requests

# =====================
# IMPORT HALAMAN
# =====================
import BUY_SELL as h_buysell

app = dash.Dash(__name__, suppress_callback_exceptions=True)
app.title = "Dashboard Jason Jewelry"

# =====================
# KONSTANTA
# =====================
TROY_OZ_TO_GRAM    = 31.1035
COST_JUAL_PCT      = 8.85 / 100
COST_BELI_PCT      = 9.61 / 100
METALPRICE_API_KEY = "971b0fef6b4dffa5c843e42d218a2111"

KADAR_EMAS = [
    ("99", 99.9), ("916", 95.8), ("875", 87.5), ("833", 83.3), ("80", 80.0),
    ("755", 75.0), ("75", 70.8), ("70", 66.7), ("42", 37.5), ("37,5", 33.3),
]
KADAR_BELI = [
    ("99",  99.9), ("916",  95.8), ("875",  87.5), ("833",  83.3), ("80",  80.0),
    ("755",  75.0), ("75",  70.8), ("70",  66.7), ("42",   37.5), ("37,5",   33.3),
]
MULTIPLIER_JUAL = {
    "99": (1.0,  None), "916": (0.956,  None),
    "875": (0.915,  None), "833": (0.9,  None), "80": (0.87,  None),
    "755": (0.82,  None), "75": (0.77,  None), "70": (0.755, 0.77),
    "42":  (0.49,  0.50), "37,5":  (0.435, 0.45),
}
MULTIPLIER_BELI = {
    "99": (0.91,  0.98), "916": (0.85,  None), "875": (0.81,  None), "833": (None,  None),
    "80": (0.76,  None), "755": (0.73,  None), "75": (0.71,  None), "70": (0.66,  None),
    "60": (0.56,  None), "42":  (0.39,  0.39), "37,5":  (0.36,  0.36),
}

# =====================
# API
# =====================
def get_metal_prices():
    url = "https://api.metalpriceapi.com/v1/latest"
    params = {"api_key": METALPRICE_API_KEY, "base": "XAU", "currencies": "IDR,XAG,USD"}
    try:
        r = requests.get(url, params=params, timeout=10)
        r.raise_for_status()
        data = r.json()
        if not data.get("success"):
            return None
        rates = data["rates"]
        return {
            "gold":   rates["IDR"],
            "silver": rates["IDR"] / rates["XAG"],
            "usd":    rates["IDR"] / rates["USD"],
        }
    except Exception as e:
        print("METALPRICE ERROR:", e)
        return None

def get_btc_price():
    try:
        r = requests.get("https://api.coingecko.com/api/v3/simple/price",
                         params={"ids": "bitcoin", "vs_currencies": "idr"}, timeout=10)
        r.raise_for_status()
        return r.json()["bitcoin"]["idr"]
    except Exception as e:
        print("BTC ERROR:", e)
        return None

def get_prices():
    metals = get_metal_prices()
    btc    = get_btc_price()
    if not metals:
        return None
    return {"gold": metals["gold"], "silver": metals["silver"],
            "usd": metals["usd"], "btc": btc}

# =====================
# FORMAT & HITUNG
# =====================
def fmt_rp(value):
    return f"Rp {value:,.0f}"

def fmt_or_dash(value):
    return fmt_rp(value) if value is not None else "—"

def hitung_jual(gold_gram, multiplier):
    if multiplier is None:
        return None
    return gold_gram * (1 - COST_JUAL_PCT) * multiplier

def hitung_beli(gold_gram, multiplier):
    if multiplier is None:
        return None
    return gold_gram * (1 - COST_BELI_PCT) * multiplier

def margin_color(pct, all_pcts):
    if pct is None:
        return "#1f2937", "#6b7280"
    pos_vals = [v for v in all_pcts if v is not None and v > 0]
    neg_vals = [v for v in all_pcts if v is not None and v < 0]
    if pct > 0:
        max_p = max(pos_vals) if pos_vals else 1
        min_p = min(pos_vals) if pos_vals else 0
        span  = max_p - min_p if max_p != min_p else 1
        t     = (pct - min_p) / span
        r = int(20  + t * (74  - 20))
        g = int(83  + t * (222 - 83))
        b = int(45  + t * (128 - 45))
        return f"rgb({r},{g},{b})", "#ffffff" if t > 0.4 else "#86efac"
    elif pct < 0:
        min_p = min(neg_vals) if neg_vals else -1
        max_p = max(neg_vals) if neg_vals else 0
        span  = abs(min_p - max_p) if min_p != max_p else 1
        t     = abs(pct - max_p) / span
        r = int(69  + t * (248 - 69))
        g = int(10  + t * (113 - 10))
        b = int(10  + t * (113 - 10))
        return f"rgb({r},{g},{b})", "#ffffff" if t > 0.4 else "#fca5a5"
    return "#374151", "#9ca3af"

# =====================
# SHARED STYLES
# =====================
TH_STYLE = {
    "padding": "13px 16px", "fontSize": "12px", "fontWeight": "600",
    "color": "#94a3b8", "letterSpacing": "0.05em",
    "borderBottom": "1px solid #1e2d42", "textTransform": "uppercase",
    "whiteSpace": "nowrap",
}
TD_STYLE = {
    "padding": "11px 16px", "fontSize": "14px",
    "borderBottom": "1px solid #111c2e",
}
BADGE_STYLE = {
    "background": "#1e3a5f", "color": "#7dd3fc",
    "padding": "3px 10px", "borderRadius": "20px",
    "fontSize": "13px", "fontWeight": "600", "display": "inline-block",
}
SECTION_TITLE_STYLE = {
    "color": "white", "fontSize": "20px", "fontWeight": "600",
    "marginBottom": "16px", "paddingLeft": "4px",
}
TABLE_WRAP_STYLE = {
    "background": "#0b1220", "borderRadius": "20px",
    "overflow": "hidden", "boxShadow": "0 12px 35px rgba(0,0,0,.4)",
}
TABLE_STYLE = {
    "width": "100%", "borderCollapse": "collapse",
    "color": "white", "fontFamily": "Segoe UI, sans-serif",
}
THEAD_STYLE     = {"background": "#0d1a2d"}
MARGIN_WRAP     = {
    "background": "#060d18", "borderRadius": "20px",
    "overflow": "hidden", "boxShadow": "0 12px 35px rgba(0,0,0,.5)",
    "border": "1px solid #1e2d42",
}
MARGIN_TH_STYLE = TH_STYLE | {"color": "#a78bfa", "textAlign": "center"}
FORMULA_STYLE   = {"fontSize": "12px", "color": "#ffffff",
                   "marginBottom": "12px", "paddingLeft": "4px"}

# =====================
# NAVIGASI
# =====================
NAV_STYLE_BASE = {
    "padding": "10px 28px", "borderRadius": "12px", "fontSize": "15px",
    "fontWeight": "600", "cursor": "pointer", "border": "none",
    "transition": "all 0.2s", "textDecoration": "none", "display": "inline-block",
}
NAV_ACTIVE   = {**NAV_STYLE_BASE, "background": "linear-gradient(90deg, #5eead4, #0891b2)",
                "color": "white", "boxShadow": "0 4px 14px rgba(94,234,212,.4)"}
NAV_INACTIVE = {**NAV_STYLE_BASE, "background": "#0b1220", "color": "#94a3b8",
                "boxShadow": "0 2px 8px rgba(0,0,0,.3)"}

def navbar(active_page):
    return html.Div(
        style={"display": "flex", "gap": "12px", "padding": "12px 20px",
               "background": "#060d18", "borderBottom": "1px solid #1e2d42",
               "position": "sticky", "top": "0", "zIndex": "999"},
        children=[
            dcc.Link("📊 Dashboard Harga", href="/",
                     style=NAV_ACTIVE if active_page == "harga" else NAV_INACTIVE),
            dcc.Link("🪙🛍️ Transaksi Beli & Jual", href="/transaksi",
                     style=NAV_ACTIVE if active_page == "transaksi" else NAV_INACTIVE),
        ]
    )

# =====================
# COMPONENTS HALAMAN HARGA
# =====================
def price_card(title, value_id, icon_file, icon_size="55%"):
    return html.Div(
        style={"background": "#0b1220", "borderRadius": "28px", "padding": "22px 16px",
               "color": "white", "display": "flex", "justifyContent": "space-between",
               "alignItems": "center", "boxShadow": "0 12px 35px rgba(0,0,0,.4)"},
        children=[
            html.Div(children=[
                html.Div(title, style={"fontSize": "25px", "fontWeight": "600", "marginBottom": "6px"}),
                html.Div(id=value_id, style={"fontSize": "22px", "fontWeight": "700"}),
            ]),
            html.Div(
                style={"width": "64px", "height": "64px", "borderRadius": "50%",
                       "background": "#f59e0b", "display": "flex",
                       "alignItems": "center", "justifyContent": "center"},
                children=[html.Img(src=f"/assets/{icon_file}",
                                   style={"width": icon_size, "height": icon_size, "objectFit": "contain"})]
            ),
        ]
    )

def gram_card(title, value_id):
    return html.Div(
        style={"background": "#0b1220", "borderRadius": "40px", "padding": "10px 26px",
               "color": "white", "boxShadow": "0 10px 30px rgba(0,0,0,.35)"},
        children=[
            html.Div(title, style={"fontSize": "20px", "fontWeight": "600", "marginBottom": "10px"}),
            html.Div(id=value_id, style={"fontSize": "18px", "fontWeight": "700"}),
        ]
    )

def gold_karat_table():
    header = html.Thead(html.Tr([
        html.Th("Kadar",           style=TH_STYLE | {"width": "10%"}),
        html.Th("Kemurnian",       style=TH_STYLE | {"width": "14%", "textAlign": "center"}),
        html.Th("Harga / Troy Oz", style=TH_STYLE | {"width": "38%", "textAlign": "right"}),
        html.Th("Harga / Gram",    style=TH_STYLE | {"width": "38%", "textAlign": "right"}),
    ]), style=THEAD_STYLE)
    return html.Div(children=[
        html.Div("Table GOLD/PURITY", style=SECTION_TITLE_STYLE),
        html.Div(style=TABLE_WRAP_STYLE, children=[
            html.Table([header, html.Tbody(id="gold-karat-table-body")], style=TABLE_STYLE)
        ])
    ])

def gold_group_harga_table():
    TH_GROUP   = TH_STYLE | {"textAlign": "left"}
    TH_GROUP_R = TH_STYLE | {"textAlign": "right"}
    header = html.Thead(html.Tr([
        html.Th("Nama Kadar",   style=TH_GROUP   | {"width": "60%"}),
        html.Th("Harga / Gram", style=TH_GROUP_R | {"width": "40%", "color": "#fbbf24"}),
    ]), style=THEAD_STYLE)
    return html.Div(children=[
        html.Div(
            style={"display": "flex", "alignItems": "baseline", "gap": "10px", "marginBottom": "16px"},
            children=[
                html.Div("Harga Toko", style=SECTION_TITLE_STYLE | {"marginBottom": "0"}),
                html.Span(id="group-harga-last-update",
                          style={"fontSize": "11px", "color": "#64748b", "fontWeight": "500"}),
            ]
        ),
        html.Div(
            style=TABLE_WRAP_STYLE | {"maxHeight": "420px", "overflowY": "auto"},
            children=[html.Table([header, html.Tbody(id="gold-group-harga-table-body")], style=TABLE_STYLE)]
        )
    ])

def gold_buy_table():
    header = html.Thead(html.Tr([
        html.Th("Kadar",          style=TH_STYLE | {"width": "15%"}),
        html.Th("Reguler",        style=TH_STYLE | {"width": "42%", "textAlign": "right", "color": "#34d399"}),
        html.Th("Putih / Ultima", style=TH_STYLE | {"width": "42%", "textAlign": "right", "color": "#a78bfa"}),
    ]), style=THEAD_STYLE)
    return html.Div(children=[
        html.Div([
            html.Span("Table Price BUYING", style=SECTION_TITLE_STYLE),
            html.Span(id="buying-base-price", style={"color": "#34d399", "fontSize": "16px", "fontWeight": "700", "marginLeft": "12px"})
        ], style={"display": "flex", "alignItems": "baseline"}),
        html.Div(f"Formula: (Harga Gram - {COST_BELI_PCT*100:.2f}%) x Multiplier", style=FORMULA_STYLE),
        html.Div(style=TABLE_WRAP_STYLE, children=[
            html.Table([header, html.Tbody(id="gold-buy-table-body")], style=TABLE_STYLE)
        ])
    ])

def gold_sell_table():
    header = html.Thead(html.Tr([
        html.Th("Kadar",   style=TH_STYLE | {"width": "15%"}),
        html.Th("Reguler", style=TH_STYLE | {"width": "42%", "textAlign": "right", "color": "#fbbf24"}),
        html.Th("Putih",   style=TH_STYLE | {"width": "42%", "textAlign": "right", "color": "#38bdf8"}),
    ]), style=THEAD_STYLE)
    return html.Div(children=[
        html.Div([
            html.Span("Table Price SELLING", style=SECTION_TITLE_STYLE),
            html.Span(id="selling-base-price", style={"color": "#fbbf24", "fontSize": "16px", "fontWeight": "700", "marginLeft": "12px"})
        ], style={"display": "flex", "alignItems": "baseline"}),
        html.Div(f"Formula: (Harga Gram - {COST_JUAL_PCT*100:.2f}%) x Multiplier", style=FORMULA_STYLE),
        html.Div(style=TABLE_WRAP_STYLE, children=[
            html.Table([header, html.Tbody(id="gold-sell-table-body")], style=TABLE_STYLE)
        ])
    ])

def margin_table():
    header = html.Thead(html.Tr([
        html.Th("PROFIT", style=MARGIN_TH_STYLE | {"width": "40%", "borderRight": "1px solid #1e2d42", "color": "#fbbf24"}),
        html.Th("Kadar",  style=MARGIN_TH_STYLE | {"width": "20%", "borderRight": "1px solid #1e2d42", "color": "#fbbf24"}),
        html.Th("PROFIT", style=MARGIN_TH_STYLE | {"width": "40%", "color": "#fbbf24"}),
    ]), style={"background": "#0a0f1e"})
    return html.Div(children=[
        html.Div("MARGIN", style=SECTION_TITLE_STYLE | {"color": "#ffffff", "textAlign": "center"}),
        html.Div("Jual Reguler - Beli Reguler", style=FORMULA_STYLE | {"color": "#ffffff", "textAlign": "center"}),
        html.Div(style=MARGIN_WRAP, children=[
            html.Table([header, html.Tbody(id="margin-table-body")], style=TABLE_STYLE)
        ])
    ])

def halaman_harga():
    from fetch_transaksi_emas import fetch_group_harga
    return html.Div(
        style={"minHeight": "100vh", "padding": "30px",
               "background": "linear-gradient(135deg, #5eead4, #0f172a)",
               "fontFamily": "Segoe UI, sans-serif"},
        children=[
            html.Div(style={"display": "flex", "alignItems": "center",
                            "background": "linear-gradient(90deg, #5eead4, #155e75)",
                            "padding": "20px 30px", "borderRadius": "20px", "marginBottom": "40px"},
                     children=[
                         html.Div(style={"width": "72px", "height": "72px", "borderRadius": "50%",
                                         "background": "white", "display": "flex", "alignItems": "center",
                                         "justifyContent": "center", "marginRight": "20px"},
                                  children=[html.Img(src="/assets/Logo.jpg", style={"width": "100%"})]),
                         html.H1("DASHBOARD JASON JEWELRY", style={"color": "white", "margin": 0}),
                     ]),
            html.Div(style={"display": "flex", "gap": "22px", "flexWrap": "wrap"},
                     children=[
                         html.Div(style={"width": "23%", "minWidth": "260px", "display": "flex", "flexDirection": "column", "gap": "14px"},
                                  children=[price_card("GOLD / XAU", "gold-price", "gold.png", "250%"), gram_card("GOLD / GRAM", "gold-gram")]),
                         html.Div(style={"width": "23%", "minWidth": "260px", "display": "flex", "flexDirection": "column", "gap": "14px"},
                                  children=[price_card("SILVER", "silver-price", "Silver.png", "250%"), gram_card("SILVER / GRAM", "silver-gram")]),
                         html.Div(style={"width": "23%", "minWidth": "260px", "display": "flex", "flexDirection": "column", "gap": "14px"},
                                  children=[price_card("XUSD", "usd-price", "XUSD.png", "250%")]),
                         html.Div(style={"width": "23%", "minWidth": "260px", "display": "flex", "flexDirection": "column", "gap": "14px"},
                                  children=[price_card("BITCOIN", "btc-price", "Bitcoin.png", "250%")]),
                     ]),
            html.Div(
                style={"display": "flex", "gap": "24px", "flexWrap": "wrap",
                       "marginTop": "36px", "alignItems": "flex-start"},
                children=[
                    html.Div(style={"flex": "1", "minWidth": "340px"}, children=[gold_karat_table()]),
                    html.Div(style={"flex": "1", "minWidth": "300px"}, children=[gold_group_harga_table()]),
                    html.Div(
                        style={"flex": "1.6", "minWidth": "420px"},
                        children=[
                            html.Div("Grafik XAUUSD", style=SECTION_TITLE_STYLE),
                            html.Div(
                                style={"background": "#0b1220", "borderRadius": "20px",
                                       "overflow": "hidden", "boxShadow": "0 12px 35px rgba(0,0,0,.4)",
                                       "height": "420px"},
                                children=[html.Iframe(
                                    src=("https://s.tradingview.com/widgetembed/"
                                         "?frameElementId=tradingview_xauusd&symbol=OANDA%3AXAUUSD&interval=60"
                                         "&hidesidetoolbar=1&hidetoptoolbar=0&symboledit=0&saveimage=0&toolbarbg=0b1220"
                                         "&studies=%5B%5D&theme=dark&style=1&timezone=Asia%2FJakarta&locale=id&utm_source=localhost"),
                                    style={"width": "100%", "height": "420px", "border": "none", "display": "block"},
                                    id="tradingview-xauusd"
                                )]
                            ),
                        ]
                    ),
                ]
            ),
            html.Div(
                style={"display": "flex", "gap": "16px", "flexWrap": "wrap",
                       "marginTop": "36px", "alignItems": "flex-start"},
                children=[
                    html.Div(style={"flex": "1", "minWidth": "380px"}, children=[gold_buy_table()]),
                    html.Div(style={"flex": "0.55", "minWidth": "200px"}, children=[margin_table()]),
                    html.Div(style={"flex": "1", "minWidth": "380px"}, children=[gold_sell_table()]),
                ]
            ),
            dcc.Interval(id="interval", interval=5 * 60 * 1000, n_intervals=0),
        ]
    )

# =====================
# MAIN LAYOUT
# =====================
app.layout = html.Div([
    dcc.Location(id="url", refresh=False),
    dcc.Store(id="store-group-harga", data={}),
    dcc.Store(id="store-gold-gram",   data=0),
    html.Div(id="page-content"),
])

@app.callback(Output("page-content", "children"), Input("url", "pathname"))
def display_page(pathname):
    if pathname == "/transaksi":
        return html.Div([navbar("transaksi"), h_buysell.get_layout(get_prices, TROY_OZ_TO_GRAM)])
    return html.Div([navbar("harga"), halaman_harga()])

# =====================
# CALLBACK HALAMAN HARGA
# =====================
@app.callback(
    Output("gold-price",                  "children"),
    Output("silver-price",                "children"),
    Output("usd-price",                   "children"),
    Output("btc-price",                   "children"),
    Output("gold-gram",                   "children"),
    Output("silver-gram",                 "children"),
    Output("gold-karat-table-body",       "children"),
    Output("gold-buy-table-body",         "children"),
    Output("margin-table-body",           "children"),
    Output("gold-sell-table-body",        "children"),
    Output("buying-base-price",           "children"),
    Output("selling-base-price",          "children"),
    Output("gold-group-harga-table-body", "children"),
    Output("group-harga-last-update",     "children"),
    Output("store-group-harga",           "data"),
    Output("store-gold-gram",             "data"),
    Input("interval",                     "n_intervals"),
)
def update_prices(n):
    from datetime import datetime
    from fetch_transaksi_emas import fetch_group_harga

    data       = get_prices()
    group_data = fetch_group_harga()

    group_harga_dict = {
        item["nama_group"]: item["harga"]
        for item in (group_data or [])
        if item.get("nama_group") and item.get("harga")
    }

    if not group_data:
        group_rows = [html.Tr([
            html.Td("Gagal memuat data harga toko.",
                    style={**TD_STYLE, "color": "#94a3b8", "textAlign": "center"}, colSpan=2)
        ])]
    else:
        group_rows = []
        for i, item in enumerate(group_data):
            row_bg      = "#0b1220" if i % 2 == 0 else "#0d1525"
            harga       = item.get("harga", 0)
            nama        = item.get("nama_group", "")
            is_berlian  = item.get("is_berlian", False)
            nama_color  = "#e879f9" if is_berlian else "#e2e8f0"
            harga_color = "#e879f9" if is_berlian else "#fbbf24"
            group_rows.append(html.Tr(
                style={"background": row_bg},
                children=[
                    html.Td(
                        html.Div([
                            html.Span(nama, style={"color": nama_color, "fontSize": "13px"}),
                            html.Span(" 💎", style={"fontSize": "11px"}) if is_berlian else None,
                        ], style={"display": "flex", "alignItems": "center", "gap": "4px"}),
                        style=TD_STYLE | {"paddingLeft": "16px"}
                    ),
                    html.Td(fmt_rp(harga),
                            style=TD_STYLE | {"textAlign": "right", "fontWeight": "700",
                                              "color": harga_color, "paddingRight": "16px", "fontSize": "13px"}),
                ]
            ))

    last_update_str = datetime.now().strftime("Update: %H:%M:%S")
    gold_gram_val   = 0

    if not data:
        def na_row(k, p, cols=3):
            cells = [html.Td(html.Span(k, style=BADGE_STYLE), style=TD_STYLE),
                    ] + [html.Td("N/A", style=TD_STYLE | {"textAlign": "right"}) for _ in range(cols - 1)]
            return html.Tr(cells)
        na_margin = [html.Tr([
            html.Td("N/A", style=TD_STYLE | {"textAlign": "center"}),
            html.Td(html.Span(k, style=BADGE_STYLE), style=TD_STYLE | {"textAlign": "center"}),
            html.Td("N/A", style=TD_STYLE | {"textAlign": "center"}),
        ]) for k, _ in KADAR_EMAS]
        return (
            ["N/A"] * 6
            + [[na_row(k, p, 4) for k, p in KADAR_EMAS],
               [na_row(k, p, 3) for k, p in KADAR_BELI],
               na_margin,
               [na_row(k, p, 3) for k, p in KADAR_EMAS],
               "Base N/A", "Base N/A"]
            + [group_rows, last_update_str, group_harga_dict, gold_gram_val]
        )

    gold_xau      = data["gold"]
    gold_gram     = gold_xau / TROY_OZ_TO_GRAM
    gold_gram_val = gold_gram
    silver_gram   = data["silver"] / TROY_OZ_TO_GRAM
    base_jual     = gold_gram * (1 - COST_JUAL_PCT)
    base_beli     = gold_gram * (1 - COST_BELI_PCT)

    all_margin_pcts = []
    for kadar, _ in KADAR_EMAS:
        mj = MULTIPLIER_JUAL.get(kadar, (None, None))
        mb = MULTIPLIER_BELI.get(kadar, (None, None))
        j  = hitung_jual(gold_gram, mj[0])
        b  = hitung_beli(gold_gram, mb[0])
        all_margin_pcts.append(((j - b) / gold_gram) * 100 if j and b else None)

    karat_rows = []
    for i, (kadar, pct) in enumerate(KADAR_EMAS):
        row_bg = "#0b1220" if i % 2 == 0 else "#0d1525"
        karat_rows.append(html.Tr(style={"background": row_bg}, children=[
            html.Td(html.Span(kadar, style=BADGE_STYLE), style=TD_STYLE),
            html.Td(f"{pct:.1f}%", style=TD_STYLE | {"textAlign": "center", "color": "#94a3b8"}),
            html.Td(fmt_rp(gold_xau  * (pct / 100)), style=TD_STYLE | {"textAlign": "right", "fontWeight": "600", "color": "#fbbf24"}),
            html.Td(fmt_rp(gold_gram * (pct / 100)), style=TD_STYLE | {"textAlign": "right", "fontWeight": "600", "color": "#34d399"}),
        ]))

    buy_rows = []
    for i, (kadar, pct) in enumerate(KADAR_BELI):
        row_bg = "#0b1220" if i % 2 == 0 else "#0d1525"
        mul_b  = MULTIPLIER_BELI.get(kadar, (None, None))
        b_reg  = hitung_beli(gold_gram, mul_b[0])
        b_ult  = hitung_beli(gold_gram, mul_b[1])
        badge  = BADGE_STYLE | ({"background": "#1a3a2a", "color": "#34d399"} if kadar == "99K"
                  else {"background": "#2d1f5e", "color": "#c4b5fd"} if kadar == "24K" else {})
        buy_rows.append(html.Tr(style={"background": row_bg}, children=[
            html.Td(html.Span(kadar, style=badge), style=TD_STYLE),
            html.Td(fmt_or_dash(b_reg), style=TD_STYLE | {"textAlign": "right", "fontWeight": "600", "color": "#34d399" if b_reg else "#374151"}),
            html.Td(fmt_or_dash(b_ult), style=TD_STYLE | {"textAlign": "right", "fontWeight": "600", "color": "#a78bfa" if b_ult else "#374151"}),
        ]))

    margin_rows = []
    for i, (kadar, _) in enumerate(KADAR_EMAS):
        row_bg   = "#080e1a" if i % 2 == 0 else "#0a1020"
        mj       = MULTIPLIER_JUAL.get(kadar, (None, None))
        mb       = MULTIPLIER_BELI.get(kadar, (None, None))
        jual_reg = hitung_jual(gold_gram, mj[0])
        beli_reg = hitung_beli(gold_gram, mb[0])
        if jual_reg is not None and beli_reg is not None:
            nominal    = jual_reg - beli_reg
            margin_pct = (nominal / gold_gram) * 100
            bg, tc     = margin_color(margin_pct, all_margin_pcts)
            sign       = "+" if nominal >= 0 else ""
            td_s       = {"padding": "11px 10px", "fontSize": "13px", "borderBottom": "1px solid #111c2e",
                          "textAlign": "center", "fontWeight": "700", "background": bg, "color": tc}
            margin_rows.append(html.Tr(style={"background": row_bg}, children=[
                html.Td(f"{sign}{fmt_rp(nominal)}", style=td_s | {"borderRight": "1px solid #1e2d42", "fontSize": "12px"}),
                html.Td(html.Span(kadar, style=BADGE_STYLE), style=td_s | {"borderRight": "1px solid #1e2d42", "background": row_bg}),
                html.Td(f"{sign}{margin_pct:.1f}%", style=td_s),
            ]))
        else:
            td_na = {"padding": "11px 10px", "fontSize": "13px", "borderBottom": "1px solid #111c2e",
                     "textAlign": "center", "color": "#374151", "background": row_bg}
            margin_rows.append(html.Tr(style={"background": row_bg}, children=[
                html.Td("—", style=td_na | {"borderRight": "1px solid #1e2d42"}),
                html.Td(html.Span(kadar, style=BADGE_STYLE | {"background": "#1a2235"}), style=td_na | {"borderRight": "1px solid #1e2d42"}),
                html.Td("—", style=td_na),
            ]))

    sell_rows = []
    for i, (kadar, pct) in enumerate(KADAR_EMAS):
        row_bg = "#0b1220" if i % 2 == 0 else "#0d1525"
        mj     = MULTIPLIER_JUAL.get(kadar, (None, None))
        j_reg  = hitung_jual(gold_gram, mj[0])
        j_put  = hitung_jual(gold_gram, mj[1])
        sell_rows.append(html.Tr(style={"background": row_bg}, children=[
            html.Td(html.Span(kadar, style=BADGE_STYLE), style=TD_STYLE),
            html.Td(fmt_or_dash(j_reg), style=TD_STYLE | {"textAlign": "right", "fontWeight": "600", "color": "#fbbf24" if j_reg else "#374151"}),
            html.Td(fmt_or_dash(j_put), style=TD_STYLE | {"textAlign": "right", "fontWeight": "600", "color": "#38bdf8" if j_put else "#374151"}),
        ]))

    return (
        fmt_rp(gold_xau), fmt_rp(data["silver"]), fmt_rp(data["usd"]),
        fmt_rp(data["btc"]) if data["btc"] else "N/A",
        fmt_rp(gold_gram), fmt_rp(silver_gram),
        karat_rows, buy_rows, margin_rows, sell_rows,
        f"Base {fmt_rp(base_beli)}", f"Base {fmt_rp(base_jual)}",
        group_rows, last_update_str,
        group_harga_dict, gold_gram_val,
    )

# =====================
# REGISTER CALLBACKS
# =====================
h_buysell.register_callbacks(app, get_prices, TROY_OZ_TO_GRAM)

if __name__ == "__main__":
    app.run(host='0.0.0.0',debug=True)