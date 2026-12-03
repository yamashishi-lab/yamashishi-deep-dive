import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import numpy as np
import hashlib, hmac, json, re, time, html, math, urllib.parse
from concurrent.futures import ThreadPoolExecutor, as_completed

from core_crypto import (
    now_jst, now_utc, ADMIN_EMAIL, ADMIN_PASS, SECRET_KEY,
    GEMINI_MODELS, GEMINI_MODEL_DISPLAY_NAMES,
    CRYPTO_GENRES, CRYPTO_CORE_TICKERS, CRYPTO_METADATA_CACHE,
    get_style_spec, normalize_symbol, resolve_crypto_metadata,
    round_crypto_px, fmt_usdt, fmt_jpy, fmt_dual_px, fmt_qty, get_crypto_session_regime,
    fetch_usdjpy_rate, fetch_fear_and_greed, fetch_all_derivatives_bulk,
    fetch_crypto_derivatives_metrics, fetch_orderbook_depth, compute_key_levels,
    inject_force_scroll_top_js,
    fetch_crypto_ohlcv, fetch_crypto_5m_cached, fetch_crypto_15m_cached, fetch_crypto_1d_cached, fetch_crypto_1wk_cached,
    fetch_exchange_spot_tickers, fetch_crypto_news_feed,
    fetch_crypto_ipo_announcements, fetch_recent_crypto_listings, fetch_crypto_ieo_news_feed,
    load_symbol_intel, sync_lab_to_shared,
    db_get, db_set, db_prefetch_keys,
    record_system_error, get_system_error_logs, clear_system_error_logs,
    load_gemini_cfg, save_llm_encrypted, call_real_llm_api, test_single_llm_api,
    gen_code, gen_tok, clean_k, sanitize_api_key, hash_pin, verify_pin,
    get_raw_header_fp, get_client_fp
)
import deep_dive_crypto

st.set_page_config(
    page_title="YAMASHISHI CRYPTO LAB",
    page_icon="⚡",
    layout="centered",
    initial_sidebar_state="collapsed"
)

# 起動時コアキー一括プリフェッチ（Supabase直列REST待ち解消）
db_prefetch_keys([
    "crypto_mem",
    "crypto_sec",
    "crypto_llm",
    "crypto_oi_snapshots_v1",
    "crypto_ai_council_cache_v1",
])


@st.cache_data(ttl=300)
def fetch_crypto_1h_cached(sym: str, limit: int = 720) -> pd.DataFrame:
    return fetch_crypto_ohlcv(sym, "1h", limit)


# =========================================================================
# 1. CSS（スリム固定ボタン・横4列ドック・実板＆BTCレジーム高密度デザイン）
# =========================================================================
def inject_crypto_lab_css():
    css = """@import url('https://fonts.googleapis.com/css2?family=Cinzel:wght@600;800&family=Plus+Jakarta+Sans:wght@400;600;800&family=JetBrains+Mono:wght@500;700;800&display=swap');
html,body,[class*="css"]{font-family:'Plus Jakarta Sans',sans-serif;font-size:14px;background-color:#070b14;color:#e2e8f0;}
[data-stale="true"], .stApp, [data-testid="stAppViewContainer"], section.main, [data-testid="stVerticalBlock"] { opacity: 1 !important; transition: none !important; filter: none !important; }
[data-testid="stStatusWidget"]{opacity:0!important;pointer-events:none!important;}
.block-container{padding-top:2.85rem!important;}
div[data-baseweb="popover"],div[data-baseweb="menu"],div[role="listbox"],ul[role="listbox"]{z-index:2147483647!important;pointer-events:auto!important;}
header[data-testid="stHeader"]{background:transparent!important;pointer-events:none!important;height:3.2rem!important;z-index:999980!important;}
header[data-testid="stHeader"] [data-testid="stToolbar"],header[data-testid="stHeader"] [data-testid="stActionButtons"]{display:none!important;}
section[data-testid="stSidebar"]{position:fixed!important;top:0!important;left:0!important;height:100vh!important;z-index:999995!important;width:330px!important;max-width:88vw!important;min-width:320px!important;background:rgba(7,11,20,0.98)!important;backdrop-filter:blur(22px)!important;border-right:1px solid rgba(56,189,248,0.35)!important;visibility:visible!important;transition:transform 0.24s cubic-bezier(0.4,0,0.2,1)!important;}
section[data-testid="stSidebar"]:not([aria-expanded="true"]){transform:translateX(-120%)!important;pointer-events:none!important;}
section[data-testid="stSidebar"][aria-expanded="true"]{transform:translateX(0)!important;pointer-events:auto!important;}
section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"]{pointer-events:auto!important;}
[data-testid="collapsedControl"],[data-testid="stSidebarCollapsedControl"],[data-testid="stSidebarCollapseButton"],header button[kind="headerNoPadding"],section[data-testid="stSidebar"] button[aria-label*="Close"],section[data-testid="stSidebar"] button[aria-label*="閉じる"],section[data-testid="stSidebar"] [data-testid="stSidebarCollapseButton"]{display:none!important;opacity:0!important;position:absolute!important;width:0!important;height:0!important;overflow:hidden!important;pointer-events:none!important;z-index:-1!important;}
section[data-testid="stSidebar"]+div,section.main,.stApp>header+div>div{margin-left:0!important;width:100%!important;max-width:100%!important;}
.sidebar-section-card{background:rgba(15,23,42,0.72);border:1px solid rgba(56,189,248,0.22);border-radius:10px;padding:10px 12px;margin-bottom:12px;}
.sidebar-header-badge{font-family:'JetBrains Mono',monospace;font-size:10px;font-weight:800;color:#38bdf8;letter-spacing:1px;margin-bottom:6px;display:flex;align-items:center;gap:5px;}
.stButton > button, .stFormSubmitButton > button{min-height:30px!important;padding:3px 10px!important;font-size:11.5px!important;font-weight:700!important;border-radius:7px!important;transition:transform 0.12s ease, border-color 0.12s ease, background-color 0.12s ease!important;-webkit-tap-highlight-color:transparent!important;}
.stButton > button:active, .stFormSubmitButton > button:active{transform:scale(0.97)!important;}
.fixed-top-nav-bar{position:fixed!important;top:8px!important;left:50%!important;transform:translateX(-50%)!important;z-index:999980!important;width:min(168px,calc(100vw - 8.5rem))!important;background:transparent!important;border:none!important;margin:0!important;padding:0!important;pointer-events:auto!important;}
div[data-testid="stElementContainer"]:has(div.top-nav-marker),div.element-container:has(div.top-nav-marker){display:none!important;height:0!important;margin:0!important;padding:0!important;border:none!important;}
.fixed-top-nav-bar div[data-testid="stHorizontalBlock"]{background:transparent!important;border:none!important;width:100%!important;display:flex!important;justify-content:center!important;}
.fixed-top-nav-bar button{width:100%!important;height:28px!important;min-height:28px!important;max-height:28px!important;padding:0 12px!important;background:rgba(11,15,25,0.92)!important;color:#7dd3fc!important;border:1.5px solid rgba(56,189,248,0.55)!important;border-radius:8px!important;box-shadow:0 4px 14px rgba(0,0,0,0.65),0 0 10px rgba(56,189,248,0.2)!important;font-family:'JetBrains Mono',monospace!important;font-size:11px!important;font-weight:800!important;letter-spacing:0.6px!important;cursor:pointer!important;}
.fixed-top-nav-bar button:hover{background:rgba(15,23,42,0.98)!important;border-color:#38bdf8!important;color:#ffffff!important;}
div[data-testid="stElementContainer"]:has(div.top-breaking-news-marker),div.element-container:has(div.top-breaking-news-marker){display:none!important;height:0!important;margin:0!important;padding:0!important;}
div[data-testid="stElementContainer"]:has(div.top-breaking-news-marker) + div[data-testid="stElementContainer"] button,
div.element-container:has(div.top-breaking-news-marker) + div.element-container button{
    width:100%!important;background:linear-gradient(90deg,rgba(127,29,29,0.95) 0%,rgba(185,28,28,0.95) 55%,rgba(127,29,29,0.95) 100%)!important;
    color:#ffffff!important;font-weight:800!important;font-size:11px!important;border:1px solid rgba(252,165,165,0.75)!important;border-left:4px solid #fde047!important;border-radius:7px!important;padding:4px 10px!important;min-height:30px!important;height:30px!important;margin-top:2px!important;margin-bottom:6px!important;justify-content:flex-start!important;overflow:hidden!important;white-space:nowrap!important;text-overflow:ellipsis!important;
}
div[data-testid="stElementContainer"]:has(div.card-action-dock-marker),div.element-container:has(div.card-action-dock-marker){display:none!important;height:0!important;margin:0!important;padding:0!important;}
div[data-testid="stElementContainer"]:has(div.card-action-dock-marker) + div[data-testid="stHorizontalBlock"],
div.element-container:has(div.card-action-dock-marker) + div[data-testid="stHorizontalBlock"]{
    display:grid!important;grid-template-columns:repeat(4,1fr)!important;gap:4px!important;margin-top:2px!important;margin-bottom:8px!important;background:rgba(7,11,20,0.85)!important;border:1px solid rgba(56,189,248,0.22)!important;border-radius:8px!important;padding:4px!important;
}
div[data-testid="stElementContainer"]:has(div.card-action-dock-marker) + div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"],
div[data-testid="stElementContainer"]:has(div.card-action-dock-marker) + div[data-testid="stHorizontalBlock"] > div[data-testid="column"],
div.element-container:has(div.card-action-dock-marker) + div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"],
div.element-container:has(div.card-action-dock-marker) + div[data-testid="stHorizontalBlock"] > div[data-testid="column"]{
    width:100%!important;min-width:0!important;flex:unset!important;
}
div[data-testid="stElementContainer"]:has(div.card-action-dock-marker) + div[data-testid="stHorizontalBlock"] [data-testid="stVerticalBlock"]{gap:0!important;}
div[data-testid="stElementContainer"]:has(div.card-action-dock-marker) + div[data-testid="stHorizontalBlock"] button,
div.element-container:has(div.card-action-dock-marker) + div[data-testid="stHorizontalBlock"] button{
    height:26px!important;min-height:26px!important;max-height:26px!important;padding:0 4px!important;font-family:'Plus Jakarta Sans','JetBrains Mono',sans-serif!important;font-size:10.2px!important;font-weight:800!important;border-radius:6px!important;background:linear-gradient(180deg,rgba(15,23,42,0.95) 0%,rgba(2,6,23,0.98) 100%)!important;color:#e2e8f0!important;border:1px solid rgba(56,189,248,0.32)!important;white-space:nowrap!important;overflow:hidden!important;text-overflow:ellipsis!important;
}
div[data-testid="stElementContainer"]:has(div.card-action-dock-marker) + div[data-testid="stHorizontalBlock"] button[kind="primary"],
div.element-container:has(div.card-action-dock-marker) + div[data-testid="stHorizontalBlock"] button[kind="primary"]{
    background:linear-gradient(135deg,rgba(14,116,144,0.48) 0%,rgba(30,58,138,0.58) 100%)!important;border:1px solid rgba(56,189,248,0.75)!important;color:#7dd3fc!important;
}
div[data-testid="stElementContainer"]:has(div.ieo-action-dock-marker),div.element-container:has(div.ieo-action-dock-marker){display:none!important;height:0!important;margin:0!important;padding:0!important;}
div[data-testid="stElementContainer"]:has(div.ieo-action-dock-marker) + div[data-testid="stHorizontalBlock"],
div.element-container:has(div.ieo-action-dock-marker) + div[data-testid="stHorizontalBlock"]{
    display:grid!important;grid-template-columns:repeat(3,1fr)!important;gap:4px!important;margin-top:2px!important;margin-bottom:8px!important;background:rgba(7,11,20,0.85)!important;border:1px solid rgba(168,85,247,0.28)!important;border-radius:8px!important;padding:4px!important;
}
div[data-testid="stElementContainer"]:has(div.ieo-action-dock-marker) + div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"],
div[data-testid="stElementContainer"]:has(div.ieo-action-dock-marker) + div[data-testid="stHorizontalBlock"] > div[data-testid="column"],
div.element-container:has(div.ieo-action-dock-marker) + div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"],
div.element-container:has(div.ieo-action-dock-marker) + div[data-testid="stHorizontalBlock"] > div[data-testid="column"]{
    width:100%!important;min-width:0!important;flex:unset!important;
}
div[data-testid="stElementContainer"]:has(div.ieo-action-dock-marker) + div[data-testid="stHorizontalBlock"] [data-testid="stVerticalBlock"]{gap:0!important;}
div[data-testid="stElementContainer"]:has(div.ieo-action-dock-marker) + div[data-testid="stHorizontalBlock"] button,
div.element-container:has(div.ieo-action-dock-marker) + div[data-testid="stHorizontalBlock"] button{
    height:26px!important;min-height:26px!important;max-height:26px!important;padding:0 4px!important;font-family:'Plus Jakarta Sans','JetBrains Mono',sans-serif!important;font-size:10.2px!important;font-weight:800!important;border-radius:6px!important;background:linear-gradient(180deg,rgba(15,23,42,0.95) 0%,rgba(2,6,23,0.98) 100%)!important;color:#e2e8f0!important;border:1px solid rgba(168,85,247,0.38)!important;white-space:nowrap!important;overflow:hidden!important;text-overflow:ellipsis!important;
}
div[data-testid="stElementContainer"]:has(div.ieo-action-dock-marker) + div[data-testid="stHorizontalBlock"] button[kind="primary"],
div.element-container:has(div.ieo-action-dock-marker) + div[data-testid="stHorizontalBlock"] button[kind="primary"]{
    background:linear-gradient(135deg,rgba(88,28,135,0.55) 0%,rgba(30,58,138,0.58) 100%)!important;border:1px solid rgba(192,132,252,0.75)!important;color:#e9d5ff!important;
}
div[data-testid="stElementContainer"]:has(div.ieo-ann-dock-marker),div.element-container:has(div.ieo-ann-dock-marker){display:none!important;height:0!important;margin:0!important;padding:0!important;}
div[data-testid="stElementContainer"]:has(div.ieo-ann-dock-marker) + div[data-testid="stHorizontalBlock"],
div.element-container:has(div.ieo-ann-dock-marker) + div[data-testid="stHorizontalBlock"]{
    display:grid!important;grid-template-columns:repeat(2,1fr)!important;gap:4px!important;margin-top:2px!important;margin-bottom:8px!important;background:rgba(7,11,20,0.85)!important;border:1px solid rgba(56,189,248,0.24)!important;border-radius:8px!important;padding:4px!important;
}
div[data-testid="stElementContainer"]:has(div.ieo-ann-dock-marker) + div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"],
div[data-testid="stElementContainer"]:has(div.ieo-ann-dock-marker) + div[data-testid="stHorizontalBlock"] > div[data-testid="column"],
div.element-container:has(div.ieo-ann-dock-marker) + div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"],
div.element-container:has(div.ieo-ann-dock-marker) + div[data-testid="stHorizontalBlock"] > div[data-testid="column"]{
    width:100%!important;min-width:0!important;flex:unset!important;
}
div[data-testid="stElementContainer"]:has(div.ieo-ann-dock-marker) + div[data-testid="stHorizontalBlock"] [data-testid="stVerticalBlock"]{gap:0!important;}
div[data-testid="stElementContainer"]:has(div.ieo-ann-dock-marker) + div[data-testid="stHorizontalBlock"] button,
div.element-container:has(div.ieo-ann-dock-marker) + div[data-testid="stHorizontalBlock"] button{
    height:26px!important;min-height:26px!important;max-height:26px!important;padding:0 6px!important;font-family:'Plus Jakarta Sans','JetBrains Mono',sans-serif!important;font-size:10.5px!important;font-weight:800!important;border-radius:6px!important;background:linear-gradient(180deg,rgba(15,23,42,0.95) 0%,rgba(2,6,23,0.98) 100%)!important;color:#7dd3fc!important;border:1px solid rgba(56,189,248,0.36)!important;white-space:nowrap!important;overflow:hidden!important;text-overflow:ellipsis!important;
}
div[data-testid="stPills"] > div, div[data-testid="stPills"] [role="radiogroup"], div[data-testid="stRadio"] [role="radiogroup"]{display:flex!important;flex-wrap:nowrap!important;overflow-x:auto!important;scrollbar-width:none!important;gap:5px!important;padding-bottom:3px!important;}
div[data-testid="stPills"] > div::-webkit-scrollbar, div[data-testid="stPills"] [role="radiogroup"]::-webkit-scrollbar, div[data-testid="stRadio"] [role="radiogroup"]::-webkit-scrollbar{display:none!important;}
div[data-testid="stPills"] button, div[data-testid="stRadio"] label{flex-shrink:0!important;white-space:nowrap!important;font-size:11px!important;padding:4px 9px!important;min-height:28px!important;}
.brand-luxury{font-family:'Cinzel',serif!important;font-size:clamp(15.5px,4.2vw,22px)!important;font-weight:800!important;letter-spacing:clamp(1px,0.5vw,2.5px)!important;background:linear-gradient(90deg,#f8fafc 0%,#38bdf8 50%,#a855f7 100%);-webkit-background-clip:text;-webkit-text-fill-color:transparent;line-height:1.25;white-space:nowrap!important;display:block;width:100%;}
.glass-header{background:radial-gradient(circle at top right,rgba(168,85,247,0.14),transparent 60%),linear-gradient(145deg,#0f172a 0%,#070b14 100%);border:1px solid rgba(148,163,184,0.2);border-radius:12px;padding:10px 13px;margin-bottom:6px;box-shadow:0 8px 24px rgba(0,0,0,0.5);}
.btc-guard-banner{border-radius:8px;padding:6px 10px;margin-top:6px;font-size:11px;font-weight:800;display:flex;align-items:center;justify-content:space-between;gap:6px;flex-wrap:wrap;}
.lab-thin-ribbon{display:flex!important;flex-wrap:nowrap!important;align-items:center!important;overflow-x:auto!important;-webkit-overflow-scrolling:touch!important;scrollbar-width:none!important;gap:6px!important;padding:3px 2px!important;margin-bottom:6px!important;white-space:nowrap!important;}
.lab-thin-ribbon::-webkit-scrollbar{display:none!important;}
.lab-ribbon-chip{display:inline-flex;align-items:center;gap:4px;background:rgba(15,23,42,0.88);border:1px solid rgba(148,163,184,0.2);border-radius:6px;padding:3px 8px;font-family:'JetBrains Mono',monospace;font-variant-numeric:tabular-nums;font-size:10.5px;flex-shrink:0;}
.ieo-sec-header{background:linear-gradient(90deg,rgba(30,41,59,0.92) 0%,rgba(15,23,42,0.88) 100%);border:1px solid rgba(56,189,248,0.28);border-left:4px solid #a855f7;border-radius:9px;padding:7px 11px;margin-top:10px;margin-bottom:6px;display:flex;justify-content:space-between;align-items:center;gap:6px;flex-wrap:wrap;}
.rank-card{background:linear-gradient(180deg,#0f172a 0%,#070b14 100%)!important;color:#f8fafc!important;border-radius:12px;padding:10px 12px;margin-top:6px;margin-bottom:3px;box-shadow:0 8px 22px rgba(0,0,0,0.55);border:1px solid rgba(148,163,184,0.22);border-left:4px solid #10b981;font-variant-numeric:tabular-nums;}
.rank-card.card-dd-fused{border-left-color:#f97316;box-shadow:0 8px 24px rgba(0,0,0,0.58),inset 0 1px 0 rgba(249,115,22,0.22);}
.rank-card.card-btc-guard{border-left-color:#ef4444;}
.card-top-meta{display:flex;align-items:center;justify-content:space-between;gap:4px;flex-wrap:wrap;margin-bottom:4px;}
.card-hero-row{display:flex;justify-content:space-between;align-items:flex-start;gap:8px;}
.card-kpi-right{text-align:right;flex-shrink:0;font-family:'JetBrains Mono',monospace;font-variant-numeric:tabular-nums;background:rgba(2,6,23,0.72);border:1px solid rgba(148,163,184,0.2);border-radius:8px;padding:4px 7px;}
.prob-badge{font-family:'JetBrains Mono',monospace;font-size:11px;font-weight:800;color:#38bdf8!important;}
.expect-badge{font-family:'JetBrains Mono',monospace;font-size:clamp(15.5px,4vw,18px);font-weight:900;color:#fde047!important;line-height:1.1;}
.card-expect-bar-bg{width:100%;height:4px;background:rgba(15,23,42,0.95);border-radius:3px;overflow:hidden;margin-top:5px;border:1px solid rgba(148,163,184,0.16);}
.card-expect-bar-fill{height:100%;border-radius:3px;}
.card-mtf-strip{display:flex;align-items:center;justify-content:space-between;gap:6px;background:rgba(15,23,42,0.76);border:1px solid rgba(56,189,248,0.18);border-radius:6px;padding:3px 7px;margin-top:5px;font-family:'JetBrains Mono',monospace;font-size:9.8px;color:#cbd5e1;overflow-x:auto;scrollbar-width:none;white-space:nowrap;}
.card-mtf-strip::-webkit-scrollbar{display:none!important;}
.card-action-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:4px;background:rgba(2,6,23,0.85);border:1px solid rgba(148,163,184,0.18);border-radius:8px;padding:5px;margin-top:5px;text-align:center;font-family:'JetBrains Mono',monospace;font-variant-numeric:tabular-nums;}
@media (max-width:640px){.card-action-grid{grid-template-columns:repeat(2,1fr);}}
.card-action-cell{padding:2px 4px;background:rgba(15,23,42,0.52);border-radius:5px;}
.card-action-lbl{font-size:9px;color:#94a3b8;font-family:'Plus Jakarta Sans',sans-serif;font-weight:700;}
.card-action-val{font-size:11px;font-weight:800;margin-top:1px;}
.card-rr-track-wrap{margin-top:5px;background:rgba(2,6,23,0.75);border:1px solid rgba(148,163,184,0.16);border-radius:6px;padding:3px 7px;font-family:'JetBrains Mono',monospace;font-size:9px;}
.card-rr-bar{position:relative;width:100%;height:5px;background:linear-gradient(90deg,rgba(239,68,68,0.45) 0%,rgba(56,189,248,0.45) 45%,rgba(250,204,21,0.5) 72%,rgba(16,185,129,0.55) 100%);border-radius:3px;margin:2px 0;}
.card-rr-pin{position:absolute;top:-2.5px;width:3px;height:10px;border-radius:2px;transform:translateX(-50%);}
.card-perf-strip{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:4px;background:rgba(15,23,42,0.82);border:1px solid rgba(56,189,248,0.22);border-radius:6px;padding:4px 8px;margin-top:5px;font-family:'JetBrains Mono',monospace;font-variant-numeric:tabular-nums;font-size:10.2px;color:#cbd5e1;}
.quant-detail-drawer{margin-top:6px;background:rgba(2,6,23,0.7);border:1px solid rgba(148,163,184,0.16);border-radius:7px;padding:5px 8px;}
.quant-detail-drawer summary{font-size:10.5px;font-weight:700;color:#7dd3fc;cursor:pointer;list-style:none;}
.order-ticket-box{background:linear-gradient(135deg,#0f172a 0%,#082f49 100%);border:1.5px solid #38bdf8;border-radius:10px;padding:10px 12px;margin-bottom:10px;box-shadow:0 4px 16px rgba(56,189,248,0.18);font-variant-numeric:tabular-nums;}
.order-ticket-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:6px;margin-top:6px;}
.order-ticket-cell{background:rgba(2,6,23,0.82);border:1px solid rgba(148,163,184,0.22);border-radius:6px;padding:6px 8px;font-family:'JetBrains Mono',monospace;}
.ext-link-row{display:flex;flex-wrap:wrap;gap:6px;margin-top:8px;}
.ext-link-pill{display:inline-flex;align-items:center;gap:4px;background:rgba(15,23,42,0.95);border:1px solid rgba(56,189,248,0.45);border-radius:6px;padding:4px 9px;font-family:'JetBrains Mono',monospace;font-size:10.5px;font-weight:800;color:#7dd3fc!important;text-decoration:none!important;}
.admin-table-container{width:100%;overflow-x:auto;background:#0b0f19;border:1px solid rgba(56,189,248,0.25);border-radius:10px;margin-top:6px;}
.admin-table{width:100%;border-collapse:collapse;font-size:11px;text-align:left;color:#e2e8f0;}
.admin-table th{background:#1e293b;color:#38bdf8;padding:7px 9px;border-bottom:1px solid rgba(56,189,248,0.3);font-weight:700;white-space:nowrap;}
.admin-table td{padding:7px 9px;border-bottom:1px solid rgba(148,163,184,0.1);white-space:nowrap;}
.ai-council-box{background:#080c16;border:1px solid rgba(56,189,248,0.35);border-radius:10px;padding:12px;margin-top:10px;}
.ai-engine-status-pill{background:rgba(16,185,129,0.12);border:1px solid rgba(16,185,129,0.4);color:#6ee7b7;font-size:10.5px;font-weight:700;padding:4px 10px;border-radius:6px;margin-bottom:8px;display:block;}
.council-scroll-window{max-height:420px;overflow-y:auto;padding-right:6px;display:flex;flex-direction:column;gap:6px;}
.chat-bubble-ai,.chat-bubble-user,.chat-bubble-agree,.chat-bubble-doubt,.chat-bubble-rage{padding:9px 12px;border-radius:8px;margin-bottom:4px;font-size:12px;line-height:1.5;word-break:break-word;}
.chat-bubble-ai{background:rgba(15,23,42,0.9);border-left:3px solid #38bdf8;}
.chat-bubble-agree{background:rgba(6,78,59,0.68);border-left:3px solid #10b981;}
.chat-bubble-doubt{background:rgba(120,53,15,0.68);border-left:3px solid #f59e0b;}
.chat-bubble-rage{background:rgba(127,29,29,0.68);border-left:3px solid #ef4444;}
.chat-bubble-user{background:rgba(56,189,248,0.24);border-left:4px solid #38bdf8;padding:10px 14px;border-radius:8px;}
.round-divider{font-size:11px;font-weight:800;color:#94a3b8;text-align:center;margin:6px 0;letter-spacing:1px;}
.beginner-action-box{background:rgba(16,185,129,0.12);border:1px solid rgba(16,185,129,0.4);border-radius:10px;padding:12px 14px;font-size:12px;line-height:1.7;color:#d1fae5;}
.pill-badge{font-size:9.5px;padding:1.5px 5px;border-radius:5px;border:1px solid rgba(148,163,184,0.28);margin-right:3px;display:inline-block;white-space:nowrap!important;font-family:'JetBrains Mono',monospace;}
.consensus-banner{background:#0f172a;border:1px solid rgba(250,204,21,0.4);border-radius:10px;padding:12px;margin-top:10px;}
.svg-chart-wrap{background:#020617;border:1px solid rgba(56,189,248,0.32);border-radius:10px;padding:8px 10px;margin-top:8px;margin-bottom:8px;overflow-x:auto;}
.manual-card{background:#0f172a;border:1px solid rgba(56,189,248,0.28);border-left:4px solid #38bdf8;border-radius:10px;padding:12px 14px;margin-bottom:10px;}
.disclaimer-banner{background:rgba(15,23,42,0.65);border:1px solid rgba(148,163,184,0.15);border-radius:8px;padding:10px 14px;margin-top:25px;font-size:11px;line-height:1.6;color:#94a3b8;}
"""
    st.markdown(f'<div id="page_top_anchor"></div><style>{css}</style>', unsafe_allow_html=True)


inject_crypto_lab_css()


# =========================================================================
# 2. 認証 ＆ 端末ワンタップ登録・会員ストレージ
# =========================================================================
def load_mem() -> dict:
    db = db_get("crypto_mem", {})
    if not isinstance(db, dict):
        db = {}
    adm = ADMIN_EMAIL.strip().lower()
    if adm and adm not in db:
        ns = now_jst().strftime("%Y-%m-%d %H:%M")
        db[adm] = {
            "name": "管理者", "email": adm, "status": "approved",
            "passcode": gen_code(adm), "pin_hash": hash_pin("0000", adm),
            "applied_at": ns, "approved_at": ns, "bio_enabled": False,
            "deep_dive_status": "approved", "deep_dive_allowed": True
        }
        db_set("crypto_mem", db)
    return db


def load_sec() -> dict:
    return db_get("crypto_sec", {"device_bio_map": {}})


def register_device_token(user_email: str, tok: str = ""):
    em_c = user_email.strip().lower()
    if not em_c:
        return
    db, sec = load_mem(), load_sec()
    rhfp, cfp = get_raw_header_fp(), get_client_fp()
    t_val = tok or gen_tok(em_c, "crypto_session")
    if em_c in db:
        db[em_c]["bio_enabled"] = True
        db_set("crypto_mem", db)
    bmap = sec.setdefault("device_bio_map", {})
    entry = {"email": em_c, "token": t_val, "fp": cfp, "raw_hfp": rhfp, "updated_ts": int(time.time())}
    bmap[rhfp] = entry
    bmap[cfp] = entry
    db_set("crypto_sec", sec)


