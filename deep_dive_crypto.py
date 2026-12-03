import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import numpy as np
import math, re, html, json, time, datetime, urllib.parse
from concurrent.futures import ThreadPoolExecutor

from core_crypto import (
    now_jst, now_utc, normalize_symbol, resolve_crypto_metadata,
    round_crypto_px, fmt_usdt, fmt_jpy, fmt_dual_px, fmt_qty, get_crypto_session_regime,
    fetch_usdjpy_rate, fetch_fear_and_greed, fetch_crypto_derivatives_metrics,
    fetch_orderbook_depth, compute_key_levels, inject_force_scroll_top_js,
    fetch_crypto_5m_cached, fetch_crypto_1m_cached, fetch_crypto_15m_cached, fetch_crypto_1d_cached,
    fetch_crypto_news_feed, load_symbol_intel, sync_dd_to_shared,
    db_get, db_set, call_real_llm_api, load_gemini_cfg
)

CRYPTO_LEDGER_KEY = "crypto_dd_forecast_ledger_v4"


# =========================================================================
# 1. CSS（v22.2 プロ端末カラーシステム・引き算デザイン・スマホ横並び最適化）
# =========================================================================
def _inject_crypto_dd_css():
    font_links = '<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;600;800&family=JetBrains+Mono:wght@500;700;800&display=swap" media="print" onload="this.media=\'all\'">'
    css = (
        'html,body,.stApp,[data-testid="stAppViewContainer"],[data-testid="stHeader"]{background-color:#050811!important;color:#e2e8f0!important;}'
        '[data-stale="true"],[data-stale="false"]{opacity:1!important;transition:none!important;}'
        '[data-testid="stStatusWidget"]{display:none!important;}'
        'iframe{background-color:#050811!important;}'
        '.block-container{padding-top:0.50rem!important;padding-bottom:1.1rem!important;padding-left:0.60rem!important;padding-right:0.60rem!important;max-width:1440px!important;}'
        '.element-container{margin-bottom:0.20rem!important;}'
        '[data-testid="stHorizontalBlock"]{display:flex!important;flex-direction:row!important;flex-wrap:nowrap!important;align-items:center!important;gap:5px!important;width:100%!important;}'
        '[data-testid="stHorizontalBlock"]>[data-testid="stColumn"]{min-width:0!important;flex-shrink:1!important;}'
        '.dd-cmd-header{background:linear-gradient(135deg,#0b1120 0%,#0f172a 100%);border:1px solid rgba(56,189,248,.22);border-left:3.5px solid #38bdf8;border-radius:8px;padding:6px 10px;display:flex;flex-direction:column;justify-content:center;min-height:40px;box-sizing:border-box;}'
        '.dd-cmd-title{font-family:"JetBrains Mono",monospace;font-size:13.5px;font-weight:900;letter-spacing:.05em;color:#f8fafc;line-height:1.15;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}'
        '.dd-cmd-title span{color:#38bdf8;font-weight:800;margin-left:4px;}'
        '.dd-cmd-sub{font-size:8.8px;color:#64748b;margin-top:2px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}'
        'div[data-testid="stPopover"]>button{height:36px!important;min-height:36px!important;padding:0 8px!important;border-radius:8px!important;font-family:"JetBrains Mono",sans-serif!important;font-size:10.5px!important;font-weight:700!important;letter-spacing:.02em!important;background:#0b1120!important;color:#cbd5e1!important;border:1px solid rgba(148,163,184,.18)!important;box-shadow:none!important;transition:all .15s ease!important;white-space:nowrap!important;}'
        'div[data-testid="stPopover"]>button:hover{background:#111827!important;border-color:rgba(56,189,248,.48)!important;color:#f8fafc!important;}'
        'div[data-testid="stPopover"]>button svg{display:none!important;}'
        '.st-key-cdd_back_btn button[kind="secondary"]{height:36px!important;min-height:36px!important;padding:0 8px!important;border-radius:8px!important;font-family:"JetBrains Mono",sans-serif!important;font-size:10.5px!important;font-weight:800!important;letter-spacing:.02em!important;background:linear-gradient(135deg,rgba(14,165,233,.16),rgba(56,189,248,.08))!important;border:1px solid rgba(56,189,248,.48)!important;color:#38bdf8!important;box-shadow:none!important;transition:all .15s ease!important;white-space:nowrap!important;}'
        '.st-key-cdd_back_btn button[kind="secondary"]:hover{background:rgba(56,189,248,.24)!important;border-color:#38bdf8!important;color:#ffffff!important;}'
        '[data-testid="stToggle"]{background:#0b1120;border:1px solid rgba(148,163,184,.12);border-radius:7px;padding:0 6px!important;height:33px;display:flex;align-items:center;justify-content:center;box-sizing:border-box;}'
        '[data-testid="stToggle"] label{gap:4px!important;margin:0!important;align-items:center!important;}'
        '[data-testid="stToggle"] label p{font-family:"JetBrains Mono",sans-serif!important;font-size:9.6px!important;font-weight:700!important;color:#cbd5e1!important;white-space:nowrap!important;}'
        '[data-testid="stToggle"] input:checked + div{background-color:#0284c7!important;box-shadow:0 0 8px rgba(56,189,248,.45)!important;}'
        '[class*="st-key-cdd_main_sec_"]{background:#0b1120!important;border:1px solid rgba(148,163,184,.12)!important;border-radius:8px!important;padding:3px!important;margin:4px 0 6px 0!important;width:100%!important;box-sizing:border-box!important;}'
        '[class*="st-key-cdd_main_sec_"] [data-testid="stButtonGroup"]{width:100%!important;}'
        '[class*="st-key-cdd_main_sec_"] [data-testid="stButtonGroup"]:has(> button),[class*="st-key-cdd_main_sec_"] [data-testid="stButtonGroup"] :has(> button),[class*="st-key-cdd_main_sec_"] [role="radiogroup"]{display:grid!important;grid-template-columns:repeat(4,minmax(0,1fr))!important;gap:3px!important;width:100%!important;background:transparent!important;border:none!important;padding:0!important;}'
        '[class*="st-key-cdd_main_sec_"] button,[class*="st-key-cdd_main_sec_"] [data-testid="stRadio"] label{margin:0!important;height:31px!important;min-height:31px!important;min-width:0!important;width:100%!important;padding:0 2px!important;border-radius:6px!important;font-family:"JetBrains Mono",sans-serif!important;font-size:clamp(8.3px,2.35vw,10.5px)!important;font-weight:700!important;letter-spacing:-0.02em!important;white-space:nowrap!important;overflow:hidden!important;text-overflow:ellipsis!important;display:flex!important;align-items:center!important;justify-content:center!important;background:transparent!important;color:#94a3b8!important;border:1px solid transparent!important;cursor:pointer!important;transition:all .15s ease!important;box-sizing:border-box!important;}'
        '[class*="st-key-cdd_main_sec_"] [data-testid="stRadio"] label>div:first-child{display:none!important;}'
        '[class*="st-key-cdd_main_sec_"] button p,[class*="st-key-cdd_main_sec_"] button span,[class*="st-key-cdd_main_sec_"] [data-testid="stRadio"] label p{font-family:"JetBrains Mono",sans-serif!important;font-size:clamp(8.3px,2.35vw,10.5px)!important;font-weight:inherit!important;color:inherit!important;white-space:nowrap!important;overflow:hidden!important;text-overflow:ellipsis!important;margin:0!important;line-height:1!important;}'
        '[class*="st-key-cdd_main_sec_"] button[aria-pressed="true"],[class*="st-key-cdd_main_sec_"] button[kind="segmented_controlActive"],[class*="st-key-cdd_main_sec_"] button[data-testid*="Active"],[class*="st-key-cdd_main_sec_"] button[kind="primary"],[class*="st-key-cdd_main_sec_"] [data-testid="stRadio"] label:has(input:checked){background:linear-gradient(135deg,rgba(14,165,233,.22),rgba(56,189,248,.12))!important;border:1px solid rgba(56,189,248,.52)!important;color:#38bdf8!important;font-weight:800!important;box-shadow:0 0 10px rgba(56,189,248,.12)!important;}'
        '[class*="st-key-cdd_main_sec_"] [data-testid="stRadio"] label:has(input:checked) p{color:#38bdf8!important;font-weight:800!important;}'
        '.dd-sec-hdr{font-family:"JetBrains Mono",sans-serif;font-size:11px;font-weight:800;color:#e2e8f0;border-left:2px solid #38bdf8;padding-left:7px;margin:7px 0 4px 0;line-height:1.3;display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:4px;}'
        '[data-testid="stTextInput"] input,[data-testid="stSelectbox"]>div>div{background:#0b1120!important;border:1px solid rgba(148,163,184,.14)!important;border-radius:7px!important;min-height:33px!important;height:33px!important;font-family:"JetBrains Mono",monospace!important;font-size:11px!important;color:#f8fafc!important;padding-top:0!important;padding-bottom:0!important;}'
        '.pill-badge{display:inline-flex;align-items:center;gap:4px;font-family:"JetBrains Mono",monospace;font-size:8.8px;font-weight:700;padding:1px 5.5px;border-radius:4px;background:#111827;border:1px solid rgba(148,163,184,.10);color:#94a3b8;margin-right:4px;}'
        '.dd-led-dot{width:5px;height:5px;border-radius:50%;display:inline-block;flex-shrink:0;}'
        '.dd-macro-strip,.dd-status-strip,.dd-inst-ribbon,.dd-chip-ribbon{display:flex;flex-wrap:nowrap;overflow-x:auto;gap:4px;scrollbar-width:none;}'
        '.dd-macro-strip::-webkit-scrollbar,.dd-status-strip::-webkit-scrollbar,.dd-inst-ribbon::-webkit-scrollbar,.dd-chip-ribbon::-webkit-scrollbar,.dd-mtf-bar::-webkit-scrollbar{display:none;}'
        '.dd-macro-strip{padding:1px 0 2px 0;margin-bottom:2px;}'
        '.dd-macro-chip{flex-shrink:0;background:#0b1120;border:1px solid rgba(148,163,184,.09);border-radius:5px;padding:1.5px 6px;font-family:"JetBrains Mono",monospace;font-variant-numeric:tabular-nums;font-size:9.2px;display:inline-flex;align-items:center;gap:4px;}'
        '.dd-status-strip{padding:1px 0 2px 0;}'
        '.dd-st-pill{flex-shrink:0;font-size:9.2px;font-weight:700;padding:1.5px 6.5px;border-radius:5px;background:#0b1120;border:1px solid rgba(148,163,184,.09);color:#cbd5e1;display:inline-flex;align-items:center;gap:4px;font-variant-numeric:tabular-nums;}'
        '.dd-shock-banner{border-radius:6px;padding:4px 8px;margin:2px 0 4px 0;font-family:"JetBrains Mono",monospace;font-size:9.8px;font-weight:800;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:4px;}'
        '.dd-hero-card{background:#0b1120;border:1px solid rgba(148,163,184,.10);border-left:3px solid #38bdf8;border-radius:8px;padding:6px 9px;margin:2px 0 4px 0;}'
        '.dd-winrate-bar{display:grid;grid-template-columns:repeat(4,1fr);background:#111827;border:1px solid rgba(148,163,184,.08);border-radius:6px;padding:4px 0;margin-top:4px;text-align:center;}'
        '.dd-winrate-bar>div{padding:0 4px;border-right:1px solid rgba(148,163,184,.10);}'
        '.dd-winrate-bar>div:last-child{border-right:none;}'
        '.dd-metric-val{font-family:"JetBrains Mono",monospace;font-variant-numeric:tabular-nums;font-size:10.8px;font-weight:800;color:#f8fafc;margin-top:1px;}'
        '.dd-metric-lbl{font-size:8.4px;color:#64748b;font-weight:700;letter-spacing:.02em;}'
        '.dd-range-track{width:100%;height:3px;background:rgba(148,163,184,.12);border-radius:99px;position:relative;margin:2px 0 1px 0;}'
        '.dd-range-dot{width:7px;height:7px;background:#38bdf8;border:1.5px solid #050811;border-radius:50%;position:absolute;top:-2px;transform:translateX(-50%);}'
        '.dd-dock-wrap{background:#0b1120;border:1px solid rgba(148,163,184,.09);border-radius:8px;padding:6px 8px;margin:3px 0 5px 0;}'
        '.dd-dock-head{font-family:"JetBrains Mono",monospace;font-size:8.8px;font-weight:700;color:#64748b;letter-spacing:.05em;margin-bottom:4px;display:flex;justify-content:space-between;align-items:center;}'
        '.dd-dock-nav [data-testid="stRadio"]>div{display:grid!important;grid-template-columns:repeat(4,1fr)!important;gap:3px!important;background:#050811!important;padding:3px!important;border-radius:6px!important;border:1px solid rgba(148,163,184,.09)!important;width:100%!important;}'
        '.dd-dock-nav [data-testid="stRadio"] label{margin:0!important;padding:0!important;height:27px!important;min-height:27px!important;display:flex!important;align-items:center!important;justify-content:center!important;border-radius:5px!important;background:transparent!important;cursor:pointer!important;transition:all .15s ease!important;border:1px solid transparent!important;}'
        '.dd-dock-nav [data-testid="stRadio"] label>div:first-child{display:none!important;}'
        '.dd-dock-nav [data-testid="stRadio"] label p{font-family:"JetBrains Mono",sans-serif!important;font-size:10.8px!important;font-weight:700!important;color:#94a3b8!important;white-space:nowrap!important;margin:0!important;line-height:1!important;}'
        '.dd-dock-nav [data-testid="stRadio"] label:has(input:checked){background:rgba(56,189,248,.16)!important;border-color:rgba(56,189,248,.45)!important;}'
        '.dd-dock-nav [data-testid="stRadio"] label:has(input:checked) p{color:#38bdf8!important;font-weight:800!important;}'
        '.dd-fusion-cmd-card{background:#111827;border:1px solid rgba(148,163,184,.09);border-radius:8px;padding:7px 9px;margin-bottom:5px;font-variant-numeric:tabular-nums;}'
        '.dd-fusion-grid,.dd-pos-grid,.dd-ev-pulse-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:4px;margin-top:5px;}'
        '.dd-fusion-cell,.dd-pos-cell,.dd-ev-cell{background:#0b1120;border:1px solid rgba(148,163,184,.08);border-radius:5px;padding:4px 5px;}'
        '.dd-pos-hud{background:#111827;border:1px solid rgba(148,163,184,.10);border-left:3px solid #10b981;border-radius:8px;padding:7px 9px;margin:4px 0 5px 0;font-variant-numeric:tabular-nums;}'
        '.dd-pos-hud.loss{border-left-color:#ef4444;}'
        '.dd-ev-pulse{background:#111827;border:1px solid rgba(148,163,184,.10);border-left:3px solid #38bdf8;border-radius:8px;padding:6px 8px;margin:4px 0 5px 0;font-variant-numeric:tabular-nums;}'
        '.dd-canary-banner{background:#111827;border:1px solid rgba(148,163,184,.09);border-left:2.5px solid #10b981;border-radius:8px;padding:5px 8px;margin-bottom:5px;font-size:10.3px;line-height:1.45;color:#d1fae5;}'
        '.dd-canary-banner.bear{border-left-color:#ef4444;color:#fecaca;}'
        '.dd-cockpit-right .dd-dark-box,.dd-cockpit-right .dd-memo-box{padding:7px 9px;margin-bottom:6px;font-size:10.8px;line-height:1.52;}'
        '.dd-mtf-bar{display:flex;align-items:center;justify-content:space-between;flex-wrap:nowrap;overflow-x:auto;gap:4px;background:#111827;border:1px solid rgba(148,163,184,.09);border-radius:8px;padding:4px 7px;margin-bottom:5px;scrollbar-width:none;}'
        '.dd-mtf-pills{display:inline-flex;align-items:center;gap:4px;flex-shrink:0;}'
        '.dd-mtf-led{font-family:"JetBrains Mono",monospace;font-variant-numeric:tabular-nums;font-size:9.2px;font-weight:800;padding:1.5px 5.5px;border-radius:4px;border:1px solid rgba(148,163,184,.10);background:#0b1120;display:inline-flex;align-items:center;gap:4px;flex-shrink:0;}'
        '.dd-mtf-sum{font-family:"JetBrains Mono",monospace;font-size:9.2px;font-weight:800;padding:1.5px 6px;border-radius:4px;background:#0b1120;border:1px solid rgba(148,163,184,.10);flex-shrink:0;}'
        '.dd-inst-ribbon{gap:4px;padding:2px 0 4px 0;margin-bottom:4px;}'
        '.dd-inst-pill-card{flex:1 0 116px;background:#111827;border:1px solid rgba(148,163,184,.09);border-radius:8px;padding:4.5px 7px;text-align:left;}'
        '.dd-ladder-wrap{background:#0b1120;border:1px solid rgba(148,163,184,.09);border-radius:8px;padding:5px 7px;font-family:"JetBrains Mono",monospace;font-variant-numeric:tabular-nums;}'
        '.dd-lad-row{display:flex;align-items:center;justify-content:space-between;gap:8px;padding:2.5px 6px;border-radius:4px;font-size:10px;margin-bottom:2px;background:#111827;}'
        '.dd-lad-now{display:flex;align-items:center;justify-content:space-between;padding:4px 7px;margin:3px 0;border-radius:5px;background:#111827;border:1px solid rgba(56,189,248,.35);font-size:10.5px;font-weight:800;color:#fff;}'
        '.dd-lad-bar-bg{width:46px;height:3.5px;background:rgba(148,163,184,.14);border-radius:99px;overflow:hidden;flex-shrink:0;}'
        '.dd-breaking-ticker{display:flex;align-items:center;gap:6px;background:#111827;border:1px solid rgba(148,163,184,.10);border-left:2.5px solid #ef4444;border-radius:6px;padding:3px 8px;margin-bottom:4px;font-size:10.2px;color:#fecaca;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}'
        '.dd-breaking-ticker.bull{border-left-color:#10b981;color:#d1fae5;}'
        '.dd-sc-stack{display:grid;grid-template-columns:1fr;gap:6px;margin:5px 0 7px 0;}'
        '.dd-sc-card{background:#111827;border:1px solid rgba(148,163,184,.09);border-radius:8px;padding:7px 9px;display:flex;flex-direction:column;justify-content:space-between;}'
        '.dd-sc-top{display:flex;justify-content:space-between;align-items:flex-start;gap:8px;}'
        '.dd-sc-price{font-family:"JetBrains Mono",monospace;font-variant-numeric:tabular-nums;font-size:13.5px;font-weight:800;color:#f8fafc;line-height:1.15;}'
        '.dd-sc-pct{font-family:"JetBrains Mono",monospace;font-variant-numeric:tabular-nums;font-size:10.2px;font-weight:700;margin-top:2px;}'
        '.dd-sc-bar-bg{width:100%;height:3px;background:rgba(148,163,184,.12);border-radius:99px;margin-top:5px;overflow:hidden;}'
        '.dd-sc-bar-fill{height:100%;border-radius:99px;transition:width .3s ease;}'
        '.dd-chart-footer-card{background:#0b1120;border:1px solid rgba(148,163,184,.09);border-radius:8px;padding:6px 9px;margin:4px 0 5px 0;}'
        '.dd-cf-sec{padding:4px 0;border-bottom:1px solid rgba(148,163,184,.08);}'
        '.dd-cf-sec:first-child{padding-top:0;}'
        '.dd-cf-sec:last-child{padding-bottom:0;border-bottom:none;}'
        '.dd-3way-row{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:6px;font-family:"JetBrains Mono",monospace;font-variant-numeric:tabular-nums;font-size:10px;}'
        '.dd-trans-banner{font-size:10.2px;font-weight:700;line-height:1.4;padding:3px 6px;border-radius:4px;margin-bottom:4px;background:#111827;color:#e2e8f0;}'
        '.dd-trans-banner.exp-up{color:#d1fae5;}'
        '.dd-trans-banner.exp-down{color:#fecaca;}'
        '.dd-chip-ribbon{gap:4px;padding:1px 0;}'
        '.dd-leg-pill{flex-shrink:0;display:inline-flex;align-items:center;gap:4px;background:#111827;border:1px solid rgba(148,163,184,.09);border-radius:4px;padding:1.5px 6px;font-size:9px;font-weight:700;color:#94a3b8;}'
        '.dd-legend-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:5px;}'
        '.dd-leg-card{background:#111827;border:1px solid rgba(148,163,184,.09);border-radius:6px;padding:5px 7px;display:flex;flex-direction:column;gap:2px;}'
        '.dd-leg-head{display:flex;align-items:center;gap:6px;font-size:9.8px;font-weight:800;color:#f8fafc;}'
        '.dd-leg-desc{font-size:9px;color:#64748b;line-height:1.3;}'
        '.dd-prob-stack{display:flex;width:100%;height:5px;border-radius:99px;overflow:hidden;background:#050811;margin:4px 0 4px 0;border:1px solid rgba(148,163,184,.09);}'
        '.dd-prob-legend{display:grid;grid-template-columns:repeat(4,1fr);gap:4px;font-family:"JetBrains Mono",monospace;font-variant-numeric:tabular-nums;font-size:9.2px;text-align:center;}'
        '.dd-dark-box{background:#0b1120;border:1px solid rgba(148,163,184,.09);padding:8px 10px;border-radius:8px;margin-bottom:7px;font-size:11px;line-height:1.58;color:#cbd5e1;}'
        '.dd-warn-box{background:#111827;border:1px solid rgba(148,163,184,.10);border-left:3px solid #ef4444;padding:7px 10px;border-radius:8px;margin-bottom:6px;font-size:11px;line-height:1.55;color:#fecaca;}'
        '.dd-quant-box{background:#111827;border:1px solid rgba(148,163,184,.10);border-left:3px solid #10b981;padding:7px 10px;border-radius:8px;margin-bottom:6px;font-size:11px;line-height:1.55;color:#d1fae5;}'
        '.dd-guide-box{background:#111827;border:1px solid rgba(148,163,184,.10);border-left:3px solid #38bdf8;padding:8px 10px;border-radius:8px;font-size:10.8px;line-height:1.6;color:#e0f2fe;}'
        '.dd-memo-box{background:#0b1120;border:1px solid rgba(148,163,184,.09);padding:9px 11px;border-radius:8px;margin-bottom:8px;font-size:11.3px;line-height:1.68;color:#f1f5f9;}'
        '.dd-ev-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:4px;margin-top:6px;}'
        'iframe[height="0"]{display:none!important;height:0!important;margin:0!important;padding:0!important;}'
        '@media (min-width:768px){.dd-sc-stack{grid-template-columns:repeat(3,1fr);}}'
        '@media (max-width:640px){'
        '[data-testid="stHorizontalBlock"]:has([data-testid="stNumberInput"]),[data-testid="stHorizontalBlock"]:has([data-testid="stSlider"]){flex-wrap:wrap!important;}'
        '[data-testid="stHorizontalBlock"]:has([data-testid="stNumberInput"])>[data-testid="stColumn"],[data-testid="stHorizontalBlock"]:has([data-testid="stSlider"])>[data-testid="stColumn"]{flex:1 1 calc(50% - 4px)!important;min-width:calc(50% - 4px)!important;}'
        '.dd-fusion-grid,.dd-pos-grid,.dd-ev-pulse-grid,.dd-winrate-bar,.dd-legend-grid,.dd-prob-legend{grid-template-columns:repeat(2,1fr);}'
        '}'
    )
    st.markdown(f'<div id="page_top_anchor"></div>{font_links}<style>{css}</style>', unsafe_allow_html=True)


# =========================================================================
# 2. 非定常モンテカルロ・コピーバー・時計・非破壊パッチ・デクラッター
# =========================================================================
def _run_vectorized_mc_crypto(
    curr_px: float,
    tp_px: float,
    sl_px: float,
    bull_trig: float,
    bear_trig: float,
    rem_sigma_pct: float,
    rem_drift_pct: float,
    step_sigmas: list = None,
    n_steps: int = 36,
    n_paths: int = 500,
) -> dict:
    """UTC時間帯別の非定常ボラティリティ曲線＋t分布(df=3.5)＋Jump成分を用いたモンテカルロ"""
    if curr_px <= 0:
        return {"valid": False, "tb_tp_prob": 50.0, "tp_touch_prob": 50.0, "sl_touch_prob": 50.0, "p_bull": 25.0, "p_range": 45.0, "p_fade": 10.0, "p_bear": 20.0}

    n_rem = max(4, min(int(n_steps), 96))
    rng = np.random.default_rng(42)
    z_t = rng.standard_t(3.5, size=(n_paths, n_rem)) / math.sqrt(3.5 / 1.5)
    jump_mask = rng.random((n_paths, n_rem)) < 0.025
    jump_dir = np.where(rng.random((n_paths, n_rem)) < 0.5, 1.0, -1.0)
    z_t = z_t + np.where(jump_mask, jump_dir * 2.2, 0.0)

    if isinstance(step_sigmas, list) and len(step_sigmas) >= 2:
        raw_arr = np.array([max(float(x), 0.0006) for x in step_sigmas[:n_rem]], dtype=float)
        if len(raw_arr) < n_rem:
            raw_arr = np.pad(raw_arr, (0, n_rem - len(raw_arr)), mode="edge")
        norm_f = max(rem_sigma_pct, 0.004) / max(float(np.sqrt(np.sum(raw_arr ** 2))), 1e-6)
        sig_vec = np.clip(raw_arr * norm_f, 0.0005, 0.06)[None, :]
    else:
        sig_vec = max(rem_sigma_pct / math.sqrt(n_rem), 0.0006)

    w_decay = np.exp(-np.arange(n_rem, dtype=float) / max(n_rem * 0.45, 1.0))
    w_decay = w_decay / max(float(np.sum(w_decay)), 1e-6)
    mu_vec = (rem_drift_pct * w_decay)[None, :]

    rets = np.clip(mu_vec + sig_vec * z_t, -0.22, 0.22)
    paths = curr_px * np.cumprod(1.0 + rets, axis=1)

    if curr_px <= sl_px:
        tb_tp_prob, tp_touch_prob, sl_touch_prob = 0.0, 1.0, 99.0
    elif curr_px >= tp_px:
        tb_tp_prob, tp_touch_prob, sl_touch_prob = 99.0, 99.0, 1.0
    else:
        hit_tp = paths >= tp_px
        hit_sl = paths <= sl_px
        any_tp = np.any(hit_tp, axis=1)
        any_sl = np.any(hit_sl, axis=1)
        first_tp = np.where(any_tp, np.argmax(hit_tp, axis=1), n_rem + 1)
        first_sl = np.where(any_sl, np.argmax(hit_sl, axis=1), n_rem + 1)
        tb_wins = any_tp & (first_tp < first_sl)
        tb_tp_prob = round(float(np.clip(np.mean(tb_wins) * 100.0, 1.0, 99.0)), 1)
        tp_touch_prob = round(float(np.clip(np.mean(any_tp) * 100.0, 1.0, 99.0)), 1)
        sl_touch_prob = round(float(np.clip(np.mean(any_sl) * 100.0, 1.0, 99.0)), 1)

    end_px = paths[:, -1]
    hit_bull = np.any(paths >= bull_trig, axis=1) if bull_trig > 0 else np.zeros(n_paths, dtype=bool)
    hit_bear = np.any(paths <= bear_trig, axis=1) if bear_trig > 0 else np.zeros(n_paths, dtype=bool)
    first_b = np.where(hit_bull, np.argmax(paths >= bull_trig, axis=1), n_rem + 1)
    first_br = np.where(hit_bear, np.argmax(paths <= bear_trig, axis=1), n_rem + 1)

    is_bull_path = hit_bull & (first_b <= first_br) & (end_px >= curr_px * 0.998)
    is_bear_path = hit_bear & (first_br < first_b) & (end_px <= curr_px * 1.002)
    is_fade_path = (hit_bull & (end_px < curr_px * 0.996)) | (hit_bear & (end_px > curr_px * 1.004))

    pb = round(float(np.clip(np.mean(is_bull_path) * 100.0, 1.0, 96.0)), 1)
    pbr = round(float(np.clip(np.mean(is_bear_path) * 100.0, 1.0, 96.0)), 1)
    pf = round(float(np.clip(np.mean(is_fade_path) * 100.0, 1.0, 96.0)), 1)
    pr = round(max(1.0, 100.0 - pb - pbr - pf), 1)
    return {
        "valid": True,
        "tb_tp_prob": tb_tp_prob,
        "tp_touch_prob": tp_touch_prob,
        "sl_touch_prob": sl_touch_prob,
        "p_bull": pb,
        "p_range": pr,
        "p_fade": pf,
        "p_bear": pbr,
    }


