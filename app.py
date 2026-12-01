from io import BytesIO
import json
import re
import zipfile
from pathlib import Path
from maya_client import MayaClient
import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
import pandas as pd
from parsers import (
    compute_financial_ratios,
    enrich_statements_with_yfinance,
    fetch_yfinance_full_data,
    parse_xbrl_multi_year,
    validate_xbrl_vs_yfinance_company,
)
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="מחולל דוחות פיננסיים מאתר מאיה",
    page_icon="📊",
    layout="wide",
)

st.markdown(
    """
<style>
:root {
        color-scheme: dark;
        --surface: #0D1726;
        --surface-raised: #111F32;
        --border: rgba(148, 180, 207, 0.18);
        --text: #E5EEF7;
        --muted: #91A4B8;
        --accent: #55D6E8;
    }
    .stApp {
        background:
            radial-gradient(ellipse at 50% -18%, rgba(14, 116, 144, 0.20), transparent 46%),
            linear-gradient(180deg, #08111E 0%, #0A1422 100%) !important;
        color: var(--text);
    }
    .block-container {
        max-width: 1440px;
        padding-top: 2rem;
        padding-bottom: 3rem;
    }
    [data-testid="stHeader"] {
        background: transparent;
    }
    [data-testid="stVerticalBlockBorderWrapper"] {
        background: linear-gradient(145deg, rgba(17, 31, 50, 0.94), rgba(12, 23, 38, 0.96));
        border: 1px solid var(--border) !important;
        border-radius: 18px !important;
        box-shadow: 0 16px 42px rgba(0, 0, 0, 0.20);
    }
    h1, h2, h3, h4 {
        color: #F1F7FC !important;
        letter-spacing: -0.035em;
    }
    h1 {
        font-size: clamp(2rem, 3vw, 2.8rem) !important;
        font-weight: 720 !important;
    }
    .step-heading {
        display: flex;
        align-items: center;
        gap: 14px;
        margin-bottom: 1.25rem;
        padding-bottom: 1rem;
        border-bottom: 1px solid var(--border);
    }
    .step-number {
        display: grid;
        place-items: center;
        width: 46px;
        height: 46px;
        flex: 0 0 46px;
        border: 1px solid rgba(85, 214, 232, 0.42);
        border-radius: 14px;
        background: linear-gradient(145deg, rgba(8, 145, 178, 0.24), rgba(37, 99, 235, 0.16));
        color: #72E3F0;
        font-size: 15px;
        font-weight: 750;
        letter-spacing: 0.08em;
    }
    .step-kicker {
        color: var(--accent);
        font-size: 0.72rem;
        font-weight: 700;
        letter-spacing: 0.13em;
        margin-bottom: 2px;
    }
    .step-title {
        color: #F1F7FC;
        font-size: 1.22rem;
        font-weight: 700;
        line-height: 1.35;
    }
    .step-description {
        color: var(--muted);
        font-size: 0.9rem;
        line-height: 1.55;
        margin-top: 3px;
    }
    .stCaption, [data-testid="stCaptionContainer"] {
        color: var(--muted) !important;
    }
    [data-testid="stWidgetLabel"] p,
    [data-testid="stMarkdownContainer"] p {
        color: var(--text);
    }
    .stButton > button, .stLinkButton > a {
        border: 1px solid rgba(125, 163, 194, 0.26);
        border-radius: 11px;
        background: rgba(19, 38, 59, 0.82);
        color: #E5EEF7;
        transition: border-color 140ms ease, background 140ms ease, transform 140ms ease;
    }
    .stButton > button:hover, .stLinkButton > a:hover {
        border-color: rgba(85, 214, 232, 0.72);
        background: rgba(22, 52, 75, 0.96);
        color: #FFFFFF;
        transform: translateY(-1px);
    }
    .stButton > button[kind="primary"], .stLinkButton > a[kind="primary"] {
        border-color: transparent;
        background: linear-gradient(105deg, #087E9B, #2458C8);
        color: #FFFFFF;
        font-weight: 650;
    }
    [data-testid="stPopover"] button {
        border: 1px solid rgba(85, 214, 232, 0.34);
        border-radius: 10px;
        background: rgba(15, 42, 59, 0.78);
        color: #A8EDF4;
    }
    [data-testid="stPopoverBody"],
    [data-baseweb="popover"] {
        border: 1px solid var(--border) !important;
        border-radius: 14px !important;
        background: #0D1726 !important;
        color: var(--text) !important;
        box-shadow: 0 18px 48px rgba(0, 0, 0, 0.48) !important;
    }
    [data-testid="stPopoverBody"] h1,
    [data-testid="stPopoverBody"] h2,
    [data-testid="stPopoverBody"] h3,
    [data-testid="stPopoverBody"] p,
    [data-testid="stPopoverBody"] li {
        color: var(--text) !important;
    }
    [data-testid="stPopoverBody"] table {
        border-collapse: collapse;
        background: #0D1929;
        color: var(--text);
    }
    [data-testid="stPopoverBody"] th {
        background: #142A40 !important;
        color: #A8EDF4 !important;
    }
    [data-testid="stPopoverBody"] td {
        background: #0D1929 !important;
        color: var(--text) !important;
        border-color: var(--border) !important;
    }
    [data-testid="stCode"] pre {
        border: 1px solid var(--border);
        border-radius: 10px;
        background: rgba(7, 17, 30, 0.8);
        color: #C4D8E9;
    }
    [data-testid="stTextInput"] input,
    [data-testid="stTextArea"] textarea {
        border: 1px solid rgba(125, 163, 194, 0.28);
        border-radius: 11px;
        background: rgba(7, 17, 30, 0.78);
        color: var(--text);
    }
    [data-testid="stTextInput"] input:focus,
    [data-testid="stTextArea"] textarea:focus {
        border-color: var(--accent);
        box-shadow: 0 0 0 1px rgba(85, 214, 232, 0.32);
    }
    [data-testid="stTabs"] button[data-baseweb="tab"] {
        color: var(--muted);
    }
    [data-testid="stTabs"] button[data-baseweb="tab"][aria-selected="true"] {
        color: #72E3F0;
    }
    [data-testid="stTabs"] [data-baseweb="tab-highlight"] {
        background-color: var(--accent);
    }
    hr {
        border-color: var(--border);
    }
.ratio-cell {
        position: relative;
        cursor: help;
    }
    .ratio-cell .ratio-tooltip {
        display: none;
        position: absolute;
        z-index: 99999;
        bottom: calc(100% + 10px);
        left: 50%;
        transform: translateX(-50%);
        width: 420px;
        max-width: 85vw;
        background-color: #0F172A;
        color: #F8FAFC;
        border: 1px solid #475569;
        border-radius: 8px;
        padding: 12px 14px;
        font-size: 13px;
        line-height: 1.55;
        text-align: right;
        direction: rtl;
        box-shadow: 0 12px 28px rgba(0, 0, 0, 0.35);
        pointer-events: none;
        white-space: normal;
    }
    .ratio-cell:hover .ratio-tooltip {
        display: block;
    }
    /* בשורות הראשונות של הטבלה נפתח מתחת לתא כדי שלא ייחתך למעלה */
    table.fin-table tbody tr:nth-child(-n+2) .ratio-cell .ratio-tooltip {
        bottom: auto;
        top: calc(100% + 10px);
    }
    .tt-title {
        font-weight: 700;
        color: #93C5FD;
        margin-bottom: 6px;
        font-size: 14px;
    }
    .tt-formula {
        background-color: #1E293B;
        padding: 6px 8px;
        border-radius: 4px;
        margin-bottom: 8px;
        font-weight: 600;
        direction: rtl;
    }
    .tt-inputs {
        margin: 0;
        padding-right: 18px;
    }
    .tt-inputs li {
        margin-bottom: 3px;
    }
    .stApp, .stMarkdown, .stText, p, h1, h2, h3, h4, label, .stButton button, .stLinkButton a {
        direction: rtl !important;
        text-align: right !important;
        font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
    }
    .stButton button, .stLinkButton a {
        justify-content: center !important;
        text-align: center !important;
    }
    input[type="text"], textarea {
        direction: rtl !important;
        text-align: right !important;
        unicode-bidi: plaintext !important;
    }
    input::placeholder, textarea::placeholder {
        direction: rtl !important;
        text-align: right !important;
    }
    .report-banner {
        background: linear-gradient(100deg, #123450, #0E6472);
        color: #FFFFFF;
        padding: 12px 20px;
        font-size: 22px;
        font-weight: 700;
        text-align: right;
        border: 1px solid #28546A;
        border-radius: 12px 12px 0 0;
        margin-top: 12px;
    }
    table.fin-table {
        width: 100%;
        border-collapse: collapse;
        direction: rtl;
        background-color: #0D1929;
        color: #E5EEF7;
        font-size: 15px;
        border: 1px solid #263A50;
    }
    table.fin-table th {
        background-color: #142A40;
        color: #FFFFFF;
        padding: 10px 16px;
        font-weight: bold;
        border-bottom: 1px solid #35516A;
    }
    table.fin-table td {
        padding: 8px 16px;
        border-bottom: 1px solid rgba(148, 180, 207, 0.10);
    }
    table.fin-table tbody tr:hover td {
        background-color: rgba(85, 214, 232, 0.045);
    }
    .neg-num {
        color: #FF8293;
    }
</style>
""",
    unsafe_allow_html=True,
)