def check_auth():
    qu = st.query_params.get("u", "").strip().lower()
    qt = st.query_params.get("t", "").strip()
    if "authenticated_user" not in st.session_state:
        st.session_state["authenticated_user"] = None
    db = load_mem()
    adm_c = ADMIN_EMAIL.strip().lower()

    if not st.session_state["authenticated_user"] and qu and qt:
        if hmac.compare_digest(qt, gen_tok(qu, "crypto_session")) and ((db.get(qu) and db[qu].get("status") == "approved") or (adm_c and qu == adm_c)):
            st.session_state["authenticated_user"] = qu

    if st.session_state["authenticated_user"]:
        cu = st.session_state["authenticated_user"]
        kt = gen_tok(cu, "crypto_session")
        if st.query_params.get("u") != cu or st.query_params.get("t") != kt:
            st.query_params["u"], st.query_params["t"] = cu, kt
        return True

    st.markdown('<style>section[data-testid="stSidebar"]{display:none!important;}#yamashishi-floating-sidebar-btn{display:none!important;}</style>', unsafe_allow_html=True)
    st.markdown(
        '<div class="glass-header" style="text-align:center;padding:18px 12px;">'
        '<div class="brand-luxury">YAMASHISHI CRYPTO LAB</div>'
        '<div style="font-size:11px;color:#94a3b8;margin-top:4px;">SPOT LONG 3-TIER MTF × REALTIME EXCHANGE WS TERMINAL v4.5</div>'
        '</div>',
        unsafe_allow_html=True
    )

    sec = load_sec()
    cfp, rhfp = get_client_fp(), get_raw_header_fp()
    mp = sec.get("device_bio_map", {}).get(cfp) or sec.get("device_bio_map", {}).get(rhfp)
    if st.button("🔑 登録済み端末：環境ハッシュ / ワンタップで即ログイン", use_container_width=True, type="primary"):
        if mp and mp.get("email"):
            tem = mp["email"].strip().lower()
            urec = db.get(tem, {})
            if (urec and urec.get("status") == "approved") or (adm_c and tem == adm_c):
                kt = gen_tok(tem, "crypto_session")
                register_device_token(tem, kt)
                st.session_state["authenticated_user"] = tem
                st.query_params["u"], st.query_params["t"] = tem, kt
                st.rerun()
        st.warning("⚠️ この端末は未登録です。初回は下のフォームから専用コードでログインしてください。")

    tab_login, tab_apply, tab_vault = st.tabs(["🔑 コードログイン", "📩 新規会員登録申請", "🔐 承認確認・コード照会"])
    with tab_login:
        with st.form("crypto_login"):
            ie = st.text_input("📧 登録メールアドレス", placeholder="your@email.com")
            ic = st.text_input("🔑 専用アクセスコード", type="password")
            if st.form_submit_button("🔓 認証してクリプトターミナルを起動", use_container_width=True):
                cm = ie.strip().lower()
                rec = db.get(cm)
                is_adm = bool(adm_c and cm == adm_c and hmac.compare_digest(ic.strip(), ADMIN_PASS))
                is_mem = bool(rec and rec.get("status") == "approved" and hmac.compare_digest(ic.strip().upper(), gen_code(cm)))
                if is_adm or is_mem:
                    kt = gen_tok(cm, "crypto_session")
                    register_device_token(cm, kt)
                    st.session_state["authenticated_user"] = cm
                    st.query_params["u"], st.query_params["t"] = cm, kt
                    st.rerun()
                else:
                    st.warning("⚠️ 未承認または専用アクセスコードが異なります。")
    with tab_apply:
        with st.form("crypto_apply"):
            an = st.text_input("👤 お名前")
            am = st.text_input("📧 メールアドレス")
            apin = st.text_input("🔢 秘密の4桁暗証番号 (PIN・数字4桁)", type="password", max_chars=4)
            if st.form_submit_button("📨 会員登録を申請する", use_container_width=True):
                if "@" not in am or len(apin.strip()) < 4 or not apin.strip().isdigit():
                    st.warning("⚠️ 正しいメールアドレスと数字4桁のPINを入力してください。")
                else:
                    cm = am.strip().lower()
                    db[cm] = {
                        "name": an.strip() or "会員",
                        "email": cm,
                        "status": "pending",
                        "passcode": gen_code(cm),
                        "pin_hash": hash_pin(apin, cm),
                        "applied_at": now_jst().strftime("%Y-%m-%d %H:%M"),
                        "deep_dive_status": "none",
                        "deep_dive_allowed": False
                    }
                    db_set("crypto_mem", db)
                    st.success("✅ 申請を受け付けました。管理者の承認をお待ちください。")
    with tab_vault:
        with st.form("crypto_vault"):
            ve = st.text_input("📧 申請メールアドレス").strip().lower()
            vpin = st.text_input("🔢 4桁暗証番号 (PIN)", type="password", max_chars=4).strip()
            if st.form_submit_button("🔍 本人確認して専用コードを照会", use_container_width=True):
                u_inf = db.get(ve)
                if not u_inf:
                    st.error("❌ 申請データが見つかりません。")
                elif u_inf.get("pin_hash") and not verify_pin(u_inf.get("pin_hash", ""), vpin, ve):
                    st.error("🚫 暗証番号(PIN)が一致しません。")
                elif u_inf.get("status") == "approved":
                    st.success(f"🎉 承認済みです！専用アクセスコード: **`{u_inf.get('passcode', gen_code(ve))}`**")
                else:
                    st.info("⏳ 現在、管理者の承認審査待ちです。")
    st.stop()


check_auth()
cu_active = st.session_state.get("authenticated_user", "")


def _user_key(prefix: str, em: str) -> str:
    return f"{prefix}_{hashlib.md5(em.strip().lower().encode()).hexdigest()[:16]}"


# ログイン確定直後にユーザー別キー群を一括プリフェッチ
if cu_active:
    db_prefetch_keys([
        _user_key("crypto_prefs", cu_active),
        _user_key("crypto_wl", cu_active),
        _user_key("crypto_journal", cu_active),
    ])


def load_user_prefs(em: str) -> dict:
    default_p = {
        "investment_style": "⚡ デイトレード (UTC日足切替・セッション完結)",
        "active_boosts": ["core_vol", "core_inst", "core_mom"],
        "total_capital_jpy": 1000000,
        "risk_tolerance_pct": 2.0,
        "survival_cut_pct": 80,
        "api_saver_mode": True,
    }
    p = db_get(_user_key("crypto_prefs", em), default_p) if em else dict(default_p)
    if not isinstance(p, dict):
        return dict(default_p)
    for dk, dv in default_p.items():
        p.setdefault(dk, dv)
    return p


def save_user_prefs(em: str, p: dict):
    if em:
        db_set(_user_key("crypto_prefs", em), p)


def load_watchlist(em: str) -> dict:
    wl = db_get(_user_key("crypto_wl", em), {}) if em else {}
    return wl if isinstance(wl, dict) else {}


def save_watchlist(em: str, wl: dict):
    if em:
        db_set(_user_key("crypto_wl", em), wl)


def load_trade_journal(em: str) -> list:
    j = db_get(_user_key("crypto_journal", em), []) if em else []
    return j if isinstance(j, list) else []


def save_trade_journal(em: str, entries: list):
    if em:
        db_set(_user_key("crypto_journal", em), entries[:200])


# =========================================================================
# 3. 暗号資産 3階層MTF ＆ BTCレジーム ＆ リークフリー検証エンジン（現物LONG専念）
# =========================================================================
DEFAULT_AGENTS = {
    "IGNIS": {"name": "IGNIS", "icon": "🔥", "role_title": "短期モメンタム・セッション初動執行"},
    "TECHNOS": {"name": "TECHNOS", "icon": "📐", "role_title": "3階層MTF・価格帯出来高(LVN/HVN)・実板壁解析"},
    "SENTINEL": {"name": "SENTINEL", "icon": "👁️", "role_title": "BTCレジーム・OI4象限・FR過熱・清算帯監査"},
    "AEGIS": {"name": "AEGIS", "icon": "🛡️", "role_title": "スタイル別WF検証・SQN・円予算数量管理"},
    "NEXUS": {"name": "NEXUS", "icon": "👑", "role_title": "最終現物買い(SPOT LONG)執行裁定統括"},
}

AI_COUNCIL_CACHE_KEY = "crypto_ai_council_cache_v1"
AI_COUNCIL_TTL_SEC = 7200  # 2時間
AI_COUNCIL_MAX_ENTRIES = 40


def _council_db_cache_id(sym: str, style_name: str) -> str:
    today_jst = now_jst().strftime("%Y-%m-%d")
    return f"{normalize_symbol(sym)}|{str(style_name).strip()}|{today_jst}"


def _get_cached_ai_council(sym: str, style_name: str):
    cid = _council_db_cache_id(sym, style_name)
    cache_map = db_get(AI_COUNCIL_CACHE_KEY, {}, readonly=True)
    if not isinstance(cache_map, dict):
        return None
    ent = cache_map.get(cid)
    if not isinstance(ent, dict):
        return None
    ts = int(ent.get("ts", 0))
    if (int(time.time()) - ts) > AI_COUNCIL_TTL_SEC:
        return None
    turns = ent.get("turns")
    eng = str(ent.get("engine", ""))
    if isinstance(turns, list) and turns:
        return turns, eng
    return None


def _save_cached_ai_council(sym: str, style_name: str, turns: list, engine_label: str):
    if not isinstance(turns, list) or not turns:
        return
    cid = _council_db_cache_id(sym, style_name)
    now_ts = int(time.time())
    cache_map = db_get(AI_COUNCIL_CACHE_KEY, {})
    if not isinstance(cache_map, dict):
        cache_map = {}
    cleaned = {
        k: v for k, v in cache_map.items()
        if isinstance(v, dict) and (now_ts - int(v.get("ts", 0))) <= AI_COUNCIL_TTL_SEC
    }
    cleaned[cid] = {
        "ts": now_ts,
        "turns": turns,
        "engine": str(engine_label),
    }
    if len(cleaned) > AI_COUNCIL_MAX_ENTRIES:
        sorted_keys = sorted(cleaned.keys(), key=lambda k: int(cleaned[k].get("ts", 0)), reverse=True)
        cleaned = {k: cleaned[k] for k in sorted_keys[:AI_COUNCIL_MAX_ENTRIES]}
    db_set(AI_COUNCIL_CACHE_KEY, cleaned)


def compute_btc_market_regime(btc_5m: pd.DataFrame) -> dict:
    """BTC 5m/1h構造から市場全体のサーキットブレーカー状態（RISK-ON / CAUTION / CRASH GUARD）を判定"""
    default_reg = {
        "state": "RISK_ON",
        "badge": "🟢 RISK-ON（BTC安定・通常執行）",
        "color": "#10b981",
        "bg": "rgba(16,185,129,0.12)",
        "border": "rgba(16,185,129,0.45)",
        "alt_lot_mult": 1.0,
        "alt_exp_adj": 0.0,
        "force_grade_c": False,
        "btc_1h_pct": 0.0,
        "btc_vwap_gap_pct": 0.0,
        "detail": "BTCはVWAPおよび短期トレンドを維持。アルトコインの押し目買いが機能しやすい地合いです。"
    }
    if btc_5m is None or btc_5m.empty or len(btc_5m) < 20:
        return default_reg

    try:
        c = btc_5m["Close"].values.astype(float)
        h = btc_5m["High"].values.astype(float)
        l = btc_5m["Low"].values.astype(float)
        v = np.maximum(btc_5m["Volume"].values.astype(float), 1.0)
        cv = float(c[-1])

        today_u = now_utc().strftime("%Y-%m-%d")
        d_idx = btc_5m.index.strftime("%Y-%m-%d")
        td_mask = (d_idx == today_u)
        if np.any(td_mask):
            tc, th, tl, tv = c[td_mask], h[td_mask], l[td_mask], v[td_mask]
            vwap_btc = float(np.sum(((th + tl + tc) / 3.0) * tv) / max(np.sum(tv), 1.0))
        else:
            vwap_btc = float(np.sum(((h[-24:] + l[-24:] + c[-24:]) / 3.0) * v[-24:]) / max(np.sum(v[-24:]), 1.0))

        btc_1h = round((cv - c[-13]) / max(c[-13], 1e-12) * 100.0, 2) if len(c) >= 13 else 0.0
        vwap_gap = round((cv - vwap_btc) / max(vwap_btc, 1e-12) * 100.0, 2)
        s_cl = pd.Series(c[-40:])
        e9 = float(s_cl.ewm(span=9, adjust=False).mean().iloc[-1])
        e20 = float(s_cl.ewm(span=20, adjust=False).mean().iloc[-1])
        rvol_1h = float(np.mean(v[-12:])) / max(float(np.mean(v[-72:-12])) if len(v) >= 72 else float(np.mean(v)), 1.0)

        if btc_1h <= -1.8 or (vwap_gap <= -1.4 and e9 < e20 and btc_1h <= -0.9):
            return {
                "state": "CRASH_GUARD",
                "badge": f"🔴 BTC CRASH GUARD発動（BTC 1h {btc_1h:+.2f}% / VWAP乖離 {vwap_gap:+.2f}%）",
                "color": "#fca5a5",
                "bg": "rgba(185,28,28,0.22)",
                "border": "rgba(239,68,68,0.65)",
                "alt_lot_mult": 0.50,
                "alt_exp_adj": -12.0,
                "force_grade_c": True,
                "btc_1h_pct": btc_1h,
                "btc_vwap_gap_pct": vwap_gap,
                "detail": "BTC急落中のためアルトコインは連れ安・清算連鎖リスク大。全アルトをGrade-C（買い待機）へ強制制限しロットを半減しています。"
            }
        if btc_1h <= -0.85 or vwap_gap < -0.55 or (e9 < e20 and rvol_1h >= 1.8 and btc_1h < 0):
            return {
                "state": "CAUTION",
                "badge": f"🟡 CAUTION警戒（BTC 1h {btc_1h:+.2f}% / VWAP乖離 {vwap_gap:+.2f}%）",
                "color": "#fde047",
                "bg": "rgba(180,83,9,0.20)",
                "border": "rgba(245,158,11,0.55)",
                "alt_lot_mult": 0.70,
                "alt_exp_adj": -4.5,
                "force_grade_c": False,
                "btc_1h_pct": btc_1h,
                "btc_vwap_gap_pct": vwap_gap,
                "detail": "BTCの上値が重く高ボラティリティです。アルトはVWAP下側や買い板壁まで引きつけた指値のみ推奨（推奨ロット0.7倍）。"
            }
        default_reg["btc_1h_pct"] = btc_1h
        default_reg["btc_vwap_gap_pct"] = vwap_gap
        default_reg["badge"] = f"🟢 RISK-ON（BTC 1h {btc_1h:+.2f}% / VWAP比 {vwap_gap:+.2f}%）"
        return default_reg
    except Exception:
        return default_reg


def _classify_oi_quadrant(price_4h_pct: float, oi_4h_pct: float) -> dict:
    """価格変化(4h) × OI変化(4h) の4象限需給判定"""
    if abs(oi_4h_pct) < 0.35:
        return {
            "code": "NEUTRAL",
            "label": f"⚖️ OI均衡 ({oi_4h_pct:+.1f}%)",
            "desc": "建玉増減は中立圏。現物主導の自然な値動きです。",
            "exp_adj": 0.0
        }
    if price_4h_pct >= 0 and oi_4h_pct > 0:
        return {
            "code": "NEW_LONG",
            "label": f"🚀 新規ロング流入 (価格{price_4h_pct:+.1f}% × OI{oi_4h_pct:+.1f}%)",
            "desc": "新規建玉を伴う本物の資金流入トレンド（現物買い追い風）。",
            "exp_adj": 3.5
        }
    if price_4h_pct >= 0 and oi_4h_pct < 0:
        return {
            "code": "SHORT_COVER",
            "label": f"⚡ ショートカバー主体 (価格{price_4h_pct:+.1f}% × OI{oi_4h_pct:+.1f}%)",
            "desc": "売り方の買戻し主導で上昇。踏み上げ一巡後の失速に注意。",
            "exp_adj": -1.0
        }
    if price_4h_pct < 0 and oi_4h_pct > 0:
        return {
            "code": "NEW_SHORT",
            "label": f"🧲 新規ショート蓄積 (価格{price_4h_pct:+.1f}% × OI{oi_4h_pct:+.1f}%)",
            "desc": "下落しながら空売りが蓄積。反発転換時は特大スクイーズ燃料。",
            "exp_adj": 1.5
        }
    return {
        "code": "LONG_FLUSH",
        "label": f"🧹 ロング清算一巡 (価格{price_4h_pct:+.1f}% × OI{oi_4h_pct:+.1f}%)",
        "desc": "レバレッジ勢の投げ売り・清算完了の予兆。押し目拾い候補。",
        "exp_adj": 1.0
    }


def _estimate_roundtrip_cost(genre: str, vol_24h_usdt: float = 0.0) -> float:
    """流動性・セクターに応じた現実的往復手数料＋スリッページ率"""
    if vol_24h_usdt >= 300_000_000 or "Major" in genre:
        return 0.0012
    if vol_24h_usdt >= 30_000_000 or "Layer1" in genre or "DeFi" in genre:
        return 0.0020
    return 0.0035


