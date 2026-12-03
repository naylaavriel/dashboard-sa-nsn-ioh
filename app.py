from __future__ import annotations

from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

# ==============================================================================
# KONFIGURASI HALAMAN & KOMPONEN ZERO-RELOAD
# ==============================================================================
st.set_page_config(
    page_title="Dashboard PIC Pusat | NSN - IOH",
    page_icon="",
    layout="wide",
    initial_sidebar_state="collapsed",
)

_COMPONENT_DIR = Path(__file__).parent / "row_click_component"
if (_COMPONENT_DIR / "index.html").exists():
    _row_click_comp = components.declare_component("row_click_comp", path=str(_COMPONENT_DIR))
else:
    _row_click_comp = None

CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Plus Jakarta Sans', sans-serif;
}

.block-container {
    padding-top: 1.0rem !important;
    padding-bottom: 2.0rem !important;
    max-width: 98% !important;
}

/* Hero Banner Khas */
.nsn-hero {
    background: linear-gradient(120deg, #0b3b6e 0%, #125699 65%, #196ec2 100%);
    color: #ffffff;
    padding: 14px 20px;
    border-radius: 12px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    margin-bottom: 10px;
    box-shadow: 0 4px 14px rgba(11, 59, 110, 0.14);
}
.nsn-hero-title {
    font-size: 1.12rem;
    font-weight: 800;
    letter-spacing: -0.01em;
    margin: 0;
}
.nsn-hero-sub {
    font-size: 0.78rem;
    opacity: 0.88;
    margin-top: 2px;
}
.nsn-scope-chip {
    background: rgba(255, 255, 255, 0.16);
    border: 1px solid rgba(255, 255, 255, 0.28);
    padding: 5px 12px;
    border-radius: 999px;
    font-size: 0.78rem;
    font-weight: 700;
    white-space: nowrap;
}

/* Metric Cards Kompak */
.kpi-card {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 10px;
    padding: 11px 14px;
    height: 100%;
    transition: border-color 0.15s ease, transform 0.15s ease;
}
.kpi-card:hover {
    border-color: #cbd5e1;
}
.kpi-card.kpi-alert {
    border-color: #fecaca;
    background: #fffafa;
}
.kpi-top {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 6px;
}
.kpi-label {
    font-size: 0.70rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: #64748b;
}
.kpi-chip {
    font-size: 0.68rem;
    font-weight: 700;
    padding: 2px 7px;
    border-radius: 999px;
    background: #eff6ff;
    color: #1d4ed8;
}
.kpi-chip.alert {
    background: #fee2e2;
    color: #b91c1c;
}
.kpi-val {
    font-size: 1.45rem;
    font-weight: 800;
    color: #0f172a;
    line-height: 1.2;
    margin: 4px 0 2px 0;
}
.kpi-val.alert {
    color: #dc2626;
}
.kpi-sub {
    font-size: 0.73rem;
    color: #64748b;
}
.kpi-bar-track {
    width: 100%;
    height: 5px;
    background: #e2e8f0;
    border-radius: 999px;
    overflow: hidden;
    margin-top: 7px;
}
.kpi-bar-fill {
    height: 100%;
    background: #0284c7;
    border-radius: 999px;
}

/* Chart Wrapper */
.chart-box {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 10px;
    padding: 10px 12px 4px 12px;
    margin-bottom: 10px;
}
.chart-title {
    font-size: 0.84rem;
    font-weight: 700;
    color: #0f172a;
    margin: 0;
}
.chart-caption {
    font-size: 0.72rem;
    color: #64748b;
    margin-bottom: 4px;
}

/* Tabel Klik-Baris */
.table-shell {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 10px;
    overflow-x: auto;
}
.nsn-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 0.81rem;
}
.nsn-table thead th {
    background: #f8fafc;
    color: #475569;
    font-size: 0.71rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.03em;
    padding: 9px 12px;
    text-align: left;
    border-bottom: 1px solid #e2e8f0;
    white-space: nowrap;
}
.nsn-table tbody tr.clickable-row {
    cursor: pointer;
    border-bottom: 1px solid #f1f5f9;
    transition: background-color 0.12s ease;
}
.nsn-table tbody tr.clickable-row:hover {
    background-color: #f0f7ff;
}
.nsn-table tbody td {
    padding: 8px 12px;
    vertical-align: middle;
    color: #1e293b;
}
.cell-primary {
    font-weight: 700;
    color: #0f172a;
    font-size: 0.82rem;
}
.cell-secondary {
    font-size: 0.72rem;
    color: #64748b;
    margin-top: 1px;
}