def render_step_heading(number: str, title: str, description: str) -> None:
  st.markdown(
      f'<div class="step-heading">'
      f'<div class="step-number">{number}</div>'
      f'<div><div class="step-kicker">שלב {number}</div>'
      f'<div class="step-title">{title}</div>'
      f'<div class="step-description">{description}</div></div></div>',
      unsafe_allow_html=True,
  )


def log_extra_tags_to_browser_console(company_name: str, extra_rows: list[dict]):
  """שולח תגיות XBRL נוספות לקונסול בדפדפן בלבד"""
  payload = json.dumps(
      {"company": company_name, "extra_xbrl_tags": extra_rows},
      ensure_ascii=False,
      default=str,
  )
  components.html(
      f"<script>console.log('XBRL Extra Tags:', {payload});</script>",
      height=0,
  )


def fmt_val(val, is_pct: bool = False) -> str:
  """פורמט מלא עם פסיקים ונקודה עשרונית או אחוזים ללא קיצורים"""
  if val is None or pd.isna(val):
    return "-"
  num = float(val) * 100.0 if is_pct else float(val)
  suffix = "%" if is_pct else ""
  if num < 0:
    return f'<span class="neg-num">({abs(num):,.2f}{suffix})</span>'
  return f"{num:,.2f}{suffix}"