def _run_crypto_walk_forward(
    df_5m: pd.DataFrame,
    df_15m: pd.DataFrame,
    df_1d: pd.DataFrame,
    sym: str,
    style: str,
    usdjpy: float,
    total_cap_jpy: float,
    risk_pct: float,
    cost_rate: float = 0.0015,
    btc_5m: pd.DataFrame = None,
    btc_15m: pd.DataFrame = None,
    btc_1d: pd.DataFrame = None,
    df_1h: pd.DataFrame = None,
    btc_1h: pd.DataFrame = None,
) -> dict:
    """リークフリー検証エンジン v5.2（日足BTC上位足同期・1時間足30日検証・バイホ刷新・対単純保有α実装）"""
    spec = get_style_spec(style)
    pfx = spec.get("pfx", "デイトレード")
    tf_label_map = {
        "スキャルピング": "15m×600本(日足BTC同期+Maker反発/8h)",
        "デイトレード": "1h×720本(30日・24hSQ突破+遅延トレール)",
        "スイングトレード": "1d×250日(20d突破+遅延トレール/45日)",
        "バイ＆ホールド": "1d×365日(長期突破/SMA50押目+遅延トレール)",
    }
    wf_tf_label = tf_label_map.get(pfx, "1h×720本(30日・24hSQ突破+遅延トレール)")

    empty_res = {
        "win_count": 0, "lose_count": 0, "scratch_count": 0, "total_days": 0,
        "notrade_count": 0, "actual_win_rate": 0.0, "profit_factor": 0.0,
        "pf_ex_best": 0.0, "sample_sufficient": False,
        "wf_tf_label": wf_tf_label, "btc_guard_skips": 0, "best_session_label": "",
        "sqn": 0.0, "avg_r": 0.0, "max_dd_pct": 0.0, "total_profit_jpy": 0.0,
        "gross_profit_jpy": 0.0, "gross_pf": 0.0,
        "avg_win_r": 0.0, "avg_loss_r": 0.0, "payoff_ratio": 0.0, "expectancy_r": 0.0,
        "regime_skips": 0, "limit_expired": 0,
        "bh_return_pct": 0.0, "wf_return_pct": 0.0, "alpha_pct": 0.0,
        "_gp_jpy": 0.0, "_gl_jpy": 0.0,
        "history_rows": []
    }

    s_norm = normalize_symbol(sym)
    is_alt = (s_norm != "BTC")
    risk_jpy = float(total_cap_jpy) * (float(risk_pct) / 100.0)
    lot_mul = float(spec.get("lot_mul", 1.0))

    maker_fee = cost_rate * 0.35
    taker_fee = cost_rate * 0.50

    def _calc_qty_t(entry_p: float, sl_d: float) -> float:
        rpu_jpy = max(sl_d * usdjpy, entry_p * usdjpy * 0.005)
        raw_q = (risk_jpy / rpu_jpy) * lot_mul
        max_q = float(total_cap_jpy) / max(entry_p * usdjpy, 1e-6)
        return max(0.0001, min(raw_q, max_q))

    def _compute_rsi_at(cl_arr: np.ndarray, idx: int, period: int = 14) -> float:
        if idx < period + 1:
            return 52.0
        df_c = np.diff(cl_arr[idx - period:idx + 1])
        up_m = float(np.mean(np.maximum(df_c, 0.0)))
        dn_m = float(np.mean(np.maximum(-df_c, 0.0)))
        return 100.0 - (100.0 / (1.0 + up_m / max(dn_m, 1e-12)))

    def _compute_atr_at(hi_arr: np.ndarray, lo_arr: np.ndarray, cl_arr: np.ndarray, idx: int, period: int = 14) -> float:
        st_i = max(1, idx - period + 1)
        if st_i > idx:
            return max(float(hi_arr[idx] - lo_arr[idx]), float(cl_arr[idx]) * 0.01)
        h_s = hi_arr[st_i:idx + 1]
        l_s = lo_arr[st_i:idx + 1]
        pc_s = cl_arr[st_i - 1:idx]
        tr = np.maximum(h_s - l_s, np.maximum(np.abs(h_s - pc_s), np.abs(l_s - pc_s)))
        return max(float(np.mean(tr)), float(cl_arr[idx]) * 0.004)

    def _compute_er_at(cl_arr: np.ndarray, idx: int, period: int = 16) -> float:
        if idx < period:
            return 0.5
        net_chg = abs(float(cl_arr[idx]) - float(cl_arr[idx - period]))
        path_len = float(np.sum(np.abs(np.diff(cl_arr[idx - period:idx + 1]))))
        return net_chg / max(path_len, 1e-12)

    def _build_btc_15m_regime(btc_df: pd.DataFrame) -> dict:
        if not is_alt or btc_df is None or btc_df.empty or len(btc_df) < 60:
            return {"valid": False}
        b_sub = btc_df.sort_index()
        b_ts = b_sub.index.asi8
        bc = b_sub["Close"].values.astype(float)
        bh = b_sub["High"].values.astype(float)
        bl = b_sub["Low"].values.astype(float)
        bv = np.maximum(b_sub["Volume"].values.astype(float), 1.0)
        bd = b_sub.index.strftime("%Y-%m-%d").values

        b_ema50 = pd.Series(bc).ewm(span=50, adjust=False).mean().values
        ok_flags = np.ones(len(bc), dtype=bool)
        ret_24h = np.zeros(len(bc))

        cum_pv, cum_v, cur_d = 0.0, 0.0, ""
        for k in range(len(bc)):
            if bd[k] != cur_d:
                cur_d = bd[k]
                cum_pv, cum_v = 0.0, 0.0
            cum_pv += ((bh[k] + bl[k] + bc[k]) / 3.0) * bv[k]
            cum_v += bv[k]
            vwap_k = cum_pv / max(cum_v, 1.0)
            vwap_gap = (bc[k] - vwap_k) / max(vwap_k, 1e-12) * 100.0
            ret_1h = ((bc[k] - bc[k - 4]) / max(bc[k - 4], 1e-12) * 100.0) if k >= 4 else 0.0
            if k >= 96:
                ret_24h[k] = (bc[k] - bc[k - 96]) / max(bc[k - 96], 1e-12) * 100.0
            if k >= 50:
                ok_flags[k] = bool((bc[k] > b_ema50[k]) and (ret_1h > -1.8) and (vwap_gap > -1.4))
        return {"valid": True, "ts": b_ts, "ok": ok_flags, "ret_24h": ret_24h}

    def _build_btc_1h_regime(btc_df: pd.DataFrame) -> dict:
        if not is_alt or btc_df is None or btc_df.empty or len(btc_df) < 60:
            return {"valid": False}
        b_sub = btc_df.sort_index()
        b_ts = b_sub.index.asi8
        bc = b_sub["Close"].values.astype(float)
        b_ema50 = pd.Series(bc).ewm(span=50, adjust=False).mean().values
        ok_flags = np.ones(len(bc), dtype=bool)
        ret_24h = np.zeros(len(bc))
        for k in range(1, len(bc)):
            ret_1h = (bc[k] - bc[k - 1]) / max(bc[k - 1], 1e-12) * 100.0
            if k >= 24:
                ret_24h[k] = (bc[k] - bc[k - 24]) / max(bc[k - 24], 1e-12) * 100.0
            if k >= 50:
                ok_flags[k] = bool((bc[k] > b_ema50[k]) and (ret_1h > -1.8))
        return {"valid": True, "ts": b_ts, "ok": ok_flags, "ret_24h": ret_24h}

    def _build_btc_1d_regime(btc_df: pd.DataFrame, sma_len: int = 50, force_all_symbols: bool = False) -> dict:
        if (not is_alt and not force_all_symbols) or btc_df is None or btc_df.empty or len(btc_df) < 30:
            return {"valid": False}
        b_sub = btc_df.sort_index()
        b_ts = b_sub.index.asi8
        bc = b_sub["Close"].values.astype(float)
        ok_flags = np.ones(len(bc), dtype=bool)
        ret_14d = np.zeros(len(bc))
        for k in range(1, len(bc)):
            win = min(sma_len, k + 1)
            sma_k = float(np.mean(bc[k - win + 1:k + 1]))
            ret_1d = (bc[k] - bc[k - 1]) / max(bc[k - 1], 1e-12) * 100.0
            if k >= 14:
                ret_14d[k] = (bc[k] - bc[k - 14]) / max(bc[k - 14], 1e-12) * 100.0
            ok_flags[k] = bool((bc[k] > sma_k) and (ret_1d > -4.0))
        return {"valid": True, "ts": b_ts, "ok": ok_flags, "ret_14d": ret_14d}

    def _is_btc_daily_bull(ts_utc: pd.Timestamp, b_1d_reg: dict) -> bool:
        """判定バーのUTC日付より1日以上前の確定済み日足BTCレジームのみを参照（当日未確定日足の未来リーク完全遮断）"""
        if not b_1d_reg.get("valid"):
            return True
        cutoff_ts = (ts_utc.normalize() - pd.Timedelta(seconds=1)).value
        pos = int(np.searchsorted(b_1d_reg["ts"], cutoff_ts, side="right")) - 1
        if pos < 0:
            return True
        return bool(b_1d_reg["ok"][pos])

    def _lookup_btc_pos(ts_i8: int, b_reg: dict) -> int:
        if not b_reg.get("valid"):
            return -1
        b_ts = b_reg["ts"]
        pos = int(np.searchsorted(b_ts, ts_i8, side="right")) - 1
        return pos

    def _jst_session_bucket(ts_utc: pd.Timestamp) -> str:
        h_jst = (int(ts_utc.hour) + 9) % 24
        if 9 <= h_jst < 15:
            return "アジア"
        if 15 <= h_jst < 22:
            return "欧州"
        if h_jst >= 22 or h_jst < 5:
            return "NY"
        return "早朝"

    rows_out = []
    regime_skips = 0
    btc_guard_skips = 0
    limit_expired = 0
    is_short_term = pfx in ("スキャルピング", "デイトレード")
    bh_return_pct = 0.0

    # =====================================================================
    # ① 🚀 スキャルピング（15m足 × 600本・日足BTC上位足同期 ＋ 落ちるナイフ回避 ＋ Maker反発）
    # =====================================================================
    if pfx == "スキャルピング":
        src_df = df_15m if (df_15m is not None and not df_15m.empty and len(df_15m) >= 60) else None
        if src_df is None:
            return empty_res
        sub = src_df.tail(600).sort_index()
        n_bars = len(sub)
        if n_bars < 210:
            return empty_res

        op = sub["Open"].values.astype(float)
        hi = sub["High"].values.astype(float)
        lo = sub["Low"].values.astype(float)
        cl = sub["Close"].values.astype(float)
        vo = np.maximum(sub["Volume"].values.astype(float), 1.0)
        ts_i8 = sub.index.asi8
        h_utc = sub.index.hour.values
        dts_jst = (sub.index + pd.Timedelta(hours=9)).strftime("%m-%d %H:%M").tolist()
        d_utc = sub.index.strftime("%Y-%m-%d").values

        vwap_arr = np.zeros(n_bars)
        cum_pv, cum_v, cur_d = 0.0, 0.0, ""
        for k in range(n_bars):
            if d_utc[k] != cur_d:
                cur_d = d_utc[k]
                cum_pv, cum_v = 0.0, 0.0
            cum_pv += ((hi[k] + lo[k] + cl[k]) / 3.0) * vo[k]
            cum_v += vo[k]
            vwap_arr[k] = cum_pv / max(cum_v, 1.0)

        s_cl = pd.Series(cl)
        ema200 = s_cl.ewm(span=200, adjust=False).mean().values
        bb_mid = s_cl.rolling(20).mean().values
        bb_std = s_cl.rolling(20).std(ddof=0).fillna(0.0).values
        bb_lo = bb_mid - 2.0 * bb_std
        bb_knife = bb_mid - 3.2 * bb_std

        rsi_arr = np.array([_compute_rsi_at(cl, k, 14) for k in range(n_bars)])
        b_reg = _build_btc_15m_regime(btc_15m)
        b_1d_reg = _build_btc_1d_regime(btc_1d, sma_len=50, force_all_symbols=True)

        expire_bars = 4
        max_hold = 32
        idx_start = 208
        bh_return_pct = round(((float(cl[-1]) - float(cl[idx_start])) / max(float(cl[idx_start]), 1e-12)) * 100.0, 2)
        idx = idx_start
        while idx < n_bars - 2:
            # 1. 薄商い・ストップ狩り時間帯回避（UTC 20:00-23:59 / JST 05:00-08:59）
            if 20 <= int(h_utc[idx]) < 24:
                regime_skips += 1
                idx += 1
                continue

            # 2. 確定済み日足BTCレジーム（SMA50上）＋ 銘柄上位足 ＋ BTC15m常時レジーム
            btc_daily_ok = _is_btc_daily_bull(sub.index[idx], b_1d_reg)
            own_trend_ok = bool((cl[idx] > ema200[idx]) and (ema200[idx] >= ema200[idx - 8]))
            b_pos = _lookup_btc_pos(ts_i8[idx], b_reg)
            btc_15m_ok = bool(b_reg["ok"][b_pos]) if b_pos >= 0 else True
            btc_ok = bool(btc_daily_ok and btc_15m_ok)

            if not (own_trend_ok and btc_ok):
                regime_skips += 1
                if not btc_ok:
                    btc_guard_skips += 1
                idx += 1
                continue

            # 3. シグナル条件：上昇トレンド内での売られすぎ反発陽線（-3.2σ貫通の落ちるナイフは除外）
            oversold_recent = False
            falling_knife = False
            for m in range(max(0, idx - 2), idx + 1):
                if not np.isnan(bb_knife[m]) and lo[m] < bb_knife[m]:
                    falling_knife = True
                if rsi_arr[m] <= 36.0 or (not np.isnan(bb_lo[m]) and lo[m] <= bb_lo[m]):
                    oversold_recent = True
            if falling_knife:
                regime_skips += 1
                idx += 1
                continue
            sig = bool((cl[idx] > op[idx]) and oversold_recent)
            if not sig:
                idx += 1
                continue

            # 4. Maker指値待ち伏せ ＆ 事前RRチェック（>= 1.10）
            limit_px = float(op[idx] + (cl[idx] - op[idx]) * 0.45)
            atr_14 = _compute_atr_at(hi, lo, cl, idx, 14)
            swing_lo = float(np.min(lo[max(0, idx - 4):idx + 1]))
            raw_sl_dist = max(limit_px - (swing_lo - atr_14 * 0.5), atr_14 * 1.4)
            sl_min = limit_px * max(cost_rate * 7.5, 0.010)
            sl_max = limit_px * 0.035
            est_sl_dist = float(np.clip(raw_sl_dist, sl_min, max(sl_min * 1.05, sl_max)))

            mid_val = float(bb_mid[idx]) if not np.isnan(bb_mid[idx]) else float(vwap_arr[idx])
            tp_target = float(max(mid_val, vwap_arr[idx]))
            if ((tp_target - limit_px) / max(est_sl_dist, 1e-12)) < 1.10:
                regime_skips += 1
                idx += 1
                continue

            filled_k = -1
            entry_px = 0.0
            for k in range(idx + 1, min(idx + 1 + expire_bars, n_bars - 1)):
                if lo[k] < limit_px:
                    filled_k = k
                    entry_px = float(op[k]) if op[k] < limit_px else limit_px
                    break

            if filled_k < 0:
                limit_expired += 1
                idx += 1
                continue

            # 5. SL / 固定TP 算出（約定足 filled_k の翌足 j = filled_k + 1 から利確判定）
            sl_px = entry_px - est_sl_dist
            tp_px = max(tp_target, entry_px + est_sl_dist * 1.10)
            qty_t = _calc_qty_t(entry_px, est_sl_dist)

            end_j = min(filled_k + max_hold, n_bars - 1)
            raw_exit_px = float(cl[end_j])
            exit_px = raw_exit_px * 0.9995
            exit_fee = taker_fee
            outcome = ""

            if lo[filled_k] <= sl_px:
                bar_rng = (hi[filled_k] - lo[filled_k]) / max(op[filled_k], 1e-12)
                sl_slip = min(0.015, 0.0005 + 0.15 * bar_rng)
                raw_exit_px = sl_px
                exit_px = sl_px * (1.0 - sl_slip)
                exit_fee = taker_fee
                end_j = filled_k
                outcome = "SL_HIT"
            else:
                for j in range(filled_k + 1, end_j + 1):
                    if lo[j] <= sl_px:
                        bar_rng = (hi[j] - lo[j]) / max(op[j], 1e-12)
                        sl_slip = min(0.015, 0.0005 + 0.15 * bar_rng)
                        raw_exit_px = sl_px
                        exit_px = sl_px * (1.0 - sl_slip)
                        exit_fee = taker_fee
                        end_j = j
                        outcome = "SL_HIT"
                        break
                    if hi[j] > tp_px:
                        raw_exit_px = tp_px
                        exit_px = tp_px
                        exit_fee = maker_fee
                        end_j = j
                        outcome = "TP_HIT"
                        break

            if not outcome:
                raw_exit_px = float(cl[end_j])
                exit_px = raw_exit_px * 0.9995
                exit_fee = taker_fee
                outcome = "TIME_EXIT"

            gross_ret = (raw_exit_px - entry_px) / entry_px
            net_ret = ((exit_px - entry_px) / entry_px) - (maker_fee + exit_fee)
            r_mult = net_ret / max(est_sl_dist / entry_px, 0.005)
            rcat = "WIN" if r_mult >= 0.15 else ("LOSE" if r_mult <= -0.15 else "SCRATCH")

            if outcome == "TP_HIT":
                out_lbl = f"⭕ リバウンドTP利確 (+{r_mult:.2f}R)"
            elif outcome == "SL_HIT":
                out_lbl = f"🛡️ ボラ逆指値SL ({r_mult:+.2f}R)"
            else:
                out_lbl = f"{'⭕ 8hタイム利確' if rcat == 'WIN' else ('🛡️ 8hタイム損切' if rcat == 'LOSE' else '⚖️ 8hタイム撤退')} ({r_mult:+.2f}R)"

            prof_jpy = round(entry_px * qty_t * usdjpy * net_ret, 0)
            gross_jpy = round(entry_px * qty_t * usdjpy * gross_ret, 0)
            rows_out.append({
                "date": dts_jst[filled_k].split(" ")[0],
                "entry_hm": f"{dts_jst[filled_k].split(' ')[1]}(Maker)",
                "plan_short": "スキャル(15m反発指値)",
                "entry_str": fmt_usdt(entry_px),
                "exit_str": fmt_usdt(exit_px),
                "outcome": out_lbl,
                "result_category": rcat,
                "return_pct": round(net_ret * 100.0, 2),
                "r_mult": round(r_mult, 2),
                "profit_jpy": prof_jpy,
                "_gross_jpy": gross_jpy,
                "_session": _jst_session_bucket(sub.index[filled_k]),
            })
            cooldown = 6 if rcat == "LOSE" else 0
            idx = end_j + 1 + cooldown

    # =====================================================================
    # ② ⚡ デイトレード（1h足 × 最大720本＝約30日間・24hSQ突破＋+1.0Rリスク7割カット＋遅延トレール）
    # =====================================================================
    elif pfx == "デイトレード":
        src_df = df_1h if (df_1h is not None and not df_1h.empty and len(df_1h) >= 120) else None
        if src_df is None:
            return empty_res
        sub = src_df.tail(720).sort_index()
        n_bars = len(sub)

        op = sub["Open"].values.astype(float)
        hi = sub["High"].values.astype(float)
        lo = sub["Low"].values.astype(float)
        cl = sub["Close"].values.astype(float)
        vo = np.maximum(sub["Volume"].values.astype(float), 1.0)
        ts_i8 = sub.index.asi8
        h_utc = sub.index.hour.values
        dts_jst = (sub.index + pd.Timedelta(hours=9)).strftime("%m-%d %H:%M").tolist()

        s_cl = pd.Series(cl)
        ema100 = s_cl.ewm(span=100, adjust=False).mean().values
        b_1h_reg = _build_btc_1h_regime(btc_1h)
        b_1d_reg = _build_btc_1d_regime(btc_1d, sma_len=50, force_all_symbols=True)

        max_hold = 72
        idx_start = 104
        bh_return_pct = round(((float(cl[-1]) - float(cl[idx_start])) / max(float(cl[idx_start]), 1e-12)) * 100.0, 2)
        idx = idx_start
        while idx < n_bars - 2:
            # 1. 薄商い・ストップ狩り時間帯回避（UTC 20:00-23:59 / JST 05:00-08:59）
            if 20 <= int(h_utc[idx]) < 24:
                regime_skips += 1
                idx += 1
                continue

            # 2. 確定済み日足BTCレジーム（SMA50上）＋ BTC1h常時レジーム ＋ 銘柄EMA100上昇 ＋ 対BTC 24h RS > 0 ＋ レンジER >= 0.22
            btc_daily_ok = _is_btc_daily_bull(sub.index[idx], b_1d_reg)
            b_pos = _lookup_btc_pos(ts_i8[idx], b_1h_reg)
            btc_1h_ok = bool(b_1h_reg["ok"][b_pos]) if b_pos >= 0 else True
            btc_ok = bool(btc_daily_ok and btc_1h_ok)

            own_trend_ok = bool((cl[idx] > ema100[idx]) and (ema100[idx] >= ema100[idx - 6]))
            rs_ok = True
            if is_alt and b_pos >= 0 and idx >= 24:
                sym_24h = (cl[idx] - cl[idx - 24]) / max(cl[idx - 24], 1e-12) * 100.0
                btc_24h = float(b_1h_reg["ret_24h"][b_pos])
                rs_ok = bool(sym_24h > btc_24h)
            er_16 = _compute_er_at(cl, idx, 16)
            er_ok = bool(er_16 >= 0.22)

            if not (own_trend_ok and btc_ok and rs_ok and er_ok):
                regime_skips += 1
                if not btc_ok:
                    btc_guard_skips += 1
                idx += 1
                continue

            # 3. シグナル条件：24時間高値ブレイク ＋ 出来高伴走 ＋ ボラ収縮（スクイーズ）＋ 上ヒゲ・クライマックス除外
            dc24_hi = float(np.max(hi[idx - 24:idx]))
            if not ((cl[idx] > dc24_hi) and (cl[idx] > op[idx])):
                idx += 1
                continue

            rvol_i = float(vo[idx]) / max(float(np.mean(vo[idx - 24:idx])), 1.0)
            atr_prev_14 = _compute_atr_at(hi, lo, cl, idx - 1, 14)
            atr_prev_48 = _compute_atr_at(hi, lo, cl, idx - 1, 48)
            atr_14 = _compute_atr_at(hi, lo, cl, idx, 14)
            u_wick_i = (hi[idx] - max(op[idx], cl[idx])) / max(hi[idx] - lo[idx], 1e-12)
            body_i = cl[idx] - op[idx]

            if not (
                rvol_i >= 1.35
                and atr_prev_14 <= atr_prev_48 * 1.15
                and u_wick_i <= 0.40
                and body_i <= atr_14 * 2.5
            ):
                regime_skips += 1
                idx += 1
                continue

            # 4. 順張りブレイクは次足始値で即時約定
            ent_idx = idx + 1
            entry_px = float(op[ent_idx]) * (1.0 + cost_rate * 0.20)
            sl_min = entry_px * max(cost_rate * 10.0, 0.020)
            sl_max = entry_px * 0.065
            sl_dist = float(np.clip(atr_14 * 2.2, sl_min, max(sl_min * 1.05, sl_max)))
            sl_px = entry_px - sl_dist
            qty_t = _calc_qty_t(entry_px, sl_dist)

            end_j = min(ent_idx + max_hold, n_bars - 1)
            raw_exit_px = float(cl[end_j])
            exit_px = raw_exit_px * 0.9995
            outcome = ""
            peak_hi = float(hi[ent_idx])
            trail_active = False

            # 約定足 ent_idx 内はSLのみチェック（利確・トレール判定は ent_idx + 1 以降から）
            if lo[ent_idx] <= sl_px:
                bar_rng = (hi[ent_idx] - lo[ent_idx]) / max(op[ent_idx], 1e-12)
                sl_slip = min(0.015, 0.0005 + 0.15 * bar_rng)
                raw_exit_px = sl_px
                exit_px = sl_px * (1.0 - sl_slip)
                end_j = ent_idx
                outcome = "SL_HIT"
            else:
                for j in range(ent_idx + 1, end_j + 1):
                    if lo[j] <= sl_px:
                        bar_rng = (hi[j] - lo[j]) / max(op[j], 1e-12)
                        sl_slip = min(0.015, 0.0005 + 0.15 * bar_rng)
                        raw_exit_px = sl_px
                        exit_px = sl_px * (1.0 - sl_slip)
                        end_j = j
                        outcome = "TRAIL_WIN" if sl_px > entry_px else "SL_HIT"
                        break

                    peak_hi = max(peak_hi, float(hi[j]))
                    if peak_hi >= entry_px + sl_dist * 1.0:
                        sl_px = max(sl_px, entry_px - sl_dist * 0.30)
                    if peak_hi >= entry_px + sl_dist * 1.4:
                        trail_active = True
                    if trail_active:
                        atr_j = _compute_atr_at(hi, lo, cl, j, 14)
                        trail_dist = max(atr_j * 2.5, sl_dist * 0.90)
                        trail_px = peak_hi - trail_dist
                        if trail_px > sl_px:
                            sl_px = trail_px

            if not outcome:
                raw_exit_px = float(cl[end_j])
                exit_px = raw_exit_px * 0.9995
                outcome = "TIME_EXIT"

            gross_ret = (raw_exit_px - entry_px) / entry_px
            net_ret = ((exit_px - entry_px) / entry_px) - (taker_fee + taker_fee)
            r_mult = net_ret / max(sl_dist / entry_px, 0.005)
            rcat = "WIN" if r_mult >= 0.15 else ("LOSE" if r_mult <= -0.15 else "SCRATCH")

            if outcome == "TRAIL_WIN":
                out_lbl = f"⭕ 遅延シャンデリア利確 ({r_mult:+.2f}R)"
            elif outcome == "SL_HIT":
                out_lbl = f"🛡️ ボラ逆指値SL ({r_mult:+.2f}R)"
            else:
                out_lbl = f"{'⭕ 72h満期利確' if rcat == 'WIN' else ('🛡️ 72h満期損切' if rcat == 'LOSE' else '⚖️ 72h満期撤退')} ({r_mult:+.2f}R)"

            prof_jpy = round(entry_px * qty_t * usdjpy * net_ret, 0)
            gross_jpy = round(entry_px * qty_t * usdjpy * gross_ret, 0)
            rows_out.append({
                "date": dts_jst[ent_idx].split(" ")[0],
                "entry_hm": f"{dts_jst[ent_idx].split(' ')[1]}(24h突破)",
                "plan_short": "デイトレ(1h24hSQ+遅延トレール)",
                "entry_str": fmt_usdt(entry_px),
                "exit_str": fmt_usdt(exit_px),
                "outcome": out_lbl,
                "result_category": rcat,
                "return_pct": round(net_ret * 100.0, 2),
                "r_mult": round(r_mult, 2),
                "profit_jpy": prof_jpy,
                "_gross_jpy": gross_jpy,
                "_session": _jst_session_bucket(sub.index[ent_idx]),
            })
            cooldown = 4 if rcat == "LOSE" else 0
            idx = end_j + 1 + cooldown

    # =====================================================================
    # ③ 📈 スイングトレード（1d足 × 直近250日・v5.1実証済み好成績ロジック完全維持）
    # =====================================================================
    elif pfx == "スイングトレード":
        if df_1d is None or df_1d.empty or len(df_1d) < 40:
            return empty_res
        sub = df_1d.tail(250).sort_index()
        n_bars = len(sub)

        op = sub["Open"].values.astype(float)
        hi = sub["High"].values.astype(float)
        lo = sub["Low"].values.astype(float)
        cl = sub["Close"].values.astype(float)
        ts_i8 = sub.index.asi8
        dts = sub.index.strftime("%Y-%m-%d").tolist()

        ema20 = pd.Series(cl).ewm(span=20, adjust=False).mean().values
        b_reg = _build_btc_1d_regime(btc_1d, sma_len=50)

        max_hold = 45
        idx_start = 25
        bh_return_pct = round(((float(cl[-1]) - float(cl[idx_start])) / max(float(cl[idx_start]), 1e-12)) * 100.0, 2)
        idx = idx_start
        while idx < n_bars - 2:
            # 1. BTC日足常時レジーム ＋ 対BTC 14d RS > 0 ＋ レンジER >= 0.22
            b_pos = _lookup_btc_pos(ts_i8[idx], b_reg)
            btc_ok = bool(b_reg["ok"][b_pos]) if b_pos >= 0 else True
            rs_ok = True
            if is_alt and b_pos >= 0 and idx >= 14:
                sym_14d = (cl[idx] - cl[idx - 14]) / max(cl[idx - 14], 1e-12) * 100.0
                btc_14d = float(b_reg["ret_14d"][b_pos])
                rs_ok = bool(sym_14d > btc_14d)
            er_16 = _compute_er_at(cl, idx, 16)
            er_ok = bool(er_16 >= 0.22)

            if not (btc_ok and rs_ok and er_ok):
                regime_skips += 1
                if not btc_ok:
                    btc_guard_skips += 1
                idx += 1
                continue

            # 2. シグナル条件：Donchian20日高値ブレイク または 上昇中EMA20押し目陽線
            dc20_hi = float(np.max(hi[idx - 20:idx]))
            cond_brk = bool((cl[idx] > dc20_hi) and (cl[idx] > op[idx]))
            cond_dip = bool(
                (ema20[idx] >= ema20[idx - 5])
                and (lo[idx] <= ema20[idx] * 1.015)
                and (cl[idx] > ema20[idx])
                and (cl[idx] > op[idx])
            )
            if not (cond_brk or cond_dip):
                idx += 1
                continue

            # 上ヒゲ拒絶回避（<= 0.40）＆ クライマックス大陽線回避（<= 2.5 ATR）
            atr_14 = _compute_atr_at(hi, lo, cl, idx, 14)
            u_wick_i = (hi[idx] - max(op[idx], cl[idx])) / max(hi[idx] - lo[idx], 1e-12)
            body_i = cl[idx] - op[idx]
            if not (u_wick_i <= 0.40 and body_i <= atr_14 * 2.5):
                regime_skips += 1
                idx += 1
                continue

            # 3. 順張りブレイク／反発確認後は次足始値で即時約定
            ent_idx = idx + 1
            entry_px = float(op[ent_idx]) * (1.0 + cost_rate * 0.20)
            sl_min = entry_px * max(cost_rate * 15.0, 0.050)
            sl_max = entry_px * 0.120
            sl_dist = float(np.clip(atr_14 * 2.2, sl_min, max(sl_min * 1.05, sl_max)))
            sl_px = entry_px - sl_dist
            qty_t = _calc_qty_t(entry_px, sl_dist)

            end_j = min(ent_idx + max_hold, n_bars - 1)
            raw_exit_px = float(cl[end_j])
            exit_px = raw_exit_px * 0.9995
            outcome = ""
            peak_hi = float(hi[ent_idx])
            trail_active = False

            if lo[ent_idx] <= sl_px:
                bar_rng = (hi[ent_idx] - lo[ent_idx]) / max(op[ent_idx], 1e-12)
                sl_slip = min(0.015, 0.0005 + 0.15 * bar_rng)
                raw_exit_px = sl_px
                exit_px = sl_px * (1.0 - sl_slip)
                end_j = ent_idx
                outcome = "SL_HIT"
            else:
                for j in range(ent_idx + 1, end_j + 1):
                    if lo[j] <= sl_px:
                        bar_rng = (hi[j] - lo[j]) / max(op[j], 1e-12)
                        sl_slip = min(0.015, 0.0005 + 0.15 * bar_rng)
                        raw_exit_px = sl_px
                        exit_px = sl_px * (1.0 - sl_slip)
                        end_j = j
                        outcome = "TRAIL_WIN" if sl_px > entry_px else "SL_HIT"
                        break

                    peak_hi = max(peak_hi, float(hi[j]))
                    if peak_hi >= entry_px + sl_dist * 1.2:
                        trail_active = True

                    if trail_active:
                        dc10_lo = float(np.min(lo[max(0, j - 10):j]))
                        if cl[j] < dc10_lo:
                            raw_exit_px = float(cl[j])
                            exit_px = raw_exit_px * 0.9995
                            end_j = j
                            outcome = "DC10_EXIT"
                            break

                        atr_j = _compute_atr_at(hi, lo, cl, j, 14)
                        trail_dist = max(atr_j * 2.5, sl_dist * 0.85)
                        trail_px = peak_hi - trail_dist
                        if trail_px > sl_px:
                            sl_px = trail_px

            if not outcome:
                raw_exit_px = float(cl[end_j])
                exit_px = raw_exit_px * 0.9995
                outcome = "TIME_EXIT"

            gross_ret = (raw_exit_px - entry_px) / entry_px
            net_ret = ((exit_px - entry_px) / entry_px) - (taker_fee + taker_fee)
            r_mult = net_ret / max(sl_dist / entry_px, 0.01)
            rcat = "WIN" if r_mult >= 0.20 else ("LOSE" if r_mult <= -0.20 else "SCRATCH")

            if outcome == "TRAIL_WIN":
                out_lbl = f"⭕ 遅延シャンデリア利確 ({r_mult:+.2f}R)"
            elif outcome == "DC10_EXIT":
                out_lbl = f"{'⭕ 10日安値トレール利確' if rcat == 'WIN' else ('🛡️ 10日安値撤退' if rcat == 'LOSE' else '⚖️ 10日安値建値撤退')} ({r_mult:+.2f}R)"
            elif outcome == "SL_HIT":
                out_lbl = f"🛡️ 日足ボラ逆指値SL ({r_mult:+.2f}R)"
            else:
                out_lbl = f"{'⭕ 45日満期利確' if rcat == 'WIN' else ('🛡️ 45日満期損切' if rcat == 'LOSE' else '⚖️ 45日満期撤退')} ({r_mult:+.2f}R)"

            prof_jpy = round(entry_px * qty_t * usdjpy * net_ret, 0)
            gross_jpy = round(entry_px * qty_t * usdjpy * gross_ret, 0)
            rows_out.append({
                "date": dts[ent_idx],
                "entry_hm": f"{end_j - ent_idx + 1}d保有(突破)",
                "plan_short": "スイング(20d突破+遅延トレール)",
                "entry_str": fmt_usdt(entry_px),
                "exit_str": fmt_usdt(exit_px),
                "outcome": out_lbl,
                "result_category": rcat,
                "return_pct": round(net_ret * 100.0, 2),
                "r_mult": round(r_mult, 2),
                "profit_jpy": prof_jpy,
                "_gross_jpy": gross_jpy,
            })
            cooldown = 2 if rcat == "LOSE" else 0
            idx = end_j + 1 + cooldown

    # =====================================================================
    # ④ 💎 バイ＆ホールド（1d足 × 365日・長期突破/SMA50押し目ハイブリッド＆即時約定＋+2.5R回収＋遅延トレール）
    # =====================================================================
    else:
        if df_1d is None or df_1d.empty or len(df_1d) < 70:
            return empty_res
        sub = df_1d.tail(365).sort_index()
        n_bars = len(sub)

        op = sub["Open"].values.astype(float)
        hi = sub["High"].values.astype(float)
        lo = sub["Low"].values.astype(float)
        cl = sub["Close"].values.astype(float)
        ts_i8 = sub.index.asi8
        dts = sub.index.strftime("%Y-%m-%d").tolist()

        b_reg = _build_btc_1d_regime(btc_1d, sma_len=100, force_all_symbols=True)

        idx_start = 60
        bh_return_pct = round(((float(cl[-1]) - float(cl[idx_start])) / max(float(cl[idx_start]), 1e-12)) * 100.0, 2)
        idx = idx_start
        while idx < n_bars - 2:
            # 1. BTC日足長期マクロレジーム（BTC > SMA100 かつ 急落日除外）
            b_pos = _lookup_btc_pos(ts_i8[idx], b_reg)
            btc_ok = bool(b_reg["ok"][b_pos]) if b_pos >= 0 else True
            if not btc_ok:
                regime_skips += 1
                btc_guard_skips += 1
                idx += 1
                continue

            # 2. ハイブリッド・シグナル条件（長期50日突破型 OR 上昇中SMA50押し目反発型）
            sma50_i = float(np.mean(cl[idx - 49:idx + 1]))
            sma50_prev10 = float(np.mean(cl[idx - 59:idx - 9]))
            dc50_hi = float(np.max(hi[idx - 50:idx]))
            rsi_i = _compute_rsi_at(cl, idx, 14)
            u_wick_i = (hi[idx] - max(op[idx], cl[idx])) / max(hi[idx] - lo[idx], 1e-12)

            cond_brk = bool((cl[idx] > dc50_hi) and (cl[idx] > sma50_i) and (cl[idx] > op[idx]))
            cond_dip = bool(
                (sma50_i > sma50_prev10)
                and (lo[idx] <= sma50_i * 1.03)
                and (cl[idx] > sma50_i)
                and (cl[idx] > op[idx])
                and (rsi_i <= 62.0)
            )
            if not ((cond_brk or cond_dip) and u_wick_i <= 0.40):
                idx += 1
                continue

            # 3. 次足始値で即時約定（本命トレンド取り逃し防止）
            ent_idx = idx + 1
            entry_px = float(op[ent_idx]) * (1.0 + cost_rate * 0.20)
            atr_14 = _compute_atr_at(hi, lo, cl, idx, 14)
            sl_min = entry_px * max(cost_rate * 20.0, 0.100)
            sl_max = entry_px * 0.220
            sl_dist = float(np.clip(atr_14 * 2.8, sl_min, max(sl_min * 1.05, sl_max)))
            sl_px = entry_px - sl_dist
            part_trig = entry_px + sl_dist * 2.5
            qty_t = _calc_qty_t(entry_px, sl_dist)

            part_done = False
            end_j = n_bars - 1
            raw_exit_px = float(cl[end_j])
            exit_px = raw_exit_px * 0.9995
            exit_fee = taker_fee
            outcome = ""
            peak_hi = float(hi[ent_idx])
            trail_active = False

            if lo[ent_idx] <= sl_px:
                bar_rng = (hi[ent_idx] - lo[ent_idx]) / max(op[ent_idx], 1e-12)
                sl_slip = min(0.015, 0.0005 + 0.15 * bar_rng)
                raw_exit_px = sl_px
                exit_px = sl_px * (1.0 - sl_slip)
                exit_fee = taker_fee
                end_j = ent_idx
                outcome = "SL_HIT"
            else:
                for j in range(ent_idx + 1, n_bars):
                    if lo[j] <= sl_px:
                        bar_rng = (hi[j] - lo[j]) / max(op[j], 1e-12)
                        sl_slip = min(0.015, 0.0005 + 0.15 * bar_rng)
                        sl_fill = sl_px * (1.0 - sl_slip)
                        raw_exit_px = (0.30 * part_trig + 0.70 * sl_px) if part_done else sl_px
                        exit_px = (0.30 * part_trig + 0.70 * sl_fill) if part_done else sl_fill
                        exit_fee = (0.30 * maker_fee + 0.70 * taker_fee) if part_done else taker_fee
                        end_j = j
                        outcome = "TRAIL_WIN" if (sl_px > entry_px or part_done) else "SL_HIT"
                        break

                    if (not part_done) and hi[j] > part_trig:
                        part_done = True

                    peak_hi = max(peak_hi, float(hi[j]))
                    if peak_hi >= entry_px + sl_dist * 2.0:
                        trail_active = True

                    if trail_active:
                        if j >= ent_idx + 5 and j >= 50:
                            sma50_j = float(np.mean(cl[j - 49:j + 1]))
                            sma50_prev = float(np.mean(cl[j - 50:j]))
                            if cl[j] < sma50_j * 0.985 and cl[j - 1] < sma50_prev * 0.985:
                                trail_fill = float(cl[j]) * 0.9995
                                raw_exit_px = (0.30 * part_trig + 0.70 * float(cl[j])) if part_done else float(cl[j])
                                exit_px = (0.30 * part_trig + 0.70 * trail_fill) if part_done else trail_fill
                                exit_fee = (0.30 * maker_fee + 0.70 * taker_fee) if part_done else taker_fee
                                end_j = j
                                outcome = "SMA50_EXIT"
                                break

                        atr_j = _compute_atr_at(hi, lo, cl, j, 14)
                        trail_dist = max(atr_j * 3.2, sl_dist * 1.0)
                        trail_px = peak_hi - trail_dist
                        if trail_px > sl_px:
                            sl_px = trail_px

            if not outcome:
                end_j = n_bars - 1
                end_c = float(cl[end_j])
                raw_exit_px = (0.30 * part_trig + 0.70 * end_c) if part_done else end_c
                exit_px = (0.30 * part_trig + 0.70 * (end_c * 0.9995)) if part_done else (end_c * 0.9995)
                exit_fee = (0.30 * maker_fee + 0.70 * taker_fee) if part_done else taker_fee
                outcome = "HOLD_MARK"

            gross_ret = (raw_exit_px - entry_px) / entry_px
            net_ret = ((exit_px - entry_px) / entry_px) - (taker_fee + exit_fee)
            r_mult = net_ret / max(sl_dist / entry_px, 0.02)
            rcat = "WIN" if r_mult >= 0.20 else ("LOSE" if r_mult <= -0.20 else "SCRATCH")
            part_tag = "+2.5R回収済" if part_done else "全保有"

            if outcome == "SMA50_EXIT":
                out_lbl = f"{'⭕ 2日SMA50割れトレール利確' if rcat == 'WIN' else ('🛡️ 2日SMA50割れ撤退' if rcat == 'LOSE' else '⚖️ 2日SMA50建値撤退')}[{part_tag}] ({r_mult:+.2f}R)"
            elif outcome == "TRAIL_WIN":
                out_lbl = f"⭕ 長期シャンデリア利確[{part_tag}] ({r_mult:+.2f}R)"
            elif outcome == "SL_HIT":
                out_lbl = f"🛡️ 長期防衛SL[{part_tag}] ({r_mult:+.2f}R)"
            else:
                out_lbl = f"📈 保有中含み[{part_tag}] ({r_mult:+.2f}R)"

            prof_jpy = round(entry_px * qty_t * usdjpy * net_ret, 0)
            gross_jpy = round(entry_px * qty_t * usdjpy * gross_ret, 0)
            rows_out.append({
                "date": dts[ent_idx],
                "entry_hm": f"{end_j - ent_idx + 1}d保有({part_tag})",
                "plan_short": "バイ＆ホールド(長期突破/押目)",
                "entry_str": fmt_usdt(entry_px),
                "exit_str": fmt_usdt(exit_px),
                "outcome": out_lbl,
                "result_category": rcat,
                "return_pct": round(net_ret * 100.0, 2),
                "r_mult": round(r_mult, 2),
                "profit_jpy": prof_jpy,
                "_gross_jpy": gross_jpy,
            })
            cooldown = 3 if rcat == "LOSE" else 0
            idx = end_j + 1 + cooldown

    # =====================================================================
    # 統計集計（期待値R・ペイオフレシオ・コスト控除前後・対単純保有α・セッション別勝率）
    # =====================================================================
    traded = list(rows_out)
    n_trades = len(traded)
    wins = sum(1 for r in traded if r["result_category"] == "WIN")
    loses = sum(1 for r in traded if r["result_category"] == "LOSE")
    scratches = sum(1 for r in traded if r["result_category"] == "SCRATCH")
    decisive = wins + loses
    wr = round((wins / decisive) * 100.0, 1) if decisive > 0 else 0.0

    win_profs = [float(r["profit_jpy"]) for r in traded if r["profit_jpy"] > 0]
    lose_profs = [abs(float(r["profit_jpy"])) for r in traded if r["profit_jpy"] < 0]
    gp = sum(win_profs)
    gl = sum(lose_profs)
    pf = min(round(gp / gl, 2), 10.0) if gl > 0 else (10.0 if gp > 0 else 0.0)

    gross_win_profs = [float(r.get("_gross_jpy", 0.0)) for r in traded if r.get("_gross_jpy", 0.0) > 0]
    gross_lose_profs = [abs(float(r.get("_gross_jpy", 0.0))) for r in traded if r.get("_gross_jpy", 0.0) < 0]
    gross_gp = sum(gross_win_profs)
    gross_gl = sum(gross_lose_profs)
    gross_pf = min(round(gross_gp / gross_gl, 2), 10.0) if gross_gl > 0 else (10.0 if gross_gp > 0 else 0.0)
    gross_profit_jpy = round(sum(float(r.get("_gross_jpy", 0.0)) for r in traded), 0)

    if len(win_profs) >= 2:
        gp_ex_best = gp - max(win_profs)
        pf_ex_best = min(round(gp_ex_best / gl, 2), 10.0) if gl > 0 else (10.0 if gp_ex_best > 0 else 0.0)
    else:
        pf_ex_best = 0.0

    win_rs = [float(r["r_mult"]) for r in traded if r["r_mult"] > 0]
    loss_rs = [abs(float(r["r_mult"])) for r in traded if r["r_mult"] < 0]
    avg_win_r = round(float(np.mean(win_rs)), 2) if win_rs else 0.0
    avg_loss_r = round(float(np.mean(loss_rs)), 2) if loss_rs else 0.0
    payoff_ratio = round(avg_win_r / avg_loss_r, 2) if avg_loss_r > 0 else avg_win_r

    if n_trades > 0:
        win_prob = len(win_rs) / n_trades
        loss_prob = len(loss_rs) / n_trades
        expectancy_r = round((win_prob * avg_win_r) - (loss_prob * avg_loss_r), 3)
    else:
        expectancy_r = 0.0

    min_samples = 3 if pfx == "バイ＆ホールド" else 5
    sample_sufficient = bool(n_trades >= min_samples)

    r_list = [r["r_mult"] for r in traded]
    avg_r = round(float(np.mean(r_list)), 2) if r_list else 0.0
    sqn = round(float(np.sqrt(len(r_list)) * (np.mean(r_list) / max(np.std(r_list), 1e-4))), 2) if len(r_list) >= 3 else 0.0

    cum_ret, peak_ret, max_dd = 0.0, 0.0, 0.0
    for tr in traded:
        cum_ret += float(tr["return_pct"])
        if cum_ret > peak_ret:
            peak_ret = cum_ret
        dd = peak_ret - cum_ret
        if dd > max_dd:
            max_dd = dd

    wf_return_pct = round(sum(float(r["return_pct"]) for r in traded), 2) if traded else 0.0
    alpha_pct = round(wf_return_pct - bh_return_pct, 2)

    best_session_label = ""
    if is_short_term and traded:
        sess_map = {}
        for tr in traded:
            sb = tr.get("_session", "")
            if not sb:
                continue
            d_s = sess_map.setdefault(sb, {"w": 0, "tot": 0})
            if tr["result_category"] in ("WIN", "LOSE"):
                d_s["tot"] += 1
                if tr["result_category"] == "WIN":
                    d_s["w"] += 1
        valid_sess = [(k, v["w"], v["tot"], (v["w"] / v["tot"]) * 100.0) for k, v in sess_map.items() if v["tot"] >= 2]
        if valid_sess:
            valid_sess.sort(key=lambda x: (x[3], x[2]), reverse=True)
            top_s = valid_sess[0]
            best_session_label = f"{top_s[0]}時間 {top_s[3]:.1f}% ({top_s[1]}/{top_s[2]})"

    display_rows = []
    for r in reversed(rows_out[-14:]):
        clean_r = {k: v for k, v in r.items() if not k.startswith("_")}
        display_rows.append(clean_r)

    return {
        "win_count": wins,
        "lose_count": loses,
        "scratch_count": scratches,
        "total_days": n_trades,
        "notrade_count": regime_skips + limit_expired,
        "actual_win_rate": wr,
        "profit_factor": pf,
        "pf_ex_best": pf_ex_best,
        "sample_sufficient": sample_sufficient,
        "wf_tf_label": wf_tf_label,
        "btc_guard_skips": btc_guard_skips,
        "best_session_label": best_session_label,
        "sqn": sqn,
        "avg_r": avg_r,
        "max_dd_pct": round(max_dd, 2),
        "total_profit_jpy": round(sum(r["profit_jpy"] for r in traded), 0),
        "gross_profit_jpy": gross_profit_jpy,
        "gross_pf": gross_pf,
        "avg_win_r": avg_win_r,
        "avg_loss_r": avg_loss_r,
        "payoff_ratio": payoff_ratio,
        "expectancy_r": expectancy_r,
        "regime_skips": regime_skips,
        "limit_expired": limit_expired,
        "bh_return_pct": bh_return_pct,
        "wf_return_pct": wf_return_pct,
        "alpha_pct": alpha_pct,
        "_gp_jpy": gp,
        "_gl_jpy": gl,
        "history_rows": display_rows,
    }


