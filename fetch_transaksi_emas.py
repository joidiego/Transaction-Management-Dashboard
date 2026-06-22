import requests
import atexit
import signal
import sys
from datetime import date

# ──────────────────────────────────────────
#  KONFIGURASI
# ──────────────────────────────────────────
API_BASE   = "https://sjjks.goldstore.id"
LOGIN_URL  = f"{API_BASE}/api/v1/users/login"
LOGOUT_URL = f"{API_BASE}/api/v1/users/logout"
REPORT_URL = f"{API_BASE}/api/v1/pembelian/get/report"
GROUP_URL  = f"{API_BASE}/api/v1/group/get/all"

USERNAME   = "joi"
PASSWORD   = "1"

# ──────────────────────────────────────────
#  TOKEN MANAGER
# ──────────────────────────────────────────
class TokenManager:
    """
    Auto-login & simpan token in-memory.
    Jika token expired (401) → login ulang otomatis.
    """
    def __init__(self, username: str, password: str):
        self.username = username
        self.password = password
        self._token: str | None = None

    def login(self) -> str:
        print("🔐 Login ke goldstore API...")
        resp = requests.post(
            LOGIN_URL,
            json={"user_id": self.username, "password": self.password},
            headers={
                "Content-Type": "application/json",
                "Accept":       "application/json, text/plain, */*",
                "origin":       API_BASE,
                "referer":      f"{API_BASE}/",
                "ngrok-skip-browser-warning": "1",
                "user-agent":   "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            },
            timeout=15
        )

        if resp.status_code != 200:
            raise Exception(f"❌ Login gagal! Status {resp.status_code}: {resp.text}")

        data = resp.json()
        token = data.get("token")

        if not token:
            raise Exception(f"❌ Token tidak ditemukan di response login! Response: {data}")

        self._token = token
        print(f"✅ Login berhasil! Token: {token[:40]}...")
        return token

    def get_token(self) -> str:
        if not self._token:
            self.login()
        return self._token

    def refresh(self) -> str:
        print("🔄 Token expired, login ulang...")
        self._token = None
        return self.login()


# ── Instance global ──
_token_manager = TokenManager(USERNAME, PASSWORD)


# ──────────────────────────────────────────
#  LOGOUT + AUTO-LOGOUT HANDLER
# ──────────────────────────────────────────
def logout():
    """Logout dari goldstore API dan hapus token dari memory."""
    token = _token_manager._token
    if not token:
        return

    try:
        resp = requests.post(
            LOGOUT_URL,
            json={"user_id": USERNAME},
            headers=_build_headers(token),
            timeout=10
        )
        if resp.status_code == 200:
            print("✅ Logout berhasil.")
        else:
            print(f"⚠️  Logout response: {resp.status_code} — {resp.text[:80]}")
    except Exception as e:
        print(f"⚠️  Logout error: {e}")
    finally:
        _token_manager._token = None


def _signal_handler(sig, frame):
    """Handle Ctrl+C dan sinyal sistem (SIGTERM) → auto logout."""
    print(f"\n🛑 Signal {sig} diterima — logout otomatis...")
    logout()
    sys.exit(0)


# ── Daftarkan auto-logout ──────────────────
atexit.register(logout)
signal.signal(signal.SIGINT,  _signal_handler)
signal.signal(signal.SIGTERM, _signal_handler)


# ──────────────────────────────────────────
#  HELPER: Build Headers
# ──────────────────────────────────────────
def _build_headers(token: str) -> dict:
    return {
        "Content-Type":               "application/json",
        "Accept":                     "application/json, text/plain, */*",
        "x-auth-token":               token,
        "cookie":                     "language=%22id%22",
        "enc":                        "0",
        "ignore":                     "[]",
        "ngrok-skip-browser-warning": "1",
        "origin":                     API_BASE,
        "referer":                    f"{API_BASE}/laporan-transaksi-pembelian",
        "user-agent":                 "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    }


# ──────────────────────────────────────────
#  FUNGSI UTAMA: Ambil Data Transaksi
# ──────────────────────────────────────────
def fetch_transaksi(tgl_awal: str, tgl_akhir: str, _retry: bool = True) -> list[dict]:
    """
    Mengambil data transaksi emas dari API goldstore.

    Args:
        tgl_awal  : tanggal mulai (format: YYYY-MM-DD)
        tgl_akhir : tanggal akhir (format: YYYY-MM-DD)

    Returns:
        List of dict berisi baris-baris transaksi yang sudah di-flatten
    """
    token = _token_manager.get_token()

    payload = {
        "tgl_awal":       tgl_awal,
        "tgl_akhir":      tgl_akhir,
        "group_by":       "no_faktur_group",
        "kode_group":     "ALL",
        "jenis_group":    "ALL",
        "kode_sales":     "ALL",
        "kode_harga":     "ALL",
        "kondisi":        "ALL",
        "valid_by":       "ALL",
        "barcode_option": "ALL",
        "is_consignment": "ALL",
    }

    resp = requests.post(
        REPORT_URL,
        json=payload,
        headers=_build_headers(token),
        timeout=30
    )

    if resp.status_code == 401:
        if _retry:
            _token_manager.refresh()
            return fetch_transaksi(tgl_awal, tgl_akhir, _retry=False)
        else:
            raise Exception("❌ Gagal setelah retry — periksa username/password.")

    resp.raise_for_status()
    return flatten_transaksi(resp.json())


# ──────────────────────────────────────────
#  FUNGSI HELPER: Flatten ke Baris Tabel
# ──────────────────────────────────────────
def flatten_transaksi(raw_data: list) -> list[dict]:
    rows = []
    no = 1
    for group in raw_data:
        for item in group.get("detail", []):
            rows.append({
                "no":             no,
                "kode_sales":     item.get("kode_sales", ""),
                "no_faktur_beli": item.get("no_faktur_beli", ""),
                "nama_customer":  item.get("nama_customer", ""),
                "kode_member":    item.get("kode_member", ""),
                "kode_intern":    item.get("kode_intern", ""),
                "nama_barang":    item.get("nama_barang", ""),
                "kondisi":        item.get("kondisi", ""),
                "kode_dept":      item.get("kode_dept", ""),
                "berat_nota":     item.get("berat_nota", 0),
                "berat":          item.get("berat", 0),
                "kadar":          item.get("kadar", 0),
                "harga_nota":     item.get("harga_nota", 0),
                "harga":          item.get("harga", 0),
                "harga_rata":     item.get("harga_rata", 0),
                "jam":            item.get("jam", ""),
                "selisih_harga":  item.get("harga_selisih", 0),
            })
            no += 1
    return rows


# ──────────────────────────────────────────
#  FUNGSI BARU: Ambil Data Group / Harga Emas
# ──────────────────────────────────────────
def fetch_group_harga(_retry: bool = True) -> list[dict]:
    """
    Mengambil daftar group emas beserta harga dari API goldstore.
    Endpoint: GET /api/v1/group/get/all

    Returns:
        List of dict berisi:
            - nama_group : nama kadar emas (e.g. "MAS MUDA 375")
            - jenis_group: kategori (e.g. "KADAR 375")
            - kode_group : kode kadar (e.g. "375")
            - harga      : harga per gram (int)
            - kadar      : kadar kemurnian (float)
            - is_berlian : bool
    """
    token = _token_manager.get_token()

    headers = {
        "Accept":                     "application/json, text/plain, */*",
        "x-auth-token":               token,
        "cookie":                     "language=%22id%22",
        "enc":                        "0",
        "ignore":                     "[]",
        "ngrok-skip-browser-warning": "1",
        "origin":                     API_BASE,
        "referer":                    f"{API_BASE}/master-parameter-harga-emas",
        "user-agent":                 "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    }

    try:
        resp = requests.get(
            GROUP_URL,
            headers=headers,
            timeout=15
        )

        if resp.status_code == 401:
            if _retry:
                _token_manager.refresh()
                return fetch_group_harga(_retry=False)
            else:
                raise Exception("❌ Gagal setelah retry — periksa username/password.")

        resp.raise_for_status()
        raw = resp.json()

        rows = []
        for item in raw:
            # Hanya tampilkan yang aktif
            if not item.get("status_aktif", True):
                continue
            rows.append({
                "nama_group":  item.get("nama_group", ""),
                "jenis_group": item.get("jenis_group", ""),
                "kode_group":  item.get("kode_group", ""),
                "harga":       item.get("harga", 0),
                "kadar":       item.get("kadar", 0),
                "is_berlian":  item.get("is_berlian", False),
            })

        # Urutkan berdasarkan harga descending
        rows.sort(key=lambda x: x["harga"], reverse=True)
        return rows

    except Exception as e:
        print(f"GROUP HARGA ERROR: {e}")
        return []


# ──────────────────────────────────────────
#  TEST / DEMO
# ──────────────────────────────────────────
if __name__ == "__main__":
    today = str(date.today())
    print(f"📦 Mengambil data transaksi: {today} s/d {today}")
    try:
        data = fetch_transaksi(tgl_awal=today, tgl_akhir=today)
        print(f"✅ Total baris: {len(data)}")
        if data:
            print("\nContoh baris pertama:")
            for k, v in data[0].items():
                print(f"  {k:20s}: {v}")
        else:
            print("⚠️  Tidak ada data untuk hari ini.")
    except Exception as e:
        print(f"Error: {e}")

    print("\n📋 Mengambil data group harga...")
    try:
        groups = fetch_group_harga()
        print(f"✅ Total group: {len(groups)}")
        for g in groups[:5]:
            print(f"  {g['nama_group']:30s} | Harga: {g['harga']:>12,.0f} | Kadar: {g['kadar']}")
    except Exception as e:
        print(f"Error: {e}")


# ──────────────────────────────────────────
#  ENDPOINT PENJUALAN
# ──────────────────────────────────────────
PENJUALAN_URL = f"{API_BASE}/api/v1/penjualan/get/report"

def fetch_penjualan(tgl_awal: str, tgl_akhir: str) -> list[dict]:
    """
    Mengambil data transaksi penjualan dari API goldstore.
    Endpoint menggunakan GET + SSE (Server-Sent Events).
    """
    token = _token_manager.get_token()

    params = {
        "tgl_awal":               tgl_awal,
        "tgl_akhir":              tgl_akhir,
        "valid_by":               "ALL",
        "type":                   "SEMUA",
        "kode_baki":              "ALL",
        "is_consignment":         "false",
        "is_consignment_barang":  "ALL",
        "kode_marketplace":       "SEMUA",
        "kasir":                  "ALL",
        "supplier_barang":        "ALL",
        "token":                  token,
    }

    headers = {
        "Accept":                     "text/event-stream",
        "Cache-Control":              "no-cache",
        "Content-Type":               "application/json",
        "cookie":                     "language=%22id%22",
        "ngrok-skip-browser-warning": "1",
        "origin":                     API_BASE,
        "referer":                    f"{API_BASE}/laporan-transaksi-penjualan",
        "user-agent":                 "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    }

    try:
        resp = requests.get(
            PENJUALAN_URL,
            params=params,
            headers=headers,
            stream=True,
            timeout=30
        )
        resp.raise_for_status()
        return _parse_sse_penjualan(resp)

    except Exception as e:
        print(f"PENJUALAN ERROR: {e}")
        return []


def _parse_sse_penjualan(resp) -> list[dict]:
    """Parse SSE stream dari endpoint penjualan."""
    import json
    rows = []

    for raw_line in resp.iter_lines():
        if not raw_line:
            continue

        line = raw_line.decode("utf-8") if isinstance(raw_line, bytes) else raw_line

        if not line.startswith("data:"):
            continue

        json_str = line[len("data:"):].strip()
        if not json_str:
            continue

        try:
            item = json.loads(json_str)
            rows.append(_flatten_penjualan(item))
        except json.JSONDecodeError as e:
            print(f"⚠️  SSE parse error: {e}")
            continue

    return rows


def _flatten_penjualan(item: dict) -> dict:
    """Flatten satu record penjualan ke format tabel."""
    return {
        "no_faktur":        item.get("no_faktur_group_user", ""),
        "tgl":              item.get("tgl_system", ""),
        "jam":              item.get("jam", ""),
        "kode_sales":       item.get("kode_sales", ""),
        "nama_customer":    item.get("nama_customer", ""),
        "nama_barang":      item.get("nama_barang", ""),
        "kode_dept":        item.get("kode_dept", ""),
        "berat":            item.get("berat", 0),
        "kadar":            item.get("barang", {}).get("kadar_cetak", ""),
        "harga_jual":       item.get("harga_jual", 0),
        "harga_gram":       item.get("harga_gram", 0),
        "ongkos":           item.get("ongkos", 0),
        "harga_total":      item.get("harga_total", 0),
        "diskon":           item.get("diskon_penjualan", 0),
        "valid_by":         item.get("valid_by", ""),
        "kode_baki":        item.get("kode_baki", ""),
        "status_valid":     item.get("status_valid", ""),
    }