def merge_years_rows(
    yearly_parsed: dict[str, dict], section: str, years: list[str]
) -> list[dict]:
  master_order = []
  meta_map = {}
  values_by_label = {}
  sources_by_label = {}
  tooltips_by_label = {}

  for y in years:
    sec_rows = yearly_parsed.get(y, {}).get(section, [])
    for r in sec_rows:
      lbl = r["label"]
      if lbl not in values_by_label:
        master_order.append(lbl)
        values_by_label[lbl] = {}
        sources_by_label[lbl] = []
        tooltips_by_label[lbl] = {}
        meta_map[lbl] = {
            "is_bold": r.get("is_bold", False),
            "top_line": r.get("top_line", False),
            "is_pct": r.get("is_pct", False),
            "group": r.get("group"),
        }
      if r.get("value") is not None or y not in values_by_label[lbl]:
        values_by_label[lbl][y] = r.get("value")
      if r.get("value") is not None and r.get("source"):
        if r["source"] not in sources_by_label[lbl]:
          sources_by_label[lbl].append(r["source"])
      if "formula" in r or "inputs" in r:
        tooltips_by_label[lbl][y] = {
            "formula": r.get("formula", ""),
            "inputs": r.get("inputs", []),
        }

  merged = []
  for lbl in master_order:
    src_list = sources_by_label[lbl]
    merged.append({
        "label": lbl,
        "source": " + ".join(src_list) if src_list else "-",
        "is_bold": meta_map[lbl]["is_bold"],
        "top_line": meta_map[lbl]["top_line"],
        "is_pct": meta_map[lbl]["is_pct"],
        "group": meta_map[lbl]["group"],
        "values": values_by_label[lbl],
        "tooltips": tooltips_by_label[lbl],
    })
  return merged