def _apply_crypto_news_overlay_fast(items: list, news_items: list) -> list:
    """キャッシュ済み銘柄リストに対してニュース速報の影響だけをメモリ上でミリ秒単位に再計算・上書き"""
    if not items:
        return []
    n_list = news_items or []
    out = []
    for raw_it in items:
        it = dict(raw_it)
        s = it["symbol"]
        nm_head = str(it.get("name", "")).split(" ")[0].upper()
        rel_news = [
            n for n in n_list
            if s in n.get("title", "").upper() or (nm_head and nm_head in n.get("title", "").upper())
        ]
        news_adj = (4.5 if rel_news[0]["sent"] == "POS" else (-6.5 if rel_news[0]["sent"] == "NEG" else 1.5)) if rel_news else 0.0
        base_no_news = float(it.get("_base_expect_no_news", it.get("expect_pct", 50.0)))
        new_exp = round(float(np.clip(base_no_news + news_adj, 8.0, 98.5)), 1)
        it["rel_news"] = rel_news
        it["news_adj"] = news_adj
        it["expect_pct"] = new_exp
        if it.get("has_dd") and isinstance(it.get("dd_res"), dict):
            dd_sc = float(it["dd_res"].get("dd_score", new_exp))
            it["fusion_expect_pct"] = round(float(np.clip(new_exp * 0.5 + dd_sc * 0.5, 8.0, 98.5)), 1)
        else:
            it["fusion_expect_pct"] = new_exp
        out.append(it)
    out.sort(key=lambda x: (1 if x["exec_score"] >= 4 else 0, x["fusion_expect_pct"]), reverse=True)
    return out


def analyze_crypto_symbol(
    sym: str,
    style: str,
    usdjpy: float,
    btc_5m: pd.DataFrame,
    total_cap_jpy: float,
    risk_pct: float,
    active_boosts: set,
    news_items: list = None,
    bulk_deriv_map: dict = None,
    btc_regime: dict = None,
    spot_meta_row: dict = None,
    with_orderbook: bool = False,
    parallel_fetch: bool = True,
    btc_15m: pd.DataFrame = None,
    btc_1d: pd.DataFrame = None,
    btc_1h: pd.DataFrame = None,
) -> dict:
    s = normalize_symbol(sym)
    meta = resolve_crypto_metadata(s)
    spec = get_style_spec(style)
    pfx = spec.get("pfx", "デイトレード")
    btc_reg = btc_regime if isinstance(btc_regime, dict) else compute_btc_market_regime(btc_5m)
    need_deriv = not (isinstance(bulk_deriv_map, dict) and s in bulk_deriv_map)

    need_15m = (pfx == "スキャルピング")
    need_1h = (pfx == "デイトレード")
    lim_1d = 365 if pfx == "バイ＆ホールド" else 250

    if parallel_fetch:
        with ThreadPoolExecutor(max_workers=8) as ex:
            f_5m = ex.submit(fetch_crypto_5m_cached, s, 300)
            f_15m = ex.submit(fetch_crypto_15m_cached, s, 600) if need_15m else None
            f_1h = ex.submit(fetch_crypto_1h_cached, s, 720) if need_1h else None
            f_1d = ex.submit(fetch_crypto_1d_cached, s, lim_1d)
            f_1wk = ex.submit(fetch_crypto_1wk_cached, s, 150)
            f_drv = ex.submit(fetch_crypto_derivatives_metrics, s) if need_deriv else None
            f_ob = ex.submit(fetch_orderbook_depth, s, 40) if with_orderbook else None
            f_intel = ex.submit(load_symbol_intel, s)

            df_5m = f_5m.result()
            df_15m = f_15m.result() if f_15m is not None else None
            df_1h = f_1h.result() if f_1h is not None else None
            df_1d = f_1d.result()
            df_1wk = f_1wk.result()
            deriv = f_drv.result() if f_drv is not None else bulk_deriv_map[s]
            ob = f_ob.result() if f_ob is not None else {"valid": False}
            sh_intel = f_intel.result()
    else:
        df_5m = fetch_crypto_5m_cached(s, 300)
        df_15m = fetch_crypto_15m_cached(s, 600) if need_15m else None
        df_1h = fetch_crypto_1h_cached(s, 720) if need_1h else None
        df_1d = fetch_crypto_1d_cached(s, lim_1d)
        df_1wk = fetch_crypto_1wk_cached(s, 150)
        deriv = bulk_deriv_map[s] if not need_deriv else fetch_crypto_derivatives_metrics(s)
        ob = fetch_orderbook_depth(s, depth=40) if with_orderbook else {"valid": False}
        sh_intel = load_symbol_intel(s)

    if df_5m is None or df_5m.empty or len(df_5m) < 25:
        return None

    c = df_5m["Close"].values.astype(float)
    o = df_5m["Open"].values.astype(float)
    h = df_5m["High"].values.astype(float)
    l = df_5m["Low"].values.astype(float)
    v = np.maximum(df_5m["Volume"].values.astype(float), 1.0)
    cv = float(c[-1])

    today_u = now_utc().strftime("%Y-%m-%d")
    d_idx = df_5m.index.strftime("%Y-%m-%d")
    td_mask = (d_idx == today_u)
    if np.any(td_mask):
        tc, th, tl, tv = c[td_mask], h[td_mask], l[td_mask], v[td_mask]
        prev_day_close = float(c[~td_mask][-1]) if np.any(~td_mask) else float(o[td_mask][0])
        vwap_today = float(np.sum(((th + tl + tc) / 3.0) * tv) / max(np.sum(tv), 1.0))
        or15_hi = float(np.max(th[:min(3, len(th))]))
        or15_lo = float(np.min(tl[:min(3, len(tl))]))
    else:
        prev_day_close = float(c[-24]) if len(c) >= 24 else float(o[0])
        vwap_today = float(np.sum(((h[-24:] + l[-24:] + c[-24:]) / 3.0) * v[-24:]) / max(np.sum(v[-24:]), 1.0))
        or15_hi = float(np.max(h[-12:]))
        or15_lo = float(np.min(l[-12:]))

    day_ret = round((cv - prev_day_close) / max(prev_day_close, 1e-12) * 100.0, 2)
    price_4h_pct = round((cv - c[-49]) / max(c[-49], 1e-12) * 100.0, 2) if len(c) >= 49 else day_ret
    rvol = round(float(np.mean(v[-6:])) / max(float(np.mean(v[-48:-6])) if len(v) >= 48 else float(np.mean(v)), 1.0), 2)

    ret_5m = np.diff(c[-49:]) / np.maximum(c[-49:-1], 1e-12) if len(c) >= 20 else np.array([0.003])
    realized_vol_5m = float(np.std(ret_5m)) if len(ret_5m) >= 5 else 0.003

    stk_30m = (c[-1] - c[-7]) / max(c[-7], 1e-12) * 100.0 if len(c) >= 7 else 0.0
    btc_30m = 0.0
    if s != "BTC" and btc_5m is not None and len(btc_5m) >= 7:
        bc = btc_5m["Close"].values.astype(float)
        btc_30m = (bc[-1] - bc[-7]) / max(bc[-7], 1e-12) * 100.0
    rs_30m = round(stk_30m - btc_30m, 2)

    diffs = np.diff(c[-30:])
    g, ls = np.maximum(diffs, 0.0), np.maximum(-diffs, 0.0)
    rsi = round(float(np.clip(100.0 - (100.0 / (1.0 + float(np.mean(g[-14:])) / max(float(np.mean(ls[-14:])), 1e-12))), 5.0, 95.0)), 1)
    clv = (2.0 * c[-20:] - h[-20:] - l[-20:]) / np.maximum(h[-20:] - l[-20:], 1e-12)
    sf = clv * v[-20:]
    ofi_z = round(float(np.clip((float(np.mean(sf[-6:])) - float(np.mean(sf))) / max(float(np.std(sf)), 1.0), -3.0, 3.0)), 2)

    er_n = min(20, len(c) - 1)
    eff_pct = int(np.clip(round(abs(c[-1] - c[-1 - er_n]) / max(float(np.sum(np.abs(np.diff(c[-1 - er_n:])))), 1e-12) * 100.0), 1, 99))
    u_wick = round(float(np.clip(np.mean((h[-12:] - np.maximum(o[-12:], c[-12:])) / np.maximum(h[-12:] - l[-12:], 1e-12)) * 100.0, 0.0, 100.0)), 1)

    recent_96_h = float(np.max(h[-96:])) if len(h) >= 12 else float(np.max(h))
    recent_96_l = float(np.min(l[-96:])) if len(l) >= 12 else float(np.min(l))
    liq_short_px = round_crypto_px(recent_96_h * 1.02)
    liq_long_hunt_px = round_crypto_px(recent_96_l * 0.982)
    liq_zones = [
        {"name": "50xショート清算帯", "lo": round_crypto_px(recent_96_h * 1.015), "hi": round_crypto_px(recent_96_h * 1.025), "dir": "UP"},
        {"name": "50xロング清算狩り帯", "lo": round_crypto_px(recent_96_l * 0.975), "hi": round_crypto_px(recent_96_l * 0.985), "dir": "DOWN"},
    ]

    daily_score, ma25_val, ma75_val, ma200_val, daily_atr = 50, cv, cv, cv, cv * 0.03
    ma_align_lbl = "MA均衡"
    vp_struct_lbl = "⚖️ 標準出来高分布"
    hvn_wall_px = 0.0
    recent_close_60 = []
    if df_1d is not None and len(df_1d) >= 25:
        dc = df_1d["Close"].values.astype(float)
        dh = df_1d["High"].values.astype(float)
        dl = df_1d["Low"].values.astype(float)
        dv = np.maximum(df_1d["Volume"].values.astype(float), 1.0)
        recent_close_60 = [float(x) for x in dc[-60:]]
        ma5_v = float(np.mean(dc[-5:]))
        ma25_val = float(np.mean(dc[-25:]))
        ma75_val = float(np.mean(dc[-min(75, len(dc)):]))
        ma200_val = float(np.mean(dc[-min(200, len(dc)):]))
        bull_po = bool(cv > ma5_v > ma25_val > ma75_val)
        ma_align_lbl = "🔥 強気PO(C>5>25>75)" if bull_po else ("📈 MA25上トレンド" if cv >= ma25_val else "📉 MA25割れ調整")
        daily_score = int(np.clip(50 + (18 if bull_po else (8 if cv >= ma25_val else -10)) + (6 if cv >= ma75_val else -5), 10, 99))
        prev_dc = np.roll(dc, 1); prev_dc[0] = dc[0]
        tr = np.maximum(dh - dl, np.maximum(np.abs(dh - prev_dc), np.abs(dl - prev_dc)))
        daily_atr = max(float(np.mean(tr[-14:])), cv * 0.015)

        hi_1y, lo_1y = float(np.max(dh[-180:])), float(np.min(dl[-180:]))
        bins = np.linspace(lo_1y, hi_1y + 1e-12, 21)
        vp_hist = np.bincount(np.clip(np.digitize((dh[-180:] + dl[-180:] + dc[-180:]) / 3.0, bins) - 1, 0, 19), weights=dv[-180:], minlength=20)
        vp_mean = max(float(np.mean(vp_hist)), 1.0)
        above_bins = [bi for bi in range(20) if bins[bi + 1] >= cv * 1.015 and bins[bi] <= cv * 1.12]
        if not above_bins and cv >= hi_1y * 0.98:
            vp_struct_lbl = "🚀 上値真空地帯(LVN・青天井)"
        elif above_bins:
            hvn_cands = [bi for bi in above_bins if vp_hist[bi] >= vp_mean * 1.8]
            if hvn_cands:
                hvn_wall_px = round_crypto_px(float(bins[min(hvn_cands)]))
                vp_struct_lbl = f"🧱 直上しこり壁(HVN: {fmt_usdt(hvn_wall_px)})"
            elif float(np.mean([vp_hist[bi] for bi in above_bins])) <= vp_mean * 0.45:
                vp_struct_lbl = "🚀 上値真空地帯(LVN・青天井)"

    weekly_score, poc_1wk, cagr_wk = 50, cv, 0.0
    if df_1wk is not None and len(df_1wk) >= 12:
        wc = df_1wk["Close"].values.astype(float)
        wh = df_1wk["High"].values.astype(float)
        wl = df_1wk["Low"].values.astype(float)
        wv = np.maximum(df_1wk["Volume"].values.astype(float), 1.0)
        yrs = max(len(wc) / 52.0, 0.25)
        cagr_wk = round(float(np.clip(((wc[-1] / max(wc[0], 1e-12)) ** (1.0 / yrs) - 1.0) * 100.0, -70.0, 250.0)), 1)
        wbins = np.linspace(float(np.min(wl)), float(np.max(wh)) + 1e-12, 16)
        wprof = np.bincount(np.clip(np.digitize((wh + wl + wc) / 3.0, wbins) - 1, 0, 14), weights=wv, minlength=15)
        pbin = int(np.argmax(wprof))
        poc_1wk = round_crypto_px(float((wbins[pbin] + wbins[pbin + 1]) * 0.5))
        weekly_score = int(np.clip(50 + (12 if cv >= poc_1wk else -6) + np.clip(cagr_wk * 0.4, -15, 22), 10, 99))

    key_lv = compute_key_levels(df_1d, df_5m, ob=ob, liq_zones=liq_zones, poc_1wk=poc_1wk)

    core_vol_sc = float(np.clip(45 + eff_pct * 0.45 + (10 if rvol >= 1.2 else 0), 10, 98))
    core_inst_sc = float(np.clip(50 + ofi_z * 14.0 + (8 if rs_30m >= 0.5 else 0), 10, 98))
    core_mom_sc = float(np.clip(42 + min(rvol, 4.0) * 12.0 + max(day_ret, 0.0) * 2.2, 10, 98))

    w_vol, w_inst, w_mom, w_1d, w_10y = spec["w"]
    w_sum = daily_score * w_1d + weekly_score * w_10y
    w_tot = w_1d + w_10y
    if "core_vol" in active_boosts:
        w_sum += core_vol_sc * w_vol; w_tot += w_vol
    if "core_inst" in active_boosts:
        w_sum += core_inst_sc * w_inst; w_tot += w_inst
    if "core_mom" in active_boosts:
        w_sum += core_mom_sc * w_mom; w_tot += w_mom

    tech_win = round(float(np.clip(w_sum / max(w_tot, 1.0), 10.0, 97.5)), 1)

    fr_pct = float(deriv.get("funding_rate_pct", 0.0)) if deriv.get("valid") else 0.0
    fr_apr = round(fr_pct * 3.0 * 365.0, 1)
    basis_pct = round(float(deriv.get("basis_pct", 0.0)), 3) if deriv.get("valid") else 0.0
    oi_chg_4h = float(deriv.get("oi_chg_4h_pct", 0.0)) if deriv.get("valid") else 0.0
    oi_quad = _classify_oi_quadrant(price_4h_pct, oi_chg_4h)

    n_src = news_items or []
    rel_news = [n for n in n_src if s in n.get("title", "").upper() or meta["name"].split(" ")[0].upper() in n.get("title", "").upper()]
    news_adj = (4.5 if rel_news[0]["sent"] == "POS" else (-6.5 if rel_news[0]["sent"] == "NEG" else 1.5)) if rel_news else 0.0
    fr_adj = 2.5 if (deriv.get("valid") and fr_pct <= -0.015) else (-3.0 if (deriv.get("valid") and fr_pct >= 0.05) else 0.0)

    vol_scale = float(np.clip((daily_atr / max(cv, 1e-12)) / 0.035, 0.65, 1.85))
    intraday_sigma_1h = realized_vol_5m * math.sqrt(12.0)
    raw_sl_base = max(daily_atr * float(spec["atr_sl_mult"]), cv * intraday_sigma_1h * 2.2)
    sl_min_dyn = spec["sl_min_pct"] * min(vol_scale, 1.35)
    sl_max_dyn = spec["sl_max_pct"] * max(vol_scale, 1.0)
    sl_dist = float(np.clip(raw_sl_base, cv * sl_min_dyn, cv * sl_max_dyn))
    tp_dist = float(np.clip(sl_dist * float(spec.get("rr_mult", 2.0)), cv * spec["tp_min_pct"] * min(vol_scale, 1.3), cv * spec["tp_max_pct"] * max(vol_scale, 1.0)))

    sl_cand = max(cv - sl_dist, cv * 0.3)
    if 0 < liq_long_hunt_px < cv and abs(sl_cand - liq_long_hunt_px) / cv <= 0.008:
        sl_cand = min(sl_cand, liq_long_hunt_px * 0.9965)

    if ob.get("valid"):
        bw = float(ob.get("bid_wall_px", 0.0))
        aw = float(ob.get("ask_wall_px", 0.0))
        if 0 < bw < cv and abs(sl_cand - bw) / cv <= 0.007:
            sl_cand = min(sl_cand, bw * 0.9965)
        if aw > cv and (cv + tp_dist) > aw:
            tp_dist = max(aw * 0.997 - cv, sl_dist * 1.3)

    sl_px = round_crypto_px(sl_cand)
    tp_px = round_crypto_px(cv + tp_dist)
    if hvn_wall_px > cv and tp_px > hvn_wall_px:
        tp_px = round_crypto_px(max(hvn_wall_px * 0.995, cv + sl_dist * 1.35))

    dca1_px = round_crypto_px(min(cv, vwap_today))
    dca2_raw = max(liq_long_hunt_px * 1.002, sl_px * 1.005)
    if ob.get("valid") and float(ob.get("bid_wall_px", 0.0)) > sl_px:
        dca2_raw = max(dca2_raw, float(ob["bid_wall_px"]) * 1.0015)
    dca2_px = round_crypto_px(min(dca1_px * 0.996, dca2_raw))

    alt_lot_mul = 1.0 if s == "BTC" else float(btc_reg.get("alt_lot_mult", 1.0))
    alt_exp_adj = 0.0 if s == "BTC" else float(btc_reg.get("alt_exp_adj", 0.0))

    risk_jpy = float(total_cap_jpy) * (float(risk_pct) / 100.0)
    risk_per_unit_jpy = max((cv - sl_px) * usdjpy, cv * usdjpy * 0.005)
    raw_qty = (risk_jpy / risk_per_unit_jpy) * float(spec["lot_mul"]) * alt_lot_mul
    max_qty = (float(total_cap_jpy) / max(cv * usdjpy, 1e-6)) * alt_lot_mul
    opt_qty = max(0.0001, min(raw_qty, max_qty))

    c1_mtf = bool(cv >= vwap_today * 0.996 and cv >= ma25_val * 0.985)
    c2_er = bool(eff_pct >= 26)
    c3_flow = bool(ofi_z >= -0.15)
    c4_rvol = bool(rvol >= 0.85)
    c5_wick = bool(u_wick < 48.0)
    exec_score = int(c1_mtf) + int(c2_er) + int(c3_flow) + int(c4_rvol) + int(c5_wick)

    vol_24h_u = float(spot_meta_row.get("vol_usdt", 0.0)) if isinstance(spot_meta_row, dict) else 0.0
    cost_rate = _estimate_roundtrip_cost(meta["genre"], vol_24h_u)
    wf = _run_crypto_walk_forward(
        df_5m, df_15m, df_1d, s, style, usdjpy,
        total_cap_jpy, risk_pct, cost_rate=cost_rate,
        btc_5m=btc_5m, btc_15m=btc_15m, btc_1d=btc_1d,
        df_1h=df_1h, btc_1h=btc_1h,
    )
    ft_bonus = 0.0
    if wf.get("sample_sufficient", False):
        exp_r = float(wf.get("expectancy_r", 0.0))
        pf_v = float(wf.get("profit_factor", 0.0))
        pf_ex = float(wf.get("pf_ex_best", 0.0))
        if exp_r <= -0.10 or pf_v < 0.90:
            ft_bonus = -8.0
            exec_score = min(exec_score, 3)
        elif exp_r >= 0.25 and pf_v >= 1.30 and (pf_ex >= 1.05 or wf["win_count"] < 3):
            ft_bonus = 5.0
        elif exp_r >= 0.10 and pf_v >= 1.10:
            ft_bonus = 2.5

    btc_guarded = bool(s != "BTC" and btc_reg.get("force_grade_c"))
    if btc_guarded:
        exec_score = min(exec_score, 3)

    base_expect_no_news = round(float(
        tech_win * 0.84 + ofi_z * 3.3 + rs_30m * 1.15 + fr_adj + oi_quad["exp_adj"] + ft_bonus + alt_exp_adj + 5.0
    ), 2)
    expect_pct = round(float(np.clip(base_expect_no_news + news_adj, 8.0, 98.5)), 1)

    if btc_guarded:
        exec_grade = "🔴 Grade-C: BTC急落ガード発動中（アルト押し目待機・飛びつき厳禁）"
    elif exec_score >= 5:
        exec_grade = "🟢 Grade-A: 即時現物買い適格（全5条件クリア）"
    elif exec_score == 4:
        exec_grade = "🔵 Grade-B: 標準執行（VWAP押し目引きつけ）"
    else:
        exec_grade = "🟡 Grade-C: 様子見・押し目待機（無理な飛びつき厳禁）"

    dd_res = sh_intel.get("dd_result") if isinstance(sh_intel.get("dd_result"), dict) else None
    has_dd = bool(dd_res)
    fusion_expect = round(float(np.clip(expect_pct * 0.5 + float(dd_res.get("dd_score", expect_pct)) * 0.5, 8.0, 98.5)), 1) if has_dd else expect_pct

    data_src = str(spot_meta_row.get("source", df_5m.attrs.get("source", "OKX/Bybit"))) if isinstance(spot_meta_row, dict) else df_5m.attrs.get("source", "OKX/Bybit")

    return {
        "symbol": s,
        "name": meta["name"],
        "genre": meta["genre"],
        "theme": meta["theme"],
        "raw_close": round_crypto_px(cv),
        "raw_vwap": round_crypto_px(vwap_today),
        "raw_tp": tp_px,
        "raw_sl": sl_px,
        "dca1_px": dca1_px,
        "dca2_px": dca2_px,
        "liq_short_px": liq_short_px,
        "liq_long_hunt_px": liq_long_hunt_px,
        "or15_high": round_crypto_px(or15_hi),
        "or15_low": round_crypto_px(or15_lo),
        "hvn_wall_px": hvn_wall_px,
        "ma25_str": fmt_usdt(ma25_val),
        "ma75_str": fmt_usdt(ma75_val),
        "ma200_str": fmt_usdt(ma200_val),
        "price_usdt": fmt_usdt(cv),
        "price_jpy": fmt_jpy(cv, usdjpy),
        "vwap_usdt": fmt_usdt(vwap_today),
        "tp_usdt": fmt_usdt(tp_px),
        "tp_jpy": fmt_jpy(tp_px, usdjpy),
        "tp_pct": round((tp_px - cv) / max(cv, 1e-12) * 100.0, 2),
        "sl_usdt": fmt_usdt(sl_px),
        "sl_jpy": fmt_jpy(sl_px, usdjpy),
        "sl_pct": round((sl_px - cv) / max(cv, 1e-12) * 100.0, 2),
        "diff": day_ret,
        "price_4h_pct": price_4h_pct,
        "rvol": rvol,
        "rs_30m": rs_30m,
        "rsi": rsi,
        "ofi_z": ofi_z,
        "eff_pct": eff_pct,
        "upper_wick": u_wick,
        "daily_score": daily_score,
        "weekly_score": weekly_score,
        "ma_align": ma_align_lbl,
        "vp_struct": vp_struct_lbl,
        "poc_1wk_str": fmt_usdt(poc_1wk),
        "cagr_wk": cagr_wk,
        "tech_win": tech_win,
        "_base_expect_no_news": base_expect_no_news,
        "news_adj": news_adj,
        "expect_pct": expect_pct,
        "fusion_expect_pct": fusion_expect,
        "has_dd": has_dd,
        "dd_res": dd_res or {},
        "deriv": deriv,
        "fr_apr": fr_apr,
        "basis_pct": basis_pct,
        "oi_quad": oi_quad,
        "orderbook": ob,
        "key_levels": key_lv,
        "btc_guarded": btc_guarded,
        "btc_regime_state": btc_reg.get("state", "RISK_ON"),
        "cost_rate_pct": round(cost_rate * 100.0, 2),
        "data_source": data_src,
        "exec_score": exec_score,
        "exec_grade": exec_grade,
        "qty": opt_qty,
        "pos_jpy": round(opt_qty * cv * usdjpy, 0),
        "style_name": spec["pfx"],
        "beg_title": spec["beg_title"],
        "dur": spec["dur"],
        "forward_test": wf,
        "rel_news": rel_news,
        "recent_close_60": recent_close_60,
    }


@st.cache_data(ttl=25)
def fetch_focused_crypto_detail(sym: str, style: str, usdjpy: float, total_cap_jpy: float, risk_pct: float, boosts_tuple: tuple) -> dict:
    """フォーカス対象銘柄の精密解析（実板・OI4象限・コンフルエンス）を25秒短TTLキャッシュ"""
    active_boosts = set(boosts_tuple)
    pfx = get_style_spec(style).get("pfx", "デイトレード")
    need_btc_15m = (pfx == "スキャルピング")
    need_btc_1h = (pfx == "デイトレード")

    with ThreadPoolExecutor(max_workers=4) as ex_b:
        f_b5 = ex_b.submit(fetch_crypto_5m_cached, "BTC", 300)
        f_b15 = ex_b.submit(fetch_crypto_15m_cached, "BTC", 600) if need_btc_15m else None
        f_b1h = ex_b.submit(fetch_crypto_1h_cached, "BTC", 720) if need_btc_1h else None
        f_b1d = ex_b.submit(fetch_crypto_1d_cached, "BTC", 365)
        btc_5m = f_b5.result()
        btc_15m = f_b15.result() if f_b15 is not None else None
        btc_1h = f_b1h.result() if f_b1h is not None else None
        btc_1d = f_b1d.result()

    btc_regime = compute_btc_market_regime(btc_5m)
    return analyze_crypto_symbol(
        sym, style, usdjpy, btc_5m,
        total_cap_jpy, risk_pct, active_boosts,
        news_items=None,
        btc_regime=btc_regime,
        with_orderbook=True,
        parallel_fetch=True,
        btc_15m=btc_15m,
        btc_1d=btc_1d,
        btc_1h=btc_1h,
    )