def _declutter_pulse_points(pulse_pts: list, slots: list) -> list:
    if not pulse_pts or not slots:
        return pulse_pts
    smap, n_tot = {sl: i for i, sl in enumerate(slots)}, len(slots)

    def _sidx(pt):
        v = pt.get("value")
        return smap.get(str(v[0]), n_tot // 2) if (isinstance(v, (list, tuple)) and len(v) >= 1) else n_tot // 2

    non_now = [_sidx(pt) for pt in pulse_pts if str(pt.get("name", "")) != "NOW"]
    indexed = sorted(
        [(i, _sidx(pt), json.loads(json.dumps(pt))) for i, pt in enumerate(pulse_pts)],
        key=lambda x: (x[1], 0 if str(x[2].get("name", "")) != "NOW" else 1),
    )
    last_s, last_top, cmap = None, True, {}
    for orig_i, si, pt in indexed:
        nm = str(pt.get("name", ""))
        lbl = pt.get("label") if isinstance(pt.get("label"), dict) else {}
        lbl.update({
            "align": "left" if si <= 4 else ("right" if si >= n_tot - 5 else "center"),
            "distance": 5,
            "backgroundColor": "rgba(5,8,17,0.88)",
            "padding": [1, 4],
            "borderRadius": 3,
        })
        if nm == "NOW":
            pt["symbolSize"] = 8
            if any(abs(si - oi) <= 2 for oi in non_now):
                lbl["show"] = False
                pt["label"] = lbl
                cmap[orig_i] = pt
                continue
        else:
            pt["symbolSize"] = 6
        lbl["show"] = True
        if nm == "押目":
            lbl["position"], last_top = "bottom", False
        elif nm == "高値":
            lbl["position"], last_top = "top", True
        elif last_s is not None and abs(si - last_s) <= 8:
            last_top = not last_top
            lbl["position"] = "top" if last_top else "bottom"
        else:
            lbl["position"], last_top = "top", True
        pt["label"] = lbl
        last_s = si
        cmap[orig_i] = pt
    return [cmap[i] for i in range(len(pulse_pts))]


def _render_copy_toolbar(items: list, height: int = 34):
    if not items:
        return
    btns = []
    for idx, it in enumerate(items):
        lbl = html.escape(str(it.get("label", "")))
        disp = html.escape(str(it.get("disp", it.get("val", ""))))
        raw_v = json.dumps(str(it.get("val", "")))
        col = html.escape(str(it.get("color", "#38bdf8")))
        btns.append(
            f'<button class="cp-btn" id="cpb_{idx}" onclick=\'doCopy("cpb_{idx}", {raw_v})\' '
            f'style="border-color:rgba(148,163,184,0.16);color:{col};">'
            f'<span style="display:inline-block;width:5px;height:5px;border-radius:50%;background:{col};margin-right:4px;"></span>'
            f'{lbl}: <b>{disp}</b></button>'
        )
    html_code = f"""<!DOCTYPE html><html><head><meta charset="UTF-8"><style>
      html,body{{width:100%;margin:0;padding:0;background:#050811;font-family:'JetBrains Mono',monospace;font-variant-numeric:tabular-nums;}}
      .bar{{display:flex;align-items:center;gap:4px;overflow-x:auto;scrollbar-width:none;padding:1px 0;}}
      .bar::-webkit-scrollbar{{display:none;}}
      .cp-btn{{flex-shrink:0;background:#111827;border:1px solid;border-radius:5px;padding:3.5px 7px;font-size:9.8px;font-family:'JetBrains Mono',monospace;cursor:pointer;line-height:1.2;white-space:nowrap;display:inline-flex;align-items:center;}}
      .cp-btn b{{color:#f8fafc;margin-left:2px;}}
      .cp-btn.copied{{background:rgba(16,185,129,.20)!important;border-color:#10b981!important;color:#6ee7b7!important;font-weight:800;}}
    </style></head><body><div class="bar">{"".join(btns)}</div><script>
      function doCopy(btnId, textVal) {{
        var btn = document.getElementById(btnId);
        function markDone() {{
          if (!btn) return;
          var origHtml = btn.innerHTML;
          btn.classList.add('copied');
          btn.textContent = '✓ ' + textVal;
          setTimeout(function() {{ btn.classList.remove('copied'); btn.innerHTML = origHtml; }}, 1100);
        }}
        if (navigator.clipboard && navigator.clipboard.writeText) {{
          navigator.clipboard.writeText(textVal).then(markDone).catch(function() {{ fallbackCopy(textVal, markDone); }});
        }} else {{ fallbackCopy(textVal, markDone); }}
      }}
      function fallbackCopy(txt, cb) {{
        try {{
          var ta = document.createElement('textarea');
          ta.value = txt; ta.style.position = 'fixed'; ta.style.opacity = '0';
          document.body.appendChild(ta); ta.focus(); ta.select();
          document.execCommand('copy'); document.body.removeChild(ta); cb();
        }} catch (e) {{}}
      }}
    </script></body></html>"""
    components.html(html_code, height=height)


def _render_live_clock(sync_interval: int = 15, active: bool = True, data_src: str = "OKX/Bybit"):
    dot_col, st_lbl, b_col, l_col = ("#10b981", "LIVE SYNC", "rgba(16,185,129,.22)", "#6ee7b7") if active else ("#64748b", "STATIC HOLD", "rgba(148,163,184,.12)", "#94a3b8")
    r_html = f'{html.escape(data_src)} | PATCH <span id="cd" class="cnt">{sync_interval}s</span>' if active else f'{html.escape(data_src)} | <span>手動同期</span>'
    components.html(f"""<!DOCTYPE html><html><head><meta charset="UTF-8"><style>html,body{{width:100%;margin:0;padding:0;background:#050811;font-family:'JetBrains Mono',monospace;font-variant-numeric:tabular-nums;}}.bar{{height:22px;box-sizing:border-box;display:flex;justify-content:space-between;align-items:center;background:#0b1120;border:1px solid {b_col};border-radius:6px;padding:0 8px;font-size:9.2px;color:#e2e8f0;}}.dot{{width:5px;height:5px;background:{dot_col};border-radius:50%;display:inline-block;margin-right:5px;}}.left{{display:flex;align-items:center;color:{l_col};font-weight:700;}}.right{{color:#64748b;font-size:8.8px;}}.cnt{{color:#38bdf8;font-weight:700;}}</style></head><body><div class="bar"><div class="left"><span class="dot"></span>{st_lbl} <span id="clk" style="margin-left:6px;color:#f8fafc;">--:--:--</span> JST</div><div class="right">{r_html}</div></div><script>var rem={sync_interval},act={'true' if active else 'false'};window.addEventListener('message',function(ev){{try{{if(ev&&ev.data&&ev.data.type==='DD_CLOCK_RESET'){{rem=Number(ev.data.interval)||15;var cd=document.getElementById('cd');if(cd&&act)cd.textContent=rem+'s';}}}}catch(e){{}}}});function tick(){{var n=new Date(),j=new Date(n.getTime()+(n.getTimezoneOffset()+540)*60000);document.getElementById('clk').textContent=String(j.getHours()).padStart(2,'0')+':'+String(j.getMinutes()).padStart(2,'0')+':'+String(j.getSeconds()).padStart(2,'0');if(act){{var cd=document.getElementById('cd');if(cd)cd.textContent=rem+'s';rem=rem>1?rem-1:{sync_interval};}}}}tick();setInterval(tick,1000);</script></body></html>""", height=22)


def _dispatch_live_patch(chart_key: str, patch_payload: dict):
    msg_obj = {
        "type": "DD_LIVE_PATCH",
        "chartKey": re.sub(r"[^A-Za-z0-9_\-]", "_", str(chart_key or "cdd_default")),
        "payload": patch_payload,
    }
    msg_json = json.dumps(msg_obj, ensure_ascii=False)
    html_bridge = f"""<!DOCTYPE html><html><head><meta charset="UTF-8"><style>html,body{{margin:0;padding:0;background:#050811;overflow:hidden;}}</style></head><body><script>
      (function() {{
        var msg = {msg_json};
        var clkResetMsg = {{ type: 'DD_CLOCK_RESET', interval: 15 }};
        try {{
          var pDoc = window.parent.document;
          var frames = pDoc.querySelectorAll('iframe');
          for (var i = 0; i < frames.length; i++) {{
            if (frames[i].contentWindow && frames[i].contentWindow !== window) {{
              frames[i].contentWindow.postMessage(msg, '*');
              frames[i].contentWindow.postMessage(clkResetMsg, '*');
            }}
          }}
          var domUpd = (msg.payload && msg.payload.dom_updates) ? msg.payload.dom_updates : null;
          if (domUpd) {{
            Object.keys(domUpd).forEach(function(elId) {{
              var el = pDoc.getElementById(elId);
              if (!el) return;
              var spec = domUpd[elId];
              if (spec && typeof spec === 'object') {{
                if (spec.text !== undefined) el.textContent = spec.text;
                if (spec.color) el.style.color = spec.color;
                if (spec.borderColor) el.style.borderLeftColor = spec.borderColor;
                if (spec.width !== undefined) el.style.width = spec.width;
                if (spec.display !== undefined) el.style.display = spec.display;
                if (spec.html !== undefined) el.innerHTML = spec.html;
                if (spec.className !== undefined) el.className = spec.className;
              }}
            }});
          }}
        }} catch (e) {{}}
      }})();
    </script></body></html>"""
    components.html(html_bridge, height=0)


# =========================================================================
# 3. ECharts 描画エンジン（v22.2 0msオーバーレイ・物理再生成FS・OKX/Bybit WS融合）
# =========================================================================
def _render_crypto_echarts(
    option_dict: dict,
    height: int = 420,
    chart_key: str = "cdd_default",
    symbol: str = "BTC",
    is_1m_mode: bool = False,
    usdjpy: float = 150.0,
    pos_ctx: dict = None,
    alert_ctx: dict = None,
    is_dual_grid: bool = True,
    enable_ws: bool = True,
    band_bounds: dict = None,
    overlay_catalog: dict = None,
):
    opt_json = json.dumps(option_dict, ensure_ascii=False)
    safe_ck = re.sub(r"[^A-Za-z0-9_\-]", "_", str(chart_key or "cdd_default"))
    sym_u = normalize_symbol(symbol)
    whale_th = 200000.0 if sym_u in ("BTC", "ETH") else 50000.0
    pos_ctx_js = json.dumps(pos_ctx if isinstance(pos_ctx, dict) else {"active": False}, ensure_ascii=False)
    alert_ctx_js = json.dumps(alert_ctx if isinstance(alert_ctx, dict) else {}, ensure_ascii=False)
    band_js = json.dumps(band_bounds if isinstance(band_bounds, dict) else {"hi": 0.0, "lo": 0.0}, ensure_ascii=False)
    has_ovl_cat = isinstance(overlay_catalog, dict) and bool(overlay_catalog.get("chips"))
    ovl_cat_js = json.dumps(overlay_catalog if has_ovl_cat else {}, ensure_ascii=False)
    has_ovl_js = "true" if has_ovl_cat else "false"

    top_bar_html = ""
    if enable_ws:
        top_bar_html = (
            '<div id="top-bar">'
            '<div id="ws-live-badge" style="display:inline-flex;align-items:center;background:#111827;border:1px solid rgba(56,189,248,.35);border-radius:4px;padding:1px 5px;font-family:\'JetBrains Mono\',monospace;font-variant-numeric:tabular-nums;font-size:9px;flex-shrink:0;">WS接続中</div>'
            '<div id="hud-line">👆 タップ / ホバーで精密数値表示</div>'
            '<div id="ctrl-bar">'
            '<button id="snd-btn" onclick="toggleSound()" title="価格到達・クジラ音声アラート切替">🔇 音声OFF</button>'
            '<button id="rst-btn" onclick="resetZoom()" title="拡大ズームを初期状態へリセット">↺</button>'
            '<button id="fs-btn" onclick="toggleFS()" title="スマホ横向きフル大画面">⛶ 横拡大</button>'
            '</div></div>'
        )

    ovl_bar_html = '<div id="ovl-chip-bar"></div>' if has_ovl_cat else ""
    extra_h = (28 if has_ovl_cat else 0) + 2

    ws_script = ""
    if enable_ws:
        ws_script = f"""
      var SYM = {json.dumps(sym_u)};
      var OKX_INST = SYM + '-USDT';
      var BYBIT_SYM = SYM + 'USDT';
      var WHALE_TH = {whale_th};
      var IS_1M_MODE = {'true' if is_1m_mode else 'false'};
      var USDJPY = {float(usdjpy or 150.0)};
      var POS_CTX = {pos_ctx_js};
      var ALERT_CTX = {alert_ctx_js};
      var BAND_BOUNDS = {band_js};
      var latestPx = null;
      var prevTickPx = null;
      var tick1mAnchorPx = null;
      var tick1mAnchorTs = Date.now();
      var liveCvdDelta = 0.0;
      var whaleBanner = '';
      var whaleExpireTs = 0;
      var shockFlashBanner = '';
      var shockFlashExpireTs = 0;
      var dirty = false;
      var soundEnabled = false;
      try {{ soundEnabled = (sessionStorage.getItem('cdd_sound_enabled') === '1'); }} catch (e) {{}}
      var audioCtx = null;
      var lastAlertTs = {{}};

      function ensureAudioCtx() {{
        try {{
          if (!audioCtx) {{
            var AC = window.AudioContext || window.webkitAudioContext;
            if (AC) audioCtx = new AC();
          }}
          if (audioCtx && audioCtx.state === 'suspended') audioCtx.resume();
        }} catch (e) {{}}
      }}
      document.addEventListener('pointerdown', function() {{ if (soundEnabled) ensureAudioCtx(); }}, {{ passive: true }});

      function playBeep(freq, durMs, oscType) {{
        if (!soundEnabled) return;
        try {{
          ensureAudioCtx();
          if (!audioCtx) return;
          var osc = audioCtx.createOscillator(), gain = audioCtx.createGain();
          osc.type = oscType || 'sine';
          osc.frequency.setValueAtTime(freq || 880, audioCtx.currentTime);
          gain.gain.setValueAtTime(0.14, audioCtx.currentTime);
          gain.gain.exponentialRampToValueAtTime(0.001, audioCtx.currentTime + (durMs || 140) / 1000.0);
          osc.connect(gain); gain.connect(audioCtx.destination);
          osc.start(); osc.stop(audioCtx.currentTime + (durMs || 140) / 1000.0);
        }} catch (e) {{}}
      }}

      function speakAlert(txt) {{
        if (!soundEnabled || !txt) return;
        try {{
          if ('speechSynthesis' in window) {{
            window.speechSynthesis.cancel();
            var u = new SpeechSynthesisUtterance(txt);
            u.lang = 'ja-JP'; u.rate = 1.15;
            window.speechSynthesis.speak(u);
          }}
        }} catch (e) {{}}
      }}

      function fireCooldownedAlert(key, freq, durMs, oscType, speechText) {{
        var now = Date.now();
        if (lastAlertTs[key] && (now - lastAlertTs[key]) < 45000) return;
        lastAlertTs[key] = now;
        playBeep(freq, durMs, oscType);
        speakAlert(speechText);
      }}

      function checkPriceAlerts(px) {{
        if (!px || px <= 0) return;
        if (tick1mAnchorPx === null) {{
          tick1mAnchorPx = px;
          tick1mAnchorTs = Date.now();
        }} else if ((Date.now() - tick1mAnchorTs) >= 60000) {{
          tick1mAnchorPx = px;
          tick1mAnchorTs = Date.now();
        }}
        var chg1m = Math.abs((px - tick1mAnchorPx) / Math.max(tick1mAnchorPx, 1e-12));
        var bHi = Number(BAND_BOUNDS.hi || 0), bLo = Number(BAND_BOUNDS.lo || 0);
        if (chg1m >= 0.008 || (bHi > 0 && px > bHi) || (bLo > 0 && px < bLo)) {{
          shockFlashBanner = '<span style="color:#fde047;font-weight:900;">⚡ 急変検知・次回パッチで軌道再計算</span>';
          shockFlashExpireTs = Date.now() + 14000;
        }}
        if (!soundEnabled || !ALERT_CTX) return;
        var elo = Number(ALERT_CTX.entry_lo || 0), ehi = Number(ALERT_CTX.entry_hi || 0);
        var hr = Number(ALERT_CTX.half_r || 0), tp = Number(ALERT_CTX.tp || 0), sl = Number(ALERT_CTX.sl || 0);
        if (elo > 0 && ehi >= elo && px >= elo && px <= ehi) fireCooldownedAlert('ENTRY', 660, 140, 'sine', SYM + '、エントリーゾーン到達');
        if (hr > 0 && px >= hr) fireCooldownedAlert('HALFR', 980, 150, 'triangle', 'プラス1R到達、半分利確ラインです');
        if (tp > 0 && px >= tp) fireCooldownedAlert('TP', 1175, 200, 'sine', '利確目標到達');
        if (sl > 0 && px <= sl * 1.002) fireCooldownedAlert('SL', 320, 260, 'sawtooth', '損切りライン警戒');
      }}

      function applySoundBtn() {{
        var sb = document.getElementById('snd-btn');
        if (!sb) return;
        sb.textContent = soundEnabled ? '🔊 音声ON(WS)' : '🔇 音声OFF';
        sb.style.borderColor = soundEnabled ? '#10b981' : 'rgba(148,163,184,0.28)';
        sb.style.color = soundEnabled ? '#6ee7b7' : '#94a3b8';
        sb.style.background = soundEnabled ? 'rgba(16,185,129,0.20)' : '#111827';
      }}

      function toggleSound() {{
        soundEnabled = !soundEnabled;
        try {{ sessionStorage.setItem('cdd_sound_enabled', soundEnabled ? '1' : '0'); }} catch (e) {{}}
        applySoundBtn();
        if (soundEnabled) playBeep(880, 90, 'sine');
      }}
      applySoundBtn();

      function buildPosSnippet(pxVal) {{
        if (!POS_CTX || !POS_CTX.active || !pxVal || pxVal <= 0) return '';
        var ep = Number(POS_CTX.entry || 0), qty = Number(POS_CTX.qty || 0), sl = Number(POS_CTX.sl || 0);
        if (ep <= 0 || qty <= 0) return '';
        var pnlJpy = (pxVal - ep) * qty * USDJPY;
        var ru = Math.max(Math.abs(ep - sl), pxVal * 0.002);
        var rm = (pxVal - ep) / ru;
        var pCol = pnlJpy >= 0 ? '#10b981' : '#ef4444';
        var pSgn = pnlJpy >= 0 ? '+' : '-';
        return ' &nbsp;|&nbsp; <span style="color:#fde047;font-weight:800;">POS:</span> <b style="color:' + pCol + ';">' + pSgn + '¥' + Math.round(Math.abs(pnlJpy)).toLocaleString() + ' (' + (rm >= 0 ? '+' : '') + rm.toFixed(2) + 'R)</b>';
      }}

      function fmtNowPill(pxVal) {{
        return 'NOW ' + fmtPx(pxVal);
      }}

      function updateNowMarkLineInSeries(seriesArr, pxVal) {{
        if (!Array.isArray(seriesArr) || !pxVal || pxVal <= 0) return null;
        var out = [];
        for (var i = 0; i < seriesArr.length; i++) {{
          var s = seriesArr[i];
          if (s && s.markLine && Array.isArray(s.markLine.data)) {{
            var changed = false;
            var nextMlData = s.markLine.data.map(function(item) {{
              if (item && item.name === 'NOW_LINE') {{
                changed = true;
                var cp = Object.assign({{}}, item);
                cp.yAxis = pxVal;
                if (cp.label) cp.label = Object.assign({{}}, cp.label, {{ formatter: fmtNowPill(pxVal) }});
                return cp;
              }}
              return item;
            }});
            if (changed) out.push({{ id: s.id || s.name, name: s.name, type: s.type, markLine: {{ data: nextMlData }} }});
          }}
        }}
        return out;
      }}

      function syncCatalogWithPatch(seriesMap, endLabelMap, lineStyleMap, pxNow) {{
        if (!HAS_OVL || !OVL_CAT) return;
        if (pxNow > 0) OVL_CAT.curr_px = pxNow;
        function patchSeriesList(arr) {{
          if (!Array.isArray(arr)) return;
          for (var i = 0; i < arr.length; i++) {{
            var s = arr[i];
            if (!s) continue;
            var sn = s.name;
            if (seriesMap && Object.prototype.hasOwnProperty.call(seriesMap, sn)) {{
              var nd = seriesMap[sn];
              if (latestPx !== null && latestPx > 0 && Array.isArray(nd)) {{
                if (!IS_1M_MODE && sn === '当日実測') {{
                  nd = nd.slice();
                  for (var j = nd.length - 1; j >= 0; j--) {{
                    if (nd[j] !== null && nd[j] !== undefined) {{ nd[j] = latestPx; break; }}
                  }}
                }} else if (IS_1M_MODE && sn === '1分足') {{
                  var k1m = nd.length - 11;
                  if (k1m >= 0 && Array.isArray(nd[k1m]) && nd[k1m][0] !== '-') {{
                    nd = nd.slice();
                    var b1m = nd[k1m].slice();
                    b1m[1] = latestPx;
                    var lo1m = Number(b1m[2]), hi1m = Number(b1m[3]);
                    if (!isNaN(lo1m)) b1m[2] = Math.min(lo1m, latestPx);
                    if (!isNaN(hi1m)) b1m[3] = Math.max(hi1m, latestPx);
                    nd[k1m] = b1m;
                  }}
                }}
              }}
              s.data = nd;
            }}
            if (endLabelMap && Object.prototype.hasOwnProperty.call(endLabelMap, sn)) {{
              var elSpec = endLabelMap[sn];
              s.endLabel = (typeof elSpec === 'object' && elSpec !== null) ? Object.assign({{}}, s.endLabel || {{}}, elSpec) : Object.assign({{}}, s.endLabel || {{}}, {{ formatter: elSpec }});
            }}
            if (lineStyleMap && Object.prototype.hasOwnProperty.call(lineStyleMap, sn) && typeof lineStyleMap[sn] === 'object') {{
              s.lineStyle = Object.assign({{}}, s.lineStyle || {{}}, lineStyleMap[sn]);
            }}
          }}
        }}
        if (OVL_CAT.base) {{
          patchSeriesList(OVL_CAT.base.series);
          if (pxNow > 0 && Array.isArray(OVL_CAT.base.markLines)) {{
            for (var m = 0; m < OVL_CAT.base.markLines.length; m++) {{
              var ml = OVL_CAT.base.markLines[m];
              if (ml && ml.name === 'NOW_LINE') {{
                ml.yAxis = pxNow;
                if (ml.label) ml.label.formatter = fmtNowPill(pxNow);
              }}
            }}
          }}
        }}
        if (OVL_CAT.layers) {{
          Object.keys(OVL_CAT.layers).forEach(function(lid) {{
            if (OVL_CAT.layers[lid] && Array.isArray(OVL_CAT.layers[lid].series)) {{
              patchSeriesList(OVL_CAT.layers[lid].series);
            }}
          }});
        }}
      }}

      window.addEventListener('message', function(ev) {{
        try {{
          var d = ev.data;
          if (!d || d.type !== 'DD_LIVE_PATCH' || d.chartKey !== CHART_KEY) return;
          liveCvdDelta = 0.0;
          var p = d.payload || {{}};
          if (p.pos_ctx) POS_CTX = p.pos_ctx;
          if (p.alert_ctx) ALERT_CTX = p.alert_ctx;
          if (p.band_bounds) BAND_BOUNDS = p.band_bounds;
          var pxNow = (latestPx !== null && latestPx > 0) ? latestPx : Number(p.curr_px || 0);
          var sMap = p.series_map || {{}}, elMap = p.end_labels || {{}}, lsMap = p.line_styles || {{}};
          syncCatalogWithPatch(sMap, elMap, lsMap, pxNow);

          if (!chart) return;
          var curOpt = chart.getOption();
          if (!curOpt || !Array.isArray(curOpt.series)) return;

          var patchMap = {{}};
          function mergePatchObj(sObj, extra) {{
            var key = String(sObj.id || sObj.name);
            if (!patchMap[key]) patchMap[key] = {{ id: key, name: sObj.name, type: sObj.type }};
            Object.assign(patchMap[key], extra);
          }}

          for (var i = 0; i < curOpt.series.length; i++) {{
            var s = curOpt.series[i];
            var sName = s.name;
            var hasDataUpd = Object.prototype.hasOwnProperty.call(sMap, sName);
            var hasElUpd = Object.prototype.hasOwnProperty.call(elMap, sName);
            var hasLsUpd = Object.prototype.hasOwnProperty.call(lsMap, sName);
            if (hasDataUpd || hasElUpd || hasLsUpd) {{
              var extraObj = {{}};
              if (hasDataUpd) {{
                var nd = Array.isArray(sMap[sName]) ? sMap[sName].slice() : sMap[sName];
                if (latestPx !== null && latestPx > 0 && Array.isArray(nd)) {{
                  if (!IS_1M_MODE && sName === '当日実測') {{
                    for (var j = nd.length - 1; j >= 0; j--) {{
                      if (nd[j] !== null && nd[j] !== undefined) {{ nd[j] = latestPx; break; }}
                    }}
                  }} else if (IS_1M_MODE && sName === '1分足') {{
                    var k1m = nd.length - 11;
                    if (k1m >= 0 && Array.isArray(nd[k1m]) && nd[k1m][0] !== '-') {{
                      var b1m = nd[k1m].slice();
                      b1m[1] = latestPx;
                      if (!isNaN(Number(b1m[2]))) b1m[2] = Math.min(Number(b1m[2]), latestPx);
                      if (!isNaN(Number(b1m[3]))) b1m[3] = Math.max(Number(b1m[3]), latestPx);
                      nd[k1m] = b1m;
                    }}
                  }}
                }}
                extraObj.data = nd;
              }}
              if (hasElUpd) {{
                var elSpec = elMap[sName];
                extraObj.endLabel = (typeof elSpec === 'object' && elSpec !== null) ? elSpec : {{ formatter: elSpec }};
              }}
              if (hasLsUpd && typeof lsMap[sName] === 'object') {{
                extraObj.lineStyle = lsMap[sName];
              }}
              mergePatchObj(s, extraObj);
            }}
          }}

          if (pxNow > 0) {{
            var mlPatches = updateNowMarkLineInSeries(curOpt.series, pxNow);
            if (mlPatches && mlPatches.length > 0) {{
              for (var mIdx = 0; mIdx < mlPatches.length; mIdx++) {{
                var mp = mlPatches[mIdx];
                var mpKey = String(mp.id || mp.name);
                if (patchMap[mpKey]) patchMap[mpKey].markLine = mp.markLine;
                else patchMap[mpKey] = mp;
              }}
            }}
          }}

          var patchSeries = Object.keys(patchMap).map(function(k) {{ return patchMap[k]; }});
          var optPatch = {{}};
          if (patchSeries.length > 0) optPatch.series = patchSeries;
          if (Array.isArray(p.x_times) && p.x_times.length > 0) {{
            optPatch.xAxis = [{{ data: p.x_times }}, {{ data: p.x_times }}];
            if (Array.isArray(baseOpt.xAxis)) {{
              baseOpt.xAxis[0].data = p.x_times;
              if (baseOpt.xAxis[1]) baseOpt.xAxis[1].data = p.x_times;
            }}
          }}
          if (Object.keys(optPatch).length > 0) chart.setOption(optPatch, {{ notMerge: false, lazyUpdate: true }});
        }} catch (e) {{}}
      }});

      var ws = null;
      var wsMode = 'OKX';
      function connectOkxWS() {{
        wsMode = 'OKX';
        var badge = document.getElementById('ws-live-badge');
        try {{
          if (ws) {{ ws.onclose = null; try {{ ws.close(); }} catch (e) {{}} }}
          ws = new WebSocket('wss://ws.okx.com:8443/ws/v5/public');
        }} catch (err) {{
          connectBybitWS();
          return;
        }}
        ws.onopen = function() {{
          if (badge) badge.innerHTML = '<span style="color:#10b981;font-weight:800;">● OKX WS</span>&nbsp;<span style="color:#94a3b8;">' + OKX_INST + '</span>';
          ws.send(JSON.stringify({{ op: 'subscribe', args: [{{ channel: 'tickers', instId: OKX_INST }}, {{ channel: 'trades', instId: OKX_INST }}] }}));
        }};
        ws.onmessage = function(evt) {{
          if (document.hidden) return;
          try {{
            var msg = JSON.parse(evt.data);
            if (msg && msg.event === 'error') {{
              ws.onclose = null;
              try {{ ws.close(); }} catch (e) {{}}
              connectBybitWS();
              return;
            }}
            var ch = msg && msg.arg ? msg.arg.channel : '';
            if (ch === 'tickers' && Array.isArray(msg.data) && msg.data.length > 0) {{
              var px = Number(msg.data[0].last);
              if (!isNaN(px) && px > 0) {{
                if (latestPx !== null) prevTickPx = latestPx;
                latestPx = px;
                dirty = true;
              }}
            }} else if (ch === 'trades' && Array.isArray(msg.data)) {{
              for (var k = 0; k < msg.data.length; k++) {{
                var tr = msg.data[k];
                var tpx = Number(tr.px), tsz = Number(tr.sz), side = String(tr.side || '');
                if (!isNaN(tpx) && !isNaN(tsz) && tpx > 0 && tsz > 0) {{
                  if (latestPx !== null) prevTickPx = latestPx;
                  latestPx = tpx;
                  var usdVal = tpx * tsz;
                  liveCvdDelta += (side === 'buy' ? tsz : -tsz);
                  if (usdVal >= WHALE_TH) {{
                    var kStr = '$' + Math.round(usdVal / 1000) + 'k';
                    whaleBanner = (side === 'buy' ? '<span style="color:#10b981;font-weight:900;">🐋 WHALE BUY ' + kStr + '</span>' : '<span style="color:#ef4444;font-weight:900;">🐋 WHALE SELL ' + kStr + '</span>');
                    whaleExpireTs = Date.now() + 12000;
                    fireCooldownedAlert('WHALE_' + side, side === 'buy' ? 1046 : 392, 180, 'triangle', (side === 'buy' ? 'クジラ大口買い、' : 'クジラ大口売り、') + Math.round(usdVal / 1000) + '千ドル検知');
                  }}
                  dirty = true;
                }}
              }}
            }}
          }} catch (e) {{}}
        }};
        ws.onclose = function() {{
          if (wsMode === 'OKX') setTimeout(connectOkxWS, 3000);
        }};
      }}

      function connectBybitWS() {{
        wsMode = 'BYBIT';
        var badge = document.getElementById('ws-live-badge');
        try {{
          if (ws) {{ ws.onclose = null; try {{ ws.close(); }} catch (e) {{}} }}
          ws = new WebSocket('wss://stream.bybit.com/v5/public/spot');
        }} catch (err) {{
          if (badge) badge.innerHTML = '<span style="color:#f59e0b;">15sパッチ稼働中</span>';
          return;
        }}
        ws.onopen = function() {{
          if (badge) badge.innerHTML = '<span style="color:#38bdf8;font-weight:800;">● BYBIT WS</span>&nbsp;<span style="color:#94a3b8;">' + BYBIT_SYM + '</span>';
          ws.send(JSON.stringify({{ op: 'subscribe', args: ['tickers.' + BYBIT_SYM, 'publicTrade.' + BYBIT_SYM] }}));
        }};
        ws.onmessage = function(evt) {{
          if (document.hidden) return;
          try {{
            var msg = JSON.parse(evt.data);
            var topic = String(msg.topic || '');
            if (topic.indexOf('tickers.') === 0 && msg.data && msg.data.lastPrice) {{
              var px = Number(msg.data.lastPrice);
              if (!isNaN(px) && px > 0) {{
                if (latestPx !== null) prevTickPx = latestPx;
                latestPx = px;
                dirty = true;
              }}
            }} else if (topic.indexOf('publicTrade.') === 0 && Array.isArray(msg.data)) {{
              for (var k = 0; k < msg.data.length; k++) {{
                var tr = msg.data[k];
                var tpx = Number(tr.p), tsz = Number(tr.v), side = String(tr.S || '').toLowerCase();
                if (!isNaN(tpx) && !isNaN(tsz) && tpx > 0 && tsz > 0) {{
                  if (latestPx !== null) prevTickPx = latestPx;
                  latestPx = tpx;
                  var usdVal = tpx * tsz;
                  liveCvdDelta += (side === 'buy' ? tsz : -tsz);
                  if (usdVal >= WHALE_TH) {{
                    var kStr = '$' + Math.round(usdVal / 1000) + 'k';
                    whaleBanner = (side === 'buy' ? '<span style="color:#10b981;font-weight:900;">🐋 WHALE BUY ' + kStr + '</span>' : '<span style="color:#ef4444;font-weight:900;">🐋 WHALE SELL ' + kStr + '</span>');
                    whaleExpireTs = Date.now() + 12000;
                    fireCooldownedAlert('WHALE_' + side, side === 'buy' ? 1046 : 392, 180, 'triangle', (side === 'buy' ? 'クジラ大口買い、' : 'クジラ大口売り、') + Math.round(usdVal / 1000) + '千ドル検知');
                  }}
                  dirty = true;
                }}
              }}
            }}
          }} catch (e) {{}}
        }};
        ws.onclose = function() {{
          setTimeout(connectBybitWS, 3500);
        }};
      }}

      setInterval(function() {{
        if (document.hidden || !dirty || latestPx === null) return;
        dirty = false;
        requestAnimationFrame(function() {{
          checkPriceAlerts(latestPx);
          var tCol = (prevTickPx !== null && latestPx > prevTickPx) ? '#10b981' : ((prevTickPx !== null && latestPx < prevTickPx) ? '#ef4444' : '#38bdf8');
          var tArr = (prevTickPx !== null && latestPx > prevTickPx) ? '▲' : ((prevTickPx !== null && latestPx < prevTickPx) ? '▼' : '');
          var badge = document.getElementById('ws-live-badge');
          if (badge) badge.innerHTML = '<span style="color:#10b981;font-weight:800;">● ' + wsMode + '</span>&nbsp;<b style="color:' + tCol + ';">' + fmtPx(latestPx) + tArr + '</b>';
          var hudEl = document.getElementById('hud-line');
          if (hudEl && !isUserHovering) {{
            var wSnip = (Date.now() < whaleExpireTs && whaleBanner) ? (' &nbsp;|&nbsp; ' + whaleBanner) : '';
            var sSnip = (Date.now() < shockFlashExpireTs && shockFlashBanner) ? (' &nbsp;|&nbsp; ' + shockFlashBanner) : '';
            hudEl.innerHTML = '<span style="color:#10b981;font-weight:800;">● LIVE</span> ' + SYM + ': <b style="color:' + tCol + ';">' + fmtPx(latestPx) + ' ' + tArr + '</b>' + sSnip + wSnip + buildPosSnippet(latestPx);
          }}

          if (!chart) return;
          var curOpt = chart.getOption();
          if (!curOpt || !Array.isArray(curOpt.series)) return;

          var wsPatchMap = {{}};
          function mergeWsPatch(sObj, extra) {{
            var key = String(sObj.id || sObj.name);
            if (!wsPatchMap[key]) wsPatchMap[key] = {{ id: key, name: sObj.name, type: sObj.type }};
            Object.assign(wsPatchMap[key], extra);
          }}

          var lastIdxA = -1;
          for (var i = 0; i < curOpt.series.length; i++) {{
            var s = curOpt.series[i];
            if (!IS_1M_MODE && s.name === '当日実測' && Array.isArray(s.data)) {{
              for (var j = s.data.length - 1; j >= 0; j--) {{
                if (s.data[j] !== null && s.data[j] !== undefined) {{ s.data[j] = latestPx; lastIdxA = j; break; }}
              }}
              if (lastIdxA >= 0) mergeWsPatch(s, {{ data: s.data }});
            }} else if (!IS_1M_MODE && s.name === '重要点' && Array.isArray(s.data)) {{
              var changedPt = false;
              for (var pIdx = 0; pIdx < s.data.length; pIdx++) {{
                var pt = s.data[pIdx];
                if (pt && pt.name === 'NOW' && Array.isArray(pt.value) && pt.value.length >= 2) {{
                  pt.value[1] = latestPx;
                  changedPt = true;
                }}
              }}
              if (changedPt) mergeWsPatch(s, {{ data: s.data }});
            }} else if (IS_1M_MODE && s.name === '1分足' && Array.isArray(s.data)) {{
              var k = s.data.length - 11;
              if (k >= 0 && Array.isArray(s.data[k]) && s.data[k][0] !== '-') {{
                var bar = s.data[k];
                bar[1] = latestPx;
                if (!isNaN(Number(bar[2]))) bar[2] = Math.min(Number(bar[2]), latestPx);
                if (!isNaN(Number(bar[3]))) bar[3] = Math.max(Number(bar[3]), latestPx);
                mergeWsPatch(s, {{ data: s.data }});
              }}
            }} else if (liveCvdDelta !== 0.0 && s.name === '疑似CVD' && Array.isArray(s.data)) {{
              for (var cIdx = s.data.length - 1; cIdx >= 0; cIdx--) {{
                if (s.data[cIdx] !== null && s.data[cIdx] !== undefined) {{
                  s.data[cIdx] = Number(s.data[cIdx]) + liveCvdDelta;
                  liveCvdDelta = 0.0;
                  mergeWsPatch(s, {{ data: s.data }});
                  break;
                }}
              }}
            }}
          }}

          if (!IS_1M_MODE && lastIdxA >= 0) {{
            for (var bIdx = 0; bIdx < curOpt.series.length; bIdx++) {{
              var bs = curOpt.series[bIdx];
              if ((bs.name === '上昇分岐' || bs.name === '横ばい分岐' || bs.name === '下落分岐') && Array.isArray(bs.data)) {{
                if (bs.data[lastIdxA] !== null && bs.data[lastIdxA] !== undefined) {{
                  bs.data[lastIdxA] = latestPx;
                  mergeWsPatch(bs, {{ data: bs.data }});
                }}
              }}
            }}
          }} else if (IS_1M_MODE) {{
            for (var bIdx1 = 0; bIdx1 < curOpt.series.length; bIdx1++) {{
              var bs1 = curOpt.series[bIdx1];
              var k1 = Array.isArray(bs1.data) ? (bs1.data.length - 11) : -1;
              if ((bs1.name === '上昇分岐' || bs1.name === '横ばい分岐' || bs1.name === '下落分岐') && k1 >= 0) {{
                if (bs1.data[k1] !== null && bs1.data[k1] !== undefined) {{
                  bs1.data[k1] = latestPx;
                  mergeWsPatch(bs1, {{ data: bs1.data }});
                }}
              }}
            }}
          }}

          var mlWsPatches = updateNowMarkLineInSeries(curOpt.series, latestPx);
          if (mlWsPatches && mlWsPatches.length > 0) {{
            for (var mw = 0; mw < mlWsPatches.length; mw++) {{
              var mpw = mlWsPatches[mw];
              var mpwKey = String(mpw.id || mpw.name);
              if (wsPatchMap[mpwKey]) wsPatchMap[mpwKey].markLine = mpw.markLine;
              else wsPatchMap[mpwKey] = mpw;
            }}
          }}

          var updList = Object.keys(wsPatchMap).map(function(k) {{ return wsPatchMap[k]; }});
          if (updList.length > 0) chart.setOption({{ series: updList }}, {{ notMerge: false, lazyUpdate: true }});
        }});
      }}, 350);

      connectOkxWS();
      window.addEventListener('beforeunload', function() {{
        if (ws) {{ ws.onclose = null; try {{ ws.close(); }} catch (e) {{}} }}
      }});
        """

    html_code = f"""<!DOCTYPE html><html><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0">
    <script src="https://cdn.jsdelivr.net/npm/echarts@5.4.3/dist/echarts.min.js"></script>
    <style>html,body{{width:100%;height:100%;margin:0;padding:0;background:#050811;overflow:hidden;}}#wrap{{display:flex;flex-direction:column;width:100%;height:100%;background:#050811;overflow:hidden;}}#wrap.force-landscape{{position:fixed!important;top:0!important;left:100vw!important;transform:rotate(90deg)!important;transform-origin:top left!important;z-index:999999!important;}}#top-bar{{height:26px;min-height:26px;max-height:26px;background:#0b1120;border-bottom:1px solid rgba(148,163,184,.10);display:flex;align-items:center;justify-content:space-between;gap:5px;padding:0 6px;box-sizing:border-box;flex-shrink:0;}}#hud-line{{flex:1;min-width:0;font-family:'JetBrains Mono',monospace;font-variant-numeric:tabular-nums;font-size:9.5px;color:#94a3b8;white-space:nowrap;overflow-x:auto;scrollbar-width:none;}}#hud-line::-webkit-scrollbar{{display:none;}}#hud-line b{{color:#f8fafc;}}#ctrl-bar{{display:inline-flex;align-items:center;gap:4px;flex-shrink:0;}}#snd-btn,#rst-btn,#fs-btn{{background:#111827;color:#7dd3fc;border:1px solid rgba(56,189,248,.32);border-radius:4px;padding:1.5px 6px;font-size:9px;font-weight:700;cursor:pointer;font-family:'JetBrains Mono',sans-serif;line-height:1.2;}}#snd-btn{{border-color:rgba(148,163,184,.28);color:#94a3b8;}}#rst-btn{{padding:1.5px 5px;color:#cbd5e1;}}#rst-btn:active,#fs-btn:active{{background:rgba(56,189,248,.22);}}#ovl-chip-bar{{height:28px;min-height:28px;max-height:28px;background:#050811;border-bottom:1px solid rgba(148,163,184,.08);display:flex;align-items:center;gap:4px;padding:2px 4px;box-sizing:border-box;overflow-x:auto;scrollbar-width:none;flex-shrink:0;}}#ovl-chip-bar::-webkit-scrollbar{{display:none;}}.ovl-chip{{flex-shrink:0;height:22px;padding:0 7px;border-radius:5px;font-family:'JetBrains Mono',sans-serif;font-size:9px;font-weight:700;background:#0b1120;color:#94a3b8;border:1px solid rgba(148,163,184,.16);cursor:pointer;white-space:nowrap;line-height:1;display:inline-flex;align-items:center;user-select:none;-webkit-tap-highlight-color:transparent;}}.ovl-chip.on{{background:rgba(56,189,248,.18);border-color:rgba(56,189,248,.55);color:#7dd3fc;font-weight:800;}}.ovl-chip.empty{{opacity:0.55;}}.ovl-chip:active{{transform:scale(0.97);}}#c{{flex:1;min-height:0;width:100%;background:#050811;}}</style>
    </head><body><div id="wrap">{top_bar_html}{ovl_bar_html}<div id="c"></div></div><script>
      var CHART_KEY = {json.dumps(safe_ck)};
      var STORAGE_KEY = 'cdd_dz_' + CHART_KEY;
      var IS_DUAL = {'true' if is_dual_grid else 'false'};
      var ENABLE_WS = {'true' if enable_ws else 'false'};
      var HAS_OVL = {has_ovl_js};
      var OVL_CAT = {ovl_cat_js};
      var isUserHovering = false;
      var osOrientationLocked = false;
      var wakeLockSentinel = null;
      var fsVerifyTimer = null;

      function fmtPx(v) {{
        var n = Number(v);
        if (isNaN(n)) return '-';
        var a = Math.abs(n);
        if (a >= 1000) return '$' + n.toLocaleString(undefined, {{minimumFractionDigits:2, maximumFractionDigits:2}});
        if (a >= 1) return '$' + n.toFixed(3);
        if (a >= 0.01) return '$' + n.toFixed(4);
        if (a >= 0.0001) return '$' + n.toFixed(6);
        return '$' + n.toPrecision(5);
      }}

      function fmtCompact(v) {{
        var n = Number(v);
        if (isNaN(n)) return v;
        var a = Math.abs(n), s = n < 0 ? '-' : '';
        if (a >= 1e9) return s + (a / 1e9).toFixed(1) + 'B';
        if (a >= 1e6) return s + (a / 1e6).toFixed(1) + 'M';
        if (a >= 1e3) return s + Math.round(a / 1e3) + 'K';
        return Math.round(n).toString();
      }}

      var el = document.getElementById('c'), wrap = document.getElementById('wrap'), btn = document.getElementById('fs-btn'), ovlBarEl = document.getElementById('ovl-chip-bar');
      var baseOpt = {opt_json};
      if (baseOpt.legend && baseOpt.legend.show !== false) {{
        Object.assign(baseOpt.legend, {{ type: 'scroll', top: 2, left: 6, right: 8, pageIconColor: '#7dd3fc', pageIconInactiveColor: '#475569', pageTextStyle: {{ color: '#94a3b8', fontSize: 9 }} }});
      }}
      if (IS_DUAL && Array.isArray(baseOpt.yAxis) && baseOpt.yAxis.length >= 3) {{
        baseOpt.yAxis[2].axisLabel = Object.assign({{}}, baseOpt.yAxis[2].axisLabel || {{}}, {{ formatter: fmtCompact }});
      }}

      function applyHudTooltip(targetOpt) {{
        if (!ENABLE_WS) return;
        targetOpt.tooltip = {{
          trigger: 'axis', confine: true, backgroundColor: 'transparent', borderWidth: 0, padding: 0,
          extraCssText: 'display:none !important;pointer-events:none !important;',
          axisPointer: {{ type: 'cross', lineStyle: {{ color: 'rgba(56,189,248,0.5)', type: 'dashed', width: 1 }}, crossStyle: {{ color: 'rgba(56,189,248,0.32)' }}, label: {{ backgroundColor: '#0b1120', borderColor: '#38bdf8', borderWidth: 1, fontSize: 9 }} }},
          formatter: function(params) {{
            var hudEl = document.getElementById('hud-line');
            if (!params || !params.length || !hudEl) return '';
            var parts = ['<span style="color:#7dd3fc;font-weight:800;">' + params[0].axisValue + '</span>'];
            var sm = {{'当日実測':'実測','ライブ修正':'ライブ','朝ロック':'ロック','VWAP':'VWAP','上昇分岐':'▲上','横ばい分岐':'▶横','下落分岐':'▼下','9EMA':'9EMA','20EMA':'20EMA'}};
            for (var i = 0; i < params.length; i++) {{
              var p = params[i];
              if (p.seriesName === '1分足' && Array.isArray(p.value) && p.value.length >= 5) {{
                var o = Number(p.value[1]), c = Number(p.value[2]), l = Number(p.value[3]), h = Number(p.value[4]);
                if (!isNaN(o)) parts.push('始:<b>' + fmtPx(o) + '</b> 高:<b>' + fmtPx(h) + '</b> 安:<b>' + fmtPx(l) + '</b> 終:<b>' + fmtPx(c) + '</b>');
              }} else if (sm[p.seriesName] && p.value != null) {{
                parts.push('<span style="color:' + p.color + ';">●</span>' + sm[p.seriesName] + ':<b>' + fmtPx(p.value) + '</b>');
              }} else if (p.seriesName === '疑似CVD' && p.value != null) {{
                parts.push('<span style="color:#22d3ee;">●</span>CVD:<b>' + fmtCompact(p.value) + '</b>');
              }}
            }}
            hudEl.innerHTML = parts.join(' ');
            return '';
          }}
        }};
      }}
      applyHudTooltip(baseOpt);
      var origGridNormal = baseOpt.grid ? JSON.parse(JSON.stringify(baseOpt.grid)) : null;

      var activeLayers = {{}};
      var OVL_STATE_KEY = 'cdd_ovl_' + CHART_KEY;
      if (HAS_OVL && Array.isArray(OVL_CAT.chips)) {{
        var savedOvl = null;
        try {{
          var rawOvl = sessionStorage.getItem(OVL_STATE_KEY);
          if (rawOvl) {{
            var pOvl = JSON.parse(rawOvl);
            if (pOvl && pOvl.sig === OVL_CAT.cfg_sig && pOvl.state) savedOvl = pOvl.state;
          }}
        }} catch (e) {{}}
        for (var ci = 0; ci < OVL_CAT.chips.length; ci++) {{
          var ch = OVL_CAT.chips[ci];
          activeLayers[ch.id] = (savedOvl && Object.prototype.hasOwnProperty.call(savedOvl, ch.id)) ? Boolean(savedOvl[ch.id]) : Boolean(ch.default_on);
        }}
      }}

      function saveOvlState() {{
        if (!HAS_OVL) return;
        try {{
          sessionStorage.setItem(OVL_STATE_KEY, JSON.stringify({{ sig: OVL_CAT.cfg_sig || '', state: activeLayers }}));
        }} catch (e) {{}}
      }}

      function declutterMarkLinesJS(mlList, currPx) {{
        if (!Array.isArray(mlList) || mlList.length === 0) return [];
        var horiz = [], others = [];
        function getPrio(t) {{
          if (t.indexOf('NOW ') === 0) return 120;
          if (t.indexOf('MY ENTRY') === 0 || t.indexOf('MY SL') === 0) return 110;
          if (t.indexOf('TP ') === 0 || t.indexOf('SL ') === 0) return 100;
          if (t.indexOf('+1.0R') >= 0) return 95;
          if (t.indexOf('売壁') >= 0 || t.indexOf('買壁') >= 0) return 90;
          if (t.indexOf('Asia') >= 0 || t.indexOf('PDH') >= 0 || t.indexOf('PDL') >= 0 || t.indexOf('HOD') >= 0 || t.indexOf('LOD') >= 0) return 80;
          return 65;
        }}
        for (var i = 0; i < mlList.length; i++) {{
          var it = mlList[i];
          if (it && typeof it === 'object' && it.yAxis !== undefined && it.yAxis !== null) {{
            var yv = Number(it.yAxis);
            if (!isNaN(yv) && isFinite(yv) && yv > 0) {{
              var cp = JSON.parse(JSON.stringify(it));
              var lbl = cp.label || {{}};
              var ts = String(lbl.formatter || '').trim();
              horiz.push({{ y: yv, pr: getPrio(ts), obj: cp }});
              continue;
            }}
          }}
          others.push(it);
        }}
        if (horiz.length === 0) return others;
        horiz.sort(function(a, b) {{ return a.y - b.y; }});
        var sumY = 0;
        for (var k = 0; k < horiz.length; k++) sumY += horiz[k].y;
        var refBase = Math.max((currPx && currPx > 0) ? currPx : (sumY / horiz.length), 1e-12);
        var merged = [];
        for (var m = 0; m < horiz.length; m++) {{
          var cur = horiz[m];
          if (merged.length > 0 && Math.abs(cur.y - merged[merged.length - 1].y) / refBase * 100.0 < 0.70) {{
            var prev = merged[merged.length - 1];
            var lp = prev.obj.label || {{}};
            var lc = cur.obj.label || {{}};
            var tp = String(lp.formatter || '').trim();
            var tc = String(lc.formatter || '').trim();
            if (tc.indexOf('NOW ') === 0) {{
              merged[merged.length - 1] = cur;
              continue;
            }}
            if (tc && tp.indexOf(tc) < 0 && tp.indexOf('NOW ') !== 0) {{
              lp.formatter = tp ? (tp + ' / ' + tc.split(' ')[0]) : tc;
              prev.obj.label = lp;
            }}
            if (cur.pr > prev.pr) {{
              merged[merged.length - 1] = {{ y: prev.y, pr: cur.pr, obj: prev.obj }};
            }}
            continue;
          }}
          merged.push(cur);
        }}
        var clusters = [];
        for (var c = 0; c < merged.length; c++) {{
          if (clusters.length === 0 || Math.abs(merged[c].y - clusters[clusters.length - 1][clusters[clusters.length - 1].length - 1].y) / refBase * 100.0 >= 1.55) {{
            clusters.push([merged[c]]);
          }} else {{
            clusters[clusters.length - 1].push(merged[c]);
          }}
        }}
        var posCycle = ['insideEndTop', 'insideEndBottom'];
        var outH = [];
        for (var g = 0; g < clusters.length; g++) {{
          var cl = clusters[g];
          var keep = {{}};
          if (cl.length >= 3) {{
            var idxs = cl.map(function(_, idx) {{ return idx; }}).sort(function(a, b) {{ return (cl[b].pr - cl[a].pr) || (a - b); }});
            keep[idxs[0]] = true; keep[idxs[1]] = true;
          }} else {{
            for (var q = 0; q < cl.length; q++) keep[q] = true;
          }}
          var vc = 0;
          for (var q2 = 0; q2 < cl.length; q2++) {{
            var obj = cl[q2].obj;
            var lbl2 = obj.label || {{}};
            lbl2.show = Boolean(keep[q2]);
            if (keep[q2]) {{
              lbl2.position = posCycle[vc % 2];
              vc++;
            }}
            obj.label = lbl2;
            outH.push(obj);
          }}
        }}
        return others.concat(outH);
      }}

      function getCurZoomRange() {{
        try {{
          if (chart) {{
            var d0 = chart.getOption().dataZoom[0];
            return {{ start: d0.start || 0, end: d0.end || 100 }};
          }}
        }} catch (e) {{}}
        return {{ start: 0, end: 100 }};
      }}

      function composeChartOption(isFS, forceFullRange) {{
        var zr = forceFullRange ? {{ start: 0, end: 100 }} : getCurZoomRange();
        var xt = IS_DUAL ? [0, 1] : 0;
        var gridCfg = origGridNormal ? JSON.parse(JSON.stringify(origGridNormal)) : null;
        if (isFS) {{
          if (IS_DUAL && Array.isArray(origGridNormal) && origGridNormal.length >= 2) {{
            gridCfg = [
              {{ top: 14, height: '58%', left: 6, right: origGridNormal[0].right, containLabel: false }},
              {{ top: '75%', height: '14%', left: 6, right: origGridNormal[1].right, containLabel: false }}
            ];
          }} else if (origGridNormal && !Array.isArray(origGridNormal)) {{
            gridCfg = Object.assign({{}}, origGridNormal, {{ bottom: 44, top: 24 }});
          }}
        }}
        var dzCfg = ENABLE_WS ? [
          {{ type: 'inside', xAxisIndex: xt, filterMode: 'none', throttle: 16, start: zr.start, end: zr.end }},
          {{ type: 'slider', show: Boolean(isFS), xAxisIndex: xt, filterMode: 'none', throttle: 16, height: IS_DUAL ? 16 : 18, bottom: isFS ? 4 : (IS_DUAL ? 5 : 6), borderColor: 'rgba(56,189,248,0.35)', fillerColor: 'rgba(56,189,248,0.18)', textStyle: {{ color: '#94a3b8', fontSize: 9 }}, start: zr.start, end: zr.end }}
        ] : undefined;

        if (!HAS_OVL || !OVL_CAT || !OVL_CAT.base) {{
          var fallbackOpt = JSON.parse(JSON.stringify(baseOpt));
          fallbackOpt.animation = false;
          fallbackOpt.animationDuration = 0;
          fallbackOpt.animationDurationUpdate = 0;
          applyHudTooltip(fallbackOpt);
          if (gridCfg) fallbackOpt.grid = gridCfg;
          if (dzCfg) fallbackOpt.dataZoom = dzCfg;
          return fallbackOpt;
        }}

        var sList = JSON.parse(JSON.stringify(OVL_CAT.base.series || []));
        var mlAll = JSON.parse(JSON.stringify(OVL_CAT.base.markLines || []));
        var maAll = JSON.parse(JSON.stringify(OVL_CAT.base.markAreas || []));
        var heatAll = [];

        if (Array.isArray(OVL_CAT.chips) && OVL_CAT.layers) {{
          for (var i = 0; i < OVL_CAT.chips.length; i++) {{
            var cid = OVL_CAT.chips[i].id;
            if (!activeLayers[cid]) continue;
            var lay = OVL_CAT.layers[cid];
            if (!lay) continue;
            if (Array.isArray(lay.series) && lay.series.length > 0) sList = sList.concat(JSON.parse(JSON.stringify(lay.series)));
            if (Array.isArray(lay.markLines) && lay.markLines.length > 0) mlAll = mlAll.concat(JSON.parse(JSON.stringify(lay.markLines)));
            if (Array.isArray(lay.markAreas) && lay.markAreas.length > 0) maAll = maAll.concat(JSON.parse(JSON.stringify(lay.markAreas)));
            if (Array.isArray(lay.heatAreas) && lay.heatAreas.length > 0) heatAll = heatAll.concat(JSON.parse(JSON.stringify(lay.heatAreas)));
          }}
        }}

        var cleanMl = declutterMarkLinesJS(mlAll, Number(OVL_CAT.curr_px || 0));
        var markHostName = OVL_CAT.mark_host_series || 'ライブ修正';
        var attached = false;
        for (var sIdx = 0; sIdx < sList.length; sIdx++) {{
          if (sList[sIdx] && sList[sIdx].name === markHostName) {{
            sList[sIdx].markLine = cleanMl.length > 0 ? {{ symbol: ['none', 'none'], data: cleanMl }} : {{}};
            sList[sIdx].markArea = maAll.length > 0 ? {{ silent: true, data: maAll }} : {{}};
            attached = true;
            break;
          }}
        }}
        if (!attached && sList.length > 0) {{
          sList[0].markLine = cleanMl.length > 0 ? {{ symbol: ['none', 'none'], data: cleanMl }} : {{}};
          sList[0].markArea = maAll.length > 0 ? {{ silent: true, data: maAll }} : {{}};
        }}

        var volHostName = OVL_CAT.vol_host_series || '当日出来高';
        for (var vIdx = 0; vIdx < sList.length; vIdx++) {{
          if (sList[vIdx] && sList[vIdx].name === volHostName) {{
            sList[vIdx].markArea = heatAll.length > 0 ? {{ silent: true, data: heatAll }} : {{}};
            break;
          }}
        }}

        var outOpt = {{
          backgroundColor: baseOpt.backgroundColor || '#050811',
          animation: false,
          animationDuration: 0,
          animationDurationUpdate: 0,
          legend: baseOpt.legend ? JSON.parse(JSON.stringify(baseOpt.legend)) : {{ show: false }},
          axisPointer: baseOpt.axisPointer ? JSON.parse(JSON.stringify(baseOpt.axisPointer)) : undefined,
          grid: gridCfg,
          dataZoom: dzCfg,
          xAxis: JSON.parse(JSON.stringify(baseOpt.xAxis)),
          yAxis: JSON.parse(JSON.stringify(baseOpt.yAxis)),
          series: sList
        }};
        applyHudTooltip(outOpt);
        return outOpt;
      }}

      function renderOvlChipBar() {{
        if (!HAS_OVL || !ovlBarEl || !Array.isArray(OVL_CAT.chips)) return;
        ovlBarEl.innerHTML = '';
        for (var i = 0; i < OVL_CAT.chips.length; i++) {{
          (function(chip) {{
            var b = document.createElement('button');
            b.type = 'button';
            var isOn = Boolean(activeLayers[chip.id]);
            b.className = 'ovl-chip' + (isOn ? ' on' : '') + (chip.has_data ? '' : ' empty');
            b.textContent = (isOn ? '✓ ' : '') + chip.label;
            if (!chip.has_data) b.title = 'データ確定後または該当条件成立時に描画されます';
            b.onclick = function() {{
              activeLayers[chip.id] = !activeLayers[chip.id];
              saveOvlState();
              renderOvlChipBar();
              if (chart) {{
                var isFS = isNativeFullscreen() || (wrap && wrap.classList.contains('is-fs'));
                var nextOpt = composeChartOption(isFS, false);
                chart.setOption(nextOpt, {{ notMerge: true, lazyUpdate: false }});
              }}
            }};
            ovlBarEl.appendChild(b);
          }})(OVL_CAT.chips[i]);
        }}
      }}

      function attachChartEvents(inst) {{
        if (!inst) return;
        if (ENABLE_WS) {{
          inst.getZr().on('mousemove', function() {{ isUserHovering = true; }});
          inst.getZr().on('globalout', function() {{ isUserHovering = false; var h = document.getElementById('hud-line'); if (h) h.innerHTML = '👆 タップ / ホバーで精密数値表示'; }});
        }}
        inst.on('datazoom', function() {{
          try {{
            var d0 = inst.getOption().dataZoom[0];
            if (typeof d0.start === 'number' && typeof d0.end === 'number') sessionStorage.setItem(STORAGE_KEY, JSON.stringify({{ start: d0.start, end: d0.end }}));
          }} catch (e) {{}}
        }});
      }}

      var chart = null;
      var savedZoom = null;
      try {{
        var rz = sessionStorage.getItem(STORAGE_KEY);
        if (rz) {{
          var pz = JSON.parse(rz);
          if (pz && typeof pz.start === 'number' && typeof pz.end === 'number') savedZoom = pz;
        }}
      }} catch (e) {{}}

      renderOvlChipBar();
      chart = echarts.init(el, 'dark', {{ renderer: 'canvas', devicePixelRatio: Math.min(window.devicePixelRatio || 2, 3) }});
      attachChartEvents(chart);
      var initOpt = composeChartOption(false, false);
      if (savedZoom && Array.isArray(initOpt.dataZoom) && initOpt.dataZoom.length >= 2) {{
        initOpt.dataZoom[0].start = savedZoom.start; initOpt.dataZoom[0].end = savedZoom.end;
        initOpt.dataZoom[1].start = savedZoom.start; initOpt.dataZoom[1].end = savedZoom.end;
      }}
      chart.setOption(initOpt, {{ notMerge: true, lazyUpdate: false }});

      function resetZoom() {{
        try {{ sessionStorage.removeItem(STORAGE_KEY); }} catch (e) {{}}
        if (chart) chart.dispatchAction({{ type: 'dataZoom', start: 0, end: 100 }});
      }}

      async function requestScreenWakeLock() {{
        try {{
          if ('wakeLock' in navigator && !wakeLockSentinel) {{
            wakeLockSentinel = await navigator.wakeLock.request('screen');
            wakeLockSentinel.addEventListener('release', function() {{ wakeLockSentinel = null; }});
          }}
        }} catch (e) {{}}
      }}
      function releaseScreenWakeLock() {{
        try {{
          if (wakeLockSentinel) {{
            wakeLockSentinel.release();
            wakeLockSentinel = null;
          }}
        }} catch (e) {{}}
      }}
      function isNativeFullscreen() {{
        return !!(document.fullscreenElement || document.webkitFullscreenElement);
      }}
      function getFullscreenBox() {{
        var w = window.innerWidth || document.documentElement.clientWidth || 0;
        var h = window.innerHeight || document.documentElement.clientHeight || 0;
        if (w <= 0 || h <= 0) {{
          w = (window.screen && window.screen.width) ? window.screen.width : 360;
          h = (window.screen && window.screen.height) ? window.screen.height : 640;
        }}
        return {{ w: Math.round(w), h: Math.round(h) }};
      }}
      function computeFsTargetDims(topH) {{
        var sb = getFullscreenBox(), w = sb.w, h = sb.h;
        var longSide = Math.max(w, h), shortSide = Math.min(w, h);
        var scrLong = Math.max(window.screen.width || 0, window.screen.height || 0);
        var scrShort = Math.min(window.screen.width || sb.w, window.screen.height || sb.h);
        if (scrLong > 0 && longSide < scrLong * 0.72) {{
          longSide = Math.max(longSide, scrLong);
          shortSide = scrShort > 0 ? scrShort : shortSide;
        }}
        return {{
          w: w,
          h: h,
          longSide: longSide,
          shortSide: shortSide,
          targetW: Math.round(longSide),
          targetH: Math.round(Math.max(shortSide - topH, 120))
        }};
      }}
      function setParentIframeFS(enable) {{
        try {{
          if (enable && isNativeFullscreen()) return;
          var fe = window.frameElement;
          if (!fe) return;
          if (enable) {{
            if (fe.dataset.origStyle === undefined) fe.dataset.origStyle = fe.getAttribute('style') || '';
            var sb = getFullscreenBox();
            fe.style.cssText = 'position:fixed!important;top:0!important;left:0!important;width:' + sb.w + 'px!important;height:' + sb.h + 'px!important;max-width:none!important;max-height:none!important;z-index:2147483647!important;margin:0!important;padding:0!important;border:none!important;background:#050811!important;';
          }} else {{
            if (fe.dataset.origStyle !== undefined) fe.setAttribute('style', fe.dataset.origStyle);
          }}
        }} catch (e) {{}}
      }}

      function rebuildChartAtSize(targetW, targetH, isFS, forceFullRange) {{
        if (!el || targetW <= 0 || targetH <= 0) return;
        var prevZoom = forceFullRange ? {{ start: 0, end: 100 }} : getCurZoomRange();
        el.style.flex = 'none';
        el.style.width = targetW + 'px';
        el.style.height = targetH + 'px';
        el.style.minWidth = targetW + 'px';
        el.style.maxWidth = targetW + 'px';
        el.style.minHeight = targetH + 'px';
        el.style.maxHeight = targetH + 'px';

        if (chart) {{
          try {{ chart.dispose(); }} catch (e) {{}}
          chart = null;
        }}
        var dpr = Math.min(window.devicePixelRatio || 2, 3);
        chart = echarts.init(el, 'dark', {{
          renderer: 'canvas',
          width: targetW,
          height: targetH,
          devicePixelRatio: dpr
        }});
        attachChartEvents(chart);
        var fullOpt = composeChartOption(isFS, Boolean(forceFullRange));
        if (Array.isArray(fullOpt.dataZoom) && fullOpt.dataZoom.length >= 2) {{
          fullOpt.dataZoom[0].start = prevZoom.start; fullOpt.dataZoom[0].end = prevZoom.end;
          fullOpt.dataZoom[1].start = prevZoom.start; fullOpt.dataZoom[1].end = prevZoom.end;
        }}
        chart.setOption(fullOpt, {{ notMerge: true, lazyUpdate: false }});
      }}

      function stopFsVerifyLoop() {{
        if (fsVerifyTimer) {{
          clearInterval(fsVerifyTimer);
          fsVerifyTimer = null;
        }}
      }}
      function startFsVerifyLoop() {{
        stopFsVerifyLoop();
        var attempts = 0;
        fsVerifyTimer = setInterval(function() {{
          attempts++;
          if (!isNativeFullscreen() && !(wrap && wrap.classList.contains('is-fs'))) {{
            stopFsVerifyLoop();
            return;
          }}
          var topH = document.getElementById('top-bar') ? 26 : 0;
          var dims = computeFsTargetDims(topH);
          var targetW = dims.targetW;
          var targetH = dims.targetH;
          var dpr = Math.min(window.devicePixelRatio || 2, 3);
          var cvs = el ? el.querySelector('canvas') : null;
          var cw = chart ? chart.getWidth() : 0;
          var ch = chart ? chart.getHeight() : 0;
          var sizeMismatch = (Math.abs(cw - targetW) > 6 || Math.abs(ch - targetH) > 6);
          var bufMismatch = (!cvs || Math.abs(cvs.width - Math.round(targetW * dpr)) > 16 || Math.abs(cvs.height - Math.round(targetH * dpr)) > 16);
          if (sizeMismatch || bufMismatch) {{
            applyLayout(true, true);
          }} else if (attempts >= 6) {{
            stopFsVerifyLoop();
            return;
          }}
          if (attempts >= 10) stopFsVerifyLoop();
        }}, 120);
      }}

      function applyLayout(isFS, forceRebuild) {{
        var topH = document.getElementById('top-bar') ? 26 : 0;
        var chipH = (!isFS && HAS_OVL && ovlBarEl) ? 28 : 0;
        if (!isFS) {{
          stopFsVerifyLoop();
          setParentIframeFS(false);
          if (ovlBarEl) ovlBarEl.style.display = 'flex';
          if (wrap) {{
            wrap.classList.remove('is-fs', 'force-landscape');
            wrap.style.cssText = 'display:flex;flex-direction:column;width:100%;height:100%;background:#050811;overflow:hidden;';
          }}
          if (el) {{
            el.style.flex = '1';
            el.style.width = '100%';
            el.style.height = '';
            el.style.minWidth = '';
            el.style.maxWidth = '';
            el.style.minHeight = '';
            el.style.maxHeight = '';
          }}
          var wN = wrap ? wrap.clientWidth : el.clientWidth;
          var hN = wrap ? Math.max(wrap.clientHeight - topH - chipH, 80) : el.clientHeight;
          if (wN > 0 && hN > 0) {{
            if (forceRebuild) rebuildChartAtSize(wN, hN, false, true);
            else if (chart) chart.resize({{ width: wN, height: hN, silent: false }});
          }} else if (chart) {{
            chart.resize();
          }}
          return;
        }}
        if (!isNativeFullscreen()) setParentIframeFS(true);
        if (ovlBarEl) ovlBarEl.style.display = 'none';
        if (wrap) wrap.classList.add('is-fs');
        var dims = computeFsTargetDims(topH);
        var w = dims.w, h = dims.h, longSide = dims.longSide, shortSide = dims.shortSide;
        var targetW = dims.targetW;
        var targetH = dims.targetH;
        if (!osOrientationLocked && h > w) {{
          if (wrap) {{
            wrap.classList.add('force-landscape');
            wrap.style.left = w + 'px';
            wrap.style.top = '0px';
            wrap.style.width = longSide + 'px';
            wrap.style.height = shortSide + 'px';
          }}
        }} else {{
          if (wrap) {{
            wrap.classList.remove('force-landscape');
            wrap.style.left = '0px';
            wrap.style.top = '0px';
            wrap.style.width = '100vw';
            wrap.style.height = '100vh';
          }}
        }}
        rebuildChartAtSize(targetW, targetH, true, false);
      }}

      function forceResetNormalView() {{
        try {{ sessionStorage.removeItem(STORAGE_KEY); }} catch (e) {{}}
        applyLayout(false, true);
      }}

      function triggerDoubleRafFsLayout() {{
        requestAnimationFrame(function() {{
          requestAnimationFrame(function() {{
            applyLayout(true, true);
            startFsVerifyLoop();
          }});
        }});
      }}

      function toggleFS() {{
        if (!ENABLE_WS) return;
        var d = document, isFS = isNativeFullscreen() || (wrap && wrap.classList.contains('is-fs'));
        if (!isFS) {{
          var t = d.documentElement, rq = t.requestFullscreen || t.webkitRequestFullscreen;
          if (rq) {{
            Promise.resolve(rq.call(t)).then(function() {{
              requestScreenWakeLock();
              if (screen.orientation && screen.orientation.lock) {{
                screen.orientation.lock('landscape').then(function() {{
                  osOrientationLocked = true;
                  triggerDoubleRafFsLayout();
                }}).catch(function() {{
                  osOrientationLocked = false;
                  triggerDoubleRafFsLayout();
                }});
              }} else {{
                osOrientationLocked = false;
                triggerDoubleRafFsLayout();
              }}
            }}).catch(function() {{
              osOrientationLocked = false;
              setParentIframeFS(true);
              triggerDoubleRafFsLayout();
            }});
          }} else {{
            osOrientationLocked = false;
            setParentIframeFS(true);
            triggerDoubleRafFsLayout();
          }}
        }} else {{
          osOrientationLocked = false;
          stopFsVerifyLoop();
          releaseScreenWakeLock();
          if (screen.orientation && screen.orientation.unlock) try {{ screen.orientation.unlock(); }} catch (e) {{}}
          if (isNativeFullscreen()) {{
            var ex = d.exitFullscreen || d.webkitExitFullscreen;
            if (ex) ex.call(d);
          }} else {{
            setParentIframeFS(false);
            if (btn) btn.textContent = '⛶ 横拡大';
            forceResetNormalView();
            setTimeout(forceResetNormalView, 120);
            setTimeout(forceResetNormalView, 350);
          }}
        }}
      }}

      function onFSChange() {{
        var isFS = isNativeFullscreen();
        if (!isFS) {{
          osOrientationLocked = false;
          stopFsVerifyLoop();
          releaseScreenWakeLock();
          setParentIframeFS(false);
          if (btn) btn.textContent = '⛶ 横拡大';
          forceResetNormalView();
          setTimeout(forceResetNormalView, 120);
          setTimeout(forceResetNormalView, 350);
        }} else {{
          requestScreenWakeLock();
          if (btn) btn.textContent = '✕ 戻す';
          triggerDoubleRafFsLayout();
        }}
      }}

      var rt = null;
      function scheduleResize(fromObserver) {{
        var isFS = isNativeFullscreen() || (wrap && wrap.classList.contains('is-fs'));
        if (fromObserver && isFS) return;
        if (rt) clearTimeout(rt);
        rt = setTimeout(function() {{
          var curFs = isNativeFullscreen() || (wrap && wrap.classList.contains('is-fs'));
          applyLayout(curFs, curFs);
          if (curFs) startFsVerifyLoop();
        }}, 60);
      }}
      window.addEventListener('resize', function() {{ scheduleResize(false); }});
      if (window.visualViewport) window.visualViewport.addEventListener('resize', function() {{ scheduleResize(false); }});
      if (typeof ResizeObserver !== 'undefined') new ResizeObserver(function() {{ scheduleResize(true); }}).observe(wrap || el);
      if (ENABLE_WS) {{
        document.addEventListener('fullscreenchange', onFSChange);
        document.addEventListener('webkitfullscreenchange', onFSChange);
        window.addEventListener('orientationchange', function() {{
          var isFS = isNativeFullscreen() || (wrap && wrap.classList.contains('is-fs'));
          if (isFS) setTimeout(function() {{ triggerDoubleRafFsLayout(); }}, 180);
          else scheduleResize(false);
        }});
      }}
      document.addEventListener('visibilitychange', function() {{
        if (document.visibilityState === 'visible') {{
          var isFS = isNativeFullscreen() || (wrap && wrap.classList.contains('is-fs'));
          requestAnimationFrame(function() {{
            applyLayout(isFS, isFS);
            if (isFS) startFsVerifyLoop();
            if (chart) {{ try {{ chart.setOption({{}}, {{ notMerge: false, lazyUpdate: false }}); }} catch (e) {{}} }}
          }});
          if (isFS) requestScreenWakeLock();
          if (ENABLE_WS && typeof connectOkxWS === 'function' && (!ws || ws.readyState === WebSocket.CLOSED || ws.readyState === WebSocket.CLOSING)) {{
            connectOkxWS();
          }}
        }}
      }});
      setTimeout(function() {{ scheduleResize(false); }}, 70);
      setTimeout(function() {{ scheduleResize(false); }}, 280);
      {ws_script}
    </script></body></html>"""
    components.html(html_code, height=height + extra_h)


# =========================================================================
# 4. 1分足ズームデータ構築（超低価格丸め＋BTCショック・実板反映）
# =========================================================================
def _build_crypto_1m_zoom_payload(df_1m: pd.DataFrame, ob: dict = None, btc_shock_drift: float = 0.0) -> dict:
    if df_1m is None or df_1m.empty or len(df_1m) < 12:
        return {"valid": False}
    try:
        sub_w = df_1m.tail(90).copy()
        n_w = len(sub_w)
        ca = sub_w["Close"].values.astype(float)
        oa = sub_w["Open"].values.astype(float)
        ha = sub_w["High"].values.astype(float)
        la = sub_w["Low"].values.astype(float)
        va = np.maximum(sub_w["Volume"].values.astype(float), 0.0)

        cpv, cv, ccvd = 0.0, 0.0, 0.0
        vw_w, cvd_w = np.zeros(n_w), np.zeros(n_w)
        for i in range(n_w):
            cpv += ((ha[i] + la[i] + ca[i]) / 3.0) * va[i]
            cv += va[i]
            vw_w[i] = (cpv / cv) if cv > 0 else ca[i]
            hls = ha[i] - la[i]
            clv = (((ca[i] - la[i]) - (ha[i] - ca[i])) / hls) if hls > 1e-12 else (1.0 if ca[i] >= oa[i] else -1.0)
            ccvd += clv * va[i]
            cvd_w[i] = ccvd

        s_cl = pd.Series(ca)
        e9_w = s_cl.ewm(span=9, adjust=False).mean().values
        e20_w = s_cl.ewm(span=20, adjust=False).mean().values

        last_ts = pd.Timestamp(sub_w.index[-1])
        all_times = sub_w.index.strftime("%H:%M").tolist() + [(last_ts + datetime.timedelta(minutes=k)).strftime("%H:%M") for k in range(1, 11)]
        n_tot = len(all_times)
        ohlc = [[round_crypto_px(oa[i]), round_crypto_px(ca[i]), round_crypto_px(la[i]), round_crypto_px(ha[i])] for i in range(n_w)] + [["-", "-", "-", "-"]] * 10
        vbars = [{"value": round(float(va[i]), 2), "itemStyle": {"color": "rgba(16,185,129,.58)" if ca[i] >= oa[i] else "rgba(239,68,68,.58)"}} for i in range(n_w)] + [{"value": 0, "itemStyle": {"color": "transparent"}}] * 10

        anchor_px = float(ca[-1])
        hl_log = np.log(np.maximum(ha[-25:], 1e-12) / np.maximum(la[-25:], 1e-12))
        park_sig = float(np.sqrt(np.mean(hl_log ** 2) / (4.0 * math.log(2.0))))
        close_sig = float(np.std(np.diff(ca[-25:]) / np.maximum(ca[-25:-1], 1e-12))) if len(ca) >= 5 else 0.0015
        sig_1m = float(np.clip(max(park_sig, close_sig), 0.0008, 0.012))

        vw_gap = (anchor_px - float(vw_w[-1])) / max(float(vw_w[-1]), 1e-12)
        e_gap = (float(e9_w[-1]) - float(e20_w[-1])) / max(float(e20_w[-1]), 1e-12)
        ob_imb = (float(ob.get("imbalance_pct", 0.0)) / 100.0) if (isinstance(ob, dict) and ob.get("valid")) else 0.0

        sc_u = float(np.clip(vw_gap * 110.0 + e_gap * 140.0 + ob_imb * 0.8 + btc_shock_drift * 35.0, -1.2, 2.0))
        sc_d = float(np.clip(-vw_gap * 110.0 - e_gap * 140.0 - ob_imb * 0.8 - btc_shock_drift * 35.0, -1.2, 2.0))
        exps = np.exp(np.array([sc_u, 0.25, sc_d]) - max(sc_u, 0.25, sc_d))
        probs = (exps / np.sum(exps)) * 100.0
        p_up = int(np.clip(round(float(probs[0])), 4, 92))
        p_dn = int(np.clip(round(float(probs[2])), 4, 92))
        p_fl = max(2, 100 - p_up - p_dn)

        up_p, fl_p, dn_p = [None] * n_tot, [None] * n_tot, [None] * n_tot
        li = n_w - 1
        up_p[li] = fl_p[li] = dn_p[li] = round_crypto_px(anchor_px)
        vw_l = float(vw_w[-1])
        for k in range(1, 11):
            ss = sig_1m * math.sqrt(k)
            up_p[li + k] = round_crypto_px(anchor_px * (1.0 + ss * 1.30 + max(btc_shock_drift, 0.0) * (k / 10.0) * 0.4))
            fl_p[li + k] = round_crypto_px(anchor_px + (0.5 * (anchor_px + vw_l) - anchor_px) * (k / 10.0) * 0.45)
            dn_p[li + k] = round_crypto_px(max(anchor_px * (1.0 - ss * 1.30 + min(btc_shock_drift, 0.0) * (k / 10.0) * 0.4), anchor_px * 0.5))

        return {
            "valid": True,
            "times": all_times,
            "ohlc": ohlc,
            "ema9": [round_crypto_px(x) for x in e9_w] + [None] * 10,
            "ema20": [round_crypto_px(x) for x in e20_w] + [None] * 10,
            "vwap": [round_crypto_px(x) for x in vw_w] + [None] * 10,
            "vol_bars": vbars,
            "avg_vol_1m": round(float(np.mean(va)), 2) if len(va) else 0.0,
            "cvd": [round(float(x), 2) for x in cvd_w] + [None] * 10,
            "last_ema9": float(e9_w[-1]),
            "last_ema20": float(e20_w[-1]),
            "last_px": anchor_px,
            "p_up": p_up,
            "p_flat": p_fl,
            "p_down": p_dn,
            "up_path": up_p,
            "flat_path": fl_p,
            "down_path": dn_p,
        }
    except Exception:
        return {"valid": False}


# =========================================================================
# 5. 急騰・急落リアルタイム適応予測エンジン ＋ オンライン誤差キャリブレーション
# =========================================================================
def _compute_static_slot_stats(sym: str, df_15m: pd.DataFrame, df_5m: pd.DataFrame) -> dict:
    base_slots = [f"{h:02d}:{m:02d}" for h in range(24) for m in (0, 15, 30, 45)]
    ext_slots = ["+00:00", "+00:15", "+00:30", "+00:45", "+01:00", "+01:15"]
    slots = base_slots + ext_slots
    n_base = len(base_slots)
    n_slots = len(slots)
    today_utc_str = now_utc().strftime("%Y-%m-%d")

    slot_means = np.zeros(n_slots)
    slot_stds = np.full(n_slots, 0.010)
    slot_q10 = np.full(n_slots, -0.015)
    slot_q25 = np.full(n_slots, -0.008)
    slot_q75 = np.full(n_slots, 0.008)
    slot_q90 = np.full(n_slots, 0.015)
    slot_step_vols = np.full(n_slots, 0.0035)
    slot_vols = np.zeros(n_slots)

    hist_src = df_15m if (df_15m is not None and len(df_15m) >= 96) else df_5m
    if hist_src is not None and not hist_src.empty:
        tmp_h = hist_src.copy()
        tmp_h["_d"] = tmp_h.index.strftime("%Y-%m-%d")
        tmp_h["_slot"] = tmp_h.index.floor("15min").strftime("%H:%M")
        rmaps, vmaps, s_maps = [], [], []
        for ds, sub in tmp_h.groupby("_d"):
            if ds == today_utc_str or len(sub) < 16:
                continue
            op_d = float(sub["Open"].iloc[0])
            if op_d <= 0:
                continue
            rm, vm, sm = {}, {}, {}
            for sl_k, grp in sub.groupby("_slot"):
                if sl_k in base_slots:
                    cl_g = float(grp["Close"].iloc[-1])
                    op_g = float(grp["Open"].iloc[0])
                    hi_g = float(grp["High"].max())
                    lo_g = float(grp["Low"].min())
                    rm[sl_k] = (cl_g - op_d) / op_d
                    vm[sl_k] = float(grp["Volume"].sum())
                    sm[sl_k] = max(abs(cl_g - op_g) / max(op_g, 1e-12), (hi_g - lo_g) / max(op_g, 1e-12) * 0.6)
            if rm:
                rmaps.append(rm)
                vmaps.append(vm)
                s_maps.append(sm)

        for i, sl in enumerate(base_slots):
            vals = [rm[sl] for rm in rmaps if sl in rm]
            vols = [vm[sl] for vm in vmaps if sl in vm]
            svs = [sm[sl] for sm in s_maps if sl in sm]
            if len(vals) >= 2:
                arr_v = np.array(vals, dtype=float)
                m_v = float(np.median(arr_v))
                s_v = max(float(np.std(arr_v)), 0.006)
                slot_means[i] = m_v
                slot_stds[i] = s_v
                slot_q10[i] = min(float(np.percentile(arr_v, 10)), m_v - s_v * 1.15)
                slot_q25[i] = min(float(np.percentile(arr_v, 25)), m_v - s_v * 0.55)
                slot_q75[i] = max(float(np.percentile(arr_v, 75)), m_v + s_v * 0.55)
                slot_q90[i] = max(float(np.percentile(arr_v, 90)), m_v + s_v * 1.15)
            else:
                sf = 0.006 + 0.018 * math.sqrt((i + 1) / n_base)
                slot_stds[i] = sf
                slot_q10[i], slot_q25[i], slot_q75[i], slot_q90[i] = -1.28 * sf, -0.67 * sf, 0.67 * sf, 1.28 * sf
            if vols:
                slot_vols[i] = float(np.mean(vols))
            if svs:
                slot_step_vols[i] = max(float(np.median(svs)), 0.0012)

        for k_ext in range(n_base, n_slots):
            step_ext = (k_ext - n_base + 1) * 0.02
            slot_means[k_ext] = slot_means[n_base - 1]
            slot_stds[k_ext] = slot_stds[n_base - 1] * (1.0 + step_ext)
            slot_q10[k_ext] = slot_q10[n_base - 1] * (1.0 + step_ext)
            slot_q25[k_ext] = slot_q25[n_base - 1] * (1.0 + step_ext)
            slot_q75[k_ext] = slot_q75[n_base - 1] * (1.0 + step_ext)
            slot_q90[k_ext] = slot_q90[n_base - 1] * (1.0 + step_ext)
            slot_step_vols[k_ext] = slot_step_vols[n_base - 1]

    cal_scale = 1.0
    hist_cov_pct = 82.0
    try:
        ledger = db_get(CRYPTO_LEDGER_KEY, {})
        sym_hist = ledger.get(sym, {}) if isinstance(ledger, dict) and isinstance(ledger.get(sym), dict) else {}
        if hist_src is not None and not hist_src.empty and sym_hist:
            tmp_c = hist_src.copy()
            tmp_c["_d"] = tmp_c.index.strftime("%Y-%m-%d")
            tmp_c["_slot"] = tmp_c.index.floor("15min").strftime("%H:%M")
            in_cnt, tot_cnt = 0, 0
            for d_k, rec_d in list(sym_hist.items())[-7:]:
                if d_k == today_utc_str or not isinstance(rec_d, dict):
                    continue
                p15_l = rec_d.get("p15") or []
                p85_l = rec_d.get("p85") or []
                sub_d = tmp_c[tmp_c["_d"] == d_k]
                if sub_d.empty or len(p15_l) < n_base or len(p85_l) < n_base:
                    continue
                for sl_k, grp in sub_d.groupby("_slot"):
                    if sl_k in base_slots:
                        idx_s = base_slots.index(sl_k)
                        c_v = float(grp["Close"].iloc[-1])
                        tot_cnt += 1
                        if float(p15_l[idx_s]) <= c_v <= float(p85_l[idx_s]):
                            in_cnt += 1
            if tot_cnt >= 12:
                cov = in_cnt / tot_cnt
                hist_cov_pct = round(cov * 100.0, 1)
                cal_scale = float(np.clip(0.80 / max(cov, 0.35), 0.78, 1.75))
    except Exception:
        pass

    return {
        "slots": slots,
        "base_slots": base_slots,
        "n_base": n_base,
        "n_slots": n_slots,
        "slot_means": slot_means,
        "slot_stds": slot_stds,
        "slot_q10": slot_q10,
        "slot_q25": slot_q25,
        "slot_q75": slot_q75,
        "slot_q90": slot_q90,
        "slot_step_vols": slot_step_vols,
        "slot_vols": slot_vols,
        "cal_scale": cal_scale,
        "hist_cov_pct": hist_cov_pct,
    }


def _build_crypto_trajectory(
    sym: str,
    df_1d: pd.DataFrame,
    df_5m: pd.DataFrame,
    df_15m: pd.DataFrame,
    df_1m: pd.DataFrame,
    btc_5m: pd.DataFrame,
    btc_1m: pd.DataFrame,
    deriv: dict,
    ob: dict,
    news_items: list,
    active_lab: dict = None,
    static_stats: dict = None,
) -> dict:
    st_pack = static_stats if isinstance(static_stats, dict) else _compute_static_slot_stats(sym, df_15m, df_5m)
    slots = st_pack["slots"]
    base_slots = st_pack["base_slots"]
    n_base = st_pack["n_base"]
    n_slots = st_pack["n_slots"]
    slot_means = st_pack["slot_means"]
    slot_stds = st_pack["slot_stds"]
    slot_q10 = st_pack["slot_q10"]
    slot_q25 = st_pack["slot_q25"]
    slot_q75 = st_pack["slot_q75"]
    slot_q90 = st_pack["slot_q90"]
    slot_step_vols = st_pack["slot_step_vols"]
    slot_vols = st_pack["slot_vols"]
    cal_scale = float(st_pack.get("cal_scale", 1.0))
    hist_cov_pct = float(st_pack.get("hist_cov_pct", 82.0))

    utc_now = now_utc()
    today_utc_str = utc_now.strftime("%Y-%m-%d")

    live_1m_px = float(df_1m["Close"].iloc[-1]) if (df_1m is not None and not df_1m.empty) else 0.0
    curr_px = live_1m_px if live_1m_px > 0 else (float(df_5m["Close"].iloc[-1]) if (df_5m is not None and not df_5m.empty) else float(df_1d["Close"].iloc[-1]))
    prev_px = float(df_1d["Close"].iloc[-2]) if (df_1d is not None and len(df_1d) >= 2) else curr_px

    actual_map, vwap_map, vwap_p1_map, vwap_m1_map, cvd_map, vol_map, dir_map = {}, {}, {}, {}, {}, {}, {}
    asia_high, asia_low = None, None
    src_today = df_5m if (df_5m is not None and not df_5m.empty) else df_15m
    if src_today is not None and not src_today.empty:
        tmp = src_today.copy()
        tmp["_d"] = tmp.index.strftime("%Y-%m-%d")
        tmp["_slot"] = tmp.index.floor("15min").strftime("%H:%M")
        sub_td = tmp[tmp["_d"] == today_utc_str]
        if not sub_td.empty:
            prev_px = float(sub_td["Open"].iloc[0])
            asia_sub = sub_td[sub_td.index.hour < 6]
            if not asia_sub.empty:
                asia_high = round_crypto_px(float(asia_sub["High"].max()))
                asia_low = round_crypto_px(float(asia_sub["Low"].min()))

            cpv, cpv2, cv, ccvd = 0.0, 0.0, 0.0, 0.0
            for sl_k, grp in sub_td.groupby("_slot", sort=True):
                if sl_k not in base_slots:
                    continue
                op_s = float(grp["Open"].iloc[0])
                hi_s = float(grp["High"].max())
                lo_s = float(grp["Low"].min())
                cl_s = float(grp["Close"].iloc[-1])
                vo_s = float(np.maximum(grp["Volume"].values.astype(float), 0.0).sum())
                tp = (hi_s + lo_s + cl_s) / 3.0
                cpv += tp * vo_s
                cpv2 += (tp ** 2) * vo_s
                cv += vo_s
                vw = (cpv / cv) if cv > 0 else cl_s
                sd_v = math.sqrt(max((cpv2 / cv) - (vw ** 2), 0.0)) if cv > 0 else 0.0
                hls = hi_s - lo_s
                clv = (((cl_s - lo_s) - (hi_s - cl_s)) / hls) if hls > 1e-12 else (1.0 if cl_s >= op_s else -1.0)
                ccvd += clv * vo_s
                actual_map[sl_k] = round_crypto_px(cl_s)
                vwap_map[sl_k] = round_crypto_px(vw)
                vwap_p1_map[sl_k] = round_crypto_px(vw + sd_v)
                vwap_m1_map[sl_k] = round_crypto_px(max(vw - sd_v, cl_s * 0.5))
                cvd_map[sl_k] = round(ccvd, 2)
                vol_map[sl_k] = vo_s
                dir_map[sl_k] = 1 if cl_s >= op_s else -1

    cur_slot_str = f"{utc_now.hour:02d}:{(utc_now.minute // 15) * 15:02d}"
    if cur_slot_str in base_slots and live_1m_px > 0:
        actual_map[cur_slot_str] = round_crypto_px(live_1m_px)
        if cur_slot_str not in vwap_map:
            last_vw = list(vwap_map.values())[-1] if vwap_map else live_1m_px
            vwap_map[cur_slot_str] = round_crypto_px(last_vw)

    actual_arr = [actual_map.get(sl) for sl in slots]
    vwap_arr = [vwap_map.get(sl) for sl in slots]
    vwap_p1_arr = [vwap_p1_map.get(sl) for sl in slots]
    vwap_m1_arr = [vwap_m1_map.get(sl) for sl in slots]
    cvd_arr = [cvd_map.get(sl) for sl in slots]
    act_vols = [vol_map.get(sl) for sl in slots]
    act_dirs = [dir_map.get(sl, 1) for sl in slots]
    has_actual = bool(actual_map)
    last_act_idx = max([i for i, v in enumerate(actual_arr) if v is not None], default=-1)

    vol_spikes = []
    if has_actual:
        for i, sl in enumerate(slots):
            av = act_vols[i]
            avgv = float(slot_vols[i])
            if av is not None and avgv > 0 and av >= avgv * 2.5 and actual_arr[i] is not None:
                vol_spikes.append({"time": sl, "price": actual_arr[i], "dir": act_dirs[i], "ratio": round(av / avgv, 1)})

    ret_5m, ret_15m, ret_30m, rvol_15m, sigma_live_15m = 0.0, 0.0, 0.0, 1.0, 0.004
    if df_5m is not None and len(df_5m) >= 8:
        c5 = df_5m["Close"].values.astype(float)
        h5 = df_5m["High"].values.astype(float)
        l5 = df_5m["Low"].values.astype(float)
        v5 = np.maximum(df_5m["Volume"].values.astype(float), 1.0)
        c5_last = live_1m_px if live_1m_px > 0 else float(c5[-1])
        ret_5m = (c5_last - float(c5[-2])) / max(float(c5[-2]), 1e-12)
        ret_15m = (c5_last - float(c5[-4])) / max(float(c5[-4]), 1e-12) if len(c5) >= 4 else ret_5m
        ret_30m = (c5_last - float(c5[-7])) / max(float(c5[-7]), 1e-12) if len(c5) >= 7 else ret_15m
        v_recent = float(np.mean(v5[-3:]))
        v_base = float(np.mean(v5[-51:-3])) if len(v5) >= 51 else float(np.mean(v5))
        rvol_15m = v_recent / max(v_base, 1.0)
        hl_5 = np.log(np.maximum(h5[-6:], 1e-12) / np.maximum(l5[-6:], 1e-12))
        park_5m = float(np.sqrt(np.mean(hl_5 ** 2) / (4.0 * math.log(2.0))))
        sigma_live_15m = max(park_5m * math.sqrt(3.0), abs(ret_15m) * 0.55, 0.0025)

    hist_sig_now = float(slot_step_vols[max(last_act_idx, 0)]) if last_act_idx >= 0 else 0.0035
    shock_z = ret_15m / max(hist_sig_now, 0.0025)

    shock_mode = "NORMAL"
    shock_badge = "⚖️ 通常適応モード（平時ボラ）"
    shock_color = "#38bdf8"
    is_shock_up = bool(shock_z >= 2.2 or ret_15m >= 0.018 or (rvol_15m >= 2.8 and ret_15m >= 0.009))
    is_shock_dn = bool(shock_z <= -2.2 or ret_15m <= -0.018 or (rvol_15m >= 2.8 and ret_15m <= -0.009))
    if is_shock_up:
        shock_mode = "SHOCK_SURGE"
        shock_badge = f"⚡ 急騰ブレイクアウト検知（15m {ret_15m * 100:+.2f}% / Z={shock_z:+.1f} / RVOL {rvol_15m:.1f}x）→ 急変リロック稼働"
        shock_color = "#10b981"
    elif is_shock_dn:
        shock_mode = "SHOCK_CRASH"
        shock_badge = f"🚨 急落ショック検知（15m {ret_15m * 100:+.2f}% / Z={shock_z:+.1f} / RVOL {rvol_15m:.1f}x）→ 急変リロック稼働"
        shock_color = "#ef4444"

    btc_beta, btc_corr, btc_lag_pct, btc_shock_drift = 1.0, 0.7, 0.0, 0.0
    if sym != "BTC" and btc_5m is not None and not btc_5m.empty and df_5m is not None and not df_5m.empty:
        try:
            j = pd.concat([
                df_5m["Close"].pct_change().rename("alt"),
                btc_5m["Close"].pct_change().rename("btc")
            ], axis=1).dropna().tail(120)
            if len(j) >= 20 and float(j["btc"].var()) > 1e-12:
                btc_corr = round(float(j["alt"].corr(j["btc"])), 2)
                btc_beta = round(float(np.clip(j["alt"].cov(j["btc"]) / j["btc"].var(), -2.5, 3.5)), 2)
                b_last = float(btc_1m["Close"].iloc[-1]) if (btc_1m is not None and not btc_1m.empty) else float(btc_5m["Close"].iloc[-1])
                b_15m_ret = (b_last - float(btc_5m["Close"].iloc[-4])) / max(float(btc_5m["Close"].iloc[-4]), 1e-12) if len(btc_5m) >= 4 else 0.0
                b_1h = float((b_last - btc_5m["Close"].iloc[-13]) / max(btc_5m["Close"].iloc[-13], 1e-12) * 100.0) if len(btc_5m) >= 13 else 0.0
                a_1h = float((curr_px - df_5m["Close"].iloc[-13]) / max(df_5m["Close"].iloc[-13], 1e-12) * 100.0) if len(df_5m) >= 13 else 0.0
                btc_lag_pct = round(b_1h * btc_beta - a_1h, 2)
                btc_shock_drift = float(np.clip(b_15m_ret * btc_beta * 0.75 + (btc_lag_pct / 100.0) * 0.55, -0.04, 0.04))
        except Exception:
            pass

    breaking_news = [n for n in news_items if float(n.get("age_h", 99.0)) <= 0.5]
    pos_brk = sum(1 for n in breaking_news if n.get("sent") == "POS")
    neg_brk = sum(1 for n in breaking_news if n.get("sent") == "NEG")
    pos_n = sum(1 for n in news_items if n.get("sent") == "POS")
    neg_n = sum(1 for n in news_items if n.get("sent") == "NEG")
    news_shock_bias = float(np.clip((pos_brk - neg_brk) * 0.012 + (pos_n - neg_n) * 0.0025, -0.025, 0.025))
    news_vol_mult = 1.35 if breaking_news else 1.0

    lab_bias = 0.0
    if isinstance(active_lab, dict) and active_lab:
        exp_v = float(active_lab.get("expect_pct", 50.0) or 50.0)
        lab_bias = float(np.clip((exp_v - 50.0) / 40.0 * 0.012, -0.01, 0.015))
    fr_bias = float(deriv.get("bias_adj", 0.0)) if isinstance(deriv, dict) else 0.0
    ob_imb_pct = float(ob.get("imbalance_pct", 0.0)) if (isinstance(ob, dict) and ob.get("valid")) else 0.0
    ob_bias = float(np.clip((ob_imb_pct / 100.0) * 0.012, -0.010, 0.010))

    drift_total = news_shock_bias + lab_bias + fr_bias + ob_bias + btc_shock_drift
    est_open = prev_px

    locked_p50, locked_p85, locked_p15, locked_bdiff, locked_p32, locked_bdiff_in = ([] for _ in range(6))
    for i in range(n_slots):
        frac = min(i / max(n_base - 1, 1), 1.0)
        mid = est_open * (1.0 + float(slot_means[i]) + (lab_bias + fr_bias) * frac)
        hi = mid + est_open * max(float(slot_q90[i] - slot_means[i]), float(slot_stds[i]) * 0.95) * cal_scale
        lo = max(mid - est_open * max(float(slot_means[i] - slot_q10[i]), float(slot_stds[i]) * 0.95) * cal_scale, est_open * 0.4)
        hi_i = mid + est_open * max(float(slot_q75[i] - slot_means[i]), float(slot_stds[i]) * 0.48) * cal_scale
        lo_i = max(mid - est_open * max(float(slot_means[i] - slot_q25[i]), float(slot_stds[i]) * 0.48) * cal_scale, est_open * 0.4)
        locked_p50.append(round_crypto_px(mid))
        locked_p85.append(round_crypto_px(hi))
        locked_p15.append(round_crypto_px(lo))
        locked_bdiff.append(round_crypto_px(max(hi - lo, 0.0)))
        locked_p32.append(round_crypto_px(lo_i))
        locked_bdiff_in.append(round_crypto_px(max(hi_i - lo_i, 0.0)))

    ledger = db_get(CRYPTO_LEDGER_KEY, {})
    if not isinstance(ledger, dict):
        ledger = {}
    sym_hist = ledger.get(sym, {}) if isinstance(ledger.get(sym), dict) else {}
    saved_td = sym_hist.get(today_utc_str)
    if isinstance(saved_td, dict) and len(saved_td.get("p50", [])) == n_slots and saved_td["p50"][0] > 0:
        locked_p50 = saved_td["p50"]
        locked_p85 = saved_td["p85"]
        locked_p15 = saved_td["p15"]
        locked_bdiff = saved_td["bdiff"]
        locked_p32 = saved_td.get("p32", locked_p32)
        locked_bdiff_in = saved_td.get("bdiff_in", locked_bdiff_in)
    else:
        sym_hist[today_utc_str] = {
            "p50": locked_p50, "p85": locked_p85, "p15": locked_p15, "bdiff": locked_bdiff,
            "p32": locked_p32, "bdiff_in": locked_bdiff_in,
            "locked_at": now_jst().strftime("%Y-%m-%d %H:%M:%S")
        }
        for old_k in sorted(sym_hist.keys())[:-10]:
            del sym_hist[old_k]
        ledger[sym] = sym_hist
        db_set(CRYPTO_LEDGER_KEY, ledger)

    liq_zones = []
    swing_hi, swing_lo = 0.0, 0.0
    if src_today is not None and not src_today.empty:
        recent_bars = src_today.tail(96)
        swing_hi = float(recent_bars["High"].max())
        swing_lo = float(recent_bars["Low"].min())
        if swing_hi > 0:
            liq_zones.append({"name": "🧲 50xショート清算帯", "lo": round_crypto_px(swing_hi * 1.015), "hi": round_crypto_px(swing_hi * 1.025), "dir": "UP"})
        if swing_lo > 0:
            liq_zones.append({"name": "🧲 50xロング清算狩り帯", "lo": round_crypto_px(swing_lo * 0.975), "hi": round_crypto_px(swing_lo * 0.985), "dir": "DOWN"})

    bid_wall_px = float(ob.get("bid_wall_px", 0.0)) if (isinstance(ob, dict) and ob.get("valid")) else 0.0
    ask_wall_px = float(ob.get("ask_wall_px", 0.0)) if (isinstance(ob, dict) and ob.get("valid")) else 0.0

    live_p50, live_p85, live_p15, live_bdiff, live_p32, live_bdiff_in = ([None] * n_slots for _ in range(6))
    mom_1h = 0.0
    if has_actual and last_act_idx >= 0:
        apx = float(actual_arr[last_act_idx])
        cur_vw = float(vwap_arr[last_act_idx] or apx)
        prev_4 = [v for v in actual_arr[max(0, last_act_idx - 4):last_act_idx + 1] if v is not None]
        if len(prev_4) >= 2 and prev_4[0] > 0:
            mom_1h = (prev_4[-1] - prev_4[0]) / prev_4[0]

        rem_slots = max(n_slots - 1 - last_act_idx, 1)
        vol_boost = max(1.0, (sigma_live_15m / max(hist_sig_now, 0.0025)) * 1.12) * news_vol_mult * cal_scale

        for i in range(last_act_idx, n_slots):
            k_step = i - last_act_idx
            rf = k_step / rem_slots
            if k_step == 0:
                mid = apx
                ub = apx * 0.0015
                db = apx * 0.0015
            elif shock_mode != "NORMAL":
                tau = 6.5
                decay_curve = 1.0 - math.exp(-k_step / tau)
                magnet_pull = 0.0
                if shock_mode == "SHOCK_SURGE" and swing_hi > apx and (swing_hi * 1.02 - apx) / apx <= 0.045:
                    magnet_pull = ((swing_hi * 1.018 - apx) / apx) * 0.45 * decay_curve
                elif shock_mode == "SHOCK_CRASH" and swing_lo < apx and (apx - swing_lo * 0.98) / apx <= 0.045:
                    magnet_pull = -((apx - swing_lo * 0.982) / apx) * 0.45 * decay_curve

                shock_proj = (ret_15m * 1.65 + ret_30m * 0.65) * decay_curve + (drift_total * 0.85) * rf + magnet_pull
                mid = apx * (1.0 + shock_proj)

                if ask_wall_px > apx and mid > ask_wall_px:
                    mid = ask_wall_px + (mid - ask_wall_px) * 0.35
                if 0 < bid_wall_px < apx and mid < bid_wall_px:
                    mid = bid_wall_px - (bid_wall_px - mid) * 0.35

                scale_f = math.sqrt(max(rf, 0.04))
                dyn_sig = max(float(slot_stds[i]), sigma_live_15m * math.sqrt(max(k_step, 1)) * 0.75) * vol_boost
                ub = apx * max(dyn_sig * scale_f * 1.15, 0.004)
                db = apx * max(dyn_sig * scale_f * 1.15, 0.004)
            else:
                vw_bias = float(np.clip((apx - cur_vw) / max(cur_vw, 1e-12) * 0.35 + mom_1h * 0.45, -0.045, 0.045))
                rel_move = (float(slot_means[i]) - float(slot_means[last_act_idx])) + (drift_total * 0.75 + vw_bias) * rf
                mid = apx * (1.0 + rel_move)
                if ask_wall_px > apx and mid > ask_wall_px:
                    mid = ask_wall_px + (mid - ask_wall_px) * 0.45
                if 0 < bid_wall_px < apx and mid < bid_wall_px:
                    mid = bid_wall_px - (bid_wall_px - mid) * 0.45

                scale_f = math.sqrt(max(rf, 0.04))
                ub = apx * max(float(slot_q90[i] - slot_means[i]) * scale_f * vol_boost, float(slot_stds[i]) * scale_f * 0.95 * vol_boost, 0.0035)
                db = apx * max(float(slot_means[i] - slot_q10[i]) * scale_f * vol_boost, float(slot_stds[i]) * scale_f * 0.95 * vol_boost, 0.0035)

            hi = mid + ub
            lo = max(mid - db, apx * 0.4)
            hi_i = mid + ub * 0.52
            lo_i = max(mid - db * 0.52, apx * 0.4)
            live_p50[i] = round_crypto_px(mid)
            live_p85[i] = round_crypto_px(hi)
            live_p15[i] = round_crypto_px(lo)
            live_bdiff[i] = round_crypto_px(max(hi - lo, 0.0))
            live_p32[i] = round_crypto_px(lo_i)
            live_bdiff_in[i] = round_crypto_px(max(hi_i - lo_i, 0.0))
    else:
        live_p50, live_p85, live_p15, live_bdiff, live_p32, live_bdiff_in = locked_p50, locked_p85, locked_p15, locked_bdiff, locked_p32, locked_bdiff_in

    mae_today_pct = 0.0
    mae_pairs = [
        abs(float(actual_arr[i]) - float(locked_p50[i])) / max(float(actual_arr[i]), 1e-12) * 100.0
        for i in range(n_base) if actual_arr[i] is not None and locked_p50[i] > 0
    ]
    if mae_pairs:
        mae_today_pct = round(float(np.mean(mae_pairs)), 2)

    up_path, flat_path, down_path = [None] * n_slots, [None] * n_slots, [None] * n_slots
    p_up, p_flat, p_down = 34, 33, 33
    if has_actual and last_act_idx >= 0:
        apx = float(actual_arr[last_act_idx])
        cur_vw = float(vwap_arr[last_act_idx] or apx)
        vw_g = (apx - cur_vw) / max(cur_vw, 1e-12)
        lu = float(np.clip(vw_g * 65.0 + mom_1h * 85.0 + ret_15m * 95.0 + (news_shock_bias + fr_bias + ob_bias + btc_shock_drift) * 55.0, -1.3, 2.2))
        ld = float(np.clip(-vw_g * 65.0 - mom_1h * 85.0 - ret_15m * 95.0 - (news_shock_bias + fr_bias + ob_bias + btc_shock_drift) * 55.0, -1.3, 2.2))
        lf = 0.25 if shock_mode == "NORMAL" else -0.15
        exps = np.exp(np.array([lu, lf, ld]) - max(lu, lf, ld))
        probs = (exps / np.sum(exps)) * 100.0
        p_up = int(np.clip(round(float(probs[0])), 5, 91))
        p_down = int(np.clip(round(float(probs[2])), 5, 91))
        p_flat = max(4, 100 - p_up - p_down)

        horizon = min(6, n_slots - 1 - last_act_idx)
        if horizon >= 1:
            up_path[last_act_idx] = flat_path[last_act_idx] = down_path[last_act_idx] = round_crypto_px(apx)
            step_s = max(float(slot_stds[last_act_idx]) * 0.42, sigma_live_15m * 0.85, 0.0038)
            for k in range(1, horizon + 1):
                idx = last_act_idx + k
                up_path[idx] = round_crypto_px(apx * (1.0 + step_s * math.sqrt(k) * 1.30 + max(btc_shock_drift, 0.0) * (k / horizon) * 0.5))
                flat_path[idx] = round_crypto_px(apx + (cur_vw - apx) * 0.35 * (k / horizon))
                down_path[idx] = round_crypto_px(max(apx * (1.0 - step_s * math.sqrt(k) * 1.30 + min(btc_shock_drift, 0.0) * (k / horizon) * 0.5), apx * 0.4))

    valid_live_idx = [i for i in range(n_base) if live_p50[i] is not None]
    imin_lv = min(valid_live_idx, key=lambda i: live_p50[i]) if valid_live_idx else int(np.argmin(locked_p50[:n_base]))
    imax_lv = max(valid_live_idx, key=lambda i: live_p50[i]) if valid_live_idx else int(np.argmax(locked_p50[:n_base]))
    est_close_px = float(live_p50[valid_live_idx[-1]]) if valid_live_idx else float(locked_p50[n_base - 1])
    est_close_chg = round((est_close_px - prev_px) / max(prev_px, 1e-12) * 100.0, 2)

    rem_idx_list = [i for i in range(max(last_act_idx, 0), n_base)]
    rem_step_sigmas = [float(slot_step_vols[i]) * max(1.0, sigma_live_15m / max(hist_sig_now, 0.0025)) for i in rem_idx_list]
    rem_frac = max(len(rem_idx_list) / max(n_base, 1), 0.05)
    rem_sigma_pct = max(float(np.sqrt(np.sum(np.array(rem_step_sigmas) ** 2))) if rem_step_sigmas else 0.015, 0.006)
    rem_drift_pct = (est_close_px - curr_px) / max(curr_px, 1e-12)

    cur_band_hi = float(live_p85[last_act_idx]) if (last_act_idx >= 0 and live_p85[last_act_idx]) else curr_px * 1.03
    cur_band_lo = float(live_p15[last_act_idx]) if (last_act_idx >= 0 and live_p15[last_act_idx]) else curr_px * 0.97

    return {
        "slots": slots,
        "today_utc": today_utc_str,
        "has_actual": has_actual,
        "last_act_idx": last_act_idx,
        "curr_px": curr_px,
        "prev_px": prev_px,
        "actual": actual_arr,
        "vwap": vwap_arr,
        "vwap_p1": vwap_p1_arr,
        "vwap_m1": vwap_m1_arr,
        "cvd_arr": cvd_arr,
        "vols": [round(float(v), 1) for v in slot_vols],
        "actual_vols": act_vols,
        "actual_dirs": act_dirs,
        "vol_spikes": vol_spikes,
        "locked_p50": locked_p50,
        "locked_p85": locked_p85,
        "locked_p15": locked_p15,
        "locked_bdiff": locked_bdiff,
        "locked_p32": locked_p32,
        "locked_bdiff_in": locked_bdiff_in,
        "live_p50": live_p50,
        "live_p85": live_p85,
        "live_p15": live_p15,
        "live_bdiff": live_bdiff,
        "live_p32": live_p32,
        "live_bdiff_in": live_bdiff_in,
        "est_open_px": round_crypto_px(est_open),
        "est_close_px": round_crypto_px(est_close_px),
        "est_close_chg": est_close_chg,
        "dip_idx": imin_lv,
        "peak_idx": imax_lv,
        "dip_time": slots[imin_lv],
        "dip_px": round_crypto_px(float(live_p50[imin_lv])),
        "peak_time": slots[imax_lv],
        "peak_px": round_crypto_px(float(live_p50[imax_lv])),
        "bull_trig": round_crypto_px(max(live_p85[valid_live_idx[min(2, len(valid_live_idx) - 1)]] if valid_live_idx else locked_p85[2], curr_px * 1.003)),
        "bull_target": round_crypto_px(max([v for v in live_p85[:n_base] if v is not None] or locked_p85[:n_base])),
        "bear_trig": round_crypto_px(min(live_p15[valid_live_idx[min(2, len(valid_live_idx) - 1)]] if valid_live_idx else locked_p15[2], curr_px * 0.997)),
        "bear_target": round_crypto_px(min([v for v in live_p15[:n_base] if v is not None] or locked_p15[:n_base])),
        "short_3way": {"p_up": p_up, "p_flat": p_flat, "p_down": p_down, "up_path": up_path, "flat_path": flat_path, "down_path": down_path},
        "rem_sigma_pct": rem_sigma_pct,
        "rem_drift_pct": rem_drift_pct,
        "rem_step_sigmas": rem_step_sigmas,
        "rem_frac_now": rem_frac,
        "btc_beta": btc_beta,
        "btc_corr": btc_corr,
        "btc_lag_pct": btc_lag_pct,
        "btc_shock_drift": btc_shock_drift,
        "asia_high": asia_high,
        "asia_low": asia_low,
        "liq_zones": liq_zones,
        "shock_mode": shock_mode,
        "shock_badge": shock_badge,
        "shock_color": shock_color,
        "mae_today_pct": mae_today_pct,
        "hist_cov_pct": hist_cov_pct,
        "cal_scale": round(cal_scale, 2),
        "breaking_news": breaking_news,
        "band_bounds": {"hi": cur_band_hi, "lo": cur_band_lo},
    }


# =========================================================================
# 6. サブタブ用高度分析・3分岐強調・統合インサイトカード（v22.2仕様）
# =========================================================================
def _compute_crypto_dow_heatmap(df_15m: pd.DataFrame) -> dict:
    if df_15m is None or df_15m.empty or len(df_15m) < 40:
        return {"valid": False}
    try:
        tmp = df_15m.copy()
        tmp["_dow"] = tmp.index.dayofweek
        tmp["_date"] = tmp.index.strftime("%Y-%m-%d")
        slots = [f"{h:02d}:00" for h in range(0, 24, 2)]
        sset = set(slots)
        dnames = ["月", "火", "水", "木", "金", "土", "日"]
        bkt = {(d, sl): [] for d in range(7) for sl in slots}
        for (_, dv), sd in tmp.groupby(["_date", "_dow"]):
            for ts_b, rb in sd.resample("2h").agg({"Open": "first", "Close": "last"}).dropna().iterrows():
                hm = ts_b.strftime("%H:%M")
                if hm in sset and float(rb["Open"]) > 0:
                    bkt[(int(dv), hm)].append((float(rb["Close"]) - float(rb["Open"])) / float(rb["Open"]) * 100.0)
        ymap = {dn: 6 - i for i, dn in enumerate(dnames)}
        hm_data, abs_v = [], []
        for di in range(7):
            dn, yp = dnames[di], ymap[dnames[di]]
            for xp, sl in enumerate(slots):
                vs = bkt[(di, sl)]
                if vs:
                    ar = round(float(np.mean(vs)), 3)
                    abs_v.append(abs(ar))
                    hm_data.append([xp, yp, ar])
                else:
                    hm_data.append([xp, yp, "-"])
        if not abs_v:
            return {"valid": False}
        return {"valid": True, "x_labels": slots, "y_labels": dnames[::-1], "data": hm_data, "vmax": round(float(np.clip(np.percentile(abs_v, 90), 0.15, 1.5)), 2)}
    except Exception:
        return {"valid": False}


def _compute_crypto_hires_vp28(df_1d: pd.DataFrame, curr_px: float) -> dict:
    if df_1d is None or len(df_1d) < 20:
        return {"valid": False}
    try:
        sub = df_1d.tail(180)
        lo = sub["Low"].values.astype(float)
        hi = sub["High"].values.astype(float)
        vo = np.maximum(sub["Volume"].values.astype(float), 1.0)
        p_min, p_max = float(np.min(lo)), float(np.max(hi))
        if p_max <= p_min:
            return {"valid": False}
        bins = np.linspace(p_min, p_max, 29)
        hist = np.zeros(28, dtype=float)
        bw = (p_max - p_min) / 28.0
        for l_v, h_v, w_v in zip(lo, hi, vo):
            idx = int(np.clip(((l_v + h_v) * 0.5 - p_min) / max(bw, 1e-12), 0, 27))
            hist[idx] += w_v
        centers = [(bins[i] + bins[i + 1]) * 0.5 for i in range(28)]
        poc_i = int(np.argmax(hist))

        lvn_zones = []
        pos_h = hist[hist > 0]
        if len(pos_h) >= 5 and curr_px > 0:
            lvn_th = float(np.percentile(pos_h, 22))
            cur_sp, raw_sp = None, []
            for i in range(28):
                if hist[i] <= lvn_th:
                    if cur_sp is None:
                        cur_sp = [i, i]
                    else:
                        cur_sp[1] = i
                elif cur_sp is not None:
                    raw_sp.append(cur_sp)
                    cur_sp = None
            if cur_sp is not None:
                raw_sp.append(cur_sp)
            for s_i, e_i in raw_sp:
                lo_p, hi_p = float(bins[s_i]), float(bins[e_i + 1])
                mid_p = (lo_p + hi_p) * 0.5
                if abs(mid_p - curr_px) / curr_px <= 0.12:
                    lvn_zones.append({"lo": round_crypto_px(lo_p), "hi": round_crypto_px(hi_p), "dir": "UP" if mid_p > curr_px else "DOWN"})
            lvn_zones = lvn_zones[:3]

        bars = [{"value": round(float(hist[i]), 1), "itemStyle": {"color": "#f59e0b" if i == poc_i else "#38bdf8"}} for i in range(28)]
        return {
            "valid": True,
            "labels": [fmt_usdt(c) for c in centers],
            "bars": bars,
            "poc_px": centers[poc_i],
            "curr_bin_idx": int(np.clip((curr_px - p_min) / max(bw, 1e-12), 0, 27)),
            "lvn_zones": lvn_zones,
        }
    except Exception:
        return {"valid": False}


def _build_3way_branch_styles(p_up: int, p_fl: int, p_dn: int) -> tuple:
    probs_3 = [int(p_up), int(p_fl), int(p_dn)]
    top_i = int(np.argmax(probs_3))
    specs = [
        ("上昇分岐", "#10b981", "#6ee7b7", "dashed", f"▲ {p_up}%", 0),
        ("横ばい分岐", "#94a3b8", "#cbd5e1", "dotted", f"▶ {p_fl}%", 1),
        ("下落分岐", "#ef4444", "#fca5a5", "dashed", f"▼ {p_dn}%", 2),
    ]
    out = []
    for nm, col, lcol, ltype, fmt, idx in specs:
        is_top = (idx == top_i)
        ls = {"color": col, "width": 2.0 if is_top else 1.2, "type": ltype, "opacity": 1.0 if is_top else 0.35}
        el = {
            "show": True,
            "distance": 4,
            "formatter": fmt,
            "color": lcol if is_top else "rgba(148,163,184,0.68)",
            "fontSize": 9.8 if is_top else 8.4,
            "fontWeight": "bold" if is_top else "normal",
            "fontFamily": "JetBrains Mono",
            "backgroundColor": "rgba(5,8,17,0.86)" if is_top else "transparent",
            "padding": [1, 4] if is_top else [0, 1],
            "borderRadius": 3,
        }
        out.append((nm, col, ls, el, 11 if is_top else 9))
    return tuple(out)


def _build_crypto_trans_banner(traj: dict, cur_vwap_now, curr_px: float, is_1m_zoom: bool = False, z1: dict = None) -> tuple:
    sh_mode = traj.get("shock_mode", "NORMAL")
    if is_1m_zoom and isinstance(z1, dict) and z1.get("valid"):
        e9, e20 = float(z1.get("last_ema9", curr_px)), float(z1.get("last_ema20", curr_px))
        if curr_px >= e9 >= e20:
            return "dd-trans-banner exp-up", "1分足ズーム(直近90分)：パーフェクトオーダー上昇中（現在値 > 9EMA > 20EMA）→ 9EMA押し目買い優位"
        elif curr_px <= e9 <= e20:
            return "dd-trans-banner exp-down", "1分足ズーム(直近90分)：パーフェクトオーダー下落中（現在値 < 9EMA < 20EMA）→ 9EMA戻り売り・撤退優位"
        return "dd-trans-banner", "1分足ズーム(直近90分)：9EMAと20EMAが交錯する揉み合い局面 → 下段CVDとVWAPの方向確定待ち"

    if sh_mode == "SHOCK_SURGE":
        return "dd-trans-banner exp-up", "急騰リロック稼働中 → 平均回帰を解除し指数減衰モメンタム＋上値ショート清算マグネットへ追従中"
    elif sh_mode == "SHOCK_CRASH":
        return "dd-trans-banner exp-down", "急落リロック稼働中 → 下値ロング清算狩り帯への連鎖に警戒し、反発確認まで押し目買い待機"

    vw_note = ("VWAP(黄点線)上で買い優勢" if curr_px >= cur_vwap_now else "VWAP(黄点線)下で戻り待ち") if (cur_vwap_now and cur_vwap_now > 0) else "VWAP(黄点線)の攻防に注目"
    return "dd-trans-banner", f"通常適応レンジ推移中 → 押し目候補 {traj['dip_time']} ({fmt_usdt(traj['dip_px'])}) 前後の反発と {vw_note}"


def _render_crypto_footer_card(
    traj: dict,
    mc_res: dict,
    cur_vwap_now,
    curr_px: float,
    is_1m_zoom: bool = False,
    z1: dict = None,
    lvn_zones: list = None,
    ob: dict = None,
    active_lab: dict = None,
):
    sw_l = lambda c, st="solid", w=2: f'<span style="display:inline-block;width:12px;height:0;border-top:{w}px {st} {c};flex-shrink:0;"></span>'
    sw_b = lambda bg, bd: f'<span style="display:inline-block;width:12px;height:7px;background:{bg};border:1px solid {bd};border-radius:2px;flex-shrink:0;"></span>'
    tri_sw = '<span style="display:inline-flex;flex-direction:column;gap:1.5px;width:12px;flex-shrink:0;"><span style="border-top:1.5px dashed #10b981;"></span><span style="border-top:1.5px dotted #94a3b8;"></span><span style="border-top:1.5px dashed #ef4444;"></span></span>'

    b_cls, b_txt = _build_crypto_trans_banner(traj, cur_vwap_now, curr_px, is_1m_zoom, z1)

    if is_1m_zoom and isinstance(z1, dict) and z1.get("valid"):
        c_sw = '<span style="display:inline-flex;align-items:center;gap:2px;width:12px;flex-shrink:0;"><span style="display:inline-block;width:4px;height:7px;background:#10b981;border-radius:1px;"></span><span style="display:inline-block;width:4px;height:7px;background:#ef4444;border-radius:1px;"></span></span>'
        cards = [
            (c_sw, "1分足ローソク", "緑=陽線 / 赤=陰線（リアルタイムWSで最新足が伸縮）"),
            (sw_l("#38bdf8"), "9EMA", "スキャルピングの勢い基準線（割れたら一旦利確）"),
            (sw_l("#c084fc"), "20EMA", "押し目買い・戻り売りの防波堤ライン"),
            (sw_l("#fbbf24", "dotted"), "当日VWAP", "出来高加重平均価格（上なら買い優勢）"),
            (tri_sw, "10分先3分岐", "直近1分足ボラ＋実板不均衡から算出した10分後ルート"),
            (sw_l("#22d3ee"), "下段 出来高&CVD", "陽線/陰線出来高バーとリアルWS加算CVD"),
        ]
        s3w = z1
        sec1_title = "1分足・直近10分3分岐:"
    else:
        cards = [
            (sw_l("#ffffff"), "当日実測", "UTC日足内のリアル価格推移（WS直結）"),
            (sw_l("#38bdf8"), "ライブ修正", "最新15分モメンタム＋実板・BTC相関を反映した予測"),
            (sw_l("#c084fc", "dashed"), "朝ロック", "UTC 00:00時点の当初想定（誤差校正の基準線）"),
            (tri_sw, "短期90分3分岐", "90分後に上/横/下へ進む確率と軌道（最有力線を強調）"),
            (sw_l("#fbbf24", "dotted"), "VWAP", "当日出来高加重平均価格"),
            (sw_b("rgba(56,189,248,0.16)", "rgba(99,102,241,0.45)"), "予測レンジ帯", "オンライン誤差校正済の10-90%分位ファン"),
            (sw_l("#22d3ee"), "下段 出来高&CVD", "15分出来高バーと累積売買デルタ"),
        ]
        if traj.get("liq_zones"):
            cards.append((sw_b("rgba(16,185,129,0.12)", "rgba(244,63,94,0.45)"), "50x清算帯", "直近スイング高安±2%のレバレッジ清算マグネット帯"))
        if isinstance(ob, dict) and ob.get("valid"):
            cards.append((sw_l("#f59e0b"), "実板買壁/売壁", "現物オーダーブック±1.5%圏内の最大板壁"))
        if lvn_zones:
            cards.append((sw_b("rgba(34,211,238,0.12)", "rgba(34,211,238,0.45)"), "LVN真空帯", "出来高が薄く値動きが加速しやすい価格帯"))
        if active_lab:
            cards.append((sw_l("#10b981", "dashed"), "LAB TP/SL", "LAB上位足スキャナが算出した利確・損切り線"))
        s3w = traj["short_3way"]
        sec1_title = "短期90分3分岐:"

    sec1_html = (
        f'<div class="dd-cf-sec"><div class="dd-3way-row">'
        f'<span style="color:#7dd3fc;font-weight:800;">{sec1_title}</span>'
        f'<span><span id="cdd-3w-up" style="color:#6ee7b7;font-weight:800;">▲上昇 {s3w["p_up"]}%</span> / '
        f'<span id="cdd-3w-fl" style="color:#cbd5e1;font-weight:800;">▶横ばい {s3w["p_flat"]}%</span> / '
        f'<span id="cdd-3w-dn" style="color:#fca5a5;font-weight:800;">▼下落 {s3w["p_down"]}%</span></span>'
        f'</div></div>'
    )

    p_range_tot = round(mc_res["p_range"] + mc_res["p_fade"], 1)
    sec2_html = (
        f'<div class="dd-cf-sec">'
        f'<div style="display:flex;justify-content:space-between;align-items:center;font-size:9px;">'
        f'<span style="font-weight:800;color:#64748b;">SCENARIO ALLOCATION // 非定常500本MC配分</span>'
        f'<span style="font-family:JetBrains Mono,monospace;color:#64748b;font-size:8.6px;">Jump拡散＋t分布(df=3.5)</span>'
        f'</div>'
        f'<div class="dd-prob-stack">'
        f'<div id="cdd-prob-bar-bull" style="width:{mc_res["p_bull"]}%;background:#10b981;"></div>'
        f'<div id="cdd-prob-bar-range" style="width:{mc_res["p_range"]}%;background:#38bdf8;"></div>'
        f'<div id="cdd-prob-bar-fade" style="width:{mc_res["p_fade"]}%;background:#f59e0b;"></div>'
        f'<div id="cdd-prob-bar-bear" style="width:{mc_res["p_bear"]}%;background:#ef4444;"></div>'
        f'</div>'
        f'<div class="dd-prob-legend">'
        f'<div style="color:#6ee7b7;">● 上振れ突破 <b id="cdd-prob-txt-bull">{mc_res["p_bull"]:.1f}%</b></div>'
        f'<div style="color:#7dd3fc;">● 標準レンジ <b id="cdd-prob-txt-range">{mc_res["p_range"]:.1f}%</b></div>'
        f'<div style="color:#fde047;">● ヒゲ反転 <b id="cdd-prob-txt-fade">{mc_res["p_fade"]:.1f}%</b></div>'
        f'<div style="color:#fca5a5;">● 下振れ崩壊 <b id="cdd-prob-txt-bear">{mc_res["p_bear"]:.1f}%</b></div>'
        f'</div>'
        f'</div>'
    )

    pills_html = "".join(f'<span class="dd-leg-pill">{sw}<span>{html.escape(nm)}</span></span>' for sw, nm, _ in cards)
    sec3_html = (
        f'<div class="dd-cf-sec">'
        f'<div id="cdd-trans-banner" class="{b_cls}">{html.escape(b_txt)}</div>'
        f'<div class="dd-chip-ribbon">{pills_html}</div>'
        f'</div>'
    )

    st.markdown(f'<div class="dd-chart-footer-card">{sec1_html}{sec2_html}{sec3_html}</div>', unsafe_allow_html=True)

    cards_html = "".join(f'<div class="dd-leg-card"><div class="dd-leg-head">{sw}<span>{html.escape(nm)}</span></div><div class="dd-leg-desc">{html.escape(d)}</div></div>' for sw, nm, d in cards)
    with st.expander("アクティブ凡例の詳細 ＆ クオンツ指標ガイド", expanded=False):
        st.markdown(f'<div class="dd-legend-grid" style="margin-bottom:8px;">{cards_html}</div>', unsafe_allow_html=True)
        st.markdown(
            '<div style="font-size:10.5px;line-height:1.6;color:#cbd5e1;">'
            '・<b>0ms クイックレイヤー切替：</b> チャート直上のチップ（予測ファン・清算帯・実板壁・Asia高安・PDH/PDL等）はブラウザ内で即時合成されるため、WS切断や再描画なしで重ね合わせできます。<br>'
            '・<b>横拡大フルスクリーン物理再生成：</b> 「⛶ 横拡大」タップ時に明示寸法でキャンバスを再生成し、スマホ横持ちでもボケや切戻りのないフル画面表示を維持します。<br>'
            '・<b>急騰・急落リロック：</b> 直近15分騰落率や出来高スパイクが閾値を超えると平均回帰を解除し、指数減衰モメンタム＋清算マグネット軌道へ自動切替します。'
            '</div>',
            unsafe_allow_html=True,
        )


@st.cache_data(ttl=900, show_spinner=False)
def _generate_crypto_memo_cached(sym: str, corp_name: str, px_s: str, close_s: str, dip_t: str, peak_t: str, bull_trig: str, bull_tgt: str, bear_trig: str, style: str, deriv_lbl: str, shock_lbl: str, nonce: int = 0) -> tuple:
    api_k = load_gemini_cfg().get("api_key", "")
    if api_k:
        prompt = (
            f"あなたは暗号資産のクオンツアナリストです。以下の実測データに基づき「{style}」の現物買い（SPOT LONG）戦略メモを日本語で簡潔に出力してください。\n"
            f"銘柄: {corp_name} ({sym}/USDT) / 現在値: {px_s} / UTC着地予測: {close_s}\n"
            f"稼働レジーム: {shock_lbl}\n"
            f"押し目候補: {dip_t} / 高値想定: {peak_t} / 突破トリガー: {bull_trig} → 目標 {bull_tgt} / 撤退ライン: {bear_trig}\n"
            f"先物需給(FR/OI): {deriv_lbl}\n"
            "【攻め】【守り】【警戒】の3行If-Thenルールと、強気・弱気シナリオを350文字以内で出力してください。"
        )
        res, mod = call_real_llm_api("暗号資産の現物トレード戦略を論理的に分析してください。", prompt, expect_json=False)
        if res:
            return res, f"🔵 Gemini AI生成アナリストメモ ({mod})"
    fallback = (
        f"🎯 If-Then 執行プレイブック（{style}・現物LONG専念）\n"
        f"・【攻め】IF {dip_t} 前後の押し目反発、または {bull_trig} 上抜け定着 → THEN 現物買いエントリーし {bull_tgt} を目標\n"
        f"・【守り】IF {bear_trig} 割れ（50xロング清算狩り帯下抜け） → THEN 機械的に逆指値撤退し資本を保全\n"
        f"・【警戒】IF {deriv_lbl} / {shock_lbl} → THEN レバレッジ清算連鎖によるヒゲに注意し2回分割指値で待機"
    )
    return fallback, "⚙️ クオンツ自動生成プレイブック（API未接続時フォールバック）"


# =========================================================================
# 7. メイン描画関数（CRYPTO DEEP DIVE v22.2 チャート仕様完全移植版）
# =========================================================================
def render_crypto_deep_dive_page(init_symbol: str = "BTC", init_style: str = "デイトレード"):
    _inject_crypto_dd_css()
    inject_force_scroll_top_js(st.session_state.get("scroll_top_trig", 0))

    STYLES = ["デイトレード", "スキャルピング", "スイングトレード", "バイ＆ホールド"]
    eff_style = init_style if init_style in STYLES else STYLES[0]

    # 1行目：タイトル ＋ 操作ガイド ＋ LABへ戻る
    h1, h2, h3 = st.columns([2.25, 0.85, 0.90])
    h1.markdown(
        '<div class="dd-cmd-header">'
        '<div class="dd-cmd-title">CRYPTO DEEP DIVE<span>v22.2</span></div>'
        '<div class="dd-cmd-sub">0msレイヤー切替・物理横拡大・OKX/Bybit WS・急変リロック</div>'
        '</div>',
        unsafe_allow_html=True,
    )
    with h2:
        with (st.popover("操作ガイド", use_container_width=True) if hasattr(st, "popover") else st.expander("操作ガイド")):
            st.markdown(
                '<div class="dd-guide-box"><b>CRYPTO DEEP DIVE v22.2 操作ガイド</b><br>'
                '1. <b>0ms クイックレイヤー切替:</b> チャート直上のチップ（予測ファン・清算帯・実板壁・Asia高安・PDH/PDL等）をタップすると、WS切断や再読み込みゼロで瞬時に重ね合わせできます。<br>'
                '2. <b>横拡大フルスクリーン物理再生成:</b> 「⛶ 横拡大」押下時にキャンバスを明示寸法で物理再生成＆バッファ検証するため、スマホ横持ちでも確実に全画面描画します。<br>'
                '3. <b>急騰・急落リアルタイムリロック:</b> 直近15分騰落率や出来高スパイクが閾値を超えると平均回帰を解除し、最新1分足を起点とした指数減衰モメンタム＋清算マグネット軌道へ自動切替します。<br>'
                '4. <b>音声＆電子音トリガー監視官:</b> チャート右上「🔇 音声OFF」をONにすると、Entry到達・+1.0R到達・TP到達・SL接近・クジラ大口約定を電子音と音声で即時通知します。</div>',
                unsafe_allow_html=True,
            )
    if h3.button("LABへ戻る", key="cdd_back_btn", use_container_width=True, type="secondary"):
        st.session_state["navigation_page"] = "TOP"
        st.session_state["scroll_top_trig"] = int(time.time() * 1000)
        st.rerun()

    # 2行目：銘柄 ＋ スタイル ＋ 15s自動 ＋ PC表示
    c1, c2, c3, c4 = st.columns([1.25, 1.35, 0.70, 0.70])
    in_sym = c1.text_input("銘柄", value=normalize_symbol(init_symbol), placeholder="BTC / SOL / PEPE", label_visibility="collapsed", key="cdd_sym_in")
    in_style = c2.selectbox("スタイル", STYLES, index=STYLES.index(eff_style), label_visibility="collapsed", key="cdd_style_in")
    auto_sync = c3.toggle("15s自動", value=True, key="cdd_auto_sync")
    pc_cockpit = c4.toggle("PC表示", value=False, key="cdd_pc_cockpit")

    sym = normalize_symbol(in_sym)
    meta = resolve_crypto_metadata(sym)
    usdjpy, usdjpy_diff = fetch_usdjpy_rate()
    fng = fetch_fear_and_greed()
    shared_entry = load_symbol_intel(sym)
    active_lab = shared_entry.get("lab_full") if isinstance(shared_entry.get("lab_full"), dict) else None

    frag_run_key = f"cdd_frag_runs_{sym}"
    st.session_state[frag_run_key] = 0

    static_cache_key = f"cdd_static_pack_{sym}"
    static_pack = st.session_state.get(static_cache_key)
    now_ts = time.time()
    if not isinstance(static_pack, dict) or (now_ts - float(static_pack.get("ts", 0.0))) > 300.0:
        with ThreadPoolExecutor(max_workers=4) as ex_st:
            f_1d = ex_st.submit(fetch_crypto_1d_cached, sym, 250)
            f_15m = ex_st.submit(fetch_crypto_15m_cached, sym, 600)
            f_5m_init = ex_st.submit(fetch_crypto_5m_cached, sym, 300)
            f_news = ex_st.submit(fetch_crypto_news_feed, sym)
            df_1d_st = f_1d.result()
            df_15m_st = f_15m.result()
            df_5m_st = f_5m_init.result()
            news_st = f_news.result()
        if df_1d_st is None or df_1d_st.empty:
            st.error(f"❌ シンボル `{sym}` の市場データを取得できませんでした。")
            return
        slot_stats_st = _compute_static_slot_stats(sym, df_15m_st, df_5m_st)
        hm_st = _compute_crypto_dow_heatmap(df_15m_st)
        static_pack = {
            "ts": now_ts,
            "df_1d": df_1d_st,
            "df_15m": df_15m_st,
            "slot_stats": slot_stats_st,
            "news_items": news_st,
            "hm": hm_st,
        }
        st.session_state[static_cache_key] = static_pack

    def _compute_fast_snap() -> dict:
        with ThreadPoolExecutor(max_workers=6) as ex:
            f_5m = ex.submit(fetch_crypto_5m_cached, sym, 300)
            f_1m = ex.submit(fetch_crypto_1m_cached, sym, 120)
            f_ob = ex.submit(fetch_orderbook_depth, sym, 40)
            f_drv = ex.submit(fetch_crypto_derivatives_metrics, sym)
            f_btc5 = ex.submit(fetch_crypto_5m_cached, "BTC", 150) if sym != "BTC" else None
            f_btc1 = ex.submit(fetch_crypto_1m_cached, "BTC", 30) if sym != "BTC" else None

            df_5m = f_5m.result()
            df_1m = f_1m.result()
            ob = f_ob.result()
            deriv = f_drv.result()
            btc_5m = f_btc5.result() if f_btc5 else df_5m
            btc_1m = f_btc1.result() if f_btc1 else df_1m

        df_1d = static_pack["df_1d"]
        df_15m = static_pack["df_15m"]
        news_items = static_pack["news_items"]

        traj = _build_crypto_trajectory(
            sym, df_1d, df_5m, df_15m, df_1m, btc_5m, btc_1m,
            deriv, ob, news_items, active_lab, static_pack["slot_stats"]
        )
        z1_pay = _build_crypto_1m_zoom_payload(df_1m, ob=ob, btc_shock_drift=traj["btc_shock_drift"])
        curr_px = float(traj["curr_px"])
        prev_px = float(traj["prev_px"])
        chg_pct = (curr_px - prev_px) / max(prev_px, 1e-12) * 100.0

        l_tp = float(active_lab.get("raw_tp", 0.0) or 0.0) if active_lab else 0.0
        l_sl = float(active_lab.get("raw_sl", 0.0) or 0.0) if active_lab else 0.0
        l_ent = float(active_lab.get("raw_vwap", curr_px) or curr_px) if active_lab else traj["dip_px"]
        tp_ref = round_crypto_px(l_tp if l_tp > curr_px * 1.002 else traj["bull_target"])
        sl_ref = round_crypto_px(l_sl if 0 < l_sl < curr_px * 0.998 else traj["bear_trig"])
        ent_ref = round_crypto_px(min(curr_px, max(l_ent, sl_ref * 1.005)))
        half_r_ref = round_crypto_px(ent_ref + max(ent_ref - sl_ref, curr_px * 0.004))

        mc_res = _run_vectorized_mc_crypto(
            curr_px, tp_ref, sl_ref, traj["bull_trig"], traj["bear_trig"],
            traj["rem_sigma_pct"], traj["rem_drift_pct"],
            step_sigmas=traj.get("rem_step_sigmas"), n_steps=36, n_paths=500
        )

        risk_u = max(curr_px - sl_ref, curr_px * 0.003)
        rew_u = max(tp_ref - curr_px, 0.0)
        rr_val = round(rew_u / risk_u, 2)
        be_wr = round((1.0 / (1.0 + max(rr_val, 0.1))) * 100.0, 1)
        tb_fpt = float(mc_res["tb_tp_prob"])
        edge_pct = round(tb_fpt - be_wr, 1)

        if rr_val < 0.8 or edge_pct <= -10.0:
            ev_st, ev_col = "飛びつき禁止（押し目待機）", "#ef4444"
        elif rr_val >= 1.4 and edge_pct >= 0.0:
            ev_st, ev_col = "絶好の期待値ゾーン（現物買い優位）", "#10b981"
        else:
            ev_st, ev_col = "標準レンジ（サポート引きつけ）", "#38bdf8"

        src_5m = df_5m.attrs.get("source", "OKX/Bybit") if (df_5m is not None and not df_5m.empty) else "YF"
        key_lv = compute_key_levels(
            df_1d, df_5m, ob=ob, liq_zones=traj.get("liq_zones"),
            asia_high=traj.get("asia_high"), asia_low=traj.get("asia_low")
        )
        vp28 = _compute_crypto_hires_vp28(df_1d, curr_px)
        lvn_zones = vp28.get("lvn_zones", []) if (isinstance(vp28, dict) and vp28.get("valid")) else []

        return {
            "valid": True,
            "df_1d": df_1d,
            "df_5m": df_5m,
            "deriv": deriv,
            "ob": ob,
            "key_levels": key_lv,
            "vp28": vp28,
            "lvn_zones": lvn_zones,
            "news_items": news_items,
            "traj": traj,
            "z1_pay": z1_pay,
            "curr_px": curr_px,
            "chg_pct": chg_pct,
            "ent_ref": ent_ref,
            "half_r_ref": half_r_ref,
            "tp_ref": tp_ref,
            "sl_ref": sl_ref,
            "mc_res": mc_res,
            "data_src": src_5m,
            "updated_jst": now_jst().strftime("%H:%M:%S"),
            "ev": {"status": ev_st, "color": ev_col, "rr": rr_val, "be_wr": be_wr, "tb_fpt": tb_fpt, "edge_pct": edge_pct},
        }

    snap = _compute_fast_snap()
    if not snap.get("valid"):
        st.error(f"❌ シンボル `{sym}` の市場データを取得できませんでした。")
        return

    traj = snap["traj"]
    z1_pay = snap["z1_pay"]
    deriv = snap["deriv"]
    ob = snap["ob"]
    key_lv = snap["key_levels"]
    vp28 = snap["vp28"]
    lvn_zones = snap["lvn_zones"]
    curr_px = snap["curr_px"]
    chg_pct = snap["chg_pct"]
    evp = snap["ev"]
    mc_res = snap["mc_res"]
    news_items = snap["news_items"]

    _render_live_clock(sync_interval=15, active=auto_sync, data_src=f"{snap['data_src']} ({snap['updated_jst']})")

    sh_mode = traj.get("shock_mode", "NORMAL")
    sh_col = traj.get("shock_color", "#38bdf8")
    sh_bg = "rgba(16,185,129,0.16)" if sh_mode == "SHOCK_SURGE" else ("rgba(239,68,68,0.18)" if sh_mode == "SHOCK_CRASH" else "#0b1120")
    st.markdown(
        f'<div class="dd-shock-banner" id="cdd-shock-banner" style="background:{sh_bg};border:1px solid {sh_col};color:{sh_col};">'
        f'<span>{html.escape(traj.get("shock_badge", ""))}</span>'
        f'<span style="color:#94a3b8;font-size:8.8px;">当日MAE: <b style="color:#e2e8f0;">{traj.get("mae_today_pct", 0.0):.2f}%</b> ｜ 帯内校正: <b style="color:#e2e8f0;">{traj.get("hist_cov_pct", 82.0):.0f}%</b> (x{traj.get("cal_scale", 1.0):.2f})</span>'
        f'</div>',
        unsafe_allow_html=True,
    )

    fng_col = "#10b981" if fng["value"] >= 55 else ("#ef4444" if fng["value"] <= 35 else "#fde047")
    btc_col = "#10b981" if traj["btc_lag_pct"] >= 0 else "#ef4444"
    fr_chip = ""
    if deriv.get("valid"):
        fr_v = deriv["funding_rate_pct"]
        oi_m = deriv["oi_usd"] / 1_000_000.0
        fr_chip = (
            f'<div class="dd-macro-chip"><span style="color:#64748b;">FR</span><span id="cdd-mac-fr" style="color:{deriv["edge_color"]};font-weight:800;">{fr_v:+.4f}%</span></div>'
            f'<div class="dd-macro-chip"><span style="color:#64748b;">OI(4h)</span><span id="cdd-mac-oi" style="color:#c084fc;font-weight:800;">${oi_m:,.1f}M ({deriv.get("oi_chg_4h_pct", 0):+.1f}%)</span></div>'
        )
    ob_chip = ""
    if ob.get("valid"):
        imb_v = float(ob.get("imbalance_pct", 0.0))
        ob_c = "#10b981" if imb_v >= 0 else "#ef4444"
        ob_chip = f'<div class="dd-macro-chip"><span style="color:#64748b;">板不均衡</span><span id="cdd-mac-ob" style="color:{ob_c};font-weight:800;">{imb_v:+.1f}%</span></div>'

    st.markdown(
        f'<div class="dd-macro-strip">'
        f'{fr_chip}'
        f'{ob_chip}'
        f'<div class="dd-macro-chip"><span style="color:#64748b;">F&G</span><span style="color:{fng_col};font-weight:800;">{fng["value"]} ({html.escape(fng["label"])})</span></div>'
        f'<div class="dd-macro-chip"><span style="color:#64748b;">対BTC相関/β</span><span style="color:#38bdf8;font-weight:800;">r={traj["btc_corr"]} / β={traj["btc_beta"]}</span></div>'
        f'<div class="dd-macro-chip"><span style="color:#64748b;">対BTC出遅れ</span><span id="cdd-mac-btclag" style="color:{btc_col};font-weight:800;">{traj["btc_lag_pct"]:+.2f}%</span></div>'
        f'<div class="dd-macro-chip"><span style="color:#64748b;">USD/JPY</span><span style="color:#fde047;font-weight:800;">¥{usdjpy:.2f} ({usdjpy_diff:+.2f}%)</span></div>'
        f'</div>',
        unsafe_allow_html=True,
    )

    aura_col = "#10b981" if traj["est_close_chg"] >= 0 else "#ef4444"
    chg_col = "#10b981" if chg_pct >= 0 else "#ef4444"
    df_1d = snap["df_1d"]
    hi_52 = float(df_1d["High"].max())
    lo_52 = float(df_1d["Low"].min())
    pos_52 = float(np.clip((curr_px - lo_52) / max(hi_52 - lo_52, 1e-12) * 100.0, 2.0, 98.0))

    st.markdown(
        f'<div class="dd-hero-card" id="cdd-hero-card" style="border-left-color:{aura_col};">'
        f'<div style="display:flex;justify-content:space-between;align-items:flex-start;gap:8px;">'
        f'<div style="min-width:0;flex:1;">'
        f'<div><span class="pill-badge">{sym}/USDT</span><span class="pill-badge"><span class="dd-led-dot" style="background:#38bdf8;"></span>{html.escape(in_style)}</span><span class="pill-badge">{html.escape(meta["genre"])}</span></div>'
        f'<div style="font-size:14.5px;font-weight:800;color:#f8fafc;margin-top:2px;">{html.escape(meta["name"])}</div>'
        f'<div style="font-size:9.3px;color:#64748b;">{html.escape(meta["theme"])}</div>'
        f'</div>'
        f'<div style="text-align:right;flex-shrink:0;">'
        f'<div id="cdd-live-px" style="font-family:\'JetBrains Mono\',monospace;font-size:16.5px;font-weight:800;color:#fff;line-height:1.15;">{fmt_usdt(curr_px)}</div>'
        f'<div id="cdd-live-jpy" style="font-family:\'JetBrains Mono\',monospace;font-size:10.8px;font-weight:700;color:#fde047;">{fmt_jpy(curr_px, usdjpy)}</div>'
        f'<div id="cdd-live-chg" style="font-family:\'JetBrains Mono\',monospace;font-size:10.2px;font-weight:700;color:{chg_col};">{chg_pct:+.2f}% (UTC日足比)</div>'
        f'</div></div>'
        f'<div style="margin-top:3px;"><div style="display:flex;justify-content:space-between;font-size:8.6px;color:#64748b;font-family:\'JetBrains Mono\',monospace;">'
        f'<span>1Y安 {fmt_usdt(lo_52)}</span><span style="color:#94a3b8;">レンジ位置 {pos_52:.0f}%</span><span>1Y高 {fmt_usdt(hi_52)}</span></div>'
        f'<div class="dd-range-track"><div class="dd-range-dot" style="left:{pos_52:.1f}%;"></div></div></div>'
        f'<div class="dd-winrate-bar">'
        f'<div><div class="dd-metric-lbl">UTC日足着地予測</div><div class="dd-metric-val" id="cdd-live-close" style="color:{aura_col};">{fmt_usdt(traj["est_close_px"])} ({traj["est_close_chg"]:+.2f}%)</div></div>'
        f'<div><div class="dd-metric-lbl">押し目候補(UTC)</div><div class="dd-metric-val" style="color:#38bdf8;">{traj["dip_time"]} ({fmt_usdt(traj["dip_px"])})</div></div>'
        f'<div><div class="dd-metric-lbl">高値想定(UTC)</div><div class="dd-metric-val" style="color:#fde047;">{traj["peak_time"]} ({fmt_usdt(traj["peak_px"])})</div></div>'
        f'<div><div class="dd-metric-lbl">非定常MC勝率</div><div class="dd-metric-val" id="cdd-live-mcwr" style="color:{evp["color"]};">{evp["tb_fpt"]:.1f}%</div></div>'
        f'</div></div>',
        unsafe_allow_html=True,
    )

    # メイン4タブバー（v22.2 統一スタイル）
    tab_opts = ["24h 1日軌道", "対BTC β・曜日", "先物需給・28VP", "AIメモ・ニュース"]
    if hasattr(st, "segmented_control"):
        active_tab = st.segmented_control("表示セクション", tab_opts, default=tab_opts[0], label_visibility="collapsed", key=f"cdd_main_sec_{sym}") or tab_opts[0]
    else:
        active_tab = st.radio("表示セクション", tab_opts, index=0, horizontal=True, label_visibility="collapsed", key=f"cdd_main_sec_{sym}")

    ent_ref, half_r_ref, tp_ref, sl_ref = snap["ent_ref"], snap["half_r_ref"], snap["tp_ref"], snap["sl_ref"]
    dca2_px = round_crypto_px(max(float(ob.get("bid_wall_px", 0.0)) * 1.0015 if ob.get("valid") else 0.0, traj["bear_trig"]))
    dca2_px = round_crypto_px(min(ent_ref * 0.996, max(dca2_px, sl_ref * 1.004)))
    avg_dca_px = round_crypto_px((ent_ref + dca2_px) * 0.5)
    eff_rr = round(max(tp_ref - avg_dca_px, 0.0) / max(avg_dca_px - sl_ref, avg_dca_px * 0.003), 2)

    if active_tab == "24h 1日軌道":
        if st.session_state.get(f"cdd_last_style_{sym}") != in_style:
            st.session_state[f"cdd_last_style_{sym}"] = in_style
            st.session_state[f"cdd_tf_{sym}"] = "1分足(直近90分ズーム)" if (in_style == "スキャルピング" and z1_pay.get("valid")) else "15分足(24h全体)"

        def _get_pos_ctx() -> dict:
            if not st.session_state.get(f"cdd_pos_act_{sym}", False):
                return {"active": False}
            p_ent = float(st.session_state.get(f"cdd_pent_{sym}", curr_px) or curr_px)
            p_qty = float(st.session_state.get(f"cdd_pqty_{sym}", round(100000.0 / max(curr_px * usdjpy, 1.0), 4)) or 0.0001)
            p_sl = float(st.session_state.get(f"cdd_psl_{sym}", sl_ref) or sl_ref)
            return {"active": True, "entry": p_ent, "qty": p_qty, "sl": p_sl}

        def _render_command_dock(key_pfx: str):
            st.markdown('<div class="dd-dock-wrap"><div class="dd-dock-head"><span>CRYPTO COMMAND DOCK (現物LONG専念)</span><span>4 MODES</span></div><div class="dd-dock-nav">', unsafe_allow_html=True)
            sel_dock = st.radio("コマンド", ["執行", "レーダー", "シナリオ", "計算"], index=0, horizontal=True, label_visibility="collapsed", key=f"cdd_dock_radio_{key_pfx}_{sym}")
            st.markdown('</div>', unsafe_allow_html=True)

            if sel_dock == "執行":
                st.markdown(
                    f'<div class="dd-fusion-cmd-card">'
                    f'<div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:4px;">'
                    f'<span style="font-size:10.5px;font-weight:900;color:#7dd3fc;">現物買い（SPOT LONG）2段階DCA＆OCOチケット</span>'
                    f'<span style="font-size:9.3px;color:#fde047;">2回約定平均: <b>{fmt_usdt(avg_dca_px)}</b> (実効RR 1:{eff_rr:.2f})</span></div>'
                    f'<div class="dd-fusion-grid">'
                    f'<div class="dd-fusion-cell"><div class="dd-metric-lbl">① 1回目押し目(50%)</div><div style="font-family:JetBrains Mono,monospace;font-size:10.2px;font-weight:800;color:#38bdf8;">{fmt_usdt(ent_ref)}<br><span style="font-size:8.8px;color:#94a3b8;">2回目:{fmt_usdt(dca2_px)}</span></div></div>'
                    f'<div class="dd-fusion-cell"><div class="dd-metric-lbl">② +1.0R 半分利確</div><div style="font-family:JetBrains Mono,monospace;font-size:10.2px;font-weight:800;color:#fde047;">{fmt_usdt(half_r_ref)}<br><span style="font-size:8.8px;color:#94a3b8;">{fmt_jpy(half_r_ref, usdjpy)}</span></div></div>'
                    f'<div class="dd-fusion-cell"><div class="dd-metric-lbl">③ 最終利確 TP</div><div style="font-family:JetBrains Mono,monospace;font-size:10.2px;font-weight:800;color:#10b981;">{fmt_usdt(tp_ref)}<br><span style="font-size:8.8px;color:#94a3b8;">{fmt_jpy(tp_ref, usdjpy)}</span></div></div>'
                    f'<div class="dd-fusion-cell"><div class="dd-metric-lbl">④ 厳格逆指値 SL</div><div style="font-family:JetBrains Mono,monospace;font-size:10.2px;font-weight:800;color:#ef4444;">{fmt_usdt(sl_ref)}<br><span style="font-size:8.8px;color:#94a3b8;">{fmt_jpy(sl_ref, usdjpy)}</span></div></div>'
                    f'</div></div>',
                    unsafe_allow_html=True,
                )
                _render_copy_toolbar([
                    {"label": "1回目", "val": str(ent_ref), "disp": fmt_usdt(ent_ref), "color": "#38bdf8"},
                    {"label": "2回目DCA", "val": str(dca2_px), "disp": fmt_usdt(dca2_px), "color": "#7dd3fc"},
                    {"label": "+1.0R", "val": str(half_r_ref), "disp": fmt_usdt(half_r_ref), "color": "#fde047"},
                    {"label": "TP", "val": str(tp_ref), "disp": fmt_usdt(tp_ref), "color": "#10b981"},
                    {"label": "SL", "val": str(sl_ref), "disp": fmt_usdt(sl_ref), "color": "#ef4444"},
                ], height=32)

                ed_sgn = "+" if evp["edge_pct"] >= 0 else ""
                st.markdown(
                    f'<div class="dd-ev-pulse" id="cdd-ev-card" style="border-left-color:{evp["color"]};">'
                    f'<div style="display:flex;justify-content:space-between;align-items:center;">'
                    f'<span style="font-size:9.8px;font-weight:900;color:#cbd5e1;">EV PULSE // 非定常ボラ500本MC物理確率</span>'
                    f'<span id="cdd-ev-st" style="font-family:JetBrains Mono,monospace;font-size:9.8px;font-weight:800;color:{evp["color"]};">{html.escape(evp["status"])}</span></div>'
                    f'<div class="dd-ev-pulse-grid">'
                    f'<div class="dd-ev-cell"><div class="dd-metric-lbl">二壁MC勝率</div><div id="cdd-ev-fpt" style="font-family:JetBrains Mono,monospace;font-size:11px;font-weight:800;color:{evp["color"]};">{evp["tb_fpt"]:.1f}%</div></div>'
                    f'<div class="dd-ev-cell"><div class="dd-metric-lbl">損益分岐勝率</div><div id="cdd-ev-bewr" style="font-family:JetBrains Mono,monospace;font-size:11px;font-weight:800;color:#cbd5e1;">{evp["be_wr"]:.1f}%</div></div>'
                    f'<div class="dd-ev-cell"><div class="dd-metric-lbl">現在RR比</div><div id="cdd-ev-rr" style="font-family:JetBrains Mono,monospace;font-size:11px;font-weight:800;color:#fde047;">1:{evp["rr"]:.2f}</div></div>'
                    f'<div class="dd-ev-cell"><div class="dd-metric-lbl">期待値エッジ</div><div id="cdd-ev-edge" style="font-family:JetBrains Mono,monospace;font-size:11px;font-weight:800;color:{evp["color"]};">{ed_sgn}{evp["edge_pct"]:.1f}%</div></div>'
                    f'</div></div>',
                    unsafe_allow_html=True,
                )

                pos_active = st.toggle("保有現物ポジション管理HUD（トレーリングSL案内付）", key=f"cdd_pos_act_{sym}", value=False)
                if pos_active:
                    pc1, pc2, pc3 = st.columns([1.2, 1.2, 1.2])
                    p_ent = pc1.number_input("取得単価(USDT)", min_value=1e-9, value=float(curr_px), format="%.6f", key=f"cdd_pent_{sym}")
                    p_qty = pc2.number_input("保有数量", min_value=0.0001, value=round(100000.0 / max(curr_px * usdjpy, 1.0), 4), format="%.4f", key=f"cdd_pqty_{sym}")
                    p_sl = pc3.number_input("逆指値SL(USDT)", min_value=1e-9, value=float(sl_ref), format="%.6f", key=f"cdd_psl_{sym}")
                    pnl_jpy = (curr_px - p_ent) * p_qty * usdjpy
                    pnl_pct = (curr_px - p_ent) / max(p_ent, 1e-12) * 100.0
                    r_unit = max(abs(p_ent - p_sl), curr_px * 0.002)
                    r_mult = (curr_px - p_ent) / r_unit
                    p_col = "#10b981" if pnl_jpy >= 0 else "#ef4444"

                    if r_mult >= 1.5:
                        trail_adv = f"🚀 +1.5R突破：SLを {fmt_usdt(round_crypto_px(p_ent + r_unit * 0.75))}（+0.75R利益確定圏）へ引き上げ推奨"
                    elif r_mult >= 1.0:
                        trail_adv = f"💰 +1.0R到達：数量の50%を利確し、残りのSLを買値 {fmt_usdt(round_crypto_px(p_ent * 1.0015))}（建値）へ移動推奨"
                    else:
                        trail_adv = f"🛡️ 初期防衛中：SL {fmt_usdt(p_sl)} を維持（+1.0R到達ライン: {fmt_usdt(round_crypto_px(p_ent + r_unit))}）"

                    st.markdown(
                        f'<div id="cdd-pos-card" class="dd-pos-hud{" loss" if pnl_jpy < 0 else ""}">'
                        f'<div style="display:flex;justify-content:space-between;font-size:10.5px;font-weight:800;">'
                        f'<span>SPOT POS // {fmt_qty(p_qty)} {sym} @ {fmt_usdt(p_ent)}</span>'
                        f'<span id="cdd-pos-pnl" style="color:{p_col};">{"+" if pnl_jpy >= 0 else "-"}¥{abs(pnl_jpy):,.0f} ({pnl_pct:+.2f}% / {r_mult:+.2f}R)</span></div>'
                        f'<div id="cdd-pos-adv" style="font-size:9.8px;color:#fde047;margin-top:3px;">{trail_adv}</div></div>',
                        unsafe_allow_html=True,
                    )
            elif sel_dock == "レーダー":
                sess = get_crypto_session_regime()
                st.markdown(f'<div class="dd-canary-banner"><b>🕒 {html.escape(sess["label"])}</b><br>{html.escape(sess["advice"])}</div>', unsafe_allow_html=True)
                confs = key_lv.get("confluences") or []
                if confs:
                    conf_html = "<br>".join(html.escape(c["label"]) for c in confs[:4])
                    st.markdown(f'<div class="dd-canary-banner" style="border-left-color:#c084fc;color:#f3e8ff;"><b>📐 MTFコンフルエンス（重複強抵抗・強支持帯）:</b><br>{conf_html}</div>', unsafe_allow_html=True)
                if deriv.get("valid"):
                    st.markdown(
                        f'<div class="dd-canary-banner{" bear" if deriv["funding_rate_pct"] >= 0.05 else ""}">'
                        f'<b>📊 先物需給エッジ（{html.escape(deriv["source"])} / OI ${deriv["oi_usd"] / 1e6:,.1f}M / 4h {deriv.get("oi_chg_4h_pct", 0):+.1f}%）:</b><br>{html.escape(deriv["edge_label"])}</div>',
                        unsafe_allow_html=True,
                    )
                if sym != "BTC" and abs(traj["btc_lag_pct"]) >= 0.4:
                    is_bull_lag = traj["btc_lag_pct"] > 0
                    st.markdown(
                        f'<div class="dd-canary-banner{" bear" if not is_bull_lag else ""}">'
                        f'<b>{"🚀 対BTC 買い出遅れ検知" if is_bull_lag else "⚠️ 対BTC 連れ安警戒"} ({traj["btc_lag_pct"]:+.2f}%):</b> '
                        f'直近1時間のBTC変動（β={traj["btc_beta"]}）に対して{sym}が{"出遅れており追従上昇余地" if is_bull_lag else "先行下落または連れ安リスク"}があります（予測軌道に反映済）。</div>',
                        unsafe_allow_html=True,
                    )
            elif sel_dock == "シナリオ":
                mp_sc = round(mc_res["p_range"] + mc_res["p_fade"], 1)
                bp_pct = (traj["bull_target"] - curr_px) / max(curr_px, 1e-12) * 100.0
                sp_pct = (traj["bear_target"] - curr_px) / max(curr_px, 1e-12) * 100.0
                st.markdown(
                    f'<div class="dd-sc-stack">'
                    f'<div class="dd-sc-card" style="border-left:2.5px solid #10b981;"><div class="dd-sc-top"><div><div style="font-weight:800;color:#6ee7b7;font-size:11px;">上振れ突破（配分 {mc_res["p_bull"]:.1f}%）</div><div style="font-size:9.8px;color:#cbd5e1;">トリガー: {fmt_usdt(traj["bull_trig"])} 超え</div></div><div style="text-align:right;"><div class="dd-sc-price" style="color:#10b981;">{fmt_usdt(traj["bull_target"])}</div><div class="dd-sc-pct" style="color:#10b981;">{bp_pct:+.2f}%</div></div></div><div class="dd-sc-bar-bg"><div class="dd-sc-bar-fill" style="width:{mc_res["p_bull"]:.1f}%;background:#10b981;"></div></div></div>'
                    f'<div class="dd-sc-card" style="border-left:2.5px solid #38bdf8;"><div class="dd-sc-top"><div><div style="font-weight:800;color:#7dd3fc;font-size:11px;">標準レンジ（配分 {mp_sc:.1f}%）</div><div style="font-size:9.8px;color:#cbd5e1;">押目 {traj["dip_time"]} → 高値 {traj["peak_time"]}</div></div><div style="text-align:right;"><div class="dd-sc-price" style="color:#7dd3fc;">{fmt_usdt(traj["est_close_px"])}</div><div class="dd-sc-pct" style="color:#38bdf8;">{traj["est_close_chg"]:+.2f}%</div></div></div><div class="dd-sc-bar-bg"><div class="dd-sc-bar-fill" style="width:{mp_sc:.1f}%;background:#38bdf8;"></div></div></div>'
                    f'<div class="dd-sc-card" style="border-left:2.5px solid #ef4444;"><div class="dd-sc-top"><div><div style="font-weight:800;color:#fca5a5;font-size:11px;">下振れ崩壊（配分 {mc_res["p_bear"]:.1f}%）</div><div style="font-size:9.8px;color:#cbd5e1;">トリガー: {fmt_usdt(traj["bear_trig"])} 割れ</div></div><div style="text-align:right;"><div class="dd-sc-price" style="color:#ef4444;">{fmt_usdt(traj["bear_target"])}</div><div class="dd-sc-pct" style="color:#ef4444;">{sp_pct:+.2f}%</div></div></div><div class="dd-sc-bar-bg"><div class="dd-sc-bar-fill" style="width:{mc_res["p_bear"]:.1f}%;background:#ef4444;"></div></div></div>'
                    f'</div>',
                    unsafe_allow_html=True,
                )
            else:
                st.markdown('<div class="dd-sec-hdr">現物ポジション適正数量電卓（日本円許容損失ベース）</div>', unsafe_allow_html=True)
                sc1, sc2 = st.columns(2)
                risk_jpy = sc1.number_input("1回の許容損失額 (円)", min_value=500, value=10000, step=1000, key=f"cdd_risk_jpy_{key_pfx}_{sym}")
                budget_jpy = sc2.number_input("投資予算上限 (円)", min_value=5000, value=300000, step=10000, key=f"cdd_bud_jpy_{key_pfx}_{sym}")
                risk_per_coin_jpy = max((curr_px - sl_ref) * usdjpy, curr_px * usdjpy * 0.005)
                opt_qty = min(risk_jpy / risk_per_coin_jpy, budget_jpy / max(curr_px * usdjpy, 1e-4))
                est_cost_jpy = opt_qty * curr_px * usdjpy
                st.markdown(
                    f'<div class="dd-ev-grid">'
                    f'<div class="dd-ev-cell"><div class="dd-metric-lbl">適正購入数量</div><div style="font-family:JetBrains Mono,monospace;font-size:11.5px;font-weight:800;color:#38bdf8;">{fmt_qty(opt_qty)} {sym}</div></div>'
                    f'<div class="dd-ev-cell"><div class="dd-metric-lbl">必要投資額(円)</div><div style="font-family:JetBrains Mono,monospace;font-size:11.5px;font-weight:800;color:#fde047;">¥{est_cost_jpy:,.0f}</div></div>'
                    f'<div class="dd-ev-cell"><div class="dd-metric-lbl">SL到達時損失</div><div style="font-family:JetBrains Mono,monospace;font-size:11.5px;font-weight:800;color:#ef4444;">-¥{min(risk_jpy, est_cost_jpy):,.0f}</div></div>'
                    f'</div>',
                    unsafe_allow_html=True,
                )
            st.markdown('</div>', unsafe_allow_html=True)

        def _render_chart_column_core(chart_h: int):
            pos_state = _get_pos_ctx()
            brk_list = traj.get("breaking_news") or []
            if brk_list:
                bn = brk_list[0]
                t_cls = "dd-breaking-ticker bull" if bn.get("sent") == "POS" else "dd-breaking-ticker"
                t_tag = f"速報材料 [{html.escape(bn.get('age_label', '速報'))}]"
                st.markdown(f'<div id="cdd-breaking-ticker" class="{t_cls}"><span style="font-weight:800;flex-shrink:0;">{t_tag}</span><span style="overflow:hidden;text-overflow:ellipsis;">{html.escape(bn.get("title", ""))}</span></div>', unsafe_allow_html=True)
            else:
                st.markdown('<div id="cdd-breaking-ticker" class="dd-breaking-ticker" style="display:none;"></div>', unsafe_allow_html=True)

            presets = ["📈 今の予測", "🔍 朝ロック検証", "🏦 清算・実板・節目"]
            p_col, tf_col = st.columns([2.4, 1.6])
            sel_preset = (p_col.pills("プリセット", presets, default="📈 今の予測", selection_mode="single", label_visibility="collapsed", key=f"cdd_preset_{sym}") or "📈 今の予測") if hasattr(p_col, "pills") else p_col.radio("プリセット", presets, index=0, horizontal=True, label_visibility="collapsed", key=f"cdd_preset_{sym}")
            sel_tf = tf_col.selectbox("表示足", ["15分足(24h全体)", "1分足(直近90分ズーム)"], label_visibility="collapsed", key=f"cdd_tf_{sym}")

            alert_ctx = {
                "symbol": sym,
                "entry_lo": round_crypto_px(ent_ref * 0.997),
                "entry_hi": round_crypto_px(ent_ref * 1.003),
                "half_r": half_r_ref,
                "tp": tp_ref,
                "sl": sl_ref,
            }

            _hb = lambda t, c, p="insideEndTop": {"formatter": t, "color": c, "fontSize": 8.0, "fontWeight": "bold", "position": p, "backgroundColor": "rgba(5,8,17,.88)", "padding": [1, 4], "borderRadius": 3, "distance": 4}

            def _build_now_and_pos_ml(cp: float) -> list:
                out_ml = []
                if cp and cp > 0:
                    out_ml.append({
                        "name": "NOW_LINE",
                        "yAxis": round_crypto_px(cp),
                        "lineStyle": {"color": "rgba(255,255,255,0.45)", "type": "dotted", "width": 1.0},
                        "label": {
                            "show": True,
                            "formatter": f"NOW {fmt_usdt(cp)}",
                            "position": "insideEndTop",
                            "color": "#050811",
                            "backgroundColor": "#38bdf8",
                            "fontFamily": "JetBrains Mono",
                            "fontSize": 8.4,
                            "fontWeight": "bold",
                            "padding": [1.5, 5],
                            "borderRadius": 3,
                            "distance": 3,
                        },
                    })
                if isinstance(pos_state, dict) and pos_state.get("active") and cp > 0:
                    pep = float(pos_state.get("entry", 0.0) or 0.0)
                    psl = float(pos_state.get("sl", 0.0) or 0.0)
                    if pep > 0 and abs(pep - cp) / cp <= 0.25:
                        out_ml.append({"yAxis": round_crypto_px(pep), "lineStyle": {"color": "#fde047", "type": "solid", "width": 1.2, "opacity": 0.75}, "label": _hb(f"MY ENTRY {fmt_usdt(pep)}", "#fde047", "insideEndTop")})
                    if psl > 0 and abs(psl - cp) / cp <= 0.25:
                        out_ml.append({"yAxis": round_crypto_px(psl), "lineStyle": {"color": "#f43f5e", "type": "dashed", "width": 1.2, "opacity": 0.75}, "label": _hb(f"MY SL {fmt_usdt(psl)}", "#fca5a5", "insideEndBottom")})
                return out_ml

            def _build_pdh_ml(cp: float) -> list:
                out_p = []
                for lbl, k, col, pos in (("HOD", "hod", "#f43f5e", "insideEndTop"), ("PDH", "pdh", "#fb7185", "insideEndTop"), ("PDL", "pdl", "#34d399", "insideEndBottom"), ("LOD", "lod", "#10b981", "insideEndBottom")):
                    px_v = key_lv.get(k)
                    if cp > 0 and px_v and float(px_v) > 0 and abs(float(px_v) - cp) / cp <= 0.12:
                        out_p.append({"yAxis": round_crypto_px(float(px_v)), "lineStyle": {"color": col, "type": "dashed", "width": 1.0, "opacity": 0.55}, "label": _hb(f"{lbl} {fmt_usdt(float(px_v))}", col, pos)})
                return out_p

            use_1m = bool(sel_tf == "1分足(直近90分ズーム)" and z1_pay.get("valid"))
            if use_1m:
                z1 = z1_pay
                base_ml_1m = _build_now_and_pos_ml(curr_px)
                ma1_data = []
                if len(z1["times"]) >= 11:
                    fut_s1 = z1["times"][-11]
                    fut_e1 = z1["times"][-1]
                    ma1_data.append([{"xAxis": fut_s1, "itemStyle": {"color": "rgba(56,189,248,0.035)"}}, {"xAxis": fut_e1}])
                    base_ml_1m.append({"xAxis": fut_s1, "lineStyle": {"color": "rgba(56,189,248,0.30)", "type": "solid", "width": 1.0}, "label": {"show": False}})

                tpsl_ml_1m = [
                    {"yAxis": tp_ref, "lineStyle": {"color": "#10b981", "type": "dashed", "width": 1.2, "opacity": 0.75}, "label": _hb(f"TP {fmt_usdt(tp_ref)}", "#6ee7b7", "insideStartTop")},
                    {"yAxis": half_r_ref, "lineStyle": {"color": "#facc15", "type": "dashed", "width": 1.0, "opacity": 0.65}, "label": _hb(f"+1.0R {fmt_usdt(half_r_ref)}", "#fde047", "insideMiddleTop")},
                    {"yAxis": sl_ref, "lineStyle": {"color": "#ef4444", "type": "dashed", "width": 1.2, "opacity": 0.75}, "label": _hb(f"SL {fmt_usdt(sl_ref)}", "#fca5a5", "insideStartBottom")},
                ]
                ob_ml_1m = []
                if ob.get("valid"):
                    if ob.get("ask_wall_px", 0) > 0:
                        ob_ml_1m.append({"yAxis": ob["ask_wall_px"], "lineStyle": {"color": "#f59e0b", "type": "solid", "width": 1.1, "opacity": 0.7}, "label": _hb(f"売壁 {fmt_usdt(ob['ask_wall_px'])}", "#fde047", "insideEndTop")})
                    if ob.get("bid_wall_px", 0) > 0:
                        ob_ml_1m.append({"yAxis": ob["bid_wall_px"], "lineStyle": {"color": "#0ea5e9", "type": "solid", "width": 1.1, "opacity": 0.7}, "label": _hb(f"買壁 {fmt_usdt(ob['bid_wall_px'])}", "#7dd3fc", "insideEndBottom")})
                pdh_ml_1m = _build_pdh_ml(curr_px)

                (nm_u1, col_u1, ls_u1, el_u1, z_u1), (nm_f1, col_f1, ls_f1, el_f1, z_f1), (nm_d1, col_d1, ls_d1, el_d1, z_d1) = _build_3way_branch_styles(z1["p_up"], z1["p_flat"], z1["p_down"])
                s_1m = [
                    {"id": "1分足", "name": "1分足", "type": "candlestick", "xAxisIndex": 0, "yAxisIndex": 0, "data": z1["ohlc"], "itemStyle": {"color": "#10b981", "color0": "#ef4444", "borderColor": "#10b981", "borderColor0": "#ef4444", "borderWidth": 1}, "z": 14},
                    {"id": "9EMA", "name": "9EMA", "type": "line", "xAxisIndex": 0, "yAxisIndex": 0, "data": z1["ema9"], "itemStyle": {"color": "#38bdf8"}, "lineStyle": {"color": "#38bdf8", "width": 1.2, "opacity": 0.65}, "smooth": 0.12, "showSymbol": False, "connectNulls": True, "z": 7},
                    {"id": "20EMA", "name": "20EMA", "type": "line", "xAxisIndex": 0, "yAxisIndex": 0, "data": z1["ema20"], "itemStyle": {"color": "#c084fc"}, "lineStyle": {"color": "#c084fc", "width": 1.2, "opacity": 0.60}, "smooth": 0.12, "showSymbol": False, "connectNulls": True, "z": 6},
                    {"id": "VWAP", "name": "VWAP", "type": "line", "xAxisIndex": 0, "yAxisIndex": 0, "data": z1["vwap"], "itemStyle": {"color": "#fbbf24"}, "lineStyle": {"color": "#fbbf24", "width": 1.2, "type": "dotted", "opacity": 0.65}, "showSymbol": False, "connectNulls": True, "z": 6},
                    {"id": nm_u1, "name": nm_u1, "type": "line", "xAxisIndex": 0, "yAxisIndex": 0, "data": z1["up_path"], "itemStyle": {"color": col_u1}, "lineStyle": ls_u1, "smooth": 0.15, "showSymbol": False, "connectNulls": True, "endLabel": el_u1, "z": z_u1},
                    {"id": nm_f1, "name": nm_f1, "type": "line", "xAxisIndex": 0, "yAxisIndex": 0, "data": z1["flat_path"], "itemStyle": {"color": col_f1}, "lineStyle": ls_f1, "smooth": 0.15, "showSymbol": False, "connectNulls": True, "endLabel": el_f1, "z": z_f1},
                    {"id": nm_d1, "name": nm_d1, "type": "line", "xAxisIndex": 0, "yAxisIndex": 0, "data": z1["down_path"], "itemStyle": {"color": col_d1}, "lineStyle": ls_d1, "smooth": 0.15, "showSymbol": False, "connectNulls": True, "endLabel": el_d1, "z": z_d1},
                    {"id": "1分出来高", "name": "1分出来高", "type": "bar", "xAxisIndex": 1, "yAxisIndex": 1, "data": z1["vol_bars"], "barMaxWidth": 5},
                    {"id": "疑似CVD", "name": "疑似CVD", "type": "line", "xAxisIndex": 1, "yAxisIndex": 2, "data": z1["cvd"], "itemStyle": {"color": "#22d3ee"}, "lineStyle": {"color": "#22d3ee", "width": 1.5}, "areaStyle": {"color": {"type": "linear", "x": 0, "y": 0, "x2": 0, "y2": 1, "colorStops": [{"offset": 0, "color": "rgba(34,211,238,0.14)"}, {"offset": 1, "color": "rgba(34,211,238,0.0)"}]}}, "showSymbol": False, "connectNulls": True},
                ]

                ovl_cat_1m = {
                    "cfg_sig": f"1m|{sym}|{sel_preset}",
                    "curr_px": float(curr_px),
                    "mark_host_series": "VWAP",
                    "vol_host_series": "1分出来高",
                    "chips": [
                        {"id": "tpsl", "label": "TP/SL/+1R", "has_data": True, "default_on": True},
                        {"id": "ob_walls", "label": "実板買壁/売壁", "has_data": bool(ob_ml_1m), "default_on": bool(sel_preset != "📈 今の予測")},
                        {"id": "pdh", "label": "PDH/PDL/HOD", "has_data": bool(pdh_ml_1m), "default_on": bool(sel_preset == "🏦 清算・実板・節目")},
                    ],
                    "base": {"series": s_1m, "markLines": base_ml_1m, "markAreas": ma1_data},
                    "layers": {
                        "tpsl": {"series": [], "markLines": tpsl_ml_1m, "markAreas": [], "heatAreas": []},
                        "ob_walls": {"series": [], "markLines": ob_ml_1m, "markAreas": [], "heatAreas": []},
                        "pdh": {"series": [], "markLines": pdh_ml_1m, "markAreas": [], "heatAreas": []},
                    },
                }

                _render_crypto_echarts(
                    {
                        "backgroundColor": "#050811",
                        "legend": {"show": False},
                        "axisPointer": {"link": [{"xAxisIndex": "all"}]},
                        "grid": [{"top": 12, "height": "65%", "left": 6, "right": 66, "containLabel": False}, {"top": "77%", "height": "17%", "left": 6, "right": 66, "containLabel": False}],
                        "xAxis": [
                            {"type": "category", "gridIndex": 0, "boundaryGap": True, "data": z1["times"], "axisLine": {"lineStyle": {"color": "rgba(148,163,184,.16)"}}, "axisLabel": {"show": False}},
                            {"type": "category", "gridIndex": 1, "boundaryGap": True, "data": z1["times"], "axisLine": {"lineStyle": {"color": "rgba(148,163,184,.16)"}}, "axisLabel": {"color": "#94a3b8", "fontSize": 9, "interval": "auto", "hideOverlap": True}},
                        ],
                        "yAxis": [
                            {"type": "value", "gridIndex": 0, "position": "right", "scale": True, "splitLine": {"lineStyle": {"color": "rgba(255,255,255,.04)"}}, "axisLabel": {"color": "#94a3b8", "fontSize": 8.5}},
                            {"type": "value", "gridIndex": 1, "show": False, "axisPointer": {"show": False}},
                            {"type": "value", "gridIndex": 1, "position": "right", "scale": True, "splitLine": {"show": False}, "axisLabel": {"color": "#22d3ee", "fontSize": 8}},
                        ],
                        "series": s_1m,
                    },
                    height=chart_h,
                    chart_key=f"cdd_1m_{sym}",
                    symbol=sym,
                    is_1m_mode=True,
                    usdjpy=usdjpy,
                    pos_ctx=pos_state,
                    alert_ctx=alert_ctx,
                    enable_ws=True,
                    band_bounds=traj.get("band_bounds"),
                    overlay_catalog=ovl_cat_1m,
                )
                _render_crypto_footer_card(traj, mc_res, z1["vwap"][-11] if len(z1["vwap"]) >= 11 else None, curr_px, is_1m_zoom=True, z1=z1, lvn_zones=lvn_zones, ob=ob, active_lab=active_lab)
            else:
                s3w = traj["short_3way"]
                la_i = traj["last_act_idx"]
                n_sl_tot = len(traj["slots"])

                # 常時表示コア markLines / markAreas（未来網掛け・セッション帯・NOWピル）
                base_ml_5m = _build_now_and_pos_ml(curr_px)
                base_ma_5m = [
                    [{"name": "アジア(JST9-15)", "xAxis": "00:00", "itemStyle": {"color": "rgba(56,189,248,.025)"}, "label": {"position": "insideBottom", "color": "rgba(125,211,252,.60)", "fontSize": 8}}, {"xAxis": "06:00"}],
                    [{"name": "ロンドン(JST15-22)", "xAxis": "06:00", "itemStyle": {"color": "rgba(168,85,247,.025)"}, "label": {"position": "insideBottom", "color": "rgba(216,180,254,.60)", "fontSize": 8}}, {"xAxis": "13:00"}],
                    [{"name": "NY(JST22-5)", "xAxis": "13:00", "itemStyle": {"color": "rgba(245,158,11,.035)"}, "label": {"position": "insideBottom", "color": "rgba(253,224,71,.65)", "fontSize": 8}}, {"xAxis": "20:00"}],
                ]
                if traj["has_actual"] and 0 <= la_i < n_sl_tot - 1:
                    now_slot_s = traj["slots"][la_i]
                    base_ml_5m.append({"xAxis": now_slot_s, "lineStyle": {"color": "rgba(56,189,248,0.32)", "type": "solid", "width": 1.0}, "label": {"show": False}})
                    base_ma_5m.append([
                        {"xAxis": now_slot_s, "itemStyle": {"color": "rgba(56,189,248,0.032)"}},
                        {"xAxis": traj["slots"][-1]},
                    ])

                # 重要ポイントデクラッター（押目・高値・NOW）
                rpts_all = [
                    {"name": "押目", "value": [traj["dip_time"], traj["dip_px"]], "itemStyle": {"color": "#10b981", "borderColor": "#050811", "borderWidth": 1}},
                    {"name": "高値", "value": [traj["peak_time"], traj["peak_px"]], "itemStyle": {"color": "#f43f5e", "borderColor": "#050811", "borderWidth": 1}},
                ]
                if traj["has_actual"] and la_i >= 0:
                    rpts_all.append({"name": "NOW", "value": [traj["slots"][la_i], traj["actual"][la_i]], "itemStyle": {"color": "#ffffff"}})
                decl_pts = _declutter_pulse_points(rpts_all, traj["slots"])
                now_pts = [pt for pt in decl_pts if str(pt.get("name", "")) == "NOW"]
                pin_pts = [pt for pt in decl_pts if str(pt.get("name", "")) != "NOW"]

                (nm_u5, col_u5, ls_u5, el_u5, z_u5), (nm_f5, col_f5, ls_f5, el_f5, z_f5), (nm_d5, col_d5, ls_d5, el_d5, z_d5) = _build_3way_branch_styles(s3w["p_up"], s3w["p_flat"], s3w["p_down"])

                s_base_5m = [
                    {"id": "VWAP", "name": "VWAP", "type": "line", "xAxisIndex": 0, "yAxisIndex": 0, "data": traj["vwap"], "itemStyle": {"color": "#fbbf24"}, "lineStyle": {"color": "#fbbf24", "width": 1.2, "type": "dotted", "opacity": 0.65}, "showSymbol": False, "connectNulls": True, "z": 6},
                    {"id": "朝ロック", "name": "朝ロック", "type": "line", "xAxisIndex": 0, "yAxisIndex": 0, "data": traj["locked_p50"], "itemStyle": {"color": "#c084fc"}, "lineStyle": {"color": "#c084fc", "width": 1.3, "type": "dashed", "opacity": 0.65}, "smooth": 0.15, "showSymbol": False, "connectNulls": True, "z": 8},
                    {"id": "ライブ修正", "name": "ライブ修正", "type": "line", "xAxisIndex": 0, "yAxisIndex": 0, "data": traj["live_p50"], "itemStyle": {"color": "#38bdf8"}, "lineStyle": {"color": "#38bdf8", "width": 2.1, "shadowBlur": 10, "shadowColor": "rgba(56,189,248,.45)"}, "smooth": 0.15, "showSymbol": False, "connectNulls": True, "z": 10},
                    {"id": "当日実測", "name": "当日実測", "type": "line", "xAxisIndex": 0, "yAxisIndex": 0, "data": traj["actual"], "itemStyle": {"color": "#ffffff"}, "lineStyle": {"color": "#ffffff", "width": 2.5, "shadowBlur": 8, "shadowColor": "rgba(255,255,255,.45)"}, "areaStyle": {"color": {"type": "linear", "x": 0, "y": 0, "x2": 0, "y2": 1, "colorStops": [{"offset": 0, "color": "rgba(255,255,255,0.14)"}, {"offset": 1, "color": "rgba(255,255,255,0.0)"}]}}, "showSymbol": False, "connectNulls": True, "z": 14},
                    {"id": nm_u5, "name": nm_u5, "type": "line", "xAxisIndex": 0, "yAxisIndex": 0, "data": s3w["up_path"], "itemStyle": {"color": col_u5}, "lineStyle": ls_u5, "smooth": 0.15, "showSymbol": False, "connectNulls": True, "endLabel": el_u5, "z": z_u5},
                    {"id": nm_f5, "name": nm_f5, "type": "line", "xAxisIndex": 0, "yAxisIndex": 0, "data": s3w["flat_path"], "itemStyle": {"color": col_f5}, "lineStyle": ls_f5, "smooth": 0.15, "showSymbol": False, "connectNulls": True, "endLabel": el_f5, "z": z_f5},
                    {"id": nm_d5, "name": nm_d5, "type": "line", "xAxisIndex": 0, "yAxisIndex": 0, "data": s3w["down_path"], "itemStyle": {"color": col_d5}, "lineStyle": ls_d5, "smooth": 0.15, "showSymbol": False, "connectNulls": True, "endLabel": el_d5, "z": z_d5},
                ]
                if pin_pts:
                    s_base_5m.append({"id": "重要ピン", "name": "重要ピン", "type": "scatter", "xAxisIndex": 0, "yAxisIndex": 0, "data": pin_pts, "symbolSize": 6, "label": {"show": True, "position": "top", "formatter": "{b}", "color": "#e2e8f0", "fontSize": 8.4, "fontWeight": "bold"}, "z": 14})
                s_base_5m.append({"id": "重要点", "name": "重要点", "type": "effectScatter", "xAxisIndex": 0, "yAxisIndex": 0, "data": now_pts, "symbolSize": 8, "rippleEffect": {"brushType": "stroke", "scale": 2.8}, "label": {"show": True, "position": "top", "formatter": "{b}", "color": "#ffffff", "fontSize": 8.8, "fontWeight": "bold"}, "z": 15})
                s_base_5m.extend([
                    {"id": "平均出来高", "name": "平均出来高", "type": "line", "xAxisIndex": 1, "yAxisIndex": 1, "data": traj["vols"], "lineStyle": {"color": "rgba(148,163,184,.28)", "width": 1.0, "type": "dashed"}, "showSymbol": False, "silent": True},
                    {"id": "当日出来高", "name": "当日出来高", "type": "bar", "xAxisIndex": 1, "yAxisIndex": 1, "data": [{"value": 0, "itemStyle": {"color": "transparent"}} if v is None else {"value": v, "itemStyle": {"color": "rgba(16,185,129,.50)" if d > 0 else "rgba(239,68,68,.50)"}} for v, d in zip(traj["actual_vols"], traj["actual_dirs"])], "barMaxWidth": 4},
                    {"id": "疑似CVD", "name": "疑似CVD", "type": "line", "xAxisIndex": 1, "yAxisIndex": 2, "data": traj["cvd_arr"], "itemStyle": {"color": "#22d3ee"}, "lineStyle": {"color": "#22d3ee", "width": 1.5}, "areaStyle": {"color": {"type": "linear", "x": 0, "y": 0, "x2": 0, "y2": 1, "colorStops": [{"offset": 0, "color": "rgba(34,211,238,0.14)"}, {"offset": 1, "color": "rgba(34,211,238,0.0)"}]}}, "showSymbol": False, "connectNulls": True},
                ])

                # 0ms クイックレイヤー構築
                use_locked_fan = bool(sel_preset == "🔍 朝ロック検証")
                f_p15, f_bd, f_p32, f_bdi = (traj["locked_p15"], traj["locked_bdiff"], traj["locked_p32"], traj["locked_bdiff_in"]) if use_locked_fan else (traj["live_p15"], traj["live_bdiff"], traj["live_p32"], traj["live_bdiff_in"])
                fan_series = [
                    {"id": "outer_base", "name": "outer_base", "type": "line", "xAxisIndex": 0, "yAxisIndex": 0, "data": f_p15, "stack": "fan_out", "lineStyle": {"opacity": 0}, "smooth": 0.15, "showSymbol": False, "connectNulls": True, "silent": True, "z": 1},
                    {"id": "10-90%分位帯", "name": "10-90%分位帯", "type": "line", "xAxisIndex": 0, "yAxisIndex": 0, "data": f_bd, "stack": "fan_out", "lineStyle": {"opacity": 0}, "areaStyle": {"color": "rgba(99,102,241,.07)"}, "smooth": 0.15, "showSymbol": False, "connectNulls": True, "silent": True, "z": 1},
                    {"id": "inner_base", "name": "inner_base", "type": "line", "xAxisIndex": 0, "yAxisIndex": 0, "data": f_p32, "stack": "fan_in", "lineStyle": {"opacity": 0}, "smooth": 0.15, "showSymbol": False, "connectNulls": True, "silent": True, "z": 2},
                    {"id": "コア帯", "name": "コア帯", "type": "line", "xAxisIndex": 0, "yAxisIndex": 0, "data": f_bdi, "stack": "fan_in", "itemStyle": {"color": "#38bdf8"}, "lineStyle": {"opacity": 0}, "areaStyle": {"color": "rgba(56,189,248,.14)"}, "smooth": 0.15, "showSymbol": False, "connectNulls": True, "silent": True, "z": 2},
                ]

                tpsl_ml = [
                    {"yAxis": tp_ref, "lineStyle": {"color": "#10b981", "type": "dashed", "width": 1.2, "opacity": 0.72}, "label": _hb(f"TP {fmt_usdt(tp_ref)}", "#6ee7b7", "insideStartTop")},
                    {"yAxis": half_r_ref, "lineStyle": {"color": "#facc15", "type": "dashed", "width": 1.0, "opacity": 0.62}, "label": _hb(f"+1.0R {fmt_usdt(half_r_ref)}", "#fde047", "insideMiddleTop")},
                    {"yAxis": sl_ref, "lineStyle": {"color": "#ef4444", "type": "dashed", "width": 1.2, "opacity": 0.72}, "label": _hb(f"SL {fmt_usdt(sl_ref)}", "#fca5a5", "insideStartBottom")},
                ]

                liq_ma = []
                for lz in traj.get("liq_zones", []):
                    bg_c = "rgba(16,185,129,.07)" if lz["dir"] == "UP" else "rgba(244,63,94,.07)"
                    tx_c = "#6ee7b7" if lz["dir"] == "UP" else "#fda4af"
                    liq_ma.append([{"name": lz["name"], "yAxis": lz["lo"], "itemStyle": {"color": bg_c}, "label": {"position": "insideRight", "color": tx_c, "fontSize": 7.8, "backgroundColor": "rgba(5,8,17,.85)", "padding": [1, 4], "borderRadius": 3}}, {"yAxis": lz["hi"]}])

                ob_ml = []
                if ob.get("valid"):
                    if ob.get("ask_wall_px", 0) > 0:
                        ob_ml.append({"yAxis": ob["ask_wall_px"], "lineStyle": {"color": "#f59e0b", "type": "solid", "width": 1.1, "opacity": 0.72}, "label": _hb(f"売壁 {fmt_usdt(ob['ask_wall_px'])} (${ob['ask_wall_usd'] / 1e3:,.0f}k)", "#fde047", "insideEndTop")})
                    if ob.get("bid_wall_px", 0) > 0:
                        ob_ml.append({"yAxis": ob["bid_wall_px"], "lineStyle": {"color": "#0ea5e9", "type": "solid", "width": 1.1, "opacity": 0.72}, "label": _hb(f"買壁 {fmt_usdt(ob['bid_wall_px'])} (${ob['bid_wall_usd'] / 1e3:,.0f}k)", "#7dd3fc", "insideEndBottom")})

                asia_ml = []
                if traj.get("asia_high"):
                    asia_ml.append({"yAxis": traj["asia_high"], "lineStyle": {"color": "#7dd3fc", "type": "dotted", "width": 1.0, "opacity": 0.65}, "label": _hb(f"Asia高 {fmt_usdt(traj['asia_high'])}", "#7dd3fc", "insideEndTop")})
                if traj.get("asia_low"):
                    asia_ml.append({"yAxis": traj["asia_low"], "lineStyle": {"color": "#fda4af", "type": "dotted", "width": 1.0, "opacity": 0.65}, "label": _hb(f"Asia安 {fmt_usdt(traj['asia_low'])}", "#fda4af", "insideEndBottom")})

                pdh_ml = _build_pdh_ml(curr_px)

                lvn_ma = []
                for lz in lvn_zones:
                    l_bg = "rgba(34,211,238,.045)" if lz.get("dir") == "UP" else "rgba(244,114,182,.045)"
                    l_tc = "#67e8f9" if lz.get("dir") == "UP" else "#f9a8d4"
                    lvn_ma.append([{"name": "LVN真空帯", "yAxis": lz["lo"], "itemStyle": {"color": l_bg}, "label": {"position": "insideMiddleTop", "color": l_tc, "fontSize": 7.6, "backgroundColor": "rgba(5,8,17,.88)", "padding": [1, 3], "borderRadius": 2}}, {"yAxis": lz["hi"]}])

                vwap_sd_series = [
                    {"id": "VWAP+1σ", "name": "VWAP+1σ", "type": "line", "xAxisIndex": 0, "yAxisIndex": 0, "data": traj["vwap_p1"], "lineStyle": {"color": "rgba(251,191,36,.50)", "width": 0.9, "type": "dashed"}, "showSymbol": False, "connectNulls": True, "z": 5},
                    {"id": "VWAP-1σ", "name": "VWAP-1σ", "type": "line", "xAxisIndex": 0, "yAxisIndex": 0, "data": traj["vwap_m1"], "lineStyle": {"color": "rgba(251,191,36,.50)", "width": 0.9, "type": "dashed"}, "showSymbol": False, "connectNulls": True, "z": 5},
                ] if traj["has_actual"] else []

                spikes_series = [
                    {"id": "出来高急増", "name": "出来高急増", "type": "scatter", "xAxisIndex": 0, "yAxisIndex": 0, "symbol": "diamond", "symbolSize": 7, "data": [{"value": [sp["time"], sp["price"]], "itemStyle": {"color": "#10b981" if sp["dir"] > 0 else "#ef4444", "borderColor": "#ffffff", "borderWidth": 1}} for sp in traj.get("vol_spikes", [])], "z": 12}
                ] if traj.get("vol_spikes") else []

                dip_peak_heat = []
                cdi, cpi = int(traj.get("dip_idx", 0)), int(traj.get("peak_idx", 0))
                dip_peak_heat.append([
                    {"name": "押目帯", "xAxis": traj["slots"][max(0, cdi - 1)], "y": "73.5%", "itemStyle": {"color": "rgba(16,185,129,.55)"}, "label": {"show": True, "position": "top", "distance": 1, "color": "#6ee7b7", "fontSize": 7.6, "backgroundColor": "rgba(5,8,17,.90)", "padding": [0, 3], "borderRadius": 2}},
                    {"xAxis": traj["slots"][min(n_sl_tot - 1, cdi + 1)], "y": "75.2%"},
                ])
                dip_peak_heat.append([
                    {"name": "利確帯", "xAxis": traj["slots"][max(0, cpi - 1)], "y": "73.5%", "itemStyle": {"color": "rgba(239,68,68,.55)"}, "label": {"show": True, "position": "top", "distance": 1, "color": "#fca5a5", "fontSize": 7.6, "backgroundColor": "rgba(5,8,17,.90)", "padding": [0, 3], "borderRadius": 2}},
                    {"xAxis": traj["slots"][min(n_sl_tot - 1, cpi + 1)], "y": "75.2%"},
                ])

                chips_5m = [
                    {"id": "fan", "label": "予測ファン", "has_data": True, "default_on": bool(sel_preset == "🔍 朝ロック検証")},
                    {"id": "tpsl", "label": "TP/SL/+1R", "has_data": True, "default_on": True},
                    {"id": "liq", "label": "50x清算帯", "has_data": bool(liq_ma), "default_on": bool(sel_preset == "🏦 清算・実板・節目")},
                    {"id": "ob_walls", "label": "実板買壁/売壁", "has_data": bool(ob_ml), "default_on": bool(sel_preset == "🏦 清算・実板・節目")},
                    {"id": "asia", "label": "Asia高安", "has_data": bool(asia_ml), "default_on": bool(sel_preset == "🏦 清算・実板・節目")},
                    {"id": "pdh", "label": "PDH/PDL/HOD", "has_data": bool(pdh_ml), "default_on": bool(sel_preset == "🏦 清算・実板・節目")},
                    {"id": "lvn", "label": "LVN真空帯", "has_data": bool(lvn_ma), "default_on": False},
                    {"id": "vwap_sd", "label": "VWAP±1σ", "has_data": bool(vwap_sd_series), "default_on": False},
                    {"id": "spikes", "label": "出来高急増◆", "has_data": bool(spikes_series), "default_on": False},
                    {"id": "dip_peak", "label": "押目・利確帯", "has_data": True, "default_on": False},
                ]

                ovl_cat_5m = {
                    "cfg_sig": f"5m|{sym}|{sel_preset}",
                    "curr_px": float(curr_px),
                    "mark_host_series": "ライブ修正",
                    "vol_host_series": "平均出来高",
                    "chips": chips_5m,
                    "base": {"series": s_base_5m, "markLines": base_ml_5m, "markAreas": base_ma_5m},
                    "layers": {
                        "fan": {"series": fan_series, "markLines": [], "markAreas": [], "heatAreas": []},
                        "tpsl": {"series": [], "markLines": tpsl_ml, "markAreas": [], "heatAreas": []},
                        "liq": {"series": [], "markLines": [], "markAreas": liq_ma, "heatAreas": []},
                        "ob_walls": {"series": [], "markLines": ob_ml, "markAreas": [], "heatAreas": []},
                        "asia": {"series": [], "markLines": asia_ml, "markAreas": [], "heatAreas": []},
                        "pdh": {"series": [], "markLines": pdh_ml, "markAreas": [], "heatAreas": []},
                        "lvn": {"series": [], "markLines": [], "markAreas": lvn_ma, "heatAreas": []},
                        "vwap_sd": {"series": vwap_sd_series, "markLines": [], "markAreas": [], "heatAreas": []},
                        "spikes": {"series": spikes_series, "markLines": [], "markAreas": [], "heatAreas": []},
                        "dip_peak": {"series": [], "markLines": [], "markAreas": [], "heatAreas": dip_peak_heat},
                    },
                }

                _render_crypto_echarts(
                    {
                        "backgroundColor": "#050811",
                        "legend": {"show": False},
                        "axisPointer": {"link": [{"xAxisIndex": "all"}]},
                        "grid": [{"top": 12, "height": "65%", "left": 6, "right": 66, "containLabel": False}, {"top": "77%", "height": "17%", "left": 6, "right": 66, "containLabel": False}],
                        "xAxis": [
                            {"type": "category", "gridIndex": 0, "boundaryGap": False, "data": traj["slots"], "axisLine": {"lineStyle": {"color": "rgba(148,163,184,.16)"}}, "axisLabel": {"show": False}},
                            {"type": "category", "gridIndex": 1, "boundaryGap": False, "data": traj["slots"], "axisLine": {"lineStyle": {"color": "rgba(148,163,184,.16)"}}, "axisLabel": {"color": "#94a3b8", "fontSize": 9, "interval": "auto", "hideOverlap": True}},
                        ],
                        "yAxis": [
                            {"type": "value", "gridIndex": 0, "position": "right", "scale": True, "splitLine": {"lineStyle": {"color": "rgba(255,255,255,.04)"}}, "axisLabel": {"color": "#94a3b8", "fontSize": 8.5}},
                            {"type": "value", "gridIndex": 1, "show": False, "axisPointer": {"show": False}},
                            {"type": "value", "gridIndex": 1, "position": "right", "scale": True, "splitLine": {"show": False}, "axisLabel": {"color": "#22d3ee", "fontSize": 8}},
                        ],
                        "series": s_base_5m,
                    },
                    height=chart_h,
                    chart_key=f"cdd_5m_{sym}",
                    symbol=sym,
                    is_1m_mode=False,
                    usdjpy=usdjpy,
                    pos_ctx=pos_state,
                    alert_ctx=alert_ctx,
                    enable_ws=True,
                    band_bounds=traj.get("band_bounds"),
                    overlay_catalog=ovl_cat_5m,
                )
                cur_vw_now = traj["vwap"][la_i] if (traj["has_actual"] and la_i >= 0) else None
                _render_crypto_footer_card(traj, mc_res, cur_vw_now, curr_px, is_1m_zoom=False, lvn_zones=lvn_zones, ob=ob, active_lab=active_lab)

        if pc_cockpit:
            left_col, right_col = st.columns([1.85, 1.0], gap="medium")
            with right_col:
                st.markdown('<div class="dd-cockpit-right">', unsafe_allow_html=True)
                _render_command_dock("pc")
                st.markdown('</div>', unsafe_allow_html=True)
            with left_col:
                _render_chart_column_core(480)
        else:
            _render_chart_column_core(420)
            _render_command_dock("mob")

    elif active_tab == "対BTC β・曜日":
        st.markdown('<div class="dd-sec-hdr">曜日 × 2時間枠 期待値ヒートマップ（UTC基準・過去15分足集計）</div>', unsafe_allow_html=True)
        hm = static_pack.get("hm") or {"valid": False}
        if hm.get("valid"):
            _render_crypto_echarts(
                {
                    "backgroundColor": "#050811",
                    "tooltip": {"position": "top", "backgroundColor": "rgba(5,8,17,.94)", "borderColor": "#38bdf8", "textStyle": {"color": "#f8fafc", "fontSize": 10.5}},
                    "grid": {"top": 12, "bottom": 45, "left": 8, "right": 14, "containLabel": True},
                    "xAxis": {"type": "category", "data": hm["x_labels"], "axisLabel": {"color": "#94a3b8", "fontSize": 9, "rotate": 35}},
                    "yAxis": {"type": "category", "data": hm["y_labels"], "axisLabel": {"color": "#e2e8f0", "fontSize": 10, "fontWeight": "bold"}},
                    "visualMap": {"min": -hm["vmax"], "max": hm["vmax"], "orient": "horizontal", "left": "center", "bottom": 0, "inRange": {"color": ["#dc2626", "#1e293b", "#10b981"]}},
                    "series": [{"type": "heatmap", "data": hm["data"]}],
                },
                height=240, chart_key=f"cdd_hm_{sym}", symbol=sym, is_dual_grid=False, enable_ws=False,
            )
        else:
            st.info("ヒートマップ集計用の過去データ蓄積中です。")

    elif active_tab == "先物需給・28VP":
        st.markdown('<div class="dd-sec-hdr">先物需給（FR / OI建玉）・実板オーダーブック壁・28分割 Volume Profile</div>', unsafe_allow_html=True)
        if deriv.get("valid"):
            st.markdown(
                f'<div class="dd-dark-box"><b>取引所:</b> {html.escape(deriv["source"])} ｜ '
                f'<b>現在Funding Rate:</b> <b style="color:{deriv["edge_color"]};">{deriv["funding_rate_pct"]:+.4f}%</b> (年率 {deriv["funding_rate_pct"] * 3 * 365:+.1f}%) ｜ '
                f'<b>未決済建玉(OI):</b> <b>${deriv["oi_usd"]:,.0f}</b> (4h変化: {deriv.get("oi_chg_4h_pct", 0):+.2f}%)<br>'
                f'<b>エッジ判定:</b> <span style="color:{deriv["edge_color"]};font-weight:800;">{html.escape(deriv["edge_label"])}</span></div>',
                unsafe_allow_html=True,
            )
        if ob.get("valid"):
            st.markdown(
                f'<div class="dd-dark-box"><b>現物板解析 ({html.escape(ob.get("source", "Spot"))} ±1.5%圏内):</b> '
                f'買板総額=<b>${ob["bid_band_usd"]:,.0f}</b> vs 売板総額=<b>${ob["ask_band_usd"]:,.0f}</b> （不均衡: <b>{ob["imbalance_pct"]:+.1f}%</b>）<br>'
                f'<b>最強買い壁:</b> <span style="color:#38bdf8;font-weight:800;">{fmt_usdt(ob["bid_wall_px"])}</span> (${ob["bid_wall_usd"]:,.0f}) ｜ '
                f'<b>最強売り壁:</b> <span style="color:#fde047;font-weight:800;">{fmt_usdt(ob["ask_wall_px"])}</span> (${ob["ask_wall_usd"]:,.0f})</div>',
                unsafe_allow_html=True,
            )
        if isinstance(vp28, dict) and vp28.get("valid"):
            _render_crypto_echarts(
                {
                    "backgroundColor": "#050811",
                    "grid": {"top": 16, "bottom": 20, "left": 8, "right": 14, "containLabel": True},
                    "xAxis": {"type": "value", "splitLine": {"lineStyle": {"color": "rgba(255,255,255,.06)"}}, "axisLabel": {"color": "#94a3b8", "fontSize": 9}},
                    "yAxis": {"type": "category", "data": vp28["labels"], "axisLabel": {"color": "#cbd5e1", "fontSize": 8.5, "interval": 1}},
                    "series": [{"type": "bar", "data": vp28["bars"], "barMaxWidth": 9, "markLine": {"symbol": ["none", "none"], "data": [{"yAxis": vp28["curr_bin_idx"], "lineStyle": {"color": "#ffffff", "type": "dashed", "width": 1.5}, "label": {"formatter": "現在値"}}]}}],
                },
                height=310, chart_key=f"cdd_vp28_{sym}", symbol=sym, is_dual_grid=False, enable_ws=False,
            )

    else:
        m_nonce = st.session_state.get(f"cdd_memo_nonce_{sym}", 0)
        m_txt, m_src = _generate_crypto_memo_cached(
            sym, meta["name"], fmt_usdt(curr_px), fmt_usdt(traj["est_close_px"]),
            traj["dip_time"], traj["peak_time"], fmt_usdt(traj["bull_trig"]), fmt_usdt(traj["bull_target"]),
            fmt_usdt(traj["bear_trig"]), in_style, deriv.get("edge_label", "-"), traj.get("shock_badge", "-"), m_nonce
        )
        st.markdown(f'<div class="dd-memo-box"><div style="font-size:9.5px;color:#7dd3fc;font-weight:800;margin-bottom:5px;">{html.escape(m_src)}</div>{html.escape(m_txt).replace(chr(10), "<br>")}</div>', unsafe_allow_html=True)
        if st.button("🔄 AIインベストメントメモを再生成", key=f"cdd_regen_{sym}", use_container_width=True):
            st.session_state[f"cdd_memo_nonce_{sym}"] = m_nonce + 1
            st.rerun()

        if news_items:
            st.markdown(f'<div class="dd-sec-hdr">{sym} 関連ニュース・カタリスト速報 ({len(news_items)}件)</div>', unsafe_allow_html=True)
            for n in news_items[:8]:
                sc = "#10b981" if n["sent"] == "POS" else ("#ef4444" if n["sent"] == "NEG" else "#94a3b8")
                st.markdown(
                    f'<div class="dd-dark-box" style="padding:6px 9px;margin-bottom:5px;">'
                    f'<span style="color:{sc};font-weight:800;">[{n["sent"]}]</span> '
                    f'<a href="{html.escape(n["link"])}" target="_blank" style="color:#f8fafc;text-decoration:none;font-weight:700;">{html.escape(n["title"])}</a> '
                    f'<span style="color:#64748b;font-size:9.5px;">({html.escape(n["source"])} / {html.escape(n["age_label"])})</span></div>',
                    unsafe_allow_html=True,
                )

    dd_summary_obj = {
        "symbol": sym,
        "style": in_style,
        "dd_score": int(np.clip(round(50 + traj["est_close_chg"] * 5.0 + (traj["short_3way"]["p_up"] - traj["short_3way"]["p_down"]) * 0.25), 10, 98)),
        "est_open_px": traj["est_open_px"],
        "est_close_px": traj["est_close_px"],
        "est_close_chg": traj["est_close_chg"],
        "dip_time": traj["dip_time"],
        "dip_px": traj["dip_px"],
        "peak_time": traj["peak_time"],
        "peak_px": traj["peak_px"],
        "short_3way": traj["short_3way"],
        "scenario_probs": mc_res,
        "shock_mode": traj.get("shock_mode", "NORMAL"),
        "updated_at": now_jst().strftime("%Y-%m-%d %H:%M:%S"),
    }
    sync_dd_to_shared(sym, dd_summary_obj, persist=True)

    if hasattr(st, "fragment") and auto_sync:
        @st.fragment(run_every="15s")
        def _cdd_live_patch():
            runs = int(st.session_state.get(frag_run_key, 0)) + 1
            st.session_state[frag_run_key] = runs
            if runs <= 1:
                return
            st_tick = _compute_fast_snap()
            if not st_tick.get("valid"):
                return
            tr_t = st_tick["traj"]
            z1_t = st_tick["z1_pay"]
            px_t = st_tick["curr_px"]
            chg_t = st_tick["chg_pct"]
            ev_t = st_tick["ev"]
            mc_t = st_tick["mc_res"]
            s3_t = tr_t["short_3way"]
            la_t = tr_t["last_act_idx"]

            aura_t = "#10b981" if tr_t["est_close_chg"] >= 0 else "#ef4444"
            chg_c_t = "#10b981" if chg_t >= 0 else "#ef4444"
            ed_sgn_t = "+" if ev_t["edge_pct"] >= 0 else ""
            is_1m_now = bool(st.session_state.get(f"cdd_tf_{sym}") == "1分足(直近90分ズーム)" and z1_t.get("valid"))

            cur_vw_t = (z1_t["vwap"][-11] if (is_1m_now and len(z1_t["vwap"]) >= 11) else (tr_t["vwap"][la_t] if (tr_t["has_actual"] and la_t >= 0) else None))
            b_cls_t, b_txt_t = _build_crypto_trans_banner(tr_t, cur_vw_t, px_t, is_1m_now, z1_t)

            dom_upd = {
                "cdd-live-px": {"text": fmt_usdt(px_t)},
                "cdd-live-jpy": {"text": fmt_jpy(px_t, usdjpy)},
                "cdd-live-chg": {"text": f"{chg_t:+.2f}% (UTC日足比)", "color": chg_c_t},
                "cdd-live-close": {"text": f"{fmt_usdt(tr_t['est_close_px'])} ({tr_t['est_close_chg']:+.2f}%)", "color": aura_t},
                "cdd-live-mcwr": {"text": f"{ev_t['tb_fpt']:.1f}%", "color": ev_t["color"]},
                "cdd-hero-card": {"borderColor": aura_t},
                "cdd-ev-card": {"borderColor": ev_t["color"]},
                "cdd-ev-st": {"text": ev_t["status"], "color": ev_t["color"]},
                "cdd-ev-fpt": {"text": f"{ev_t['tb_fpt']:.1f}%", "color": ev_t["color"]},
                "cdd-ev-bewr": {"text": f"{ev_t['be_wr']:.1f}%"},
                "cdd-ev-rr": {"text": f"1:{ev_t['rr']:.2f}"},
                "cdd-ev-edge": {"text": f"{ed_sgn_t}{ev_t['edge_pct']:.1f}%", "color": ev_t["color"]},
                "cdd-3w-up": {"text": f"▲上昇 {z1_t['p_up'] if is_1m_now else s3_t['p_up']}%"},
                "cdd-3w-fl": {"text": f"▶横ばい {z1_t['p_flat'] if is_1m_now else s3_t['p_flat']}%"},
                "cdd-3w-dn": {"text": f"▼下落 {z1_t['p_down'] if is_1m_now else s3_t['p_down']}%"},
                "cdd-trans-banner": {"text": b_txt_t, "className": b_cls_t},
                "cdd-prob-bar-bull": {"width": f"{mc_t['p_bull']}%"},
                "cdd-prob-bar-range": {"width": f"{mc_t['p_range']}%"},
                "cdd-prob-bar-fade": {"width": f"{mc_t['p_fade']}%"},
                "cdd-prob-bar-bear": {"width": f"{mc_t['p_bear']}%"},
                "cdd-prob-txt-bull": {"text": f"{mc_t['p_bull']:.1f}%"},
                "cdd-prob-txt-range": {"text": f"{mc_t['p_range']:.1f}%"},
                "cdd-prob-txt-fade": {"text": f"{mc_t['p_fade']:.1f}%"},
                "cdd-prob-txt-bear": {"text": f"{mc_t['p_bear']:.1f}%"},
            }

            if st.session_state.get(f"cdd_pos_act_{sym}", False):
                p_ent = float(st.session_state.get(f"cdd_pent_{sym}", px_t) or px_t)
                p_qty = float(st.session_state.get(f"cdd_pqty_{sym}", 1.0) or 1.0)
                p_sl = float(st.session_state.get(f"cdd_psl_{sym}", st_tick["sl_ref"]) or st_tick["sl_ref"])
                pnl_j = (px_t - p_ent) * p_qty * usdjpy
                pnl_p = (px_t - p_ent) / max(p_ent, 1e-12) * 100.0
                r_u = max(abs(p_ent - p_sl), px_t * 0.002)
                r_m = (px_t - p_ent) / r_u
                p_c = "#10b981" if pnl_j >= 0 else "#ef4444"
                dom_upd["cdd-pos-card"] = {"className": f"dd-pos-hud{' loss' if pnl_j < 0 else ''}"}
                dom_upd["cdd-pos-pnl"] = {"text": f"{'+' if pnl_j >= 0 else '-'}¥{abs(pnl_j):,.0f} ({pnl_p:+.2f}% / {r_m:+.2f}R)", "color": p_c}

            if is_1m_now:
                b_st1 = _build_3way_branch_styles(z1_t["p_up"], z1_t["p_flat"], z1_t["p_down"])
                _dispatch_live_patch(
                    f"cdd_1m_{sym}",
                    {
                        "curr_px": px_t,
                        "x_times": z1_t["times"],
                        "band_bounds": tr_t.get("band_bounds"),
                        "series_map": {
                            "1分足": z1_t["ohlc"],
                            "9EMA": z1_t["ema9"],
                            "20EMA": z1_t["ema20"],
                            "VWAP": z1_t["vwap"],
                            "上昇分岐": z1_t["up_path"],
                            "横ばい分岐": z1_t["flat_path"],
                            "下落分岐": z1_t["down_path"],
                            "1分出来高": z1_t["vol_bars"],
                            "疑似CVD": z1_t["cvd"],
                        },
                        "end_labels": {nm: el for nm, _, _, el, _ in b_st1},
                        "line_styles": {nm: ls for nm, _, ls, _, _ in b_st1},
                        "dom_updates": dom_upd,
                    },
                )
            else:
                rpts_p = [
                    {"name": "押目", "value": [tr_t["dip_time"], tr_t["dip_px"]], "itemStyle": {"color": "#10b981", "borderColor": "#050811", "borderWidth": 1}},
                    {"name": "高値", "value": [tr_t["peak_time"], tr_t["peak_px"]], "itemStyle": {"color": "#f43f5e", "borderColor": "#050811", "borderWidth": 1}},
                ]
                if tr_t["has_actual"] and la_t >= 0:
                    rpts_p.append({"name": "NOW", "value": [tr_t["slots"][la_t], tr_t["actual"][la_t]], "itemStyle": {"color": "#ffffff"}})
                decl_p = _declutter_pulse_points(rpts_p, tr_t["slots"])
                now_pts_p = [pt for pt in decl_p if str(pt.get("name", "")) == "NOW"]
                pin_pts_p = [pt for pt in decl_p if str(pt.get("name", "")) != "NOW"]
                vbars_p = [{"value": 0, "itemStyle": {"color": "transparent"}} if v is None else {"value": v, "itemStyle": {"color": "rgba(16,185,129,.50)" if d > 0 else "rgba(239,68,68,.50)"}} for v, d in zip(tr_t["actual_vols"], tr_t["actual_dirs"])]

                b_st5 = _build_3way_branch_styles(s3_t["p_up"], s3_t["p_flat"], s3_t["p_down"])
                _dispatch_live_patch(
                    f"cdd_5m_{sym}",
                    {
                        "curr_px": px_t,
                        "band_bounds": tr_t.get("band_bounds"),
                        "series_map": {
                            "outer_base": tr_t["live_p15"],
                            "10-90%分位帯": tr_t["live_bdiff"],
                            "inner_base": tr_t["live_p32"],
                            "コア帯": tr_t["live_bdiff_in"],
                            "当日実測": tr_t["actual"],
                            "ライブ修正": tr_t["live_p50"],
                            "朝ロック": tr_t["locked_p50"],
                            "VWAP": tr_t["vwap"],
                            "VWAP+1σ": tr_t["vwap_p1"],
                            "VWAP-1σ": tr_t["vwap_m1"],
                            "上昇分岐": s3_t["up_path"],
                            "横ばい分岐": s3_t["flat_path"],
                            "下落分岐": s3_t["down_path"],
                            "重要ピン": pin_pts_p,
                            "重要点": now_pts_p,
                            "当日出来高": vbars_p,
                            "疑似CVD": tr_t["cvd_arr"],
                        },
                        "end_labels": {nm: el for nm, _, _, el, _ in b_st5},
                        "line_styles": {nm: ls for nm, _, ls, _, _ in b_st5},
                        "dom_updates": dom_upd,
                    },
                )

        _cdd_live_patch()
