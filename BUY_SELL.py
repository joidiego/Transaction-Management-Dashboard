from dash import html, dcc
from dash.dependencies import Input, Output
from datetime import date

from fetch_transaksi_emas import fetch_transaksi, fetch_penjualan, fetch_group_harga


# =====================
# MAPPING KODE SALES → NAMA
# =====================
NAMA_SALES = {
    "01":  "AGNIA",  "02":  "ANI",   "04": "VERA",   "07":  "RISA",
    "08":  "YANA",   "09":  "RANI",  "10": "ABDUL",  "14": "NURUL",
    "15": "AGIT",   "16": "TAUFIQ", "17": "SELA",   "19": "ROBI",
    "22": "ANDRI",  "23": "SIGIT",  "24": "RARA",   "25": "IRLAN",
    "27": "ELMI",   "28": "PIPIT",  "29": "PUTRI",  "31": "DINDA",
    "35": "KAMAL",  "36": "AHMAD",  "39": "RISMA",  "44": "WITRI",
    "45": "ELSA",   "46": "LIFAH",  "49": "LIA",    "51": "NOVAL",
    "53": "SUCI",   "56": "RUDI",   "58": "HARIS",  "60": "ADIT",
    "62": "FARHAN", "63": "SALWA",  "64": "EKA",    "65": "DONI",
    "66": "SANDY",  "67": "AFONG",  "68": "TEJA",
}

def resolve_sales(kode):
    return NAMA_SALES.get(str(kode).strip(), str(kode))


# =====================
# MAPPING KARAT → KADAR ANGKA
# =====================
KARAT_TO_KADAR_BELI = {
    "8":  "37,5", "9":  "42",  "11": "50",  "14": "60",
    "16": "70",   "17": "75",  "18": "755", "19": "80",
    "20": "833",  "21": "875", "23": "916", "24": "99",
}

# Untuk tabel PENJUALAN
KARAT_TO_KADAR_JUAL = {
    "8K":  "37,5", "9K":  "42",  "11K": "50",  "14K": "60",
    "16K": "70",   "17K": "75",  "18K": "755", "19K": "80",
    "20K": "833",  "21K": "875", "23K": "916", "24K": "99",
}

def resolve_kadar(kadar, mode="beli"):
    mapping = KARAT_TO_KADAR_BELI if mode == "beli" else KARAT_TO_KADAR_JUAL
    k = str(kadar).strip()
    return mapping.get(k, k)


# =====================
# KONSTANTA PEMBELIAN
# =====================
COST_BELI_PCT   = 9.61 / 100