@st.cache_data(ttl=60)
def scan_crypto_universe(style: str, usdjpy: float, total_cap_jpy: float, risk_pct: float, boosts_tuple: tuple) -> tuple:
    """2段階高速スキャン（ニュース分離・並列初期通信＋6並列一括OHLCV解析）"""
    active_boosts = set(boosts_tuple)
    pfx = get_style_spec(style).get("pfx", "デイトレード")
    need_btc_15m = (pfx == "スキャルピング")
    need_btc_1h = (pfx == "デイトレード")

    with ThreadPoolExecutor(max_workers=6) as ex_init:
        f_spot = ex_init.submit(fetch_exchange_spot_tickers)
        f_deriv = ex_init.submit(fetch_all_derivatives_bulk)
        f_btc = ex_init.submit(fetch_crypto_5m_cached, "BTC", 300)
        f_b15 = ex_init.submit(fetch_crypto_15m_cached, "BTC", 600) if need_btc_15m else None
        f_b1h = ex_init.submit(fetch_crypto_1h_cached, "BTC", 720) if need_btc_1h else None
        f_b1d = ex_init.submit(fetch_crypto_1d_cached, "BTC", 365)
        spot_list = f_spot.result()
        bulk_deriv = f_deriv.result()
        btc_5m = f_btc.result()
        btc_15m = f_b15.result() if f_b15 is not None else None
        btc_1h = f_b1h.result() if f_b1h is not None else None
        btc_1d = f_b1d.result()

    spot_map = {x["symbol"]: x for x in spot_list}

    priority_core = [
        "BTC", "ETH", "SOL", "XRP", "BNB", "ADA",
        "SUI", "AVAX", "NEAR", "APT", "ARB", "TON",
        "LINK", "AAVE", "UNI", "ONDO", "TAO", "RENDER",
        "FET", "WLD", "DOGE", "PEPE", "WIF", "BONK"
    ]
    universe = []
    seen = set()
    for sym, nm, g, th in CRYPTO_CORE_TICKERS:
        if sym in priority_core and sym not in seen:
            seen.add(sym)
            universe.append((sym, nm, g, th))

    for tk in spot_list[:20]:
        s = tk["symbol"]
        if s in seen:
            continue
        fr_v = float((bulk_deriv.get(s) or {}).get("funding_rate_pct", 0.0))
        if tk["chg_24h"] >= 4.0 or fr_v <= -0.02:
            seen.add(s)
            meta = resolve_crypto_metadata(s)
            tag = f"マイナスFR踏み上げ ({fr_v:+.3f}%)" if fr_v <= -0.02 else f"取引所急騰 (+{tk['chg_24h']:.1f}%)"
            universe.append((s, meta["name"], meta["genre"], tag))
            if len(universe) >= 28:
                break

    btc_regime = compute_btc_market_regime(btc_5m)
    results = []

    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = {
            ex.submit(
                analyze_crypto_symbol,
                sym, style, usdjpy, btc_5m, total_cap_jpy, risk_pct,
                active_boosts, None, bulk_deriv, btc_regime,
                spot_map.get(sym), False, False,
                btc_15m, btc_1d, btc_1h
            ): sym
            for sym, _, _, _ in universe
        }
        for f in as_completed(futs):
            try:
                res = f.result()
                if res:
                    results.append(res)
            except Exception as e:
                record_system_error("scan_crypto_universe", e)

    results.sort(key=lambda x: (1 if x["exec_score"] >= 4 else 0, x["fusion_expect_pct"]), reverse=True)
    for r in results:
        sync_lab_to_shared(r["symbol"], r, persist=False)

    # 全スキャン銘柄のポートフォリオ合算WF成績を集計
    tot_trades = 0
    tot_wins = 0
    tot_loses = 0
    tot_net_jpy = 0.0
    tot_gross_jpy = 0.0
    tot_gp_jpy = 0.0
    tot_gl_jpy = 0.0
    weighted_exp_sum = 0.0
    bh_rets = []
    wf_rets = []

    for r in results:
        w_item = r.get("forward_test") or {}
        t_n = int(w_item.get("total_days", 0))
        tot_trades += t_n
        tot_wins += int(w_item.get("win_count", 0))
        tot_loses += int(w_item.get("lose_count", 0))
        tot_net_jpy += float(w_item.get("total_profit_jpy", 0.0))
        tot_gross_jpy += float(w_item.get("gross_profit_jpy", 0.0))
        tot_gp_jpy += float(w_item.get("_gp_jpy", 0.0))
        tot_gl_jpy += float(w_item.get("_gl_jpy", 0.0))
        weighted_exp_sum += float(w_item.get("expectancy_r", 0.0)) * t_n
        bh_rets.append(float(w_item.get("bh_return_pct", 0.0)))
        wf_rets.append(float(w_item.get("wf_return_pct", 0.0)))

    weighted_exp_r = round(weighted_exp_sum / max(tot_trades, 1), 3) if tot_trades > 0 else 0.0
    portfolio_pf = min(round(tot_gp_jpy / tot_gl_jpy, 2), 10.0) if tot_gl_jpy > 0 else (10.0 if tot_gp_jpy > 0 else 0.0)
    avg_bh_ret = round(float(np.mean(bh_rets)), 2) if bh_rets else 0.0
    avg_wf_ret = round(float(np.mean(wf_rets)), 2) if wf_rets else 0.0
    avg_alpha_ret = round(avg_wf_ret - avg_bh_ret, 2)

    portfolio_wf = {
        "style_pfx": pfx,
        "scanned_symbols": len(results),
        "total_trades": tot_trades,
        "total_wins": tot_wins,
        "total_loses": tot_loses,
        "total_net_jpy": round(tot_net_jpy, 0),
        "total_gross_jpy": round(tot_gross_jpy, 0),
        "weighted_expectancy_r": weighted_exp_r,
        "portfolio_pf": portfolio_pf,
        "avg_bh_return_pct": avg_bh_ret,
        "avg_wf_return_pct": avg_wf_ret,
        "avg_alpha_pct": avg_alpha_ret,
    }

    scan_meta = {
        "btc_regime": btc_regime,
        "updated_jst": now_jst().strftime("%H:%M:%S"),
        "scanned_count": len(results),
        "source_mode": "OKX/Bybit 一括REST" if spot_list else "yfinanceフォールバック",
        "portfolio_wf": portfolio_wf,
    }
    return results, scan_meta


# =========================================================================
# 4. フォーカス画面用 SVGチャート2種 ＋ リッチ結論HTML ＋ AI監査合議
# =========================================================================
def build_crypto_intraday_svg(df_5m: pd.DataFrame, r: dict) -> str:
    try:
        if df_5m is None or df_5m.empty:
            return ""
        sub = df_5m.tail(48).copy()
        o, h, l, c, v = [sub[col].values.astype(float) for col in ("Open", "High", "Low", "Close", "Volume")]
        n = len(c)
        if n < 5:
            return ""
        typ = (h + l + c) / 3.0
        vwap_arr = np.cumsum(typ * np.maximum(v, 1.0)) / np.cumsum(np.maximum(v, 1.0))
        cv, tp, sl = float(r["raw_close"]), float(r["raw_tp"]), float(r["raw_sl"])
        ob = r.get("orderbook") or {}
        bw = float(ob.get("bid_wall_px", 0.0)) if ob.get("valid") else 0.0
        aw = float(ob.get("ask_wall_px", 0.0)) if ob.get("valid") else 0.0

        p_cands_lo = [float(np.min(l)), sl]
        p_cands_hi = [float(np.max(h)), tp]
        if bw > 0:
            p_cands_lo.append(bw)
        if aw > 0:
            p_cands_hi.append(aw)

        p_min = min(p_cands_lo) * 0.998
        p_max = max(p_cands_hi) * 1.002
        span = max(p_max - p_min, 1e-12)
        W, H, chart_r = 420.0, 215.0, 325.0

        def to_y(val):
            return round(192.0 - ((val - p_min) / span) * 168.0, 1)

        def to_x(idx):
            return round(16.0 + (idx / max(n - 1, 1)) * (chart_r - 20.0), 1)

        bar_w = max(2.2, min(6.5, (chart_r - 20.0) / max(n * 1.45, 1.0)))
        candles, vpts = "", []
        for i in range(n):
            cx = to_x(i)
            yo, yh, yl, yc = to_y(o[i]), to_y(h[i]), to_y(l[i]), to_y(c[i])
            col = "#10b981" if c[i] >= o[i] else "#ef4444"
            candles += (
                f'<line x1="{cx}" y1="{yh}" x2="{cx}" y2="{yl}" stroke="{col}" stroke-width="1"/>'
                f'<rect x="{round(cx - bar_w / 2, 1)}" y="{min(yo, yc)}" width="{round(bar_w, 1)}" height="{max(abs(yc - yo), 1.4)}" fill="{col}"/>'
            )
            vpts.append(f"{cx},{to_y(vwap_arr[i])}")

        y_tp, y_sl = to_y(tp), to_y(sl)
        wall_svg = ""
        if aw > 0:
            y_aw = to_y(aw)
            wall_svg += f'<line x1="14" y1="{y_aw}" x2="{chart_r}" y2="{y_aw}" stroke="#f59e0b" stroke-width="1" stroke-dasharray="2,2"/><text x="16" y="{max(12.0, y_aw - 2)}" fill="#fde047" font-size="8">売壁 {fmt_usdt(aw)}</text>'
        if bw > 0:
            y_bw = to_y(bw)
            wall_svg += f'<line x1="14" y1="{y_bw}" x2="{chart_r}" y2="{y_bw}" stroke="#38bdf8" stroke-width="1" stroke-dasharray="2,2"/><text x="16" y="{min(206.0, y_bw + 9)}" fill="#7dd3fc" font-size="8">買壁 {fmt_usdt(bw)}</text>'

        return (
            f'<div class="svg-chart-wrap">'
            f'<div style="font-size:11px;font-weight:800;color:#38bdf8;margin-bottom:4px;">📊 直近5分足ローソク × UTC当日VWAP × 実板壁・TP/SLガード</div>'
            f'<svg viewBox="0 0 {int(W)} {int(H)}" width="100%" style="max-height:220px;display:block;">'
            f'{candles}'
            f'<polyline fill="none" stroke="#38bdf8" stroke-width="1.8" points="{" ".join(vpts)}"/>'
            f'{wall_svg}'
            f'<line x1="14" y1="{y_tp}" x2="{chart_r}" y2="{y_tp}" stroke="#10b981" stroke-width="1.2" stroke-dasharray="4,2"/>'
            f'<text x="{chart_r - 2}" y="{max(12.0, y_tp - 2)}" fill="#6ee7b7" font-size="8.5" font-weight="bold" text-anchor="end">TP {fmt_usdt(tp)}</text>'
            f'<line x1="14" y1="{y_sl}" x2="{chart_r}" y2="{y_sl}" stroke="#ef4444" stroke-width="1.2" stroke-dasharray="4,2"/>'
            f'<text x="{chart_r - 2}" y="{min(208.0, y_sl + 9)}" fill="#fca5a5" font-size="8.5" font-weight="bold" text-anchor="end">SL {fmt_usdt(sl)}</text>'
            f'</svg></div>'
        )
    except Exception:
        return ""


def build_crypto_forecast_svg(r: dict) -> str:
    try:
        cv = float(r["raw_close"])
        tp = float(r["raw_tp"])
        sl = float(r["raw_sl"])
        ent = float(r.get("dca1_px") or min(cv, float(r["raw_vwap"])))
        half_p = round_crypto_px(ent + (ent - sl))
        xs = [45.0, 135.0, 225.0, 305.0]
        ys_px = [cv, ent, half_p, tp]
        p_min, p_max = min(ys_px + [sl]) * 0.996, max(ys_px + [tp]) * 1.004
        span = max(p_max - p_min, 1e-12)

        def to_y(v):
            return round(155.0 - ((v - p_min) / span) * 125.0, 1)

        ys = [to_y(v) for v in ys_px]
        y_tp, y_half, y_sl = to_y(tp), to_y(half_p), to_y(sl)
        path_d = f"M {xs[0]} {ys[0]} Q {round((xs[0] + xs[1]) / 2, 1)} {ys[1]}, {xs[1]} {ys[1]} Q {round((xs[1] + xs[2]) / 2, 1)} {ys[2]}, {xs[2]} {ys[2]} T {xs[3]} {ys[3]}"
        return (
            f'<div class="svg-chart-wrap" style="border-color:rgba(16,185,129,0.45);">'
            f'<div style="font-size:10.5px;font-weight:800;color:#6ee7b7;margin-bottom:4px;">🗺️ 24時間想定値動きナビ（2段階DCA押し目買い → +1.0R半分利確 → TP到達）</div>'
            f'<svg viewBox="0 0 360 180" width="100%" style="max-height:185px;display:block;">'
            f'<line x1="30" y1="{y_tp}" x2="345" y2="{y_tp}" stroke="#10b981" stroke-width="1.2" stroke-dasharray="4,3"/>'
            f'<text x="342" y="{max(12.0, y_tp - 3)}" fill="#6ee7b7" font-size="8.5" font-weight="bold" text-anchor="end">🎯 TP ({fmt_usdt(tp)})</text>'
            f'<line x1="30" y1="{y_half}" x2="345" y2="{y_half}" stroke="#facc15" stroke-width="1" stroke-dasharray="3,3"/>'
            f'<text x="342" y="{max(22.0, y_half - 3)}" fill="#fde047" font-size="8.5" font-weight="bold" text-anchor="end">💰 +1.0R ({fmt_usdt(half_p)})</text>'
            f'<line x1="30" y1="{y_sl}" x2="345" y2="{y_sl}" stroke="#ef4444" stroke-width="1.3" stroke-dasharray="4,2"/>'
            f'<text x="342" y="{min(175.0, y_sl + 11)}" fill="#fca5a5" font-size="8.5" font-weight="bold" text-anchor="end">🛡️ SL ({fmt_usdt(sl)})</text>'
            f'<path d="{path_d}" fill="none" stroke="#34d399" stroke-width="2.5" stroke-dasharray="5,3"/>'
            f'<circle cx="{xs[0]}" cy="{ys[0]}" r="4" fill="#94a3b8"/><text x="{xs[0]}" y="{max(12.0, ys[0] - 6)}" fill="#cbd5e1" font-size="8.5" text-anchor="middle">現在値</text>'
            f'<circle cx="{xs[1]}" cy="{ys[1]}" r="5" fill="#38bdf8"/><text x="{xs[1]}" y="{min(174.0, ys[1] + 13)}" fill="#7dd3fc" font-size="8.5" font-weight="bold" text-anchor="middle">🛒 1回目({fmt_usdt(ent)})</text>'
            f'<circle cx="{xs[2]}" cy="{ys[2]}" r="4.5" fill="#facc15"/><text x="{xs[2]}" y="{max(12.0, ys[2] - 6)}" fill="#fde047" font-size="8.5" text-anchor="middle">+1.0R利確</text>'
            f'<circle cx="{xs[3]}" cy="{ys[3]}" r="5" fill="#10b981"/><text x="{xs[3]}" y="{max(12.0, ys[3] - 6)}" fill="#6ee7b7" font-size="8.5" font-weight="bold" text-anchor="middle">TP到達</text>'
            f'</svg></div>'
        )
    except Exception:
        return ""


def _render_ticket_copy_bar(r: dict):
    """フォーカス画面用：推奨数量・1回目指値・2回目指値・TP・SL のワンタップコピーバー"""
    sym = r["symbol"]
    items = [
        {"label": "数量", "val": f"{r['qty']:.6g}", "disp": f"{fmt_qty(r['qty'])} {sym}", "color": "#c084fc"},
        {"label": "1回目指値", "val": str(r.get("dca1_px", r["raw_vwap"])), "disp": fmt_usdt(r.get("dca1_px", r["raw_vwap"])), "color": "#38bdf8"},
        {"label": "2回目DCA", "val": str(r.get("dca2_px", r["raw_sl"])), "disp": fmt_usdt(r.get("dca2_px", r["raw_sl"])), "color": "#7dd3fc"},
        {"label": "TP目標", "val": str(r["raw_tp"]), "disp": r["tp_usdt"], "color": "#10b981"},
        {"label": "SL逆指値", "val": str(r["raw_sl"]), "disp": r["sl_usdt"], "color": "#ef4444"},
    ]
    btns = []
    for idx, it in enumerate(items):
        lbl = html.escape(it["label"])
        disp = html.escape(it["disp"])
        raw_v = json.dumps(it["val"])
        col = it["color"]
        btns.append(
            f'<button class="cpb" id="fcp_{idx}" onclick=\'cpVal("fcp_{idx}", {raw_v})\' '
            f'style="border-color:rgba(148,163,184,0.28);color:{col};">{lbl}: <b>{disp}</b></button>'
        )
    html_code = f"""<!DOCTYPE html><html><head><meta charset="UTF-8"><style>
      html,body{{margin:0;padding:0;background:transparent;font-family:'JetBrains Mono',monospace;}}
      .row{{display:flex;gap:5px;overflow-x:auto;scrollbar-width:none;padding:2px 0;}}
      .row::-webkit-scrollbar{{display:none;}}
      .cpb{{flex-shrink:0;background:#0f172a;border:1px solid;border-radius:6px;padding:4px 8px;font-size:10px;font-family:'JetBrains Mono',monospace;cursor:pointer;white-space:nowrap;}}
      .cpb b{{color:#f8fafc;margin-left:2px;}}
      .cpb.ok{{background:rgba(16,185,129,0.25)!important;border-color:#10b981!important;color:#6ee7b7!important;font-weight:800;}}
    </style></head><body><div class="row">{"".join(btns)}</div><script>
      function cpVal(id, v) {{
        var b = document.getElementById(id);
        function done() {{
          if (!b) return;
          var old = b.innerHTML;
          b.classList.add('ok');
          b.textContent = '✓ コピー済: ' + v;
          setTimeout(function() {{ b.classList.remove('ok'); b.innerHTML = old; }}, 1100);
        }}
        if (navigator.clipboard && navigator.clipboard.writeText) {{
          navigator.clipboard.writeText(v).then(done).catch(function() {{ fb(v, done); }});
        }} else {{ fb(v, done); }}
      }}
      function fb(t, cb) {{
        try {{
          var ta = document.createElement('textarea');
          ta.value = t; ta.style.position = 'fixed'; ta.style.opacity = '0';
          document.body.appendChild(ta); ta.focus(); ta.select();
          document.execCommand('copy'); document.body.removeChild(ta); cb();
        }} catch (e) {{}}
      }}
    </script></body></html>"""
    components.html(html_code, height=34)


def build_crypto_verdict_html(r: dict, usdjpy: float) -> str:
    sym = r["symbol"]
    wf = r["forward_test"]
    hist_rows = wf.get("history_rows", [])
    cv, tp, sl = float(r["raw_close"]), float(r["raw_tp"]), float(r["raw_sl"])
    dca1 = float(r.get("dca1_px") or min(cv, float(r["raw_vwap"])))
    dca2 = float(r.get("dca2_px") or sl)
    avg_dca = round_crypto_px((dca1 + dca2) * 0.5)
    half_p = round_crypto_px(dca1 + (dca1 - sl))
    qty = float(r["qty"])
    half_q = qty * 0.5
    oi_quad = r.get("oi_quad") or {}
    ob = r.get("orderbook") or {}
    key_lv = r.get("key_levels") or {}

    ob_line = "実板データ取得待機"
    if ob.get("valid"):
        imb = float(ob.get("imbalance_pct", 0.0))
        bw_p, bw_u = float(ob.get("bid_wall_px", 0.0)), float(ob.get("bid_wall_usd", 0.0))
        aw_p, aw_u = float(ob.get("ask_wall_px", 0.0)), float(ob.get("ask_wall_usd", 0.0))
        ob_line = (
            f"板不均衡=<b>{imb:+.1f}%</b> ｜ "
            f"最強買壁=<b>{fmt_usdt(bw_p)}</b> (${bw_u / 1e3:,.0f}k) ｜ "
            f"最強売壁=<b>{fmt_usdt(aw_p)}</b> (${aw_u / 1e3:,.0f}k)"
        )

    confs = key_lv.get("confluences") or []
    conf_line = " / ".join(html.escape(c["label"]) for c in confs[:3]) if confs else "単一レベル分散（重複なし）"

    traded = [x for x in reversed(hist_rows) if x.get("result_category") != "NOTRADE"]
    eq_svg = ""
    if traded:
        cum_v = [0.0]
        acc = 0.0
        for tr in traded:
            acc += float(tr.get("return_pct", 0.0))
            cum_v.append(round(acc, 2))
        cmin, cmax = min(cum_v), max(cum_v)
        sp = max(cmax - cmin, 0.5)
        pts = [f"{round(10 + (i / max(len(cum_v) - 1, 1)) * 320, 1)},{round(55 - ((v - cmin) / sp) * 42, 1)}" for i, v in enumerate(cum_v)]
        lcol = "#10b981" if cum_v[-1] >= 0 else "#ef4444"
        eq_svg = (
            f'<div style="background:rgba(15,23,42,0.65);border:1px solid rgba(56,189,248,0.25);border-radius:8px;padding:7px 9px;margin-bottom:7px;">'
            f'<svg viewBox="0 0 340 66" width="100%" style="max-height:70px;display:block;">'
            f'<polyline fill="none" stroke="{lcol}" stroke-width="2.2" points="{" ".join(pts)}"/>'
            f'<text x="12" y="12" fill="#94a3b8" font-size="8.5">累積リターン推移 ({len(traded)}戦 / 往復コスト{r.get("cost_rate_pct", 0.15)}%反映)</text>'
            f'<text x="328" y="12" fill="{lcol}" font-size="9.5" font-weight="bold" text-anchor="end">{cum_v[-1]:+.2f}%</text>'
            f'</svg></div>'
        )

    rows_html = ""
    for hr in hist_rows[:14]:
        rcat = hr.get("result_category", "NOTRADE")
        rc = "#10b981" if rcat == "WIN" else ("#ef4444" if rcat == "LOSE" else ("#fde047" if rcat == "SCRATCH" else "#94a3b8"))
        ret_s = "-" if rcat == "NOTRADE" else f"{hr['return_pct']:+.2f}%"
        prof_s = "未約定" if rcat == "NOTRADE" else f"{hr['profit_jpy']:+,.0f}円"
        rows_html += f"<tr><td>{hr['date']} {hr['entry_hm']}</td><td>{html.escape(hr['plan_short'])}</td><td>{hr['entry_str']} → {hr['exit_str']}</td><td style='color:{rc};font-weight:800;'>{html.escape(hr['outcome'])}</td><td style='color:{rc};font-weight:800;'>{ret_s} ({prof_s})</td></tr>"

    tot_jpy = wf["total_profit_jpy"]
    tot_col = "#10b981" if tot_jpy >= 0 else "#ef4444"
    gross_jpy = wf.get("gross_profit_jpy", tot_jpy)
    gross_col = "#10b981" if gross_jpy >= 0 else "#ef4444"
    exp_r_val = float(wf.get("expectancy_r", 0.0))
    exp_r_col = "#10b981" if exp_r_val > 0 else ("#ef4444" if exp_r_val < 0 else "#fde047")
    bh_pct = float(wf.get("bh_return_pct", 0.0))
    alpha_pct = float(wf.get("alpha_pct", 0.0))
    alpha_col = "#10b981" if alpha_pct >= 0 else "#ef4444"
    wf_tf_s = f" ｜ {html.escape(wf.get('wf_tf_label', ''))}" if wf.get("wf_tf_label") else ""
    sess_s = f" ｜ 最強時間帯: <b>{html.escape(wf.get('best_session_label', ''))}</b>" if wf.get("best_session_label") else ""
    samp_warn_s = ' <span style="color:#f59e0b;">(サンプル不足)</span>' if not wf.get("sample_sufficient", True) else ""

    tv_url = f"https://www.tradingview.com/chart/?symbol=OKX%3A{urllib.parse.quote(sym)}USDT"
    okx_url = f"https://www.okx.com/trade-spot/{urllib.parse.quote(sym.lower())}-usdt"
    bybit_url = f"https://www.bybit.com/trade/spot/{urllib.parse.quote(sym)}/USDT"

    return (
        f'<div class="order-ticket-box">'
        f'<div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:4px;">'
        f'<span style="font-size:12.5px;font-weight:900;color:#38bdf8;">📱 現物取引所即発注用・2段階DCA＆OCOチケット（{r["style_name"]}）</span>'
        f'<span style="font-size:10px;color:#fde047;font-weight:700;">※国内取引所は「販売所」ではなく必ず「板取引(取引所)」で指値発注</span></div>'
        f'<div class="order-ticket-grid">'
        f'<div class="order-ticket-cell"><div style="font-size:9.5px;color:#94a3b8;">① 推奨合計数量 ＆ 円予算</div><div style="font-size:11.5px;font-weight:900;color:#6ee7b7;">{fmt_qty(qty)} {sym} (¥{r["pos_jpy"]:,.0f})</div></div>'
        f'<div class="order-ticket-cell"><div style="font-size:9.5px;color:#94a3b8;">② 1回目VWAP指値 (50%)</div><div style="font-size:11.5px;font-weight:800;color:#38bdf8;">{fmt_usdt(dca1)} ({fmt_qty(half_q)} {sym})</div></div>'
        f'<div class="order-ticket-cell"><div style="font-size:9.5px;color:#94a3b8;">③ 2回目清算帯DCA (50%)</div><div style="font-size:11.5px;font-weight:800;color:#7dd3fc;">{fmt_usdt(dca2)} (平均:{fmt_usdt(avg_dca)})</div></div>'
        f'<div class="order-ticket-cell"><div style="font-size:9.5px;color:#fde047;">④ +1.0R 半分利確ライン</div><div style="font-size:11.5px;font-weight:800;color:#fde047;">{fmt_usdt(half_p)} ({fmt_jpy(half_p, usdjpy)})</div></div>'
        f'<div class="order-ticket-cell"><div style="font-size:9.5px;color:#10b981;">⑤ 最終利確目標 (TP指値)</div><div style="font-size:11.5px;font-weight:900;color:#10b981;">{r["tp_usdt"]} ({r["tp_jpy"]})</div></div>'
        f'<div class="order-ticket-cell"><div style="font-size:9.5px;color:#ef4444;">⑥ ストップ狩り回避SL</div><div style="font-size:11.5px;font-weight:900;color:#ef4444;">{r["sl_usdt"]} ({r["sl_jpy"]})</div></div>'
        f'</div>'
        f'<div class="ext-link-row">'
        f'<a class="ext-link-pill" href="{tv_url}" target="_blank">📈 TradingView</a>'
        f'<a class="ext-link-pill" href="{okx_url}" target="_blank">⚡ OKX 現物板</a>'
        f'<a class="ext-link-pill" href="{bybit_url}" target="_blank">🟡 Bybit 現物板</a>'
        f'</div></div>'
        f'<div style="background:rgba(14,165,233,0.14);border:1px solid rgba(14,165,233,0.4);border-radius:8px;padding:8px 11px;margin-bottom:8px;font-size:11.5px;line-height:1.68;color:#e0f2fe;">'
        f'<b>🧬 3階層MTF ＆ 先物4象限 ＆ 実板壁統合診断:</b><br>'
        f'・<b>第1層（週足サイクル）:</b> 週足POC=<b>{r["poc_1wk_str"]}</b> ｜ 年率成長率=<b>{r["cagr_wk"]:+.1f}%</b> ｜ 週足スコア=<b>{r["weekly_score"]}点</b><br>'
        f'・<b>第2層（日足トレンド）:</b> <b>{html.escape(r["ma_align"])}</b>（MA25={r["ma25_str"]} / MA75={r["ma75_str"]}）｜ 上値構造=<b>{html.escape(r["vp_struct"])}</b><br>'
        f'・<b>第3層（先物4象限＆FR年率）:</b> <b>{html.escape(oi_quad.get("label", "-"))}</b> ｜ FR年率=<b>{r.get("fr_apr", 0.0):+.1f}%</b> ｜ ベーシス=<b>{r.get("basis_pct", 0.0):+.3f}%</b><br>'
        f'・<b>第4層（実板オーダーブック）:</b> {ob_line}<br>'
        f'・<b>第5層（MTFコンフルエンス）:</b> {conf_line}'
        f'</div>'
        f'<div class="beginner-action-box">'
        f'<b>🔰 {html.escape(r["name"])} {html.escape(r["beg_title"])}</b><br>'
        f'<b>💡 1. なぜ今この銘柄に注目なのか？</b><br>週足POC（{r["poc_1wk_str"]}）と日足25日線（{r["ma25_str"]}）に支えられ、対BTC超過リターン（{r["rs_30m"]:+.2f}%）・{html.escape(oi_quad.get("desc", ""))}<br>'
        f'<b>🛒 2. 失敗しない注文の出し方（2段階DCA押し目買い）</b><br>成行飛びつきは避け、まずUTC当日VWAP付近（<b>{fmt_usdt(dca1)}</b>）で予算の50%（<b>{fmt_qty(half_q)} {sym}</b>）を指値買いし、50xロング清算狩り帯付近（<b>{fmt_usdt(dca2)}</b>）に残りの50%を構えます（両方約定時の平均取得単価は <b>{fmt_usdt(avg_dca)}</b>）。<br>'
        f'<b>💰 3. どこで利益確定する？</b><br>損切り幅と同じ利益（<b>{fmt_usdt(half_p)} / +1.0R</b>）に到達したら保有数量の50%を利確し、残りの逆指値を買値（建値）へ引き上げてノーリスクで最終目標（<b>{r["tp_usdt"]}</b>）を狙います。<br>'
        f'<b>🛡️ 4. 資産を守る保険（ストップ狩り回避SL）</b><br>清算狩りの下ヒゲ刈りを避けるため、50x清算帯（{fmt_usdt(r.get("liq_long_hunt_px", sl))}）のさらに外側である <b>{r["sl_usdt"]}（{r["sl_jpy"]}）</b> に必ず逆指値を設定してください。'
        f'{build_crypto_forecast_svg(r)}'
        f'</div>'
        f'<div style="background:rgba(2,6,23,0.85);border:1px solid rgba(56,189,248,0.35);border-radius:8px;padding:10px 12px;margin-top:10px;">'
        f'<div style="font-size:12px;font-weight:800;color:#38bdf8;margin-bottom:4px;">📊 スタイル適応型リークフリー検証（往復コスト{r.get("cost_rate_pct", 0.15)}%反映・現物LONG{wf_tf_s}）</div>'
        f'<div style="font-size:11px;color:#fde047;margin-bottom:6px;line-height:1.6;">'
        f'約定 <b>{wf["total_days"]}戦</b> (指値失効 <b>{wf.get("limit_expired", 0)}</b> / 環境回避 <b>{wf.get("regime_skips", 0)}</b>) ｜ '
        f'期待値: <b style="color:{exp_r_col};">{exp_r_val:+.3f}R</b>{samp_warn_s} (勝率 <b>{wf["actual_win_rate"]}%</b> / 平均勝 <b>+{wf.get("avg_win_r", 0)}R</b> / 負 <b>-{wf.get("avg_loss_r", 0)}R</b> / RR <b>{wf.get("payoff_ratio", 0)}</b>) ｜ '
        f'PF: <b>{wf["profit_factor"]}</b> (外れ値除去PF: <b>{wf.get("pf_ex_best", 0)}</b> / コスト前PF: <b>{wf.get("gross_pf", 0)}</b>) ｜ SQN: <b>{wf["sqn"]}</b> ｜ '
        f'純損益: <b style="color:{tot_col};">{tot_jpy:+,.0f}円</b> (コスト前: <b style="color:{gross_col};">{gross_jpy:+,.0f}円</b>) ｜ '
        f'同期間単純保有: <b>{bh_pct:+.2f}%</b> (超過α: <b style="color:{alpha_col};">{alpha_pct:+.2f}%</b>){sess_s}'
        f'</div>'
        f'{eq_svg}'
        f'<div class="admin-table-container"><table class="admin-table"><thead><tr><th>検証日(JST)</th><th>戦術</th><th>約定→決済</th><th>結果</th><th>純損益(円換算)</th></tr></thead><tbody>{rows_html}</tbody></table></div>'
        f'</div>'
    )


