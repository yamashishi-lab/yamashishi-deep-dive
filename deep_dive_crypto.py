import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import numpy as np
import math, re, html, json, time, datetime
from concurrent.futures import ThreadPoolExecutor

from core_crypto import (
    now_jst, now_utc, normalize_symbol, resolve_crypto_metadata,
    fmt_usdt, fmt_jpy, fmt_dual_px, fmt_qty, get_crypto_session_regime,
    fetch_usdjpy_rate, fetch_fear_and_greed,
    fetch_crypto_5m_cached, fetch_crypto_1m_cached, fetch_crypto_1d_cached,
    fetch_crypto_news_feed, load_symbol_intel, sync_dd_to_shared,
    db_get, db_set, call_real_llm_api, load_gemini_cfg
)

CRYPTO_LEDGER_KEY = "crypto_dd_forecast_ledger_v1"

# =========================================================================
# 1. CSS（スマホ横並び最適化・低ノイズダークプロ端末）
# =========================================================================
def _inject_crypto_dd_css():
    css = (
        'html,body,.stApp,[data-testid="stAppViewContainer"],[data-testid="stHeader"]{background-color:#050811!important;color:#e2e8f0!important;}'
        '[data-stale="true"],[data-stale="false"]{opacity:1!important;transition:none!important;}'
        '[data-testid="stStatusWidget"]{display:none!important;}'
        'iframe{background-color:#050811!important;}'
        '.block-container{padding-top:0.55rem!important;padding-bottom:1.2rem!important;padding-left:0.65rem!important;padding-right:0.65rem!important;max-width:1440px!important;}'
        '.element-container{margin-bottom:0.22rem!important;}'
        '[data-testid="stHorizontalBlock"]{display:flex!important;flex-direction:row!important;flex-wrap:nowrap!important;align-items:center!important;gap:5px!important;width:100%!important;}'
        '[data-testid="stHorizontalBlock"]>[data-testid="stColumn"]{min-width:0!important;flex-shrink:1!important;}'
        '.dd-cmd-header{background:linear-gradient(135deg,#0b1120 0%,#0f172a 100%);border:1px solid rgba(56,189,248,.24);border-left:3.5px solid #38bdf8;border-radius:8px;padding:7px 10px;display:flex;flex-direction:column;justify-content:center;min-height:42px;box-sizing:border-box;}'
        '.dd-cmd-title{font-family:"JetBrains Mono",monospace;font-size:13.5px;font-weight:900;letter-spacing:.04em;color:#f8fafc;line-height:1.15;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}'
        '.dd-cmd-title span{color:#38bdf8;font-weight:800;margin-left:4px;}'
        '.dd-cmd-sub{font-size:9px;color:#94a3b8;margin-top:2px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}'
        'div[data-testid="stPopover"]>button{height:38px!important;min-height:38px!important;padding:0 8px!important;border-radius:8px!important;font-family:"JetBrains Mono",sans-serif!important;font-size:10.5px!important;font-weight:700!important;background:rgba(15,23,42,.92)!important;color:#cbd5e1!important;border:1px solid rgba(148,163,184,.22)!important;white-space:nowrap!important;}'
        'div[data-testid="stPopover"]>button svg{display:none!important;}'
        '.st-key-cdd_back_btn button[kind="secondary"]{height:38px!important;min-height:38px!important;padding:0 8px!important;border-radius:8px!important;font-family:"JetBrains Mono",sans-serif!important;font-size:10.5px!important;font-weight:800!important;background:linear-gradient(135deg,rgba(14,165,233,.16),rgba(56,189,248,.08))!important;border:1px solid rgba(56,189,248,.52)!important;color:#38bdf8!important;white-space:nowrap!important;}'
        '[data-testid="stToggle"]{background:#0b1120;border:1px solid rgba(148,163,184,.14);border-radius:7px;padding:0 6px!important;height:34px;display:flex;align-items:center;justify-content:center;box-sizing:border-box;}'
        '[data-testid="stToggle"] label{gap:4px!important;margin:0!important;align-items:center!important;}'
        '[data-testid="stToggle"] label p{font-family:"JetBrains Mono",sans-serif!important;font-size:9.8px!important;font-weight:700!important;color:#cbd5e1!important;white-space:nowrap!important;}'
        '[data-testid="stTextInput"] input,[data-testid="stSelectbox"]>div>div{background:#0b1120!important;border:1px solid rgba(148,163,184,.16)!important;border-radius:7px!important;min-height:34px!important;height:34px!important;font-family:"JetBrains Mono",monospace!important;font-size:11px!important;color:#f8fafc!important;padding-top:0!important;padding-bottom:0!important;}'
        '.pill-badge{display:inline-flex;align-items:center;gap:4px;font-family:"JetBrains Mono",monospace;font-size:9px;font-weight:700;padding:1.5px 6px;border-radius:4px;background:#111827;border:1px solid rgba(148,163,184,.14);color:#94a3b8;margin-right:4px;}'
        '.dd-led-dot{width:5px;height:5px;border-radius:50%;display:inline-block;flex-shrink:0;}'
        '.dd-macro-strip,.dd-status-strip,.dd-inst-ribbon,.dd-chip-ribbon{display:flex;flex-wrap:nowrap;overflow-x:auto;gap:4px;scrollbar-width:none;}'
        '.dd-macro-strip::-webkit-scrollbar,.dd-status-strip::-webkit-scrollbar,.dd-inst-ribbon::-webkit-scrollbar,.dd-chip-ribbon::-webkit-scrollbar,.dd-mtf-bar::-webkit-scrollbar{display:none;}'
        '.dd-macro-chip{flex-shrink:0;background:#0b1120;border:1px solid rgba(148,163,184,.12);border-radius:5px;padding:2px 6px;font-family:"JetBrains Mono",monospace;font-variant-numeric:tabular-nums;font-size:9.5px;display:inline-flex;align-items:center;gap:4px;}'
        '.dd-st-pill{flex-shrink:0;font-size:9.5px;font-weight:700;padding:2px 7px;border-radius:5px;background:#0b1120;border:1px solid rgba(148,163,184,.14);color:#cbd5e1;display:inline-flex;align-items:center;gap:4px;font-variant-numeric:tabular-nums;}'
        '.dd-hero-card{background:#0b1120;border:1px solid rgba(148,163,184,.14);border-left:3px solid #38bdf8;border-radius:8px;padding:7px 10px;margin:2px 0 4px 0;}'
        '.dd-winrate-bar{display:grid;grid-template-columns:repeat(4,1fr);gap:4px;background:#050811;border:1px solid rgba(148,163,184,.10);border-radius:6px;padding:4px 5px;margin-top:5px;text-align:center;}'
        '.dd-metric-val{font-family:"JetBrains Mono",monospace;font-variant-numeric:tabular-nums;font-size:11px;font-weight:800;color:#f8fafc;margin-top:1px;}'
        '.dd-metric-lbl{font-size:8.6px;color:#64748b;font-weight:700;}'
        '.dd-range-track{width:100%;height:3px;background:rgba(148,163,184,.14);border-radius:99px;position:relative;margin:3px 0 1px 0;}'
        '.dd-range-dot{width:7px;height:7px;background:#38bdf8;border:1.5px solid #050811;border-radius:50%;position:absolute;top:-2px;transform:translateX(-50%);}'
        '.dd-dock-wrap{background:#0b1120;border:1px solid rgba(148,163,184,.12);border-radius:8px;padding:6px 8px;margin:3px 0 5px 0;}'
        '.dd-dock-head{font-family:"JetBrains Mono",monospace;font-size:9px;font-weight:700;color:#64748b;letter-spacing:.05em;margin-bottom:4px;display:flex;justify-content:space-between;align-items:center;}'
        '.dd-dock-nav [data-testid="stRadio"]>div{display:grid!important;grid-template-columns:repeat(4,1fr)!important;gap:3px!important;background:#050811!important;padding:3px!important;border-radius:6px!important;border:1px solid rgba(148,163,184,.10)!important;width:100%!important;}'
        '.dd-dock-nav [data-testid="stRadio"] label{margin:0!important;padding:0!important;height:28px!important;min-height:28px!important;display:flex!important;align-items:center!important;justify-content:center!important;border-radius:5px!important;background:transparent!important;cursor:pointer!important;border:1px solid transparent!important;}'
        '.dd-dock-nav [data-testid="stRadio"] label>div:first-child{display:none!important;}'
        '.dd-dock-nav [data-testid="stRadio"] label p{font-family:"JetBrains Mono",sans-serif!important;font-size:11px!important;font-weight:700!important;color:#94a3b8!important;white-space:nowrap!important;margin:0!important;line-height:1!important;}'
        '.dd-dock-nav [data-testid="stRadio"] label:has(input:checked){background:rgba(56,189,248,.16)!important;border-color:rgba(56,189,248,.45)!important;}'
        '.dd-dock-nav [data-testid="stRadio"] label:has(input:checked) p{color:#38bdf8!important;font-weight:800!important;}'
        '.dd-fusion-cmd-card{background:#111827;border:1px solid rgba(56,189,248,.22);border-left:2.5px solid #38bdf8;border-radius:7px;padding:7px 9px;margin-bottom:5px;font-variant-numeric:tabular-nums;}'
        '.dd-fusion-grid,.dd-pos-grid,.dd-ev-pulse-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:4px;margin-top:5px;}'
        '.dd-fusion-cell,.dd-pos-cell,.dd-ev-cell{background:#050811;border:1px solid rgba(148,163,184,.09);border-radius:5px;padding:4px 5px;}'
        '.dd-pos-hud{background:#111827;border:1px solid rgba(148,163,184,.12);border-left:2.5px solid #10b981;border-radius:7px;padding:7px 9px;margin:4px 0 5px 0;font-variant-numeric:tabular-nums;}'
        '.dd-pos-hud.loss{border-left-color:#ef4444;}'
        '.dd-ev-pulse{background:#111827;border:1px solid rgba(148,163,184,.11);border-left:2.5px solid #38bdf8;border-radius:7px;padding:6px 8px;margin:4px 0 5px 0;font-variant-numeric:tabular-nums;}'
        '.dd-canary-banner{background:#111827;border:1px solid rgba(16,185,129,.25);border-left:2.5px solid #10b981;border-radius:6px;padding:5px 8px;margin-bottom:5px;font-size:10.5px;line-height:1.45;color:#d1fae5;}'
        '.dd-canary-banner.bear{border-color:rgba(239,68,68,.25);border-left-color:#ef4444;color:#fecaca;}'
        '.dd-mtf-bar{display:flex;align-items:center;justify-content:space-between;flex-wrap:nowrap;overflow-x:auto;gap:4px;background:#111827;border:1px solid rgba(148,163,184,.11);border-radius:6px;padding:4px 7px;margin-bottom:5px;scrollbar-width:none;}'
        '.dd-mtf-pills{display:inline-flex;align-items:center;gap:4px;flex-shrink:0;}'
        '.dd-mtf-led{font-family:"JetBrains Mono",monospace;font-variant-numeric:tabular-nums;font-size:9.3px;font-weight:800;padding:1.5px 5.5px;border-radius:4px;border:1px solid rgba(148,163,184,.14);background:#050811;display:inline-flex;align-items:center;gap:4px;flex-shrink:0;}'
        '.dd-mtf-sum{font-family:"JetBrains Mono",monospace;font-size:9.3px;font-weight:800;padding:1.5px 6px;border-radius:4px;background:#050811;border:1px solid rgba(148,163,184,.14);flex-shrink:0;}'
        '.dd-inst-pill-card{flex:1 0 116px;background:#111827;border:1px solid rgba(148,163,184,.10);border-radius:6px;padding:4.5px 7px;text-align:left;}'
        '.dd-ladder-wrap{background:#050811;border:1px solid rgba(148,163,184,.10);border-radius:6px;padding:5px 7px;font-family:"JetBrains Mono",monospace;font-variant-numeric:tabular-nums;}'
        '.dd-lad-row{display:flex;align-items:center;justify-content:space-between;gap:8px;padding:2.5px 6px;border-radius:4px;font-size:10px;margin-bottom:2px;background:#111827;}'
        '.dd-lad-now{display:flex;align-items:center;justify-content:space-between;padding:4px 7px;margin:3px 0;border-radius:4px;background:#111827;border:1px solid rgba(56,189,248,.35);font-size:10.5px;font-weight:800;color:#fff;}'
        '.dd-lad-bar-bg{width:46px;height:3.5px;background:rgba(148,163,184,.14);border-radius:99px;overflow:hidden;flex-shrink:0;}'
        '.dd-breaking-ticker{display:flex;align-items:center;gap:6px;background:#111827;border:1px solid rgba(239,68,68,.28);border-left:2.5px solid #ef4444;border-radius:5px;padding:3px 8px;margin-bottom:4px;font-size:10.2px;color:#fecaca;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}'
        '.dd-breaking-ticker.bull{border-color:rgba(16,185,129,.28);border-left-color:#10b981;color:#d1fae5;}'
        '.dd-sc-stack{display:grid;grid-template-columns:1fr;gap:6px;margin:5px 0 7px 0;}'
        '.dd-sc-card{background:#111827;border:1px solid rgba(148,163,184,.10);border-radius:7px;padding:7px 9px;}'
        '.dd-sc-top{display:flex;justify-content:space-between;align-items:flex-start;gap:8px;}'
        '.dd-sc-price{font-family:"JetBrains Mono",monospace;font-variant-numeric:tabular-nums;font-size:13.5px;font-weight:800;color:#f8fafc;}'
        '.dd-sc-pct{font-family:"JetBrains Mono",monospace;font-variant-numeric:tabular-nums;font-size:10.2px;font-weight:700;margin-top:2px;}'
        '.dd-sc-bar-bg{width:100%;height:3px;background:rgba(148,163,184,.12);border-radius:99px;margin-top:5px;overflow:hidden;}'
        '.dd-sc-bar-fill{height:100%;border-radius:99px;}'
        '.dd-3way-strip{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:6px;background:#0b1120;border:1px solid rgba(148,163,184,.12);border-radius:6px;padding:4px 8px;margin:3px 0 4px 0;font-family:"JetBrains Mono",monospace;font-variant-numeric:tabular-nums;font-size:10.2px;}'
        '.dd-legend-panel{background:#0b1120;border:1px solid rgba(148,163,184,.10);border-radius:7px;padding:5px 8px;margin:3px 0 5px 0;}'
        '.dd-trans-banner{font-size:10.3px;font-weight:700;line-height:1.4;padding:4px 7px;border-radius:4px;margin-bottom:4px;border-left:2.5px solid #38bdf8;background:#111827;color:#e2e8f0;}'
        '.dd-trans-banner.exp-up{border-left-color:#10b981;color:#d1fae5;}'
        '.dd-trans-banner.exp-down{border-left-color:#ef4444;color:#fecaca;}'
        '.dd-leg-pill{flex-shrink:0;display:inline-flex;align-items:center;gap:4px;background:#111827;border:1px solid rgba(148,163,184,.12);border-radius:4px;padding:1.5px 6.5px;font-size:9.2px;font-weight:700;color:#94a3b8;}'
        '.dd-prob-meter{background:#0b1120;border:1px solid rgba(148,163,184,.10);border-radius:7px;padding:6px 9px;margin:3px 0 6px 0;}'
        '.dd-prob-stack{display:flex;width:100%;height:6px;border-radius:99px;overflow:hidden;background:#050811;margin:4px 0 5px 0;border:1px solid rgba(148,163,184,.10);}'
        '.dd-prob-legend{display:grid;grid-template-columns:repeat(4,1fr);gap:4px;font-family:"JetBrains Mono",monospace;font-variant-numeric:tabular-nums;font-size:9.3px;text-align:center;}'
        '.dd-dow-grid{display:grid;grid-template-columns:repeat(7,1fr);gap:4px;margin-top:5px;}'
        '.dd-dow-cell{background:#111827;border:1px solid rgba(148,163,184,.10);border-radius:5px;padding:5px 3px;text-align:center;font-variant-numeric:tabular-nums;}'
        '.dd-dark-box{background:#0b1120;border:1px solid rgba(148,163,184,.10);padding:8px 10px;border-radius:7px;margin-bottom:7px;font-size:11px;line-height:1.58;color:#cbd5e1;}'
        '.dd-warn-box{background:#111827;border:1px solid rgba(239,68,68,.26);border-left:2.5px solid #ef4444;padding:7px 10px;border-radius:7px;margin-bottom:6px;font-size:11px;line-height:1.55;color:#fecaca;}'
        '.dd-quant-box{background:#111827;border:1px solid rgba(16,185,129,.24);border-left:2.5px solid #10b981;padding:7px 10px;border-radius:7px;margin-bottom:6px;font-size:11px;line-height:1.55;color:#d1fae5;}'
        '.dd-memo-box{background:#0b1120;border:1px solid rgba(148,163,184,.12);border-left:2.5px solid #38bdf8;padding:9px 11px;border-radius:7px;margin-bottom:8px;font-size:11.3px;line-height:1.68;color:#f1f5f9;}'
        '.dd-guide-box{background:#111827;border:1px solid rgba(56,189,248,.22);border-left:2.5px solid #38bdf8;padding:8px 10px;border-radius:7px;font-size:10.8px;line-height:1.6;color:#e0f2fe;}'
        '.dd-ev-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:4px;margin-top:6px;}'
        '.dd-ws-badge{display:flex;align-items:center;justify-content:space-between;background:#0b1120;border:1px solid rgba(16,185,129,.28);border-left:2.5px solid #10b981;border-radius:5px;padding:2.5px 8px;margin:1px 0 3px 0;font-family:"JetBrains Mono",monospace;font-size:9.5px;color:#6ee7b7;}'
        'iframe[height="0"]{display:none!important;height:0!important;margin:0!important;padding:0!important;}'
        '@media (min-width:768px){.dd-sc-stack{grid-template-columns:repeat(3,1fr);}}'
        '@media (max-width:640px){'
        '[data-testid="stHorizontalBlock"]:has([data-testid="stNumberInput"]),[data-testid="stHorizontalBlock"]:has([data-testid="stSlider"]){flex-wrap:wrap!important;}'
        '[data-testid="stHorizontalBlock"]:has([data-testid="stNumberInput"])>[data-testid="stColumn"],[data-testid="stHorizontalBlock"]:has([data-testid="stSlider"])>[data-testid="stColumn"]{flex:1 1 calc(50% - 4px)!important;min-width:calc(50% - 4px)!important;}'
        '.dd-fusion-grid,.dd-pos-grid,.dd-ev-pulse-grid,.dd-winrate-bar,.dd-prob-legend{grid-template-columns:repeat(2,1fr);}'
        '}'
    )
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)