KADAR_TO_GROUP = {
    "37.5":  "MAS 375",    "42.0":  "MAS 42",      "50.0":  "KADAR 50",
    "58.5":  "MAS 585",    "70.0":  "MAS 70",       "75.0":  "MAS 75",
    "75.5":  "KADAR 755",  "80.0":  "LNT80",        "83.3":  "KADAR 833",
    "85.0":  "CINCIN 850", "87.5":  "MAS875",       "91.6":  "MAS 916",
    "91.7":  "MAS917",     "99.0":  "MAS99",        "99.9":  "999",
    "99.99": "ANTAM9999",
}
KADAR_ALIAS_TO_GROUP = {
    "MAS 375":      "MAS 375",   "MAS MUDA 375": "MAS 375",  "MAS 42":    "MAS 42",
    "KADAR 50":     "KADAR 50",  "MAS 585":      "MAS 585",  "MAS 70":    "MAS 70",
    "MAS 75":       "MAS 75",    "KADAR 755":    "KADAR 755","LNT80":     "LNT80",
    "KADAR 833":    "KADAR 833", "CINCIN 850":   "CINCIN 850","MAS875":   "MAS875",
    "MAS 916":      "MAS 916",   "MAS917":       "MAS917",   "MAS99":     "MAS99",
    "99 MESIN":     "MAS99",     "999":          "999",       "ANTAM9999": "ANTAM9999",
    "KADAR 9999":   "ANTAM9999", "KENCANA9999":  "ANTAM9999","ULTIMA":    "ANTAM9999",
    "37,5": "MAS 375", "42": "MAS 42",  "50": "KADAR 50", "60":  "MAS 585",
    "70":   "MAS 70",  "75": "MAS 75",  "755":"KADAR 755", "80":  "LNT80",
    "833":  "KADAR 833","875":"MAS875", "916":"MAS 916",   "99":  "MAS99",
}
POTONGAN_NOMINAL = {
    37.5: 10000, 42.0: 10000, 50.0: 10000, 60.0: 40000,
    70.0: 40000, 75.0: 40000, 75.5: 30000, 80.0: 30000,
    83.3: 30000, 87.5: 30000, 91.6: 30000, 99.0: 30000,
}
POTONGAN_PERSEN = {
    37.5: 0.10, 42.0: 0.10, 50.0: 0.10, 60.0: 0.10,
    70.0: 0.10, 75.0: 0.10, 75.5: 0.10, 80.0: 0.08,
    83.3: 0.10, 87.5: 0.05, 91.6: 0.09, 99.0: 0.10,
}
KADAR_FLOAT_TO_MULTIPLIER_KEY = {
    99.0: "99", 99.9: "99", 99.99:"99",  91.6: "916",
    91.7: "916",87.5: "875",83.3: "833", 80.0: "80",
    75.5: "755",75.0: "75", 70.0: "70",  60.0: "60",
    42.0: "42", 37.5: "37,5",
}
MULTIPLIER_BELI = {
    "99":  (0.91, 0.98), "916": (0.85, None), "875": (0.81, None),
    "833": (None, None), "80":  (0.76, None), "755": (0.73, None),
    "75":  (0.71, None), "70":  (0.66, None), "60":  (0.56, None),
    "42":  (0.39, 0.39), "37,5":(0.36, 0.36),
}


# =====================
# KONSTANTA PENJUALAN
# =====================
COST_JUAL_PCT = 8.85 / 100

MULTIPLIER_JUAL = {
    "99":   (1.0,   None), "916":  (0.956, None),
    "875":  (0.915, None), "833":  (0.9,   None), "80":  (0.87,  None),
    "755":  (0.82,  None), "75":   (0.77,  None), "70":  (0.755, 0.77),
    "42":   (0.49,  0.50), "37,5": (0.435, 0.45),
}
KADAR_TO_MUL_KEY = {
    "99": "99", "916": "916", "875": "875", "833": "833",
    "80": "80", "755": "755", "75":  "75",  "70":  "70",
    "60": "70", "42":  "42",  "37,5":"37,5",
}


# =====================
# HELPER FORMAT
# =====================
def fmt_rp(value):
    return f"Rp {value:,.0f}"

def parse_kadar_float(kadar_str):
    KODE_TO_FLOAT = {
        "37,5": 37.5, "42": 42.0, "50": 50.0, "60": 60.0,
        "70":   70.0, "75": 75.0, "755":75.5,  "80": 80.0,
        "833":  83.3, "875":87.5, "916":91.6,  "99": 99.0,
    }
    k = str(kadar_str).strip()
    if k in KODE_TO_FLOAT:
        return KODE_TO_FLOAT[k]
    try:
        return float(k.replace(",", "."))
    except Exception:
        return None

def cari_key_terdekat(nilai_float, mapping_dict, toleransi=0.15):
    for k in mapping_dict:
        if abs(k - nilai_float) <= toleransi:
            return k
    return None

def hitung_beli(gold_gram, multiplier):
    if multiplier is None:
        return None
    return gold_gram * (1 - COST_BELI_PCT) * multiplier

