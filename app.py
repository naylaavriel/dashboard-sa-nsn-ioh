import html
import os
import re
from datetime import timedelta
import pandas as pd
import plotly.express as px
import streamlit as st
import streamlit.components.v1 as components
from google.auth.transport.requests import Request
from google.oauth2 import service_account
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

# ==============================================================================
# KONFIGURASI HALAMAN & GOOGLE SHEETS
# ==============================================================================
st.set_page_config(
    page_title="Monitoring SA Tower & SA Ground",
    page_icon="📡",
    layout="wide",
)


def load_css(file_path: str = "style.css"):
    if os.path.exists(file_path):
        with open(file_path, "r", encoding="utf-8") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)


load_css("style.css")

SCOPES = ["https://www.googleapis.com/auth/spreadsheets.readonly"]
DEFAULT_SHEET_URL = "https://docs.google.com/spreadsheets/d/17I1icQx6YUcUXI6lsmuqJviqnn9HMqYmgCDYuCrrPCg/edit?usp=sharing"
TAB_LOG = "Log_Daily_Activity"
TAB_MASTER = "Master_Validasi_Site"
TAB_ATP = "Log_ATP_History"


# ==============================================================================
# BIDIRECTIONAL COMPONENT TABEL KLIK BARIS (TANPA RELOAD HALAMAN)
# ==============================================================================
_CLICKABLE_TABLE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_row_click_comp")
os.makedirs(_CLICKABLE_TABLE_DIR, exist_ok=True)

_INDEX_HTML_PATH = os.path.join(_CLICKABLE_TABLE_DIR, "index.html")
_INDEX_HTML_CONTENT = """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8" />
<style>
  * { box-sizing: border-box; }
  body {
    margin: 0;
    padding: 2px;
    font-family: "Plus Jakarta Sans", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    background: transparent;
  }
  .tbl-card {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 10px;
    overflow-x: auto;
    box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
  }
  table {
    width: 100%;
    border-collapse: collapse;
    font-size: 12.5px;
    color: #0f172a;
  }
  thead th {
    text-align: left;
    padding: 10px 12px;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.02em;
    color: #475569;
    background: #f8fafc;
    border-bottom: 1px solid #e2e8f0;
    white-space: nowrap;
  }
  tbody tr.site-row {
    cursor: pointer;
    transition: background-color 0.12s ease;
  }
  tbody tr.site-row:hover {
    background-color: #eff6ff;
  }
  tbody td {
    padding: 9px 12px;
    border-bottom: 1px solid #f1f5f9;
    white-space: nowrap;
    vertical-align: middle;
  }
  tbody tr:last-child td {
    border-bottom: none;
  }
  .pill {
    display: inline-block;
    padding: 2px 8px;
    border-radius: 999px;
    font-size: 11px;
    font-weight: 600;
    line-height: 1.35;
  }
  .pill-ok {
    background: #dcfce7;
    color: #15803d;
    border: 1px solid #bbf7d0;
  }
  .pill-bad {
    background: #fee2e2;
    color: #b91c1c;
    border: 1px solid #fecaca;
  }
  .pill-info {
    background: #dbeafe;
    color: #1d4ed8;
    border: 1px solid #bfdbfe;
  }
  .pill-warn {
    background: #fef3c7;
    color: #b45309;
    border: 1px solid #fde68a;
  }
</style>
</head>
<body>
  <div id="root"></div>
  <script>
    (function() {
      function sendToStreamlit(type, payload) {
        window.parent.postMessage(Object.assign({
          isStreamlitMessage: true,
          type: type
        }, payload), "*");
      }

      function setFrameHeight(height) {
        sendToStreamlit("streamlit:setFrameHeight", { height: height });
      }

      function setComponentValue(value) {
        sendToStreamlit("streamlit:setComponentValue", { value: value, dataType: "json" });
      }

      window.addEventListener("message", function(event) {
        const data = event.data;
        if (!data || data.type !== "streamlit:render") return;
        const args = data.args || {};
        const root = document.getElementById("root");
        root.innerHTML = args.html || "";

        const rows = root.querySelectorAll("tr.site-row");
        rows.forEach(function(tr) {
          tr.onclick = function() {
            const raw = tr.getAttribute("data-payload");
            if (!raw) return;
            try {
              const parsed = JSON.parse(raw);
              parsed._click_seq = Date.now() + "_" + Math.random().toString(36).slice(2, 7);
              setComponentValue(parsed);
            } catch (e) {}
          };
        });

        const totalH = Math.min(640, Math.max(140, (document.body.scrollHeight || 220) + 12));
        setFrameHeight(totalH);
      });

      sendToStreamlit("streamlit:componentReady", { apiVersion: 1 });
    })();
  </script>
</body>
</html>
"""

with open(_INDEX_HTML_PATH, "w", encoding="utf-8") as _f:
    _f.write(_INDEX_HTML_CONTENT)

_row_click_component = components.declare_component(
    "clickable_site_table", path=_CLICKABLE_TABLE_DIR
)


