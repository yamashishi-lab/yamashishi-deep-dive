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
# 1. CSS（スマホ横並び最適化・高密度プロ端末・急変リロック＆コンフルエンス対応）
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
        '.dd-cmd-header{background:linear-gradient(135deg,#0b1120 0%,#0f172a 100%);border:1px solid rgba(56,189,248,.24);border-left:3.5px solid #38bdf8;border-radius:8px;padding:7px 10px;display:flex;flex-direction:column;justify-content:center;min-height:40px;box-sizing:border-box;}'
        '.dd-cmd-title{font-family:"JetBrains Mono",monospace;font-size:13.5px;font-weight:900;letter-spacing:.04em;color:#f8fafc;line-height:1.15;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}'
        '.dd-cmd-title span{color:#38bdf8;font-weight:800;margin-left:4px;}'
        '.dd-cmd-sub{font-size:9px;color:#94a3b8;margin-top:2px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}'
        'div[data-testid="stPopover"]>button{height:34px!important;min-height:34px!important;padding:0 8px!important;border-radius:7px!important;font-family:"JetBrains Mono",sans-serif!important;font-size:10.5px!important;font-weight:700!important;background:rgba(15,23,42,.92)!important;color:#cbd5e1!important;border:1px solid rgba(148,163,184,.22)!important;white-space:nowrap!important;}'
        'div[data-testid="stPopover"]>button svg{display:none!important;}'
        '.st-key-cdd_back_btn button[kind="secondary"]{height:34px!important;min-height:34px!important;padding:0 8px!important;border-radius:7px!important;font-family:"JetBrains Mono",sans-serif!important;font-size:10.5px!important;font-weight:800!important;background:linear-gradient(135deg,rgba(14,165,233,.16),rgba(56,189,248,.08))!important;border:1px solid rgba(56,189,248,.52)!important;color:#38bdf8!important;white-space:nowrap!important;}'
        '[data-testid="stToggle"]{background:#0b1120;border:1px solid rgba(148,163,184,.14);border-radius:7px;padding:0 6px!important;height:32px;display:flex;align-items:center;justify-content:center;box-sizing:border-box;}'
        '[data-testid="stToggle"] label{gap:4px!important;margin:0!important;align-items:center!important;}'
        '[data-testid="stToggle"] label p{font-family:"JetBrains Mono",sans-serif!important;font-size:9.8px!important;font-weight:700!important;color:#cbd5e1!important;white-space:nowrap!important;}'
        '[data-testid="stTextInput"] input,[data-testid="stSelectbox"]>div>div{background:#0b1120!important;border:1px solid rgba(148,163,184,.16)!important;border-radius:7px!important;min-height:32px!important;height:32px!important;font-family:"JetBrains Mono",monospace!important;font-size:11px!important;color:#f8fafc!important;padding-top:0!important;padding-bottom:0!important;}'
        '.pill-badge{display:inline-flex;align-items:center;gap:4px;font-family:"JetBrains Mono",monospace;font-size:9px;font-weight:700;padding:1.5px 6px;border-radius:4px;background:#111827;border:1px solid rgba(148,163,184,.14);color:#94a3b8;margin-right:4px;}'
        '.dd-macro-strip{display:flex;flex-wrap:nowrap;overflow-x:auto;gap:4px;scrollbar-width:none;padding:1px 0 3px 0;}'
        '.dd-macro-strip::-webkit-scrollbar{display:none;}'
        '.dd-macro-chip{flex-shrink:0;background:#0b1120;border:1px solid rgba(148,163,184,.12);border-radius:5px;padding:2px 6px;font-family:"JetBrains Mono",monospace;font-variant-numeric:tabular-nums;font-size:9.5px;display:inline-flex;align-items:center;gap:4px;}'
        '.dd-shock-banner{border-radius:6px;padding:4px 8px;margin:2px 0 4px 0;font-family:"JetBrains Mono",monospace;font-size:10px;font-weight:800;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:4px;}'
        '.dd-hero-card{background:#0b1120;border:1px solid rgba(148,163,184,.14);border-left:3px solid #38bdf8;border-radius:8px;padding:7px 10px;margin:2px 0 4px 0;}'
        '.dd-winrate-bar{display:grid;grid-template-columns:repeat(4,1fr);gap:4px;background:#050811;border:1px solid rgba(148,163,184,.10);border-radius:6px;padding:4px 5px;margin-top:5px;text-align:center;}'
        '.dd-metric-val{font-family:"JetBrains Mono",monospace;font-variant-numeric:tabular-nums;font-size:10.8px;font-weight:800;color:#f8fafc;margin-top:1px;}'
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
        '.dd-fusion-grid,.dd-ev-pulse-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:4px;margin-top:5px;}'
        '.dd-fusion-cell,.dd-ev-cell{background:#050811;border:1px solid rgba(148,163,184,.09);border-radius:5px;padding:4px 5px;}'
        '.dd-pos-hud{background:#111827;border:1px solid rgba(148,163,184,.12);border-left:2.5px solid #10b981;border-radius:7px;padding:7px 9px;margin:4px 0 5px 0;font-variant-numeric:tabular-nums;}'
        '.dd-pos-hud.loss{border-left-color:#ef4444;}'
        '.dd-ev-pulse{background:#111827;border:1px solid rgba(148,163,184,.11);border-left:2.5px solid #38bdf8;border-radius:7px;padding:6px 8px;margin:4px 0 5px 0;font-variant-numeric:tabular-nums;}'
        '.dd-canary-banner{background:#111827;border:1px solid rgba(16,185,129,.25);border-left:2.5px solid #10b981;border-radius:6px;padding:5px 8px;margin-bottom:5px;font-size:10.5px;line-height:1.45;color:#d1fae5;}'
        '.dd-canary-banner.bear{border-color:rgba(239,68,68,.25);border-left-color:#ef4444;color:#fecaca;}'
        '.dd-sc-stack{display:grid;grid-template-columns:1fr;gap:6px;margin:5px 0 7px 0;}'
        '.dd-sc-card{background:#111827;border:1px solid rgba(148,163,184,.10);border-radius:7px;padding:7px 9px;}'
        '.dd-sc-top{display:flex;justify-content:space-between;align-items:flex-start;gap:8px;}'
        '.dd-sc-price{font-family:"JetBrains Mono",monospace;font-variant-numeric:tabular-nums;font-size:13.5px;font-weight:800;color:#f8fafc;}'
        '.dd-3way-strip{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:6px;background:#0b1120;border:1px solid rgba(148,163,184,.12);border-radius:6px;padding:4px 8px;margin:3px 0 4px 0;font-family:"JetBrains Mono",monospace;font-variant-numeric:tabular-nums;font-size:10.2px;}'
        '.dd-cal-strip{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:4px;background:rgba(15,23,42,0.85);border:1px solid rgba(168,85,247,0.28);border-radius:6px;padding:3.5px 8px;margin:2px 0 5px 0;font-family:"JetBrains Mono",monospace;font-size:9.3px;color:#e9d5ff;}'
        '.dd-guide-box{background:#111827;border:1px solid rgba(56,189,248,.22);border-left:2.5px solid #38bdf8;padding:8px 10px;border-radius:7px;font-size:10.8px;line-height:1.6;color:#e0f2fe;}'
        '.dd-memo-box{background:#0b1120;border:1px solid rgba(148,163,184,.12);border-left:2.5px solid #38bdf8;padding:9px 11px;border-radius:7px;margin-bottom:8px;font-size:11.3px;line-height:1.68;color:#f1f5f9;}'
        '.dd-dark-box{background:#0b1120;border:1px solid rgba(148,163,184,.10);padding:8px 10px;border-radius:7px;margin-bottom:7px;font-size:11px;line-height:1.58;color:#cbd5e1;}'
        '.dd-ev-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:4px;margin-top:6px;}'
        '.dd-ws-badge{display:flex;align-items:center;justify-content:space-between;background:#0b1120;border:1px solid rgba(16,185,129,.28);border-left:2.5px solid #10b981;border-radius:5px;padding:2.5px 8px;margin:1px 0 3px 0;font-family:"JetBrains Mono",monospace;font-size:9.5px;color:#6ee7b7;}'
        'iframe[height="0"]{display:none!important;height:0!important;margin:0!important;padding:0!important;}'
        '@media (min-width:768px){.dd-sc-stack{grid-template-columns:repeat(3,1fr);}}'
        '@media (max-width:640px){'
        '[data-testid="stHorizontalBlock"]:has([data-testid="stNumberInput"]){flex-wrap:wrap!important;}'
        '[data-testid="stHorizontalBlock"]:has([data-testid="stNumberInput"])>[data-testid="stColumn"]{flex:1 1 calc(50% - 4px)!important;min-width:calc(50% - 4px)!important;}'
        '.dd-fusion-grid,.dd-ev-pulse-grid,.dd-winrate-bar{grid-template-columns:repeat(2,1fr);}'
        '}'
    )
    st.markdown(f'<div id="page_top_anchor"></div><style>{css}</style>', unsafe_allow_html=True)