def hitung_harga_real_beli(kondisi, harga_nota, kadar_str, berat, group_harga_dict, gold_gram):
    kadar_float = parse_kadar_float(kadar_str)
    if kadar_float is None:
        return None, f"Kadar tidak valid: '{kadar_str}'"
    berat = float(berat) if berat else 0.0
    if berat <= 0:
        return None, "Berat tidak valid"

    kondisi_upper = str(kondisi).strip().upper()
    punya_surat   = (
        harga_nota is not None
        and str(harga_nota).strip() not in ("", "0", "0.0")
        and float(str(harga_nota).replace(",", ".") or 0) > 0
    )
    if kondisi_upper == "MULUS JJ3":
        punya_surat = True

    if kondisi_upper == "RUSAK":
        if gold_gram <= 0:
            return None, "Harga emas belum tersedia"
        nearest = cari_key_terdekat(kadar_float, {k: k for k in KADAR_FLOAT_TO_MULTIPLIER_KEY}, toleransi=0.2)
        if nearest is None:
            return None, f"Kadar {kadar_float} tidak ada di Price Buying"
        mul_key      = KADAR_FLOAT_TO_MULTIPLIER_KEY.get(nearest)
        mul_val      = MULTIPLIER_BELI.get(mul_key, (None, None))
        harga_buying = hitung_beli(gold_gram, mul_val[0])
        if harga_buying is None:
            return None, f"Multiplier RUSAK untuk kadar {kadar_float} tidak tersedia"
        return harga_buying * berat, f"RUSAK | Buying {fmt_rp(harga_buying)}/gr x {berat:.2f}gr"

    kadar_key  = str(round(kadar_float, 2))
    nama_group = KADAR_TO_GROUP.get(kadar_key)
    if nama_group is None:
        nama_group = KADAR_ALIAS_TO_GROUP.get(str(kadar_str).strip().upper())
    if nama_group is None:
        nama_group = KADAR_ALIAS_TO_GROUP.get(kadar_key)

    harga_per_gram = group_harga_dict.get(nama_group) if nama_group else None
    if harga_per_gram is None or harga_per_gram <= 0:
        return None, f"Kadar {kadar_float} -> group '{nama_group}' tidak ditemukan di Harga Toko"

    if punya_surat:
        key_nominal = cari_key_terdekat(kadar_float, POTONGAN_NOMINAL)
        if key_nominal is None:
            return None, f"Potongan nominal tidak tersedia untuk kadar {kadar_float}"
        potongan = POTONGAN_NOMINAL[key_nominal]
        return (harga_per_gram - potongan) * berat, f"{kondisi_upper}+SURAT | ({fmt_rp(harga_per_gram)} - {fmt_rp(potongan)}) x {berat:.2f}gr"

    key_persen  = cari_key_terdekat(kadar_float, POTONGAN_PERSEN)
    if key_persen is None:
        return None, f"Potongan % tidak tersedia untuk kadar {kadar_float}"
    pct         = POTONGAN_PERSEN[key_persen]
    harga_dasar = harga_per_gram * berat
    return harga_dasar * (1 - pct), f"{kondisi_upper}+NO SURAT | {fmt_rp(harga_dasar)} x (1-{pct*100:.0f}%)"

def hitung_harga_real_jual(kadar_label, berat, gold_gram):
    if gold_gram <= 0 or berat <= 0:
        return None, "Data harga/berat tidak tersedia"
    mul_key    = KADAR_TO_MUL_KEY.get(str(kadar_label).strip())
    if mul_key is None:
        return None, f"Kadar '{kadar_label}' tidak ada di Price Selling"
    multiplier = MULTIPLIER_JUAL.get(mul_key, (None, None))[0]
    if multiplier is None:
        return None, f"Multiplier untuk kadar '{kadar_label}' tidak tersedia"
    harga_per_gram = gold_gram * (1 - COST_JUAL_PCT) * multiplier
    hasil          = harga_per_gram * berat
    return hasil, f"({fmt_rp(gold_gram)} × (1-{COST_JUAL_PCT*100:.2f}%) × {multiplier}) × {berat:.2f}gr = {fmt_rp(hasil)}"