def _build_tooltip_html(row_label: str, year: str, tt_info: dict | None) -> str:
  if not tt_info:
    return ""
  formula = tt_info.get("formula", "")
  inputs = tt_info.get("inputs", [])
  items_html = "".join(f"<li>{inp}</li>" for inp in inputs)
  return (
      '<div class="ratio-tooltip">'
      f'<div class="tt-title">{row_label} ({year})</div>'
      f'<div class="tt-formula">נוסחה: {formula}</div>'
      f'<ul class="tt-inputs">{items_html}</ul>'
      "</div>"
  )


def render_table_html(title: str, rows: list[dict], years: list[str]):
  if not rows:
    st.info(f"לא חולצו נתונים עבור {title}.")
    return

  html = [f'<div class="report-banner">{title}</div>']
  html.append('<table class="fin-table"><thead><tr>')
  html.append('<th style="text-align:right; width:42%;">סעיף</th>')
  html.append('<th style="text-align:center; width:14%;">מקור</th>')
  for y in years:
    html.append(f'<th style="text-align:center;">{y}</th>')
  html.append("</tr></thead><tbody>")

  last_group = None
  col_span = 2 + len(years)

  for idx, r in enumerate(rows):
    grp = r.get("group")
    if grp and grp != last_group:
      last_group = grp
      html.append(
          f'<tr><td colspan="{col_span}" style="background-color:#142A40;'
          ' color:#9FEAF2; font-weight:700; text-align:right;'
          f' padding:8px 16px; border-top:2px solid #2B6979;">{grp}</td></tr>'
      )

    weight = "700" if r["is_bold"] else "400"
    top_border = "border-top: 1.5px solid #000000;" if r["top_line"] else ""
    bottom_border = (
        "border-bottom: 3px double #000000;"
        if idx == len(rows) - 1 and r["is_bold"]
        else ""
    )
    row_tooltips = r.get("tooltips") or {}
    is_pct = r.get("is_pct", False)

    html.append("<tr>")
    html.append(
        f'<td style="text-align:right; font-weight:{weight};">{r["label"]}</td>'
    )
    html.append(
        f'<td style="text-align:center; font-size:13px; color:#E5EEF7;">{r.get("source", "-")}</td>'
    )
    for y in years:
      v = fmt_val(r["values"].get(y), is_pct=is_pct)
      tt_html = _build_tooltip_html(r["label"], y, row_tooltips.get(y))
      cell_cls = "ratio-cell" if tt_html else ""
      html.append(
          f'<td class="{cell_cls}" style="text-align:center; direction:ltr;'
          f' font-weight:{weight}; {top_border} {bottom_border}">'
          f"<span>{v}</span>{tt_html}</td>"
      )
    html.append("</tr>")

  html.append("</tbody></table>")
  st.markdown("".join(html), unsafe_allow_html=True)