# =========================================================================
# 2. 非定常モンテカルロ・コピーバー・時計・非破壊パッチ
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
    n_paths: int = 2000,
) -> dict:
    """UTC時間帯別の非定常ボラティリティ曲線＋t分布(df=3.5)＋対称変量法＋Jump成分を用いたモンテカルロ"""
    if curr_px <= 0:
        return {"valid": False, "tb_tp_prob": 50.0, "tp_touch_prob": 50.0, "sl_touch_prob": 50.0, "p_bull": 25.0, "p_range": 45.0, "p_fade": 10.0, "p_bear": 20.0}

    n_rem = max(4, min(int(n_steps), 96))
    n_half = max(100, int(n_paths) // 2)
    n_tot_paths = n_half * 2

    rng = np.random.default_rng(42)
    z_half = rng.standard_t(3.5, size=(n_half, n_rem)) / math.sqrt(3.5 / 1.5)
    z_t = np.vstack([z_half, -z_half])

    jump_mask = rng.random((n_tot_paths, n_rem)) < 0.025
    jump_dir = np.where(rng.random((n_tot_paths, n_rem)) < 0.5, 1.0, -1.0)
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
    hit_bull = np.any(paths >= bull_trig, axis=1) if bull_trig > 0 else np.zeros(n_tot_paths, dtype=bool)
    hit_bear = np.any(paths <= bear_trig, axis=1) if bear_trig > 0 else np.zeros(n_tot_paths, dtype=bool)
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


def _render_live_clock(sync_interval: int = 15, active: bool = True, data_src: str = "OKX/Bybit"):
    dot_col, st_lbl, b_col, l_col = ("#10b981", "LIVE SYNC", "rgba(16,185,129,.22)", "#6ee7b7") if active else ("#64748b", "STATIC HOLD", "rgba(148,163,184,.12)", "#94a3b8")
    r_html = f'{html.escape(data_src)} | PATCH <span id="cd" class="cnt">{sync_interval}s</span>' if active else f'{html.escape(data_src)} | <span>手動同期</span>'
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
                if (spec.background) el.style.background = spec.background;
                if (spec.border) el.style.border = spec.border;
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
# 3. ECharts 軽量描画エンジン（enable_ws制御・getOption完全廃止・500ms rAF）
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
):
    opt_json = json.dumps(option_dict, ensure_ascii=False)
    safe_ck = re.sub(r"[^A-Za-z0-9_\-]", "_", str(chart_key or "cdd_default"))
    sym_u = normalize_symbol(symbol)
    whale_th = 200000.0 if sym_u in ("BTC", "ETH") else 50000.0
    pos_ctx_js = json.dumps(pos_ctx if isinstance(pos_ctx, dict) else {"active": False}, ensure_ascii=False)
    alert_ctx_js = json.dumps(alert_ctx if isinstance(alert_ctx, dict) else {}, ensure_ascii=False)
    band_js = json.dumps(band_bounds if isinstance(band_bounds, dict) else {"hi": 0.0, "lo": 0.0}, ensure_ascii=False)

    top_bar_html = ""
    if enable_ws:
        top_bar_html = '<div id="top-bar"><div id="ws-live-badge" style="display:inline-flex;align-items:center;background:#111827;border:1px solid rgba(56,189,248,.35);border-radius:4px;padding:1px 5px;font-family:\'JetBrains Mono\',monospace;font-size:9px;flex-shrink:0;">WS接続中</div><div id="hud-line">👆 タップ / ホバーで精密数値表示</div><div id="ctrl-bar"><button id="snd-btn" onclick="toggleSound()">🔇 音声OFF</button><button id="rst-btn" onclick="resetZoom()">↺</button><button id="fs-btn" onclick="toggleFS()">⛶ 横拡大</button></div></div>'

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
      var isUserHovering = false;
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

      var localSeriesMap = {{}};
      if (Array.isArray(opt.series)) {{
        for (var si = 0; si < opt.series.length; si++) {{
          var sr = opt.series[si];
          if (sr && sr.name) {{
            localSeriesMap[sr.name] = Array.isArray(sr.data) ? sr.data.slice() : [];
          }}
        }}
      }}

      chart.getZr().on('mousemove', function() {{ isUserHovering = true; }});
      chart.getZr().on('globalout', function() {{ isUserHovering = false; }});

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
        if (lastAlertTs[key] && (now - lastAlertTs[key]) < 45000) return;
        lastAlertTs[key] = now;
        playBeep(freq, 160);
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
        if (elo > 0 && ehi >= elo && px >= elo && px <= ehi) fireCooldownedAlert('ENTRY', 660, SYM + '、エントリーゾーン到達');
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
          liveCvdDelta = 0.0;
          var p = d.payload || {{}};
          if (p.pos_ctx) POS_CTX = p.pos_ctx;
          if (p.alert_ctx) ALERT_CTX = p.alert_ctx;
          if (p.band_bounds) BAND_BOUNDS = p.band_bounds;
          var sMap = p.series_map || {{}}, elMap = p.end_labels || {{}}, patchSeries = [];
          Object.keys(sMap).forEach(function(sName) {{
            var nd = Array.isArray(sMap[sName]) ? sMap[sName].slice() : sMap[sName];
            if (latestPx !== null && latestPx > 0 && Array.isArray(nd) && !IS_1M_MODE && sName === '当日実測') {{
              for (var j = nd.length - 1; j >= 0; j--) {{
                if (nd[j] !== null && nd[j] !== undefined) {{ nd[j] = latestPx; break; }}
              }}
            }}
            localSeriesMap[sName] = Array.isArray(nd) ? nd.slice() : [];
            var obj = {{ id: sName, name: sName, data: nd }};
            if (Object.prototype.hasOwnProperty.call(elMap, sName)) obj.endLabel = {{ formatter: elMap[sName] }};
            patchSeries.push(obj);
          }});
          var optPatch = {{}};
          if (patchSeries.length > 0) optPatch.series = patchSeries;
          if (Array.isArray(p.x_times) && p.x_times.length > 0) optPatch.xAxis = [{{ data: p.x_times }}, {{ data: p.x_times }}];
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
                    fireCooldownedAlert('WHALE_' + side, side === 'buy' ? 1046 : 392, (side === 'buy' ? 'クジラ大口買い、' : 'クジラ大口売り、') + Math.round(usdVal / 1000) + '千ドル検知');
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
                    fireCooldownedAlert('WHALE_' + side, side === 'buy' ? 1046 : 392, (side === 'buy' ? 'クジラ大口買い、' : 'クジラ大口売り、') + Math.round(usdVal / 1000) + '千ドル検知');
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

          var upd = [];
          if (!IS_1M_MODE && Array.isArray(localSeriesMap['当日実測'])) {{
            var arrA = localSeriesMap['当日実測'];
            var lastIdxA = -1;
            for (var j = arrA.length - 1; j >= 0; j--) {{
              if (arrA[j] !== null && arrA[j] !== undefined) {{ arrA[j] = latestPx; lastIdxA = j; break; }}
            }}
            upd.push({{ id: '当日実測', name: '当日実測', data: arrA }});
            if (lastIdxA >= 0) {{
              ['上昇分岐', '横ばい分岐', '下落分岐'].forEach(function(bName) {{
                var bArr = localSeriesMap[bName];
                if (Array.isArray(bArr) && bArr[lastIdxA] !== null && bArr[lastIdxA] !== undefined) {{
                  bArr[lastIdxA] = latestPx;
                  upd.push({{ id: bName, name: bName, data: bArr }});
                }}
              }});
            }}
          }} else if (IS_1M_MODE && Array.isArray(localSeriesMap['1分足'])) {{
            var arrO = localSeriesMap['1分足'];
            var k = arrO.length - 11;
            if (k >= 0 && Array.isArray(arrO[k]) && arrO[k][0] !== '-') {{
              var bar = arrO[k];
              bar[1] = latestPx;
              if (!isNaN(Number(bar[2]))) bar[2] = Math.min(Number(bar[2]), latestPx);
              if (!isNaN(Number(bar[3]))) bar[3] = Math.max(Number(bar[3]), latestPx);
              upd.push({{ id: '1分足', name: '1分足', data: arrO }});
              ['上昇分岐', '横ばい分岐', '下落分岐'].forEach(function(bName) {{
                var bArr = localSeriesMap[bName];
                if (Array.isArray(bArr) && bArr[k] !== null && bArr[k] !== undefined) {{
                  bArr[k] = latestPx;
                  upd.push({{ id: bName, name: bName, data: bArr }});
                }}
              }});
            }}
          }}
          if (liveCvdDelta !== 0.0 && Array.isArray(localSeriesMap['疑似CVD'])) {{
            var arrC = localSeriesMap['疑似CVD'];
            for (var cIdx = arrC.length - 1; cIdx >= 0; cIdx--) {{
              if (arrC[cIdx] !== null && arrC[cIdx] !== undefined) {{
                arrC[cIdx] = Number(arrC[cIdx]) + liveCvdDelta;
                liveCvdDelta = 0.0;
                break;
              }}
            }}
            upd.push({{ id: '疑似CVD', name: '疑似CVD', data: arrC }});
          }}
          if (upd.length > 0) chart.setOption({{ series: upd }}, {{ notMerge: false, lazyUpdate: true }});
        }});
      }}, 500);
      connectOkxWS();
        """

    html_code = f"""<!DOCTYPE html><html><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0">
    <script src="https://cdn.jsdelivr.net/npm/echarts@5.4.3/dist/echarts.min.js"></script>
    <style>html,body{{width:100%;height:100%;margin:0;padding:0;background:#050811;overflow:hidden;}}#wrap{{display:flex;flex-direction:column;width:100%;height:100%;background:#050811;overflow:hidden;}}#wrap.force-landscape{{position:fixed!important;top:0!important;left:100vw!important;transform:rotate(90deg)!important;transform-origin:top left!important;z-index:999999!important;}}#top-bar{{height:26px;min-height:26px;max-height:26px;background:#0b1120;border-bottom:1px solid rgba(148,163,184,.10);display:flex;align-items:center;justify-content:space-between;gap:5px;padding:0 6px;box-sizing:border-box;flex-shrink:0;}}#hud-line{{flex:1;min-width:0;font-family:'JetBrains Mono',monospace;font-variant-numeric:tabular-nums;font-size:9.5px;color:#94a3b8;white-space:nowrap;overflow-x:auto;scrollbar-width:none;}}#hud-line::-webkit-scrollbar{{display:none;}}#hud-line b{{color:#f8fafc;}}#ctrl-bar{{display:inline-flex;align-items:center;gap:4px;flex-shrink:0;}}#snd-btn,#rst-btn,#fs-btn{{background:#111827;color:#7dd3fc;border:1px solid rgba(56,189,248,.32);border-radius:4px;padding:1.5px 6px;font-size:9px;font-weight:700;cursor:pointer;font-family:'JetBrains Mono',sans-serif;line-height:1.2;}}#snd-btn{{border-color:rgba(148,163,184,.28);color:#94a3b8;}}#c{{flex:1;min-height:0;width:100%;background:#050811;}}</style>
    </head><body><div id="wrap">{top_bar_html}<div id="c"></div></div><script>
      var CHART_KEY = {json.dumps(safe_ck)};
      var STORAGE_KEY = 'cdd_dz_' + CHART_KEY;
      var IS_DUAL = {'true' if is_dual_grid else 'false'};
      var ENABLE_WS = {'true' if enable_ws else 'false'};
      var osOrientationLocked = false;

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

      var el = document.getElementById('c'), wrap = document.getElementById('wrap'), btn = document.getElementById('fs-btn');
      var chart = echarts.init(el, 'dark', {{ renderer: 'canvas', devicePixelRatio: Math.min(window.devicePixelRatio || 2, 2.5) }});
      var opt = {opt_json};
      opt.animationDuration = 180;
      opt.animationDurationUpdate = 140;
      if (opt.legend) {{
        Object.assign(opt.legend, {{ type: 'scroll', top: 2, left: 6, right: 8, pageIconColor: '#7dd3fc', pageIconInactiveColor: '#475569', pageTextStyle: {{ color: '#94a3b8', fontSize: 9 }} }});
      }}
      if (IS_DUAL && Array.isArray(opt.yAxis) && opt.yAxis.length >= 3) {{
        opt.yAxis[2].axisLabel = Object.assign({{}}, opt.yAxis[2].axisLabel || {{}}, {{ formatter: fmtCompact }});
      }}
      if (ENABLE_WS) {{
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
              }} else if (p.seriesName === '疑似CVD' && p.value != null) {{
                parts.push('<span style="color:#22d3ee;">●</span>CVD:<b>' + fmtCompact(p.value) + '</b>');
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
        var xt = IS_DUAL ? [0, 1] : 0;
        opt.dataZoom = [
          {{ type: 'inside', xAxisIndex: xt, filterMode: 'none', throttle: 16, start: zs, end: ze }},
          {{ type: 'slider', show: false, xAxisIndex: xt, filterMode: 'none', throttle: 16, height: 16, bottom: 5, start: zs, end: ze }}
        ];
      }}
      chart.setOption(opt);

      if (ENABLE_WS) {{
        chart.on('datazoom', function(ev) {{
          try {{
            var b = (ev && ev.batch && ev.batch[0]) ? ev.batch[0] : ev;
            if (b && typeof b.start === 'number' && typeof b.end === 'number') {{
              sessionStorage.setItem(STORAGE_KEY, JSON.stringify({{ start: b.start, end: b.end }}));
            }}
          }} catch (e) {{}}
        }});
      }}

      function resetZoom() {{
        try {{ sessionStorage.removeItem(STORAGE_KEY); }} catch (e) {{}}
        chart.dispatchAction({{ type: 'dataZoom', start: 0, end: 100 }});
      }}

      {ws_script}

      function applyLayout(isFS) {{
        var topH = ENABLE_WS ? 26 : 0;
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
      setTimeout(function() {{ applyLayout(false); }}, 60);
    </script></body></html>"""
    components.html(html_code, height=height + 2)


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
    """過去15分足/5分足からUTC時間帯別のリターン分位点・ボラティリティ曲線・Conformal校正倍率を算出"""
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

    # Python標準datetime互換の15分スロット丸め（AttributeError完全解消済）
    cur_slot_str = f"{utc_now.hour:02d}:{(utc_now.minute // 15) * 15:02d}"
    if cur_slot_str in base_slots and live_1m_px > 0:
        actual_map[cur_slot_str] = round_crypto_px(live_1m_px)
        if cur_slot_str not in vwap_map:
            last_vw = list(vwap_map.values())[-1] if vwap_map else live_1m_px
            vwap_map[cur_slot_str] = round_crypto_px(last_vw)
            last_vp1 = list(vwap_p1_map.values())[-1] if vwap_p1_map else live_1m_px
            last_vm1 = list(vwap_m1_map.values())[-1] if vwap_m1_map else live_1m_px
            vwap_p1_map[cur_slot_str] = round_crypto_px(last_vp1)
            vwap_m1_map[cur_slot_str] = round_crypto_px(last_vm1)

    actual_arr = [actual_map.get(sl) for sl in slots]
    vwap_arr = [vwap_map.get(sl) for sl in slots]
    vwap_p1_arr = [vwap_p1_map.get(sl) for sl in slots]
    vwap_m1_arr = [vwap_m1_map.get(sl) for sl in slots]
    cvd_arr = [cvd_map.get(sl) for sl in slots]
    act_vols = [vol_map.get(sl) for sl in slots]
    act_dirs = [dir_map.get(sl, 1) for sl in slots]
    has_actual = bool(actual_map)
    last_act_idx = max([i for i, v in enumerate(actual_arr) if v is not None], default=-1)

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

        # EWMAボラティリティ（λ=0.94）算出によるボラクラスタリング追従強化
        ewma_5m = 0.0
        if len(c5) >= 6:
            r5_seq = np.diff(c5[-30:]) / np.maximum(c5[-30:-1], 1e-12)
            lam = 0.94
            ewma_var = float(r5_seq[0] ** 2)
            for rv in r5_seq[1:]:
                ewma_var = lam * ewma_var + (1.0 - lam) * float(rv ** 2)
            ewma_5m = math.sqrt(max(ewma_var, 0.0))

        sigma_live_15m = max(park_5m * math.sqrt(3.0), ewma_5m * math.sqrt(3.0), abs(ret_15m) * 0.55, 0.0025)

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

    # ATR適応型の推定清算帯（ボラティリティに応じた動的幅）
    liq_zones = []
    swing_hi, swing_lo = 0.0, 0.0
    atr_r = float(np.clip(sigma_live_15m * 3.5, 0.012, 0.045))
    if src_today is not None and not src_today.empty:
        recent_bars = src_today.tail(96)
        swing_hi = float(recent_bars["High"].max())
        swing_lo = float(recent_bars["Low"].min())
        if swing_hi > 0:
            liq_zones.append({
                "name": "🧲 推定清算帯(上)",
                "lo": round_crypto_px(swing_hi * (1.0 + atr_r * 0.7)),
                "hi": round_crypto_px(swing_hi * (1.0 + atr_r * 1.2)),
                "dir": "UP"
            })
        if swing_lo > 0:
            liq_zones.append({
                "name": "🧲 推定清算帯(下)",
                "lo": round_crypto_px(swing_lo * (1.0 - atr_r * 1.2)),
                "hi": round_crypto_px(swing_lo * (1.0 - atr_r * 0.7)),
                "dir": "DOWN"
            })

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
                up_mag_px = swing_hi * (1.0 + atr_r * 0.95)
                dn_mag_px = swing_lo * (1.0 - atr_r * 0.95)
                if shock_mode == "SHOCK_SURGE" and swing_hi > apx and (up_mag_px - apx) / apx <= 0.055:
                    magnet_pull = ((up_mag_px - apx) / apx) * 0.45 * decay_curve
                elif shock_mode == "SHOCK_CRASH" and swing_lo < apx and (apx - dn_mag_px) / apx <= 0.055:
                    magnet_pull = -((apx - dn_mag_px) / apx) * 0.45 * decay_curve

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