# =====================
# SHARED STYLES
# =====================
TH2 = {
    "padding": "12px 10px", "fontSize": "11px", "fontWeight": "600",
    "color": "#94a3b8", "letterSpacing": "0.05em",
    "borderBottom": "1px solid #1e2d42", "textTransform": "uppercase",
    "whiteSpace": "nowrap", "textAlign": "center", "background": "#0d1a2d",
    "position": "sticky", "top": "0", "zIndex": "1",
}
TD2 = {
    "padding": "10px 10px", "fontSize": "13px",
    "borderBottom": "1px solid #111c2e", "color": "#e2e8f0",
    "textAlign": "center", "whiteSpace": "nowrap",
}
TABLE_STYLE = {
    "width": "100%", "borderCollapse": "collapse",
    "color": "white", "fontFamily": "Segoe UI, sans-serif",
}
SECTION_TITLE_STYLE = {
    "color": "white", "fontSize": "20px", "fontWeight": "600",
    "marginBottom": "12px", "paddingLeft": "4px",
}

# Wrapper tabel dengan scroll: max 10 baris ≈ 520px
TABLE_SCROLL_WRAP = {
    "background": "#0b1220", "borderRadius": "20px",
    "overflow": "auto", "boxShadow": "0 12px 35px rgba(0,0,0,.4)",
    "maxHeight": "520px",
}

KOLOM_PEMBELIAN = [
    ("Sales",                   "kode_sales"),
    ("No Faktur",               "no_faktur_beli"),
    ("Nama Barang",             "nama_barang"),
    ("Kondisi",                 "kondisi"),
    ("Berat",                   "berat"),
    ("Kadar",                   "kadar"),
    ("Harga Nota",              "harga_nota"),
    ("Harga",                   "harga"),
    ("Harga Real",              "harga_real"),
    ("Harga Rata/gram",         "harga_rata"),
    ("Harga Real/Gram",         "harga_real_gram"),
    ("Selisih Harga",           "selisih_harga_real"),
    ("Selisih Harga Rata-rata", "selisih_harga_rata"),
    ("Selisih Harga",           "selisih_harga"),
]

KOLOM_PENJUALAN = [
    ("Sales",           "kode_sales"),
    ("No Faktur",       "no_faktur"),
    ("Nama Barang",     "nama_barang"),
    ("Berat",           "berat"),
    ("Kadar",           "kadar"),
    ("Harga Jual",      "harga_jual"),
    ("Harga Real",      "harga_real"),
    ("Harga Gram",      "harga_gram"),
    ("Harga Real/Gram", "harga_real_gram"),
    ("Selisih Harga",   "selisih_harga"),
    ("Ongkos",          "ongkos"),
    ("Total",           "harga_total"),
    ("Valid By",        "valid_by"),
]


# =====================
# INFO CARD HELPER
# =====================
def info_card(icon, label, value_id, value_color):
    return html.Div(
        style={"background": "#0b1220", "borderRadius": "16px", "padding": "14px 24px",
               "color": "white", "boxShadow": "0 8px 24px rgba(0,0,0,.4)",
               "display": "flex", "alignItems": "center", "gap": "10px"},
        children=[
            html.Span(icon, style={"fontSize": "20px"}),
            html.Div([
                html.Div(label, style={"fontSize": "11px", "color": "#94a3b8"}),
                html.Div(id=value_id, style={"fontSize": "16px", "fontWeight": "700", "color": value_color}),
            ])
        ]
    )