/* Pill Badges */
.pill {
    display: inline-block;
    padding: 2px 9px;
    border-radius: 999px;
    font-size: 0.70rem;
    font-weight: 700;
    letter-spacing: 0.02em;
    white-space: nowrap;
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
.pill-warn {
    background: #fef3c7;
    color: #b45309;
    border: 1px solid #fde68a;
}
.pill-info {
    background: #dbeafe;
    color: #1d4ed8;
    border: 1px solid #bfdbfe;
}
.pill-neutral {
    background: #f1f5f9;
    color: #475569;
    border: 1px solid #e2e8f0;
}

/* Rapikan tombol Streamlit */
div.stButton > button {
    border-radius: 8px;
    font-weight: 600;
    padding-top: 0.32rem;
    padding-bottom: 0.32rem;
}
.block-container {
    padding-top: 2.8rem !important;
    padding-bottom: 2.0rem !important;
    max-width: 98% !important;
}

.nsn-hero {
    background: linear-gradient(120deg, #0b3b6e 0%, #125699 65%, #196ec2 100%);
    color: #ffffff;
    padding: 16px 20px;
    border-radius: 12px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    margin-top: 4px;
    margin-bottom: 10px;
    box-shadow: 0 4px 14px rgba(11, 59, 110, 0.14);
}

.nsn-hero-title {
    font-size: 1.12rem;
    font-weight: 800;
    line-height: 1.35;
    letter-spacing: -0.01em;
    margin: 0;
}
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


# ==============================================================================
# HELPER DATA & FORMAT
# ==============================================================================
def get_col(df: pd.DataFrame, candidates: list[str], default: Any = "") -> pd.Series:
    for col in candidates:
        if col in df.columns:
            return df[col]
    return pd.Series([default] * len(df), index=df.index)


def badge_html(text: str) -> str:
    val = str(text or "").strip()
    low = val.lower()
    if not val or val in {"-", "nan", "none"}:
        return '<span class="pill pill-neutral">-</span>'

    if any(k in low for k in ["approved", "ok", "compliant", "complete", "valid", "done"]):
        cls = "pill-ok"
    elif any(k in low for k in ["reject", "revisi", "violation", "bypass", "error", "failed"]):
        cls = "pill-bad"
    elif any(k in low for k in ["progress", "review", "pending", "warning", "open", "sa "]):
        cls = "pill-warn"
    else:
        cls = "pill-info"
    return f'<span class="pill {cls}">{val}</span>'


def make_sample_data() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Fallback data simulasi jika fungsi load Google Sheets belum dihubungkan."""
    today = date.today()
    df_log = pd.DataFrame(
        [
            {
                "Timestamp": f"{today - timedelta(days=i)} 14:2{i % 10}:00",
                "Email_Validator": ["aditya@gmail.com", "citra.dewi@gmail.com", "andi.pratama@gmail.com"][i % 3],
                "Region": ["CENTRAL JAVA", "JABO", "EAST JAVA", "SUMATRA"][i % 4],
                "System_Key": f"CP26015NOKIA00{4700 + i}",
                "SMP_ID": f"SMP-WO-108{7300 + i}",
                "Site_ID": f"15BTL00{50 + (i % 40)}",
                "Site_Name": f"SITE_NSN_{100 + (i % 40)}",
                "Item_Kategori": "SA Ground" if i % 2 == 0 else "SA Tower",
                "Item_Validasi": "01. Review SA (Ground)" if i % 2 == 0 else "02. Review SA (Tower)",
                "Status_Validasi": "REJECTED" if i % 5 == 0 else "APPROVED",
                "Catatan_Revisi": "Perlu update foto grounding & label" if i % 5 == 0 else "-",
            }
            for i in range(60)
        ]
    )

    df_master = pd.DataFrame(
        [
            {
                "Site_ID": f"15BTL00{50 + i}",
                "Site_Name": f"SITE_NSN_{100 + i}",
                "System_Key": f"CP26015NOKIA00{4700 + i}",
                "SMP_ID": f"SMP-WO-108{7300 + i}",
                "Region": ["CENTRAL JAVA", "JABO", "EAST JAVA", "SUMATRA"][i % 4],
                "PIC_Validator": ["aditya@gmail.com", "citra.dewi@gmail.com", "andi.pratama@gmail.com"][i % 3],
                "Status_Validasi": ["COMPLIANT", "VIOLATION - ILLEGAL BYPASS", "IN PROGRESS"][i % 3],
                "Status_ATP": ["04. ATP Approved", "03. ATP On Review", "02. ATP Reject"][i % 3],
                "Reject_Count": i % 3,
                "Updated_At": f"{today - timedelta(days=i % 14)}",
            }
            for i in range(35)
        ]
    )

    df_atp = pd.DataFrame(
        [
            {
                "Timestamp": f"{today - timedelta(days=i % 20)} 10:{10 + (i % 45):02d}:00",
                "Site_ID": f"15BTL00{50 + (i % 35)}",
                "Site_Name": f"SITE_NSN_{100 + (i % 35)}",
                "System_Key": f"CP26015NOKIA00{4700 + (i % 35)}",
                "SMP_ID": f"SMP-WO-108{7300 + (i % 35)}",
                "Region": ["CENTRAL JAVA", "JABO", "EAST JAVA", "SUMATRA"][i % 4],
                "Event_Type": ["Submit", "Approved", "Reject"][i % 3],
                "Status_ATP": ["03. ATP On Review", "04. ATP Approved", "02. ATP Reject"][i % 3],
                "PIC_Validator": ["aditya@gmail.com", "citra.dewi@gmail.com", "andi.pratama@gmail.com"][i % 3],
                "Catatan": "Menunggu verifikasi dokumen ATP" if i % 3 != 1 else "Lengkap sesuai checklist",
            }
            for i in range(45)
        ]
    )
    return df_log, df_master, df_atp


# Ganti fungsi ini dengan loader Google Sheets milikmu sendiri
@st.cache_data(ttl=120)
def load_sheets_data() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    return make_sample_data()


def apply_global_filters(
    df: pd.DataFrame,
    region_val: str,
    validator_val: str,
    keyword_val: str,
    start_dt: date | None,
    end_dt: date | None,
) -> pd.DataFrame:
    if df.empty:
        return df.copy()

    out = df.copy()
    region_s = get_col(out, ["Region", "region"], "").astype(str)
    validator_s = get_col(out, ["Email_Validator", "PIC_Validator", "Validator", "validator"], "").astype(str)
    sys_key_s = get_col(out, ["System_Key", "system_key"], "").astype(str)
    smp_id_s = get_col(out, ["SMP_ID", "smp_id"], "").astype(str)
    site_id_s = get_col(out, ["Site_ID", "site_id"], "").astype(str)
    site_name_s = get_col(out, ["Site_Name", "site_name"], "").astype(str)

    if region_val and region_val != "Semua Region":
        out = out[region_s.str.strip().str.upper() == region_val.strip().upper()]

    if validator_val and validator_val != "Semua Validator":
        out = out[validator_s.str.strip().str.lower() == validator_val.strip().lower()]

    if keyword_val and keyword_val.strip():
        q = keyword_val.strip().lower()
        mask = (
            sys_key_s.loc[out.index].str.lower().str.contains(q, na=False)
            | smp_id_s.loc[out.index].str.lower().str.contains(q, na=False)
            | site_id_s.loc[out.index].str.lower().str.contains(q, na=False)
            | site_name_s.loc[out.index].str.lower().str.contains(q, na=False)
        )
        out = out[mask]

    date_col = next(
        (c for c in ["Timestamp", "timestamp", "Tanggal", "Updated_At", "Aksi_SA_Pertama"] if c in out.columns),
        None,
    )
    if date_col and start_dt and end_dt:
        parsed = pd.to_datetime(out[date_col], errors="coerce").dt.date
        valid_mask = parsed.notna()
        in_range = (parsed >= start_dt) & (parsed <= end_dt)
        out = out[~valid_mask | in_range]

    return out


# ==============================================================================
# KOMPONEN GRAFIS (KARTU METRIK & GRAFIK HORIZONTAL BERSIH)
# ==============================================================================
def render_kpi_cards(cards: list[dict[str, Any]]) -> None:
    cols = st.columns(len(cards))
    for col, c in zip(cols, cards):
        is_alert = bool(c.get("alert", False))
        card_cls = "kpi-card kpi-alert" if is_alert else "kpi-card"
        val_cls = "kpi-val alert" if is_alert else "kpi-val"
        chip_html = ""
        if c.get("chip"):
            chip_cls = "kpi-chip alert" if is_alert else "kpi-chip"
            chip_html = f'<span class="{chip_cls}">{c["chip"]}</span>'

        bar_html = ""
        if c.get("pct") is not None:
            pct_clamped = max(0, min(100, int(c["pct"])))
            bar_html = (
                f'<div class="kpi-bar-track">'
                f'<div class="kpi-bar-fill" style="width:{pct_clamped}%;"></div>'
                f"</div>"
            )

        with col:
            st.markdown(
                f"""
                <div class="{card_cls}">
                    <div class="kpi-top">
                        <span class="kpi-label">{c["label"]}</span>
                        {chip_html}
                    </div>
                    <div class="{val_cls}">{c["value"]}</div>
                    <div class="kpi-sub">{c.get("sub", "")}</div>
                    {bar_html}
                </div>
                """,
                unsafe_allow_html=True,
            )


def render_horizontal_bar(
    title: str,
    caption: str,
    labels: list[str],
    values: list[int],
    colors: list[str],
    height: int = 165,
) -> None:
    if not labels:
        st.markdown(
            f'<div class="chart-box"><div class="chart-title">{title}</div>'
            f'<div class="chart-caption">Tidak ada data untuk filter terpilih.</div></div>',
            unsafe_allow_html=True,
        )
        return

    fig = go.Figure(
        go.Bar(
            y=list(reversed(labels)),
            x=list(reversed(values)),
            orientation="h",
            marker=dict(color=list(reversed(colors)), cornerradius=5),
            text=list(reversed(values)),
            textposition="outside",
            cliponaxis=False,
        )
    )
    fig.update_layout(
        height=height,
        margin=dict(l=10, r=36, t=6, b=20),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        showlegend=False,
        xaxis=dict(showgrid=True, gridcolor="#f1f5f9", zeroline=False, tickfont=dict(size=10, color="#64748b")),
        yaxis=dict(showgrid=False, tickfont=dict(size=11, color="#1e293b")),
    )
    st.markdown(
        f'<div class="chart-box"><div class="chart-title">{title}</div><div class="chart-caption">{caption}</div>',
        unsafe_allow_html=True,
    )
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False, "staticPlot": True})
    st.markdown("</div>", unsafe_allow_html=True)


# ==============================================================================
# MODAL DETAIL ROW (@st.dialog) & TABEL ZERO-RELOAD
# ==============================================================================
@st.dialog("Detail Record Site", width="large")
def show_row_detail_modal(row_data: dict[str, Any], tab_name: str) -> None:
    st.caption(f"Sumber Tab: **{tab_name}**")
    items = list(row_data.items())
    for i in range(0, len(items), 2):
        c1, c2 = st.columns(2)
        k1, v1 = items[i]
        c1.markdown(f"**{k1}**\n\n`{v1}`")
        if i + 1 < len(items):
            k2, v2 = items[i + 1]
            c2.markdown(f"**{k2}**\n\n`{v2}`")
        st.divider()


def render_compact_table_and_modal(df: pd.DataFrame, tab_key: str, tab_label: str) -> None:
    if df.empty:
        st.info("Tidak ada data yang cocok dengan filter saat ini.")
        return

    c_info, c_size, c_dl = st.columns([4, 1.4, 1.6])
    page_size = c_size.selectbox(
        "Baris/hal",
        options=[10, 15, 25, 50],
        index=1,
        key=f"page_size_{tab_key}",
        label_visibility="collapsed",
    )
    page_num = st.session_state.get(f"page_num_{tab_key}", 1)
    total_rows = len(df)
    max_page = max(1, (total_rows + page_size - 1) // page_size)
    page_num = min(page_num, max_page)
    st.session_state[f"page_num_{tab_key}"] = page_num

    start_idx = (page_num - 1) * page_size
    end_idx = min(start_idx + page_size, total_rows)
    page_df = df.iloc[start_idx:end_idx].reset_index(drop=True)

    c_info.markdown(
        f"**Menampilkan {start_idx + 1}–{end_idx}** dari **{total_rows}** data · *Klik baris untuk detail instan*"
    )
    c_dl.download_button(
        label="⬇ Export CSV",
        data=df.to_csv(index=False).encode("utf-8"),
        file_name=f"{tab_key}_{date.today().isoformat()}.csv",
        mime="text/csv",
        key=f"dl_{tab_key}",
        use_container_width=True,
    )

    # Susun kolom gabungan yang rapi sesuai tab
    site_id = get_col(page_df, ["Site_ID", "site_id"], "-")
    site_name = get_col(page_df, ["Site_Name", "site_name"], "")
    sys_key = get_col(page_df, ["System_Key", "system_key"], "-")
    smp_id = get_col(page_df, ["SMP_ID", "smp_id"], "-")
    region = get_col(page_df, ["Region", "region"], "-")

    rows_html: list[str] = []
    for idx, r in page_df.iterrows():
        s_id = str(site_id.iloc[idx] or "-")
        s_nm = str(site_name.iloc[idx] or "")
        site_cell = f'<div class="cell-primary">{s_id}</div>' + (
            f'<div class="cell-secondary">{s_nm}</div>' if s_nm else ""
        )
        key_cell = (
            f'<div class="cell-primary">{sys_key.iloc[idx]}</div>'
            f'<div class="cell-secondary">{smp_id.iloc[idx]}</div>'
        )
        reg_cell = f'<span class="cell-primary">{region.iloc[idx]}</span>'

        if tab_key == "log":
            st_val = str(get_col(page_df, ["Status_Validasi", "Status"], "-").iloc[idx])
            item_cat = str(get_col(page_df, ["Item_Kategori", "Kategori"], "").iloc[idx])
            item_val = str(get_col(page_df, ["Item_Validasi", "Item"], "-").iloc[idx])
            validator = str(get_col(page_df, ["Email_Validator", "PIC_Validator"], "-").iloc[idx])
            ts_val = str(get_col(page_df, ["Timestamp", "Tanggal"], "-").iloc[idx])
            note_val = str(get_col(page_df, ["Catatan_Revisi", "Catatan"], "-").iloc[idx])

            item_cell = (
                f'<div>{badge_html(item_cat)} <span class="cell-primary">{item_val}</span></div>'
                f'<div class="cell-secondary">{ts_val}</div>'
            )
            tds = (
                f"<td>{site_cell}</td>"
                f"<td>{key_cell}</td>"
                f"<td>{reg_cell}</td>"
                f"<td>{item_cell}</td>"
                f"<td>{badge_html(st_val)}</td>"
                f'<td><div class="cell-secondary">{validator}</div><div class="cell-primary">{note_val}</div></td>'
            )
        elif tab_key == "master":
            st_val = str(get_col(page_df, ["Status_Validasi", "Audit_Verdict"], "-").iloc[idx])
            atp_val = str(get_col(page_df, ["Status_ATP", "ATP_Status"], "-").iloc[idx])
            rej_val = str(get_col(page_df, ["Reject_Count", "Reject"], "0").iloc[idx])
            pic_val = str(get_col(page_df, ["PIC_Validator", "Email_Validator"], "-").iloc[idx])
            tds = (
                f"<td>{site_cell}</td>"
                f"<td>{key_cell}</td>"
                f"<td>{reg_cell}</td>"
                f"<td>{badge_html(st_val)}</td>"
                f"<td>{badge_html(atp_val)}</td>"
                f'<td><span class="cell-primary">{rej_val}x</span><div class="cell-secondary">{pic_val}</div></td>'
            )
        else:
            ev_val = str(get_col(page_df, ["Event_Type", "Status_ATP"], "-").iloc[idx])
            st_atp = str(get_col(page_df, ["Status_ATP", "Event_Type"], "-").iloc[idx])
            pic_val = str(get_col(page_df, ["PIC_Validator", "Email_Validator"], "-").iloc[idx])
            ts_val = str(get_col(page_df, ["Timestamp", "Tanggal"], "-").iloc[idx])
            note_val = str(get_col(page_df, ["Catatan", "Catatan_Revisi"], "-").iloc[idx])
            tds = (
                f"<td>{site_cell}</td>"
                f"<td>{key_cell}</td>"
                f"<td>{reg_cell}</td>"
                f"<td>{badge_html(ev_val)} {badge_html(st_atp)}</td>"
                f'<td><div class="cell-primary">{pic_val}</div><div class="cell-secondary">{ts_val}</div></td>'
                f'<td><span class="cell-secondary">{note_val}</span></td>'
            )

        rows_html.append(f'<tr class="clickable-row" data-row-idx="{idx}">{tds}</tr>')

    if tab_key == "log":
        headers = ["Site ID / Nama", "System Key / SMP ID", "Region", "Item Validasi & Waktu", "Status", "Validator & Catatan"]
    elif tab_key == "master":
        headers = ["Site ID / Nama", "System Key / SMP ID", "Region", "Validasi QC", "Status ATP", "Reject & PIC"]
    else:
        headers = ["Site ID / Nama", "System Key / SMP ID", "Region", "Event & Status ATP", "PIC & Waktu", "Catatan"]

    th_html = "".join(f"<th>{h}</th>" for h in headers)
    table_html = (
        f'<div class="table-shell" id="shell_{tab_key}">'
        f'<table class="nsn-table"><thead><tr>{th_html}</tr></thead>'
        f"<tbody>{''.join(rows_html)}</tbody></table></div>"
    )

    # Render tabel + listener klik zero-reload
    if _row_click_comp is not None:
        st.markdown(table_html, unsafe_allow_html=True)
        clicked = _row_click_comp(container_id=f"shell_{tab_key}", row_count=len(page_df), key=f"rc_{tab_key}")
        if isinstance(clicked, dict) and clicked.get("row_idx") is not None:
            r_idx = int(clicked["row_idx"])
            token = clicked.get("token")
            last_token = st.session_state.get(f"last_click_token_{tab_key}")
            if token and token != last_token and 0 <= r_idx < len(page_df):
                st.session_state[f"last_click_token_{tab_key}"] = token
                show_row_detail_modal(page_df.iloc[r_idx].to_dict(), tab_label)
    else:
        # Inline bidirectional fallback jika folder row_click_component belum dibuat
        st.markdown(table_html, unsafe_allow_html=True)
        inline_html = f"""
        <script>
        (function() {{
            const doc = window.parent.document;
            const shell = doc.getElementById("shell_{tab_key}");
            if (!shell) return;
            const rows = shell.querySelectorAll("tbody tr.clickable-row");
            rows.forEach((tr) => {{
                tr.onclick = () => {{
                    const idx = parseInt(tr.getAttribute("data-row-idx"), 10);
                    window.parent.postMessage({{
                        isStreamlitMessage: true,
                        type: "streamlit:setComponentValue",
                        value: {{ row_idx: idx, nonce: Date.now() + "_" + Math.random() }}
                    }}, "*");
                }};
            }});
        }})();
        </script>
        """
        comp_val = components.html(inline_html, height=0)
        if isinstance(comp_val, dict) and comp_val.get("row_idx") is not None:
            r_idx = int(comp_val["row_idx"])
            nonce = comp_val.get("nonce")
            if nonce and nonce != st.session_state.get(f"last_nonce_{tab_key}") and 0 <= r_idx < len(page_df):
                st.session_state[f"last_nonce_{tab_key}"] = nonce
                show_row_detail_modal(page_df.iloc[r_idx].to_dict(), tab_label)

    # Paginasi bawah ringkas
    p1, p2, p3 = st.columns([1.2, 6, 1.2])
    if p1.button("← Prev", key=f"prev_{tab_key}", disabled=(page_num <= 1), use_container_width=True):
        st.session_state[f"page_num_{tab_key}"] = page_num - 1
        st.rerun()
    p2.markdown(
        f"<div style='text-align:center;font-size:0.78rem;color:#64748b;padding-top:6px;'>"
        f"Halaman <b>{page_num}</b> dari <b>{max_page}</b></div>",
        unsafe_allow_html=True,
    )
    if p3.button("Next →", key=f"next_{tab_key}", disabled=(page_num >= max_page), use_container_width=True):
        st.session_state[f"page_num_{tab_key}"] = page_num + 1
        st.rerun()


# ==============================================================================
# MAIN APP
# ==============================================================================
df_log_raw, df_master_raw, df_atp_raw = load_sheets_data()

# Kumpulkan opsi filter unik lintas sheet
all_regions = sorted(
    {
        str(x).strip()
        for df_src in (df_log_raw, df_master_raw, df_atp_raw)
        for x in get_col(df_src, ["Region", "region"], "").dropna().unique()
        if str(x).strip()
    }
)
all_validators = sorted(
    {
        str(x).strip()
        for df_src in (df_log_raw, df_master_raw, df_atp_raw)
        for x in get_col(df_src, ["Email_Validator", "PIC_Validator", "Validator"], "").dropna().unique()
        if str(x).strip()
    }
)

# State tanggal & preset
today = date.today()
if "date_range" not in st.session_state:
    st.session_state.date_range = (today - timedelta(days=30), today)
if "active_tab" not in st.session_state:
    st.session_state.active_tab = "log"

# Hero banner kompak
st.markdown(
    """
    <div class="nsn-hero">
        <div>
            <div class="nsn-hero-title">Dashboard Review Log Activity PIC PUSAT | NSN – IOH</div>
            <div class="nsn-hero-sub">Log_Daily_Activity · Master_Validasi_Site · Log_ATP_History</div>
        </div>
        <div class="nsn-scope-chip">NSN – IOH QC &amp; ATP</div>
    </div>
    """,
    unsafe_allow_html=True,
)

# Filter bar ringkas (2 baris kompak)
f1, f2, f3 = st.columns([1.4, 1.6, 2.0])
sel_region = f1.selectbox("Region", ["Semua Region"] + all_regions, label_visibility="collapsed")
sel_validator = f2.selectbox("Validator", ["Semua Validator"] + all_validators, label_visibility="collapsed")
keyword = f3.text_input(
    "Cari System Key / SMP ID / Site",
    placeholder="Cari System Key, SMP ID, atau Site ID...",
    label_visibility="collapsed",
)

d1, d2, d3, d4 = st.columns([2.2, 0.8, 0.8, 0.8])
picked_dates = d1.date_input(
    "Rentang Tanggal",
    value=st.session_state.date_range,
    label_visibility="collapsed",
)
if isinstance(picked_dates, tuple) and len(picked_dates) == 2:
    st.session_state.date_range = picked_dates

if d2.button("7H", use_container_width=True):
    st.session_state.date_range = (today - timedelta(days=7), today)
    st.rerun()
if d3.button("30H", use_container_width=True):
    st.session_state.date_range = (today - timedelta(days=30), today)
    st.rerun()
if d4.button("Semua", use_container_width=True):
    st.session_state.date_range = (date(2024, 1, 1), today)
    st.rerun()

start_d, end_d = (
    st.session_state.date_range
    if isinstance(st.session_state.date_range, tuple) and len(st.session_state.date_range) == 2
    else (None, None)
)

# Terapkan filter ke 3 tab data
df_log = apply_global_filters(df_log_raw, sel_region, sel_validator, keyword, start_d, end_d)
df_master = apply_global_filters(df_master_raw, sel_region, sel_validator, keyword, start_d, end_d)
df_atp = apply_global_filters(df_atp_raw, sel_region, sel_validator, keyword, start_d, end_d)

# Switcher Tab utama
t1, t2, t3 = st.columns(3)
tabs_meta = [
    ("log", f"Log Aktivitas ({len(df_log)})", t1),
    ("master", f"Master Validasi ({len(df_master)})", t2),
    ("atp", f"Riwayat ATP ({len(df_atp)})", t3),
]
for key, label, col_btn in tabs_meta:
    btn_type = "primary" if st.session_state.active_tab == key else "secondary"
    if col_btn.button(label, key=f"tab_btn_{key}", type=btn_type, use_container_width=True):
        st.session_state.active_tab = key
        st.rerun()

active = st.session_state.active_tab

# ==============================================================================
# KONTEN PER TAB
# ==============================================================================
if active == "log":
    total_rec = len(df_log)
    unique_sites = int(get_col(df_log, ["Site_ID", "site_id"], "").replace("", pd.NA).dropna().nunique())
    status_s = get_col(df_log, ["Status_Validasi", "Status"], "").astype(str).str.upper()
    approved_cnt = int((status_s == "APPROVED").sum())
    rejected_cnt = int((status_s == "REJECTED").sum())
    app_pct = round((approved_cnt / total_rec) * 100) if total_rec else 0

    render_kpi_cards(
        [
            {"label": "Total Record", "value": f"{total_rec:,}", "sub": f"{unique_sites} site unik terfilter", "chip": "LOG"},
            {
                "label": "Approval Rate",
                "value": f"{app_pct}%",
                "sub": f"{approved_cnt} APPROVED dari {total_rec} log",
                "chip": f"{approved_cnt} OK",
                "pct": app_pct,
            },
            {
                "label": "Rejected / Revisi",
                "value": f"{rejected_cnt:,}",
                "sub": "Perlu tindak lanjut revisi",
                "chip": "PERHATIAN" if rejected_cnt > 0 else "AMAN",
                "alert": rejected_cnt > 0,
            },
            {
                "label": "Site Unik",
                "value": f"{unique_sites:,}",
                "sub": "Cakupan site pada periode aktif",
                "chip": "SCOPE",
            },
        ]
    )

    ch1, ch2 = st.columns(2)
    with ch1:
        st_counts = status_s[status_s != ""].value_counts()
        s_labels = list(st_counts.index)
        s_vals = [int(v) for v in st_counts.values]
        s_cols = [
            "#16a34a" if "APPROV" in k or "OK" in k else "#dc2626" if "REJECT" in k or "REV" in k else "#0284c7"
            for k in s_labels
        ]
        render_horizontal_bar("Status Validasi Log", "Distribusi status pada Log_Daily_Activity", s_labels, s_vals, s_cols)

    with ch2:
        item_s = get_col(df_log, ["Item_Kategori", "Item_Validasi", "Kategori"], "").astype(str)
        it_counts = item_s[item_s.str.strip() != ""].value_counts().head(6)
        i_labels = list(it_counts.index)
        i_vals = [int(v) for v in it_counts.values]
        i_cols = ["#0b3b6e", "#0284c7", "#0d9488", "#4f46e5", "#d97706", "#64748b"][: len(i_labels)]
        render_horizontal_bar("Distribusi Item Validasi", "Top item/kategori pada log terpilih", i_labels, i_vals, i_cols)

    render_compact_table_and_modal(df_log, "log", "Log_Daily_Activity")

elif active == "master":
    total_m = len(df_master)
    m_status = get_col(df_master, ["Status_Validasi", "Audit_Verdict"], "").astype(str)
    compliant_cnt = int(m_status.str.upper().str.contains("COMPLIANT|APPROVED|OK").sum())
    violation_cnt = int(m_status.str.upper().str.contains("VIOLATION|BYPASS|REJECT").sum())
    rej_num = pd.to_numeric(get_col(df_master, ["Reject_Count", "Reject"], 0), errors="coerce").fillna(0)
    repeat_rej_cnt = int((rej_num >= 1).sum())
    comp_pct = round((compliant_cnt / total_m) * 100) if total_m else 0

    render_kpi_cards(
        [
            {"label": "Master Site", "value": f"{total_m:,}", "sub": "Total site pada Master_Validasi_Site", "chip": "MASTER"},
            {
                "label": "Compliant QC",
                "value": f"{comp_pct}%",
                "sub": f"{compliant_cnt} dari {total_m} site compliant",
                "chip": f"{compliant_cnt} OK",
                "pct": comp_pct,
            },
            {
                "label": "Pelanggaran / Bypass",
                "value": f"{violation_cnt:,}",
                "sub": "Prioritas audit & klarifikasi",
                "chip": "KRITIS" if violation_cnt > 0 else "AMAN",
                "alert": violation_cnt > 0,
            },
            {
                "label": "Repeat Reject (≥1x)",
                "value": f"{repeat_rej_cnt:,}",
                "sub": "Site mengalami reject berulang",
                "chip": "WATCHLIST",
                "alert": repeat_rej_cnt > 0,
            },
        ]
    )

    ch1, ch2 = st.columns(2)
    with ch1:
        vc = m_status[m_status.str.strip() != ""].value_counts().head(6)
        v_labels = list(vc.index)
        v_vals = [int(v) for v in vc.values]
        v_cols = [
            "#16a34a" if any(t in k.upper() for t in ["COMPLIANT", "OK", "APPROV"])
            else "#dc2626" if any(t in k.upper() for t in ["VIOLATION", "BYPASS", "REJECT"])
            else "#d97706"
            for k in v_labels
        ]
        render_horizontal_bar("Ringkasan Validasi Site", "Sebaran status validasi master", v_labels, v_vals, v_cols)

    with ch2:
        atp_s = get_col(df_master, ["Status_ATP", "ATP_Status"], "").astype(str)
        ac = atp_s[atp_s.str.strip() != ""].value_counts().head(6)
        a_labels = list(ac.index)
        a_vals = [int(v) for v in ac.values]
        a_cols = [
            "#16a34a" if "APPROV" in k.upper()
            else "#dc2626" if "REJECT" in k.upper()
            else "#2563eb"
            for k in a_labels
        ]
        render_horizontal_bar("Sebaran Status ATP", "Posisi tahap ATP per site", a_labels, a_vals, a_cols)

    render_compact_table_and_modal(df_master, "master", "Master_Validasi_Site")

else:
    total_a = len(df_atp)
    ev_s = get_col(df_atp, ["Event_Type", "Status_ATP"], "").astype(str).str.upper()
    sub_cnt = int(ev_s.str.contains("SUBMIT").sum())
    app_atp_cnt = int(ev_s.str.contains("APPROV").sum())
    rej_atp_cnt = int(ev_s.str.contains("REJECT").sum())
    rate_atp = round((app_atp_cnt / total_a) * 100) if total_a else 0

    render_kpi_cards(
        [
            {"label": "Total Event ATP", "value": f"{total_a:,}", "sub": "Riwayat aktivitas Log_ATP_History", "chip": "ATP"},
            {"label": "Submit ATP", "value": f"{sub_cnt:,}", "sub": "Pengajuan dokumen/event ATP", "chip": "SUBMIT"},
            {
                "label": "ATP Approved",
                "value": f"{app_atp_cnt:,}",
                "sub": f"{rate_atp}% dari total event terfilter",
                "chip": f"{rate_atp}%",
                "pct": rate_atp,
            },
            {
                "label": "ATP Reject",
                "value": f"{rej_atp_cnt:,}",
                "sub": "Butuh perbaikan submit ulang",
                "chip": "REVISI" if rej_atp_cnt > 0 else "BERSIH",
                "alert": rej_atp_cnt > 0,
            },
        ]
    )

    ch1, ch2 = st.columns(2)
    with ch1:
        ec = ev_s[ev_s != ""].value_counts().head(6)
        e_labels = list(ec.index)
        e_vals = [int(v) for v in ec.values]
        e_cols = [
            "#16a34a" if "APPROV" in k else "#dc2626" if "REJECT" in k else "#2563eb"
            for k in e_labels
        ]
        render_horizontal_bar("Event ATP Terbanyak", "Komposisi event pada riwayat ATP", e_labels, e_vals, e_cols)

    with ch2:
        pic_s = get_col(df_atp, ["PIC_Validator", "Email_Validator"], "").astype(str)
        pc = pic_s[pic_s.str.strip() != ""].value_counts().head(6)
        p_labels = list(pc.index)
        p_vals = [int(v) for v in pc.values]
        p_cols = ["#0b3b6e"] * len(p_labels)
        render_horizontal_bar("Aktivitas per PIC", "Top PIC pada Log_ATP_History", p_labels, p_vals, p_cols)

    render_compact_table_and_modal(df_atp, "atp", "Log_ATP_History")