# =========================================================================
# 2. 確率・モンテカルロ・コピーバー・ポジションHUD
# =========================================================================
def _norm_cdf(x: float) -> float:
    return 0.5 * math.erfc(-x / math.sqrt(2.0))

def _calc_first_passage_prob(curr_px: float, target_px: float, rem_sigma_pct: float, rem_drift_pct: float = 0.0) -> float:
    if curr_px <= 0 or target_px <= 0:
        return 0.0
    raw_dist = (target_px - curr_px) / curr_px
    if abs(raw_dist) <= 1e-6:
        return 99.0
    b, mu_t = (raw_dist, rem_drift_pct) if raw_dist > 0 else (-raw_dist, -rem_drift_pct)
    sig_t = max(rem_sigma_pct, 1e-4)
    prob = (_norm_cdf((-b + mu_t) / sig_t) + math.exp(min((2.0 * mu_t * b) / (sig_t ** 2), 50.0)) * _norm_cdf((-b - mu_t) / sig_t)) * 100.0
    return round(float(np.clip(prob, 1.0, 99.0)), 1)

def _calc_two_barrier_tp_prob(curr_px: float, tp_px: float, sl_px: float, rem_sigma_pct: float, rem_drift_pct: float = 0.0) -> float:
    if curr_px <= 0 or tp_px <= 0 or sl_px <= 0:
        return 0.0
    if curr_px <= sl_px:
        return 0.0
    if curr_px >= tp_px:
        return 99.0
    d_tp, d_sl, mu = math.log(tp_px / curr_px), math.log(curr_px / sl_px), rem_drift_pct
    sig2 = max(rem_sigma_pct ** 2, 1e-6)
    if abs(mu) < 1e-5:
        p_hit = d_sl / max(d_tp + d_sl, 1e-6)
    else:
        kd = (2.0 * mu) / sig2
        den = math.exp(np.clip(kd * (d_tp + d_sl), -40.0, 40.0)) - 1.0
        p_hit = (math.exp(np.clip(kd * d_sl, -40.0, 40.0)) - 1.0) / den if abs(den) > 1e-9 else (d_sl / max(d_tp + d_sl, 1e-6))
    p_tp = _calc_first_passage_prob(curr_px, tp_px, rem_sigma_pct, rem_drift_pct) / 100.0
    p_sl = _calc_first_passage_prob(curr_px, sl_px, rem_sigma_pct, rem_drift_pct) / 100.0
    return round(float(np.clip(min(p_hit * min(1.0, p_tp + p_sl * (1.0 - p_tp)), p_tp) * 100.0, 1.0, 99.0)), 1)

def _run_vectorized_mc_crypto(curr_px: float, tp_px: float, sl_px: float, bull_trig: float, bear_trig: float, rem_sigma_pct: float, rem_drift_pct: float, n_steps: int = 36, n_paths: int = 500) -> dict:
    if curr_px <= 0:
        return {"valid": False, "tb_tp_prob": 50.0, "tp_touch_prob": 50.0, "sl_touch_prob": 50.0, "p_bull": 25.0, "p_range": 45.0, "p_fade": 10.0, "p_bear": 20.0}
    n_rem = max(4, min(int(n_steps), 96))
    step_sig = max(rem_sigma_pct / math.sqrt(n_rem), 0.0005)
    step_mu = rem_drift_pct / n_rem
    rng = np.random.default_rng(42)
    z_t = rng.standard_t(5, size=(n_paths, n_rem)) / math.sqrt(5.0 / 3.0)
    rets = np.clip(step_mu + step_sig * z_t, -0.18, 0.18)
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