def _build_rule_based_council_turns(r: dict, uq: str = "", btc_regime: dict = None) -> list:
    sym = r["symbol"]
    wf = r["forward_test"]
    reg_lbl = (btc_regime or {}).get("badge", r.get("btc_regime_state", "RISK-ON"))
    oi_lbl = (r.get("oi_quad") or {}).get("label", "-")
    ob = r.get("orderbook") or {}
    ob_txt = f"板不均衡{ob.get('imbalance_pct', 0):+.1f}% / 買壁{fmt_usdt(ob.get('bid_wall_px', 0))} / 売壁{fmt_usdt(ob.get('ask_wall_px', 0))}" if ob.get("valid") else "板情報標準"

    if uq:
        return [
            {"speaker": "🔥 IGNIS", "role_label": "短期モメンタム執行 [統計推論]", "tone": "agree", "text": f"ご質問の点について、{sym}/USDTは現在 {r['price_usdt']}（{r['price_jpy']}）です。1回目DCA指値（{fmt_usdt(r.get('dca1_px', r['raw_vwap']))}）での反発確認後に分割エントリーするのが最も期待値が高いです。"},
            {"speaker": "🛡️ AEGIS", "role_label": "リスク・資金管理 [統計推論]", "tone": "normal", "text": f"現在のBTCレジームは「{reg_lbl}」です。ストップ狩り回避SL {r['sl_usdt']}（{r['sl_jpy']}）を厳守し、+1.0R到達時に保有数量（{fmt_qty(r['qty'])} {sym}）の半分を利確して建値ロックしてください。"},
        ]
    return [
        {"speaker": "🔥 IGNIS", "role_label": "短期モメンタム執行 [統計推論]", "tone": "agree" if r["diff"] >= 0 else "doubt", "text": f"{sym}/USDTは現在 {r['price_usdt']}（{r['price_jpy']} / 24h {r['diff']:+.2f}%）、対BTC 30m RSは {r['rs_30m']:+.2f}% です。1回目DCA（{fmt_usdt(r.get('dca1_px', r['raw_vwap']))}）への押し目反発確認後に現物買いを執行します。"},
        {"speaker": "📐 TECHNOS", "role_label": "3階層MTF・実板壁解析 [統計推論]", "tone": "normal", "text": f"週足POC={r['poc_1wk_str']}×日足「{r['ma_align']}」×上値構造「{r['vp_struct']}」。実板状況は「{ob_txt}」で、売り壁手前の {r['tp_usdt']} をTP目標に設定しています。"},
        {"speaker": "👁️ SENTINEL", "role_label": "BTCレジーム・OI4象限監査 [統計推論]", "tone": "rage" if r.get("btc_guarded") else "doubt", "text": f"BTC市場レジームは「{reg_lbl}」、先物需給は「{oi_lbl}」（FR年率 {r.get('fr_apr', 0):+.1f}%）。清算狩り帯 {fmt_usdt(r.get('liq_long_hunt_px', r['raw_sl']))} の外側 {r['sl_usdt']} 割れでは機械的に撤退します。"},
        {"speaker": "🛡️ AEGIS", "role_label": "スタイル別WF・円予算管理 [統計推論]", "tone": "agree", "text": f"往復コスト{r.get('cost_rate_pct', 0.15)}%反映のWF検証（勝率 {wf['actual_win_rate']}% / PF={wf['profit_factor']} / SQN={wf['sqn']}）から推奨購入数量 {fmt_qty(r['qty'])} {sym}（約¥{r['pos_jpy']:,.0f}）を算出。+1.0R到達時に50%分割利確＋建値ロックを実行します。"},
        {"speaker": "👑 NEXUS", "role_label": "最終執行裁定統括 [統計推論]", "tone": "normal", "text": f"【{r['exec_grade']}】統合期待度 {r['fusion_expect_pct']}%。{r['dur']} のルールに従い現物LONGで執行します。"},
    ]


def generate_crypto_council(r: dict, uq: str = "", hist: list = None, btc_regime: dict = None, force_refresh: bool = False) -> tuple:
    sym = r["symbol"]
    nm = r["name"]
    st_name = r["style_name"]
    is_initial_call = (not str(uq or "").strip()) and (not hist)

    if is_initial_call and not force_refresh:
        cached_pair = _get_cached_ai_council(sym, st_name)
        if cached_pair:
            c_turns, c_eng = cached_pair
            return c_turns, f"{c_eng} [DBキャッシュ済]"

    has_key = bool(load_gemini_cfg().get("api_key"))
    h_str = "\n".join([f"{'ユーザー' if x.get('is_user') else x.get('speaker', '')}: {x.get('text', '')}" for x in (hist or [])[-6:] if "round" not in x])
    reg_lbl = (btc_regime or {}).get("badge", r.get("btc_regime_state", "RISK-ON"))
    oi_lbl = (r.get("oi_quad") or {}).get("label", "-")
    ob = r.get("orderbook") or {}
    ob_txt = f"板不均衡{ob.get('imbalance_pct', 0):+.1f}% / 買壁{fmt_usdt(ob.get('bid_wall_px', 0))} / 売壁{fmt_usdt(ob.get('ask_wall_px', 0))}" if ob.get("valid") else "板情報標準"

    if has_key:
        sys_p = (
            "あなたは暗号資産（現物SPOT LONG専念）のクオンツ監査委員会5名（IGNIS / TECHNOS / SENTINEL / AEGIS / NEXUS）です。"
            "以下の実測指標とこれまでの会話履歴に基づき、論理的かつ具体的なJSON配列のみ出力してください。"
            '[{"speaker":"アイコン 名前","role_label":"専門スタンス","tone":"agree|doubt|normal","text":"内容"}]'
        )
        user_p = (
            f"銘柄: {sym}/USDT ({nm}) / スタイル: {st_name} / グレード: {r['exec_grade']}\n"
            f"BTC市場レジーム: {reg_lbl}\n"
            f"現在値: {r['price_usdt']} ({r['price_jpy']}) / 24h: {r['diff']:+.2f}% / 対BTC 30mRS: {r['rs_30m']:+.2f}%\n"
            f"1回目DCA: {fmt_usdt(r.get('dca1_px', r['raw_vwap']))} / 2回目DCA: {fmt_usdt(r.get('dca2_px', r['raw_sl']))} / TP: {r['tp_usdt']} ({r['tp_pct']:+.2f}%) / SL: {r['sl_usdt']} ({r['sl_pct']:+.2f}%)\n"
            f"日足: {r['ma_align']} / 出来高構造: {r['vp_struct']} / 実板壁: {ob_txt}\n"
            f"先物需給4象限: {oi_lbl} / FR年率: {r.get('fr_apr', 0):+.1f}% / ベーシス: {r.get('basis_pct', 0):+.3f}%\n"
            f"WF検証: 勝率{r['forward_test']['actual_win_rate']}% / PF={r['forward_test']['profit_factor']} / SQN={r['forward_test']['sqn']}\n"
            f"会話履歴:\n{h_str}\n"
            f"今回の入力: {uq if uq else '現物買いの優位性・BTCレジーム影響・実板壁リスク監査合議'}"
        )
        tok_limit = 2048 if is_initial_call else 1536
        raw_txt, used_m = call_real_llm_api(sys_p, user_p, expect_json=True, max_tokens=tok_limit)
        if raw_txt:
            try:
                cleaned = re.sub(r"```json|```", "", raw_txt).strip()
                m = re.search(r"\[.*\]", cleaned, re.DOTALL)
                parsed = json.loads(m.group(0) if m else cleaned)
                if isinstance(parsed, list) and parsed:
                    eng_lbl = f"🔵 Gemini AI生成クオンツ監査合議（稼働モデル: {used_m}）"
                    if is_initial_call:
                        _save_cached_ai_council(sym, st_name, parsed, eng_lbl)
                    return parsed, eng_lbl
            except Exception:
                pass

    turns = _build_rule_based_council_turns(r, uq=uq, btc_regime=btc_regime)
    return turns, "⚙️ 統計ルールベース自動推論（API消費ゼロ・ボタンを押すとGemini AI精密合議を実行します）"


def _fmt_turn(t: dict) -> str:
    if "round" in t:
        return f'<div class="round-divider">{html.escape(t["round"])}</div>'
    if t.get("is_user"):
        return f'<div class="chat-bubble-user"><div style="font-weight:800;color:#38bdf8;font-size:11.5px;margin-bottom:3px;">🗣️ あなたの質問・投下レス:</div><div style="color:#ffffff;font-size:12.5px;font-weight:600;">{html.escape(t["text"])}</div></div>'
    b_cls = {"doubt": "chat-bubble-doubt", "rage": "chat-bubble-rage", "agree": "chat-bubble-agree"}.get(t.get("tone", "normal"), "chat-bubble-ai")
    return f'<div class="{b_cls}"><div style="font-weight:700;color:#38bdf8;font-size:11px;margin-bottom:2px;">{html.escape(t.get("speaker", ""))} <span style="color:#94a3b8;font-size:10px;">[{html.escape(t.get("role_label", ""))}]</span></div><div>{html.escape(t.get("text", ""))}</div></div>'


### [Part 1/2 完了：次は「続き」と返信してください]
# =========================================================================
# 5. カード描画（実板壁・OI4象限・BTCサーキットブレーカー・ワンタップコピー対応）
# =========================================================================
def render_crypto_card(r: dict, usdjpy: float, rank: int = None, kp: str = "card", is_focused: bool = False, btc_regime: dict = None, api_saver_mode: bool = True):
    sym = r["symbol"]
    dc = "#10b981" if r["diff"] >= 0 else "#ef4444"
    ds = "+" if r["diff"] > 0 else ""
    rk_h = f'<span class="pill-badge" style="background:#f59e0b;color:#0f172a;border:none;font-weight:900;">#{rank}</span>' if rank else ""
    side_badge = '<span class="pill-badge" style="background:rgba(16,185,129,0.2);border-color:#34d399;color:#a7f3d0;font-weight:900;">SPOT LONG</span>'
    ex_sc = r["exec_score"]
    ex_col = "#fca5a5" if r.get("btc_guarded") else ("#6ee7b7" if ex_sc >= 5 else ("#7dd3fc" if ex_sc == 4 else "#fde047"))
    ex_badge = f'<span class="pill-badge" style="color:{ex_col};font-weight:800;">{html.escape(r["exec_grade"].split(":")[0])}</span>'
    dd_badge = '<span class="pill-badge" style="background:rgba(249,115,22,0.25);border-color:#f97316;color:#fdba74;font-weight:900;">🔥 DD統合済</span>' if r["has_dd"] else ""
    guard_badge = '<span class="pill-badge" style="background:rgba(239,68,68,0.28);border-color:#ef4444;color:#fecaca;font-weight:900;">🛡️ BTC急落ガード</span>' if r.get("btc_guarded") else ""

    deriv = r.get("deriv") or {}
    fr_badge = ""
    if deriv.get("valid"):
        fr_v = deriv["funding_rate_pct"]
        if fr_v <= -0.015:
            fr_badge = f'<span class="pill-badge" style="background:rgba(16,185,129,0.22);border-color:#10b981;color:#6ee7b7;font-weight:800;">🔥FR {fr_v:+.3f}%</span>'
        elif fr_v >= 0.05:
            fr_badge = f'<span class="pill-badge" style="background:rgba(239,68,68,0.22);border-color:#ef4444;color:#fca5a5;font-weight:800;">⚠️FR過熱 {fr_v:+.3f}%</span>'

    oi_quad = r.get("oi_quad") or {}
    oi_lbl_parts = oi_quad.get("label", "").split(" ")
    oi_badge = f'<span class="pill-badge" style="color:#c084fc;">{html.escape(oi_lbl_parts[0] + " " + oi_lbl_parts[1])}</span>' if (oi_quad.get("code") not in (None, "NEUTRAL") and len(oi_lbl_parts) >= 2) else ""

    disp_exp = r["fusion_expect_pct"]
    exp_w = int(np.clip(round(disp_exp), 5, 100))
    wf = r["forward_test"]
    tot_p_jpy = wf["total_profit_jpy"]
    tot_p_col = "#10b981" if tot_p_jpy >= 0 else "#ef4444"
    exp_r_val = float(wf.get("expectancy_r", 0.0))
    exp_r_col = "#10b981" if exp_r_val > 0 else ("#ef4444" if exp_r_val < 0 else "#fde047")
    samp_badge_card = ' <span style="color:#f59e0b;">(サンプル不足)</span>' if not wf.get("sample_sufficient", True) else ""

    cv, tp_v, sl_v = float(r["raw_close"]), float(r["raw_tp"]), float(r["raw_sl"])
    half_v = round_crypto_px(cv + (cv - sl_v))
    rng_lo, rng_hi = min(sl_v, cv), max(tp_v, cv)
    span_rr = max(rng_hi - rng_lo, 1e-12)
    pos_sl = int(np.clip(round(((sl_v - rng_lo) / span_rr) * 100.0), 4, 96))
    pos_cv = int(np.clip(round(((cv - rng_lo) / span_rr) * 100.0), 4, 96))
    pos_1r = int(np.clip(round(((half_v - rng_lo) / span_rr) * 100.0), 4, 96))
    pos_tp = int(np.clip(round(((tp_v - rng_lo) / span_rr) * 100.0), 4, 96))

    svg_block = build_crypto_intraday_svg(fetch_crypto_5m_cached(sym, 120), r) if is_focused else ""
    card_cls = "rank-card card-btc-guard" if r.get("btc_guarded") else ("rank-card card-dd-fused" if r["has_dd"] else "rank-card")

    ob = r.get("orderbook") or {}
    ob_drawer = (
        f'<b>■ 実板オーダーブック:</b> 板不均衡=<b>{ob.get("imbalance_pct", 0):+.1f}%</b> / 最強買壁=<b>{fmt_usdt(ob.get("bid_wall_px", 0))}</b> / 最強売壁=<b>{fmt_usdt(ob.get("ask_wall_px", 0))}</b><br>'
        if ob.get("valid") else ""
    )

    st.markdown(
        f'<div class="{card_cls}">'
        f'<div class="card-top-meta"><div>{rk_h}{side_badge}{ex_badge}{guard_badge}{dd_badge}{fr_badge}{oi_badge}</div>'
        f'<span style="font-size:10px;color:#94a3b8;font-family:\'JetBrains Mono\',monospace;">{html.escape(r["genre"])}</span></div>'
        f'<div class="card-hero-row"><div style="min-width:0;flex:1;">'
        f'<div style="font-size:15.5px;font-weight:800;color:#f8fafc;">{html.escape(r["name"])} <span style="font-size:11.5px;color:#38bdf8;font-family:\'JetBrains Mono\',monospace;">[{sym}/USDT]</span></div>'
        f'<div style="font-size:10.5px;color:#94a3b8;margin-top:1px;">{html.escape(r["theme"])}</div>'
        f'<div style="font-size:11.2px;color:#e2e8f0;margin-top:3px;font-family:\'JetBrains Mono\',monospace;">現在値: <b>{r["price_usdt"]}</b> <span style="color:#fde047;">({r["price_jpy"]})</span> (<span style="color:{dc};font-weight:800;">{ds}{r["diff"]}%</span>)</div>'
        f'</div><div class="card-kpi-right">'
        f'<div style="font-size:8.8px;color:#fde047;font-weight:800;">{"FUSION EXPECT" if r["has_dd"] else "LAB EXPECT"}</div>'
        f'<div class="expect-badge">{disp_exp}%</div>'
        f'<div style="font-size:9.5px;color:#94a3b8;">テク強度 <span class="prob-badge">{r["tech_win"]}pt</span></div>'
        f'</div></div>'
        f'<div class="card-expect-bar-bg"><div class="card-expect-bar-fill" style="width:{exp_w}%;background:linear-gradient(90deg,#0284c7,#10b981,#fde047);"></div></div>'
        f'<div class="card-mtf-strip">'
        f'<span>週足:<b style="color:#c084fc;">{r["weekly_score"]}pt</b></span>'
        f'<span>日足:<b style="color:#38bdf8;">{r["daily_score"]}pt</b></span>'
        f'<span>RVOL:<b style="color:#fde047;">{r["rvol"]}x</b></span>'
        f'<span>対BTC30m:<b style="color:{"#34d399" if r["rs_30m"] >= 0 else "#fb7185"};">{r["rs_30m"]:+.2f}%</b></span>'
        f'<span>RSI:<b>{r["rsi"]}%</b></span>'
        f'</div>'
        f'{svg_block}'
        f'<div class="card-action-grid">'
        f'<div class="card-action-cell"><div class="card-action-lbl">① 1回目押し目(VWAP)</div><div class="card-action-val" style="color:#38bdf8;">{fmt_usdt(r.get("dca1_px", r["raw_vwap"]))}</div></div>'
        f'<div class="card-action-cell"><div class="card-action-lbl">② 最終利確 TP</div><div class="card-action-val" style="color:#10b981;">{r["tp_usdt"]} ({r["tp_pct"]:+.1f}%)</div></div>'
        f'<div class="card-action-cell"><div class="card-action-lbl">③ 厳格逆指値 SL</div><div class="card-action-val" style="color:#ef4444;">{r["sl_usdt"]} ({r["sl_pct"]:+.1f}%)</div></div>'
        f'<div class="card-action-cell"><div class="card-action-lbl">④ 推奨数量 (円予算)</div><div class="card-action-val" style="color:#f8fafc;">{fmt_qty(r["qty"])} {sym}</div></div>'
        f'</div>'
        f'<div class="card-rr-track-wrap">'
        f'<div style="display:flex;justify-content:space-between;align-items:center;color:#94a3b8;">'
        f'<span style="color:#fca5a5;">SL {r["sl_usdt"]}</span>'
        f'<span style="color:#38bdf8;">現在 {r["price_usdt"]}</span>'
        f'<span style="color:#fde047;">+1R {fmt_usdt(half_v)}</span>'
        f'<span style="color:#6ee7b7;">TP {r["tp_usdt"]}</span></div>'
        f'<div class="card-rr-bar">'
        f'<span class="card-rr-pin" style="left:{pos_sl}%;background:#ef4444;"></span>'
        f'<span class="card-rr-pin" style="left:{pos_cv}%;background:#38bdf8;width:4px;"></span>'
        f'<span class="card-rr-pin" style="left:{pos_1r}%;background:#fde047;"></span>'
        f'<span class="card-rr-pin" style="left:{pos_tp}%;background:#10b981;"></span>'
        f'</div></div>'
        f'<div class="card-perf-strip">'
        f'<span>📊 WF検証: 期待値 <b style="color:{exp_r_col};">{exp_r_val:+.2f}R</b>{samp_badge_card} (勝率 {wf["actual_win_rate"]}% / {wf["win_count"]}勝{wf["lose_count"]}敗)</span>'
        f'<span>PF <b style="color:#38bdf8;">{wf["profit_factor"]}</b> ｜ RR <b style="color:#c084fc;">{wf.get("payoff_ratio", 0)}</b> ｜ 累計 <b style="color:{tot_p_col};">{tot_p_jpy:+,.0f}円</b></span>'
        f'</div>'
        f'<details class="quant-detail-drawer"><summary>📂 3階層MTF・先物4象限・実板壁・円換算OCO全指標を展開</summary>'
        f'<div style="font-size:11px;color:#cbd5e1;margin-top:6px;line-height:1.62;">'
        f'<b>■ 週足大局:</b> POC={r["poc_1wk_str"]} / 年率成長={r["cagr_wk"]:+.1f}% ｜ <b>■ 日足中期:</b> {html.escape(r["ma_align"])} / {html.escape(r["vp_struct"])}<br>'
        f'<b>■ 先物需給4象限:</b> {html.escape(oi_quad.get("label", "-"))} ｜ FR年率=<b>{r.get("fr_apr", 0.0):+.1f}%</b> ｜ ベーシス=<b>{r.get("basis_pct", 0.0):+.3f}%</b><br>'
        f'{ob_drawer}'
        f'<b>■ 2段階DCA＆円換算ターゲット:</b> 1回目 {fmt_usdt(r.get("dca1_px", r["raw_vwap"]))} / 2回目 {fmt_usdt(r.get("dca2_px", r["raw_sl"]))} → TP {r["tp_jpy"]} / SL {r["sl_jpy"]}（投資額目安 ¥{r["pos_jpy"]:,.0f}）<br>'
        f'<b>■ 需給ミクロ指標:</b> CLV資金フローZ=<b>{r["ofi_z"]}</b> / 効率性ER=<b>{r["eff_pct"]}%</b> / 上ヒゲ圧力=<b>{r["upper_wick"]}%</b> / 想定コスト=<b>{r.get("cost_rate_pct", 0.15)}%</b>'
        f'</div></details></div>',
        unsafe_allow_html=True
    )

    st.markdown('<div class="card-action-dock-marker"></div>', unsafe_allow_html=True)
    b1, b2, b3, b4 = st.columns(4)
    with b1:
        if not is_focused:
            if st.button("📊 ガイド・合議", key=f"btn_foc_{kp}_{sym}", use_container_width=True, type="primary"):
                st.session_state["focused_crypto_item"] = r
                st.session_state["scroll_top_trig"] = int(time.time() * 1000)
                st.rerun()
        else:
            if st.button("⬅️ 一覧へ戻る", key=f"btn_unfoc_{kp}_{sym}", use_container_width=True, type="primary"):
                st.session_state["focused_crypto_item"] = None
                st.session_state["scroll_top_trig"] = int(time.time() * 1000)
                st.rerun()
    with b2:
        if st.button("🔥 DEEP DIVE", key=f"btn_dd_{kp}_{sym}", use_container_width=True):
            sync_lab_to_shared(sym, r, persist=True)
            st.session_state["dd_target_symbol"] = sym
            st.session_state["dd_target_style"] = r["style_name"]
            st.session_state["navigation_page"] = "DEEP_DIVE"
            st.session_state["scroll_top_trig"] = int(time.time() * 1000)
            st.rerun()
    with b3:
        wl = st.session_state["watchlist"]
        w_lbl = "✅ 監視中" if sym in wl else "⭐ 監視"
        if st.button(w_lbl, key=f"btn_wl_{kp}_{sym}", use_container_width=True):
            if sym in wl:
                del wl[sym]
            else:
                wl[sym] = r
            save_watchlist(cu_active, wl)
            st.rerun()
    with b4:
        if st.button("📓 日誌", key=f"btn_jrn_{kp}_{sym}", use_container_width=True):
            jl = load_trade_journal(cu_active)
            jl.insert(0, {
                "id": hashlib.md5(f"{sym}_{time.time_ns()}".encode()).hexdigest()[:10],
                "created_at": now_jst().strftime("%Y-%m-%d %H:%M"),
                "symbol": sym,
                "name": r["name"],
                "style": r["style_name"],
                "entry_usdt": r["raw_close"],
                "tp_usdt": r["raw_tp"],
                "sl_usdt": r["raw_sl"],
                "qty": r["qty"],
                "usdjpy": usdjpy,
                "status": "OPEN",
                "exit_usdt": None,
                "pnl_jpy": 0.0,
                "pnl_pct": 0.0,
                "ai_feedback": ""
            })
            save_trade_journal(cu_active, jl)
            st.toast(f"✅ {sym}/USDT をトレード日誌に記録しました")

    if is_focused:
        _render_ticket_copy_bar(r)
        st.markdown(
            f'<div class="consensus-banner"><div style="font-weight:800;color:#fde047;font-size:13px;margin-bottom:6px;">'
            f'🏛️ 最終結論 ＆ プロ推奨 現物買い(SPOT LONG)アクションプラン（{r["style_name"]}専科）</div>'
            f'{build_crypto_verdict_html(r, usdjpy)}</div>',
            unsafe_allow_html=True
        )
        ck = f"council_{sym}_{r['style_name']}"
        header_row = {"round": f"🔥 クオンツ監査合議 【{sym}/USDT】{r['name']} ｜ {r['style_name']}"}

        if ck not in st.session_state["council_threads"]:
            cached_ai = _get_cached_ai_council(sym, r["style_name"])
            if cached_ai:
                c_turns, c_eng = cached_ai
                st.session_state["council_threads"][ck] = [header_row] + c_turns
                st.session_state["council_meta"][ck] = f"{c_eng} [DBキャッシュ済]"
            elif api_saver_mode:
                rb_turns = _build_rule_based_council_turns(r, uq="", btc_regime=btc_regime)
                st.session_state["council_threads"][ck] = [header_row] + rb_turns
                st.session_state["council_meta"][ck] = "🔋 節約モード：統計ルールベース推論表示中（API消費ゼロ）"
            else:
                with st.spinner("🔵 5名のクオンツ監査官がリアルタイム合議を生成中..."):
                    turns, eng_st = generate_crypto_council(r, "", hist=[], btc_regime=btc_regime)
                    st.session_state["council_threads"][ck] = [header_row] + turns
                    st.session_state["council_meta"][ck] = eng_st
                    sync_lab_to_shared(sym, r, council_turns=turns, persist=True)

        turns_now = st.session_state["council_threads"][ck]
        eng_st_now = st.session_state["council_meta"].get(ck, "")
        is_ai_active = ("Gemini AI生成" in eng_st_now)
        pill_style = "" if is_ai_active else ' style="background:rgba(245,158,11,0.14);border-color:rgba(245,158,11,0.45);color:#fde047;"'

        if not is_ai_active:
            if st.button("🧠 Gemini AIで精密合議を生成する", key=f"btn_gen_ai_council_{sym}", use_container_width=True, type="primary"):
                with st.spinner("🔵 Gemini AI 5名の監査官が精密合議を生成中..."):
                    ai_turns, ai_eng = generate_crypto_council(r, "", hist=[], btc_regime=btc_regime, force_refresh=True)
                    st.session_state["council_threads"][ck] = [header_row] + ai_turns
                    st.session_state["council_meta"][ck] = ai_eng
                    sync_lab_to_shared(sym, r, council_turns=ai_turns, persist=True)
                    st.rerun()

        st.markdown(
            f'<div class="ai-council-box"><div class="ai-engine-status-pill"{pill_style}>{html.escape(eng_st_now)}</div>'
            f'<div class="council-scroll-window">{"".join(_fmt_turn(t) for t in turns_now)}</div></div>',
            unsafe_allow_html=True
        )

        with st.form(f"form_cq_{sym}", clear_on_submit=True):
            qc1, qc2 = st.columns([3.2, 1])
            uq_in = qc1.text_input("質問・発言", placeholder=f"『{sym}』への質問・押し目相談・BTC連動リスク確認", label_visibility="collapsed")
            if qc2.form_submit_button("💬 質問投下", use_container_width=True) and uq_in.strip():
                ut = uq_in.strip()
                cur_t = list(st.session_state["council_threads"][ck])
                st.session_state["council_threads"][ck].append({"is_user": True, "text": ut})
                with st.spinner("🔵 5名の監査官が追加合議を生成中..."):
                    new_turns, new_eng = generate_crypto_council(r, uq=ut, hist=cur_t, btc_regime=btc_regime)
                st.session_state["council_threads"][ck].extend(new_turns)
                st.session_state["council_meta"][ck] = new_eng
                st.rerun()


# =========================================================================
# 5.5 新設「🆕 IEO・新規上場」タブ専用レンダー（100%実データ・4セクション構成）
# =========================================================================
def _navigate_to_crypto_focus(sym: str, style: str, usdjpy: float, total_cap_jpy: float, risk_pct: float, active_boosts: set, all_crypto_raw: list):
    q_sym = normalize_symbol(sym)
    found = next((x for x in all_crypto_raw if x["symbol"] == q_sym), None)
    if not found:
        with st.spinner(f"📡 {q_sym}/USDT の3階層MTF＆実板データを並列解析中..."):
            found = fetch_focused_crypto_detail(
                q_sym, style, usdjpy,
                float(total_cap_jpy), float(risk_pct),
                tuple(sorted(list(active_boosts)))
            )
    if found:
        st.session_state["focused_crypto_item"] = found
        st.session_state["scroll_top_trig"] = int(time.time() * 1000)
        st.rerun()
    else:
        st.warning(f"⚠️ `{q_sym}` はまだ現物ローソク足が十分に形成されていないか、取引所データ未公開です。")


