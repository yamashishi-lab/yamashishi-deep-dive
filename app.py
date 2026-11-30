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
    fetch_crypto_5m_cached, fetch_crypto_15m_cached, fetch_crypto_1d_cached, fetch_crypto_1wk_cached,
    fetch_exchange_spot_tickers, fetch_crypto_news_feed,
    fetch_crypto_ipo_announcements, fetch_recent_crypto_listings,
    load_symbol_intel, sync_lab_to_shared,
    db_get, db_set, record_system_error, get_system_error_logs, clear_system_error_logs,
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
div[data-testid="stPills"] > div, div[data-testid="stPills"] [role="radiogroup"], div[data-testid="stRadio"] [role="radiogroup"]{display:flex!important;flex-wrap:nowrap!important;overflow-x:auto!important;scrollbar-width:none!important;gap:5px!important;padding-bottom:3px!important;}
div[data-testid="stPills"] > div::-webkit-scrollbar, div[data-testid="stPills"] [role="radiogroup"]::-webkit-scrollbar, div[data-testid="stRadio"] [role="radiogroup"]::-webkit-scrollbar{display:none!important;}
div[data-testid="stPills"] button, div[data-testid="stRadio"] label{flex-shrink:0!important;white-space:nowrap!important;font-size:11px!important;padding:4px 9px!important;min-height:28px!important;}
.brand-luxury{font-family:'Cinzel',serif!important;font-size:clamp(15.5px,4.2vw,22px)!important;font-weight:800!important;letter-spacing:clamp(1px,0.5vw,2.5px)!important;background:linear-gradient(90deg,#f8fafc 0%,#38bdf8 50%,#a855f7 100%);-webkit-background-clip:text;-webkit-text-fill-color:transparent;line-height:1.25;white-space:nowrap!important;display:block;width:100%;}
.glass-header{background:radial-gradient(circle at top right,rgba(168,85,247,0.14),transparent 60%),linear-gradient(145deg,#0f172a 0%,#070b14 100%);border:1px solid rgba(148,163,184,0.2);border-radius:12px;padding:10px 13px;margin-bottom:6px;box-shadow:0 8px 24px rgba(0,0,0,0.5);}
.btc-guard-banner{border-radius:8px;padding:6px 10px;margin-top:6px;font-size:11px;font-weight:800;display:flex;align-items:center;justify-content:space-between;gap:6px;flex-wrap:wrap;}
.lab-thin-ribbon{display:flex!important;flex-wrap:nowrap!important;align-items:center!important;overflow-x:auto!important;-webkit-overflow-scrolling:touch!important;scrollbar-width:none!important;gap:6px!important;padding:3px 2px!important;margin-bottom:6px!important;white-space:nowrap!important;}
.lab-thin-ribbon::-webkit-scrollbar{display:none!important;}
.lab-ribbon-chip{display:inline-flex;align-items:center;gap:4px;background:rgba(15,23,42,0.88);border:1px solid rgba(148,163,184,0.2);border-radius:6px;padding:3px 8px;font-family:'JetBrains Mono',monospace;font-variant-numeric:tabular-nums;font-size:10.5px;flex-shrink:0;}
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


def load_user_prefs(em: str) -> dict:
    p = db_get(_user_key("crypto_prefs", em), {
        "investment_style": "⚡ デイトレード (UTC日足切替・セッション完結)",
        "active_boosts": ["core_vol", "core_inst", "core_mom"],
        "total_capital_jpy": 1000000,
        "risk_tolerance_pct": 2.0,
        "survival_cut_pct": 80
    }) if em else {}
    return p if isinstance(p, dict) else {}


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


def _run_crypto_walk_forward(df_5m: pd.DataFrame, df_1d: pd.DataFrame, sym: str, style: str, usdjpy: float, qty: float, cost_rate: float = 0.0015, base_pos_jpy: float = 0.0) -> dict:
    """スタイル適応型（短期5m/15m自動補完アジアレンジ・VWAP押し目 / 中長期1d MA25押し目）完全リークフリー検証"""
    empty_res = {
        "win_count": 0, "lose_count": 0, "scratch_count": 0, "total_days": 0,
        "notrade_count": 0, "actual_win_rate": 0.0, "profit_factor": 0.0,
        "sqn": 0.0, "avg_r": 0.0, "max_dd_pct": 0.0, "total_profit_jpy": 0.0, "history_rows": []
    }
    spec = get_style_spec(style)
    pfx = spec.get("pfx", "デイトレード")

    if pfx in ("スイングトレード", "バイ＆ホールド"):
        if df_1d is None or df_1d.empty or len(df_1d) < 45:
            return empty_res
        sub_d = df_1d.tail(140).copy()
        op = sub_d["Open"].values.astype(float)
        hi = sub_d["High"].values.astype(float)
        lo = sub_d["Low"].values.astype(float)
        cl = sub_d["Close"].values.astype(float)
        dts = sub_d.index.strftime("%Y-%m-%d").tolist()
        max_hold = int(spec.get("max_hold_days", 10))
        rows_out = []
        idx = 26
        while idx < len(cl) - 3:
            ma25 = float(np.mean(cl[idx - 25:idx]))
            ma5 = float(np.mean(cl[idx - 5:idx]))
            prev_c = cl[idx - 1]
            if prev_c >= ma25 * 0.99 and prev_c > op[idx - 1] and ma5 >= ma25 * 0.985:
                entry_px = float(op[idx]) * (1.0 + cost_rate * 0.4)
                entry_dt = dts[idx]
                tr_arr = np.maximum(hi[idx - 14:idx] - lo[idx - 14:idx], np.abs(hi[idx - 14:idx] - cl[idx - 15:idx - 1]))
                atr_v = max(float(np.mean(tr_arr)), entry_px * 0.02)
                sl_dist = float(np.clip(atr_v * float(spec["atr_sl_mult"]), entry_px * spec["sl_min_pct"], entry_px * spec["sl_max_pct"]))
                tp_dist = float(np.clip(atr_v * float(spec.get("atr_tp_mult", 3.2)), entry_px * spec["tp_min_pct"], entry_px * spec["tp_max_pct"]))
                sl_px = entry_px - sl_dist
                tp_px = entry_px + tp_dist
                half_trig = entry_px + sl_dist
                half_done = False
                half_px = 0.0
                exit_px = cl[min(idx + max_hold, len(cl) - 1)]
                end_j = min(idx + max_hold, len(cl) - 1)

                for j in range(idx, end_j + 1):
                    # 同一バー内ではSL優先で厳格判定し、+1.0R到達後のSL建値引き上げは次バーから有効
                    if lo[j] <= sl_px:
                        sl_fill = sl_px * 0.999
                        exit_px = (0.5 * half_px + 0.5 * sl_fill) if half_done else sl_fill
                        end_j = j
                        break
                    if hi[j] >= tp_px:
                        exit_px = (0.5 * half_px + 0.5 * tp_px) if half_done else tp_px
                        end_j = j
                        break
                    if not half_done and hi[j] >= half_trig:
                        half_done = True
                        half_px = half_trig
                        sl_px = max(sl_px, entry_px * (1.0 + cost_rate + 0.001))

                net_ret = ((exit_px - entry_px) / entry_px) - cost_rate
                r_mult = net_ret / max(sl_dist / entry_px, 0.008)
                rcat = "WIN" if r_mult >= 0.20 else ("LOSE" if r_mult <= -0.20 else "SCRATCH")
                if rcat == "WIN":
                    outcome = f"⭕ 日足TP/利確完遂 ({r_mult:+.2f}R)"
                elif rcat == "LOSE":
                    outcome = f"🛡️ 日足SL撤退 ({r_mult:+.2f}R)"
                else:
                    outcome = f"⚖️ 半分利確後建値撤退 ({r_mult:+.2f}R)"

                ref_jpy = base_pos_jpy if base_pos_jpy > 0 else (entry_px * qty * usdjpy)
                prof_jpy = round(ref_jpy * net_ret, 0)
                rows_out.append({
                    "date": entry_dt,
                    "entry_hm": f"{end_j - idx + 1}d保有",
                    "plan_short": f"{pfx[:4]}(1d/MA25)",
                    "entry_str": fmt_usdt(entry_px),
                    "exit_str": fmt_usdt(exit_px),
                    "outcome": outcome,
                    "result_category": rcat,
                    "return_pct": round(net_ret * 100.0, 2),
                    "r_mult": round(r_mult, 2),
                    "profit_jpy": prof_jpy,
                })
                idx = end_j + 1
            else:
                idx += 1
        rows_out = list(reversed(rows_out))[-14:]
    else:
        today_u = now_utc().strftime("%Y-%m-%d")
        src_intraday = df_5m
        tf_tag = "5m"
        min_bars_day = 24

        udates = []
        if src_intraday is not None and not src_intraday.empty:
            d_list_5m = sorted(src_intraday.index.strftime("%Y-%m-%d").unique().tolist())
            udates = [d for d in d_list_5m if d < today_u][-14:]

        if len(udates) < 2:
            df_15m_fb = fetch_crypto_15m_cached(sym, 600)
            if df_15m_fb is not None and not df_15m_fb.empty:
                src_intraday = df_15m_fb
                tf_tag = "15m"
                min_bars_day = 12
                d_list_15m = sorted(src_intraday.index.strftime("%Y-%m-%d").unique().tolist())
                udates = [d for d in d_list_15m if d < today_u][-14:]

        if src_intraday is None or src_intraday.empty or len(udates) < 2:
            return empty_res

        tmp = src_intraday.copy()
        tmp["_d"] = tmp.index.strftime("%Y-%m-%d")

        rows_out = []
        for d_str in reversed(udates):
            sub = tmp[tmp["_d"] == d_str]
            if len(sub) < min_bars_day:
                continue
            op = sub["Open"].values.astype(float)
            hi = sub["High"].values.astype(float)
            lo = sub["Low"].values.astype(float)
            cl = sub["Close"].values.astype(float)
            vo = np.maximum(sub["Volume"].values.astype(float), 1.0)
            hms = sub.index.strftime("%H:%M").tolist()

            # Deep Diveと同一のUTC 00:00〜06:00基準でAsia高値を定義し、UTC 06:00以降のバーからエントリー判定
            asia_mask = (sub.index.hour < 6)
            if np.any(asia_mask) and np.any(~asia_mask):
                asia_hi = float(np.max(hi[asia_mask]))
                start_idx = int(np.argmax(~asia_mask))
            else:
                init_n = max(4, len(hi) // 4)
                asia_hi = float(np.max(hi[:init_n]))
                start_idx = init_n

            typ = (hi + lo + cl) / 3.0
            vwap_arr = np.cumsum(typ * vo) / np.cumsum(vo)

            entered = False
            entry_px = 0.0
            entry_hm = "-"
            tp_px = 0.0
            sl_px = 0.0
            sl_dist = 0.0
            half_done = False
            half_px = 0.0
            net_ret = 0.0
            r_mult = 0.0
            exit_px = 0.0
            outcome = "⚪ 条件未達・見送り (NO TRADE)"
            rcat = "NOTRADE"

            for i in range(start_idx, len(cl) - 1):
                if not entered:
                    if i >= 15:
                        df_c = np.diff(cl[i - 14:i + 1])
                        up_m = float(np.mean(np.maximum(df_c, 0.0)))
                        dn_m = float(np.mean(np.maximum(-df_c, 0.0)))
                        rsi_i = 100.0 - (100.0 / (1.0 + up_m / max(dn_m, 1e-12)))
                    else:
                        rsi_i = 55.0

                    cond_brk = (cl[i] >= asia_hi and cl[i] > vwap_arr[i] and cl[i] > op[i] and rsi_i < 74.0)
                    cond_dip = (lo[i] <= vwap_arr[i] * 1.002 and cl[i] > vwap_arr[i] and cl[i] > op[i] and 42.0 <= rsi_i <= 68.0)
                    if cond_brk or cond_dip:
                        entered = True
                        entry_px = float(op[i + 1]) * (1.0 + cost_rate * 0.35)
                        entry_hm = hms[i + 1]
                        sl_dist = float(np.clip(entry_px * spec["sl_min_pct"] * 1.35, entry_px * spec["sl_min_pct"], entry_px * spec["sl_max_pct"]))
                        tp_dist = sl_dist * float(spec.get("rr_mult", 2.0))
                        sl_px = entry_px - sl_dist
                        tp_px = entry_px + tp_dist
                        half_trig = entry_px + sl_dist
                    continue

                # 同一バー内ではSL優先で厳格判定し、+1.0R到達後のSL建値引き上げは次バーから有効
                if lo[i] <= sl_px:
                    sl_fill = sl_px * 0.9995
                    exit_px = (0.5 * half_px + 0.5 * sl_fill) if half_done else sl_fill
                    net_ret = ((exit_px - entry_px) / entry_px) - cost_rate
                    r_mult = net_ret / max(sl_dist / entry_px, 0.003)
                    rcat = "WIN" if r_mult >= 0.15 else ("SCRATCH" if r_mult > -0.15 else "LOSE")
                    outcome = f"{'⭕ 50%利確後建値撤退' if rcat != 'LOSE' else '🛡️ 逆指値損切'} ({r_mult:+.2f}R)"
                    break
                if hi[i] >= tp_px:
                    exit_px = (0.5 * half_px + 0.5 * tp_px) if half_done else tp_px
                    net_ret = ((exit_px - entry_px) / entry_px) - cost_rate
                    r_mult = net_ret / max(sl_dist / entry_px, 0.003)
                    rcat = "WIN"
                    outcome = f"⭕ 目標TP到達完遂 (+{r_mult:.2f}R)"
                    break
                if not half_done and hi[i] >= half_trig:
                    half_done = True
                    half_px = half_trig
                    sl_px = max(sl_px, entry_px * (1.0 + cost_rate + 0.0005))

            if entered and rcat == "NOTRADE":
                close_fill = float(cl[-1]) * 0.9995
                exit_px = (0.5 * half_px + 0.5 * close_fill) if half_done else close_fill
                net_ret = ((exit_px - entry_px) / entry_px) - cost_rate
                r_mult = net_ret / max(sl_dist / entry_px, 0.003)
                rcat = "WIN" if r_mult >= 0.15 else ("LOSE" if r_mult <= -0.15 else "SCRATCH")
                outcome = f"{'⭕ UTC引け利確' if rcat == 'WIN' else ('🛡️ UTC引け損切' if rcat == 'LOSE' else '⚖️ 建値撤退')} ({r_mult:+.2f}R)"

            ref_jpy = base_pos_jpy if base_pos_jpy > 0 else (entry_px * qty * usdjpy)
            prof_jpy = 0.0 if rcat == "NOTRADE" else round(ref_jpy * net_ret, 0)
            rows_out.append({
                "date": d_str,
                "entry_hm": entry_hm,
                "plan_short": f"{pfx[:4]}({tf_tag}/Asia・VWAP)",
                "entry_str": fmt_usdt(entry_px) if rcat != "NOTRADE" else "待機",
                "exit_str": fmt_usdt(exit_px) if rcat != "NOTRADE" else "未約定",
                "outcome": outcome,
                "result_category": rcat,
                "return_pct": round(net_ret * 100.0, 2),
                "r_mult": round(r_mult, 2),
                "profit_jpy": prof_jpy,
            })

    traded = [r for r in rows_out if r["result_category"] != "NOTRADE"]
    wins = sum(1 for r in traded if r["result_category"] == "WIN")
    loses = sum(1 for r in traded if r["result_category"] == "LOSE")
    scratches = sum(1 for r in traded if r["result_category"] == "SCRATCH")
    decisive = wins + loses
    wr = round((wins / decisive) * 100.0, 1) if decisive > 0 else 0.0
    gp = sum(r["profit_jpy"] for r in traded if r["profit_jpy"] > 0)
    gl = abs(sum(r["profit_jpy"] for r in traded if r["profit_jpy"] < 0))
    pf = round(gp / gl, 2) if gl > 0 else (99.0 if gp > 0 else 0.0)
    r_list = [r["r_mult"] for r in traded]
    avg_r = round(float(np.mean(r_list)), 2) if r_list else 0.0
    sqn = round(float(np.sqrt(len(r_list)) * (np.mean(r_list) / max(np.std(r_list), 1e-4))), 2) if len(r_list) >= 3 else 0.0

    cum_ret, peak_ret, max_dd = 0.0, 0.0, 0.0
    for tr in reversed(traded):
        cum_ret += float(tr["return_pct"])
        if cum_ret > peak_ret:
            peak_ret = cum_ret
        dd = peak_ret - cum_ret
        if dd > max_dd:
            max_dd = dd

    return {
        "win_count": wins,
        "lose_count": loses,
        "scratch_count": scratches,
        "total_days": len(traded),
        "notrade_count": len(rows_out) - len(traded),
        "actual_win_rate": wr,
        "profit_factor": pf,
        "sqn": sqn,
        "avg_r": avg_r,
        "max_dd_pct": round(max_dd, 2),
        "total_profit_jpy": round(sum(r["profit_jpy"] for r in traded), 0),
        "history_rows": rows_out,
    }


def analyze_crypto_symbol(
    sym: str,
    style: str,
    usdjpy: float,
    btc_5m: pd.DataFrame,
    total_cap_jpy: float,
    risk_pct: float,
    active_boosts: set,
    news_items: list,
    bulk_deriv_map: dict = None,
    btc_regime: dict = None,
    spot_meta_row: dict = None,
    with_orderbook: bool = False,
) -> dict:
    s = normalize_symbol(sym)
    meta = resolve_crypto_metadata(s)
    spec = get_style_spec(style)
    btc_reg = btc_regime if isinstance(btc_regime, dict) else compute_btc_market_regime(btc_5m)

    df_5m = fetch_crypto_5m_cached(s, 900)
    df_1d = fetch_crypto_1d_cached(s, 250)
    df_1wk = fetch_crypto_1wk_cached(s, 150)
    deriv = bulk_deriv_map[s] if (isinstance(bulk_deriv_map, dict) and s in bulk_deriv_map) else fetch_crypto_derivatives_metrics(s)
    ob = fetch_orderbook_depth(s, depth=40) if with_orderbook else {"valid": False}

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

    # ATR適応型の推定清算帯
    atr_r = float(np.clip((daily_atr / max(cv, 1e-12)) * 0.65, 0.015, 0.045))
    liq_short_px = round_crypto_px(recent_96_h * (1.0 + atr_r))
    liq_long_hunt_px = round_crypto_px(recent_96_l * (1.0 - atr_r))
    liq_zones = [
        {"name": "推定清算帯(上)", "lo": round_crypto_px(recent_96_h * (1.0 + atr_r * 0.7)), "hi": round_crypto_px(recent_96_h * (1.0 + atr_r * 1.2)), "dir": "UP"},
        {"name": "推定清算帯(下)", "lo": round_crypto_px(recent_96_l * (1.0 - atr_r * 1.2)), "hi": round_crypto_px(recent_96_l * (1.0 - atr_r * 0.7)), "dir": "DOWN"},
    ]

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

    rel_news = [n for n in news_items if s in n.get("title", "").upper() or meta["name"].split(" ")[0].upper() in n.get("title", "").upper()]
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
    pos_jpy_now = round(opt_qty * cv * usdjpy, 0)

    c1_mtf = bool(cv >= vwap_today * 0.996 and cv >= ma25_val * 0.985)
    c2_er = bool(eff_pct >= 26)
    c3_flow = bool(ofi_z >= -0.15)
    c4_rvol = bool(rvol >= 0.85)
    c5_wick = bool(u_wick < 48.0)
    exec_score = int(c1_mtf) + int(c2_er) + int(c3_flow) + int(c4_rvol) + int(c5_wick)

    vol_24h_u = float(spot_meta_row.get("vol_usdt", 0.0)) if isinstance(spot_meta_row, dict) else 0.0
    cost_rate = _estimate_roundtrip_cost(meta["genre"], vol_24h_u)
    wf = _run_crypto_walk_forward(df_5m, df_1d, s, style, usdjpy, opt_qty, cost_rate=cost_rate, base_pos_jpy=pos_jpy_now)
    ft_bonus = 0.0
    if wf["total_days"] >= 3:
        if wf["actual_win_rate"] < 42.0 or wf["profit_factor"] < 0.90:
            ft_bonus = -8.0
            exec_score = min(exec_score, 3)
        elif wf["actual_win_rate"] >= 58.0 and wf["profit_factor"] >= 1.4:
            ft_bonus = 5.0

    btc_guarded = bool(s != "BTC" and btc_reg.get("force_grade_c"))
    if btc_guarded:
        exec_score = min(exec_score, 3)

    expect_pct = round(float(np.clip(
        tech_win * 0.84 + ofi_z * 3.3 + rs_30m * 1.15 + news_adj + fr_adj + oi_quad["exp_adj"] + ft_bonus + alt_exp_adj + 5.0,
        8.0, 98.5
    )), 1)

    if btc_guarded:
        exec_grade = "🔴 Grade-C: BTC急落ガード発動中（アルト押し目待機・飛びつき厳禁）"
    elif exec_score >= 5:
        exec_grade = "🟢 Grade-A: 即時現物買い適格（全5条件クリア）"
    elif exec_score == 4:
        exec_grade = "🔵 Grade-B: 標準執行（VWAP押し目引きつけ）"
    else:
        exec_grade = "🟡 Grade-C: 様子見・押し目待機（無理な飛びつき厳禁）"

    sh_intel = load_symbol_intel(s)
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
        "liq_zones": liq_zones,
        "poc_1wk_raw": poc_1wk,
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
        "pos_jpy": pos_jpy_now,
        "style_name": spec["pfx"],
        "beg_title": spec["beg_title"],
        "dur": spec["dur"],
        "forward_test": wf,
        "rel_news": rel_news,
        "recent_close_60": recent_close_60,
    }


@st.cache_data(ttl=60)
def scan_crypto_universe(style: str, usdjpy: float, total_cap_jpy: float, risk_pct: float, boosts_tuple: tuple) -> tuple:
    """2段階高速スキャン：一括Spot＋一括Derivativesで候補厳選後、最大6並列で一括OHLCV解析＋上位3銘柄実板補完"""
    active_boosts = set(boosts_tuple)

    spot_list = fetch_exchange_spot_tickers()
    spot_map = {x["symbol"]: x for x in spot_list}
    bulk_deriv = fetch_all_derivatives_bulk()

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

    btc_5m = fetch_crypto_5m_cached("BTC", 900)
    btc_regime = compute_btc_market_regime(btc_5m)
    news_items = fetch_crypto_news_feed("")
    results = []

    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = {
            ex.submit(
                analyze_crypto_symbol,
                sym, style, usdjpy, btc_5m, total_cap_jpy, risk_pct,
                active_boosts, news_items, bulk_deriv, btc_regime,
                spot_map.get(sym), False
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

    # 上位3銘柄のみ実板オーダーブック深度を並列補完
    if results:
        top3_items = results[:3]
        with ThreadPoolExecutor(max_workers=3) as ex_ob:
            ob_futs = {
                ex_ob.submit(fetch_orderbook_depth, it["symbol"], 40): it
                for it in top3_items
            }
            for f_ob in as_completed(ob_futs):
                it = ob_futs[f_ob]
                try:
                    ob_res = f_ob.result()
                    if isinstance(ob_res, dict) and ob_res.get("valid"):
                        it["orderbook"] = ob_res
                        sym_it = it["symbol"]
                        df_1d_it = fetch_crypto_1d_cached(sym_it, 250)
                        df_5m_it = fetch_crypto_5m_cached(sym_it, 900)
                        it["key_levels"] = compute_key_levels(
                            df_1d_it,
                            df_5m_it,
                            ob=ob_res,
                            liq_zones=it.get("liq_zones"),
                            poc_1wk=float(it.get("poc_1wk_raw", 0.0)),
                        )
                except Exception:
                    pass

    for r in results:
        sync_lab_to_shared(r["symbol"], r, persist=False)

    scan_meta = {
        "btc_regime": btc_regime,
        "updated_jst": now_jst().strftime("%H:%M:%S"),
        "scanned_count": len(results),
        "source_mode": "OKX/Bybit 一括REST" if spot_list else "yfinanceフォールバック",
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
        f'<b>🛒 2. 失敗しない注文の出し方（2段階DCA押し目買い）</b><br>成行飛びつきは避け、まずUTC当日VWAP付近（<b>{fmt_usdt(dca1)}</b>）で予算の50%（<b>{fmt_qty(half_q)} {sym}</b>）を指値買いし、推定清算帯付近（<b>{fmt_usdt(dca2)}</b>）に残りの50%を構えます（両方約定時の平均取得単価は <b>{fmt_usdt(avg_dca)}</b>）。<br>'
        f'<b>💰 3. どこで利益確定する？</b><br>損切り幅と同じ利益（<b>{fmt_usdt(half_p)} / +1.0R</b>）に到達したら保有数量の50%を利確し、残りの逆指値を買値（建値）へ引き上げてノーリスクで最終目標（<b>{r["tp_usdt"]}</b>）を狙います。<br>'
        f'<b>🛡️ 4. 資産を守る保険（ストップ狩り回避SL）</b><br>清算狩りの下ヒゲ刈りを避けるため、推定清算帯（{fmt_usdt(r.get("liq_long_hunt_px", sl))}）のさらに外側である <b>{r["sl_usdt"]}（{r["sl_jpy"]}）</b> に必ず逆指値を設定してください。'
        f'{build_crypto_forecast_svg(r)}'
        f'</div>'
        f'<div style="background:rgba(2,6,23,0.85);border:1px solid rgba(56,189,248,0.35);border-radius:8px;padding:10px 12px;margin-top:10px;">'
        f'<div style="font-size:12px;font-weight:800;color:#38bdf8;margin-bottom:4px;">📊 スタイル適応型リークフリー検証（往復コスト{r.get("cost_rate_pct", 0.15)}%反映・現物LONG）</div>'
        f'<div style="font-size:11px;color:#fde047;margin-bottom:6px;">約定 {wf["total_days"]}戦 / 見送り {wf["notrade_count"]}日 ｜ 実質勝率: <b>{wf["actual_win_rate"]}%</b> ｜ PF: <b>{wf["profit_factor"]}</b> ｜ SQN: <b>{wf["sqn"]}</b> ｜ 累計損益: <b style="color:{tot_col};">{tot_jpy:+,.0f}円</b></div>'
        f'{eq_svg}'
        f'<div class="admin-table-container"><table class="admin-table"><thead><tr><th>検証日(UTC)</th><th>戦術</th><th>約定→決済</th><th>結果</th><th>純損益(円換算)</th></tr></thead><tbody>{rows_html}</tbody></table></div>'
        f'</div>'
    )


def generate_crypto_council(r: dict, uq: str = "", hist: list = None, btc_regime: dict = None) -> tuple:
    sym = r["symbol"]
    nm = r["name"]
    st_name = r["style_name"]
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
        raw_txt, used_m = call_real_llm_api(sys_p, user_p, expect_json=True)
        if raw_txt:
            try:
                cleaned = re.sub(r"```json|```", "", raw_txt).strip()
                m = re.search(r"\[.*\]", cleaned, re.DOTALL)
                parsed = json.loads(m.group(0) if m else cleaned)
                if isinstance(parsed, list) and parsed:
                    return parsed, f"🔵 Gemini AI生成クオンツ監査合議（稼働モデル: {used_m}）"
            except Exception:
                pass

    wf = r["forward_test"]
    if uq:
        turns = [
            {"speaker": "🔥 IGNIS", "role_label": "短期モメンタム執行 [統計推論]", "tone": "agree", "text": f"ご質問の点について、{sym}/USDTは現在 {r['price_usdt']}（{r['price_jpy']}）です。1回目DCA指値（{fmt_usdt(r.get('dca1_px', r['raw_vwap']))}）での反発確認後に分割エントリーするのが最も期待値が高いです。"},
            {"speaker": "🛡️ AEGIS", "role_label": "リスク・資金管理 [統計推論]", "tone": "normal", "text": f"現在のBTCレジームは「{reg_lbl}」です。ストップ狩り回避SL {r['sl_usdt']}（{r['sl_jpy']}）を厳守し、+1.0R到達時に保有数量（{fmt_qty(r['qty'])} {sym}）の半分を利確して建値ロックしてください。"},
        ]
    else:
        turns = [
            {"speaker": "🔥 IGNIS", "role_label": "短期モメンタム執行 [統計推論]", "tone": "agree" if r["diff"] >= 0 else "doubt", "text": f"{sym}/USDTは現在 {r['price_usdt']}（{r['price_jpy']} / 24h {r['diff']:+.2f}%）、対BTC 30m RSは {r['rs_30m']:+.2f}% です。1回目DCA（{fmt_usdt(r.get('dca1_px', r['raw_vwap']))}）への押し目反発確認後に現物買いを執行します。"},
            {"speaker": "📐 TECHNOS", "role_label": "3階層MTF・実板壁解析 [統計推論]", "tone": "normal", "text": f"週足POC={r['poc_1wk_str']}×日足「{r['ma_align']}」×上値構造「{r['vp_struct']}」。実板状況は「{ob_txt}」で、売り壁手前の {r['tp_usdt']} をTP目標に設定しています。"},
            {"speaker": "👁️ SENTINEL", "role_label": "BTCレジーム・OI4象限監査 [統計推論]", "tone": "rage" if r.get("btc_guarded") else "doubt", "text": f"BTC市場レジームは「{reg_lbl}」、先物需給は「{oi_lbl}」（FR年率 {r.get('fr_apr', 0):+.1f}%）。推定清算帯 {fmt_usdt(r.get('liq_long_hunt_px', r['raw_sl']))} の外側 {r['sl_usdt']} 割れでは機械的に撤退します。"},
            {"speaker": "🛡️ AEGIS", "role_label": "スタイル別WF・円予算管理 [統計推論]", "tone": "agree", "text": f"往復コスト{r.get('cost_rate_pct', 0.15)}%反映のWF検証（勝率 {wf['actual_win_rate']}% / PF={wf['profit_factor']} / SQN={wf['sqn']}）から推奨購入数量 {fmt_qty(r['qty'])} {sym}（約¥{r['pos_jpy']:,.0f}）を算出。+1.0R到達時に50%分割利確＋建値ロックを実行します。"},
            {"speaker": "👑 NEXUS", "role_label": "最終執行裁定統括 [統計推論]", "tone": "normal", "text": f"【{r['exec_grade']}】統合期待度 {r['fusion_expect_pct']}%。{r['dur']} のルールに従い現物LONGで執行します。"},
        ]
    return turns, "⚙️ 統計ルールベース自動推論（API未接続時・管理画面からGeminiキー接続でAI対話が有効化されます）"


def _fmt_turn(t: dict) -> str:
    if "round" in t:
        return f'<div class="round-divider">{html.escape(t["round"])}</div>'
    if t.get("is_user"):
        return f'<div class="chat-bubble-user"><div style="font-weight:800;color:#38bdf8;font-size:11.5px;margin-bottom:3px;">🗣️ あなたの質問・投下レス:</div><div style="color:#ffffff;font-size:12.5px;font-weight:600;">{html.escape(t["text"])}</div></div>'
    b_cls = {"doubt": "chat-bubble-doubt", "rage": "chat-bubble-rage", "agree": "chat-bubble-agree"}.get(t.get("tone", "normal"), "chat-bubble-ai")
    return f'<div class="{b_cls}"><div style="font-weight:700;color:#38bdf8;font-size:11px;margin-bottom:2px;">{html.escape(t.get("speaker", ""))} <span style="color:#94a3b8;font-size:10px;">[{html.escape(t.get("role_label", ""))}]</span></div><div>{html.escape(t.get("text", ""))}</div></div>'


# =========================================================================
# 5. カード描画（実板壁・OI4象限・BTCサーキットブレーカー・ワンタップコピー対応）
# =========================================================================
def render_crypto_card(r: dict, usdjpy: float, rank: int = None, kp: str = "card", is_focused: bool = False, btc_regime: dict = None):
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

    cv, tp_v, sl_v = float(r["raw_close"]), float(r["raw_tp"]), float(r["raw_sl"])
    half_v = round_crypto_px(cv + (cv - sl_v))
    rng_lo, rng_hi = min(sl_v, cv), max(tp_v, cv)
    span_rr = max(rng_hi - rng_lo, 1e-12)
    pos_sl = int(np.clip(round(((sl_v - rng_lo) / span_rr) * 100.0), 4, 96))
    pos_cv = int(np.clip(round(((cv - rng_lo) / span_rr) * 100.0), 4, 96))
    pos_1r = int(np.clip(round(((half_v - rng_lo) / span_rr) * 100.0), 4, 96))
    pos_tp = int(np.clip(round(((tp_v - rng_lo) / span_rr) * 100.0), 4, 96))

    svg_block = build_crypto_intraday_svg(fetch_crypto_5m_cached(sym, 900), r) if is_focused else ""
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
        f'<span>📊 WF検証: 勝率 <b style="color:#fde047;">{wf["actual_win_rate"]}%</b> ({wf["win_count"]}勝{wf["lose_count"]}敗)</span>'
        f'<span>PF <b style="color:#38bdf8;">{wf["profit_factor"]}</b> ｜ SQN <b style="color:#c084fc;">{wf["sqn"]}</b> ｜ 累計 <b style="color:{tot_p_col};">{tot_p_jpy:+,.0f}円</b></span>'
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
        if ck not in st.session_state["council_threads"]:
            with st.spinner("🔵 5名のクオンツ監査官がリアルタイム合議を生成中..."):
                turns, eng_st = generate_crypto_council(r, "", hist=[], btc_regime=btc_regime)
                st.session_state["council_threads"][ck] = [{"round": f"🔥 クオンツ監査合議 【{sym}/USDT】{r['name']} ｜ {r['style_name']}"}] + turns
                st.session_state["council_meta"][ck] = eng_st
                sync_lab_to_shared(sym, r, council_turns=turns, persist=True)

        turns_now = st.session_state["council_threads"][ck]
        eng_st_now = st.session_state["council_meta"].get(ck, "")
        pill_style = "" if "Gemini AI生成" in eng_st_now else ' style="background:rgba(245,158,11,0.14);border-color:rgba(245,158,11,0.45);color:#fde047;"'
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
# 5.5 新規上場 / IEO（クリプトIPO）専用ビュー描画（100%公式実データ）
# =========================================================================
def render_crypto_ipo_section(
    style: str,
    usdjpy: float,
    total_cap_jpy: float,
    risk_pct: float,
    active_boosts: set,
    all_news: list,
    btc_regime: dict,
):
    st.markdown(
        '<div class="manual-card" style="border-left-color:#a855f7;margin-bottom:8px;">'
        '<div style="font-size:13.5px;font-weight:800;color:#e9d5ff;">🆕 暗号資産IPO（上場前カウントダウン・新規上場・IEO）実測ターミナル</div>'
        '<div style="font-size:11px;color:#cbd5e1;margin-top:3px;line-height:1.55;">'
        'OKX公式銘柄マスタ（<code>preopen</code> / <code>live</code>）およびBybit Pre-Market（<code>PreLaunch</code>）・公式新規上場アナウンスAPIから、推測値一切なしの100%実データで表示します。'
        '</div></div>',
        unsafe_allow_html=True,
    )

    ic1, ic2 = st.columns([2.2, 1.8])
    ipo_mode = ic1.selectbox(
        "表示切替",
        ["📊 上場前カウントダウン＆新規上場トラッカー", "📢 公式上場・IEO / Launchpool速報"],
        label_visibility="collapsed",
        key="cdd_ipo_mode_sel",
    )
    days_opt = ic2.selectbox(
        "上場経過期間",
        [14, 30, 60, 90],
        index=1,
        format_func=lambda d: f"上場前 ＋ 直近 {d} 日以内",
        label_visibility="collapsed",
        key="cdd_ipo_days_sel",
    )

    if ipo_mode.startswith("📊"):
        with st.spinner(f"📡 上場前カウントダウン＆直近{days_opt}日以内の新規上場銘柄を取得中..."):
            listings = fetch_recent_crypto_listings(max_days=int(days_opt))

        if not listings:
            st.info(f"上場前および直近 {days_opt} 日以内の新規上場USDT銘柄は検出されませんでした。期間を「60日」または「90日」へ広げてご確認ください。")
            return

        pre_cnt = sum(1 for x in listings if x.get("is_pre_listing"))
        live_cnt = len(listings) - pre_cnt
        st.markdown(
            f'<div style="font-size:11px;color:#7dd3fc;font-weight:800;margin-bottom:4px;font-family:\'JetBrains Mono\',monospace;">'
            f'✅ 検出件数: {len(listings)}銘柄（⏳ 上場前: {pre_cnt}件 / 🆕 上場済: {live_cnt}件）</div>',
            unsafe_allow_html=True,
        )

        for idx_l, item in enumerate(listings, 1):
            sym_l = item["symbol"]
            is_pre = bool(item.get("is_pre_listing"))
            ex_lbl = str(item.get("exchanges_label") or "OKX Spot")
            tv_url = f"https://www.tradingview.com/chart/?symbol=OKX%3A{urllib.parse.quote(sym_l)}USDT"
            okx_url = f"https://www.okx.com/trade-spot/{urllib.parse.quote(sym_l.lower())}-usdt"
            bybit_url = f"https://www.bybit.com/trade/spot/{urllib.parse.quote(sym_l)}/USDT"

            if is_pre:
                pm_px = float(item.get("premarket_px") or 0.0)
                pm_chg = float(item.get("chg_24h") or 0.0)
                pm_vol = float(item.get("vol_usdt") or 0.0)
                pm_col = "#10b981" if pm_chg >= 0 else "#ef4444"
                px_line = (
                    f'Pre-Market先行価格: <b>{fmt_usdt(pm_px)}</b> <span style="color:#fde047;">({fmt_jpy(pm_px, usdjpy)})</span> '
                    f'(<span style="color:{pm_col};font-weight:800;">{pm_chg:+.2f}% / 24h</span> ｜ 出来高 ${pm_vol / 1e6:,.2f}M)'
                    if pm_px > 0
                    else '現物取引ステータス: <b style="color:#fde047;">上場時刻まで注文板オープン待機中（Pre-Open）</b>'
                )
                kpi_right = (
                    f'<div style="font-size:8.5px;color:#fde047;font-weight:700;">PRE-MARKET</div>'
                    f'<div style="font-size:14px;font-weight:900;color:#f8fafc;">{fmt_usdt(pm_px)}</div>'
                    f'<div style="font-size:9px;color:#fde047;">{fmt_jpy(pm_px, usdjpy)}</div>'
                    if pm_px > 0
                    else '<div style="font-size:8.5px;color:#f59e0b;font-weight:800;">PRE-LISTING</div>'
                         '<div style="font-size:13px;font-weight:900;color:#fde047;">上場前待機</div>'
                         '<div style="font-size:8.8px;color:#94a3b8;">初値形成前</div>'
                )
                st.markdown(
                    f'<div class="rank-card" style="border-left-color:#f59e0b;background:linear-gradient(180deg,#17132b 0%,#070b14 100%)!important;">'
                    f'<div class="card-top-meta">'
                    f'<div>'
                    f'<span class="pill-badge" style="background:#f59e0b;color:#0f172a;border:none;font-weight:900;">PRE #{idx_l}</span>'
                    f'<span class="pill-badge" style="background:rgba(245,158,11,0.22);border-color:#f59e0b;color:#fde047;font-weight:900;">{html.escape(item["age_badge"])}</span>'
                    f'<span class="pill-badge" style="color:#38bdf8;font-weight:800;">{html.escape(ex_lbl)}</span>'
                    f'</div>'
                    f'<span style="font-size:9.8px;color:#fde047;font-family:\'JetBrains Mono\',monospace;font-weight:700;">上場予定: {html.escape(item["list_jst"])} JST</span>'
                    f'</div>'
                    f'<div class="card-hero-row">'
                    f'<div style="min-width:0;flex:1;">'
                    f'<div style="font-size:15.5px;font-weight:800;color:#f8fafc;">{sym_l}/USDT <span style="font-size:10.5px;color:#fde047;font-weight:700;">({html.escape(item["phase_lbl"])})</span></div>'
                    f'<div style="font-size:11px;color:#e2e8f0;margin-top:4px;font-family:\'JetBrains Mono\',monospace;">{px_line}</div>'
                    f'<div class="ext-link-row" style="margin-top:6px;">'
                    f'<a class="ext-link-pill" href="{okx_url}" target="_blank">⚡ OKX 上場待機板</a>'
                    f'<a class="ext-link-pill" href="{bybit_url}" target="_blank">🟡 Bybit 取引画面</a>'
                    f'<a class="ext-link-pill" href="{tv_url}" target="_blank">📈 TradingView</a>'
                    f'</div>'
                    f'</div>'
                    f'<div class="card-kpi-right">{kpi_right}</div>'
                    f'</div>'
                    f'</div>',
                    unsafe_allow_html=True,
                )
                continue

            c24 = float(item["chg_24h"])
            c24_col = "#10b981" if c24 >= 0 else "#ef4444"
            sl_pct = item.get("since_list_pct")
            sl_str = f"{sl_pct:+.2f}%" if sl_pct is not None else "-"
            sl_col = "#10b981" if (sl_pct is not None and sl_pct >= 0) else "#ef4444"
            ath_dd = item.get("ath_dd_pct")
            ath_str = f"{ath_dd:+.2f}%" if ath_dd is not None else "-"
            vol_u = float(item.get("vol_usdt") or 0.0)
            vol_jpy = vol_u * usdjpy

            ob_l = item.get("orderbook") or {}
            ob_badge = ""
            ob_detail = "実板データ取得範囲外（上位10銘柄のみ深度取得）"
            if ob_l.get("valid"):
                sp_p = float(ob_l.get("spread_pct", 0.0))
                imb_p = float(ob_l.get("imbalance_pct", 0.0))
                sp_col = "#ef4444" if sp_p >= 0.35 else ("#fde047" if sp_p >= 0.15 else "#10b981")
                ob_badge = f'<span class="pill-badge" style="color:{sp_col};">板SP {sp_p:.2f}%</span>'
                ob_detail = (
                    f"板不均衡=<b>{imb_p:+.1f}%</b> ｜ スプレッド=<b>{sp_p:.3f}%</b> ｜ "
                    f"買壁=<b>{fmt_usdt(ob_l.get('bid_wall_px', 0))}</b> (${ob_l.get('bid_wall_usd', 0) / 1e3:,.0f}k) ｜ "
                    f"売壁=<b>{fmt_usdt(ob_l.get('ask_wall_px', 0))}</b> (${ob_l.get('ask_wall_usd', 0) / 1e3:,.0f}k)"
                )

            drv_l = item.get("deriv") or {}
            drv_badge = ""
            drv_detail = "先物（SWAP/Perp）未上場または現物専売"
            if drv_l.get("valid"):
                fr_v = float(drv_l.get("funding_rate_pct", 0.0))
                oi_v = float(drv_l.get("oi_usd", 0.0))
                drv_badge = f'<span class="pill-badge" style="color:{drv_l.get("edge_color", "#38bdf8")};">先物あり FR {fr_v:+.3f}%</span>'
                drv_detail = f"先物建玉(OI)=<b>${oi_v:,.0f}</b> ｜ FR=<b>{fr_v:+.4f}%</b> ｜ {html.escape(drv_l.get('edge_label', ''))}"

            st.markdown(
                f'<div class="rank-card" style="border-left-color:{item["phase_col"]};">'
                f'<div class="card-top-meta">'
                f'<div>'
                f'<span class="pill-badge" style="background:#a855f7;color:#fff;border:none;font-weight:900;">NEW #{idx_l}</span>'
                f'<span class="pill-badge" style="color:#fde047;font-weight:800;">{html.escape(item["age_badge"])}</span>'
                f'<span class="pill-badge" style="color:{item["phase_col"]};font-weight:800;">{html.escape(item["phase_lbl"])}</span>'
                f'{ob_badge}{drv_badge}'
                f'</div>'
                f'<span style="font-size:9.8px;color:#94a3b8;font-family:\'JetBrains Mono\',monospace;">上場: {html.escape(item["list_jst"])} JST</span>'
                f'</div>'
                f'<div class="card-hero-row">'
                f'<div style="min-width:0;flex:1;">'
                f'<div style="font-size:15.5px;font-weight:800;color:#f8fafc;">{sym_l}/USDT <span style="font-size:10.5px;color:#94a3b8;font-weight:600;">({html.escape(ex_lbl)} 新規上場)</span></div>'
                f'<div style="font-size:11.2px;color:#e2e8f0;margin-top:3px;font-family:\'JetBrains Mono\',monospace;">現在値: <b>{fmt_usdt(item["curr_px"])}</b> <span style="color:#fde047;">({fmt_jpy(item["curr_px"], usdjpy)})</span> (<span style="color:{c24_col};font-weight:800;">{c24:+.2f}% / 24h</span>)</div>'
                f'</div>'
                f'<div class="card-kpi-right">'
                f'<div style="font-size:8.5px;color:#94a3b8;font-weight:700;">初日始値比</div>'
                f'<div style="font-size:14.5px;font-weight:900;color:{sl_col};">{sl_str}</div>'
                f'<div style="font-size:9px;color:#94a3b8;">ATH比 <b style="color:#fca5a5;">{ath_str}</b></div>'
                f'</div>'
                f'</div>'
                f'<div class="card-action-grid">'
                f'<div class="card-action-cell"><div class="card-action-lbl">① 上場初日始値</div><div class="card-action-val" style="color:#cbd5e1;">{fmt_usdt(item["init_open"])}</div></div>'
                f'<div class="card-action-cell"><div class="card-action-lbl">② 上場来高値(ATH)</div><div class="card-action-val" style="color:#fde047;">{fmt_usdt(item["ath_px"])}</div></div>'
                f'<div class="card-action-cell"><div class="card-action-lbl">③ 上場来安値(ATL)</div><div class="card-action-val" style="color:#38bdf8;">{fmt_usdt(item["atl_px"])}</div></div>'
                f'<div class="card-action-cell"><div class="card-action-lbl">④ 24h売買代金</div><div class="card-action-val" style="color:#10b981;">${vol_u / 1e6:,.2f}M<br><span style="font-size:8.5px;color:#94a3b8;">(¥{vol_jpy / 1e8:,.2f}億)</span></div></div>'
                f'</div>'
                f'<details class="quant-detail-drawer"><summary>📂 実板スプレッド・壁・先物需給・公式チャートリンクを展開</summary>'
                f'<div style="font-size:11px;color:#cbd5e1;margin-top:6px;line-height:1.62;">'
                f'<b>■ 実板オーダーブック:</b> {ob_detail}<br>'
                f'<b>■ 先物デリバティブ:</b> {drv_detail}<br>'
                f'<div class="ext-link-row">'
                f'<a class="ext-link-pill" href="{tv_url}" target="_blank">📈 TradingView</a>'
                f'<a class="ext-link-pill" href="{okx_url}" target="_blank">⚡ OKX 現物板</a>'
                f'</div></div></details>'
                f'</div>',
                unsafe_allow_html=True,
            )

            st.markdown('<div class="card-action-dock-marker"></div>', unsafe_allow_html=True)
            ib1, ib2, ib3, ib4 = st.columns(4)
            with ib1:
                if st.button("📊 ガイド・合議", key=f"btn_ipo_foc_{sym_l}", use_container_width=True, type="primary"):
                    with st.spinner(f"📡 {sym_l}/USDT を精密解析中..."):
                        btc_5m_tmp = fetch_crypto_5m_cached("BTC", 900)
                        full_it = analyze_crypto_symbol(
                            sym_l, style, usdjpy, btc_5m_tmp,
                            total_cap_jpy, risk_pct, active_boosts, all_news,
                            btc_regime=btc_regime, with_orderbook=True,
                        )
                    if full_it:
                        st.session_state["focused_crypto_item"] = full_it
                        st.session_state["scroll_top_trig"] = int(time.time() * 1000)
                        st.rerun()
                    else:
                        st.warning(f"⚠️ {sym_l} は上場直後のため解析に必要なローソク足本数がまだ不足しています。DEEP DIVEをお試しください。")
            with ib2:
                if st.button("🔥 DEEP DIVE", key=f"btn_ipo_dd_{sym_l}", use_container_width=True):
                    st.session_state["dd_target_symbol"] = sym_l
                    st.session_state["dd_target_style"] = get_style_spec(style)["pfx"]
                    st.session_state["navigation_page"] = "DEEP_DIVE"
                    st.session_state["scroll_top_trig"] = int(time.time() * 1000)
                    st.rerun()
            with ib3:
                wl = st.session_state["watchlist"]
                w_lbl = "✅ 監視中" if sym_l in wl else "⭐ 監視"
                if st.button(w_lbl, key=f"btn_ipo_wl_{sym_l}", use_container_width=True):
                    if sym_l in wl:
                        del wl[sym_l]
                    else:
                        btc_5m_tmp = fetch_crypto_5m_cached("BTC", 900)
                        full_it = analyze_crypto_symbol(
                            sym_l, style, usdjpy, btc_5m_tmp,
                            total_cap_jpy, risk_pct, active_boosts, all_news,
                            btc_regime=btc_regime, with_orderbook=False,
                        )
                        if full_it:
                            wl[sym_l] = full_it
                    save_watchlist(cu_active, wl)
                    st.rerun()
            with ib4:
                if st.button("📓 日誌", key=f"btn_ipo_jrn_{sym_l}", use_container_width=True):
                    c_px = float(item["curr_px"])
                    sl_est = round_crypto_px(c_px * 0.92)
                    tp_est = round_crypto_px(c_px * 1.16)
                    q_est = max(0.0001, (total_cap_jpy * (risk_pct / 100.0)) / max((c_px - sl_est) * usdjpy, 1.0))
                    jl = load_trade_journal(cu_active)
                    jl.insert(0, {
                        "id": hashlib.md5(f"{sym_l}_{time.time_ns()}".encode()).hexdigest()[:10],
                        "created_at": now_jst().strftime("%Y-%m-%d %H:%M"),
                        "symbol": sym_l,
                        "name": f"{sym_l} (New Listing)",
                        "style": get_style_spec(style)["pfx"],
                        "entry_usdt": c_px,
                        "tp_usdt": tp_est,
                        "sl_usdt": sl_est,
                        "qty": q_est,
                        "usdjpy": usdjpy,
                        "status": "OPEN",
                        "exit_usdt": None,
                        "pnl_jpy": 0.0,
                        "pnl_pct": 0.0,
                        "ai_feedback": "",
                    })
                    save_trade_journal(cu_active, jl)
                    st.toast(f"✅ 新規上場 {sym_l}/USDT をトレード日誌に記録しました")
    else:
        with st.spinner("📡 Bybit公式 新規上場・IEO・Launchpoolアナウンスを取得中..."):
            anns = fetch_crypto_ipo_announcements()

        if not anns:
            st.info("現在取得できる公式新規上場アナウンスはありません。")
            return

        for idx_a, ann in enumerate(anns):
            tk = ann.get("ticker", "")
            tags_html = "".join(f'<span class="pill-badge">{html.escape(t)}</span>' for t in ann.get("tags", []))
            st.markdown(
                f'<div class="rank-card" style="border-left-color:{ann["color"]};">'
                f'<div class="card-top-meta">'
                f'<div>'
                f'<span class="pill-badge" style="color:{ann["color"]};font-weight:900;">{html.escape(ann["category"])}</span>'
                f'<span class="pill-badge">{html.escape(ann["age_label"])}</span>'
                f'{tags_html}'
                f'</div>'
                f'<span style="font-size:9.8px;color:#94a3b8;font-family:\'JetBrains Mono\',monospace;">{html.escape(ann["pub_jst"])}</span>'
                f'</div>'
                f'<div style="font-size:14px;font-weight:800;margin-top:3px;">'
                f'<a href="{html.escape(ann["url"])}" target="_blank" style="color:#f8fafc;text-decoration:none;">{html.escape(ann["title"])} ↗</a>'
                f'</div>'
                f'<div style="font-size:11px;color:#94a3b8;margin-top:4px;line-height:1.5;">{html.escape(ann["desc"])}</div>'
                f'</div>',
                unsafe_allow_html=True,
            )
            if tk:
                ac1, ac2 = st.columns(2)
                if ac1.button(f"🔍 {tk} を詳細診断", key=f"btn_ann_diag_{idx_a}_{tk}", use_container_width=True):
                    with st.spinner(f"📡 {tk}/USDT を解析中..."):
                        btc_5m_tmp = fetch_crypto_5m_cached("BTC", 900)
                        found = analyze_crypto_symbol(
                            tk, style, usdjpy, btc_5m_tmp,
                            total_cap_jpy, risk_pct, active_boosts, all_news,
                            btc_regime=btc_regime, with_orderbook=True,
                        )
                    if found:
                        st.session_state["focused_crypto_item"] = found
                        st.session_state["scroll_top_trig"] = int(time.time() * 1000)
                        st.rerun()
                    else:
                        st.info(f"ℹ️ `{tk}` は上場前（Pre-Market / IEO募集段階）のため現物チャートの取引開始後に解析できます。")
                if ac2.button(f"🔥 {tk} DEEP DIVE", key=f"btn_ann_dd_{idx_a}_{tk}", use_container_width=True):
                    st.session_state["dd_target_symbol"] = tk
                    st.session_state["dd_target_style"] = get_style_spec(style)["pfx"]
                    st.session_state["navigation_page"] = "DEEP_DIVE"
                    st.session_state["scroll_top_trig"] = int(time.time() * 1000)
                    st.rerun()


# =========================================================================
# 6. 公式説明書ページ（クリプト用語＆アルゴリズム辞典 v4.5）
# =========================================================================
def render_crypto_manual_page():
    st.markdown('<div class="glass-header" style="border-left:4px solid #38bdf8;"><div style="font-size:18px;font-weight:800;color:#f8fafc;">📖 YAMASHISHI CRYPTO LAB v4.5 公式説明書・用語辞典</div><div style="font-size:11.5px;color:#94a3b8;margin-top:4px;">急騰急落リロック予測・BTCサーキットブレーカー・先物OI4象限・実板壁・クリプトIPOの実戦活用法を解説します。</div></div>', unsafe_allow_html=True)
    if st.button("⬅️ メイン画面に戻る", key="cman_back_top", use_container_width=True, type="primary"):
        st.session_state["navigation_page"] = "TOP"
        st.session_state["scroll_top_trig"] = int(time.time() * 1000)
        st.rerun()

    q_kw = st.text_input("🔍 用語検索 (例: IPO, 上場前, 新規上場, 急騰, リロック, BTC, OI, 4象限, 板壁, Grade, VWAP, 清算)", placeholder="キーワードで絞り込み...").strip().lower()
    sections = [
        ("🆕 暗号資産IPO（上場前カウントダウン・Pre-Market・新規上場トラッカー）", "OKX公式マスタのpreopen（上場前カウントダウン）とlive（新規上場）、およびBybit Pre-Market（PreLaunch先行取引）から100%実データで表示します。上場直後は初期エアドロップ・VC売りが集中するため、ATHから-45%以上の調整一巡後やVWAP定着後の押し目を狙うのが定石です。"),
        ("⚡ 急騰・急落リアルタイムリロック（Shock & Breakout Detector）", "直近15分の騰落率（Zスコア±2.2超または±1.8%超）や出来高急増（2.8倍超）を検知すると、従来の平時平均回帰モードを自動解除します。最新1分足価格を起点に指数減衰モメンタム曲線と直近清算マグネット帯への吸い寄せ（Magnet Pull）へ即座に切り替え、予測帯の幅も瞬間ボラに応じて拡張します。"),
        ("🛡️ BTCレジーム・サーキットブレーカー（RISK-ON / CAUTION / CRASH GUARD）", "暗号資産ではBTCが1時間で-1.8%超急落またはVWAPを大きく割り込むと、アルトコインの個別テクニカルが無効化され連鎖暴落します。CRASH GUARD発動時は全アルトのグレードを強制的にGrade-C（買い待機）へ引き下げ、推奨ロットを自動半減して資産を守ります。"),
        ("📊 先物需給4象限（価格変化 × 未決済建玉OI変化 × FR年率）", "価格とOI（未決済建玉）の組み合わせから資金の質を判定します。『価格↑×OI↑』は新規ロング流入の本物トレンド、『価格↑×OI↓』はショートカバー主体のため飛びつき警戒、『価格↓×OI↑』は新規ショート蓄積で底打ち反発時の特大スクイーズ燃料になります。"),
        ("🧱 実板オーダーブック解析（Orderbook Imbalance & 最強買壁/売壁）", "取引所の現物板（±1.5%圏内）から買い注文総額と売り注文総額の不均衡率を計算し、最も厚い買い壁（Support Wall）と売り壁（Resistance Wall）を特定します。売り壁の直下にTPを自動調整し、買い壁・清算狩り帯の外側にSLを逃がしてストップ狩りを回避します。"),
        ("🟢 Grade-A / B / C 執行品質グレード", "5つの定量条件（UTC当日VWAP＆日足MA25上・効率性ER・CLV資金フロー・出来高RVOL・上ヒゲ拒絶圧力）とBTCレジーム・WF検証結果から総合判定します。Grade-A（5/5）が最も押し目買いが機能しやすい状態です。"),
        ("🧲 推定清算帯（ATR適応型 Liquidation Magnet Zone）", "直近24時間のスイング高値・安値から、銘柄ごとのATRボラティリティに応じた強制ロスカット集中価格帯を動的計算します。下側の推定清算帯は下ヒゲ狩り後の絶好の現物2回目DCA指値候補になります。"),
        ("🛒 現物2段階DCA押し目買い ＆ +1.0R半分利確", "高値掴みを防ぐため、1回目（VWAP付近50%）＋2回目（推定清算帯/買壁付近50%）の分割指値買いと、+1.0R到達時の50%利確＋建値ロックを推奨しています。国内取引所を使う場合はスプレッドの広い「販売所」ではなく必ず「板取引（取引所）」を利用してください。"),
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

# 全画面遷移後にページ最上部から必ず表示させる強制スクロールJSを発火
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
        investment_style = st.selectbox("トレードスタイル", style_list, index=idx_st)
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

    with st.expander("💰 資金管理＆選抜フィルタ", expanded=False):
        total_capital_jpy = st.number_input("総投資資金 (円)", min_value=10000, max_value=1000000000, value=int(user_prefs.get("total_capital_jpy", 1000000)), step=50000)
        risk_tolerance_pct = st.slider("1トレード許容リスク (%)", 0.5, 5.0, float(user_prefs.get("risk_tolerance_pct", 2.0)), 0.5)
        survival_cut_pct = st.slider("選抜合格率 (%)", 40, 100, int(user_prefs.get("survival_cut_pct", 80)), 5)

    new_prefs = {
        "investment_style": investment_style,
        "active_boosts": sorted(list(ac_b)),
        "total_capital_jpy": int(total_capital_jpy),
        "risk_tolerance_pct": float(risk_tolerance_pct),
        "survival_cut_pct": int(survival_cut_pct)
    }
    if new_prefs != user_prefs:
        save_user_prefs(cu_active, new_prefs)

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
# 9. TOPメイン画面（CRYPTO LAB v4.5）
# =========================================================================
usdjpy, usdjpy_diff = fetch_usdjpy_rate()
fng = fetch_fear_and_greed()
all_news = fetch_crypto_news_feed("")
sess_info = get_crypto_session_regime()

with st.spinner("⚛️ 2段階高速スキャン・BTCレジーム・先物OI4象限・スタイル別WF検証を実行中..."):
    all_crypto_raw, scan_meta = scan_crypto_universe(
        investment_style, usdjpy, float(total_capital_jpy), float(risk_tolerance_pct), tuple(sorted(list(ac_b)))
    )

btc_regime = scan_meta.get("btc_regime") or compute_btc_market_regime(fetch_crypto_5m_cached("BTC", 900))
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

foc_item = st.session_state.get("focused_crypto_item")
if foc_item:
    f_sym = foc_item["symbol"]
    with st.spinner(f"📡 {f_sym}/USDT の実板オーダーブック壁・OI4象限・コンフルエンスを精密解析中..."):
        btc_5m_foc = fetch_crypto_5m_cached("BTC", 900)
        latest_match = analyze_crypto_symbol(
            f_sym, investment_style, usdjpy, btc_5m_foc,
            float(total_capital_jpy), float(risk_tolerance_pct), ac_b, all_news,
            btc_regime=btc_regime, with_orderbook=True
        ) or next((x for x in all_crypto_raw if x["symbol"] == f_sym), foc_item)
    st.markdown("### 🔵 暗号資産 詳細・実板壁・5名監査官合議フォーカス")
    render_crypto_card(latest_match, usdjpy, kp="foc", is_focused=True, btc_regime=btc_regime)
    st.stop()

sc1, sc2 = st.columns([3.8, 1.0])
in_q = sc1.text_input("ティッカー検索", placeholder="ティッカー入力 (例: BTC / SOL / PEPE / SUI / TAO)", label_visibility="collapsed")
if sc2.button("🔍 診断", use_container_width=True) and in_q.strip():
    q_sym = normalize_symbol(in_q)
    found = next((x for x in all_crypto_raw if x["symbol"] == q_sym), None)
    if not found:
        with st.spinner(f"📡 {q_sym}/USDT の3階層MTF＆実板データを解析中..."):
            btc_5m_tmp = fetch_crypto_5m_cached("BTC", 900)
            found = analyze_crypto_symbol(
                q_sym, investment_style, usdjpy, btc_5m_tmp,
                float(total_capital_jpy), float(risk_tolerance_pct), ac_b, all_news,
                btc_regime=btc_regime, with_orderbook=True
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
    "🆕 新規上場 / IEO",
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
        render_crypto_card(r, usdjpy, rank=idx, kp="top5", btc_regime=btc_regime)
elif sel_cat == "🆕 新規上場 / IEO":
    render_crypto_ipo_section(
        investment_style, usdjpy, float(total_capital_jpy), float(risk_tolerance_pct),
        ac_b, all_news, btc_regime
    )
elif sel_cat == "🔥 出来高＆モメンタムTOP10":
    for idx, r in enumerate(sorted(all_crypto, key=lambda x: x["rvol"] * 10 + x["diff"], reverse=True)[:10], 1):
        render_crypto_card(r, usdjpy, rank=idx, kp="mom", btc_regime=btc_regime)
elif sel_cat == "🏦 CLV資金フロー＆対BTC強気TOP10":
    for idx, r in enumerate(sorted(all_crypto, key=lambda x: x["ofi_z"] * 10 + x["rs_30m"], reverse=True)[:10], 1):
        render_crypto_card(r, usdjpy, rank=idx, kp="flow", btc_regime=btc_regime)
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
        render_crypto_card(latest_v, usdjpy, kp=f"wl_{sym_k}", btc_regime=btc_regime)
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
        render_crypto_card(r, usdjpy, rank=idx, kp=f"g_{tgt_g}", btc_regime=btc_regime)

st.markdown(
    '<div class="disclaimer-banner"><b>⚖️ 重要免責事項</b><br>'
    '本システム「YAMASHISHI CRYPTO LAB」は暗号資産の公開市場データ（OKX / Bybit / Yahoo Finance）および数理アルゴリズムに基づく研究シミュレーション・情報提供を目的としており、特定の暗号資産の売買推奨や投資助言を行うものではありません。暗号資産取引には価格変動・流動性・システムリスクが伴います。最終的な投資判断はご自身の責任にて行ってください。</div>',
    unsafe_allow_html=True
)