def _render_live_clock(sync_interval: int = 15, active: bool = True):
    dot_col, st_lbl, b_col, l_col = ("#10b981", "LIVE SYNC", "rgba(16,185,129,.22)", "#6ee7b7") if active else ("#64748b", "STATIC HOLD", "rgba(148,163,184,.12)", "#94a3b8")
    r_html = f'PATCH <span id="cd" class="cnt">{sync_interval}s</span>' if active else '<span>手動同期モード</span>'
    components.html(f"""<!DOCTYPE html><html><head><meta charset="UTF-8"><style>html,body{{width:100%;margin:0;padding:0;background:#050811;font-family:'JetBrains Mono',monospace;font-variant-numeric:tabular-nums;}}.bar{{display:flex;justify-content:space-between;align-items:center;background:#0b1120;border:1px solid {b_col};border-radius:6px;padding:2px 8px;font-size:9.3px;color:#e2e8f0;}}.dot{{width:5px;height:5px;background:{dot_col};border-radius:50%;display:inline-block;margin-right:5px;}}.left{{display:flex;align-items:center;color:{l_col};font-weight:700;}}.right{{color:#64748b;font-size:8.8px;}}.cnt{{color:#38bdf8;font-weight:700;}}</style></head><body><div class="bar"><div class="left"><span class="dot"></span>{st_lbl} <span id="clk" style="margin-left:6px;color:#f8fafc;">--:--:--</span> JST</div><div class="right">{r_html}</div></div><script>var rem={sync_interval},act={'true' if active else 'false'};window.addEventListener('message',function(ev){{try{{if(ev&&ev.data&&ev.data.type==='DD_CLOCK_RESET'){{rem=Number(ev.data.interval)||15;var cd=document.getElementById('cd');if(cd&&act)cd.textContent=rem+'s';}}}}catch(e){{}}}});function tick(){{var n=new Date(),j=new Date(n.getTime()+(n.getTimezoneOffset()+540)*60000);document.getElementById('clk').textContent=String(j.getHours()).padStart(2,'0')+':'+String(j.getMinutes()).padStart(2,'0')+':'+String(j.getSeconds()).padStart(2,'0');if(act){{var cd=document.getElementById('cd');if(cd)cd.textContent=rem+'s';rem=rem>1?rem-1:{sync_interval};}}}}tick();setInterval(tick,1000);</script></body></html>""", height=22)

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
# 3. ECharts 描画エンジン（OKX 公開WebSocket 直結 + 非破壊パッチ + 横画面FS）
# =========================================================================
def _render_crypto_echarts(
    option_dict: dict,
    height: int = 380,
    chart_key: str = "cdd_default",
    ws_inst_id: str = "BTC-USDT",
    is_1m_mode: bool = False,
    usdjpy: float = 150.0,
    pos_ctx: dict = None,
    alert_ctx: dict = None,
):
    opt_json = json.dumps(option_dict, ensure_ascii=False)
    safe_ck = re.sub(r"[^A-Za-z0-9_\-]", "_", str(chart_key or "cdd_default"))
    ws_inst_js = json.dumps(str(ws_inst_id or "BTC-USDT").strip().upper())
    is_1m_js = "true" if is_1m_mode else "false"
    usdjpy_js = float(usdjpy or 150.0)
    pos_ctx_js = json.dumps(pos_ctx if isinstance(pos_ctx, dict) else {"active": False}, ensure_ascii=False)
    alert_ctx_js = json.dumps(alert_ctx if isinstance(alert_ctx, dict) else {}, ensure_ascii=False)

    html_code = f"""<!DOCTYPE html><html><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0">
    <script src="https://cdn.jsdelivr.net/npm/echarts@5.4.3/dist/echarts.min.js"></script>
    <style>html,body{{width:100%;height:100%;margin:0;padding:0;background:#050811;overflow:hidden;}}#wrap{{display:flex;flex-direction:column;width:100%;height:100%;background:#050811;overflow:hidden;}}#wrap.force-landscape{{position:fixed!important;top:0!important;left:100vw!important;transform:rotate(90deg)!important;transform-origin:top left!important;z-index:999999!important;}}#top-bar{{height:26px;min-height:26px;max-height:26px;background:#0b1120;border-bottom:1px solid rgba(148,163,184,.10);display:flex;align-items:center;justify-content:space-between;gap:5px;padding:0 6px;box-sizing:border-box;flex-shrink:0;}}#hud-line{{flex:1;min-width:0;font-family:'JetBrains Mono',monospace;font-variant-numeric:tabular-nums;font-size:9.5px;color:#94a3b8;white-space:nowrap;overflow-x:auto;scrollbar-width:none;}}#hud-line::-webkit-scrollbar{{display:none;}}#hud-line b{{color:#f8fafc;}}#ctrl-bar{{display:inline-flex;align-items:center;gap:4px;flex-shrink:0;}}#snd-btn,#rst-btn,#fs-btn{{background:#111827;color:#7dd3fc;border:1px solid rgba(56,189,248,.32);border-radius:4px;padding:1.5px 6px;font-size:9px;font-weight:700;cursor:pointer;font-family:'JetBrains Mono',sans-serif;line-height:1.2;}}#snd-btn{{border-color:rgba(148,163,184,.28);color:#94a3b8;}}#c{{flex:1;min-height:0;width:100%;background:#050811;}}</style>
    </head><body><div id="wrap"><div id="top-bar"><div id="ws-live-badge" style="display:inline-flex;align-items:center;background:#111827;border:1px solid rgba(56,189,248,.35);border-radius:4px;padding:1px 5px;font-family:'JetBrains Mono',monospace;font-size:9px;flex-shrink:0;">WS接続中</div><div id="hud-line">👆 タップ / ホバーで精密数値表示</div><div id="ctrl-bar"><button id="snd-btn" onclick="toggleSound()">🔇 音声OFF</button><button id="rst-btn" onclick="resetZoom()">↺</button><button id="fs-btn" onclick="toggleFS()">⛶ 横拡大</button></div></div><div id="c"></div></div><script>
      var CHART_KEY = {json.dumps(safe_ck)};
      var STORAGE_KEY = 'cdd_dz_' + CHART_KEY;
      var OKX_INST = {ws_inst_js};
      var IS_1M_MODE = {is_1m_js};
      var USDJPY = {usdjpy_js};
      var POS_CTX = {pos_ctx_js};
      var ALERT_CTX = {alert_ctx_js};
      var isUserHovering = false;
      var osOrientationLocked = false;
      var latestPx = null;
      var prevTickPx = null;
      var dirty = false;
      var soundEnabled = false;
      try {{ soundEnabled = (sessionStorage.getItem('cdd_sound_enabled') === '1'); }} catch (e) {{}}
      var audioCtx = null;
      var lastAlertTs = {{}};

      function fmtPx(v) {{
        var n = Number(v);
        if (isNaN(n)) return '-';
        if (Math.abs(n) >= 1000) return '$' + n.toLocaleString(undefined, {{minimumFractionDigits:2, maximumFractionDigits:2}});
        if (Math.abs(n) >= 1) return '$' + n.toFixed(3);
        if (Math.abs(n) >= 0.01) return '$' + n.toFixed(4);
        return '$' + n.toFixed(6);
      }}

      var el = document.getElementById('c'), wrap = document.getElementById('wrap'), btn = document.getElementById('fs-btn');
      var chart = echarts.init(el, 'dark', {{ renderer: 'canvas', devicePixelRatio: Math.min(window.devicePixelRatio || 2, 3) }});
      var opt = {opt_json};
      opt.animationDuration = 200;
      opt.animationDurationUpdate = 160;
      if (opt.legend) {{
        Object.assign(opt.legend, {{ type: 'scroll', top: 2, left: 6, right: 8, pageIconColor: '#7dd3fc', pageIconInactiveColor: '#475569', pageTextStyle: {{ color: '#94a3b8', fontSize: 9 }} }});
      }}
      opt.tooltip = {{
        trigger: 'axis', confine: true, backgroundColor: 'transparent', borderWidth: 0, padding: 0,
        extraCssText: 'display:none !important;pointer-events:none !important;',
        axisPointer: {{ type: 'cross', lineStyle: {{ color: 'rgba(56,189,248,0.5)', type: 'dashed', width: 1 }} }},
        formatter: function(params) {{
          var hudEl = document.getElementById('hud-line');
          if (!params || !params.length || !hudEl) return '';
          var parts = ['<span style="color:#7dd3fc;font-weight:800;">' + params[0].axisValue + '</span>'];
          for (var i = 0; i < params.length; i++) {{
            var p = params[i];
            if (p.seriesName === '1分足' && Array.isArray(p.value) && p.value.length >= 5) {{
              var o = Number(p.value[1]), c = Number(p.value[2]), l = Number(p.value[3]), h = Number(p.value[4]);
              if (!isNaN(o)) parts.push('始:<b>' + fmtPx(o) + '</b> 高:<b>' + fmtPx(h) + '</b> 安:<b>' + fmtPx(l) + '</b> 終:<b>' + fmtPx(c) + '</b>');
            }} else if (['当日実測','ライブ修正','朝ロック','VWAP','上昇分岐','横ばい分岐','下落分岐','9EMA','20EMA'].indexOf(p.seriesName) >= 0 && p.value != null) {{
              parts.push('<span style="color:' + p.color + ';">●</span>' + p.seriesName + ':<b>' + fmtPx(p.value) + '</b>');
            }}
          }}
          hudEl.innerHTML = parts.join(' ');
          return '';
        }}
      }};

      var savedZoom = null;
      try {{
        var rz = sessionStorage.getItem(STORAGE_KEY);
        if (rz) {{
          var pz = JSON.parse(rz);
          if (pz && typeof pz.start === 'number' && typeof pz.end === 'number') savedZoom = pz;
        }}
      }} catch (e) {{}}
      var zs = savedZoom ? savedZoom.start : 0, ze = savedZoom ? savedZoom.end : 100;
      opt.dataZoom = [
        {{ type: 'inside', xAxisIndex: [0, 1], filterMode: 'none', throttle: 16, start: zs, end: ze }},
        {{ type: 'slider', show: false, xAxisIndex: [0, 1], filterMode: 'none', throttle: 16, height: 16, bottom: 5, start: zs, end: ze }}
      ];
      chart.setOption(opt);

      chart.getZr().on('mousemove', function() {{ isUserHovering = true; }});
      chart.getZr().on('globalout', function() {{ isUserHovering = false; }});
      chart.on('datazoom', function() {{
        try {{
          var d0 = chart.getOption().dataZoom[0];
          if (typeof d0.start === 'number' && typeof d0.end === 'number') sessionStorage.setItem(STORAGE_KEY, JSON.stringify({{ start: d0.start, end: d0.end }}));
        }} catch (e) {{}}
      }});

      function resetZoom() {{
        try {{ sessionStorage.removeItem(STORAGE_KEY); }} catch (e) {{}}
        chart.dispatchAction({{ type: 'dataZoom', start: 0, end: 100 }});
      }}

      function playBeep(freq, durMs) {{
        if (!soundEnabled) return;
        try {{
          if (!audioCtx) {{
            var AC = window.AudioContext || window.webkitAudioContext;
            if (AC) audioCtx = new AC();
          }}
          if (audioCtx && audioCtx.state === 'suspended') audioCtx.resume();
          if (!audioCtx) return;
          var osc = audioCtx.createOscillator(), gain = audioCtx.createGain();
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

      function fireCooldownedAlert(key, freq, speechText) {{
        var now = Date.now();
        if (lastAlertTs[key] && (now - lastAlertTs[key]) < 60000) return;
        lastAlertTs[key] = now;
        playBeep(freq, 160);
        speakAlert(speechText);
      }}

      function checkPriceAlerts(px) {{
        if (!soundEnabled || !ALERT_CTX || !px || px <= 0) return;
        var sym = String(ALERT_CTX.symbol || '');
        var elo = Number(ALERT_CTX.entry_lo || 0), ehi = Number(ALERT_CTX.entry_hi || 0);
        var hr = Number(ALERT_CTX.half_r || 0), tp = Number(ALERT_CTX.tp || 0), sl = Number(ALERT_CTX.sl || 0);
        if (elo > 0 && ehi >= elo && px >= elo && px <= ehi) fireCooldownedAlert('ENTRY', 660, sym + '、エントリーゾーン到達');
        if (hr > 0 && px >= hr) fireCooldownedAlert('HALFR', 980, 'プラス1R到達、半分利確ラインです');
        if (tp > 0 && px >= tp) fireCooldownedAlert('TP', 1175, '利確目標到達');
        if (sl > 0 && px <= sl * 1.002) fireCooldownedAlert('SL', 320, '損切りライン警戒');
      }}

      function applySoundBtn() {{
        var sb = document.getElementById('snd-btn');
        if (!sb) return;
        sb.textContent = soundEnabled ? '🔊 音声ON(WS)' : '🔇 音声OFF';
        sb.style.borderColor = soundEnabled ? '#10b981' : 'rgba(148,163,184,0.28)';
        sb.style.color = soundEnabled ? '#6ee7b7' : '#94a3b8';
      }}

      function toggleSound() {{
        soundEnabled = !soundEnabled;
        try {{ sessionStorage.setItem('cdd_sound_enabled', soundEnabled ? '1' : '0'); }} catch (e) {{}}
        applySoundBtn();
        if (soundEnabled) playBeep(880, 90);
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

      window.addEventListener('message', function(ev) {{
        try {{
          var d = ev.data;
          if (!d || d.type !== 'DD_LIVE_PATCH' || d.chartKey !== CHART_KEY) return;
          var p = d.payload || {{}};
          if (p.pos_ctx) POS_CTX = p.pos_ctx;
          if (p.alert_ctx) ALERT_CTX = p.alert_ctx;
          var curOpt = chart.getOption();
          if (!curOpt || !Array.isArray(curOpt.series)) return;
          var sMap = p.series_map || {{}}, elMap = p.end_labels || {{}}, patchSeries = [];
          for (var i = 0; i < curOpt.series.length; i++) {{
            var s = curOpt.series[i], sName = s.name;
            if (Object.prototype.hasOwnProperty.call(sMap, sName)) {{
              var nd = sMap[sName];
              if (latestPx !== null && latestPx > 0 && Array.isArray(nd) && !IS_1M_MODE && sName === '当日実測') {{
                nd = nd.slice();
                for (var j = nd.length - 1; j >= 0; j--) {{
                  if (nd[j] !== null && nd[j] !== undefined) {{ nd[j] = latestPx; break; }}
                }}
              }}
              var obj = {{ id: s.id || sName, name: sName, data: nd }};
              if (Object.prototype.hasOwnProperty.call(elMap, sName)) obj.endLabel = {{ formatter: elMap[sName] }};
              patchSeries.push(obj);
            }}
          }}
          var optPatch = {{}};
          if (patchSeries.length > 0) optPatch.series = patchSeries;
          if (Array.isArray(p.x_times) && p.x_times.length > 0) optPatch.xAxis = [{{ data: p.x_times }}, {{ data: p.x_times }}];
          if (Object.keys(optPatch).length > 0) chart.setOption(optPatch, {{ notMerge: false, lazyUpdate: true }});
        }} catch (e) {{}}
      }});

      // OKX 公開WebSocket（APIキー不要・リアルタイムティック直結）
      var ws = null;
      function connectOkxWS() {{
        var badge = document.getElementById('ws-live-badge');
        try {{
          if (ws) {{ ws.onclose = null; try {{ ws.close(); }} catch (e) {{}} }}
          ws = new WebSocket('wss://ws.okx.com:8443/ws/v5/public');
        }} catch (err) {{
          if (badge) badge.innerHTML = '<span style="color:#ef4444;">WS再試行中</span>';
          setTimeout(connectOkxWS, 3000);
          return;
        }}
        ws.onopen = function() {{
          if (badge) badge.innerHTML = '<span style="color:#10b981;font-weight:800;">● OKX WS</span>&nbsp;<span style="color:#94a3b8;">' + OKX_INST + '</span>';
          ws.send(JSON.stringify({{ op: 'subscribe', args: [{{ channel: 'tickers', instId: OKX_INST }}] }}));
        }};
        ws.onmessage = function(evt) {{
          try {{
            var msg = JSON.parse(evt.data);
            if (msg && Array.isArray(msg.data) && msg.data.length > 0) {{
              var px = Number(msg.data[0].last);
              if (!isNaN(px) && px > 0) {{
                if (latestPx !== null) prevTickPx = latestPx;
                latestPx = px;
                dirty = true;
              }}
            }}
          }} catch (e) {{}}
        }};
        ws.onclose = function() {{
          if (badge) badge.innerHTML = '<span style="color:#f59e0b;">WS再接続中</span>';
          setTimeout(connectOkxWS, 2500);
        }};
      }}

      setInterval(function() {{
        if (!dirty || latestPx === null) return;
        dirty = false;
        checkPriceAlerts(latestPx);
        var tCol = (prevTickPx !== null && latestPx > prevTickPx) ? '#10b981' : ((prevTickPx !== null && latestPx < prevTickPx) ? '#ef4444' : '#38bdf8');
        var tArr = (prevTickPx !== null && latestPx > prevTickPx) ? '▲' : ((prevTickPx !== null && latestPx < prevTickPx) ? '▼' : '');
        var badge = document.getElementById('ws-live-badge');
        if (badge) badge.innerHTML = '<span style="color:#10b981;font-weight:800;">● WS</span>&nbsp;<b style="color:' + tCol + ';">' + fmtPx(latestPx) + tArr + '</b>';
        var hudEl = document.getElementById('hud-line');
        if (hudEl && !isUserHovering) {{
          hudEl.innerHTML = '<span style="color:#10b981;font-weight:800;">● LIVE</span> ' + OKX_INST + ': <b style="color:' + tCol + ';">' + fmtPx(latestPx) + ' ' + tArr + '</b>' + buildPosSnippet(latestPx);
        }}
        var curOpt = chart.getOption();
        if (!curOpt || !Array.isArray(curOpt.series)) return;
        var upd = [];
        for (var i = 0; i < curOpt.series.length; i++) {{
          var s = curOpt.series[i];
          if (!IS_1M_MODE && s.name === '当日実測' && Array.isArray(s.data)) {{
            for (var j = s.data.length - 1; j >= 0; j--) {{
              if (s.data[j] !== null && s.data[j] !== undefined) {{ s.data[j] = latestPx; break; }}
            }}
            upd.push({{ id: s.id || '当日実測', name: '当日実測', data: s.data }});
          }} else if (IS_1M_MODE && s.name === '1分足' && Array.isArray(s.data)) {{
            var k = s.data.length - 11;
            if (k >= 0 && Array.isArray(s.data[k]) && s.data[k][0] !== '-') {{
              var bar = s.data[k];
              bar[1] = latestPx;
              if (!isNaN(Number(bar[2]))) bar[2] = Math.min(Number(bar[2]), latestPx);
              if (!isNaN(Number(bar[3]))) bar[3] = Math.max(Number(bar[3]), latestPx);
              upd.push({{ id: s.id || '1分足', name: '1分足', data: s.data }});
            }}
          }}
        }}
        if (upd.length > 0) chart.setOption({{ series: upd }}, {{ notMerge: false, lazyUpdate: true }});
      }}, 250);

      function applyLayout(isFS) {{
        var topH = 26;
        if (!isFS) {{
          wrap.classList.remove('is-fs', 'force-landscape');
          wrap.style.cssText = 'display:flex;flex-direction:column;width:100%;height:100%;background:#050811;overflow:hidden;';
          chart.resize({{ width: wrap.clientWidth, height: Math.max(wrap.clientHeight - topH, 80) }});
          return;
        }}
        wrap.classList.add('is-fs');
        var w = window.innerWidth, h = window.innerHeight;
        if (!osOrientationLocked && h > w) {{
          wrap.classList.add('force-landscape');
          wrap.style.width = h + 'px'; wrap.style.height = w + 'px';
          chart.resize({{ width: h, height: Math.max(w - topH, 100) }});
        }} else {{
          wrap.classList.remove('force-landscape');
          wrap.style.width = '100%'; wrap.style.height = '100%';
          chart.resize({{ width: w, height: Math.max(h - topH, 100) }});
        }}
      }}

      function toggleFS() {{
        var d = document, isFS = !!(d.fullscreenElement || d.webkitFullscreenElement);
        if (!isFS) {{
          var t = d.documentElement, rq = t.requestFullscreen || t.webkitRequestFullscreen;
          if (rq) Promise.resolve(rq.call(t)).then(function() {{
            if (screen.orientation && screen.orientation.lock) {{
              screen.orientation.lock('landscape').then(function() {{ osOrientationLocked = true; applyLayout(true); }}).catch(function() {{ osOrientationLocked = false; applyLayout(true); }});
            }}
            setTimeout(function() {{ applyLayout(true); }}, 180);
          }}).catch(function() {{}});
        }} else {{
          osOrientationLocked = false;
          var ex = d.exitFullscreen || d.webkitExitFullscreen;
          if (ex) ex.call(d);
        }}
      }}
      document.addEventListener('fullscreenchange', function() {{
        var isFS = !!(document.fullscreenElement || document.webkitFullscreenElement);
        if (btn) btn.textContent = isFS ? '✕ 戻す' : '⛶ 横拡大';
        applyLayout(isFS);
      }});
      window.addEventListener('resize', function() {{ applyLayout(!!(document.fullscreenElement || document.webkitFullscreenElement)); }});
      setTimeout(function() {{ applyLayout(false); }}, 80);
      connectOkxWS();
    </script></body></html>"""
    components.html(html_code, height=height + 2)