def render_ieo_new_listings_tab(
    usdjpy: float,
    investment_style: str,
    total_capital_jpy: float,
    risk_tolerance_pct: float,
    ac_b: set,
    all_crypto_raw: list,
):
    with st.spinner("🆕 OKX / Bybit 公式新規上場・Pre-Market・IEO/Launchpool・国内IEO速報を並列取得中..."):
        with ThreadPoolExecutor(max_workers=3) as ex_ieo:
            f_listings = ex_ieo.submit(fetch_recent_crypto_listings, 90)
            f_ann = ex_ieo.submit(fetch_crypto_ipo_announcements)
            f_ieo_news = ex_ieo.submit(fetch_crypto_ieo_news_feed)
            listings_all = f_listings.result() or []
            ipo_anns = f_ann.result() or []
            ieo_news = f_ieo_news.result() or []

    pre_items = [x for x in listings_all if x.get("is_pre_listing")]
    live_items = [x for x in listings_all if not x.get("is_pre_listing")]

    # 上部サマリーチップバー ＆ 手動キャッシュ更新ボタン
    ieo_ribbon = (
        f'<div class="lab-ribbon-chip" style="border-color:rgba(245,158,11,0.5);"><span style="color:#94a3b8;">⏳ 上場前/Pre-Market</span><b style="color:#fde047;">{len(pre_items)}件</b></div>'
        f'<div class="lab-ribbon-chip" style="border-color:rgba(16,185,129,0.5);"><span style="color:#94a3b8;">🆕 直近新規上場(90日)</span><b style="color:#6ee7b7;">{len(live_items)}件</b></div>'
        f'<div class="lab-ribbon-chip" style="border-color:rgba(168,85,247,0.5);"><span style="color:#94a3b8;">🚀 公式アナウンス</span><b style="color:#e9d5ff;">{len(ipo_anns)}件</b></div>'
        f'<div class="lab-ribbon-chip" style="border-color:rgba(56,189,248,0.5);"><span style="color:#94a3b8;">🇯🇵 国内・海外IEOニュース</span><b style="color:#7dd3fc;">{len(ieo_news)}件</b></div>'
    )
    st.markdown(f'<div class="lab-thin-ribbon">{ieo_ribbon}</div>', unsafe_allow_html=True)

    if st.button("🔄 IEO・上場データを最新取得", key="btn_refresh_ieo_all", use_container_width=True):
        fetch_recent_crypto_listings.clear()
        fetch_crypto_ipo_announcements.clear()
        fetch_crypto_ieo_news_feed.clear()
        st.rerun()

    # ---------------------------------------------------------------------
    # セクション①：⏳ 上場前カウントダウン ＆ Pre-Market先行取引ボード
    # ---------------------------------------------------------------------
    st.markdown(
        '<div class="ieo-sec-header" style="border-left-color:#f59e0b;">'
        '<span style="font-size:12.5px;font-weight:900;color:#fde047;">⏳ ① 上場前カウントダウン ＆ Pre-Market先行取引ボード</span>'
        '<span style="font-size:10px;color:#94a3b8;font-family:\'JetBrains Mono\',monospace;">OKX Pre-Open / Bybit Pre-Market</span>'
        '</div>',
        unsafe_allow_html=True
    )
    if not pre_items:
        st.info("現在、OKX / Bybit公式API上でカウントダウン中の上場前銘柄はありません。")
    else:
        for p_idx, pit in enumerate(pre_items):
            psym = pit["symbol"]
            pm_px = float(pit.get("premarket_px") or 0.0)
            pm_chg = float(pit.get("chg_24h") or 0.0)
            pm_vol = float(pit.get("vol_usdt") or 0.0)
            chg_c = "#10b981" if pm_chg >= 0 else "#ef4444"
            px_disp = f"{fmt_usdt(pm_px)} ({fmt_jpy(pm_px, usdjpy)})" if pm_px > 0 else "現物板オープン待機"
            chg_disp = f"{pm_chg:+.2f}%" if pm_px > 0 else "-"
            vol_disp = f"${pm_vol / 1e6:,.2f}M" if pm_vol > 0 else "-"

            st.markdown(
                f'<div class="rank-card" style="border-left-color:#f59e0b;">'
                f'<div class="card-top-meta">'
                f'<div>'
                f'<span class="pill-badge" style="background:rgba(245,158,11,0.22);border-color:#f59e0b;color:#fde047;font-weight:900;">{html.escape(pit.get("age_badge", "⏳ 上場前"))}</span>'
                f'<span class="pill-badge" style="color:#7dd3fc;">{html.escape(pit.get("exchanges_label", "-"))}</span>'
                f'</div>'
                f'<span style="font-size:10px;color:#94a3b8;font-family:\'JetBrains Mono\',monospace;">上場予定: {html.escape(pit.get("list_jst", "-"))} JST</span>'
                f'</div>'
                f'<div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;">'
                f'<div style="font-size:15.5px;font-weight:900;color:#f8fafc;font-family:\'JetBrains Mono\',monospace;">{html.escape(psym)}/USDT</div>'
                f'<span style="font-size:10.5px;font-weight:800;color:{pit.get("phase_col", "#f59e0b")};">{html.escape(pit.get("phase_lbl", ""))}</span>'
                f'</div>'
                f'<div class="card-action-grid">'
                f'<div class="card-action-cell"><div class="card-action-lbl">Pre-Market先行価格</div><div class="card-action-val" style="color:#fde047;">{px_disp}</div></div>'
                f'<div class="card-action-cell"><div class="card-action-lbl">24h騰落率</div><div class="card-action-val" style="color:{chg_c};">{chg_disp}</div></div>'
                f'<div class="card-action-cell"><div class="card-action-lbl">24h出来高</div><div class="card-action-val" style="color:#38bdf8;">{vol_disp}</div></div>'
                f'<div class="card-action-cell"><div class="card-action-lbl">上場スケジュール</div><div class="card-action-val" style="color:#e2e8f0;">{html.escape(pit.get("list_jst", "-"))}</div></div>'
                f'</div></div>',
                unsafe_allow_html=True
            )

    # ---------------------------------------------------------------------
    # セクション②：📊 直近新規上場（〜90日）パフォーマンス ＆ 実板壁トラッカー
    # ---------------------------------------------------------------------
    st.markdown(
        '<div class="ieo-sec-header" style="border-left-color:#10b981;">'
        '<span style="font-size:12.5px;font-weight:900;color:#6ee7b7;">📊 ② 直近新規上場（〜90日）パフォーマンス ＆ 実板壁トラッカー</span>'
        '<span style="font-size:10px;color:#94a3b8;font-family:\'JetBrains Mono\',monospace;">初値比 / ATH下落率 / 実板壁</span>'
        '</div>',
        unsafe_allow_html=True
    )

    fc1, fc2 = st.columns([1.4, 1.4])
    period_opts = ["すべて(90日)", "直近7日", "直近30日"]
    sort_opts = ["上場が新しい順", "24h出来高順", "初値比リターン順"]
    sel_period = fc1.selectbox("上場経過期間", period_opts, index=0, key="ieo_live_period", label_visibility="collapsed")
    sel_sort = fc2.selectbox("並び替え", sort_opts, index=0, key="ieo_live_sort", label_visibility="collapsed")

    filtered_live = list(live_items)
    if sel_period == "直近7日":
        filtered_live = [x for x in filtered_live if int(x.get("days_since", 999)) <= 7]
    elif sel_period == "直近30日":
        filtered_live = [x for x in filtered_live if int(x.get("days_since", 999)) <= 30]

    if sel_sort == "24h出来高順":
        filtered_live.sort(key=lambda x: float(x.get("vol_usdt") or 0.0), reverse=True)
    elif sel_sort == "初値比リターン順":
        filtered_live.sort(
            key=lambda x: float(x["since_list_pct"]) if x.get("since_list_pct") is not None else -9999.0,
            reverse=True
        )
    else:
        filtered_live.sort(key=lambda x: int(x.get("list_ms") or 0), reverse=True)

    if not filtered_live:
        st.info("該当条件に一致する直近新規上場銘柄は現在ありません。")
    else:
        for l_idx, lit in enumerate(filtered_live):
            lsym = lit["symbol"]
            c_px = float(lit.get("curr_px") or 0.0)
            chg_24 = float(lit.get("chg_24h") or 0.0)
            vol_u = float(lit.get("vol_usdt") or 0.0)
            init_o = float(lit.get("init_open") or 0.0)
            ath_p = float(lit.get("ath_px") or 0.0)
            s_pct = lit.get("since_list_pct")
            ath_dd = lit.get("ath_dd_pct")

            dc_col = "#10b981" if chg_24 >= 0 else "#ef4444"
            s_col = "#10b981" if (s_pct is not None and s_pct >= 0) else "#ef4444"
            s_txt = f"{s_pct:+.1f}%" if s_pct is not None else "-"
            ath_txt = f"{ath_dd:+.1f}%" if ath_dd is not None else "-"
            init_disp = f"{fmt_usdt(init_o)} ({s_txt})" if init_o > 0 else "-"
            ath_disp = f"{fmt_usdt(ath_p)} ({ath_txt})" if ath_p > 0 else "-"

            ob = lit.get("orderbook") or {}
            drv = lit.get("deriv") or {}
            extra_strips = []
            if ob.get("valid"):
                imb = float(ob.get("imbalance_pct", 0.0))
                imb_c = "#10b981" if imb >= 0 else "#ef4444"
                extra_strips.append(
                    f'<span>板不均衡:<b style="color:{imb_c};">{imb:+.1f}%</b></span>'
                    f'<span>最強買壁:<b style="color:#38bdf8;">{fmt_usdt(ob.get("bid_wall_px", 0))}</b></span>'
                    f'<span>最強売壁:<b style="color:#f59e0b;">{fmt_usdt(ob.get("ask_wall_px", 0))}</b></span>'
                )
            if drv.get("valid"):
                fr_v = float(drv.get("funding_rate_pct", 0.0))
                oi_m = float(drv.get("oi_usd", 0.0)) / 1e6
                extra_strips.append(
                    f'<span>FR:<b style="color:{"#6ee7b7" if fr_v < 0 else "#fde047"};">{fr_v:+.4f}%</b></span>'
                    f'<span>OI:<b>${oi_m:,.1f}M</b></span>'
                )
            strip_html = f'<div class="card-mtf-strip">{"".join(extra_strips)}</div>' if extra_strips else ""

            st.markdown(
                f'<div class="rank-card" style="border-left-color:{lit.get("phase_col", "#10b981")};">'
                f'<div class="card-top-meta">'
                f'<div>'
                f'<span class="pill-badge" style="background:rgba(16,185,129,0.2);border-color:#34d399;color:#a7f3d0;font-weight:900;">{html.escape(lit.get("age_badge", "-"))}</span>'
                f'<span class="pill-badge" style="color:#7dd3fc;">{html.escape(lit.get("exchanges_label", "OKX Spot"))}</span>'
                f'<span class="pill-badge" style="color:{lit.get("phase_col", "#cbd5e1")};font-weight:800;">{html.escape(lit.get("phase_lbl", ""))}</span>'
                f'</div>'
                f'<span style="font-size:9.8px;color:#94a3b8;font-family:\'JetBrains Mono\',monospace;">上場: {html.escape(lit.get("list_jst", "-"))} JST</span>'
                f'</div>'
                f'<div style="display:flex;justify-content:space-between;align-items:baseline;gap:6px;flex-wrap:wrap;">'
                f'<div style="font-size:15.5px;font-weight:900;color:#f8fafc;font-family:\'JetBrains Mono\',monospace;">{html.escape(lsym)}/USDT '
                f'<span style="font-size:11.5px;color:#fde047;font-weight:700;">{fmt_usdt(c_px)} ({fmt_jpy(c_px, usdjpy)})</span></div>'
                f'<div style="font-size:11.5px;font-weight:900;color:{dc_col};font-family:\'JetBrains Mono\',monospace;">24h: {chg_24:+.2f}%</div>'
                f'</div>'
                f'<div class="card-action-grid">'
                f'<div class="card-action-cell"><div class="card-action-lbl">現在値 (USDT/円)</div><div class="card-action-val" style="color:#f8fafc;">{fmt_usdt(c_px)}</div></div>'
                f'<div class="card-action-cell"><div class="card-action-lbl">上場初値 ＆ 初値比</div><div class="card-action-val" style="color:{s_col};">{init_disp}</div></div>'
                f'<div class="card-action-cell"><div class="card-action-lbl">上場来ATH ＆ 下落率</div><div class="card-action-val" style="color:#38bdf8;">{ath_disp}</div></div>'
                f'<div class="card-action-cell"><div class="card-action-lbl">24h出来高</div><div class="card-action-val" style="color:#fde047;">${vol_u / 1e6:,.2f}M</div></div>'
                f'</div>'
                f'{strip_html}'
                f'</div>',
                unsafe_allow_html=True
            )

            st.markdown('<div class="ieo-action-dock-marker"></div>', unsafe_allow_html=True)
            ic1, ic2, ic3 = st.columns(3)
            with ic1:
                if st.button("📊 詳細診断", key=f"ieo_foc_{l_idx}_{lsym}", use_container_width=True, type="primary"):
                    _navigate_to_crypto_focus(
                        lsym, investment_style, usdjpy,
                        total_capital_jpy, risk_tolerance_pct, ac_b, all_crypto_raw
                    )
            with ic2:
                if st.button("🔥 DEEP DIVE", key=f"ieo_dd_{l_idx}_{lsym}", use_container_width=True):
                    st.session_state["dd_target_symbol"] = lsym
                    st.session_state["dd_target_style"] = get_style_spec(investment_style)["pfx"]
                    st.session_state["navigation_page"] = "DEEP_DIVE"
                    st.session_state["scroll_top_trig"] = int(time.time() * 1000)
                    st.rerun()
            with ic3:
                wl = st.session_state["watchlist"]
                w_lbl = "✅ 監視中" if lsym in wl else "⭐ 監視シート登録"
                if st.button(w_lbl, key=f"ieo_wl_{l_idx}_{lsym}", use_container_width=True):
                    if lsym in wl:
                        del wl[lsym]
                        save_watchlist(cu_active, wl)
                        st.rerun()
                    else:
                        with st.spinner(f"📡 {lsym}/USDT を解析して監視シートへ登録中..."):
                            analyzed = fetch_focused_crypto_detail(
                                lsym, investment_style, usdjpy,
                                float(total_capital_jpy), float(risk_tolerance_pct),
                                tuple(sorted(list(ac_b)))
                            )
                        if analyzed:
                            wl[lsym] = analyzed
                            save_watchlist(cu_active, wl)
                            st.toast(f"✅ {lsym}/USDT を監視シートへ登録しました")
                            st.rerun()
                        else:
                            st.warning(f"⚠️ `{lsym}` はローソク足データ不足のため監視シートへ登録できませんでした。")

    # ---------------------------------------------------------------------
    # セクション③：🚀 取引所公式 IEO・Launchpool・新規上場アナウンス速報
    # ---------------------------------------------------------------------
    st.markdown(
        '<div class="ieo-sec-header" style="border-left-color:#38bdf8;">'
        '<span style="font-size:12.5px;font-weight:900;color:#7dd3fc;">🚀 ③ 取引所公式 IEO・Launchpool・新規上場アナウンス速報</span>'
        '<span style="font-size:10px;color:#94a3b8;font-family:\'JetBrains Mono\',monospace;">Bybit Official Announcements API</span>'
        '</div>',
        unsafe_allow_html=True
    )

    ann_cats = ["すべて", "🚀 Launchpool / IEO", "⏳ Pre-Market上場前", "🆕 現物新規上場", "⚡ 先物新規上場"]
    if hasattr(st, "pills"):
        sel_ann_cat = st.pills("公式アナウンスカテゴリ", ann_cats, default="すべて", selection_mode="single", key="ieo_ann_cat_pills", label_visibility="collapsed") or "すべて"
    else:
        sel_ann_cat = st.radio("公式アナウンスカテゴリ", ann_cats, index=0, horizontal=True, key="ieo_ann_cat_radio", label_visibility="collapsed")

    filtered_anns = ipo_anns if sel_ann_cat == "すべて" else [a for a in ipo_anns if a.get("category") == sel_ann_cat]
    if not filtered_anns:
        st.info("該当カテゴリの取引所公式アナウンスは現在ありません。")
    else:
        for a_idx, ait in enumerate(filtered_anns):
            acol = ait.get("color", "#38bdf8")
            aticker = str(ait.get("ticker") or "").strip()
            tags_html = "".join(f'<span class="pill-badge" style="color:#94a3b8;">#{html.escape(t)}</span>' for t in (ait.get("tags") or []))
            t_badge = f'<span class="pill-badge" style="background:rgba(56,189,248,0.2);border-color:#38bdf8;color:#7dd3fc;font-weight:900;">${html.escape(aticker)}</span>' if aticker else ""
            desc_s = html.escape(ait.get("desc", ""))
            desc_html = f'<div style="font-size:11px;color:#cbd5e1;margin-top:4px;line-height:1.5;">{desc_s}</div>' if desc_s else ""

            st.markdown(
                f'<div class="rank-card" style="border-left-color:{acol};">'
                f'<div class="card-top-meta">'
                f'<div>'
                f'<span class="pill-badge" style="border-color:{acol};color:{acol};font-weight:900;">{html.escape(ait.get("category", ""))}</span>'
                f'{t_badge}{tags_html}'
                f'</div>'
                f'<span style="font-size:9.8px;color:#94a3b8;font-family:\'JetBrains Mono\',monospace;">{html.escape(ait.get("source", ""))} ｜ {html.escape(ait.get("pub_jst", "-"))} ({html.escape(ait.get("age_label", "-"))})</span>'
                f'</div>'
                f'<div style="font-size:13.5px;font-weight:800;margin-top:3px;line-height:1.45;">'
                f'<a href="{html.escape(ait.get("url", "#"))}" target="_blank" style="color:#f8fafc;text-decoration:none;">{html.escape(ait.get("title", ""))} ↗</a>'
                f'</div>'
                f'{desc_html}'
                f'</div>',
                unsafe_allow_html=True
            )

            if aticker:
                st.markdown('<div class="ieo-ann-dock-marker"></div>', unsafe_allow_html=True)
                ac1, ac2 = st.columns(2)
                with ac1:
                    if st.button(f"📊 {aticker} ティッカー診断", key=f"ann_foc_{a_idx}_{aticker}", use_container_width=True):
                        _navigate_to_crypto_focus(
                            aticker, investment_style, usdjpy,
                            total_capital_jpy, risk_tolerance_pct, ac_b, all_crypto_raw
                        )
                with ac2:
                    if st.button(f"🔥 {aticker} DEEP DIVE", key=f"ann_dd_{a_idx}_{aticker}", use_container_width=True):
                        st.session_state["dd_target_symbol"] = aticker
                        st.session_state["dd_target_style"] = get_style_spec(investment_style)["pfx"]
                        st.session_state["navigation_page"] = "DEEP_DIVE"
                        st.session_state["scroll_top_trig"] = int(time.time() * 1000)
                        st.rerun()

    # ---------------------------------------------------------------------
    # セクション④：🇯🇵 国内取引所IEO ＆ グローバルIEO最新ニュース速報
    # ---------------------------------------------------------------------
    st.markdown(
        '<div class="ieo-sec-header" style="border-left-color:#a855f7;">'
        '<span style="font-size:12.5px;font-weight:900;color:#e9d5ff;">🇯🇵 ④ 国内取引所IEO ＆ グローバルIEO最新ニュース速報</span>'
        '<span style="font-size:10px;color:#94a3b8;font-family:\'JetBrains Mono\',monospace;">Coincheck / bitFlyer / GMO / Binance / OKX</span>'
        '</div>',
        unsafe_allow_html=True
    )

    news_filters = ["すべて", "🇯🇵 国内IEO", "🌐 海外IEO"]
    if hasattr(st, "pills"):
        sel_nf = st.pills("IEOニュースフィルタ", news_filters, default="すべて", selection_mode="single", key="ieo_news_filter_pills", label_visibility="collapsed") or "すべて"
    else:
        sel_nf = st.radio("IEOニュースフィルタ", news_filters, index=0, horizontal=True, key="ieo_news_filter_radio", label_visibility="collapsed")

    filtered_news = list(ieo_news)
    if sel_nf == "🇯🇵 国内IEO":
        filtered_news = [n for n in filtered_news if n.get("lang") == "JP"]
    elif sel_nf == "🌐 海外IEO":
        filtered_news = [n for n in filtered_news if n.get("lang") == "EN"]

    if not filtered_news:
        st.info("該当フィルタのIEO・新規上場ニュースは現在ありません。")
    else:
        for n_idx, nit in enumerate(filtered_news):
            ncol = nit.get("color", "#38bdf8")
            nticker = str(nit.get("ticker") or "").strip()
            new_b = '<span class="pill-badge" style="background:rgba(239,68,68,0.24);border-color:#ef4444;color:#fecaca;font-weight:900;">NEW 24h</span>' if nit.get("is_recent") else ""
            tk_b = f'<span class="pill-badge" style="color:#fde047;font-weight:800;">${html.escape(nticker)}</span>' if nticker else ""

            st.markdown(
                f'<div class="rank-card" style="border-left-color:{ncol};">'
                f'<div class="card-top-meta">'
                f'<div>'
                f'<span class="pill-badge" style="border-color:{ncol};color:{ncol};font-weight:900;">{html.escape(nit.get("category", ""))}</span>'
                f'{new_b}{tk_b}'
                f'</div>'
                f'<span style="font-size:9.8px;color:#94a3b8;font-family:\'JetBrains Mono\',monospace;">{html.escape(nit.get("source", ""))} ｜ {html.escape(nit.get("age_label", "-"))}</span>'
                f'</div>'
                f'<div style="font-size:13.5px;font-weight:800;margin-top:3px;line-height:1.45;">'
                f'<a href="{html.escape(nit.get("link", "#"))}" target="_blank" style="color:#f8fafc;text-decoration:none;">{html.escape(nit.get("title", ""))} ↗</a>'
                f'</div>'
                f'</div>',
                unsafe_allow_html=True
            )

            if nticker:
                st.markdown('<div class="ieo-ann-dock-marker"></div>', unsafe_allow_html=True)
                nc1, nc2 = st.columns(2)
                with nc1:
                    if st.button(f"📊 {nticker} ティッカー診断", key=f"nws_foc_{n_idx}_{nticker}", use_container_width=True):
                        _navigate_to_crypto_focus(
                            nticker, investment_style, usdjpy,
                            total_capital_jpy, risk_tolerance_pct, ac_b, all_crypto_raw
                        )
                with nc2:
                    if st.button(f"🔥 {nticker} DEEP DIVE", key=f"nws_dd_{n_idx}_{nticker}", use_container_width=True):
                        st.session_state["dd_target_symbol"] = nticker
                        st.session_state["dd_target_style"] = get_style_spec(investment_style)["pfx"]
                        st.session_state["navigation_page"] = "DEEP_DIVE"
                        st.session_state["scroll_top_trig"] = int(time.time() * 1000)
                        st.rerun()


# =========================================================================
# 6. 公式説明書ページ（クリプト用語＆アルゴリズム辞典 v4.5）
# =========================================================================
def render_crypto_manual_page():
    st.markdown('<div class="glass-header" style="border-left:4px solid #38bdf8;"><div style="font-size:18px;font-weight:800;color:#f8fafc;">📖 YAMASHISHI CRYPTO LAB v4.5 公式説明書・用語辞典</div><div style="font-size:11.5px;color:#94a3b8;margin-top:4px;">急騰急落リロック予測・BTCサーキットブレーカー・先物OI4象限・実板壁・非定常モンテカルロの実戦活用法を解説します。</div></div>', unsafe_allow_html=True)
    if st.button("⬅️ メイン画面に戻る", key="cman_back_top", use_container_width=True, type="primary"):
        st.session_state["navigation_page"] = "TOP"
        st.session_state["scroll_top_trig"] = int(time.time() * 1000)
        st.rerun()

    q_kw = st.text_input("🔍 用語検索 (例: 急騰, リロック, BTC, OI, 4象限, 板壁, Grade, VWAP, 清算)", placeholder="キーワードで絞り込み...").strip().lower()
    sections = [
        ("⚡ 急騰・急落リアルタイムリロック（Shock & Breakout Detector）", "直近15分の騰落率（Zスコア±2.2超または±1.8%超）や出来高急増（2.8倍超）を検知すると、従来の平時平均回帰モードを自動解除します。最新1分足価格を起点に指数減衰モメンタム曲線と直近清算マグネット帯への吸い寄せ（Magnet Pull）へ即座に切り替え、予測帯の幅も瞬間ボラに応じて拡張します。"),
        ("🛡️ BTCレジーム・サーキットブレーカー（RISK-ON / CAUTION / CRASH GUARD）", "暗号資産ではBTCが1時間で-1.8%超急落またはVWAPを大きく割り込むと、アルトコインの個別テクニカルが無効化され連鎖暴落します。CRASH GUARD発動時は全アルトのグレードを強制的にGrade-C（買い待機）へ引き下げ、推奨ロットを自動半減して資産を守ります。"),
        ("📊 先物需給4象限（価格変化 × 未決済建玉OI変化 × FR年率）", "価格とOI（未決済建玉）の組み合わせから資金の質を判定します。『価格↑×OI↑』は新規ロング流入の本物トレンド、『価格↑×OI↓』はショートカバー主体のため飛びつき警戒、『価格↓×OI↑』は新規ショート蓄積で底打ち反発時の特大スクイーズ燃料になります。"),
        ("🧱 実板オーダーブック解析（Orderbook Imbalance & 最強買壁/売壁）", "取引所の現物板（±1.5%圏内）から買い注文総額と売り注文総額の不均衡率を計算し、最も厚い買い壁（Support Wall）と売り壁（Resistance Wall）を特定します。売り壁の直下にTPを自動調整し、買い壁・清算狩り帯の外側にSLを逃がしてストップ狩りを回避します。"),
        ("🟢 Grade-A / B / C 執行品質グレード", "5つの定量条件（UTC当日VWAP＆日足MA25上・効率性ER・CLV資金フロー・出来高RVOL・上ヒゲ拒絶圧力）とBTCレジーム・WF検証結果から総合判定します。Grade-A（5/5）が最も押し目買いが機能しやすい状態です。"),
        ("🧲 清算マグネット帯（Liquidation Magnet Zone）", "直近24時間のスイング高値・安値から、先物レバレッジ50倍勢（約2%幅）の強制ロスカット注文が溜まっている価格帯を自動計算します。下側の清算帯は下ヒゲ狩り後の絶好の現物2回目DCA指値候補になります。"),
        ("🛒 現物2段階DCA押し目買い ＆ +1.0R半分利確", "高値掴みを防ぐため、1回目（VWAP付近50%）＋2回目（清算狩り帯/買壁付近50%）の分割指値買いと、+1.0R到達時の50%利確＋建値ロックを推奨しています。国内取引所を使う場合はスプレッドの広い「販売所」ではなく必ず「板取引（取引所）」を利用してください。"),
    ]
    for title_s, desc_s in sections:
        if not q_kw or q_kw in title_s.lower() or q_kw in desc_s.lower():
            st.markdown(f'<div class="manual-card"><div style="font-size:13.5px;font-weight:800;color:#38bdf8;margin-bottom:4px;">{html.escape(title_s)}</div><div style="font-size:12px;color:#e2e8f0;line-height:1.68;">{html.escape(desc_s)}</div></div>', unsafe_allow_html=True)


# =========================================================================
# 7. セッション初期化 ＆ 強制トップスクロール ＆ フローティングMENU・スリム固定ナビ
# =========================================================================
user_prefs = load_user_prefs(cu_active)
for k, v in {
    "navigation_page": "TOP",
    "watchlist": load_watchlist(cu_active),
    "focused_crypto_item": None,
    "active_category": "🏆 総合TOP5",
    "scroll_top_trig": 0,
    "force_close_sidebar_trig": 0,
    "dd_target_symbol": "BTC",
    "dd_target_style": "デイトレード",
    "council_threads": {},
    "council_meta": {},
}.items():
    if k not in st.session_state:
        st.session_state[k] = v

inject_force_scroll_top_js(st.session_state.get("scroll_top_trig", 0))

if st.session_state.get("navigation_page") != "DEEP_DIVE":
    with st.container():
        st.markdown('<div class="top-nav-marker"></div>', unsafe_allow_html=True)
        if st.button("トップに戻る", key="top_nav_crypto", use_container_width=True):
            st.session_state["navigation_page"] = "TOP"
            st.session_state["focused_crypto_item"] = None
            st.session_state["active_category"] = "🏆 総合TOP5"
            st.session_state["scroll_top_trig"] = int(time.time() * 1000)
            st.session_state["force_close_sidebar_trig"] = int(time.time() * 1000)
            st.rerun()

is_overlay = st.session_state.get("navigation_page") in ("ADMIN", "MANUAL", "DEEP_DIVE")
fc_trig = int(st.session_state.get("force_close_sidebar_trig", 0))
fc_js = "window.parent.sessionStorage.setItem('yamashishi_crypto_sb','closed');closeCustomSidebar();" if is_overlay else (f"if(window.parent._lastCryptoFc!=={fc_trig}){{window.parent._lastCryptoFc={fc_trig};window.parent.sessionStorage.setItem('yamashishi_crypto_sb','closed');closeCustomSidebar();}}" if fc_trig > 0 else "")