def build_excel_workbook(
    inc_rows: list[dict],
    bal_rows: list[dict],
    cf_rows: list[dict],
    years: list[str],
    ratios_rows: list[dict] | None = None,
) -> BytesIO:
  output = BytesIO()
  wb = openpyxl.Workbook()
  wb.remove(wb.active)

  header_fill = PatternFill(
      start_color="244062", end_color="244062", fill_type="solid"
  )
  group_fill = PatternFill(
      start_color="E2E8F0", end_color="E2E8F0", fill_type="solid"
  )
  white_bold = Font(color="FFFFFF", bold=True, size=11)
  black_bold = Font(color="000000", bold=True, size=10)
  group_font = Font(color="0F172A", bold=True, size=10)
  source_font = Font(color="334155", size=10)
  num_fmt = '#,##0.00;(#,##0.00);"-"'
  pct_fmt = '0.00"%"'
  top_border = Border(top=Side(style="thin", color="000000"))
  double_bottom = Border(
      top=Side(style="thin", color="000000"),
      bottom=Side(style="double", color="000000"),
  )

  sheets = [
      ("רווח והפסד", inc_rows),
      ("מאזן", bal_rows),
      ("תזרים מזומנים", cf_rows),
  ]
  if ratios_rows is not None:
    sheets.append(("יחסים פיננסיים", ratios_rows))

  for sheet_name, rows in sheets:
    ws = wb.create_sheet(sheet_name)
    ws.views.sheetView[0].rightToLeft = True
    ws.append(["סעיף", "מקור"] + years)

    for c_i, cell in enumerate(ws[1]):
      cell.fill = header_fill
      cell.font = white_bold
      cell.alignment = Alignment(
          horizontal="right" if c_i == 0 else "center",
          vertical="center",
      )

    last_group = None
    for idx, r in enumerate(rows):
      grp = r.get("group")
      if grp and grp != last_group:
        last_group = grp
        ws.append([grp] + [""] * (1 + len(years)))
        g_row_idx = ws.max_row
        ws.merge_cells(
            start_row=g_row_idx,
            start_column=1,
            end_row=g_row_idx,
            end_column=2 + len(years),
        )
        g_cell = ws.cell(row=g_row_idx, column=1)
        g_cell.fill = group_fill
        g_cell.font = group_font
        g_cell.alignment = Alignment(horizontal="right", vertical="center")

      is_pct = r.get("is_pct", False)
      row_vals = []
      for y in years:
        raw_v = r["values"].get(y)
        if raw_v is None or pd.isna(raw_v):
          row_vals.append(None)
        else:
          row_vals.append(
              float(raw_v) * 100.0 if is_pct else float(raw_v)
          )

      ws.append([r["label"], r.get("source", "-")] + row_vals)
      curr_row = ws[ws.max_row]
      is_last_bold = idx == len(rows) - 1 and r["is_bold"]

      for c_i, cell in enumerate(curr_row):
        if c_i == 0:
          cell.alignment = Alignment(horizontal="right", vertical="center")
          if r["is_bold"]:
            cell.font = black_bold
        elif c_i == 1:
          cell.alignment = Alignment(horizontal="center", vertical="center")
          cell.font = black_bold if r["is_bold"] else source_font
        else:
          cell.number_format = pct_fmt if is_pct else num_fmt
          cell.alignment = Alignment(horizontal="center", vertical="center")
          if r["is_bold"]:
            cell.font = black_bold
          if is_last_bold:
            cell.border = double_bottom
          elif r["top_line"]:
            cell.border = top_border

    for col in ws.columns:
      max_len = max(len(str(c.value or "")) for c in col)
      ws.column_dimensions[col[0].column_letter].width = max(max_len + 6, 16)

  wb.save(output)
  output.seek(0)
  return output


def sanitize_filename(name: str) -> str:
  clean = re.sub(r'[\\/*?:"<>|]', "", name).strip()
  return clean if clean else "דוח_חברה"


if "companies_data" not in st.session_state:
  st.session_state.companies_data = {}

if "xbrl_urls_queue" not in st.session_state:
  st.session_state.xbrl_urls_queue = []

st.title("מחולל דוחות פיננסיים מאתר מאיה")
st.caption("ממשק ממוקד לאיתור חברה, איסוף דוחות והפקת נתונים פיננסיים.")

with st.container(border=True):
  render_step_heading(
      "01",
      "איתור חברה",
      "חפשו את החברה באתר מאיה ופתחו את עמוד הדוחות הכספיים שלה.",
  )
  c1, c2, c3 = st.columns([2, 2, 1], vertical_alignment="bottom")
  with c1:
    st.link_button(
        "פתח את אתר מאיה לחיפוש חברה",
        "https://maya.tase.co.il",
        use_container_width=True,
    )
  with c2:
    comp_id_input = st.text_input("מספר חברה במאיה או כתובת עמוד החברה")
  with c3:
    extracted_id = (
        MayaClient.extract_id_from_url(comp_id_input)
        if comp_id_input
        else None
    )
    if extracted_id:
      st.link_button(
          f"פתח דוחות כספיים ({extracted_id})",
          MayaClient.get_reports_page_url(extracted_id),
          type="primary",
          use_container_width=True,
      )
    else:
      st.button("פתח דוחות כספיים", disabled=True, use_container_width=True)