# =====================
# LAYOUT
# =====================
def get_layout(get_prices_fn, troy_oz_to_gram):
    today = str(date.today())
    return html.Div(
        style={"minHeight": "100vh", "padding": "30px",
               "background": "linear-gradient(135deg, #5eead4, #0f172a)",
               "fontFamily": "Segoe UI, sans-serif"},
        children=[
            # ── Header ──
            html.Div(
                style={"display": "flex", "alignItems": "center",
                       "background": "linear-gradient(90deg, #5eead4, #155e75)",
                       "padding": "20px 30px", "borderRadius": "20px", "marginBottom": "30px"},
                children=[
                    html.Div(style={"width": "72px", "height": "72px", "borderRadius": "50%",
                                    "background": "white", "display": "flex", "alignItems": "center",
                                    "justifyContent": "center", "marginRight": "20px"},
                             children=[html.Img(src="/assets/Logo.jpg", style={"width": "100%"})]),
                    html.H1("DASHBOARD JASON JEWELRY", style={"color": "white", "margin": 0}),
                ]
            ),

            # ── Info Bar Bersama ──
            html.Div(
                style={"display": "flex", "gap": "16px", "marginBottom": "30px", "flexWrap": "wrap"},
                children=[
                    info_card("📅", "Tanggal",         "buysell-tanggal",      "#5eead4"),
                    info_card("🔄", "Last Update",     "buysell-last-update",  "#fbbf24"),
                    info_card("🪙", "Total Pembelian",  "beli-total",           "#34d399"),
                    info_card("🛍️", "Total Penjualan", "jual-total",           "#fbbf24"),
                    info_card("💰", "Total Nilai Jual", "jual-nilai-total",     "#34d399"),
                ],
            ),

            # ══════════════════════════════
            # SEKSI PEMBELIAN
            # ══════════════════════════════
            html.Div(
                style={"display": "flex", "alignItems": "center", "gap": "12px", "marginBottom": "12px"},
                children=[
                    html.Div("🪙 Transaksi Pembelian Emas — Hari Ini", style=SECTION_TITLE_STYLE | {"marginBottom": "0"}),
                ]
            ),
            html.Div(
                style=TABLE_SCROLL_WRAP,
                children=[html.Table(
                    style={**TABLE_STYLE, "minWidth": "1200px"},
                    children=[
                        html.Thead(html.Tr([html.Th(label, style=TH2) for label, _ in KOLOM_PEMBELIAN])),
                        html.Tbody(id="beli-table-body"),
                    ]
                )]
            ),

            # ── Spacer ──
            html.Div(style={"height": "36px"}),

            # ══════════════════════════════
            # SEKSI PENJUALAN
            # ══════════════════════════════
            html.Div(
                style={"display": "flex", "alignItems": "center", "gap": "12px", "marginBottom": "12px"},
                children=[
                    html.Div("🛍️ Transaksi Penjualan Emas — Hari Ini", style=SECTION_TITLE_STYLE | {"marginBottom": "0"}),
                ]
            ),
            html.Div(
                style=TABLE_SCROLL_WRAP,
                children=[html.Table(
                    style={**TABLE_STYLE, "minWidth": "1100px"},
                    children=[
                        html.Thead(html.Tr([html.Th(label, style=TH2) for label, _ in KOLOM_PENJUALAN])),
                        html.Tbody(id="jual-table-body"),
                    ]
                )]
            ),

            dcc.Store(id="buysell-tanggal-store", data=today),
            dcc.Interval(id="interval-buysell", interval=2 * 60 * 1000, n_intervals=0),
        ]
    )