components.html(f"""<script>(function(){{const doc=window.parent.document;if(doc.hidden)return;function closeCustomSidebar(){{try{{const sb=doc.querySelector('section[data-testid="stSidebar"]'),o=doc.getElementById('yamashishi-sidebar-backdrop');if(sb){{sb.setAttribute('aria-expanded','false');sb.style.setProperty('transform','translateX(-120%)','important');sb.style.setProperty('pointer-events','none','important');}}if(o){{o.style.setProperty('display','none','important');}}window.parent.sessionStorage.setItem('yamashishi_crypto_sb','closed');}}catch(e){{}}}}function openCustomSidebar(){{try{{const sb=doc.querySelector('section[data-testid="stSidebar"]'),o=doc.getElementById('yamashishi-sidebar-backdrop');if(sb){{sb.setAttribute('aria-expanded','true');sb.style.setProperty('transform','translateX(0)','important');sb.style.setProperty('pointer-events','auto','important');}}if(o){{o.style.setProperty('display','block','important');}}window.parent.sessionStorage.setItem('yamashishi_crypto_sb','open');}}catch(e){{}}}}window.parent._yamashishiCloseSidebar=closeCustomSidebar;window.parent._yamashishiOpenSidebar=openCustomSidebar;function setup(){{try{{if(!doc.getElementById('yamashishi-crypto-sb-style')){{const s=doc.createElement('style');s.id='yamashishi-crypto-sb-style';s.textContent=`#yamashishi-floating-sidebar-btn{{position:fixed!important;top:8px!important;left:10px!important;z-index:2147483647!important;display:flex!important;align-items:center!important;justify-content:center!important;gap:4px!important;height:28px!important;padding:0 10px 0 8px!important;background:rgba(11,15,25,0.92)!important;border:1.5px solid rgba(56,189,248,0.55)!important;border-radius:8px!important;cursor:pointer!important;box-shadow:0 4px 14px rgba(0,0,0,0.65)!important;color:#7dd3fc!important;}}#yamashishi-floating-sidebar-btn span{{font-family:'JetBrains Mono',monospace!important;font-size:11px!important;font-weight:800!important;}}#yamashishi-sidebar-backdrop{{position:fixed!important;top:0!important;left:0!important;width:100vw!important;height:100vh!important;background:rgba(0,0,0,0.45)!important;backdrop-filter:blur(2px)!important;z-index:999990!important;display:none;}}`;doc.head.appendChild(s);}}let o=doc.getElementById('yamashishi-sidebar-backdrop');if(!o){{o=doc.createElement('div');o.id='yamashishi-sidebar-backdrop';doc.body.appendChild(o);}}o.onclick=function(){{closeCustomSidebar();}};let b=doc.getElementById('yamashishi-floating-sidebar-btn');if(!b){{b=doc.createElement('div');b.id='yamashishi-floating-sidebar-btn';b.innerHTML='<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.3"><line x1="3" y1="12" x2="21" y2="12"></line><line x1="3" y1="6" x2="21" y2="6"></line><line x1="3" y1="18" x2="21" y2="18"></line></svg><span>MENU</span>';doc.body.appendChild(b);}}b.onclick=function(e){{e.stopPropagation();const sb=doc.querySelector('section[data-testid="stSidebar"]');const isOpen=sb&&(sb.getAttribute('aria-expanded')==='true'||window.parent.sessionStorage.getItem('yamashishi_crypto_sb')==='open');if(isOpen)closeCustomSidebar();else openCustomSidebar();}};{fc_js}if(window.parent.sessionStorage.getItem('yamashishi_crypto_sb')==='open')openCustomSidebar();else closeCustomSidebar();const m=doc.querySelector('.top-nav-marker');if(m){{let bx=m.closest('[data-testid="stVerticalBlockBorderWrapper"]')||m.closest('[data-testid="stVerticalBlock"]');if(bx&&bx.querySelector('button'))bx.classList.add('fixed-top-nav-bar');}}}}catch(e){{}}}}setup();}})();</script>""", height=0)

with st.sidebar:
    adm_c_sb = ADMIN_EMAIL.strip().lower()
    is_admin_u = bool(adm_c_sb and cu_active == adm_c_sb)
    st.markdown(f'<div class="sidebar-section-card"><div class="sidebar-header-badge">{"👑 MASTER ADMIN" if is_admin_u else "⚛️ CRYPTO MEMBER ACTIVE"}</div><div style="font-size:12px;color:#f8fafc;font-weight:700;">会員: {html.escape(cu_active)}</div></div>', unsafe_allow_html=True)

    if st.button("🔑 この端末環境をワンタップ登録", use_container_width=True):
        register_device_token(cu_active, st.query_params.get("t", ""))
        st.success("✅ 端末環境ハッシュ＆HMACトークンを登録しました")

    if st.button("📖 公式説明書・クリプト用語辞典を開く", use_container_width=True, type="primary"):
        st.session_state["navigation_page"] = "MANUAL"
        st.session_state["scroll_top_trig"] = int(time.time() * 1000)
        st.session_state["force_close_sidebar_trig"] = int(time.time() * 1000)
        st.rerun()

    if is_admin_u:
        if st.button("🖥️ 統合管理コントロールセンター起動", use_container_width=True):
            st.session_state["navigation_page"] = "ADMIN"
            st.session_state["scroll_top_trig"] = int(time.time() * 1000)
            st.session_state["force_close_sidebar_trig"] = int(time.time() * 1000)
            st.rerun()

    with st.expander("🎯 投資スタイル ＆ 3大コア・エンジン", expanded=True):
        style_list = [
            "⚡ デイトレード (UTC日足切替・セッション完結)",
            "🚀 スキャルピング (5分足モメンタム回転)",
            "📈 スイングトレード (数日〜2週間トレンド)",
            "💎 バイ＆ホールド (週足・日足分割ホールド)",
        ]
        saved_st = user_prefs.get("investment_style", style_list[0])
        idx_st = style_list.index(saved_st) if saved_st in style_list else 0
        investment_style = st.selectbox("トレードスタイル", style_list, index=idx_st, key="sel_crypto_investment_style")
        saved_b = set(user_prefs.get("active_boosts", ["core_vol", "core_inst", "core_mom"]))
        ac_b = set()
        if st.checkbox("⚛️ 量子ボラティリティ＆効率性ER", value=("core_vol" in saved_b)):
            ac_b.add("core_vol")
        if st.checkbox("🏛️ 機関CLV資金フロー＆対BTC RS", value=("core_inst" in saved_b)):
            ac_b.add("core_inst")
        if st.checkbox("🔥 出来高スパイク＆24hモメンタム", value=("core_mom" in saved_b)):
            ac_b.add("core_mom")
        if not ac_b:
            ac_b = {"core_vol", "core_inst", "core_mom"}

        api_saver_mode = st.checkbox(
            "🔋 節約モード：AI合議はボタン押下時のみ生成する",
            value=bool(user_prefs.get("api_saver_mode", True)),
            key="chk_crypto_api_saver_mode",
        )

    with st.expander("💰 資金管理＆選抜フィルタ", expanded=False):
        total_capital_jpy = st.number_input("総投資資金 (円)", min_value=10000, max_value=1000000000, value=int(user_prefs.get("total_capital_jpy", 1000000)), step=50000)
        risk_tolerance_pct = st.slider("1トレード許容リスク (%)", 0.5, 5.0, float(user_prefs.get("risk_tolerance_pct", 2.0)), 0.5)
        survival_cut_pct = st.slider("選抜合格率 (%)", 40, 100, int(user_prefs.get("survival_cut_pct", 80)), 5)

    new_prefs = {
        "investment_style": investment_style,
        "active_boosts": sorted(list(ac_b)),
        "total_capital_jpy": int(total_capital_jpy),
        "risk_tolerance_pct": float(risk_tolerance_pct),
        "survival_cut_pct": int(survival_cut_pct),
        "api_saver_mode": bool(api_saver_mode),
    }
    if new_prefs != user_prefs:
        style_changed = (new_prefs.get("investment_style") != user_prefs.get("investment_style"))
        save_user_prefs(cu_active, new_prefs)
        if style_changed:
            st.session_state["focused_crypto_item"] = None
            st.rerun()

    if st.button("🚪 ログアウト", use_container_width=True):
        st.session_state["authenticated_user"] = None
        st.query_params.clear()
        st.rerun()


# =========================================================================
# 8. ルーティング分岐（MANUAL / DEEP DIVE / ADMIN / TOP）
# =========================================================================
nav_page = st.session_state.get("navigation_page", "TOP")

if nav_page == "MANUAL":
    render_crypto_manual_page()
    st.stop()

if nav_page == "DEEP_DIVE":
    deep_dive_crypto.render_crypto_deep_dive_page(
        init_symbol=st.session_state.get("dd_target_symbol", "BTC"),
        init_style=st.session_state.get("dd_target_style", "デイトレード"),
    )
    st.stop()

if nav_page == "ADMIN" and ADMIN_EMAIL and cu_active == ADMIN_EMAIL.strip().lower():
    st.markdown("### 👑 YAMASHISHI CRYPTO LAB 統合管理センター")
    if st.button("⬅️ メイン画面に戻る", use_container_width=True, type="primary"):
        st.session_state["navigation_page"] = "TOP"
        st.session_state["scroll_top_trig"] = int(time.time() * 1000)
        st.rerun()
    t_gem, t_mem, t_err = st.tabs(["🔑 Gemini API設定・接続テスト", "👥 会員情報管理", "⚠️ システムエラーログ"])
    with t_gem:
        gcfg = load_gemini_cfg()
        show_k = st.checkbox("👁️ APIキーを平文表示して確認", value=False)
        ink = sanitize_api_key(st.text_input("🔑 Google Gemini API Key (AQ.〜 または AIza〜)", value=gcfg.get("api_key", ""), type="default" if show_k else "password"))
        cur_m = gcfg.get("model", "gemini-3-flash-preview")
        inm = st.selectbox("🧠 デフォルト Gemini モデル選択", GEMINI_MODELS, index=GEMINI_MODELS.index(cur_m) if cur_m in GEMINI_MODELS else 0, format_func=lambda m: GEMINI_MODEL_DISPLAY_NAMES.get(m, m))
        gc1, gc2 = st.columns(2)
        if gc1.button("💾 暗号化保存", type="primary", use_container_width=True):
            save_llm_encrypted(inm, ink)
            st.session_state["council_threads"] = {}
            st.success("✅ Gemini API設定を暗号化保存しました。")
        if gc2.button("⚡ Gemini API 接続テスト実行", use_container_width=True):
            with st.spinner("接続テスト実行中..."):
                ok, msg = test_single_llm_api(inm, ink)
                if ok:
                    save_llm_encrypted(inm, ink)
                    st.session_state["council_threads"] = {}
                    st.success(f"✅ {msg}")
                else:
                    st.error(f"❌ 接続テスト失敗:\n{msg}")
    with t_mem:
        db_m = load_mem()
        for em, u in list(db_m.items()):
            st.write(f"**{u.get('name')}** ({em}) | 状態: `{u.get('status')}` | コード: `{u.get('passcode')}`")
            if u.get("status") == "pending":
                if st.button(f"✅ 承認 ({em})", key=f"cappr_{em}"):
                    db_m[em]["status"] = "approved"
                    db_set("crypto_mem", db_m)
                    st.rerun()
    with t_err:
        errs = get_system_error_logs()
        if errs:
            if st.button("🗑️ ログ全消去"):
                clear_system_error_logs()
                st.rerun()
            st.json(errs[:20])
        else:
            st.success("🎉 エラーログはありません。")
    st.stop()


# =========================================================================
# 9. TOPメイン画面 ＆ フォーカス画面（CRYPTO LAB v4.5）
# =========================================================================
foc_item = st.session_state.get("focused_crypto_item")

# フォーカス表示中はTOP28銘柄フルスキャンを実行せず軽量マクロ＋対象銘柄25秒キャッシュのみで即応答
if foc_item:
    f_sym = foc_item["symbol"]
    with ThreadPoolExecutor(max_workers=3) as ex_foc:
        f_fx = ex_foc.submit(fetch_usdjpy_rate)
        f_fng = ex_foc.submit(fetch_fear_and_greed)
        f_btc = ex_foc.submit(fetch_crypto_5m_cached, "BTC", 300)
        usdjpy, usdjpy_diff = f_fx.result()
        fng = f_fng.result()
        btc_5m_foc = f_btc.result()

    btc_regime = compute_btc_market_regime(btc_5m_foc)
    sess_info = get_crypto_session_regime()

    top_c1, top_c2 = st.columns([3.2, 1.3])
    top_c1.markdown("### 🔵 暗号資産 詳細・実板壁・5名監査官合議フォーカス")
    if top_c2.button("🔄 最新データ再取得", key=f"btn_refresh_foc_{f_sym}", use_container_width=True):
        fetch_focused_crypto_detail.clear()
        st.rerun()

    with st.spinner(f"📡 {f_sym}/USDT の実板オーダーブック壁・OI4象限・コンフルエンスを精密解析中..."):
        latest_match = fetch_focused_crypto_detail(
            f_sym, investment_style, usdjpy,
            float(total_capital_jpy), float(risk_tolerance_pct),
            tuple(sorted(list(ac_b)))
        ) or foc_item

    render_crypto_card(
        latest_match, usdjpy, kp="foc", is_focused=True,
        btc_regime=btc_regime, api_saver_mode=api_saver_mode
    )
    st.stop()


# TOP一覧画面：為替・F&G・ニュース速報を並列取得
with ThreadPoolExecutor(max_workers=3) as ex_top:
    f_fx = ex_top.submit(fetch_usdjpy_rate)
    f_fng = ex_top.submit(fetch_fear_and_greed)
    f_news = ex_top.submit(fetch_crypto_news_feed, "")
    usdjpy, usdjpy_diff = f_fx.result()
    fng = f_fng.result()
    all_news = f_news.result()

sess_info = get_crypto_session_regime()

with st.spinner("⚛️ 2段階高速スキャン・BTCレジーム・先物OI4象限・スタイル別WF検証を実行中..."):
    all_crypto_base, scan_meta = scan_crypto_universe(
        investment_style, usdjpy, float(total_capital_jpy), float(risk_tolerance_pct), tuple(sorted(list(ac_b)))
    )

# キャッシュ済みユニバースへニュース速報オーバーレイだけをミリ秒単位で適用
all_crypto_raw = _apply_crypto_news_overlay_fast(all_crypto_base, all_news)

btc_regime = scan_meta.get("btc_regime") or compute_btc_market_regime(fetch_crypto_5m_cached("BTC", 300))
cut_n = max(5, int(round(len(all_crypto_raw) * (survival_cut_pct / 100.0))))
all_crypto = all_crypto_raw[:cut_n]

btc_it = next((x for x in all_crypto_raw if x["symbol"] == "BTC"), None)
eth_it = next((x for x in all_crypto_raw if x["symbol"] == "ETH"), None)
sol_it = next((x for x in all_crypto_raw if x["symbol"] == "SOL"), None)

alt_season_badge = ""
if btc_it and eth_it and sol_it:
    alt_rel = round(((eth_it["diff"] + sol_it["diff"]) * 0.5) - btc_it["diff"], 2)
    if alt_rel >= 1.2:
        alt_season_badge = f'<div class="lab-ribbon-chip" style="border-color:#10b981;color:#6ee7b7;font-weight:800;">🚀 アルト資金循環 ({alt_rel:+.2f}%)</div>'
    elif alt_rel <= -1.2:
        alt_season_badge = f'<div class="lab-ribbon-chip" style="border-color:#f59e0b;color:#fde047;font-weight:800;">👑 BTC一強集中 ({alt_rel:+.2f}%)</div>'


def _chip(lbl: str, val_s: str, chg_v: float) -> str:
    c = "#10b981" if chg_v >= 0 else "#ef4444"
    return f'<div class="lab-ribbon-chip"><span style="color:#94a3b8;">{lbl}</span><b style="color:#f8fafc;">{val_s}</b><span style="color:{c};font-weight:800;">{chg_v:+.2f}%</span></div>'


pwf = scan_meta.get("portfolio_wf") or {}
p_style_pfx = html.escape(str(pwf.get("style_pfx") or get_style_spec(investment_style).get("pfx", "デイトレード")))
p_sym_n = int(pwf.get("scanned_symbols", len(all_crypto_raw)))
p_trades = int(pwf.get("total_trades", 0))
p_bh = float(pwf.get("avg_bh_return_pct", 0.0))
p_alpha = float(pwf.get("avg_alpha_pct", 0.0))
p_alpha_col = "#10b981" if p_alpha >= 0 else "#ef4444"

if p_trades > 0:
    p_exp = float(pwf.get("weighted_expectancy_r", 0.0))
    p_net = float(pwf.get("total_net_jpy", 0.0))
    p_grs = float(pwf.get("total_gross_jpy", 0.0))
    p_col = "#10b981" if p_net >= 0 else "#ef4444"
    p_bdr = "rgba(16,185,129,0.5)" if p_net >= 0 else "rgba(239,68,68,0.5)"
    p_bg = "rgba(16,185,129,0.10)" if p_net >= 0 else "rgba(239,68,68,0.10)"
    pwf_banner = (
        f'<div class="btc-guard-banner" style="background:{p_bg};border:1px solid {p_bdr};color:#e2e8f0;font-family:\'JetBrains Mono\',monospace;font-size:10.5px;">'
        f'<span>🧪 [{p_style_pfx}] 全{p_sym_n}銘柄合算WF: <b>{p_trades}戦</b> / 期待値 <b style="color:{p_col};">{p_exp:+.2f}R</b> / 合算PF <b style="color:#38bdf8;">{pwf.get("portfolio_pf", 0)}</b> / 純損益 <b style="color:{p_col};">{p_net:+,.0f}円</b> (コスト前 {p_grs:+,.0f}円) ｜ 対単純保有α <b style="color:{p_alpha_col};">{p_alpha:+.2f}%</b> (単純保有 {p_bh:+.2f}%)</span>'
        f'</div>'
    )
else:
    p_bdr = "rgba(56,189,248,0.45)" if p_alpha >= 0 else "rgba(148,163,184,0.35)"
    p_bg = "rgba(14,165,233,0.10)" if p_alpha >= 0 else "rgba(15,23,42,0.75)"
    pwf_banner = (
        f'<div class="btc-guard-banner" style="background:{p_bg};border:1px solid {p_bdr};color:#e2e8f0;font-family:\'JetBrains Mono\',monospace;font-size:10.5px;">'
        f'<span>🧪 [{p_style_pfx}] 全{p_sym_n}銘柄合算WF: <b>0戦</b>（弱気・調整相場のため完全キャッシュ防衛中） ｜ 対単純保有α <b style="color:{p_alpha_col};">{p_alpha:+.2f}%</b> (同期間単純保有 {p_bh:+.2f}%)</span>'
        f'</div>'
    )


ribbon_html = (
    (_chip("BTC", btc_it["price_usdt"], btc_it["diff"]) if btc_it else "")
    + (_chip("ETH", eth_it["price_usdt"], eth_it["diff"]) if eth_it else "")
    + (_chip("SOL", sol_it["price_usdt"], sol_it["diff"]) if sol_it else "")
    + alt_season_badge
    + _chip("USD/JPY", f"¥{usdjpy:.2f}", usdjpy_diff)
    + f'<div class="lab-ribbon-chip"><span style="color:#94a3b8;">F&G</span><b style="color:#fde047;">{fng["value"]} ({html.escape(fng["label"])})</b></div>'
)

st.markdown(
    f'<div class="glass-header">'
    f'<div style="display:flex;justify-content:space-between;align-items:baseline;flex-wrap:wrap;gap:6px;">'
    f'<div class="brand-luxury">YAMASHISHI CRYPTO LAB</div>'
    f'<div style="font-size:9.5px;color:#94a3b8;font-family:\'JetBrains Mono\',monospace;">{html.escape(scan_meta.get("source_mode", "OKX/Bybit"))} ｜ {scan_meta.get("scanned_count", len(all_crypto_raw))}銘柄 ({scan_meta.get("updated_jst", "-")} JST)</div>'
    f'</div>'
    f'<div style="font-size:10.5px;color:#7dd3fc;margin-top:3px;">🕒 {html.escape(sess_info["label"])}</div>'
    f'<div class="btc-guard-banner" style="background:{btc_regime["bg"]};border:1px solid {btc_regime["border"]};color:{btc_regime["color"]};">'
    f'<span>{html.escape(btc_regime["badge"])}</span>'
    f'<span style="font-size:9.8px;color:#e2e8f0;font-weight:600;">{html.escape(btc_regime["detail"])}</span>'
    f'</div>'
    f'{pwf_banner}'
    f'<div class="lab-thin-ribbon" style="margin-top:6px;margin-bottom:0;">{ribbon_html}</div>'
    f'</div>',
    unsafe_allow_html=True
)

if all_news:
    top_n = all_news[0]
    st.markdown('<div class="top-breaking-news-marker"></div>', unsafe_allow_html=True)
    if st.button(f"🚨 [{top_n['age_label']}] {top_n['title'][:40]}… ▶ ニュース一覧", key="top_crypto_news_btn", use_container_width=True):
        st.session_state["active_category"] = "🚨 クリプト速報ニュース"
        st.session_state["scroll_top_trig"] = int(time.time() * 1000)
        st.rerun()

sc1, sc2 = st.columns([3.8, 1.0])
in_q = sc1.text_input("ティッカー検索", placeholder="ティッカー入力 (例: BTC / SOL / PEPE / SUI / TAO)", label_visibility="collapsed")
if sc2.button("🔍 診断", use_container_width=True) and in_q.strip():
    q_sym = normalize_symbol(in_q)
    found = next((x for x in all_crypto_raw if x["symbol"] == q_sym), None)
    if not found:
        with st.spinner(f"📡 {q_sym}/USDT の3階層MTF＆実板データを並列解析中..."):
            found = fetch_focused_crypto_detail(
                q_sym, investment_style, usdjpy,
                float(total_capital_jpy), float(risk_tolerance_pct),
                tuple(sorted(list(ac_b)))
            )
    if found:
        st.session_state["focused_crypto_item"] = found
        st.session_state["scroll_top_trig"] = int(time.time() * 1000)
        st.rerun()
    else:
        st.warning(f"⚠️ `{q_sym}` の取引所データが見つかりませんでした。")

sec_pills = []
for g in CRYPTO_GENRES:
    g_items = [x for x in all_crypto_raw if x["genre"] == g]
    if g_items:
        avg_rs = round(float(np.mean([x["rs_30m"] for x in g_items])), 2)
        col_s = "#6ee7b7" if avg_rs >= 0 else "#fca5a5"
        sec_pills.append(f'<div class="lab-ribbon-chip"><span style="color:#f8fafc;font-weight:800;">{html.escape(g.split("・")[0])}</span><span style="color:{col_s};font-weight:800;">{avg_rs:+.2f}%</span></div>')
if sec_pills:
    st.markdown(f'<div class="lab-thin-ribbon"><span class="lab-ribbon-chip" style="color:#e9d5ff;font-weight:800;">🧭 5大セクター資金流</span>{"".join(sec_pills)}</div>', unsafe_allow_html=True)

cats = [
    "🏆 総合TOP5",
    "🆕 IEO・新規上場",
    "🔥 出来高＆モメンタムTOP10",
    "🏦 CLV資金フロー＆対BTC強気TOP10",
    "🚨 クリプト速報ニュース",
    "📋 監視シート",
    "📓 トレード日誌＆AI監査",
] + [f"📂 {g}" for g in CRYPTO_GENRES]

prev_cat = st.session_state.get("active_category", "🏆 総合TOP5")
if hasattr(st, "pills"):
    sel_cat = st.pills("カテゴリ", cats, default=prev_cat, selection_mode="single", label_visibility="collapsed") or "🏆 総合TOP5"
else:
    sel_cat = st.radio("カテゴリ", cats, index=cats.index(prev_cat) if prev_cat in cats else 0, horizontal=True, label_visibility="collapsed")

if sel_cat != prev_cat:
    st.session_state["active_category"] = sel_cat
    st.session_state["scroll_top_trig"] = int(time.time() * 1000)
    st.rerun()

if sel_cat == "🏆 総合TOP5":
    for idx, r in enumerate(all_crypto[:5], 1):
        render_crypto_card(r, usdjpy, rank=idx, kp="top5", btc_regime=btc_regime, api_saver_mode=api_saver_mode)
elif sel_cat == "🆕 IEO・新規上場":
    render_ieo_new_listings_tab(
        usdjpy=usdjpy,
        investment_style=investment_style,
        total_capital_jpy=total_capital_jpy,
        risk_tolerance_pct=risk_tolerance_pct,
        ac_b=ac_b,
        all_crypto_raw=all_crypto_raw,
    )
elif sel_cat == "🔥 出来高＆モメンタムTOP10":
    for idx, r in enumerate(sorted(all_crypto, key=lambda x: x["rvol"] * 10 + x["diff"], reverse=True)[:10], 1):
        render_crypto_card(r, usdjpy, rank=idx, kp="mom", btc_regime=btc_regime, api_saver_mode=api_saver_mode)
elif sel_cat == "🏦 CLV資金フロー＆対BTC強気TOP10":
    for idx, r in enumerate(sorted(all_crypto, key=lambda x: x["ofi_z"] * 10 + x["rs_30m"], reverse=True)[:10], 1):
        render_crypto_card(r, usdjpy, rank=idx, kp="flow", btc_regime=btc_regime, api_saver_mode=api_saver_mode)
elif sel_cat == "🚨 クリプト速報ニュース":
    for n in all_news:
        sc = "#10b981" if n["sent"] == "POS" else ("#ef4444" if n["sent"] == "NEG" else "#94a3b8")
        st.markdown(
            f'<div class="rank-card" style="border-left-color:{sc};">'
            f'<div style="font-size:10.5px;color:#94a3b8;">[{n["sent"]}] {html.escape(n["source"])} ({html.escape(n["age_label"])}) ｜ 重要度 {n["impact_score"]}点</div>'
            f'<div style="font-size:14px;font-weight:800;margin-top:4px;"><a href="{html.escape(n["link"])}" target="_blank" style="color:#f8fafc;text-decoration:none;">{html.escape(n["title"])}</a></div>'
            f'</div>',
            unsafe_allow_html=True
        )
elif sel_cat == "📋 監視シート":
    wl = st.session_state["watchlist"]
    if len(wl) >= 2:
        items_w = list(wl.values())
        g_cnts = {}
        for it in items_w:
            g_cnts[it.get("genre", "")] = g_cnts.get(it.get("genre", ""), 0) + 1
        top_g, top_n = max(g_cnts.items(), key=lambda x: x[1])
        sec_pct = round(top_n / len(items_w) * 100.0, 1)
        if sec_pct >= 60.0:
            st.markdown(f'<div class="rank-card" style="border-left-color:#ef4444;"><div style="font-size:12.5px;font-weight:800;color:#fca5a5;">🛡️ AEGIS ポートフォリオ集中リスク警告：{html.escape(top_g)} に {sec_pct}% 偏重しています。Major基軸や別セクターへ分散を推奨します。</div></div>', unsafe_allow_html=True)
    if st.button("⚡ 総合TOP3を監視シートへ一括登録", use_container_width=True):
        for it in all_crypto[:3]:
            wl[it["symbol"]] = it
        save_watchlist(cu_active, wl)
        st.rerun()
    if not wl:
        st.info("監視中の暗号資産はまだありません。各カードの『⭐ 監視』から追加できます。")
    for sym_k, item_v in list(wl.items()):
        latest_v = next((x for x in all_crypto_raw if x["symbol"] == sym_k), item_v)
        render_crypto_card(latest_v, usdjpy, kp=f"wl_{sym_k}", btc_regime=btc_regime, api_saver_mode=api_saver_mode)
elif sel_cat == "📓 トレード日誌＆AI監査":
    j_entries = load_trade_journal(cu_active)
    if not j_entries:
        st.info("まだトレード日誌の記録がありません。各銘柄カードの『📓 日誌』から追加してください。")
    else:
        for idx_j, je in enumerate(j_entries):
            jid = je.get("id", str(idx_j))
            sym_j = je.get("symbol", "BTC")
            ep_j = float(je.get("entry_usdt", 0.0))
            qty_j = float(je.get("qty", 0.0))
            uj_j = float(je.get("usdjpy", usdjpy))
            st_j = je.get("status", "OPEN")
            st.markdown(
                f'<div class="rank-card" style="border-left-color:{"#38bdf8" if st_j == "OPEN" else "#10b981"};">'
                f'<div><b>{html.escape(je.get("name", ""))} [{sym_j}/USDT]</b> ({fmt_qty(qty_j)} {sym_j}) ｜ 状態: <b>{st_j}</b></div>'
                f'<div style="font-size:11px;color:#cbd5e1;margin-top:3px;">取得値: {fmt_usdt(ep_j)} ({fmt_jpy(ep_j, uj_j)}) ｜ 計画TP: {fmt_usdt(je.get("tp_usdt", 0))} ｜ 計画SL: {fmt_usdt(je.get("sl_usdt", 0))}</div>'
                f'</div>',
                unsafe_allow_html=True
            )
            if st_j == "OPEN":
                ja, jb, jc = st.columns([2.2, 1.3, 1.0])
                ex_px = ja.number_input("決済価格(USDT)", min_value=1e-9, value=ep_j, format="%.6f", key=f"cj_ex_{jid}", label_visibility="collapsed")
                if jb.button("💰 決済確定＆監査", key=f"cj_cls_{jid}", use_container_width=True, type="primary"):
                    rate = (ex_px - ep_j) / max(ep_j, 1e-12)
                    pnl_j = round(ep_j * qty_j * usdjpy * rate, 0)
                    je["exit_usdt"] = ex_px
                    je["status"] = "CLOSED"
                    je["pnl_pct"] = round(rate * 100.0, 2)
                    je["pnl_jpy"] = pnl_j
                    sl_b = ex_px < float(je.get("sl_usdt", ep_j))
                    sc_audit = int(np.clip(80 + (12 if rate > 0 else -10) - (25 if sl_b else 0), 20, 98))
                    je["ai_feedback"] = f"【AEGIS＆SENTINEL 規律監査スコア: {sc_audit}点】損益: {je['pnl_pct']:+.2f}% ({pnl_j:+,.0f}円) ｜ {'⚠️ 逆指値SLを超過して決済されています。次回はOCO自動逆指値を徹底してください。' if sl_b else '✅ 逆指値ルールの範囲内で規律あるトレードが実行されました。'}"
                    j_entries[idx_j] = je
                    save_trade_journal(cu_active, j_entries)
                    st.rerun()
                if jc.button("🗑️ 削除", key=f"cj_del_{jid}", use_container_width=True):
                    del j_entries[idx_j]
                    save_trade_journal(cu_active, j_entries)
                    st.rerun()
            else:
                if je.get("ai_feedback"):
                    st.markdown(f'<div class="beginner-action-box">{html.escape(je["ai_feedback"])}</div>', unsafe_allow_html=True)
elif sel_cat.startswith("📂 "):
    tgt_g = sel_cat.replace("📂 ", "")
    for idx, r in enumerate([x for x in all_crypto if x["genre"] == tgt_g], 1):
        render_crypto_card(r, usdjpy, rank=idx, kp=f"g_{tgt_g}", btc_regime=btc_regime, api_saver_mode=api_saver_mode)

st.markdown(
    '<div class="disclaimer-banner"><b>⚖️ 重要免責事項</b><br>'
    '本システム「YAMASHISHI CRYPTO LAB」は暗号資産の公開市場データ（OKX / Bybit / Yahoo Finance）および数理アルゴリズムに基づく研究シミュレーション・情報提供を目的としており、特定の暗号資産の売買推奨や投資助言を行うものではありません。暗号資産取引には価格変動・流動性・システムリスクが伴います。最終的な投資判断はご自身の責任にて行ってください。</div>',
    unsafe_allow_html=True
)

### [全Part出力完了：Part 1〜2 を上から順に結合してそのまま実行可能]
