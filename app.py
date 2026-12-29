"""TalkToData — Crisp White + Orange-Red Analytics Dashboard (Streamlit).

Offline-ready, rule-based natural-language data analytics powered by Python,
Streamlit, Pandas, SQLite, SQLGlot, and Plotly.

Note: This baseline uses deterministic rule-based Text-to-SQL generation.
LoRA fine-tuning and RAG are planned future phases and are NOT implemented here.
"""

from __future__ import annotations

import html
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from database.connection import DatabaseManager
from modules.csv_handler import load_csv
from modules.query_executor import ExecutionResult, PendingModification, QueryExecutor
from modules.result_visualizer import build_chart
from modules.schema_extractor import TableSchema, extract_table_schema
from modules.text_to_sql import (
    TextToSQLConverter,
    pick_primary_category,
    pick_primary_label,
    pick_primary_metric,
)

st.set_page_config(
    page_title="TalkToData",
    page_icon="◈",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Clean white + orange-red design system.
# IMPORTANT: Never override font-family on universal `span` or `div` selectors —
# doing so breaks Streamlit's Material Symbols icon ligatures ("expand_more",
# "keyboard_double_arrow_left"). Always apply typography specifically to prose/text elements.
st.markdown(
    """
    <style>
      @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600&display=swap');

      :root {
        --bg-canvas: #ffffff;
        --bg-rail: #f7f8fa;
        --bg-subtle: #f4f5f7;
        --line: #eaecf0;
        --line-strong: #d0d5dd;
        --ink: #111827;
        --ink-secondary: #374151;
        --muted: #6b7280;
        --muted-soft: #9ca3af;
        --accent: #f45b2a;
        --accent-hover: #dc4a1c;
        --accent-soft: #fff3ee;
        --accent-border: #ffd4c6;
        --success-ink: #15803d;
        --success-bg: #f0fdf4;
        --success-border: #bbf7d0;
        --danger-ink: #b91c1c;
        --danger-bg: #fef2f2;
        --danger-border: #fecaca;
        --font-sans: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
        --font-mono: 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace;
      }

      /* Hide Streamlit default chrome & sidebar collapse ligature buttons cleanly */
      header[data-testid="stHeader"],
      [data-testid="stToolbar"],
      [data-testid="stDecoration"],
      [data-testid="stSidebarHeader"],
      [data-testid="stSidebarCollapseButton"],
      [data-testid="stSidebarCollapsedControl"],
      [data-testid="collapsedControl"],
      #MainMenu,
      footer {
        display: none !important;
        visibility: hidden !important;
        height: 0 !important;
        width: 0 !important;
        overflow: hidden !important;
      }

      /* Protect Streamlit Material Symbols icon font from being overwritten */
      [data-testid="stIconMaterial"],
      .material-symbols-rounded,
      .material-icons {
        font-family: 'Material Symbols Rounded', 'Material Icons' !important;
      }

      html, body, .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {
        background-color: var(--bg-canvas) !important;
        color: var(--ink) !important;
        font-family: var(--font-sans) !important;
      }

      .stApp p, .stApp li, .stApp label, .stApp h1, .stApp h2, .stApp h3, .stApp h4 {
        font-family: var(--font-sans) !important;
      }
      code, pre, [data-testid="stCode"] code, [data-testid="stCode"] pre {
        font-family: var(--font-mono) !important;
      }

      /* Main content padding: clean, airy, properly aligned */
      .block-container,
      [data-testid="stMainBlockContainer"] {
        max-width: 100% !important;
        padding: 0 2rem 3rem 2rem !important;
      }

      /* Left Sidebar Rail */
      section[data-testid="stSidebar"] {
        background-color: var(--bg-rail) !important;
        border-right: 1px solid var(--line) !important;
        min-width: 244px !important;
        max-width: 244px !important;
        width: 244px !important;
      }
      section[data-testid="stSidebar"] > div:first-child {
        background-color: var(--bg-rail) !important;
        padding: 0 0.85rem 1.25rem 0.85rem !important;
      }
      section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] {
        padding-top: 0 !important;
      }

      /* Brand lockup flush with main 64px top header */
      .ttd-side-brand {
        display: flex;
        align-items: center;
        gap: 0.65rem;
        height: 64px;
        padding: 0 0.35rem;
        margin: 0 0 0.75rem 0;
        border-bottom: 1px solid var(--line);
      }
      .ttd-logo-mark {
        width: 32px;
        height: 32px;
        border-radius: 9px;
        background: var(--accent-soft);
        border: 1px solid var(--accent-border);
        display: flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
        box-shadow: 0 1px 2px rgba(244, 91, 42, 0.08);
      }
      .ttd-brand-title {
        font-size: 15.5px;
        font-weight: 700;
        color: var(--ink);
        line-height: 1;
        letter-spacing: -0.025em;
        font-family: var(--font-sans);
      }

      .ttd-rail-label {
        font-size: 10.5px;
        font-weight: 600;
        letter-spacing: 0.06em;
        text-transform: uppercase;
        color: var(--muted-soft);
        padding: 0.9rem 0.65rem 0.4rem 0.65rem;
        font-family: var(--font-sans);
      }

      /* Left-aligned sidebar navigation rows */
      section[data-testid="stSidebar"] div.stButton {
        margin-bottom: 2px !important;
      }
      section[data-testid="stSidebar"] div.stButton > button {
        width: 100% !important;
        display: flex !important;
        align-items: center !important;
        justify-content: flex-start !important;
        text-align: left !important;
        background-color: transparent !important;
        color: var(--ink-secondary) !important;
        border: 1px solid transparent !important;
        border-radius: 8px !important;
        font-size: 13.5px !important;
        font-weight: 500 !important;
        min-height: 2.35rem !important;
        padding: 0.4rem 0.7rem !important;
        box-shadow: none !important;
        transition: background-color 0.12s ease, border-color 0.12s ease, color 0.12s ease !important;
      }
      section[data-testid="stSidebar"] div.stButton > button > div,
      section[data-testid="stSidebar"] div.stButton > button [data-testid="stMarkdownContainer"] {
        width: 100% !important;
        display: flex !important;
        justify-content: flex-start !important;
        text-align: left !important;
      }
      section[data-testid="stSidebar"] div.stButton > button p {
        width: 100% !important;
        text-align: left !important;
        margin: 0 !important;
        color: inherit !important;
        font-size: 13.5px !important;
        font-weight: inherit !important;
        white-space: nowrap !important;
        overflow: hidden !important;
        text-overflow: ellipsis !important;
      }
      section[data-testid="stSidebar"] div.stButton > button:hover {
        background-color: #eceef2 !important;
        color: var(--ink) !important;
      }
      section[data-testid="stSidebar"] div.stButton > button[kind="primary"] {
        background-color: #ffffff !important;
        color: var(--ink) !important;
        border: 1px solid var(--line) !important;
        font-weight: 600 !important;
        box-shadow: 0 1px 2px rgba(16, 24, 40, 0.04) !important;
      }
      section[data-testid="stSidebar"] div.stButton > button[kind="primary"] p {
        color: var(--ink) !important;
      }

      /* Hide Streamlit's popover expand_more chevron icon so text never collides */
      [data-testid="stPopover"] > button [data-testid="stIconMaterial"],
      [data-testid="stPopover"] > button svg {
        display: none !important;
      }

      /* Main Top Header Row (flush with sidebar brand divider, comfortable spacing on mobile) */
      .ttd-header-bar {
        padding-top: 0.85rem;
      }
      .ttd-page-title-wrap {
        display: flex;
        align-items: baseline;
        gap: 0.55rem;
        min-width: 0;
        min-height: 40px;
        line-height: 1.3;
        padding-top: 0.25rem;
      }
      .ttd-page-title {
        font-size: clamp(1.1rem, 2.2vw, 1.3rem);
        font-weight: 700;
        color: var(--ink);
        letter-spacing: -0.02em;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
        font-family: var(--font-sans);
      }
      .ttd-page-count {
        font-size: 15px;
        font-weight: 500;
        color: var(--muted-soft);
        font-variant-numeric: tabular-nums;
        font-family: var(--font-sans);
      }

      /* Full-bleed crisp hairline dividers */
      .ttd-hairline {
        border: 0;
        border-top: 1px solid var(--line);
        margin: 0.75rem -2rem 0 -2rem;
      }

      /* Secondary buttons & popovers in main canvas */
      [data-testid="stMain"] div.stButton > button,
      [data-testid="stMain"] div.stDownloadButton > button,
      [data-testid="stMain"] div[data-testid="stPopover"] > button {
        background-color: #ffffff !important;
        color: var(--ink-secondary) !important;
        border: 1px solid var(--line-strong) !important;
        border-radius: 8px !important;
        font-weight: 500 !important;
        font-size: 13px !important;
        min-height: 2.5rem !important;
        padding: 0.42rem 0.95rem !important;
        box-shadow: none !important;
        white-space: nowrap !important;
        display: inline-flex !important;
        align-items: center !important;
        justify-content: center !important;
        transition: background-color 0.15s ease, border-color 0.15s ease, color 0.15s ease !important;
      }
      [data-testid="stMain"] div.stButton > button:hover,
      [data-testid="stMain"] div.stDownloadButton > button:hover,
      [data-testid="stMain"] div[data-testid="stPopover"] > button:hover {
        background-color: var(--bg-rail) !important;
        border-color: #98a2b3 !important;
        color: var(--ink) !important;
      }
      [data-testid="stMain"] div.stButton > button p,
      [data-testid="stMain"] div.stDownloadButton > button p,
      [data-testid="stMain"] div[data-testid="stPopover"] > button p {
        margin: 0 !important;
        font-size: 13px !important;
        color: inherit !important;
        white-space: nowrap !important;
      }

      /* Orange-red PRIMARY buttons across all Streamlit versions (regular + form submit + upload) */
      [data-testid="stMain"] div.stButton > button[kind="primary"],
      [data-testid="stMain"] div.stFormSubmitButton > button,
      [data-testid="stMain"] div.stFormSubmitButton > button[kind="primary"],
      [data-testid="stMain"] button[data-testid="baseButton-primary"],
      [data-testid="stMain"] button[data-testid="stBaseButton-primary"],
      [data-testid="stMain"] button[data-testid="baseButton-primaryFormSubmit"],
      [data-testid="stMain"] button[data-testid="stBaseButton-primaryFormSubmit"],
      [data-testid="stMain"] button[data-testid="stBaseButton-secondaryFormSubmit"] {
        background-color: var(--accent) !important;
        color: #ffffff !important;
        border: 1px solid var(--accent) !important;
        border-radius: 9px !important;
        font-weight: 600 !important;
        font-size: 13.5px !important;
        min-height: 48px !important;
        padding: 0.65rem 1.25rem !important;
        box-shadow: 0 1px 2px rgba(244, 91, 42, 0.22) !important;
      }
      [data-testid="stMain"] div.stButton > button[kind="primary"] p,
      [data-testid="stMain"] div.stFormSubmitButton > button p,
      [data-testid="stMain"] button[data-testid="baseButton-primary"] p,
      [data-testid="stMain"] button[data-testid="stBaseButton-primary"] p,
      [data-testid="stMain"] button[data-testid="baseButton-primaryFormSubmit"] p,
      [data-testid="stMain"] button[data-testid="stBaseButton-primaryFormSubmit"] p,
      [data-testid="stMain"] button[data-testid="stBaseButton-secondaryFormSubmit"] p {
        color: #ffffff !important;
      }
      [data-testid="stMain"] div.stButton > button[kind="primary"]:hover,
      [data-testid="stMain"] div.stFormSubmitButton > button:hover,
      [data-testid="stMain"] button[data-testid="stBaseButton-primary"]:hover,
      [data-testid="stMain"] button[data-testid="stBaseButton-primaryFormSubmit"]:hover {
        background-color: var(--accent-hover) !important;
        border-color: var(--accent-hover) !important;
      }

      /* Vibrant orange-red style specifically for the header Upload CSV popover button */
      .ttd-upload-popover div[data-testid="stPopover"] > button {
        background-color: var(--accent) !important;
        border-color: var(--accent) !important;
        color: #ffffff !important;
        font-weight: 600 !important;
        min-height: 2.5rem !important;
        box-shadow: 0 1px 2px rgba(244, 91, 42, 0.22) !important;
      }
      .ttd-upload-popover div[data-testid="stPopover"] > button p {
        color: #ffffff !important;
        font-weight: 600 !important;
      }
      .ttd-upload-popover div[data-testid="stPopover"] > button:hover {
        background-color: var(--accent-hover) !important;
        border-color: var(--accent-hover) !important;
      }

      /* Clean 4-column stat strip — NO zigzag sparklines */
      .ttd-kpi-strip {
        display: grid;
        grid-template-columns: repeat(4, minmax(0, 1fr));
        border-bottom: 1px solid var(--line);
        margin: 0 -2rem 1.5rem -2rem;
        background: #ffffff;
      }
      .ttd-kpi-cell {
        padding: 1.15rem 1.75rem;
        border-right: 1px solid var(--line);
        min-width: 0;
      }
      .ttd-kpi-cell:last-child {
        border-right: none;
      }
      .ttd-kpi-label {
        font-size: 12px;
        font-weight: 500;
        color: var(--muted);
        margin-bottom: 0.3rem;
        font-family: var(--font-sans);
      }
      .ttd-kpi-value {
        font-size: 24px;
        font-weight: 700;
        color: var(--ink);
        letter-spacing: -0.02em;
        line-height: 1.15;
        font-variant-numeric: tabular-nums;
        font-family: var(--font-sans);
      }

      /* Hide duplicate radio nav on desktop (sidebar handles navigation); show ONLY on mobile */
      .ttd-mobile-nav-only {
        display: none;
      }
      div[data-testid="stRadio"] {
        display: none !important;
      }
      @media (max-width: 860px) {
        section[data-testid="stSidebar"] {
          display: none !important;
        }
        div[data-testid="stRadio"] {
          display: block !important;
          margin-bottom: 1rem !important;
        }
        div[data-testid="stRadio"] > div[role="radiogroup"] {
          display: flex !important;
          flex-direction: row !important;
          flex-wrap: nowrap !important;
          gap: 1.25rem !important;
          border-bottom: 1px solid var(--line) !important;
          overflow-x: auto !important;
        }
        div[data-testid="stRadio"] > div[role="radiogroup"] label {
          background: transparent !important;
          border: none !important;
          border-bottom: 2px solid transparent !important;
          border-radius: 0 !important;
          padding: 0.55rem 0 !important;
          white-space: nowrap !important;
        }
        div[data-testid="stRadio"] > div[role="radiogroup"] label [data-baseweb="radio"] > div:first-child,
        div[data-testid="stRadio"] > div[role="radiogroup"] label > div:first-child {
          display: none !important;
        }
        div[data-testid="stRadio"] > div[role="radiogroup"] label p {
          font-size: 13.5px !important;
          color: var(--muted) !important;
          margin: 0 !important;
        }
        div[data-testid="stRadio"] > div[role="radiogroup"] label:has(input:checked) {
          border-bottom-color: var(--accent) !important;
        }
        div[data-testid="stRadio"] > div[role="radiogroup"] label:has(input:checked) p {
          color: var(--ink) !important;
          font-weight: 600 !important;
        }
      }

      /* Hide colliding "Press Enter to submit form" caption inside inputs */
      [data-testid="InputInstructions"],
      div[data-testid="stTextInput"] small,
      div[data-testid="stTextInput"] [data-testid="InputInstructions"] {
        display: none !important;
        visibility: hidden !important;
        height: 0 !important;
        overflow: hidden !important;
      }

      /* Properly padded flat form & spacious plain-English text input */
      div[data-testid="stForm"] {
        background: transparent !important;
        border: none !important;
        padding: 0 !important;
        margin: 0 0 0.85rem 0 !important;
      }
      div[data-testid="stTextInput"] {
        margin: 0 !important;
      }
      div[data-testid="stTextInput"] > div {
        background: transparent !important;
        border: none !important;
        padding: 0 !important;
      }
      div[data-testid="stTextInput"] div[data-baseweb="base-input"],
      div[data-testid="stTextInput"] div[data-baseweb="input"] {
        background-color: var(--bg-subtle) !important;
        border: 1px solid var(--line-strong) !important;
        border-radius: 9px !important;
        padding: 0 !important;
        min-height: 48px !important;
        height: auto !important;
        box-shadow: none !important;
        display: flex !important;
        align-items: center !important;
      }
      div[data-testid="stTextInput"] div[data-baseweb="input"] > div {
        border: none !important;
        background: transparent !important;
        padding: 0 !important;
        width: 100% !important;
      }
      div[data-testid="stTextInput"] div[data-baseweb="input"]:focus-within {
        background-color: #ffffff !important;
        border-color: var(--accent) !important;
        box-shadow: 0 0 0 3px rgba(244, 91, 42, 0.12) !important;
      }
      div[data-testid="stTextInput"] input {
        background-color: transparent !important;
        color: var(--ink) !important;
        border: none !important;
        font-family: var(--font-sans) !important;
        font-size: 14px !important;
        line-height: 1.5 !important;
        padding: 0.78rem 1rem !important;
        min-height: 46px !important;
        width: 100% !important;
        box-sizing: border-box !important;
      }
      div[data-testid="stTextInput"] input::placeholder {
        color: var(--muted-soft) !important;
        font-size: 13.5px !important;
      }

      div[data-testid="stTextArea"] textarea {
        background-color: #fafbfc !important;
        color: var(--ink) !important;
        border: 1px solid var(--line-strong) !important;
        border-radius: 10px !important;
        font-family: var(--font-mono) !important;
        font-size: 13px !important;
        padding: 0.85rem 1rem !important;
      }
      div[data-testid="stTextArea"] textarea:focus {
        background-color: #ffffff !important;
        border-color: var(--accent) !important;
        box-shadow: 0 0 0 3px rgba(244, 91, 42, 0.12) !important;
      }

      /* Clean file uploader dropzone */
      [data-testid="stFileUploaderDropzone"] {
        background-color: var(--bg-rail) !important;
        border: 1.5px dashed var(--line-strong) !important;
        border-radius: 12px !important;
        padding: 1.25rem 1.15rem !important;
      }
      [data-testid="stFileUploaderDropzone"]:hover {
        border-color: var(--accent) !important;
        background-color: var(--accent-soft) !important;
      }
      [data-testid="stFileUploaderDropzone"] button {
        background-color: #ffffff !important;
        color: var(--ink) !important;
        border: 1px solid var(--line-strong) !important;
        border-radius: 8px !important;
        font-weight: 500 !important;
        padding: 0.35rem 0.85rem !important;
      }

      /* Light SQL code block */
      div[data-testid="stCode"],
      div[data-testid="stCode"] pre,
      div[data-testid="stCode"] code {
        background-color: #f8f9fa !important;
        color: var(--ink) !important;
        border-radius: 8px !important;
        font-size: 12.5px !important;
      }
      div[data-testid="stCode"] {
        border: 1px solid var(--line) !important;
      }

      /* Clean bordered dataframes & Plotly charts */
      [data-testid="stDataFrame"] {
        border: 1px solid var(--line) !important;
        border-radius: 10px !important;
        overflow: hidden !important;
      }
      [data-testid="stPlotlyChart"] {
        border: 1px solid var(--line) !important;
        border-radius: 12px !important;
        background: #ffffff !important;
        padding: 1rem 1rem 0.5rem 1rem !important;
      }

      /* Section headings & badges */
      .ttd-section-heading {
        font-size: 14px;
        font-weight: 600;
        color: var(--ink);
        margin: 0;
        font-family: var(--font-sans);
      }
      .ttd-status-bar {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        justify-content: space-between;
        gap: 0.5rem;
        margin: 1.5rem 0 0.7rem 0;
      }
      .ttd-badge-ok {
        display: inline-flex;
        align-items: center;
        padding: 0.2rem 0.6rem;
        border-radius: 6px;
        font-size: 11.5px;
        font-weight: 600;
        color: var(--success-ink);
        background: var(--success-bg);
        border: 1px solid var(--success-border);
      }
      .ttd-badge-err {
        display: inline-flex;
        align-items: center;
        padding: 0.2rem 0.6rem;
        border-radius: 6px;
        font-size: 11.5px;
        font-weight: 600;
        color: var(--danger-ink);
        background: var(--danger-bg);
        border: 1px solid var(--danger-border);
      }
      .ttd-meta-line {
        font-size: 12.5px;
        color: var(--muted);
        margin: 0.55rem 0 0 0;
        line-height: 1.45;
        font-family: var(--font-sans);
      }

      /* Empty state */
      .ttd-empty {
        text-align: center;
        padding: 4.5rem 1.5rem 2rem 1.5rem;
        max-width: 560px;
        margin: 0 auto;
      }
      .ttd-empty-mark {
        width: 52px;
        height: 52px;
        border-radius: 14px;
        background: var(--accent-soft);
        border: 1px solid var(--accent-border);
        display: inline-flex;
        align-items: center;
        justify-content: center;
        margin-bottom: 1.25rem;
        box-shadow: 0 1px 2px rgba(244, 91, 42, 0.08);
      }
      .ttd-empty h1 {
        font-size: clamp(1.75rem, 3.2vw, 2.35rem);
        font-weight: 800;
        letter-spacing: -0.03em;
        line-height: 1.15;
        color: var(--ink);
        margin: 0 0 0.75rem 0;
      }
      .ttd-empty h1 span {
        color: var(--accent);
      }
      .ttd-empty p {
        font-size: 14.5px;
        color: var(--muted);
        line-height: 1.6;
        margin: 0;
      }

      .ttd-scalar-card {
        border: 1px solid var(--line);
        border-radius: 12px;
        padding: 1.5rem 1.75rem;
        background: #ffffff;
      }
      .ttd-scalar-val {
        font-size: 36px;
        font-weight: 800;
        color: var(--ink);
        letter-spacing: -0.03em;
        font-variant-numeric: tabular-nums;
      }

      .ttd-footer {
        margin-top: 3rem;
        padding-top: 1.1rem;
        border-top: 1px solid var(--line);
        display: flex;
        flex-wrap: wrap;
        justify-content: space-between;
        gap: 0.5rem;
        font-size: 12px;
        color: var(--muted-soft);
        font-family: var(--font-sans);
      }

      @media (max-width: 900px) {
        .ttd-header-bar {
          padding-top: 1.15rem;
        }
        .ttd-page-title-wrap {
          padding: 0.35rem 0 0.25rem 0;
          min-height: 44px;
        }
        .ttd-kpi-strip {
          grid-template-columns: repeat(2, minmax(0, 1fr));
          margin: 0 -1rem 1.25rem -1rem;
        }
        .ttd-kpi-cell {
          padding: 0.95rem 1.1rem;
        }
        .ttd-kpi-cell:nth-child(2) {
          border-right: none;
        }
        .ttd-kpi-cell:nth-child(1),
        .ttd-kpi-cell:nth-child(2) {
          border-bottom: 1px solid var(--line);
        }
        .ttd-kpi-value {
          font-size: 21px;
        }
        .block-container,
        [data-testid="stMainBlockContainer"] {
          padding: 0.35rem 1rem 2.5rem 1rem !important;
        }
        .ttd-hairline {
          margin: 0.85rem -1rem 0 -1rem;
        }
      }
    </style>
    """,
    unsafe_allow_html=True,
)


def _safe_columns(weights: List[float], gap: str = "small", vertical_alignment: str = "center"):
    try:
        return st.columns(weights, gap=gap, vertical_alignment=vertical_alignment)
    except TypeError:
        return st.columns(weights, gap=gap)


def init_state() -> None:
    if "db" not in st.session_state:
        st.session_state.db = DatabaseManager()
    if "converter" not in st.session_state:
        st.session_state.converter = TextToSQLConverter()
    if "executor" not in st.session_state:
        st.session_state.executor = QueryExecutor(st.session_state.db)
    if "active_table" not in st.session_state:
        tables = st.session_state.db.list_tables()
        st.session_state.active_table = tables[0] if tables else None
    if "active_view" not in st.session_state:
        st.session_state.active_view = "Analytics"
    if "history" not in st.session_state:
        st.session_state.history: List[Dict[str, Any]] = []
    if "pending_mod" not in st.session_state:
        st.session_state.pending_mod: Optional[PendingModification] = None
    if "pending_meta" not in st.session_state:
        st.session_state.pending_meta: Optional[Dict[str, Any]] = None
    if "last_result" not in st.session_state:
        st.session_state.last_result: Optional[ExecutionResult] = None
    if "last_explanation" not in st.session_state:
        st.session_state.last_explanation = ""
    if "last_parse_error" not in st.session_state:
        st.session_state.last_parse_error: Optional[str] = None
    if "direct_result" not in st.session_state:
        st.session_state.direct_result: Optional[ExecutionResult] = None
    if "nl_query_text" not in st.session_state:
        st.session_state.nl_query_text = ""
    if "direct_sql_text" not in st.session_state:
        st.session_state.direct_sql_text = ""
    if "data_version" not in st.session_state:
        st.session_state.data_version = 0
    if "query_counter" not in st.session_state:
        st.session_state.query_counter = 0
    if "schema_cache" not in st.session_state:
        st.session_state.schema_cache: Dict[str, TableSchema] = {}
    if "preview_cache" not in st.session_state:
        st.session_state.preview_cache: Dict[str, ExecutionResult] = {}


def invalidate_cache() -> None:
    st.session_state.data_version += 1
    st.session_state.schema_cache = {}
    st.session_state.preview_cache = {}


def get_cached_schema(db: DatabaseManager, table_name: str) -> TableSchema:
    key = f"{table_name}::{st.session_state.data_version}"
    if key not in st.session_state.schema_cache:
        st.session_state.schema_cache[key] = extract_table_schema(db, table_name)
    return st.session_state.schema_cache[key]


def get_cached_preview(executor: QueryExecutor, table_name: str) -> ExecutionResult:
    key = f"{table_name}::{st.session_state.data_version}"
    if key not in st.session_state.preview_cache:
        st.session_state.preview_cache[key] = executor.execute(
            f'SELECT * FROM "{table_name}" LIMIT 200;'
        )
    return st.session_state.preview_cache[key]


def record_history(question: str, sql: str, operation: str, status: str, rows: int) -> None:
    st.session_state.history.insert(
        0,
        {
            "question": question,
            "operation": operation,
            "status": status,
            "rows": rows,
            "sql": sql,
        },
    )


def handle_csv_load(uploaded_file: Any) -> None:
    db: DatabaseManager = st.session_state.db
    info = load_csv(uploaded_file, db=db, source_name=uploaded_file.name)
    st.session_state.active_table = info.table_name
    st.session_state.active_view = "Analytics"
    st.session_state.direct_sql_text = f'SELECT * FROM "{info.table_name}" LIMIT 10;'
    st.session_state.pending_mod = None
    st.session_state.pending_meta = None
    st.session_state.last_result = None
    st.session_state.direct_result = None
    st.session_state.last_parse_error = None
    st.session_state.nl_query_text = ""
    invalidate_cache()


def execute_nl_question(question: str, schema: TableSchema) -> None:
    q = (question or "").strip()
    if not q:
        return
    st.session_state.query_counter += 1
    st.session_state.last_parse_error = None
    gen = st.session_state.converter.generate(q, schema)

    if not gen.ok:
        st.session_state.pending_mod = None
        st.session_state.last_result = None
        st.session_state.last_explanation = ""
        st.session_state.last_parse_error = gen.error or "Could not generate SQL for this question."
        record_history(q, "", gen.operation, "PARSE ERROR", 0)
        return

    exec_res = st.session_state.executor.execute(
        gen.sql,
        params=gen.params,
        confirmed=False,
        explanation=gen.explanation,
        preview_where_sql=gen.preview_where_sql,
        preview_where_params=gen.preview_where_params,
    )
    st.session_state.last_explanation = gen.explanation
    if exec_res.requires_confirmation and exec_res.pending_modification is not None:
        st.session_state.pending_mod = exec_res.pending_modification
        st.session_state.pending_meta = {"question": q, "target": "ask"}
        st.session_state.last_result = None
    else:
        st.session_state.pending_mod = None
        st.session_state.pending_meta = None
        st.session_state.last_result = exec_res
        record_history(
            q,
            exec_res.sql,
            exec_res.operation,
            "SUCCESS" if exec_res.success else "BLOCKED",
            exec_res.rows_affected,
        )


def queue_suggestion(text: str) -> None:
    st.session_state.nl_query_text = text
    st.session_state._queued_question = text


def set_active_view(view_key: str) -> None:
    """Update active view and keep mobile radio widget state in sync."""
    st.session_state.active_view = view_key
    st.session_state.mobile_nav_tabs = view_key


def build_smart_suggestions(schema: TableSchema) -> List[str]:
    metric = pick_primary_metric(schema)
    cat = pick_primary_category(schema)
    label = pick_primary_label(schema)
    items: List[str] = ["Show all records"]
    if metric:
        items.append(f"Average {metric.name}")
    if metric and cat and cat.name != metric.name:
        items.append(f"Average {metric.name} by {cat.name}")
    if metric and label:
        items.append(f"Top 5 by {metric.name}")
    items.append("Count rows")
    return items


def render_sidebar(tables: List[str], active_table: Optional[str]) -> None:
    with st.sidebar:
        st.markdown(
            """
            <div class="ttd-side-brand">
              <div class="ttd-logo-mark">
                <svg width="17" height="17" viewBox="0 0 18 18" fill="none" xmlns="http://www.w3.org/2000/svg">
                  <rect x="2" y="10" width="3.2" height="6" rx="1.2" fill="#f45b2a" fill-opacity="0.45"/>
                  <rect x="7.4" y="6.5" width="3.2" height="9.5" rx="1.2" fill="#f45b2a" fill-opacity="0.75"/>
                  <rect x="12.8" y="2.5" width="3.2" height="13.5" rx="1.2" fill="#f45b2a"/>
                </svg>
              </div>
              <div class="ttd-brand-title">TalkToData</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown('<div class="ttd-rail-label">Workspace</div>', unsafe_allow_html=True)
        nav_items = [
            ("Analytics", "Analytics"),
            ("SQL Lab", "SQL Lab"),
            ("Data & Stats", "Dataset & Stats"),
            ("History", "Query History"),
        ]
        current_view = st.session_state.active_view
        for view_key, label in nav_items:
            if st.button(
                label,
                key=f"side_nav_{view_key}",
                type="primary" if current_view == view_key else "secondary",
                use_container_width=True,
                on_click=set_active_view,
                args=(view_key,),
            ):
                pass

        st.markdown('<div class="ttd-rail-label">Tables</div>', unsafe_allow_html=True)
        if not tables:
            st.markdown(
                '<div style="padding:0.25rem 0.65rem;font-size:12.5px;color:#9ca3af;">No CSV loaded yet</div>',
                unsafe_allow_html=True,
            )
        else:
            for tbl in tables:
                is_active = tbl == active_table
                if st.button(
                    tbl,
                    key=f"side_tbl_{tbl}",
                    type="primary" if is_active else "secondary",
                    use_container_width=True,
                ):
                    if tbl != active_table:
                        st.session_state.active_table = tbl
                        st.session_state.direct_sql_text = f'SELECT * FROM "{tbl}" LIMIT 10;'
                        st.session_state.last_result = None
                        st.session_state.direct_result = None
                        st.session_state.pending_mod = None
                        st.session_state.last_parse_error = None
                        st.rerun()


def render_top_header(active_table: Optional[str], schema: Optional[TableSchema]) -> None:
    st.markdown('<div class="ttd-header-bar"></div>', unsafe_allow_html=True)
    if schema is not None and active_table:
        col_title, col_schema, col_upload = _safe_columns([6.0, 1.05, 1.35], gap="small")
        with col_title:
            st.markdown(
                f'<div class="ttd-page-title-wrap">'
                f'<span class="ttd-page-title">{html.escape(schema.table_name)}</span>'
                f'<span class="ttd-page-count">{schema.row_count:,}</span>'
                f"</div>",
                unsafe_allow_html=True,
            )
        with col_schema:
            with st.popover("Schema", use_container_width=True):
                st.markdown(f"**{schema.table_name}** · {schema.row_count:,} rows")
                schema_df = pd.DataFrame(
                    [
                        {
                            "Column": c.name,
                            "Type": c.data_type,
                            "Nulls": c.null_count,
                            "Distinct": c.distinct_count,
                        }
                        for c in schema.columns
                    ]
                )
                st.dataframe(schema_df, hide_index=True, use_container_width=True, key="hdr_schema_df")
        with col_upload:
            st.markdown('<div class="ttd-upload-popover">', unsafe_allow_html=True)
            with st.popover("Upload CSV", use_container_width=True):
                st.markdown("**Upload dataset**")
                up = st.file_uploader(
                    "Select a .csv file to load",
                    type=["csv"],
                    key="hdr_csv_uploader",
                )
                if up is not None and st.button(
                    "Load dataset", type="primary", use_container_width=True, key="hdr_load_btn"
                ):
                    try:
                        handle_csv_load(up)
                        st.rerun()
                    except Exception as exc:
                        st.error(f"Could not load CSV: {exc}")
            st.markdown("</div>", unsafe_allow_html=True)
    else:
        col_title, col_upload = _safe_columns([7.0, 1.4], gap="small")
        with col_title:
            st.markdown(
                '<div class="ttd-page-title-wrap">'
                '<span class="ttd-page-title">Workspace</span>'
                '<span class="ttd-page-count">0</span>'
                "</div>",
                unsafe_allow_html=True,
            )
        with col_upload:
            st.markdown('<div class="ttd-upload-popover">', unsafe_allow_html=True)
            with st.popover("Upload CSV", use_container_width=True):
                st.markdown("**Upload dataset**")
                up = st.file_uploader(
                    "Select a .csv file to load",
                    type=["csv"],
                    key="hdr_empty_uploader",
                )
                if up is not None and st.button(
                    "Load dataset", type="primary", use_container_width=True, key="hdr_empty_load_btn"
                ):
                    try:
                        handle_csv_load(up)
                        st.rerun()
                    except Exception as exc:
                        st.error(f"Could not load CSV: {exc}")
            st.markdown("</div>", unsafe_allow_html=True)

    st.markdown('<hr class="ttd-hairline" />', unsafe_allow_html=True)


def render_kpi_strip(schema: TableSchema) -> None:
    """Clean 4-column stat strip — zero sparklines/zigzags, strictly factual dataset counts."""
    null_total = sum(int(c.null_count) for c in schema.columns)
    cells = [
        ("Rows", f"{schema.row_count:,}"),
        ("Columns", f"{len(schema.columns):,}"),
        ("Numeric Fields", f"{len(schema.numeric_columns):,}"),
        ("Missing Values", f"{null_total:,}"),
    ]
    html_cells = "".join(
        f'<div class="ttd-kpi-cell">'
        f'<div class="ttd-kpi-label">{html.escape(label)}</div>'
        f'<div class="ttd-kpi-value">{html.escape(value)}</div>'
        f"</div>"
        for label, value in cells
    )
    st.markdown(f'<div class="ttd-kpi-strip">{html_cells}</div>', unsafe_allow_html=True)


def render_pending_confirmation(target: str = "ask") -> None:
    pending: Optional[PendingModification] = st.session_state.pending_mod
    meta = st.session_state.pending_meta or {}
    if pending is None or meta.get("target", "ask") != target:
        return

    with st.container(border=True):
        st.warning(
            f"Confirmation required before executing **{pending.operation}**. "
            f"Estimated affected row(s): **{pending.affected_rows_count}**."
        )
        st.code(pending.sql, language="sql")
        if pending.params:
            st.caption(f"Bound parameters: {pending.params}")
        for w in pending.validation.warnings:
            st.error(w)
        if not pending.affected_preview.empty:
            st.markdown("**Affected records preview**")
            st.dataframe(
                pending.affected_preview,
                use_container_width=True,
                hide_index=True,
                key=f"pending_df_{target}_{st.session_state.query_counter}",
            )

        c1, c2 = _safe_columns([1.4, 1.4], gap="small")
        with c1:
            if st.button(
                f"Confirm and run {pending.operation}",
                type="primary",
                use_container_width=True,
                key=f"btn_confirm_{target}",
            ):
                result = st.session_state.executor.execute(
                    pending.sql,
                    params=pending.params,
                    confirmed=True,
                    explanation=pending.explanation,
                )
                st.session_state.query_counter += 1
                if result.success:
                    invalidate_cache()
                if target == "sql":
                    st.session_state.direct_result = result
                else:
                    st.session_state.last_result = result
                    st.session_state.last_explanation = pending.explanation
                record_history(
                    question=str(meta.get("question", pending.sql)),
                    sql=pending.sql,
                    operation=pending.operation,
                    status="CONFIRMED" if result.success else "ERROR",
                    rows=result.rows_affected,
                )
                st.session_state.pending_mod = None
                st.session_state.pending_meta = None
                st.rerun()
        with c2:
            if st.button("Cancel", use_container_width=True, key=f"btn_cancel_{target}"):
                record_history(
                    question=str(meta.get("question", pending.sql)),
                    sql=pending.sql,
                    operation=pending.operation,
                    status="CANCELLED",
                    rows=0,
                )
                st.session_state.pending_mod = None
                st.session_state.pending_meta = None
                st.info("Modification cancelled. No data was changed.")
                st.rerun()


def render_table_header_row(title: str, df: pd.DataFrame, filename: str, key: str) -> None:
    hdr_l, hdr_r = _safe_columns([5.2, 1.15], gap="small", vertical_alignment="center")
    with hdr_l:
        st.markdown(f'<div class="ttd-section-heading">{html.escape(title)}</div>', unsafe_allow_html=True)
    with hdr_r:
        csv_bytes = df.to_csv(index=False).encode("utf-8")
        st.download_button(
            "Export CSV",
            data=csv_bytes,
            file_name=filename,
            mime="text/csv",
            use_container_width=True,
            key=key,
        )


def render_analytics_view(active_table: str, schema: TableSchema) -> None:
    with st.form("nl_query_form", clear_on_submit=False):
        q_col, btn_col = _safe_columns([5.2, 1.15], gap="small", vertical_alignment="center")
        with q_col:
            st.text_input(
                "Ask a question",
                key="nl_query_text",
                label_visibility="collapsed",
                placeholder="Ask in plain English — e.g. average math score by program",
            )
        with btn_col:
            submitted = st.form_submit_button("Run query", type="primary", use_container_width=True)

    if submitted:
        execute_nl_question(st.session_state.nl_query_text, schema)

    suggestions = build_smart_suggestions(schema)
    s_cols = _safe_columns([1.0] * len(suggestions), gap="small")
    for idx, (col, text) in enumerate(zip(s_cols, suggestions)):
        col.button(
            text,
            key=f"sugg_{active_table}_{idx}",
            use_container_width=True,
            on_click=queue_suggestion,
            args=(text,),
        )

    if st.session_state.last_parse_error:
        st.error(st.session_state.last_parse_error)

    render_pending_confirmation(target="ask")

    res: Optional[ExecutionResult] = st.session_state.last_result
    if res is None:
        preview_res = get_cached_preview(st.session_state.executor, active_table)
        if preview_res.success and not preview_res.dataframe.empty:
            st.markdown('<div style="height:14px;"></div>', unsafe_allow_html=True)
            render_table_header_row(
                f"Dataset records ({len(preview_res.dataframe):,} of {schema.row_count:,})",
                preview_res.dataframe,
                f"{active_table}.csv",
                f"dl_preview_{active_table}_{st.session_state.data_version}",
            )
            st.dataframe(
                preview_res.dataframe,
                use_container_width=True,
                hide_index=True,
                key=f"idle_preview_df_{active_table}_{st.session_state.data_version}",
            )
        return

    badge = (
        f'<span class="ttd-badge-ok">{html.escape(res.operation)} · {res.rows_affected:,} row(s)</span>'
        if res.success
        else f'<span class="ttd-badge-err">{html.escape(res.operation)} · Blocked</span>'
    )
    st.markdown(
        f'<div class="ttd-status-bar">'
        f'<span class="ttd-section-heading">Generated SQL</span>'
        f"{badge}"
        f"</div>",
        unsafe_allow_html=True,
    )
    st.code(res.sql, language="sql")

    meta_parts = []
    if res.params:
        meta_parts.append(f"Parameters: {res.params}")
    if st.session_state.last_explanation:
        meta_parts.append(st.session_state.last_explanation)
    if not res.success and res.error:
        st.error(res.error)
    elif meta_parts:
        st.markdown(
            f'<div class="ttd-meta-line">{html.escape(" · ".join(meta_parts))}</div>',
            unsafe_allow_html=True,
        )

    if res.success and not res.dataframe.empty:
        st.markdown('<div style="height:18px;"></div>', unsafe_allow_html=True)
        render_table_header_row(
            f"Results ({len(res.dataframe):,} row(s) · {len(res.dataframe.columns)} col(s))",
            res.dataframe,
            f"{active_table}_result.csv",
            f"dl_result_{st.session_state.query_counter}",
        )
        st.dataframe(
            res.dataframe,
            use_container_width=True,
            hide_index=True,
            key=f"ask_df_{st.session_state.query_counter}",
        )

        # Clean Visualization block: ONLY "Visualization" above chart, ONLY csv/table name below
        viz = build_chart(res.dataframe)
        st.markdown(
            '<div class="ttd-section-heading" style="margin:1.75rem 0 0.85rem 0;">Visualization</div>',
            unsafe_allow_html=True,
        )
        if viz.figure is not None:
            st.plotly_chart(
                viz.figure,
                use_container_width=True,
                config={"displayModeBar": False},
                key=f"ask_chart_{st.session_state.query_counter}",
            )
            st.markdown(
                f'<div class="ttd-meta-line" style="margin-top:0.65rem;">{html.escape(active_table)}</div>',
                unsafe_allow_html=True,
            )
        elif viz.chart_type == "kpi":
            val = res.dataframe.iloc[0, 0]
            col_name = str(res.dataframe.columns[0])
            display_val = f"{val:,.2f}" if isinstance(val, (int, float)) else str(val)
            st.markdown(
                f'<div class="ttd-scalar-card">'
                f'<div class="ttd-kpi-label">{html.escape(col_name)}</div>'
                f'<div class="ttd-scalar-val">{html.escape(display_val)}</div>'
                f"</div>"
                f'<div class="ttd-meta-line" style="margin-top:0.65rem;">{html.escape(active_table)}</div>',
                unsafe_allow_html=True,
            )
        else:
            st.caption(viz.reason)


def render_sql_lab_view(active_table: str) -> None:
    st.markdown(
        '<div class="ttd-meta-line" style="margin:0 0 0.9rem 0;">'
        "Validated via SQLGlot. Only single <strong>SELECT</strong>, <strong>INSERT</strong>, "
        "<strong>UPDATE</strong>, or <strong>DELETE</strong> statements are allowed. "
        "DROP, ALTER, CREATE, PRAGMA, and multi-statements are blocked."
        "</div>",
        unsafe_allow_html=True,
    )
    if not st.session_state.direct_sql_text:
        st.session_state.direct_sql_text = f'SELECT * FROM "{active_table}" LIMIT 10;'

    with st.form("direct_sql_form"):
        st.text_area("SQL statement", key="direct_sql_text", height=140, label_visibility="collapsed")
        sql_submitted = st.form_submit_button("Validate & execute", type="primary")

    if sql_submitted:
        st.session_state.query_counter += 1
        sql_text = st.session_state.direct_sql_text.strip()
        exec_res = st.session_state.executor.execute(sql_text, confirmed=False)
        if exec_res.requires_confirmation and exec_res.pending_modification is not None:
            st.session_state.pending_mod = exec_res.pending_modification
            st.session_state.pending_meta = {"question": sql_text, "target": "sql"}
            st.session_state.direct_result = None
        else:
            st.session_state.pending_mod = None
            st.session_state.direct_result = exec_res
            record_history(
                sql_text,
                exec_res.sql or sql_text,
                exec_res.operation,
                "SUCCESS" if exec_res.success else "BLOCKED",
                exec_res.rows_affected,
            )

    render_pending_confirmation(target="sql")

    d_res: Optional[ExecutionResult] = st.session_state.direct_result
    if d_res is not None:
        if d_res.success:
            st.success(d_res.message)
            if not d_res.dataframe.empty:
                st.dataframe(
                    d_res.dataframe,
                    use_container_width=True,
                    hide_index=True,
                    key=f"direct_df_{st.session_state.query_counter}",
                )
        else:
            st.error(d_res.error or d_res.message)


def render_data_view(active_table: str, schema: TableSchema) -> None:
    preview_res = get_cached_preview(st.session_state.executor, active_table)
    if preview_res.success:
        render_table_header_row(
            f"Preview ({len(preview_res.dataframe)} of {schema.row_count:,} rows)",
            preview_res.dataframe,
            f"{active_table}.csv",
            f"dl_data_{active_table}_{st.session_state.data_version}",
        )
        st.dataframe(
            preview_res.dataframe,
            use_container_width=True,
            hide_index=True,
            key=f"preview_df_{active_table}_{st.session_state.data_version}",
        )
        num_df = preview_res.dataframe.select_dtypes(include="number")
        if not num_df.empty:
            st.markdown(
                '<div class="ttd-section-heading" style="margin:1.5rem 0 0.65rem 0;">Numeric summary statistics</div>',
                unsafe_allow_html=True,
            )
            st.dataframe(
                num_df.describe().round(2),
                use_container_width=True,
                key=f"stats_df_{active_table}_{st.session_state.data_version}",
            )


def render_history_view() -> None:
    if not st.session_state.history:
        st.info("No queries executed in this session yet.")
        return
    st.dataframe(
        pd.DataFrame(st.session_state.history),
        use_container_width=True,
        hide_index=True,
        key=f"history_df_{len(st.session_state.history)}_{st.session_state.query_counter}",
    )
    if st.button("Clear history", key="btn_clear_history"):
        st.session_state.history = []
        st.rerun()


def main() -> None:
    init_state()
    db: DatabaseManager = st.session_state.db
    tables = db.list_tables()
    active_table = st.session_state.active_table
    if active_table and active_table not in tables:
        active_table = tables[0] if tables else None
        st.session_state.active_table = active_table

    render_sidebar(tables, active_table)

    if not active_table or not db.table_exists(active_table):
        render_top_header(None, None)
        st.markdown(
            """
            <div class="ttd-empty">
              <div class="ttd-empty-mark">
                <svg width="24" height="24" viewBox="0 0 18 18" fill="none" xmlns="http://www.w3.org/2000/svg">
                  <rect x="2" y="10" width="3.2" height="6" rx="1.2" fill="#f45b2a" fill-opacity="0.45"/>
                  <rect x="7.4" y="6.5" width="3.2" height="9.5" rx="1.2" fill="#f45b2a" fill-opacity="0.75"/>
                  <rect x="12.8" y="2.5" width="3.2" height="13.5" rx="1.2" fill="#f45b2a"/>
                </svg>
              </div>
              <h1>Ask questions.<br/><span>Discover answers.</span></h1>
              <p>Upload a CSV dataset to explore your data in plain English, review validated SQL before any edits, and generate clean interactive charts.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        _, mid, _ = _safe_columns([1.2, 2.6, 1.2])
        with mid:
            up_main = st.file_uploader("Upload a .csv dataset", type=["csv"], key="empty_csv_uploader")
            if up_main is not None and st.button(
                "Load dataset", type="primary", use_container_width=True, key="empty_load_btn"
            ):
                try:
                    handle_csv_load(up_main)
                    st.rerun()
                except Exception as exc:
                    st.error(f"Could not load CSV: {exc}")
        return

    schema = get_cached_schema(db, active_table)

    queued_q = st.session_state.pop("_queued_question", None)
    if queued_q:
        set_active_view("Analytics")
        execute_nl_question(queued_q, schema)

    render_top_header(active_table, schema)
    render_kpi_strip(schema)

    # Mobile-only nav (hidden on desktop where the sidebar is shown — synced cleanly via on_change)
    views = ["Analytics", "SQL Lab", "Data & Stats", "History"]
    if "mobile_nav_tabs" not in st.session_state or st.session_state.mobile_nav_tabs not in views:
        st.session_state.mobile_nav_tabs = st.session_state.active_view

    def _on_mobile_tab_change() -> None:
        st.session_state.active_view = st.session_state.mobile_nav_tabs

    st.radio(
        "Workspace view",
        views,
        horizontal=True,
        label_visibility="collapsed",
        key="mobile_nav_tabs",
        on_change=_on_mobile_tab_change,
    )

    active_view = st.session_state.active_view
    if active_view == "Analytics":
        render_analytics_view(active_table, schema)
    elif active_view == "SQL Lab":
        render_sql_lab_view(active_table)
    elif active_view == "Data & Stats":
        render_data_view(active_table, schema)
    elif active_view == "History":
        render_history_view()

    st.markdown(
        '<div class="ttd-footer">'
        "<span>TalkToData</span>"
        "<span>Natural-language SQL analytics</span>"
        "</div>",
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()