# =====================
# REGISTER CALLBACK
# =====================
def register_callbacks(app, get_prices_fn, troy_oz_to_gram):
    @app.callback(
        # Info bar
        Output("buysell-tanggal",    "children"),
        Output("buysell-last-update","children"),
        Output("beli-total",         "children"),
        Output("jual-total",         "children"),
        Output("jual-nilai-total",   "children"),
        # Tabel
        Output("beli-table-body",    "children"),
        Output("jual-table-body",    "children"),
        Input("interval-buysell",    "n_intervals"),
    )
    def update_buysell(n):
        from datetime import datetime
        today = str(date.today())
        now   = datetime.now().strftime("%H:%M:%S")

        # ── Ambil harga emas ──
        try:
            prices    = get_prices_fn()
            gold_gram = (prices["gold"] / troy_oz_to_gram) if prices else 0
        except Exception as e:
            print("ERROR get_prices:", e)
            gold_gram = 0

        # ── Ambil harga toko (untuk pembelian) ──
        try:
            group_data       = fetch_group_harga()
            group_harga_dict = {
                item["nama_group"]: item["harga"]
                for item in (group_data or [])
                if item.get("nama_group") and item.get("harga")
            }
        except Exception as e:
            print("ERROR fetch_group_harga:", e)
            group_harga_dict = {}

        # ════════════════════
        # BARIS PEMBELIAN
        # ════════════════════
        try:
            data_beli = fetch_transaksi(tgl_awal=today, tgl_akhir=today)
        except Exception as e:
            data_beli = []
            print("ERROR fetch_transaksi:", e)

        if not data_beli:
            beli_rows = [html.Tr([html.Td(
                "Belum ada transaksi pembelian hari ini.",
                style={**TD2, "color": "#94a3b8"}, colSpan=len(KOLOM_PEMBELIAN)
            )])]
        else:
            beli_rows = []
            for i, item in enumerate(data_beli):
                row_bg        = "#0b1220" if i % 2 == 0 else "#0d1525"
                selisih       = item.get("selisih_harga", 0)
                selisih_color = "#34d399" if selisih >= 0 else "#f87171"
                selisih_str   = f"Rp {selisih:,.0f}" if selisih >= 0 else f"-Rp {abs(selisih):,.0f}"
                nama_sales    = resolve_sales(item.get("kode_sales", ""))
                kadar_label = resolve_kadar(item.get("kadar", ""), mode="beli")
                berat         = float(item.get("berat", 0) or 0)

                harga_real_val, tooltip = hitung_harga_real_beli(
                    kondisi=item.get("kondisi", ""), harga_nota=item.get("harga_nota", 0),
                    kadar_str=kadar_label, berat=berat,
                    group_harga_dict=group_harga_dict, gold_gram=gold_gram,
                )

                if harga_real_val is not None and berat > 0:
                    harga_real_gram_val = harga_real_val / berat
                    harga_real_gram_str = fmt_rp(harga_real_gram_val)
                    harga_real_gram_clr = "#38bdf8"
                    harga_real_gram_tip = f"= {fmt_rp(harga_real_val)} / {berat:.2f} gr"
                else:
                    harga_real_gram_val = None
                    harga_real_gram_str = "—"
                    harga_real_gram_clr = "#4b5563"
                    harga_real_gram_tip = ""

                harga_real_str   = fmt_rp(harga_real_val) if harga_real_val is not None else "—"
                harga_real_color = "#a78bfa"            if harga_real_val is not None else "#4b5563"

                harga_val = float(item.get("harga", 0) or 0)
                if harga_real_val is not None:
                    s_real_val   = harga_real_val - harga_val
                    s_real_color = "#34d399" if s_real_val >= 0 else "#f87171"
                    s_real_str   = (f"Rp {s_real_val:,.0f}" if s_real_val >= 0 else f"-Rp {abs(s_real_val):,.0f}")
                    s_real_tip   = f"= {fmt_rp(harga_real_val)} - {fmt_rp(harga_val)}"
                else:
                    s_real_val = None; s_real_color = "#4b5563"; s_real_str = "—"; s_real_tip = ""

                harga_rata_val = float(item.get("harga_rata", 0) or 0)
                if harga_real_gram_val is not None:
                    s_rata_val   = harga_real_gram_val - harga_rata_val
                    s_rata_color = "#34d399" if s_rata_val >= 0 else "#f87171"
                    s_rata_str   = (f"Rp {s_rata_val:,.0f}" if s_rata_val >= 0 else f"-Rp {abs(s_rata_val):,.0f}")
                    s_rata_tip   = f"= {fmt_rp(harga_real_gram_val)} - {fmt_rp(harga_rata_val)}"
                else:
                    s_rata_val = None; s_rata_color = "#4b5563"; s_rata_str = "—"; s_rata_tip = ""

                cells = [
                    html.Td(nama_sales,                          style={**TD2, "fontWeight": "500", "color": "#5eead4"}),
                    html.Td(item.get("no_faktur_beli", ""),      style={**TD2, "fontSize": "11px", "color": "#7dd3fc"}),
                    html.Td(item.get("nama_barang", ""),         style={**TD2, "fontSize": "12px"}),
                    html.Td(item.get("kondisi", ""),             style=TD2),
                    html.Td(f"{berat:.2f}",                      style={**TD2, "textAlign": "center"}),
                    html.Td(kadar_label,                         style={**TD2, "textAlign": "center", "color": "#fbbf24", "fontWeight": "600"}),
                    html.Td(f'Rp {item.get("harga_nota", 0):,.0f}', style={**TD2, "textAlign": "right"}),
                    html.Td(f'Rp {item.get("harga", 0):,.0f}',  style={**TD2, "textAlign": "center", "color": "#fbbf24", "fontWeight": "600"}),
                    html.Td(html.Span(harga_real_str, title=tooltip, style={"cursor": "help" if tooltip else "default"}),
                            style={**TD2, "textAlign": "right", "color": harga_real_color, "fontWeight": "600"}),
                    html.Td(f'Rp {item.get("harga_rata", 0):,.0f}', style={**TD2, "color": "#fbbf24", "textAlign": "center"}),
                    html.Td(html.Span(harga_real_gram_str, title=harga_real_gram_tip, style={"cursor": "help" if harga_real_gram_tip else "default"}),
                            style={**TD2, "textAlign": "right", "color": harga_real_gram_clr, "fontWeight": "600"}),
                    html.Td(html.Span(s_real_str, title=s_real_tip, style={"cursor": "help" if s_real_tip else "default"}),
                            style={**TD2, "textAlign": "right", "color": s_real_color, "fontWeight": "600"}),
                    html.Td(html.Span(s_rata_str, title=s_rata_tip, style={"cursor": "help" if s_rata_tip else "default"}),
                            style={**TD2, "textAlign": "right", "color": s_rata_color, "fontWeight": "600"}),
                    html.Td(selisih_str, style={**TD2, "textAlign": "center", "color": selisih_color, "fontWeight": "600"}),
                ]
                beli_rows.append(html.Tr(style={"background": row_bg}, children=cells))

        # ════════════════════
        # BARIS PENJUALAN
        # ════════════════════
        try:
            data_jual = fetch_penjualan(tgl_awal=today, tgl_akhir=today)
        except Exception as e:
            data_jual = []
            print("ERROR fetch_penjualan:", e)

        if not data_jual:
            jual_rows = [html.Tr([html.Td(
                "Belum ada transaksi penjualan hari ini.",
                style={**TD2, "color": "#94a3b8"}, colSpan=len(KOLOM_PENJUALAN)
            )])]
        else:
            jual_rows = []
            for i, item in enumerate(data_jual):
                row_bg      = "#0b1220" if i % 2 == 0 else "#0d1525"
                status      = item.get("status_valid", "")
                status_clr  = "#34d399" if status == "DONE" else "#fbbf24"
                nama_sales  = resolve_sales(item.get("kode_sales", ""))
                kadar_label = resolve_kadar(item.get("kadar", ""), mode="jual")
                berat       = float(item.get("berat", 0) or 0)

                harga_real_val, hr_tooltip = hitung_harga_real_jual(kadar_label, berat, gold_gram)
                harga_real_str   = fmt_rp(harga_real_val) if harga_real_val is not None else "—"
                harga_real_color = "#a78bfa"              if harga_real_val is not None else "#4b5563"

                if harga_real_val is not None and berat > 0:
                    hr_gram_val = harga_real_val / berat
                    hr_gram_str = fmt_rp(hr_gram_val)
                    hr_gram_tip = f"= {fmt_rp(harga_real_val)} / {berat:.2f} gr"
                else:
                    hr_gram_val = None
                    hr_gram_str = "—"
                    hr_gram_tip = ""

                # ── Selisih Harga = Harga Jual - Harga Real ──
                harga_jual_val = float(item.get("harga_jual", 0) or 0)
                if harga_real_val is not None:
                    selisih_val   = harga_jual_val - harga_real_val
                    selisih_color = "#34d399" if selisih_val >= 0 else "#f87171"
                    selisih_str   = (f"Rp {selisih_val:,.0f}" if selisih_val >= 0
                                     else f"-Rp {abs(selisih_val):,.0f}")
                    selisih_tip   = f"= {fmt_rp(harga_jual_val)} - {fmt_rp(harga_real_val)}"
                else:
                    selisih_val   = None
                    selisih_color = "#4b5563"
                    selisih_str   = "—"
                    selisih_tip   = ""

                cells = [
                    html.Td(nama_sales,                              style={**TD2, "fontWeight": "500", "color": "#5eead4"}),
                    html.Td(item.get("no_faktur", ""),               style={**TD2, "fontSize": "11px", "color": "#7dd3fc"}),
                    html.Td(item.get("nama_barang", ""),             style={**TD2, "fontSize": "12px"}),
                    html.Td(f"{berat:.2f}",                          style={**TD2, "textAlign": "center"}),
                    html.Td(kadar_label,                             style={**TD2, "textAlign": "center", "color": "#fbbf24", "fontWeight": "600"}),
                    html.Td(f'Rp {item.get("harga_jual", 0):,.0f}', style={**TD2, "textAlign": "center", "color": "#fbbf24", "fontWeight": "600"}),
                    html.Td(html.Span(harga_real_str, title=hr_tooltip, style={"cursor": "help" if hr_tooltip else "default"}),
                            style={**TD2, "textAlign": "center", "color": harga_real_color, "fontWeight": "600"}),
                    html.Td(f'Rp {item.get("harga_gram", 0):,.0f}', style={**TD2, "textAlign": "center", "color": "#fbbf24", "fontWeight": "600"}),
                    html.Td(html.Span(hr_gram_str, title=hr_gram_tip, style={"cursor": "help" if hr_gram_tip else "default"}),
                            style={**TD2, "textAlign": "center", "color": "#a78bfa", "fontWeight": "600"}),
                    # Selisih Harga = Harga Jual - Harga Real
                    html.Td(html.Span(selisih_str, title=selisih_tip, style={"cursor": "help" if selisih_tip else "default"}),
                            style={**TD2, "textAlign": "center", "color": selisih_color, "fontWeight": "600"}),
                    html.Td(f'Rp {item.get("ongkos", 0):,.0f}',     style={**TD2, "textAlign": "center"}),
                    html.Td(f'Rp {item.get("harga_total", 0):,.0f}',style={**TD2, "textAlign": "center", "color": "#34d399", "fontWeight": "600"}),
                    html.Td(item.get("valid_by", ""),                style={**TD2, "textAlign": "center", "color": "#a78bfa"}),
                ]
                jual_rows.append(html.Tr(style={"background": row_bg}, children=cells))

        total_nilai_jual = sum(item.get("harga_total", 0) for item in (data_jual or []))

        return (
            today, now,
            str(len(data_beli or [])),
            str(len(data_jual or [])),
            fmt_rp(total_nilai_jual),
            beli_rows,
            jual_rows,
        )