with st.container(border=True):
  render_step_heading(
      "02",
      "הוספת דוחות XBRL",
      "הדביקו קישור אחד או יותר כדי לחלץ דוחות של מספר שנים וחברות.",
  )
  st.caption(
      "באתר מאיה, פתחו את קובץ ה־XBRL דרך כפתור או אייקון XBRL והעתיקו"
      " את כתובת הקובץ. אפשר להדביק כמה כתובות, אחת בכל שורה."
  )

  col_input, col_add = st.columns([4, 1])
  with col_input:
    bulk_urls_text = st.text_area(
        "קישורי קובצי XBRL",
        height=120,
        placeholder="הדביקו כאן קישור אחד או יותר, כל קישור בשורה נפרדת",
    )
  with col_add:
    if st.button("הוסף לרשימה", use_container_width=True):
      lines = [u.strip() for u in bulk_urls_text.splitlines() if u.strip()]
      added = 0
      for u in lines:
        if u not in st.session_state.xbrl_urls_queue:
          st.session_state.xbrl_urls_queue.append(u)
          added += 1
      if added:
        st.toast(f"נוספו {added} כתובות לרשימת החילוץ")

    if st.session_state.xbrl_urls_queue:
      if st.button("נקה רשימה", use_container_width=True):
        st.session_state.xbrl_urls_queue = []
        st.rerun()

  if st.session_state.xbrl_urls_queue:
    st.markdown("**כתובות שממתינות לחילוץ**")
    for idx, u in enumerate(st.session_state.xbrl_urls_queue):
      c_u, c_del = st.columns([9, 1])
      with c_u:
        st.code(u, language=None)
      with c_del:
        if st.button("הסר", key=f"del_url_{idx}", help="הסר מהרשימה"):
          st.session_state.xbrl_urls_queue.pop(idx)
          st.rerun()

    if st.button(
        "חלץ ואחד את כל הדוחות",
        type="primary",
        use_container_width=True,
    ):
      client = MayaClient()
      progress_bar = st.progress(0)
      total = len(st.session_state.xbrl_urls_queue)

      for i, url in enumerate(st.session_state.xbrl_urls_queue):
        with st.spinner(f"מושך ומפענח קובץ {i + 1} מתוך {total}..."):
          xbrl_bytes = client.download_xbrl_from_url(url)
          if not xbrl_bytes:
            st.error(f"שגיאה במשיכת הקישור {url}: {client.last_error}")
          else:
            parsed = parse_xbrl_multi_year(xbrl_bytes)
            if not parsed:
              st.error(
                  f"הקובץ בקישור {url} אינו מכיל תגיות XBRL שנתיות תקינות."
              )
            else:
              g_key = parsed["group_key"]
              c_name = parsed["company_name"]
              if g_key not in st.session_state.companies_data:
                st.session_state.companies_data[g_key] = {
                    "name": c_name,
                    "years": {},
                }
              elif st.session_state.companies_data[g_key]["name"].startswith(
                  "תאגיד "
              ) and not c_name.startswith("תאגיד "):
                st.session_state.companies_data[g_key]["name"] = c_name

              st.session_state.companies_data[g_key]["years"].update(
                  parsed["years_data"]
              )
              years_str = ", ".join(
                  sorted(parsed["years_data"].keys(), reverse=True)
              )
              st.success(f"**{c_name}**: חולצו ואוחדו השנים `{years_str}`")

        progress_bar.progress((i + 1) / total)