# =========================================================================
# 4. 暗号資産 24時間軌道エンジン（UTC 0:00＝JST 9:00 日足基準・k-NN・3分岐）
# =========================================================================
def _build_crypto_trajectory(sym: str, df_1d: pd.DataFrame, df_5m: pd.DataFrame, btc_5m: pd.DataFrame, usdjpy: float, news_items: list, active_lab: dict = None) -> dict:
    # UTC 00:00 〜 23:45（15分単位96スロットで24時間全体を軽快描画）
    slots = [f"{h:02d}:{m:02d}" for h in range(24) for m in (0, 15, 30, 45)]
    n_slots = len(slots)
    utc_now = now_utc()
    today_utc_str = utc_now.strftime("%Y-%m-%d")

    curr_px = float(df_5m["Close"].iloc[-1]) if (df_5m is not None and not df_5m.empty) else float(df_1d["Close"].iloc[-1])
    prev_px = float(df_1d["Close"].iloc[-2]) if (df_1d is not None and len(df_1d) >= 2) else curr_px

    # 当日（UTC基準）の実測値・VWAP・CVDを15分スロットへ集約
    actual_map, vwap_map, vwap_p1_map, vwap_m1_map, cvd_map, vol_map, dir_map = {}, {}, {}, {}, {}, {}, {}
    if df_5m is not None and not df_5m.empty:
        tmp = df_5m.copy()
        tmp["_d"] = tmp.index.strftime("%Y-%m-%d")
        tmp["_slot"] = tmp.index.floor("15min").strftime("%H:%M")
        sub_td = tmp[tmp["_d"] == today_utc_str]
        if not sub_td.empty:
            prev_px = float(sub_td["Open"].iloc[0])
            cpv, cpv2, cv, ccvd = 0.0, 0.0, 0.0, 0.0
            for sl_k, grp in sub_td.groupby("_slot", sort=True):
                if sl_k not in slots:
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
                clv = (((cl_s - lo_s) - (hi_s - cl_s)) / hls) if hls > 1e-8 else (1.0 if cl_s >= op_s else -1.0)
                ccvd += clv * vo_s
                actual_map[sl_k] = cl_s
                vwap_map[sl_k] = vw
                vwap_p1_map[sl_k] = vw + sd_v
                vwap_m1_map[sl_k] = max(vw - sd_v, cl_s * 0.5)
                cvd_map[sl_k] = round(ccvd, 2)
                vol_map[sl_k] = vo_s
                dir_map[sl_k] = 1 if cl_s >= op_s else -1

    actual_arr = [actual_map.get(sl) for sl in slots]
    vwap_arr = [vwap_map.get(sl) for sl in slots]
    vwap_p1_arr = [vwap_p1_map.get(sl) for sl in slots]
    vwap_m1_arr = [vwap_m1_map.get(sl) for sl in slots]
    cvd_arr = [cvd_map.get(sl) for sl in slots]
    act_vols = [vol_map.get(sl) for sl in slots]
    act_dirs = [dir_map.get(sl, 1) for sl in slots]
    has_actual = bool(actual_map)
    last_act_idx = max([i for i, v in enumerate(actual_arr) if v is not None], default=-1)

    # 過去日の時間帯別平均軌道とボラティリティ
    slot_means = np.zeros(n_slots)
    slot_stds = np.full(n_slots, 0.008)
    slot_vols = np.zeros(n_slots)
    if df_5m is not None and not df_5m.empty:
        tmp_h = df_5m.copy()
        tmp_h["_d"] = tmp_h.index.strftime("%Y-%m-%d")
        tmp_h["_slot"] = tmp_h.index.floor("15min").strftime("%H:%M")
        rmaps, vmaps = [], []
        for ds, sub in tmp_h.groupby("_d"):
            if ds == today_utc_str or len(sub) < 20:
                continue
            op_d = float(sub["Open"].iloc[0])
            if op_d <= 0:
                continue
            rm, vm = {}, {}
            for sl_k, grp in sub.groupby("_slot"):
                if sl_k in slots:
                    rm[sl_k] = (float(grp["Close"].iloc[-1]) - op_d) / op_d
                    vm[sl_k] = float(grp["Volume"].sum())
            if rm:
                rmaps.append(rm)
                vmaps.append(vm)
        for i, sl in enumerate(slots):
            vals = [rm[sl] for rm in rmaps if sl in rm]
            vols = [vm[sl] for vm in vmaps if sl in vm]
            if len(vals) >= 3:
                slot_means[i] = float(np.median(vals))
                slot_stds[i] = max(float(np.std(vals)), 0.005)
            if vols:
                slot_vols[i] = float(np.mean(vols))

    # ニュース・LABバイアス
    pos_n = sum(1 for n in news_items if n.get("sent") == "POS")
    neg_n = sum(1 for n in news_items if n.get("sent") == "NEG")
    news_bias = float(np.clip((pos_n - neg_n) * 0.003, -0.015, 0.015))
    lab_bias = 0.0
    if isinstance(active_lab, dict) and active_lab:
        exp_v = float(active_lab.get("expect_pct", 50.0) or 50.0)
        lab_bias = float(np.clip((exp_v - 50.0) / 40.0 * 0.012, -0.01, 0.015))

    drift_total = news_bias + lab_bias
    est_open = prev_px

    # 朝ロック（UTC 0:00＝JST 9:00基準）予測曲線
    locked_p50, locked_p85, locked_p15, locked_bdiff = [], [], [], []
    for i in range(n_slots):
        frac = i / max(n_slots - 1, 1)
        mid = est_open * (1.0 + float(slot_means[i]) + drift_total * frac)
        band = est_open * float(slot_stds[i]) * 1.15
        hi = mid + band
        lo = max(mid - band, est_open * 0.5)
        locked_p50.append(round(mid, 6))
        locked_p85.append(round(hi, 6))
        locked_p15.append(round(lo, 6))
        locked_bdiff.append(round(hi - lo, 6))

    # DB台帳から当日のロック予測があれば復元、なければ保存
    ledger = db_get(CRYPTO_LEDGER_KEY, {})
    if not isinstance(ledger, dict):
        ledger = {}
    sym_hist = ledger.get(sym, {}) if isinstance(ledger.get(sym), dict) else {}
    saved_td = sym_hist.get(today_utc_str)
    if isinstance(saved_td, dict) and len(saved_td.get("p50", [])) == n_slots:
        locked_p50 = saved_td["p50"]
        locked_p85 = saved_td["p85"]
        locked_p15 = saved_td["p15"]
        locked_bdiff = saved_td["bdiff"]
        is_locked = True
    else:
        sym_hist[today_utc_str] = {
            "p50": locked_p50, "p85": locked_p85, "p15": locked_p15, "bdiff": locked_bdiff,
            "locked_at": now_jst().strftime("%Y-%m-%d %H:%M:%S")
        }
        for old_k in sorted(sym_hist.keys())[:-10]:
            del sym_hist[old_k]
        ledger[sym] = sym_hist
        db_set(CRYPTO_LEDGER_KEY, ledger)
        is_locked = True

    # ライブ修正軌道
    live_p50, live_p85, live_p15, live_bdiff = [None] * n_slots, [None] * n_slots, [None] * n_slots, [None] * n_slots
    mom_1h = 0.0
    if has_actual and last_act_idx >= 0:
        apx = float(actual_arr[last_act_idx])
        cur_vw = float(vwap_arr[last_act_idx] or apx)
        prev_4 = [v for v in actual_arr[max(0, last_act_idx - 4):last_act_idx + 1] if v is not None]
        if len(prev_4) >= 2 and prev_4[0] > 0:
            mom_1h = (prev_4[-1] - prev_4[0]) / prev_4[0]
        vw_bias = float(np.clip((apx - cur_vw) / max(cur_vw, 1e-8) * 0.35 + mom_1h * 0.40, -0.03, 0.03))
        rem_slots = max(n_slots - 1 - last_act_idx, 1)
        for i in range(last_act_idx, n_slots):
            rf = (i - last_act_idx) / rem_slots
            rel_move = (float(slot_means[i]) - float(slot_means[last_act_idx])) + (drift_total * 0.5 + vw_bias) * rf
            mid = apx * (1.0 + rel_move)
            band = apx * max(float(slot_stds[i]) * math.sqrt(max(rf, 0.05)), 0.003)
            hi = mid + band
            lo = max(mid - band, apx * 0.5)
            live_p50[i] = round(mid, 6)
            live_p85[i] = round(hi, 6)
            live_p15[i] = round(lo, 6)
            live_bdiff[i] = round(hi - lo, 6)
    else:
        live_p50, live_p85, live_p15, live_bdiff = locked_p50, locked_p85, locked_p15, locked_bdiff

    # 短期1時間（4スロット）3分岐軌道
    up_path, flat_path, down_path = [None] * n_slots, [None] * n_slots, [None] * n_slots
    p_up, p_flat, p_down = 34, 33, 33
    if has_actual and last_act_idx >= 0:
        apx = float(actual_arr[last_act_idx])
        cur_vw = float(vwap_arr[last_act_idx] or apx)
        vw_g = (apx - cur_vw) / max(cur_vw, 1e-8)
        lu = float(np.clip(vw_g * 65.0 + mom_1h * 80.0 + news_bias * 40.0, -0.8, 1.5))
        ld = float(np.clip(-vw_g * 65.0 - mom_1h * 80.0 - news_bias * 40.0, -0.8, 1.5))
        lf = 0.25
        exps = np.exp(np.array([lu, lf, ld]) - max(lu, lf, ld))
        probs = (exps / np.sum(exps)) * 100.0
        p_up = int(np.clip(round(float(probs[0])), 5, 90))
        p_down = int(np.clip(round(float(probs[2])), 5, 90))
        p_flat = max(5, 100 - p_up - p_down)

        horizon = min(6, n_slots - 1 - last_act_idx)
        if horizon >= 1:
            up_path[last_act_idx] = flat_path[last_act_idx] = down_path[last_act_idx] = round(apx, 6)
            step_s = max(float(slot_stds[last_act_idx]) * 0.35, 0.0025)
            for k in range(1, horizon + 1):
                idx = last_act_idx + k
                up_path[idx] = round(apx * (1.0 + step_s * math.sqrt(k) * 1.15), 6)
                flat_path[idx] = round(apx + (cur_vw - apx) * 0.35 * (k / horizon), 6)
                down_path[idx] = round(max(apx * (1.0 - step_s * math.sqrt(k) * 1.15), apx * 0.5), 6)

    valid_live_idx = [i for i, v in enumerate(live_p50) if v is not None]
    imin_lv = min(valid_live_idx, key=lambda i: live_p50[i]) if valid_live_idx else int(np.argmin(locked_p50))
    imax_lv = max(valid_live_idx, key=lambda i: live_p50[i]) if valid_live_idx else int(np.argmax(locked_p50))
    est_close_px = float(live_p50[valid_live_idx[-1]]) if valid_live_idx else float(locked_p50[-1])
    est_close_chg = round((est_close_px - prev_px) / max(prev_px, 1e-8) * 100.0, 2)

    rem_frac = max(1.0 - (last_act_idx / max(n_slots - 1, 1)), 0.05) if last_act_idx >= 0 else 1.0
    rem_sigma_pct = max(float(np.mean(slot_stds)) * math.sqrt(rem_frac) * 1.35, 0.005)
    rem_drift_pct = (est_close_px - curr_px) / max(curr_px, 1e-8)

    # BTC連動β（直近5分足リターン相関）
    btc_beta, btc_corr, btc_lag_pct = 1.0, 0.7, 0.0
    if sym != "BTC" and btc_5m is not None and not btc_5m.empty and df_5m is not None and not df_5m.empty:
        try:
            j = pd.concat([
                df_5m["Close"].pct_change().rename("alt"),
                btc_5m["Close"].pct_change().rename("btc")
            ], axis=1).dropna().tail(120)
            if len(j) >= 20 and float(j["btc"].var()) > 1e-10:
                btc_corr = round(float(j["alt"].corr(j["btc"])), 2)
                btc_beta = round(float(np.clip(j["alt"].cov(j["btc"]) / j["btc"].var(), -2.5, 3.5)), 2)
                b_1h = float((btc_5m["Close"].iloc[-1] - btc_5m["Close"].iloc[-13]) / max(btc_5m["Close"].iloc[-13], 1e-8) * 100.0) if len(btc_5m) >= 13 else 0.0
                a_1h = float((df_5m["Close"].iloc[-1] - df_5m["Close"].iloc[-13]) / max(df_5m["Close"].iloc[-13], 1e-8) * 100.0) if len(df_5m) >= 13 else 0.0
                btc_lag_pct = round(b_1h * btc_beta - a_1h, 2)
        except Exception:
            pass

    return {
        "slots": slots,
        "today_utc": today_utc_str,
        "is_locked": is_locked,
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
        "locked_p50": locked_p50,
        "locked_p85": locked_p85,
        "locked_p15": locked_p15,
        "locked_bdiff": locked_bdiff,
        "live_p50": live_p50,
        "live_p85": live_p85,
        "live_p15": live_p15,
        "live_bdiff": live_bdiff,
        "est_open_px": round(est_open, 6),
        "est_close_px": round(est_close_px, 6),
        "est_close_chg": est_close_chg,
        "dip_time": slots[imin_lv],
        "dip_px": round(float(live_p50[imin_lv]), 6),
        "peak_time": slots[imax_lv],
        "peak_px": round(float(live_p50[imax_lv]), 6),
        "bull_trig": round(max(live_p85[valid_live_idx[min(2, len(valid_live_idx)-1)]] if valid_live_idx else locked_p85[2], curr_px * 1.003), 6),
        "bull_target": round(max([v for v in live_p85 if v is not None] or locked_p85), 6),
        "bear_trig": round(min(live_p15[valid_live_idx[min(2, len(valid_live_idx)-1)]] if valid_live_idx else locked_p15[2], curr_px * 0.997), 6),
        "bear_target": round(min([v for v in live_p15 if v is not None] or locked_p15), 6),
        "short_3way": {"p_up": p_up, "p_flat": p_flat, "p_down": p_down, "up_path": up_path, "flat_path": flat_path, "down_path": down_path},
        "rem_sigma_pct": rem_sigma_pct,
        "rem_drift_pct": rem_drift_pct,
        "rem_frac_now": rem_frac,
        "btc_beta": btc_beta,
        "btc_corr": btc_corr,
        "btc_lag_pct": btc_lag_pct,
    }