# ==============================================================================
# FUNGSI OTENTIKASI & PENARIKAN DATA GOOGLE SHEETS
# ==============================================================================
def get_sheets_service():
    try:
        if "gcp_service_account" in st.secrets:
            sa_info = dict(st.secrets["gcp_service_account"])
            if "private_key" in sa_info and isinstance(sa_info["private_key"], str):
                sa_info["private_key"] = sa_info["private_key"].replace("\\n", "\n")
            creds = service_account.Credentials.from_service_account_info(
                sa_info, scopes=SCOPES
            )
            return build("sheets", "v4", credentials=creds)
    except Exception:
        pass

    creds = None
    if os.path.exists("token.json"):
        creds = Credentials.from_authorized_user_file("token.json", SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not os.path.exists("client_secret.json"):
                raise FileNotFoundError(
                    "Secrets belum dikonfigurasi dan 'client_secret.json' tidak ditemukan di folder project."
                )
            flow = InstalledAppFlow.from_client_secrets_file(
                "client_secret.json", SCOPES
            )
            creds = flow.run_local_server(port=0)
        with open("token.json", "w") as token:
            token.write(creds.to_json())
    return build("sheets", "v4", credentials=creds)


def extract_spreadsheet_id(url: str) -> str:
    match = re.search(r"/spreadsheets/d/([a-zA-Z0-9-_]+)", url)
    if not match:
        raise ValueError("Format URL Google Sheets tidak valid.")
    return match.group(1)


@st.cache_data(ttl=60, show_spinner=False)
def load_sheet_tab(sheet_url: str, tab_name: str, cache_buster: int = 0) -> pd.DataFrame:
    service = get_sheets_service()
    spreadsheet_id = extract_spreadsheet_id(sheet_url)
    result = (
        service.spreadsheets()
        .values()
        .get(spreadsheetId=spreadsheet_id, range=f"'{tab_name}'!A:AZ")
        .execute()
    )
    values = result.get("values", [])
    if len(values) < 4:
        return pd.DataFrame()

    raw_headers = [str(h).strip() for h in values[2]]
    rows = values[4:]

    headers = []
    seen = {}
    for idx, h in enumerate(raw_headers):
        col_name = h if h else f"Col_{idx+1}"
        if col_name in seen:
            seen[col_name] += 1
            col_name = f"{col_name}_{seen[col_name]}"
        else:
            seen[col_name] = 0
        headers.append(col_name)

    normalized_rows = []
    for r in rows:
        if not any(str(cell).strip() for cell in r):
            continue
        padded = r + [""] * (len(headers) - len(r))
        normalized_rows.append(padded[: len(headers)])

    return pd.DataFrame(normalized_rows, columns=headers)


# ==============================================================================
# HELPER NORMALISASI, TANGGAL & BADGE
# ==============================================================================
def normalize_sa_item(val: str) -> str:
    v = str(val).strip().lower()
    if "tower" in v:
        return "SA Tower"
    if "ground" in v:
        return "SA Ground"
    return str(val).strip()


def categorize_final_status(val: str) -> str:
    v = str(val).strip().upper()
    if "HOLD" in v or "REVISION" in v:
        return "HOLD - NEED REVISION"
    if "INCOMPLETE" in v:
        return "INCOMPLETE"
    if "READY" in v:
        return "READY TO SUBMIT ATP"
    return "LAINNYA / KOSONG"


def categorize_audit_verdict(val: str) -> str:
    v = str(val).strip()
    v_upper = v.upper()
    if v_upper == "COMPLIANT":
        return "COMPLIANT"
    if "LEGACY" in v_upper or "PRE-QC" in v_upper:
        return "LEGACY / PRE-QC GATE"
    if "NOT SUBMITTED" in v_upper or not v:
        return "Not Submitted Yet"
    return v


def extract_activity_date(df: pd.DataFrame) -> pd.Series:
    if df.empty:
        return pd.Series(dtype="datetime64[ns]")
    tgl_s = (
        pd.to_datetime(df["Tgl"], errors="coerce")
        if "Tgl" in df.columns
        else pd.Series(pd.NaT, index=df.index)
    )
    ts_s = (
        pd.to_datetime(df["Timestamp"], errors="coerce")
        if "Timestamp" in df.columns
        else pd.Series(pd.NaT, index=df.index)
    )
    return tgl_s.fillna(ts_s).dt.normalize()


def extract_atp_event_date(df: pd.DataFrame) -> pd.Series:
    if df.empty:
        return pd.Series(dtype="datetime64[ns]")
    combined = pd.Series(pd.NaT, index=df.index)
    for col in ["Actual_Approved_Nokia", "Actual_Submit_Nokia", "Timestamp"]:
        if col in df.columns:
            combined = combined.fillna(pd.to_datetime(df[col], errors="coerce"))
    return combined.dt.normalize()


def make_badge(val) -> str:
    txt = str(val).strip()
    up = txt.upper()
    esc = html.escape(txt if txt else "-")
    if any(k in up for k in ["OK", "APPROVE", "COMPLIANT", "READY"]):
        return f'<span class="pill pill-ok">{esc}</span>'
    if any(k in up for k in ["REJECT", "HOLD", "REVISI", "ILLEGAL", "VIOLATION"]):
        return f'<span class="pill pill-bad">{esc}</span>'
    if any(k in up for k in ["REVIEW", "SUBMIT", "PROGRESS"]):
        return f'<span class="pill pill-info">{esc}</span>'
    return f'<span class="pill pill-warn">{esc}</span>'


def render_styled_table(
    df: pd.DataFrame,
    columns: list[str],
    badge_cols: set[str] = None,
    max_rows: int = 15,
):
    badge_cols = badge_cols or set()
    avail_cols = [c for c in columns if c in df.columns]
    if df.empty or not avail_cols:
        st.info("Tidak ada data untuk ditampilkan pada tabel ini.")
        return

    th_html = "".join(f"<th>{html.escape(c)}</th>" for c in avail_cols)
    tbody_rows = []
    for _, row in df.head(max_rows).iterrows():
        tds = []
        for c in avail_cols:
            raw_val = row.get(c, "-")
            if c in badge_cols:
                tds.append(f"<td>{make_badge(raw_val)}</td>")
            else:
                tds.append(
                    f"<td>{html.escape(str(raw_val) if str(raw_val).strip() else '-')}</td>"
                )
        tbody_rows.append("<tr>" + "".join(tds) + "</tr>")

    table_html = (
        '<div class="tbl-wrap"><table class="styled-tbl"><thead><tr>'
        + th_html
        + "</tr></thead><tbody>"
        + "".join(tbody_rows)
        + "</tbody></table></div>"
    )
    st.markdown(table_html, unsafe_allow_html=True)

    if len(df) > max_rows:
        st.caption(f"Menampilkan {max_rows} dari {len(df)} baris.")


@st.dialog("Detail Validasi Site", width="large")
def show_site_detail_modal(
    site_identifier: dict,
    df_master_src: pd.DataFrame,
    df_log_src: pd.DataFrame,
    df_atp_src: pd.DataFrame,
):
    q_sys = str(site_identifier.get("System_Key", "")).strip()
    q_smp = str(site_identifier.get("SMP_ID", "")).strip()
    q_site = str(site_identifier.get("Site_ID", "")).strip()

    row_m = pd.DataFrame()
    if not df_master_src.empty:
        mask = pd.Series(False, index=df_master_src.index)
        if q_sys and "System_Key" in df_master_src.columns:
            mask = mask | (df_master_src["System_Key"].astype(str).str.strip() == q_sys)
        if q_smp and "SMP_ID" in df_master_src.columns:
            mask = mask | (df_master_src["SMP_ID"].astype(str).str.strip() == q_smp)
        if q_site and "Site_ID" in df_master_src.columns:
            mask = mask | (df_master_src["Site_ID"].astype(str).str.strip() == q_site)
        row_m = df_master_src[mask]

    if not row_m.empty:
        m = row_m.iloc[0]
        site_id = str(m.get("Site_ID", "")).strip() or q_site
        site_name = str(m.get("Site_Name", "")).strip()
        sys_key = str(m.get("System_Key", "")).strip() or q_sys
        smp_id = str(m.get("SMP_ID", "")).strip() or q_smp
        region = str(m.get("Region", "")).strip()
    else:
        m = pd.Series(dtype=object)
        site_id = q_site
        site_name = str(site_identifier.get("Site_Name", "")).strip()
        sys_key = q_sys
        smp_id = q_smp
        region = str(site_identifier.get("Region", "")).strip()

    log_site = pd.DataFrame()
    if not df_log_src.empty:
        mask_log = pd.Series(False, index=df_log_src.index)
        if sys_key and "System_Key" in df_log_src.columns:
            mask_log = mask_log | (df_log_src["System_Key"].astype(str).str.strip() == sys_key)
        if smp_id and "SMP_ID" in df_log_src.columns:
            mask_log = mask_log | (df_log_src["SMP_ID"].astype(str).str.strip() == smp_id)
        if site_id and "Site_ID" in df_log_src.columns:
            mask_log = mask_log | (df_log_src["Site_ID"].astype(str).str.strip() == site_id)
        log_site = df_log_src[mask_log].copy()
        if "_ts" in log_site.columns:
            log_site = log_site.sort_values("_ts", ascending=False)

    first_sa = "-"
    if not log_site.empty and "_ts" in log_site.columns and log_site["_ts"].notna().any():
        first_sa = log_site["_ts"].min().strftime("%d %b %Y")

    status_atp_val = str(m.get("Status_ATP", "")).strip() if not m.empty else ""
    if not status_atp_val and not df_atp_src.empty:
        mask_atp = pd.Series(False, index=df_atp_src.index)
        if sys_key and "System_Key" in df_atp_src.columns:
            mask_atp = mask_atp | (df_atp_src["System_Key"].astype(str).str.strip() == sys_key)
        if smp_id and "SMP_ID" in df_atp_src.columns:
            mask_atp = mask_atp | (df_atp_src["SMP_ID"].astype(str).str.strip() == smp_id)
        atp_site = df_atp_src[mask_atp]
        if not atp_site.empty and "Status_ATP" in atp_site.columns:
            status_atp_val = str(atp_site["Status_ATP"].dropna().iloc[-1]).strip()
    if not status_atp_val:
        status_atp_val = "-"

    count_rej = (
        str(m.get("Count_Rejection", m.get("Rejection_Count", "0"))).strip()
        if not m.empty
        else "0"
    )
    if not count_rej:
        count_rej = "0"

    st.markdown(f"### {html.escape(site_id or '-')} — {html.escape(site_name or '-')}")
    st.caption(
        f"{html.escape(region or '-')} · {html.escape(sys_key or '-')} · "
        f"{html.escape(smp_id or '-')} · Aksi SA pertama: {html.escape(first_sa)}"
    )

    c1, c2, c3, c4 = st.columns(4)
    c1.metric(
        "Final Status",
        (str(m.get("Final_Status", m.get("Final_Status_Group", "-"))) if not m.empty else "-")
        or "-",
    )
    c2.metric("Status ATP", status_atp_val)
    c3.metric(
        "Audit Verdict",
        (str(m.get("Audit_Verdict", m.get("Audit_Verdict_Group", "-"))) if not m.empty else "-")
        or "-",
    )
    c4.metric("Count Rejection", count_rej)

    st.markdown("**Status 10 Item Validasi QC**")
    qc_items = [
        ("01. Review SA (Ground)", ["01_Review_SA_Ground", "01. Review SA (Ground)"]),
        ("02. Review SA (Tower)", ["02_Review_SA_Tower", "02. Review SA (Tower)"]),
        ("03. Review NDB", ["03_Review_NDB", "03. Review NDB"]),
        ("04. Review ABD", ["04_Review_ABD", "04. Review ABD"]),
        ("05. Review SID", ["05_Review_SID", "05. Review SID"]),
        ("06. Validasi TSSR", ["06_Validasi_TSSR", "06. Validasi TSSR"]),
        ("07. NETGear MOS", ["07_NETGear_MOS", "07. NETGear MOS"]),
        ("08. NETGear ATF Basic", ["08_NETGear_ATF_Basic", "08. NETGear ATF Basic"]),
        ("09. NETGear ATF Redeploy", ["09_NETGear_ATF_Redeploy", "09. NETGear ATF Redeploy"]),
        (
            "10. NETGear ATF Additional",
            ["10_NETGear_ATF_Additional", "10. NETGear ATF Additional"],
        ),
    ]

    left_qc, right_qc = st.columns(2)
    for idx, (label_qc, candidate_cols) in enumerate(qc_items):
        val_qc = "NY"
        if not m.empty:
            for col_c in candidate_cols:
                if col_c in m.index and str(m[col_c]).strip():
                    val_qc = str(m[col_c]).strip()
                    break
        target_col = left_qc if idx % 2 == 0 else right_qc
        qc_row_html = (
            '<div style="display:flex;justify-content:space-between;align-items:center;'
            'padding:6px 10px;border-bottom:1px solid #f1f5f9;font-size:12px;">'
            f"<span>{html.escape(label_qc)}</span><span>{make_badge(val_qc)}</span></div>"
        )
        target_col.markdown(qc_row_html, unsafe_allow_html=True)

    st.markdown(f"**Riwayat Log_Daily_Activity ({len(log_site)})**")
    if log_site.empty:
        st.info("Belum ada riwayat log untuk site ini.")
    else:
        render_styled_table(
            log_site,
            columns=[
                "Timestamp",
                "Email_Validator",
                "Item_Validasi",
                "Status_Validasi",
                "Catatan_Revisi",
            ],
            badge_cols={"Status_Validasi"},
            max_rows=10,
        )


def render_row_clickable_badge_table(
    df: pd.DataFrame,
    columns: list[str],
    badge_cols: set[str] = None,
    max_rows: int = 15,
    component_key: str = "row_tbl",
):
    badge_cols = badge_cols or set()
    avail_cols = [c for c in columns if c in df.columns]
    if df.empty or not avail_cols:
        st.info("Tidak ada data untuk ditampilkan pada tabel ini.")
        return

    rows_slice = df.head(max_rows).reset_index(drop=True)
    th_html = "".join(f"<th>{html.escape(c)}</th>" for c in avail_cols)

    tr_list = []
    for _, row in rows_slice.iterrows():
        payload_json = (
            '{"Site_ID":'
            + pd.io.json.dumps(str(row.get("Site_ID", "")).strip())
            + ',"Site_Name":'
            + pd.io.json.dumps(str(row.get("Site_Name", "")).strip())
            + ',"System_Key":'
            + pd.io.json.dumps(str(row.get("System_Key", "")).strip())
            + ',"SMP_ID":'
            + pd.io.json.dumps(str(row.get("SMP_ID", "")).strip())
            + ',"Region":'
            + pd.io.json.dumps(str(row.get("Region", "")).strip())
            + "}"
        )
        tds = []
        for c in avail_cols:
            raw_val = row.get(c, "-")
            if c in badge_cols:
                tds.append(f"<td>{make_badge(raw_val)}</td>")
            else:
                tds.append(
                    f"<td>{html.escape(str(raw_val) if str(raw_val).strip() else '-')}</td>"
                )
        tr_list.append(
            f'<tr class="site-row" data-payload="{html.escape(payload_json, quote=True)}">{"".join(tds)}</tr>'
        )

    card_html = (
        '<div class="tbl-card"><table><thead><tr>'
        + th_html
        + "</tr></thead><tbody>"
        + "".join(tr_list)
        + "</tbody></table></div>"
    )

    clicked = _row_click_component(html=card_html, key=component_key, default=None)
    if isinstance(clicked, dict):
        seq = clicked.get("_click_seq")
        last_seq_key = f"_last_seq_{component_key}"
        if seq and st.session_state.get(last_seq_key) != seq:
            st.session_state[last_seq_key] = seq
            st.session_state["_open_site_modal"] = {
                "Site_ID": clicked.get("Site_ID", ""),
                "Site_Name": clicked.get("Site_Name", ""),
                "System_Key": clicked.get("System_Key", ""),
                "SMP_ID": clicked.get("SMP_ID", ""),
                "Region": clicked.get("Region", ""),
            }
            st.rerun()

    if len(df) > max_rows:
        st.caption(f"Menampilkan {max_rows} dari {len(df)} baris.")


# ==============================================================================
# SIDEBAR KONTROL
# ==============================================================================
if "cache_buster" not in st.session_state:
    st.session_state.cache_buster = 0

st.sidebar.header("⚙️ Sumber Data")
sheet_url = st.sidebar.text_input("Link Google Sheets:", value=DEFAULT_SHEET_URL)

if st.sidebar.button("🔄 Refresh Data Sekarang", use_container_width=True):
    st.session_state.cache_buster += 1
    st.rerun()

st.sidebar.caption(f"Sumber Tab:\n- `{TAB_LOG}`\n- `{TAB_MASTER}`\n- `{TAB_ATP}`")


# ==============================================================================
# BANNER & PENARIKAN DATA
# ==============================================================================
st.markdown(
    '<div class="top-hero-banner"><div class="top-hero-title">Dashboard Review Log Activity PIC PUSAT | NSN - IOH</div><div class="top-hero-subtitle"></div></div>',
    unsafe_allow_html=True,
)

try:
    with st.spinner("Mengambil data dari Google Sheets..."):
        df_log_raw = load_sheet_tab(sheet_url.strip(), TAB_LOG, st.session_state.cache_buster)
        df_master_raw = load_sheet_tab(
            sheet_url.strip(), TAB_MASTER, st.session_state.cache_buster
        )
        try:
            df_atp_raw = load_sheet_tab(
                sheet_url.strip(), TAB_ATP, st.session_state.cache_buster
            )
        except Exception as atp_err:
            st.warning(f"Tab '{TAB_ATP}' belum dapat dimuat: {atp_err}")
            df_atp_raw = pd.DataFrame()
except Exception as e:
    st.error(f"Gagal mengambil data dari Google Sheets: {e}")
    st.stop()


# ==============================================================================
# PEMROSESAN DATA 3 TAB
# ==============================================================================
if df_log_raw.empty:
    df_sa_all = pd.DataFrame()
else:
    required_log_cols = [
        "Timestamp",
        "Email_Validator",
        "Site_ID",
        "Item_Validasi",
        "Status_Validasi",
    ]
    missing_log = [c for c in required_log_cols if c not in df_log_raw.columns]
    if missing_log:
        st.error(f"Kolom wajib tidak ditemukan di '{TAB_LOG}': {', '.join(missing_log)}")
        st.stop()

    item_lower = df_log_raw["Item_Validasi"].astype(str).str.strip().str.lower()
    df_sa_all = df_log_raw[
        item_lower.str.contains("tower|ground", regex=True, na=False)
    ].copy()
    df_sa_all["Item_Kategori"] = df_sa_all["Item_Validasi"].apply(normalize_sa_item)
    df_sa_all["_activity_date"] = extract_activity_date(df_sa_all)
    df_sa_all["_ts"] = pd.to_datetime(df_sa_all["Timestamp"], errors="coerce")

if df_master_raw.empty:
    df_master_clean = pd.DataFrame()
else:
    df_master_clean = df_master_raw.copy()
    df_master_clean["Final_Status_Group"] = (
        df_master_clean["Final_Status"].apply(categorize_final_status)
        if "Final_Status" in df_master_clean.columns
        else "KOLOM TIDAK DITEMUKAN"
    )
    df_master_clean["Audit_Verdict_Group"] = (
        df_master_clean["Audit_Verdict"].apply(categorize_audit_verdict)
        if "Audit_Verdict" in df_master_clean.columns
        else "KOLOM TIDAK DITEMUKAN"
    )

if df_atp_raw.empty:
    df_atp_clean = pd.DataFrame()
else:
    df_atp_clean = df_atp_raw.copy()
    df_atp_clean["_event_date"] = extract_atp_event_date(df_atp_clean)
    df_atp_clean["Event_Type_Clean"] = (
        df_atp_clean["Event_Type"].astype(str).str.strip().str.upper()
        if "Event_Type" in df_atp_clean.columns
        else "UNKNOWN"
    )


# ==============================================================================
# FILTER & PENCARIAN + KALENDER
# ==============================================================================
st.subheader("Filter & Pencarian")
col_f1, col_f2, col_f3 = st.columns([2, 2, 1.3])

with col_f1:
    validator_list = (
        sorted(
            [
                v
                for v in df_sa_all["Email_Validator"]
                .dropna()
                .astype(str)
                .str.strip()
                .unique()
                if v
            ]
        )
        if not df_sa_all.empty
        else []
    )
    selected_validators = st.multiselect(
        "Pilih / Cari Validator:",
        options=validator_list,
        placeholder="Semua Validator...",
    )

with col_f2:
    search_query = st.text_input(
        "Cari System Key atau SMP ID:",
        placeholder="Ketik System Key atau SMP ID...",
    ).strip().lower()

with col_f3:
    selected_items = st.multiselect(
        "Item Validasi:",
        options=["SA Tower", "SA Ground"],
        default=["SA Tower", "SA Ground"],
    )

valid_dates = []
if not df_sa_all.empty and "_activity_date" in df_sa_all.columns:
    valid_dates.extend(df_sa_all["_activity_date"].dropna().dt.date.tolist())
if not df_atp_clean.empty and "_event_date" in df_atp_clean.columns:
    valid_dates.extend(df_atp_clean["_event_date"].dropna().dt.date.tolist())

date_range_selected = None
if valid_dates:
    min_d, max_d = min(valid_dates), max(valid_dates)
    if "date_range" not in st.session_state:
        st.session_state["date_range"] = (min_d, max_d)

    c_cal, c_b1, c_b2, c_b3 = st.columns(
        [2.4, 0.8, 0.8, 0.8], vertical_alignment="bottom"
    )
    with c_cal:
        picked = st.date_input(
            "Rentang Tanggal (Kalender):",
            value=st.session_state["date_range"],
            min_value=min_d,
            max_value=max_d,
            format="DD/MM/YYYY",
        )
        if isinstance(picked, (list, tuple)) and len(picked) == 2:
            date_range_selected = (picked[0], picked[1])
            st.session_state["date_range"] = date_range_selected
        elif isinstance(picked, (list, tuple)) and len(picked) == 1:
            date_range_selected = (picked[0], picked[0])
        else:
            date_range_selected = (picked, picked)

    with c_b1:
        if st.button("7 Hari", use_container_width=True):
            st.session_state["date_range"] = (max(min_d, max_d - timedelta(days=6)), max_d)
            st.rerun()

    with c_b2:
        if st.button("30 Hari", use_container_width=True):
            st.session_state["date_range"] = (max(min_d, max_d - timedelta(days=29)), max_d)
            st.rerun()

    with c_b3:
        if st.button("Semua", use_container_width=True):
            st.session_state["date_range"] = (min_d, max_d)
            st.rerun()


# ==============================================================================
# TERAPKAN FILTER KE 3 DATAFRAME
# ==============================================================================
df_sa_filtered = df_sa_all.copy()
if not df_sa_filtered.empty:
    if date_range_selected:
        s_dt, e_dt = pd.Timestamp(date_range_selected[0]), pd.Timestamp(
            date_range_selected[1]
        )
        df_sa_filtered = df_sa_filtered[
            df_sa_filtered["_activity_date"].notna()
            & (df_sa_filtered["_activity_date"] >= s_dt)
            & (df_sa_filtered["_activity_date"] <= e_dt)
        ]
    if selected_validators:
        df_sa_filtered = df_sa_filtered[
            df_sa_filtered["Email_Validator"]
            .astype(str)
            .str.strip()
            .isin(selected_validators)
        ]
    if selected_items:
        df_sa_filtered = df_sa_filtered[
            df_sa_filtered["Item_Kategori"].isin(selected_items)
        ]
    if search_query:
        s_key = (
            df_sa_filtered["System_Key"].astype(str).str.lower()
            if "System_Key" in df_sa_filtered.columns
            else pd.Series("", index=df_sa_filtered.index)
        )
        smp = (
            df_sa_filtered["SMP_ID"].astype(str).str.lower()
            if "SMP_ID" in df_sa_filtered.columns
            else pd.Series("", index=df_sa_filtered.index)
        )
        df_sa_filtered = df_sa_filtered[
            s_key.str.contains(search_query, na=False)
            | smp.str.contains(search_query, na=False)
        ]

    df_log_view = (
        df_sa_filtered.dropna(subset=["_ts"])
        .sort_values("_ts", ascending=True)
        .drop_duplicates(
            subset=["Email_Validator", "Site_ID", "Item_Kategori"], keep="last"
        )
        .sort_values("_ts", ascending=False)
        .drop(columns=["_ts", "_activity_date"], errors="ignore")
    )
else:
    df_log_view = pd.DataFrame()

df_master_view = df_master_clean.copy()
if not df_master_view.empty:
    if search_query:
        m_skey = (
            df_master_view["System_Key"].astype(str).str.lower()
            if "System_Key" in df_master_view.columns
            else pd.Series("", index=df_master_view.index)
        )
        m_smp = (
            df_master_view["SMP_ID"].astype(str).str.lower()
            if "SMP_ID" in df_master_view.columns
            else pd.Series("", index=df_master_view.index)
        )
        df_master_view = df_master_view[
            m_skey.str.contains(search_query, na=False)
            | m_smp.str.contains(search_query, na=False)
        ]
    elif selected_validators and not df_log_view.empty:
        related_keys = (
            set(df_log_view["System_Key"].astype(str).str.strip())
            if "System_Key" in df_log_view.columns
            else set()
        )
        related_smps = (
            set(df_log_view["SMP_ID"].astype(str).str.strip())
            if "SMP_ID" in df_log_view.columns
            else set()
        )
        cond_key = (
            df_master_view["System_Key"].astype(str).str.strip().isin(related_keys)
            if "System_Key" in df_master_view.columns
            else False
        )
        cond_smp = (
            df_master_view["SMP_ID"].astype(str).str.strip().isin(related_smps)
            if "SMP_ID" in df_master_view.columns
            else False
        )
        df_master_view = df_master_view[cond_key | cond_smp]

df_atp_view = df_atp_clean.copy()
if not df_atp_view.empty:
    if date_range_selected:
        s_dt, e_dt = pd.Timestamp(date_range_selected[0]), pd.Timestamp(
            date_range_selected[1]
        )
        df_atp_view = df_atp_view[
            df_atp_view["_event_date"].notna()
            & (df_atp_view["_event_date"] >= s_dt)
            & (df_atp_view["_event_date"] <= e_dt)
        ]
    if search_query:
        a_skey = (
            df_atp_view["System_Key"].astype(str).str.lower()
            if "System_Key" in df_atp_view.columns
            else pd.Series("", index=df_atp_view.index)
        )
        a_smp = (
            df_atp_view["SMP_ID"].astype(str).str.lower()
            if "SMP_ID" in df_atp_view.columns
            else pd.Series("", index=df_atp_view.index)
        )
        df_atp_view = df_atp_view[
            a_skey.str.contains(search_query, na=False)
            | a_smp.str.contains(search_query, na=False)
        ]


# ==============================================================================
# TOMBOL PILIHAN TAB (GRAFIK BAR & TABEL NYATU PER SHEET)
# ==============================================================================
st.divider()

if "active_tab" not in st.session_state:
    st.session_state["active_tab"] = "log"

sw1, sw2, sw3, sw4 = st.columns([1.3, 1.3, 1.3, 1.0], vertical_alignment="center")

with sw1:
    if st.button(
        f"Log Aktivitas ({len(df_log_view)})",
        type="primary" if st.session_state["active_tab"] == "log" else "secondary",
        use_container_width=True,
    ):
        st.session_state["active_tab"] = "log"
        st.rerun()

with sw2:
    if st.button(
        f"Master Validasi ({len(df_master_view)})",
        type="primary" if st.session_state["active_tab"] == "master" else "secondary",
        use_container_width=True,
    ):
        st.session_state["active_tab"] = "master"
        st.rerun()

with sw3:
    if st.button(
        f"Riwayat ATP ({len(df_atp_view)})",
        type="primary" if st.session_state["active_tab"] == "atp" else "secondary",
        use_container_width=True,
    ):
        st.session_state["active_tab"] = "atp"
        st.rerun()

with sw4:
    limit_rows = st.selectbox(
        "Baris:",
        options=[10, 15, 25, 50],
        index=1,
        label_visibility="collapsed",
    )

# --- 1. TAB LOG AKTIVITAS (Log_Daily_Activity) ---
if st.session_state["active_tab"] == "log":
    st.subheader(f"Log Aktivitas Terbaru ({TAB_LOG})")

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Total Record Terbaru", len(df_log_view))
    m2.metric(
        "Total Site Unik",
        df_log_view["Site_ID"].nunique() if not df_log_view.empty else 0,
    )
    m3.metric(
        "SA Tower",
        int((df_log_view["Item_Kategori"] == "SA Tower").sum())
        if not df_log_view.empty
        else 0,
    )
    m4.metric(
        "SA Ground",
        int((df_log_view["Item_Kategori"] == "SA Ground").sum())
        if not df_log_view.empty
        else 0,
    )

    c_g1, c_g2 = st.columns(2)
    with c_g1:
        st.caption(f"Log per Status Validasi ({TAB_LOG})")
        if not df_log_view.empty and "Status_Validasi" in df_log_view.columns:
            s_cnt = df_log_view["Status_Validasi"].value_counts().reset_index()
            s_cnt.columns = ["Status", "Jumlah"]
            fig_log_1 = px.bar(
                s_cnt,
                x="Jumlah",
                y="Status",
                orientation="h",
                color="Status",
                color_discrete_sequence=[
                    "#005A9C",
                    "#1B365D",
                    "#16a34a",
                    "#dc2626",
                    "#f59e0b",
                ],
            )
            fig_log_1.update_layout(
                height=190,
                showlegend=False,
                margin=dict(l=5, r=10, t=5, b=5),
                plot_bgcolor="white",
            )
            st.plotly_chart(
                fig_log_1,
                use_container_width=True,
                config={"staticPlot": True, "displayModeBar": False},
            )
        else:
            st.info("Belum ada data status validasi.")

    with c_g2:
        st.caption(f"Log per Item Validasi ({TAB_LOG})")
        if not df_log_view.empty and "Item_Kategori" in df_log_view.columns:
            i_cnt = df_log_view["Item_Kategori"].value_counts().reset_index()
            i_cnt.columns = ["Item", "Jumlah"]
            fig_log_2 = px.bar(
                i_cnt,
                x="Item",
                y="Jumlah",
                color="Item",
                color_discrete_sequence=["#1B365D", "#1E73BE", "#005A9C"],
            )
            fig_log_2.update_layout(
                height=190,
                showlegend=False,
                margin=dict(l=5, r=10, t=5, b=5),
                plot_bgcolor="white",
            )
            st.plotly_chart(
                fig_log_2,
                use_container_width=True,
                config={"staticPlot": True, "displayModeBar": False},
            )
        else:
            st.info("Belum ada data item validasi.")

    render_row_clickable_badge_table(
        df_log_view,
        columns=[
            "Log_ID",
            "Timestamp",
            "Tgl",
            "Email_Validator",
            "Region",
            "System_Key",
            "SMP_ID",
            "Site_ID",
            "Item_Kategori",
            "Item_Validasi",
            "Status_Validasi",
            "Catatan_Revisi",
        ],
        badge_cols={"Item_Kategori", "Status_Validasi"},
        max_rows=limit_rows,
        component_key="tbl_log",
    )

# --- 2. TAB MASTER VALIDASI (Master_Validasi_Site) ---
elif st.session_state["active_tab"] == "master":
    st.subheader(f"Status Validasi Site & Audit Verdict ({TAB_MASTER})")

    fs_counts = (
        df_master_view["Final_Status_Group"].value_counts()
        if not df_master_view.empty
        else pd.Series(dtype=int)
    )
    av_counts = (
        df_master_view["Audit_Verdict_Group"].value_counts()
        if not df_master_view.empty
        else pd.Series(dtype=int)
    )

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("READY TO SUBMIT ATP", int(fs_counts.get("READY TO SUBMIT ATP", 0)))
    k2.metric("HOLD - NEED REVISION", int(fs_counts.get("HOLD - NEED REVISION", 0)))
    k3.metric("COMPLIANT", int(av_counts.get("COMPLIANT", 0)))
    k4.metric("LEGACY / PRE-QC", int(av_counts.get("LEGACY / PRE-QC GATE", 0)))

    c_m1, c_m2 = st.columns(2)
    with c_m1:
        st.caption(f"Site per Final Status ({TAB_MASTER})")
        if not df_master_view.empty and "Final_Status_Group" in df_master_view.columns:
            fs_df = fs_counts.reset_index()
            fs_df.columns = ["Final_Status", "Jumlah"]
            fig_m1 = px.bar(
                fs_df,
                x="Jumlah",
                y="Final_Status",
                orientation="h",
                color="Final_Status",
                color_discrete_sequence=["#16a34a", "#dc2626", "#f59e0b", "#005A9C"],
            )
            fig_m1.update_layout(
                height=190,
                showlegend=False,
                margin=dict(l=5, r=10, t=5, b=5),
                plot_bgcolor="white",
            )
            st.plotly_chart(
                fig_m1,
                use_container_width=True,
                config={"staticPlot": True, "displayModeBar": False},
            )
        else:
            st.info("Belum ada data Final Status.")

    with c_m2:
        st.caption(f"Site per Audit Verdict ({TAB_MASTER})")
        if not df_master_view.empty and "Audit_Verdict_Group" in df_master_view.columns:
            av_df = av_counts.reset_index()
            av_df.columns = ["Audit_Verdict", "Jumlah"]
            fig_m2 = px.bar(
                av_df,
                x="Jumlah",
                y="Audit_Verdict",
                orientation="h",
                color="Audit_Verdict",
                color_discrete_sequence=["#16a34a", "#dc2626", "#64748b", "#005A9C"],
            )
            fig_m2.update_layout(
                height=190,
                showlegend=False,
                margin=dict(l=5, r=10, t=5, b=5),
                plot_bgcolor="white",
            )
            st.plotly_chart(
                fig_m2,
                use_container_width=True,
                config={"staticPlot": True, "displayModeBar": False},
            )
        else:
            st.info("Belum ada data Audit Verdict.")

    cf1, cf2 = st.columns(2)
    with cf1:
        filter_fs = st.multiselect(
            "Filter Final Status:",
            options=["HOLD - NEED REVISION", "INCOMPLETE", "READY TO SUBMIT ATP"],
            placeholder="Semua kategori Final Status...",
        )
    with cf2:
        filter_av = st.multiselect(
            "Filter Audit Verdict:",
            options=["COMPLIANT", "LEGACY / PRE-QC GATE", "Not Submitted Yet"],
            placeholder="Semua kategori Audit Verdict...",
        )

    df_master_table = df_master_view.copy()
    if not df_master_table.empty:
        if filter_fs:
            df_master_table = df_master_table[
                df_master_table["Final_Status_Group"].isin(filter_fs)
            ]
        if filter_av:
            df_master_table = df_master_table[
                df_master_table["Audit_Verdict_Group"].isin(filter_av)
            ]

    render_row_clickable_badge_table(
        df_master_table,
        columns=[
            "Region",
            "Project_Phase",
            "System_Key",
            "SMP_ID",
            "Site_ID",
            "Site_Name",
            "01_Review_SA_Ground",
            "02_Review_SA_Tower",
            "Final_Status_Group",
            "Final_Status",
            "Last_Validator_Email",
            "Audit_Verdict_Group",
        ],
        badge_cols={
            "01_Review_SA_Ground",
            "02_Review_SA_Tower",
            "Final_Status_Group",
            "Final_Status",
            "Audit_Verdict_Group",
        },
        max_rows=limit_rows,
        component_key="tbl_master",
    )

# --- 3. TAB RIWAYAT ATP (Log_ATP_History) ---
else:
    st.subheader(f"Riwayat ATP ({TAB_ATP})")

    atp_counts = (
        df_atp_view["Event_Type_Clean"].value_counts()
        if not df_atp_view.empty
        else pd.Series(dtype=int)
    )
    a1, a2, a3 = st.columns(3)
    a1.metric("Total Event ATP", len(df_atp_view))
    a2.metric("Approved", int(atp_counts.get("APPROVED", 0)))
    a3.metric("Lainnya", int(len(df_atp_view) - atp_counts.get("APPROVED", 0)))

    c_a1, c_a2 = st.columns(2)
    with c_a1:
        st.caption(f"Event per Jenis Event ({TAB_ATP})")
        if not df_atp_view.empty and "Event_Type_Clean" in df_atp_view.columns:
            ev_df = atp_counts.reset_index()
            ev_df.columns = ["Event_Type", "Jumlah"]
            fig_a1 = px.bar(
                ev_df,
                x="Event_Type",
                y="Jumlah",
                color="Event_Type",
                color_discrete_sequence=["#16a34a", "#005A9C", "#dc2626", "#f59e0b"],
            )
            fig_a1.update_layout(
                height=190,
                showlegend=False,
                margin=dict(l=5, r=10, t=5, b=5),
                plot_bgcolor="white",
            )
            st.plotly_chart(
                fig_a1,
                use_container_width=True,
                config={"staticPlot": True, "displayModeBar": False},
            )
        else:
            st.info("Belum ada data Event Type ATP.")

    with c_a2:
        st.caption(f"Event per Status ATP ({TAB_ATP})")
        if not df_atp_view.empty and "Status_ATP" in df_atp_view.columns:
            st_df = df_atp_view["Status_ATP"].value_counts().reset_index()
            st_df.columns = ["Status_ATP", "Jumlah"]
            fig_a2 = px.bar(
                st_df,
                x="Jumlah",
                y="Status_ATP",
                orientation="h",
                color="Status_ATP",
                color_discrete_sequence=["#005A9C", "#1B365D", "#16a34a", "#dc2626"],
            )
            fig_a2.update_layout(
                height=190,
                showlegend=False,
                margin=dict(l=5, r=10, t=5, b=5),
                plot_bgcolor="white",
            )
            st.plotly_chart(
                fig_a2,
                use_container_width=True,
                config={"staticPlot": True, "displayModeBar": False},
            )
        else:
            st.info("Belum ada data Status ATP.")

    render_row_clickable_badge_table(
        df_atp_view,
        columns=[
            "Timestamp",
            "System_Key",
            "SMP_ID",
            "Site_ID",
            "Actual_Submit_Nokia",
            "Actual_Approved_Nokia",
            "Status_ATP",
            "Event_Type",
        ],
        badge_cols={"Status_ATP", "Event_Type"},
        max_rows=limit_rows,
        component_key="tbl_atp",
    )


# ==============================================================================
# TRIGGER POP-UP MODAL SAAT BARIS DI TABEL DIKLIK
# ==============================================================================
open_modal_payload = st.session_state.pop("_open_site_modal", None)
if isinstance(open_modal_payload, dict):
    show_site_detail_modal(
        open_modal_payload, df_master_clean, df_sa_all, df_atp_clean
    )