if st.session_state.companies_data:
  with st.container(border=True):
    render_step_heading(
        "03",
        "סקירה והורדת דוחות",
        "בדקו את הנתונים שחולצו, בחרו אפשרויות השלמה והורידו את קובצי האקסל.",
    )

    col_reset, col_ratios, col_ticker = st.columns([1.2, 3, 2.4])
    with col_reset:
      if st.button("אפס תוצאות חילוץ", use_container_width=True):
        st.session_state.companies_data = {}
        st.rerun()
    with col_ratios:
      ratio_toggle_col, ratio_help_col = st.columns([4, 2])
      with ratio_toggle_col:
        include_ratios = st.checkbox(
            "הפק יחסים פיננסיים בתצוגה ובקובץ האקסל",
            value=True,
        )
      with ratio_help_col:
        with st.popover("הסבר על היחסים"):
          ratios_guide = Path(__file__).with_name(
              "financial-ratios.md"
          ).read_text(encoding="utf-8")
          st.markdown(ratios_guide)
    with col_ticker:
      yf_ticker_input = st.text_input(
          "טיקר ב-yfinance להשלמת סעיפים/יחסים",
          value="",
          placeholder="למשל: LUMI.TA",
      )

    clean_ticker = yf_ticker_input.strip() or None
    yf_data = (
        fetch_yfinance_full_data(clean_ticker)
        if clean_ticker
        else {
            "prices": {},
            "dividends": {},
            "statements_by_year": {},
            "debug_info": {},
        }
    )

    if clean_ticker:
      dbg = yf_data.get("debug_info", {})
      prices_yrs = ", ".join(sorted(yf_data.get("prices", {}).keys())) or "אין"
      divs_yrs = ", ".join(sorted(yf_data.get("dividends", {}).keys())) or "אין"
      stmts_yrs = (
          ", ".join(sorted(yf_data.get("statements_by_year", {}).keys()))
          or "אין"
      )
      yf_comp_lbl = dbg.get("company_name") or "לא ידוע"
      st.info(
          f"**סטטוס `yfinance` ({dbg.get('ticker', clean_ticker.upper())} —"
          f" {yf_comp_lbl}):** מטבע: `{dbg.get('currency') or 'לא ידוע'}` |"
          f" שנים עם מחיר: `{prices_yrs}` | שנים עם דיבידנד: `{divs_yrs}` |"
          f" שנים עם סעיפי דוחות: `{stmts_yrs}`"
          f" (`{dbg.get('statements_rows_found', 0)}` ערכים מופו)"
      )

  all_excels = {}
  prepared_companies = {}

  for g_key, comp_obj in st.session_state.companies_data.items():
    c_name = comp_obj["name"]
    c_years = sorted(list(comp_obj["years"].keys()), reverse=True)
    years_asc = sorted(list(comp_obj["years"].keys()))

    use_yf_for_company = bool(clean_ticker)
    if clean_ticker:
      check = validate_xbrl_vs_yfinance_company(
          xbrl_company_name=c_name,
          yf_data=yf_data,
      )
      if check["status"] == "mismatch":
        st.error(f"⚠️ **{c_name}:** {check['message']}")
        yf_choice = st.radio(
            f"בחר כיצד לנהוג בנתוני yfinance עבור {c_name}:",
            options=[
                "התעלם מ-yfinance והצג נתוני XBRL בלבד (מומלץ)",
                "השתמש בכל זאת בטיקר שהוזן (אישור ידני)",
            ],
            index=0,
            key=f"yf_mismatch_{g_key}",
        )
        use_yf_for_company = yf_choice.startswith("השתמש בכל זאת")
      elif check["status"] == "unknown":
        st.warning(f"ℹ️ **{c_name}:** {check['message']}")

    effective_yf_data = (
        yf_data
        if use_yf_for_company
        else {
            "prices": {},
            "dividends": {},
            "statements_by_year": {},
            "debug_info": yf_data.get("debug_info", {}),
        }
    )

    active_years_dict, filled_by_sec = enrich_statements_with_yfinance(
        comp_obj["years"], effective_yf_data
    )

    inc_m = merge_years_rows(active_years_dict, "income", c_years)
    bal_m = merge_years_rows(active_years_dict, "balance", c_years)
    cf_m = merge_years_rows(active_years_dict, "cashflow", c_years)
    extra_m = merge_years_rows(active_years_dict, "extra_tags", c_years)
    log_extra_tags_to_browser_console(c_name, extra_m)

    ratios_m = None
    if include_ratios:
      ratios_by_y, _ = compute_financial_ratios(
          active_years_dict,
          years_asc,
          yf_ticker=clean_ticker if use_yf_for_company else None,
          precomputed_yf_data=effective_yf_data,
      )
      years_with_ratios = {
          y: {"ratios": r_rows} for y, r_rows in ratios_by_y.items()
      }
      ratios_m = merge_years_rows(years_with_ratios, "ratios", c_years)

    wb_bytes = build_excel_workbook(inc_m, bal_m, cf_m, c_years, ratios_m)
    file_name = f"{sanitize_filename(c_name)}_{'_'.join(c_years)}.xlsx"
    all_excels[file_name] = wb_bytes

    prepared_companies[g_key] = {
        "name": c_name,
        "years": c_years,
        "inc_m": inc_m,
        "bal_m": bal_m,
        "cf_m": cf_m,
        "ratios_m": ratios_m,
        "wb_bytes": wb_bytes,
        "file_name": file_name,
        "filled_by_sec": filled_by_sec,
        "used_yf": use_yf_for_company,
    }

  if len(all_excels) > 1:
    zip_buf = BytesIO()
    with zipfile.ZipFile(zip_buf, "w", zipfile.ZIP_DEFLATED) as zf:
      for fname, fbytes in all_excels.items():
        zf.writestr(fname, fbytes.getvalue())
    zip_buf.seek(0)
    st.download_button(
        label=f"הורד את כל {len(all_excels)} קבצי האקסל יחד (ZIP)",
        data=zip_buf,
        file_name="דוחות_חברות_מאיה.zip",
        mime="application/zip",
        type="primary",
    )

  for g_key, p_data in prepared_companies.items():
    with st.container(border=True):
        c_name = p_data["name"]
        c_years = p_data["years"]
        filled_by_sec = p_data["filled_by_sec"]

        st.markdown(f"#### {c_name} | שנים מאוחדות: `{', '.join(c_years)}`")

        st.download_button(
            label=f"הורד אקסל עבור {c_name}",
            data=p_data["wb_bytes"],
            file_name=p_data["file_name"],
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            key=f"dl_btn_{g_key}",
        )

        tab_titles = [
            f"רווח והפסד ({c_name})",
            f"מאזן ({c_name})",
            f"תזרים מזומנים ({c_name})",
        ]
        if include_ratios:
          tab_titles.append(f"יחסים פיננסיים ({c_name})")

        tabs = st.tabs(tab_titles)
        with tabs[0]:
          render_table_html(
              f"דוח רווח והפסד - {c_name}", p_data["inc_m"], c_years
          )
          st.caption(
              "סעיפים שהושלמו מ-yfinance (עדיפות ל-XBRL): "
              + (
                  ", ".join(filled_by_sec["income"])
                  if filled_by_sec.get("income")
                  else "אין"
              )
          )
        with tabs[1]:
          render_table_html(
              f"דוח על המצב הכספי - {c_name}", p_data["bal_m"], c_years
          )
          st.caption(
              "סעיפים שהושלמו מ-yfinance (עדיפות ל-XBRL): "
              + (
                  ", ".join(filled_by_sec["balance"])
                  if filled_by_sec.get("balance")
                  else "אין"
              )
          )
        with tabs[2]:
          render_table_html(
              f"דוח על תזרימי המזומנים - {c_name}", p_data["cf_m"], c_years
          )
          st.caption(
              "סעיפים שהושלמו מ-yfinance (עדיפות ל-XBRL): "
              + (
                  ", ".join(filled_by_sec["cashflow"])
                  if filled_by_sec.get("cashflow")
                  else "אין"
              )
          )
        if include_ratios:
          with tabs[3]:
            render_table_html(
                f"יחסים פיננסיים - {c_name}", p_data["ratios_m"], c_years
            )
            if clean_ticker and p_data["used_yf"]:
              st.caption(
                  "מקור נתונים: עדיפות ראשונה לקבצי XBRL של מאיה; השלמות מ-"
                  f"`yfinance` ({clean_ticker.upper()})."
              )
            else:
              st.caption("מקור נתונים: קבצי XBRL של מאיה בלבד.")

  st.divider()
else:
  with st.container(border=True):
    render_step_heading(
          "03",
          "סקירה והורדת דוחות",
          "השלב ייפתח לאחר חילוץ מוצלח של קובצי XBRL.",
    )
    st.caption("הוסיפו קובצי XBRL בשלב 2 כדי לראות כאן את הדוחות.")