# =========================================================================
# 5. メイン描画関数（CRYPTO DEEP DIVE）
# =========================================================================
def render_crypto_deep_dive_page(init_symbol: str = "BTC", init_style: str = "デイトレード"):
    _inject_crypto_dd_css()
    STYLES = ["デイトレード", "スキャルピング", "スイングトレード", "バイ＆ホールド"]
    eff_style = init_style if init_style in STYLES else STYLES[0]

    h1, h2, h3 = st.columns([2.25, 0.85, 0.90])
    h1.markdown(
        '<div class="dd-cmd-header">'
        '<div class="dd-cmd-title">CRYPTO DEEP DIVE<span>v1.0</span></div>'
        '<div class="dd-cmd-sub">OKX公開WS直結・非破壊15sパッチ・500本MC確率・現物HUD</div>'
        '</div>',
        unsafe_allow_html=True
    )
    with h2:
        with (st.popover("操作ガイド", use_container_width=True) if hasattr(st, "popover") else st.expander("操作ガイド")):
            st.markdown(
                '<div class="dd-guide-box"><b>CRYPTO DEEP DIVE 操作ガイド</b><br>'
                '1. <b>APIキー不要の公開WebSocket:</b> チャート右上のWSバッジが緑点灯すると、取引所から1秒未満のティックが自動流入します。<br>'
                '2. <b>UTC 0:00（JST 9:00）朝ロック検証:</b> 24時間相場の日足切替を基準に予測バンドを自動固定し、当日の実測値と答え合わせできます。<br>'
                '3. <b>保有ポジション管理HUD:</b> 「執行」タブで取得単価と保有数量を入力すると、日本円換算の含み損益・R倍数・トレーリングSLをリアルタイム追跡します。</div>',
                unsafe_allow_html=True
            )
    if h3.button("LABへ戻る", key="cdd_back_btn", use_container_width=True, type="secondary"):
        st.session_state["navigation_page"] = "TOP"
        st.session_state["scroll_top_trig"] = int(time.time() * 1000)
        st.rerun()

    c1, c2, c3, c4 = st.columns([1.25, 1.35, 0.70, 0.70])
    in_sym = c1.text_input("銘柄", value=normalize_symbol(init_symbol), placeholder="BTC / SOL / SUI", label_visibility="collapsed", key="cdd_sym_in")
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

    def _compute_snap() -> dict:
        with ThreadPoolExecutor(max_workers=4) as ex:
            f_5m = ex.submit(fetch_crypto_5m_cached, sym, 450)
            f_1d = ex.submit(fetch_crypto_1d_cached, sym, 250)
            f_btc = ex.submit(fetch_crypto_5m_cached, "BTC", 200) if sym != "BTC" else None
            f_news = ex.submit(fetch_crypto_news_feed, sym)
            df_5m = f_5m.result()
            df_1d = f_1d.result()
            btc_5m = f_btc.result() if f_btc else df_5m
            news_items = f_news.result()

        if df_1d is None or df_1d.empty:
            return {"valid": False}

        traj = _build_crypto_trajectory(sym, df_1d, df_5m, btc_5m, usdjpy, news_items, active_lab)
        curr_px = float(traj["curr_px"])
        prev_px = float(traj["prev_px"])
        chg_pct = (curr_px - prev_px) / max(prev_px, 1e-8) * 100.0

        # LAB連携または軌道基準のTP/SL
        l_tp = float(active_lab.get("raw_tp", 0.0) or 0.0) if active_lab else 0.0
        l_sl = float(active_lab.get("raw_sl", 0.0) or 0.0) if active_lab else 0.0
        l_ent = float(active_lab.get("raw_vwap", curr_px) or curr_px) if active_lab else traj["dip_px"]
        tp_ref = l_tp if l_tp > curr_px * 1.002 else traj["bull_target"]
        sl_ref = l_sl if 0 < l_sl < curr_px * 0.998 else traj["bear_trig"]
        ent_ref = round(min(curr_px, max(l_ent, sl_ref * 1.005)), 6)
        half_r_ref = round(ent_ref + max(ent_ref - sl_ref, curr_px * 0.004), 6)

        mc_res = _run_vectorized_mc_crypto(
            curr_px, tp_ref, sl_ref, traj["bull_trig"], traj["bear_trig"],
            traj["rem_sigma_pct"], traj["rem_drift_pct"], n_steps=36, n_paths=500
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

        return {
            "valid": True,
            "df_5m": df_5m,
            "df_1d": df_1d,
            "news_items": news_items,
            "traj": traj,
            "curr_px": curr_px,
            "prev_px": prev_px,
            "chg_pct": chg_pct,
            "ent_ref": ent_ref,
            "half_r_ref": half_r_ref,
            "tp_ref": tp_ref,
            "sl_ref": sl_ref,
            "mc_res": mc_res,
            "ev": {"status": ev_st, "color": ev_col, "rr": rr_val, "be_wr": be_wr, "tb_fpt": tb_fpt, "edge_pct": edge_pct},
        }

    snap = _compute_snap()
    if not snap.get("valid"):
        st.error(f"❌ シンボル `{sym}` の市場データを取得できませんでした。ティッカー名（例: BTC, ETH, SOL, SUI, DOGE）を確認してください。")
        return

    traj = snap["traj"]
    curr_px = snap["curr_px"]
    chg_pct = snap["chg_pct"]
    evp = snap["ev"]
    mc_res = snap["mc_res"]
    news_items = snap["news_items"]

    _render_live_clock(sync_interval=15, active=auto_sync)
    st.markdown(
        f'<div class="dd-ws-badge"><span>● <b>OKX 公開WebSocket 直結</b> ({sym}-USDT / APIキー不要)</span>'
        f'<span style="color:#94a3b8;font-size:8.8px;">USD/JPY: ¥{usdjpy:.2f} ({usdjpy_diff:+.2f}%)</span></div>',
        unsafe_allow_html=True
    )

    # マクロ＆クリプト指標リボン
    fng_col = "#10b981" if fng["value"] >= 55 else ("#ef4444" if fng["value"] <= 35 else "#fde047")
    btc_col = "#10b981" if traj["btc_lag_pct"] >= 0 else "#ef4444"
    st.markdown(
        f'<div class="dd-macro-strip">'
        f'<div class="dd-macro-chip"><span style="color:#64748b;">Fear&Greed</span><span style="color:{fng_col};font-weight:800;">{fng["value"]} ({html.escape(fng["label"])})</span></div>'
        f'<div class="dd-macro-chip"><span style="color:#64748b;">USD/JPY</span><span style="color:#e2e8f0;font-weight:800;">¥{usdjpy:.2f} ({usdjpy_diff:+.2f}%)</span></div>'
        f'<div class="dd-macro-chip"><span style="color:#64748b;">対BTC相関/β</span><span style="color:#38bdf8;font-weight:800;">r={traj["btc_corr"]} / β={traj["btc_beta"]}</span></div>'
        f'<div class="dd-macro-chip"><span style="color:#64748b;">対BTC出遅れ差</span><span style="color:{btc_col};font-weight:800;">{traj["btc_lag_pct"]:+.2f}%</span></div>'
        f'</div>',
        unsafe_allow_html=True
    )

    # ヒーローカード
    aura_col = "#10b981" if traj["est_close_chg"] >= 0 else "#ef4444"
    chg_col = "#10b981" if chg_pct >= 0 else "#ef4444"
    df_1d = snap["df_1d"]
    hi_52 = float(df_1d["High"].max())
    lo_52 = float(df_1d["Low"].min())
    pos_52 = float(np.clip((curr_px - lo_52) / max(hi_52 - lo_52, 1e-8) * 100.0, 2.0, 98.0))

    st.markdown(
        f'<div class="dd-hero-card" id="cdd-hero-card" style="border-left-color:{aura_col};">'
        f'<div style="display:flex;justify-content:space-between;align-items:flex-start;gap:8px;">'
        f'<div style="min-width:0;flex:1;">'
        f'<div><span class="pill-badge">{sym}/USDT</span><span class="pill-badge">{html.escape(in_style)}</span><span class="pill-badge">{html.escape(meta["genre"])}</span></div>'
        f'<div style="font-size:14.5px;font-weight:800;color:#f8fafc;margin-top:2px;">{html.escape(meta["name"])}</div>'
        f'<div style="font-size:9.3px;color:#94a3b8;">{html.escape(meta["theme"])}</div>'
        f'</div>'
        f'<div style="text-align:right;flex-shrink:0;">'
        f'<div id="cdd-live-px" style="font-family:\'JetBrains Mono\',monospace;font-size:16.5px;font-weight:800;color:#fff;">{fmt_usdt(curr_px)}</div>'
        f'<div style="font-family:\'JetBrains Mono\',monospace;font-size:11px;font-weight:700;color:#fde047;">{fmt_jpy(curr_px, usdjpy)}</div>'
        f'<div id="cdd-live-chg" style="font-family:\'JetBrains Mono\',monospace;font-size:10.5px;font-weight:700;color:{chg_col};">{chg_pct:+.2f}% (UTC日足比)</div>'
        f'</div></div>'
        f'<div style="margin-top:4px;"><div style="display:flex;justify-content:space-between;font-size:8.6px;color:#64748b;font-family:\'JetBrains Mono\',monospace;">'
        f'<span>1Y安 {fmt_usdt(lo_52)}</span><span>レンジ位置 {pos_52:.0f}%</span><span>1Y高 {fmt_usdt(hi_52)}</span></div>'
        f'<div class="dd-range-track"><div class="dd-range-dot" style="left:{pos_52:.1f}%;"></div></div></div>'
        f'<div class="dd-winrate-bar">'
        f'<div><div class="dd-metric-lbl">UTC日足着地予測</div><div class="dd-metric-val" id="cdd-live-close" style="color:{aura_col};">{fmt_usdt(traj["est_close_px"])} ({traj["est_close_chg"]:+.2f}%)</div></div>'
        f'<div><div class="dd-metric-lbl">押し目候補(UTC)</div><div class="dd-metric-val" style="color:#38bdf8;">{traj["dip_time"]} ({fmt_usdt(traj["dip_px"])})</div></div>'
        f'<div><div class="dd-metric-lbl">高値想定(UTC)</div><div class="dd-metric-val" style="color:#fde047;">{traj["peak_time"]} ({fmt_usdt(traj["peak_px"])})</div></div>'
        f'<div><div class="dd-metric-lbl">二壁FPT勝率</div><div class="dd-metric-val" style="color:{evp["color"]};">{evp["tb_fpt"]:.1f}%</div></div>'
        f'</div></div>',
        unsafe_allow_html=True
    )

    # コマンドドック（執行 / レーダー / シナリオ / 計算）
    st.markdown('<div class="dd-dock-wrap"><div class="dd-dock-head"><span>CRYPTO COMMAND DOCK (現物LONG専念)</span><span>4 MODES</span></div><div class="dd-dock-nav">', unsafe_allow_html=True)
    sel_dock = st.radio("コマンド", ["執行", "レーダー", "シナリオ", "計算"], index=0, horizontal=True, label_visibility="collapsed", key="cdd_dock_radio")
    st.markdown('</div>', unsafe_allow_html=True)

    ent_ref, half_r_ref, tp_ref, sl_ref = snap["ent_ref"], snap["half_r_ref"], snap["tp_ref"], snap["sl_ref"]

    if sel_dock == "執行":
        st.markdown(
            f'<div class="dd-fusion-cmd-card">'
            f'<div style="display:flex;justify-content:space-between;align-items:center;">'
            f'<span style="font-size:10.5px;font-weight:900;color:#7dd3fc;">現物買い（SPOT LONG）執行オーダーチケット</span>'
            f'<span style="font-size:9.5px;color:#fde047;">円換算レート: ¥{usdjpy:.2f}</span></div>'
            f'<div class="dd-fusion-grid">'
            f'<div class="dd-fusion-cell"><div class="dd-metric-lbl">① 押し目買い目安</div><div style="font-family:JetBrains Mono,monospace;font-size:10.5px;font-weight:800;color:#38bdf8;">{fmt_usdt(ent_ref)}<br><span style="font-size:9px;color:#94a3b8;">{fmt_jpy(ent_ref, usdjpy)}</span></div></div>'
            f'<div class="dd-fusion-cell"><div class="dd-metric-lbl">② +1.0R 半分利確</div><div style="font-family:JetBrains Mono,monospace;font-size:10.5px;font-weight:800;color:#fde047;">{fmt_usdt(half_r_ref)}<br><span style="font-size:9px;color:#94a3b8;">{fmt_jpy(half_r_ref, usdjpy)}</span></div></div>'
            f'<div class="dd-fusion-cell"><div class="dd-metric-lbl">③ 最終利確 TP</div><div style="font-family:JetBrains Mono,monospace;font-size:10.5px;font-weight:800;color:#10b981;">{fmt_usdt(tp_ref)}<br><span style="font-size:9px;color:#94a3b8;">{fmt_jpy(tp_ref, usdjpy)}</span></div></div>'
            f'<div class="dd-fusion-cell"><div class="dd-metric-lbl">④ 厳格逆指値 SL</div><div style="font-family:JetBrains Mono,monospace;font-size:10.5px;font-weight:800;color:#ef4444;">{fmt_usdt(sl_ref)}<br><span style="font-size:9px;color:#94a3b8;">{fmt_jpy(sl_ref, usdjpy)}</span></div></div>'
            f'</div></div>',
            unsafe_allow_html=True
        )
        _render_copy_toolbar([
            {"label": "Entry", "val": f"{ent_ref:.6g}", "disp": fmt_usdt(ent_ref), "color": "#38bdf8"},
            {"label": "+1.0R", "val": f"{half_r_ref:.6g}", "disp": fmt_usdt(half_r_ref), "color": "#fde047"},
            {"label": "TP", "val": f"{tp_ref:.6g}", "disp": fmt_usdt(tp_ref), "color": "#10b981"},
            {"label": "SL", "val": f"{sl_ref:.6g}", "disp": fmt_usdt(sl_ref), "color": "#ef4444"},
        ], height=32)

        ed_sgn = "+" if evp["edge_pct"] >= 0 else ""
        st.markdown(
            f'<div class="dd-ev-pulse" style="border-left-color:{evp["color"]};">'
            f'<div style="display:flex;justify-content:space-between;align-items:center;">'
            f'<span style="font-size:9.8px;font-weight:900;color:#cbd5e1;">EV PULSE // 500本モンテカルロ物理確率</span>'
            f'<span style="font-family:JetBrains Mono,monospace;font-size:9.8px;font-weight:800;color:{evp["color"]};">{html.escape(evp["status"])}</span></div>'
            f'<div class="dd-ev-pulse-grid">'
            f'<div class="dd-ev-cell"><div class="dd-metric-lbl">二壁FPT勝率</div><div style="font-family:JetBrains Mono,monospace;font-size:11px;font-weight:800;color:{evp["color"]};">{evp["tb_fpt"]:.1f}%</div></div>'
            f'<div class="dd-ev-cell"><div class="dd-metric-lbl">損益分岐勝率</div><div style="font-family:JetBrains Mono,monospace;font-size:11px;font-weight:800;color:#cbd5e1;">{evp["be_wr"]:.1f}%</div></div>'
            f'<div class="dd-ev-cell"><div class="dd-metric-lbl">RR比</div><div style="font-family:JetBrains Mono,monospace;font-size:11px;font-weight:800;color:#fde047;">1:{evp["rr"]:.2f}</div></div>'
            f'<div class="dd-ev-cell"><div class="dd-metric-lbl">期待値エッジ</div><div style="font-family:JetBrains Mono,monospace;font-size:11px;font-weight:800;color:{evp["color"]};">{ed_sgn}{evp["edge_pct"]:.1f}%</div></div>'
            f'</div></div>',
            unsafe_allow_html=True
        )

        # 保有ポジション管理HUD（現物LONG専用・円換算損益）
        pos_active = st.toggle("保有現物ポジション管理HUD", key=f"cdd_pos_act_{sym}", value=False)
        pos_ctx = {"active": False}
        if pos_active:
            pc1, pc2, pc3 = st.columns([1.2, 1.2, 1.2])
            p_ent = pc1.number_input("取得単価(USDT)", min_value=0.000001, value=float(curr_px), format="%.4f", key=f"cdd_pent_{sym}")
            p_qty = pc2.number_input("保有数量", min_value=0.0001, value=round(100000.0 / max(curr_px * usdjpy, 1.0), 4), format="%.4f", key=f"cdd_pqty_{sym}")
            p_sl = pc3.number_input("逆指値SL(USDT)", min_value=0.000001, value=float(sl_ref), format="%.4f", key=f"cdd_psl_{sym}")
            pnl_jpy = (curr_px - p_ent) * p_qty * usdjpy
            pnl_pct = (curr_px - p_ent) / max(p_ent, 1e-8) * 100.0
            r_mult = (curr_px - p_ent) / max(abs(p_ent - p_sl), curr_px * 0.002)
            p_col = "#10b981" if pnl_jpy >= 0 else "#ef4444"
            st.markdown(
                f'<div class="dd-pos-hud{" loss" if pnl_jpy < 0 else ""}">'
                f'<div style="display:flex;justify-content:space-between;font-size:10.5px;font-weight:800;">'
                f'<span>SPOT POS // {fmt_qty(p_qty)} {sym} @ {fmt_usdt(p_ent)}</span>'
                f'<span style="color:{p_col};">{"+" if pnl_jpy>=0 else "-"}¥{abs(pnl_jpy):,.0f} ({pnl_pct:+.2f}% / {r_mult:+.2f}R)</span></div></div>',
                unsafe_allow_html=True
            )
            pos_ctx = {"active": True, "entry": p_ent, "qty": p_qty, "sl": p_sl}
    elif sel_dock == "レーダー":
        sess = get_crypto_session_regime()
        st.markdown(
            f'<div class="dd-canary-banner"><b>🕒 {html.escape(sess["label"])}</b><br>{html.escape(sess["advice"])}</div>',
            unsafe_allow_html=True
        )
        if sym != "BTC" and abs(traj["btc_lag_pct"]) >= 0.4:
            is_bull_lag = traj["btc_lag_pct"] > 0
            st.markdown(
                f'<div class="dd-canary-banner{" bear" if not is_bull_lag else ""}">'
                f'<b>{"🚀 対BTC 買い出遅れ検知" if is_bull_lag else "⚠️ 対BTC 連れ安警戒"} ({traj["btc_lag_pct"]:+.2f}%):</b> '
                f'直近1時間のBTC変動（β={traj["btc_beta"]}）に対して{sym}が{"出遅れており追従上昇余地" if is_bull_lag else "先行下落または連れ安リスク"}があります。</div>',
                unsafe_allow_html=True
            )
    elif sel_dock == "シナリオ":
        st.markdown(
            f'<div class="dd-sc-stack">'
            f'<div class="dd-sc-card" style="border-left:2.5px solid #10b981;"><div class="dd-sc-top"><div><div style="font-weight:800;color:#6ee7b7;font-size:11px;">上振れ突破（配分 {mc_res["p_bull"]:.1f}%）</div><div style="font-size:9.8px;color:#cbd5e1;">トリガー: {fmt_usdt(traj["bull_trig"])} 超え</div></div><div style="text-align:right;"><div class="dd-sc-price" style="color:#10b981;">{fmt_usdt(traj["bull_target"])}</div></div></div></div>'
            f'<div class="dd-sc-card" style="border-left:2.5px solid #38bdf8;"><div class="dd-sc-top"><div><div style="font-weight:800;color:#7dd3fc;font-size:11px;">標準レンジ（配分 {mc_res["p_range"]+mc_res["p_fade"]:.1f}%）</div><div style="font-size:9.8px;color:#cbd5e1;">押目 {traj["dip_time"]} → 高値 {traj["peak_time"]}</div></div><div style="text-align:right;"><div class="dd-sc-price" style="color:#7dd3fc;">{fmt_usdt(traj["est_close_px"])}</div></div></div></div>'
            f'<div class="dd-sc-card" style="border-left:2.5px solid #ef4444;"><div class="dd-sc-top"><div><div style="font-weight:800;color:#fca5a5;font-size:11px;">下振れ崩壊（配分 {mc_res["p_bear"]:.1f}%）</div><div style="font-size:9.8px;color:#cbd5e1;">トリガー: {fmt_usdt(traj["bear_trig"])} 割れ</div></div><div style="text-align:right;"><div class="dd-sc-price" style="color:#ef4444;">{fmt_usdt(traj["bear_target"])}</div></div></div></div>'
            f'</div>',
            unsafe_allow_html=True
        )
    else:
        st.markdown("##### 現物ポジション適正数量電卓（日本円許容損失ベース）")
        sc1, sc2 = st.columns(2)
        risk_jpy = sc1.number_input("1回の許容損失額 (円)", min_value=500, value=10000, step=1000, key=f"cdd_risk_jpy_{sym}")
        budget_jpy = sc2.number_input("投資予算上限 (円)", min_value=5000, value=300000, step=10000, key=f"cdd_bud_jpy_{sym}")
        risk_per_coin_jpy = max((curr_px - sl_ref) * usdjpy, curr_px * usdjpy * 0.005)
        opt_qty = min(risk_jpy / risk_per_coin_jpy, budget_jpy / max(curr_px * usdjpy, 1e-4))
        est_cost_jpy = opt_qty * curr_px * usdjpy
        st.markdown(
            f'<div class="dd-ev-grid">'
            f'<div class="dd-ev-cell"><div class="dd-metric-lbl">適正購入数量</div><div style="font-family:JetBrains Mono,monospace;font-size:11.5px;font-weight:800;color:#38bdf8;">{fmt_qty(opt_qty)} {sym}</div></div>'
            f'<div class="dd-ev-cell"><div class="dd-metric-lbl">必要投資額(円)</div><div style="font-family:JetBrains Mono,monospace;font-size:11.5px;font-weight:800;color:#fde047;">¥{est_cost_jpy:,.0f}</div></div>'
            f'<div class="dd-ev-cell"><div class="dd-metric-lbl">SL到達時損失</div><div style="font-family:JetBrains Mono,monospace;font-size:11.5px;font-weight:800;color:#ef4444;">-¥{min(risk_jpy, est_cost_jpy):,.0f}</div></div>'
            f'</div>',
            unsafe_allow_html=True
        )
    st.markdown('</div>', unsafe_allow_html=True)

    # メインECharts（24時間UTC15分足軌道 ＋ 下段出来高＆CVD）
    s3w = traj["short_3way"]
    ml_data = [
        {"yAxis": round(tp_ref, 6), "lineStyle": {"color": "#10b981", "type": "dashed", "width": 1.3}, "label": {"formatter": f"TP {fmt_usdt(tp_ref)}", "color": "#6ee7b7", "fontSize": 8.5, "position": "insideStartTop"}},
        {"yAxis": round(sl_ref, 6), "lineStyle": {"color": "#ef4444", "type": "dashed", "width": 1.3}, "label": {"formatter": f"SL {fmt_usdt(sl_ref)}", "color": "#fca5a5", "fontSize": 8.5, "position": "insideStartBottom"}},
    ]
    series_list = [
        {"id": "当日実測", "name": "当日実測", "type": "line", "xAxisIndex": 0, "yAxisIndex": 0, "data": traj["actual"], "itemStyle": {"color": "#ffffff"}, "lineStyle": {"color": "#ffffff", "width": 2.3}, "showSymbol": False, "z": 14},
        {"id": "ライブ修正", "name": "ライブ修正", "type": "line", "xAxisIndex": 0, "yAxisIndex": 0, "data": traj["live_p50"], "itemStyle": {"color": "#38bdf8"}, "lineStyle": {"color": "#38bdf8", "width": 2.0}, "smooth": 0.15, "showSymbol": False, "markLine": {"symbol": ["none", "none"], "data": ml_data}, "z": 10},
        {"id": "朝ロック", "name": "朝ロック", "type": "line", "xAxisIndex": 0, "yAxisIndex": 0, "data": traj["locked_p50"], "itemStyle": {"color": "#c084fc"}, "lineStyle": {"color": "#c084fc", "width": 1.5, "type": "dashed"}, "smooth": 0.15, "showSymbol": False, "z": 8},
        {"id": "VWAP", "name": "VWAP", "type": "line", "xAxisIndex": 0, "yAxisIndex": 0, "data": traj["vwap"], "itemStyle": {"color": "#fbbf24"}, "lineStyle": {"color": "#fbbf24", "width": 1.3, "type": "dotted"}, "showSymbol": False, "z": 6},
        {"id": "上昇分岐", "name": "上昇分岐", "type": "line", "xAxisIndex": 0, "yAxisIndex": 0, "data": s3w["up_path"], "itemStyle": {"color": "#10b981"}, "lineStyle": {"color": "#10b981", "width": 1.7, "type": "dashed"}, "showSymbol": False, "endLabel": {"show": True, "formatter": f"▲ {s3w['p_up']}%", "color": "#6ee7b7", "fontSize": 9.5, "fontWeight": "bold"}, "z": 11},
        {"id": "横ばい分岐", "name": "横ばい分岐", "type": "line", "xAxisIndex": 0, "yAxisIndex": 0, "data": s3w["flat_path"], "itemStyle": {"color": "#94a3b8"}, "lineStyle": {"color": "#94a3b8", "width": 1.5, "type": "dotted"}, "showSymbol": False, "endLabel": {"show": True, "formatter": f"▶ {s3w['p_flat']}%", "color": "#cbd5e1", "fontSize": 9.5}, "z": 10},
        {"id": "下落分岐", "name": "下落分岐", "type": "line", "xAxisIndex": 0, "yAxisIndex": 0, "data": s3w["down_path"], "itemStyle": {"color": "#ef4444"}, "lineStyle": {"color": "#ef4444", "width": 1.7, "type": "dashed"}, "showSymbol": False, "endLabel": {"show": True, "formatter": f"▼ {s3w['p_down']}%", "color": "#fca5a5", "fontSize": 9.5, "fontWeight": "bold"}, "z": 11},
        {"id": "当日出来高", "name": "当日出来高", "type": "bar", "xAxisIndex": 1, "yAxisIndex": 1, "data": [{"value": 0, "itemStyle": {"color": "transparent"}} if v is None else {"value": v, "itemStyle": {"color": "rgba(16,185,129,.52)" if d > 0 else "rgba(239,68,68,.52)"}} for v, d in zip(traj["actual_vols"], traj["actual_dirs"])], "barMaxWidth": 4},
        {"id": "疑似CVD", "name": "疑似CVD", "type": "line", "xAxisIndex": 1, "yAxisIndex": 2, "data": traj["cvd_arr"], "itemStyle": {"color": "#22d3ee"}, "lineStyle": {"color": "#22d3ee", "width": 1.6}, "areaStyle": {"color": "rgba(34,211,238,.10)"}, "showSymbol": False},
    ]

    alert_ctx = {
        "symbol": sym, "entry_lo": round(ent_ref * 0.997, 6), "entry_hi": round(ent_ref * 1.003, 6),
        "half_r": half_r_ref, "tp": tp_ref, "sl": sl_ref
    }
    _render_crypto_echarts(
        {
            "backgroundColor": "#050811",
            "legend": {"data": ["当日実測", "ライブ修正", "朝ロック", "VWAP", "疑似CVD"], "textStyle": {"color": "#cbd5e1", "fontSize": 9.5}},
            "axisPointer": {"link": [{"xAxisIndex": "all"}]},
            "grid": [{"top": 38, "height": "57%", "left": 8, "right": 56, "containLabel": False}, {"top": "74%", "height": "18%", "left": 8, "right": 56, "containLabel": False}],
            "xAxis": [
                {"type": "category", "gridIndex": 0, "boundaryGap": False, "data": traj["slots"], "axisLabel": {"show": False}},
                {"type": "category", "gridIndex": 1, "boundaryGap": False, "data": traj["slots"], "axisLabel": {"color": "#94a3b8", "fontSize": 9, "interval": "auto", "hideOverlap": True}},
            ],
            "yAxis": [
                {"type": "value", "gridIndex": 0, "position": "right", "scale": True, "splitLine": {"lineStyle": {"color": "rgba(255,255,255,.04)"}}, "axisLabel": {"color": "#94a3b8", "fontSize": 9}},
                {"type": "value", "gridIndex": 1, "show": False},
                {"type": "value", "gridIndex": 1, "position": "right", "scale": True, "splitLine": {"show": False}, "axisLabel": {"color": "#22d3ee", "fontSize": 8}},
            ],
            "series": series_list,
        },
        height=420 if not pc_cockpit else 480,
        chart_key=f"cdd_5m_{sym}",
        ws_inst_id=f"{sym}-USDT",
        is_1m_mode=False,
        usdjpy=usdjpy,
        pos_ctx=pos_ctx,
        alert_ctx=alert_ctx,
    )

    st.markdown(
        f'<div class="dd-3way-strip"><span style="color:#7dd3fc;font-weight:800;">短期90分3分岐:</span>'
        f'<span><span style="color:#6ee7b7;font-weight:800;">▲上昇 {s3w["p_up"]}%</span> / '
        f'<span style="color:#cbd5e1;font-weight:800;">▶横ばい {s3w["p_flat"]}%</span> / '
        f'<span style="color:#fca5a5;font-weight:800;">▼下落 {s3w["p_down"]}%</span></span></div>',
        unsafe_allow_html=True
    )

    # 最新関連ニュース一覧
    if news_items:
        with st.expander(f"📰 {sym} 関連ニュース・カタリスト速報 ({len(news_items)}件)", expanded=False):
            for n in news_items[:6]:
                sc = "#10b981" if n["sent"] == "POS" else ("#ef4444" if n["sent"] == "NEG" else "#94a3b8")
                st.markdown(
                    f'<div style="font-size:11px;padding:4px 0;border-bottom:1px solid rgba(148,163,184,.12);">'
                    f'<span style="color:{sc};font-weight:800;">[{n["sent"]}]</span> '
                    f'<a href="{html.escape(n["link"])}" target="_blank" style="color:#e2e8f0;text-decoration:none;">{html.escape(n["title"])}</a> '
                    f'<span style="color:#64748b;font-size:9.5px;">({html.escape(n["source"])} / {html.escape(n["age_label"])})</span></div>',
                    unsafe_allow_html=True
                )

    # LAB側へ最新DD解析結果を共有同期
    dd_summary_obj = {
        "symbol": sym,
        "style": in_style,
        "dd_score": int(np.clip(round(50 + traj["est_close_chg"] * 5.0 + (s3w["p_up"] - s3w["p_down"]) * 0.25), 10, 98)),
        "est_open_px": traj["est_open_px"],
        "est_close_px": traj["est_close_px"],
        "est_close_chg": traj["est_close_chg"],
        "dip_time": traj["dip_time"],
        "dip_px": traj["dip_px"],
        "peak_time": traj["peak_time"],
        "peak_px": traj["peak_px"],
        "short_3way": s3w,
        "scenario_probs": mc_res,
        "updated_at": now_jst().strftime("%Y-%m-%d %H:%M:%S"),
    }
    sync_dd_to_shared(sym, dd_summary_obj, persist=True)

    # 15秒非破壊差分パッチ
    if hasattr(st, "fragment") and auto_sync:
        @st.fragment(run_every="15s")
        def _cdd_live_patch():
            runs = int(st.session_state.get(frag_run_key, 0)) + 1
            st.session_state[frag_run_key] = runs
            if runs <= 1:
                return
            st_tick = _compute_snap()
            if not st_tick.get("valid"):
                return
            tr_t = st_tick["traj"]
            px_t = st_tick["curr_px"]
            chg_t = st_tick["chg_pct"]
            s3_t = tr_t["short_3way"]
            aura_t = "#10b981" if tr_t["est_close_chg"] >= 0 else "#ef4444"
            chg_c_t = "#10b981" if chg_t >= 0 else "#ef4444"
            _dispatch_live_patch(
                f"cdd_5m_{sym}",
                {
                    "series_map": {
                        "当日実測": tr_t["actual"],
                        "ライブ修正": tr_t["live_p50"],
                        "VWAP": tr_t["vwap"],
                        "上昇分岐": s3_t["up_path"],
                        "横ばい分岐": s3_t["flat_path"],
                        "下落分岐": s3_t["down_path"],
                        "疑似CVD": tr_t["cvd_arr"],
                    },
                    "end_labels": {
                        "上昇分岐": f"▲ {s3_t['p_up']}%",
                        "横ばい分岐": f"▶ {s3_t['p_flat']}%",
                        "下落分岐": f"▼ {s3_t['p_down']}%",
                    },
                    "dom_updates": {
                        "cdd-live-px": {"text": fmt_usdt(px_t)},
                        "cdd-live-chg": {"text": f"{chg_t:+.2f}% (UTC日足比)", "color": chg_c_t},
                        "cdd-live-close": {"text": f"{fmt_usdt(tr_t['est_close_px'])} ({tr_t['est_close_chg']:+.2f}%)", "color": aura_t},
                        "cdd-hero-card": {"borderColor": aura_t},
                    },
                },
            )
        _cdd_live_patch()
