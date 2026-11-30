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
# =========================================================================
# 6. サブタブ用高度分析（曜日ヒートマップ・28分割VP・AI投資メモ）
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
        bars = [{"value": round(float(hist[i]), 1), "itemStyle": {"color": "#f59e0b" if i == poc_i else "#38bdf8"}} for i in range(28)]
        return {
            "valid": True,
            "labels": [fmt_usdt(c) for c in centers],
            "bars": bars,
            "poc_px": centers[poc_i],
            "curr_bin_idx": int(np.clip((curr_px - p_min) / max(bw, 1e-12), 0, 27)),
        }
    except Exception:
        return {"valid": False}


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
        f"・【守り】IF {bear_trig} 割れ（推定清算帯下抜け） → THEN 機械的に逆指値撤退し資本を保全\n"
        f"・【警戒】IF {deriv_lbl} / {shock_lbl} → THEN レバレッジ清算連鎖によるヒゲに注意し2回分割指値で待機"
    )
    return fallback, "⚙️ クオンツ自動生成プレイブック（API未接続時フォールバック）"


# =========================================================================
# 7. メイン描画関数（CRYPTO DEEP DIVE v4.5 強制トップスクロール＆急変適応版）
# =========================================================================
def render_crypto_deep_dive_page(init_symbol: str = "BTC", init_style: str = "デイトレード"):
    _inject_crypto_dd_css()
    inject_force_scroll_top_js(st.session_state.get("scroll_top_trig", 0))

    STYLES = ["デイトレード", "スキャルピング", "スイングトレード", "バイ＆ホールド"]
    eff_style = init_style if init_style in STYLES else STYLES[0]

    h1, h2, h3 = st.columns([2.25, 0.85, 0.90])
    h1.markdown(
        '<div class="dd-cmd-header">'
        '<div class="dd-cmd-title">CRYPTO DEEP DIVE<span>v4.5</span></div>'
        '<div class="dd-cmd-sub">急騰急落リロック予測・実板壁・BTC伝播・非定常MC・軽量WS</div>'
        '</div>',
        unsafe_allow_html=True
    )
    with h2:
        with (st.popover("操作ガイド", use_container_width=True) if hasattr(st, "popover") else st.expander("操作ガイド")):
            st.markdown(
                '<div class="dd-guide-box"><b>CRYPTO DEEP DIVE v4.5 操作ガイド</b><br>'
                '1. <b>急騰・急落リアルタイムリロック:</b> 直近15分騰落率や出来高スパイクが閾値を超えると平均回帰を解除し、最新1分足を起点とした指数減衰モメンタム＋清算マグネット軌道へ自動切替します。<br>'
                '2. <b>実板オーダーブック壁＆コンフルエンス:</b> 最強買い壁・売り壁をチャート上に水平描画し、複数指標が0.8%以内に重なる強支持・強抵抗帯を自動抽出します。<br>'
                '3. <b>オンライン予測精度校正:</b> 過去台帳のカバレッジ率（帯内的中率）から予測ファン幅を自動キャリブレーションします。</div>',
                unsafe_allow_html=True
            )
    if h3.button("LABへ戻る", key="cdd_back_btn", use_container_width=True, type="secondary"):
        st.session_state["navigation_page"] = "TOP"
        st.session_state["scroll_top_trig"] = int(time.time() * 1000)
        st.rerun()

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
    if frag_run_key not in st.session_state:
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
            step_sigmas=traj.get("rem_step_sigmas"), n_steps=36, n_paths=2000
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

        return {
            "valid": True,
            "df_1d": df_1d,
            "df_5m": df_5m,
            "deriv": deriv,
            "ob": ob,
            "key_levels": key_lv,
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
    curr_px = snap["curr_px"]
    chg_pct = snap["chg_pct"]
    evp = snap["ev"]
    mc_res = snap["mc_res"]
    news_items = snap["news_items"]

    _render_live_clock(sync_interval=15, active=auto_sync, data_src=f"{snap['data_src']} ({snap['updated_jst']})")
    st.markdown(
        f'<div class="dd-ws-badge"><span>● <b>OKX/Bybit 軽量WS直結</b> ({sym}-USDT / リアルCVD＆クジラ監視)</span>'
        f'<span style="color:#94a3b8;font-size:8.8px;">USD/JPY: ¥{usdjpy:.2f} ({usdjpy_diff:+.2f}%)</span></div>',
        unsafe_allow_html=True
    )

    sh_mode = traj.get("shock_mode", "NORMAL")
    sh_col = traj.get("shock_color", "#38bdf8")
    sh_bg = "rgba(16,185,129,0.16)" if sh_mode == "SHOCK_SURGE" else ("rgba(239,68,68,0.18)" if sh_mode == "SHOCK_CRASH" else "rgba(15,23,42,0.85)")
    st.markdown(
        f'<div class="dd-shock-banner" id="cdd-shock-banner" style="background:{sh_bg};border:1px solid {sh_col};color:{sh_col};">'
        f'<span>{html.escape(traj.get("shock_badge", ""))}</span>'
        f'<span style="color:#e2e8f0;font-size:9px;">当日誤差MAE: <b>{traj.get("mae_today_pct", 0.0):.2f}%</b> ｜ 帯内校正率: <b>{traj.get("hist_cov_pct", 82.0):.0f}%</b> (x{traj.get("cal_scale", 1.0):.2f})</span>'
        f'</div>',
        unsafe_allow_html=True
    )

    brk_list = traj.get("breaking_news") or []
    if brk_list:
        bn = brk_list[0]
        b_col = "#10b981" if bn["sent"] == "POS" else ("#ef4444" if bn["sent"] == "NEG" else "#fde047")
        st.markdown(
            f'<div class="dd-shock-banner" style="background:rgba(127,29,29,0.22);border:1px solid {b_col};color:#f8fafc;">'
            f'<span>🚨 速報カタリスト反映済 [{html.escape(bn["age_label"])}]: {html.escape(bn["title"][:44])}</span>'
            f'</div>',
            unsafe_allow_html=True
        )

    fng_col = "#10b981" if fng["value"] >= 55 else ("#ef4444" if fng["value"] <= 35 else "#fde047")
    btc_col = "#10b981" if traj["btc_lag_pct"] >= 0 else "#ef4444"
    fr_chip = ""
    if deriv.get("valid"):
        fr_v = deriv["funding_rate_pct"]
        oi_m = deriv["oi_usd"] / 1_000_000.0
        fr_chip = (
            f'<div class="dd-macro-chip"><span style="color:#64748b;">FR</span><span style="color:{deriv["edge_color"]};font-weight:800;">{fr_v:+.4f}%</span></div>'
            f'<div class="dd-macro-chip"><span style="color:#64748b;">OI(4h)</span><span style="color:#c084fc;font-weight:800;">${oi_m:,.1f}M ({deriv.get("oi_chg_4h_pct", 0):+.1f}%)</span></div>'
        )
    ob_chip = ""
    if ob.get("valid"):
        imb_v = float(ob.get("imbalance_pct", 0.0))
        ob_c = "#10b981" if imb_v >= 0 else "#ef4444"
        ob_chip = f'<div class="dd-macro-chip"><span style="color:#64748b;">板不均衡</span><span style="color:{ob_c};font-weight:800;">{imb_v:+.1f}%</span></div>'

    st.markdown(
        f'<div class="dd-macro-strip">'
        f'{fr_chip}'
        f'{ob_chip}'
        f'<div class="dd-macro-chip"><span style="color:#64748b;">F&G</span><span style="color:{fng_col};font-weight:800;">{fng["value"]} ({html.escape(fng["label"])})</span></div>'
        f'<div class="dd-macro-chip"><span style="color:#64748b;">対BTC相関/β</span><span style="color:#38bdf8;font-weight:800;">r={traj["btc_corr"]} / β={traj["btc_beta"]}</span></div>'
        f'<div class="dd-macro-chip"><span style="color:#64748b;">対BTC出遅れ</span><span style="color:{btc_col};font-weight:800;">{traj["btc_lag_pct"]:+.2f}%</span></div>'
        f'</div>',
        unsafe_allow_html=True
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
        f'<div><span class="pill-badge">{sym}/USDT</span><span class="pill-badge">{html.escape(in_style)}</span><span class="pill-badge">{html.escape(meta["genre"])}</span></div>'
        f'<div style="font-size:14.5px;font-weight:800;color:#f8fafc;margin-top:2px;">{html.escape(meta["name"])}</div>'
        f'<div style="font-size:9.3px;color:#94a3b8;">{html.escape(meta["theme"])}</div>'
        f'</div>'
        f'<div style="text-align:right;flex-shrink:0;">'
        f'<div id="cdd-live-px" style="font-family:\'JetBrains Mono\',monospace;font-size:16px;font-weight:800;color:#fff;">{fmt_usdt(curr_px)}</div>'
        f'<div id="cdd-live-jpy" style="font-family:\'JetBrains Mono\',monospace;font-size:11px;font-weight:700;color:#fde047;">{fmt_jpy(curr_px, usdjpy)}</div>'
        f'<div id="cdd-live-chg" style="font-family:\'JetBrains Mono\',monospace;font-size:10.5px;font-weight:700;color:{chg_col};">{chg_pct:+.2f}% (UTC日足比)</div>'
        f'</div></div>'
        f'<div style="margin-top:4px;"><div style="display:flex;justify-content:space-between;font-size:8.6px;color:#64748b;font-family:\'JetBrains Mono\',monospace;">'
        f'<span>1Y安 {fmt_usdt(lo_52)}</span><span>レンジ位置 {pos_52:.0f}%</span><span>1Y高 {fmt_usdt(hi_52)}</span></div>'
        f'<div class="dd-range-track"><div class="dd-range-dot" style="left:{pos_52:.1f}%;"></div></div></div>'
        f'<div class="dd-winrate-bar">'
        f'<div><div class="dd-metric-lbl">UTC日足着地予測</div><div class="dd-metric-val" id="cdd-live-close" style="color:{aura_col};">{fmt_usdt(traj["est_close_px"])} ({traj["est_close_chg"]:+.2f}%)</div></div>'
        f'<div><div class="dd-metric-lbl">押し目候補(UTC)</div><div class="dd-metric-val" style="color:#38bdf8;">{traj["dip_time"]} ({fmt_usdt(traj["dip_px"])})</div></div>'
        f'<div><div class="dd-metric-lbl">高値想定(UTC)</div><div class="dd-metric-val" style="color:#fde047;">{traj["peak_time"]} ({fmt_usdt(traj["peak_px"])})</div></div>'
        f'<div><div class="dd-metric-lbl">非定常MC勝率</div><div class="dd-metric-val" style="color:{evp["color"]};">{evp["tb_fpt"]:.1f}%</div></div>'
        f'</div></div>',
        unsafe_allow_html=True
    )

    tab1, tab2, tab3, tab4 = st.tabs(["24h 1日軌道", "対BTC β・曜日", "先物需給・実板・28VP", "AI投資メモ・ニュース"])

    with tab1:
        st.markdown('<div class="dd-dock-wrap"><div class="dd-dock-head"><span>CRYPTO COMMAND DOCK (現物LONG専念)</span><span>4 MODES</span></div><div class="dd-dock-nav">', unsafe_allow_html=True)
        sel_dock = st.radio("コマンド", ["執行", "レーダー", "シナリオ", "計算"], index=0, horizontal=True, label_visibility="collapsed", key="cdd_dock_radio")
        st.markdown('</div>', unsafe_allow_html=True)

        ent_ref, half_r_ref, tp_ref, sl_ref = snap["ent_ref"], snap["half_r_ref"], snap["tp_ref"], snap["sl_ref"]
        dca2_px = round_crypto_px(max(float(ob.get("bid_wall_px", 0.0)) * 1.0015 if ob.get("valid") else 0.0, traj["bear_trig"]))
        dca2_px = round_crypto_px(min(ent_ref * 0.996, max(dca2_px, sl_ref * 1.004)))
        avg_dca_px = round_crypto_px((ent_ref + dca2_px) * 0.5)
        eff_rr = round(max(tp_ref - avg_dca_px, 0.0) / max(avg_dca_px - sl_ref, avg_dca_px * 0.003), 2)
        pos_ctx = {"active": False}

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
                unsafe_allow_html=True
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
                f'<div class="dd-ev-pulse" style="border-left-color:{evp["color"]};">'
                f'<div style="display:flex;justify-content:space-between;align-items:center;">'
                f'<span style="font-size:9.8px;font-weight:900;color:#cbd5e1;">EV PULSE // 非定常ボラ2000本MC物理確率</span>'
                f'<span style="font-family:JetBrains Mono,monospace;font-size:9.8px;font-weight:800;color:{evp["color"]};">{html.escape(evp["status"])}</span></div>'
                f'<div class="dd-ev-pulse-grid">'
                f'<div class="dd-ev-cell"><div class="dd-metric-lbl">二壁MC勝率</div><div style="font-family:JetBrains Mono,monospace;font-size:11px;font-weight:800;color:{evp["color"]};">{evp["tb_fpt"]:.1f}%</div></div>'
                f'<div class="dd-ev-cell"><div class="dd-metric-lbl">損益分岐勝率</div><div style="font-family:JetBrains Mono,monospace;font-size:11px;font-weight:800;color:#cbd5e1;">{evp["be_wr"]:.1f}%</div></div>'
                f'<div class="dd-ev-cell"><div class="dd-metric-lbl">現在RR比</div><div style="font-family:JetBrains Mono,monospace;font-size:11px;font-weight:800;color:#fde047;">1:{evp["rr"]:.2f}</div></div>'
                f'<div class="dd-ev-cell"><div class="dd-metric-lbl">期待値エッジ</div><div style="font-family:JetBrains Mono,monospace;font-size:11px;font-weight:800;color:{evp["color"]};">{ed_sgn}{evp["edge_pct"]:.1f}%</div></div>'
                f'</div></div>',
                unsafe_allow_html=True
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
                    f'<div class="dd-pos-hud{" loss" if pnl_jpy < 0 else ""}">'
                    f'<div style="display:flex;justify-content:space-between;font-size:10.5px;font-weight:800;">'
                    f'<span>SPOT POS // {fmt_qty(p_qty)} {sym} @ {fmt_usdt(p_ent)}</span>'
                    f'<span style="color:{p_col};">{"+" if pnl_jpy >= 0 else "-"}¥{abs(pnl_jpy):,.0f} ({pnl_pct:+.2f}% / {r_mult:+.2f}R)</span></div>'
                    f'<div style="font-size:9.8px;color:#fde047;margin-top:3px;">{trail_adv}</div></div>',
                    unsafe_allow_html=True
                )
                pos_ctx = {"active": True, "entry": p_ent, "qty": p_qty, "sl": p_sl}
        elif sel_dock == "レーダー":
            sess = get_crypto_session_regime()
            st.markdown(f'<div class="dd-canary-banner"><b>🕒 {html.escape(sess["label"])}</b><br>{html.escape(sess["advice"])}</div>', unsafe_allow_html=True)
            confs = key_lv.get("confluences") or []
            if confs:
                conf_html = "<br>".join(html.escape(c["label"]) for c in confs[:4])
                st.markdown(f'<div class="dd-canary-banner" style="border-left-color:#c084fc;border-color:rgba(168,85,247,0.35);color:#f3e8ff;"><b>📐 MTFコンフルエンス（重複強抵抗・強支持帯）:</b><br>{conf_html}</div>', unsafe_allow_html=True)
            if deriv.get("valid"):
                st.markdown(
                    f'<div class="dd-canary-banner{" bear" if deriv["funding_rate_pct"] >= 0.05 else ""}">'
                    f'<b>📊 先物需給エッジ（{html.escape(deriv["source"])} / OI ${deriv["oi_usd"] / 1e6:,.1f}M / 4h {deriv.get("oi_chg_4h_pct", 0):+.1f}%）:</b><br>{html.escape(deriv["edge_label"])}</div>',
                    unsafe_allow_html=True
                )
            if sym != "BTC" and abs(traj["btc_lag_pct"]) >= 0.4:
                is_bull_lag = traj["btc_lag_pct"] > 0
                st.markdown(
                    f'<div class="dd-canary-banner{" bear" if not is_bull_lag else ""}">'
                    f'<b>{"🚀 対BTC 買い出遅れ検知" if is_bull_lag else "⚠️ 対BTC 連れ安警戒"} ({traj["btc_lag_pct"]:+.2f}%):</b> '
                    f'直近1時間のBTC変動（β={traj["btc_beta"]}）に対して{sym}が{"出遅れており追従上昇余地" if is_bull_lag else "先行下落または連れ安リスク"}があります（予測軌道に反映済）。</div>',
                    unsafe_allow_html=True
                )
        elif sel_dock == "シナリオ":
            st.markdown(
                f'<div class="dd-sc-stack">'
                f'<div class="dd-sc-card" style="border-left:2.5px solid #10b981;"><div class="dd-sc-top"><div><div style="font-weight:800;color:#6ee7b7;font-size:11px;">上振れ突破（配分 {mc_res["p_bull"]:.1f}%）</div><div style="font-size:9.8px;color:#cbd5e1;">トリガー: {fmt_usdt(traj["bull_trig"])} 超え</div></div><div style="text-align:right;"><div class="dd-sc-price" style="color:#10b981;">{fmt_usdt(traj["bull_target"])}</div></div></div></div>'
                f'<div class="dd-sc-card" style="border-left:2.5px solid #38bdf8;"><div class="dd-sc-top"><div><div style="font-weight:800;color:#7dd3fc;font-size:11px;">標準レンジ（配分 {mc_res["p_range"] + mc_res["p_fade"]:.1f}%）</div><div style="font-size:9.8px;color:#cbd5e1;">押目 {traj["dip_time"]} → 高値 {traj["peak_time"]}</div></div><div style="text-align:right;"><div class="dd-sc-price" style="color:#7dd3fc;">{fmt_usdt(traj["est_close_px"])}</div></div></div></div>'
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

        tf_c1, tf_c2 = st.columns([1.6, 2.4])
        sel_tf = tf_c1.selectbox("表示足", ["15分足(24h全体)", "1分足(直近90分ズーム)"], label_visibility="collapsed", key=f"cdd_tf_{sym}")
        show_liq_asia = tf_c2.toggle("🧲 清算帯・実板壁・Asia高安", value=True, key=f"cdd_liq_{sym}")

        alert_ctx = {
            "symbol": sym,
            "entry_lo": round_crypto_px(ent_ref * 0.997),
            "entry_hi": round_crypto_px(ent_ref * 1.003),
            "half_r": half_r_ref,
            "tp": tp_ref,
            "sl": sl_ref,
        }

        use_1m = bool(sel_tf == "1分足(直近90分ズーム)" and z1_pay.get("valid"))
        if use_1m:
            z1 = z1_pay
            ml_1m = [
                {"yAxis": tp_ref, "lineStyle": {"color": "#10b981", "type": "dashed", "width": 1.3}, "label": {"formatter": f"TP {fmt_usdt(tp_ref)}", "color": "#6ee7b7", "fontSize": 8.5, "position": "insideStartTop"}},
                {"yAxis": sl_ref, "lineStyle": {"color": "#ef4444", "type": "dashed", "width": 1.3}, "label": {"formatter": f"SL {fmt_usdt(sl_ref)}", "color": "#fca5a5", "fontSize": 8.5, "position": "insideStartBottom"}},
            ]
            if show_liq_asia and ob.get("valid"):
                if ob.get("ask_wall_px", 0) > 0:
                    ml_1m.append({"yAxis": ob["ask_wall_px"], "lineStyle": {"color": "#f59e0b", "type": "dotted", "width": 1.1}, "label": {"formatter": f"売壁 {fmt_usdt(ob['ask_wall_px'])}", "color": "#fde047", "fontSize": 8.0, "position": "insideEndTop"}})
                if ob.get("bid_wall_px", 0) > 0:
                    ml_1m.append({"yAxis": ob["bid_wall_px"], "lineStyle": {"color": "#38bdf8", "type": "dotted", "width": 1.1}, "label": {"formatter": f"買壁 {fmt_usdt(ob['bid_wall_px'])}", "color": "#7dd3fc", "fontSize": 8.0, "position": "insideEndBottom"}})

            s_1m = [
                {"id": "1分足", "name": "1分足", "type": "candlestick", "xAxisIndex": 0, "yAxisIndex": 0, "data": z1["ohlc"], "itemStyle": {"color": "rgba(16,185,129,.78)", "color0": "rgba(239,68,68,.78)", "borderColor": "#10b981", "borderColor0": "#ef4444", "borderWidth": 1}, "z": 14},
                {"id": "9EMA", "name": "9EMA", "type": "line", "xAxisIndex": 0, "yAxisIndex": 0, "data": z1["ema9"], "itemStyle": {"color": "#38bdf8"}, "lineStyle": {"color": "#38bdf8", "width": 1.4}, "smooth": 0.12, "showSymbol": False, "connectNulls": True, "z": 7},
                {"id": "20EMA", "name": "20EMA", "type": "line", "xAxisIndex": 0, "yAxisIndex": 0, "data": z1["ema20"], "itemStyle": {"color": "#c084fc"}, "lineStyle": {"color": "#c084fc", "width": 1.4}, "smooth": 0.12, "showSymbol": False, "connectNulls": True, "z": 6},
                {"id": "VWAP", "name": "VWAP", "type": "line", "xAxisIndex": 0, "yAxisIndex": 0, "data": z1["vwap"], "itemStyle": {"color": "#fbbf24"}, "lineStyle": {"color": "#fbbf24", "width": 1.3, "type": "dotted"}, "showSymbol": False, "connectNulls": True, "markLine": {"symbol": ["none", "none"], "data": ml_1m}, "z": 6},
                {"id": "上昇分岐", "name": "上昇分岐", "type": "line", "xAxisIndex": 0, "yAxisIndex": 0, "data": z1["up_path"], "itemStyle": {"color": "#10b981"}, "lineStyle": {"color": "#10b981", "width": 1.8, "type": "dashed"}, "smooth": 0.15, "showSymbol": False, "connectNulls": True, "endLabel": {"show": True, "distance": 4, "formatter": f"▲ {z1['p_up']}%", "color": "#6ee7b7", "fontSize": 9.5, "fontWeight": "bold", "fontFamily": "JetBrains Mono"}, "z": 11},
                {"id": "横ばい分岐", "name": "横ばい分岐", "type": "line", "xAxisIndex": 0, "yAxisIndex": 0, "data": z1["flat_path"], "itemStyle": {"color": "#94a3b8"}, "lineStyle": {"color": "#94a3b8", "width": 1.6, "type": "dotted"}, "smooth": 0.15, "showSymbol": False, "connectNulls": True, "endLabel": {"show": True, "distance": 4, "formatter": f"▶ {z1['p_flat']}%", "color": "#cbd5e1", "fontSize": 9.5, "fontWeight": "bold", "fontFamily": "JetBrains Mono"}, "z": 10},
                {"id": "下落分岐", "name": "下落分岐", "type": "line", "xAxisIndex": 0, "yAxisIndex": 0, "data": z1["down_path"], "itemStyle": {"color": "#ef4444"}, "lineStyle": {"color": "#ef4444", "width": 1.8, "type": "dashed"}, "smooth": 0.15, "showSymbol": False, "connectNulls": True, "endLabel": {"show": True, "distance": 4, "formatter": f"▼ {z1['p_down']}%", "color": "#fca5a5", "fontSize": 9.5, "fontWeight": "bold", "fontFamily": "JetBrains Mono"}, "z": 11},
                {"id": "1分出来高", "name": "1分出来高", "type": "bar", "xAxisIndex": 1, "yAxisIndex": 1, "data": z1["vol_bars"], "barMaxWidth": 5},
                {"id": "疑似CVD", "name": "疑似CVD", "type": "line", "xAxisIndex": 1, "yAxisIndex": 2, "data": z1["cvd"], "itemStyle": {"color": "#22d3ee"}, "lineStyle": {"color": "#22d3ee", "width": 1.6}, "areaStyle": {"color": "rgba(34,211,238,.10)"}, "showSymbol": False, "connectNulls": True},
            ]
            _render_crypto_echarts(
                {
                    "backgroundColor": "#050811",
                    "legend": {"data": ["1分足", "9EMA", "20EMA", "VWAP", "疑似CVD"], "textStyle": {"color": "#cbd5e1", "fontSize": 9.5}},
                    "axisPointer": {"link": [{"xAxisIndex": "all"}]},
                    "grid": [{"top": 38, "height": "57%", "left": 8, "right": 72, "containLabel": False}, {"top": "74%", "height": "18%", "left": 8, "right": 72, "containLabel": False}],
                    "xAxis": [
                        {"type": "category", "gridIndex": 0, "boundaryGap": True, "data": z1["times"], "axisLabel": {"show": False}},
                        {"type": "category", "gridIndex": 1, "boundaryGap": True, "data": z1["times"], "axisLabel": {"color": "#94a3b8", "fontSize": 9, "interval": "auto", "hideOverlap": True}},
                    ],
                    "yAxis": [
                        {"type": "value", "gridIndex": 0, "position": "right", "scale": True, "splitLine": {"lineStyle": {"color": "rgba(255,255,255,.04)"}}, "axisLabel": {"color": "#94a3b8", "fontSize": 8.5}},
                        {"type": "value", "gridIndex": 1, "show": False},
                        {"type": "value", "gridIndex": 1, "position": "right", "scale": True, "splitLine": {"show": False}, "axisLabel": {"color": "#22d3ee", "fontSize": 8}},
                    ],
                    "series": s_1m,
                },
                height=420 if not pc_cockpit else 480,
                chart_key=f"cdd_1m_{sym}",
                symbol=sym,
                is_1m_mode=True,
                usdjpy=usdjpy,
                pos_ctx=pos_ctx,
                alert_ctx=alert_ctx,
                enable_ws=True,
                band_bounds=traj.get("band_bounds"),
            )
            st.markdown(
                f'<div class="dd-3way-strip"><span style="color:#7dd3fc;font-weight:800;">1分足・直近10分3分岐:</span>'
                f'<span><span style="color:#6ee7b7;font-weight:800;">▲上昇 {z1["p_up"]}%</span> / '
                f'<span style="color:#cbd5e1;font-weight:800;">▶横ばい {z1["p_flat"]}%</span> / '
                f'<span style="color:#fca5a5;font-weight:800;">▼下落 {z1["p_down"]}%</span></span></div>',
                unsafe_allow_html=True
            )
        else:
            s3w = traj["short_3way"]
            ml_data = [
                {"yAxis": tp_ref, "lineStyle": {"color": "#10b981", "type": "dashed", "width": 1.3}, "label": {"formatter": f"TP {fmt_usdt(tp_ref)}", "color": "#6ee7b7", "fontSize": 8.5, "position": "insideStartTop", "backgroundColor": "rgba(5,8,17,.88)", "padding": [1, 4], "borderRadius": 3}},
                {"yAxis": half_r_ref, "lineStyle": {"color": "#facc15", "type": "dashed", "width": 1.1}, "label": {"formatter": f"+1.0R {fmt_usdt(half_r_ref)}", "color": "#fde047", "fontSize": 8.0, "position": "insideMiddleTop", "backgroundColor": "rgba(5,8,17,.88)", "padding": [1, 4], "borderRadius": 3}},
                {"yAxis": sl_ref, "lineStyle": {"color": "#ef4444", "type": "dashed", "width": 1.3}, "label": {"formatter": f"SL {fmt_usdt(sl_ref)}", "color": "#fca5a5", "fontSize": 8.5, "position": "insideStartBottom", "backgroundColor": "rgba(5,8,17,.88)", "padding": [1, 4], "borderRadius": 3}},
            ]
            if show_liq_asia:
                if traj.get("asia_high"):
                    ml_data.append({"yAxis": traj["asia_high"], "lineStyle": {"color": "#7dd3fc", "type": "dotted", "width": 1.1}, "label": {"formatter": f"Asia高 {fmt_usdt(traj['asia_high'])}", "color": "#7dd3fc", "fontSize": 8.0, "position": "insideEndTop"}})
                if traj.get("asia_low"):
                    ml_data.append({"yAxis": traj["asia_low"], "lineStyle": {"color": "#fda4af", "type": "dotted", "width": 1.1}, "label": {"formatter": f"Asia安 {fmt_usdt(traj['asia_low'])}", "color": "#fda4af", "fontSize": 8.0, "position": "insideEndBottom"}})
                if ob.get("valid"):
                    if ob.get("ask_wall_px", 0) > 0:
                        ml_data.append({"yAxis": ob["ask_wall_px"], "lineStyle": {"color": "#f59e0b", "type": "solid", "width": 1.2}, "label": {"formatter": f"売壁 {fmt_usdt(ob['ask_wall_px'])} (${ob['ask_wall_usd'] / 1e3:,.0f}k)", "color": "#fde047", "fontSize": 8.0, "position": "insideMiddleBottom", "backgroundColor": "rgba(5,8,17,.88)", "padding": [1, 4], "borderRadius": 3}})
                    if ob.get("bid_wall_px", 0) > 0:
                        ml_data.append({"yAxis": ob["bid_wall_px"], "lineStyle": {"color": "#0ea5e9", "type": "solid", "width": 1.2}, "label": {"formatter": f"買壁 {fmt_usdt(ob['bid_wall_px'])} (${ob['bid_wall_usd'] / 1e3:,.0f}k)", "color": "#7dd3fc", "fontSize": 8.0, "position": "insideMiddleTop", "backgroundColor": "rgba(5,8,17,.88)", "padding": [1, 4], "borderRadius": 3}})

            ma_data = [
                [{"name": "アジア(JST9-15)", "xAxis": "00:00", "itemStyle": {"color": "rgba(56,189,248,.03)"}, "label": {"position": "insideBottom", "color": "rgba(125,211,252,.65)", "fontSize": 8}}, {"xAxis": "06:00"}],
                [{"name": "ロンドン(JST15-22)", "xAxis": "06:00", "itemStyle": {"color": "rgba(168,85,247,.03)"}, "label": {"position": "insideBottom", "color": "rgba(216,180,254,.65)", "fontSize": 8}}, {"xAxis": "13:00"}],
                [{"name": "NY(JST22-5)", "xAxis": "13:00", "itemStyle": {"color": "rgba(245,158,11,.04)"}, "label": {"position": "insideBottom", "color": "rgba(253,224,71,.70)", "fontSize": 8}}, {"xAxis": "20:00"}],
            ]
            if show_liq_asia:
                for lz in traj.get("liq_zones", []):
                    bg_c = "rgba(16,185,129,.08)" if lz["dir"] == "UP" else "rgba(244,63,94,.08)"
                    tx_c = "#6ee7b7" if lz["dir"] == "UP" else "#fda4af"
                    ma_data.append([{"name": lz["name"], "yAxis": lz["lo"], "itemStyle": {"color": bg_c}, "label": {"position": "insideRight", "color": tx_c, "fontSize": 8, "backgroundColor": "rgba(5,8,17,.85)", "padding": [1, 4], "borderRadius": 3}}, {"yAxis": lz["hi"]}])

            rpts = [
                {"name": "押目", "value": [traj["dip_time"], traj["dip_px"]], "itemStyle": {"color": "#10b981"}, "label": {"position": "bottom"}},
                {"name": "高値", "value": [traj["peak_time"], traj["peak_px"]], "itemStyle": {"color": "#f43f5e"}, "label": {"position": "top"}},
            ]
            if traj["has_actual"] and traj["last_act_idx"] >= 0:
                rpts.append({"name": "NOW", "value": [traj["slots"][traj["last_act_idx"]], traj["actual"][traj["last_act_idx"]]], "itemStyle": {"color": "#ffffff"}, "label": {"position": "top"}})

            series_list = [
                {"id": "outer_base", "name": "outer_base", "type": "line", "xAxisIndex": 0, "yAxisIndex": 0, "data": traj["live_p15"], "stack": "fan_out", "lineStyle": {"opacity": 0}, "smooth": 0.15, "showSymbol": False, "connectNulls": True, "silent": True, "z": 1},
                {"id": "10-90%分位帯", "name": "10-90%分位帯", "type": "line", "xAxisIndex": 0, "yAxisIndex": 0, "data": traj["live_bdiff"], "stack": "fan_out", "lineStyle": {"opacity": 0}, "areaStyle": {"color": "rgba(99,102,241,.09)"}, "smooth": 0.15, "showSymbol": False, "connectNulls": True, "silent": True, "z": 1},
                {"id": "inner_base", "name": "inner_base", "type": "line", "xAxisIndex": 0, "yAxisIndex": 0, "data": traj["live_p32"], "stack": "fan_in", "lineStyle": {"opacity": 0}, "smooth": 0.15, "showSymbol": False, "connectNulls": True, "silent": True, "z": 2},
                {"id": "コア帯", "name": "コア帯", "type": "line", "xAxisIndex": 0, "yAxisIndex": 0, "data": traj["live_bdiff_in"], "stack": "fan_in", "itemStyle": {"color": "#38bdf8"}, "lineStyle": {"opacity": 0}, "areaStyle": {"color": "rgba(56,189,248,.16)"}, "smooth": 0.15, "showSymbol": False, "connectNulls": True, "silent": True, "z": 2},
                {"id": "当日実測", "name": "当日実測", "type": "line", "xAxisIndex": 0, "yAxisIndex": 0, "data": traj["actual"], "itemStyle": {"color": "#ffffff"}, "lineStyle": {"color": "#ffffff", "width": 2.4, "shadowBlur": 8, "shadowColor": "rgba(255,255,255,.5)"}, "showSymbol": False, "connectNulls": True, "z": 14},
                {"id": "ライブ修正", "name": "ライブ修正", "type": "line", "xAxisIndex": 0, "yAxisIndex": 0, "data": traj["live_p50"], "itemStyle": {"color": "#38bdf8"}, "lineStyle": {"color": "#38bdf8", "width": 2.2, "shadowBlur": 10, "shadowColor": "rgba(56,189,248,.5)"}, "smooth": 0.15, "showSymbol": False, "connectNulls": True, "markLine": {"symbol": ["none", "none"], "data": ml_data}, "markArea": {"silent": True, "data": ma_data}, "z": 10},
                {"id": "朝ロック", "name": "朝ロック", "type": "line", "xAxisIndex": 0, "yAxisIndex": 0, "data": traj["locked_p50"], "itemStyle": {"color": "#c084fc"}, "lineStyle": {"color": "#c084fc", "width": 1.6, "type": "dashed"}, "smooth": 0.15, "showSymbol": False, "connectNulls": True, "z": 8},
                {"id": "VWAP", "name": "VWAP", "type": "line", "xAxisIndex": 0, "yAxisIndex": 0, "data": traj["vwap"], "itemStyle": {"color": "#fbbf24"}, "lineStyle": {"color": "#fbbf24", "width": 1.3, "type": "dotted"}, "showSymbol": False, "connectNulls": True, "z": 6},
                {"id": "VWAP+1σ", "name": "VWAP+1σ", "type": "line", "xAxisIndex": 0, "yAxisIndex": 0, "data": traj["vwap_p1"], "itemStyle": {"color": "#fbbf24"}, "lineStyle": {"color": "rgba(251,191,36,0.35)", "width": 1, "type": "dashed"}, "showSymbol": False, "connectNulls": True, "silent": True, "z": 5},
                {"id": "VWAP-1σ", "name": "VWAP-1σ", "type": "line", "xAxisIndex": 0, "yAxisIndex": 0, "data": traj["vwap_m1"], "itemStyle": {"color": "#fbbf24"}, "lineStyle": {"color": "rgba(251,191,36,0.35)", "width": 1, "type": "dashed"}, "showSymbol": False, "connectNulls": True, "silent": True, "z": 5},
                {"id": "上昇分岐", "name": "上昇分岐", "type": "line", "xAxisIndex": 0, "yAxisIndex": 0, "data": s3w["up_path"], "itemStyle": {"color": "#10b981"}, "lineStyle": {"color": "#10b981", "width": 1.8, "type": "dashed"}, "smooth": 0.15, "showSymbol": False, "connectNulls": True, "endLabel": {"show": True, "distance": 4, "formatter": f"▲ {s3w['p_up']}%", "color": "#6ee7b7", "fontSize": 9.5, "fontWeight": "bold", "fontFamily": "JetBrains Mono"}, "z": 11},
                {"id": "横ばい分岐", "name": "横ばい分岐", "type": "line", "xAxisIndex": 0, "yAxisIndex": 0, "data": s3w["flat_path"], "itemStyle": {"color": "#94a3b8"}, "lineStyle": {"color": "#94a3b8", "width": 1.6, "type": "dotted"}, "smooth": 0.15, "showSymbol": False, "connectNulls": True, "endLabel": {"show": True, "distance": 4, "formatter": f"▶ {s3w['p_flat']}%", "color": "#cbd5e1", "fontSize": 9.5, "fontWeight": "bold", "fontFamily": "JetBrains Mono"}, "z": 10},
                {"id": "下落分岐", "name": "下落分岐", "type": "line", "xAxisIndex": 0, "yAxisIndex": 0, "data": s3w["down_path"], "itemStyle": {"color": "#ef4444"}, "lineStyle": {"color": "#ef4444", "width": 1.8, "type": "dashed"}, "smooth": 0.15, "showSymbol": False, "connectNulls": True, "endLabel": {"show": True, "distance": 4, "formatter": f"▼ {s3w['p_down']}%", "color": "#fca5a5", "fontSize": 9.5, "fontWeight": "bold", "fontFamily": "JetBrains Mono"}, "z": 11},
                {"id": "重要点", "name": "重要点", "type": "effectScatter", "xAxisIndex": 0, "yAxisIndex": 0, "data": rpts, "symbolSize": 7, "rippleEffect": {"brushType": "stroke", "scale": 2.8}, "label": {"show": True, "formatter": "{b}", "color": "#f8fafc", "fontSize": 8.8, "fontWeight": "bold", "backgroundColor": "rgba(5,8,17,.88)", "padding": [1, 4], "borderRadius": 3}, "z": 15},
                {"id": "当日出来高", "name": "当日出来高", "type": "bar", "xAxisIndex": 1, "yAxisIndex": 1, "data": [{"value": 0, "itemStyle": {"color": "transparent"}} if v is None else {"value": v, "itemStyle": {"color": "rgba(16,185,129,.52)" if d > 0 else "rgba(239,68,68,.52)"}} for v, d in zip(traj["actual_vols"], traj["actual_dirs"])], "barMaxWidth": 4},
                {"id": "疑似CVD", "name": "疑似CVD", "type": "line", "xAxisIndex": 1, "yAxisIndex": 2, "data": traj["cvd_arr"], "itemStyle": {"color": "#22d3ee"}, "lineStyle": {"color": "#22d3ee", "width": 1.6}, "areaStyle": {"color": "rgba(34,211,238,.10)"}, "showSymbol": False, "connectNulls": True},
            ]

            _render_crypto_echarts(
                {
                    "backgroundColor": "#050811",
                    "legend": {"data": ["当日実測", "ライブ修正", "朝ロック", "コア帯", "VWAP", "疑似CVD"], "textStyle": {"color": "#cbd5e1", "fontSize": 9.5}},
                    "axisPointer": {"link": [{"xAxisIndex": "all"}]},
                    "grid": [{"top": 38, "height": "57%", "left": 8, "right": 72, "containLabel": False}, {"top": "74%", "height": "18%", "left": 8, "right": 72, "containLabel": False}],
                    "xAxis": [
                        {"type": "category", "gridIndex": 0, "boundaryGap": False, "data": traj["slots"], "axisLabel": {"show": False}},
                        {"type": "category", "gridIndex": 1, "boundaryGap": False, "data": traj["slots"], "axisLabel": {"color": "#94a3b8", "fontSize": 9, "interval": "auto", "hideOverlap": True}},
                    ],
                    "yAxis": [
                        {"type": "value", "gridIndex": 0, "position": "right", "scale": True, "splitLine": {"lineStyle": {"color": "rgba(255,255,255,.04)"}}, "axisLabel": {"color": "#94a3b8", "fontSize": 8.5}},
                        {"type": "value", "gridIndex": 1, "show": False},
                        {"type": "value", "gridIndex": 1, "position": "right", "scale": True, "splitLine": {"show": False}, "axisLabel": {"color": "#22d3ee", "fontSize": 8}},
                    ],
                    "series": series_list,
                },
                height=420 if not pc_cockpit else 480,
                chart_key=f"cdd_5m_{sym}",
                symbol=sym,
                is_1m_mode=False,
                usdjpy=usdjpy,
                pos_ctx=pos_ctx,
                alert_ctx=alert_ctx,
                enable_ws=True,
                band_bounds=traj.get("band_bounds"),
            )

            st.markdown(
                f'<div class="dd-3way-strip"><span style="color:#7dd3fc;font-weight:800;">短期90分3分岐:</span>'
                f'<span><span id="cdd-3w-up" style="color:#6ee7b7;font-weight:800;">▲上昇 {s3w["p_up"]}%</span> / '
                f'<span id="cdd-3w-fl" style="color:#cbd5e1;font-weight:800;">▶横ばい {s3w["p_flat"]}%</span> / '
                f'<span id="cdd-3w-dn" style="color:#fca5a5;font-weight:800;">▼下落 {s3w["p_down"]}%</span></span></div>',
                unsafe_allow_html=True
            )

    with tab2:
        st.markdown("##### 曜日 × 2時間枠 期待値ヒートマップ（UTC基準・過去15分足集計）")
        hm = static_pack.get("hm") or {"valid": False}
        if hm.get("valid"):
            _render_crypto_echarts(
                {
                    "backgroundColor": "#050811",
                    "tooltip": {"position": "top"},
                    "grid": {"top": 12, "bottom": 45, "left": 8, "right": 14, "containLabel": True},
                    "xAxis": {"type": "category", "data": hm["x_labels"], "axisLabel": {"color": "#94a3b8", "fontSize": 9, "rotate": 35}},
                    "yAxis": {"type": "category", "data": hm["y_labels"], "axisLabel": {"color": "#e2e8f0", "fontSize": 10, "fontWeight": "bold"}},
                    "visualMap": {"min": -hm["vmax"], "max": hm["vmax"], "orient": "horizontal", "left": "center", "bottom": 0, "inRange": {"color": ["#dc2626", "#1e293b", "#10b981"]}},
                    "series": [{"type": "heatmap", "data": hm["data"]}],
                },
                height=240, chart_key=f"cdd_hm_{sym}", symbol=sym, is_dual_grid=False, enable_ws=False
            )
        else:
            st.info("ヒートマップ集計用の過去データ蓄積中です。")

    with tab3:
        st.markdown("##### 先物需給（FR / OI建玉）・実板オーダーブック壁・28分割 Volume Profile")
        if deriv.get("valid"):
            st.markdown(
                f'<div class="dd-dark-box"><b>取引所:</b> {html.escape(deriv["source"])} ｜ '
                f'<b>現在Funding Rate:</b> <b style="color:{deriv["edge_color"]};">{deriv["funding_rate_pct"]:+.4f}%</b> (年率 {deriv["funding_rate_pct"] * 3 * 365:+.1f}%) ｜ '
                f'<b>未決済建玉(OI):</b> <b>${deriv["oi_usd"]:,.0f}</b> (4h変化: {deriv.get("oi_chg_4h_pct", 0):+.2f}%)<br>'
                f'<b>エッジ判定:</b> <span style="color:{deriv["edge_color"]};font-weight:800;">{html.escape(deriv["edge_label"])}</span></div>',
                unsafe_allow_html=True
            )
        if ob.get("valid"):
            st.markdown(
                f'<div class="dd-dark-box"><b>現物板解析 ({html.escape(ob.get("source", "Spot"))} ±1.5%圏内):</b> '
                f'買板総額=<b>${ob["bid_band_usd"]:,.0f}</b> vs 売板総額=<b>${ob["ask_band_usd"]:,.0f}</b> （不均衡: <b>{ob["imbalance_pct"]:+.1f}%</b>）<br>'
                f'<b>最強買い壁:</b> <span style="color:#38bdf8;font-weight:800;">{fmt_usdt(ob["bid_wall_px"])}</span> (${ob["bid_wall_usd"]:,.0f}) ｜ '
                f'<b>最強売り壁:</b> <span style="color:#fde047;font-weight:800;">{fmt_usdt(ob["ask_wall_px"])}</span> (${ob["ask_wall_usd"]:,.0f})</div>',
                unsafe_allow_html=True
            )
        vp28 = _compute_crypto_hires_vp28(df_1d, curr_px)
        if vp28.get("valid"):
            _render_crypto_echarts(
                {
                    "backgroundColor": "#050811",
                    "grid": {"top": 16, "bottom": 20, "left": 8, "right": 14, "containLabel": True},
                    "xAxis": {"type": "value", "splitLine": {"lineStyle": {"color": "rgba(255,255,255,.06)"}}, "axisLabel": {"color": "#94a3b8", "fontSize": 9}},
                    "yAxis": {"type": "category", "data": vp28["labels"], "axisLabel": {"color": "#cbd5e1", "fontSize": 8.5, "interval": 1}},
                    "series": [{"type": "bar", "data": vp28["bars"], "barMaxWidth": 9, "markLine": {"symbol": ["none", "none"], "data": [{"yAxis": vp28["curr_bin_idx"], "lineStyle": {"color": "#ffffff", "type": "dashed", "width": 1.5}, "label": {"formatter": "現在値"}}]}}],
                },
                height=310, chart_key=f"cdd_vp28_{sym}", symbol=sym, is_dual_grid=False, enable_ws=False
            )

    with tab4:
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
            st.markdown(f"##### 📰 {sym} 関連ニュース・カタリスト速報 ({len(news_items)}件)")
            for n in news_items[:8]:
                sc = "#10b981" if n["sent"] == "POS" else ("#ef4444" if n["sent"] == "NEG" else "#94a3b8")
                st.markdown(
                    f'<div class="dd-dark-box" style="padding:6px 9px;margin-bottom:5px;">'
                    f'<span style="color:{sc};font-weight:800;">[{n["sent"]}]</span> '
                    f'<a href="{html.escape(n["link"])}" target="_blank" style="color:#f8fafc;text-decoration:none;font-weight:700;">{html.escape(n["title"])}</a> '
                    f'<span style="color:#64748b;font-size:9.5px;">({html.escape(n["source"])} / {html.escape(n["age_label"])})</span></div>',
                    unsafe_allow_html=True
                )

    imb_dd = float(ob.get("imbalance_pct", 0.0)) if (isinstance(ob, dict) and ob.get("valid")) else 0.0
    edge_dd = float(evp.get("edge_pct", 0.0))
    raw_dd_sc = (
        50.0
        + traj["est_close_chg"] * 4.0
        + (traj["short_3way"]["p_up"] - traj["short_3way"]["p_down"]) * 0.20
        + edge_dd * 0.45
        + imb_dd * 0.12
    )
    dd_summary_obj = {
        "symbol": sym,
        "style": in_style,
        "dd_score": int(np.clip(round(raw_dd_sc), 10, 98)),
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
            s3_t = tr_t["short_3way"]
            aura_t = "#10b981" if tr_t["est_close_chg"] >= 0 else "#ef4444"
            chg_c_t = "#10b981" if chg_t >= 0 else "#ef4444"

            sh_m_t = tr_t.get("shock_mode", "NORMAL")
            sh_c_t = tr_t.get("shock_color", "#38bdf8")
            sh_bg_t = "rgba(16,185,129,0.16)" if sh_m_t == "SHOCK_SURGE" else ("rgba(239,68,68,0.18)" if sh_m_t == "SHOCK_CRASH" else "rgba(15,23,42,0.85)")
            sh_html_t = (
                f'<span>{html.escape(tr_t.get("shock_badge", ""))}</span>'
                f'<span style="color:#e2e8f0;font-size:9px;">当日誤差MAE: <b>{tr_t.get("mae_today_pct", 0.0):.2f}%</b> ｜ 帯内校正率: <b>{tr_t.get("hist_cov_pct", 82.0):.0f}%</b> (x{tr_t.get("cal_scale", 1.0):.2f})</span>'
            )

            is_1m_now = bool(st.session_state.get(f"cdd_tf_{sym}") == "1分足(直近90分ズーム)" and z1_t.get("valid"))

            if is_1m_now:
                _dispatch_live_patch(
                    f"cdd_1m_{sym}",
                    {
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
                        "end_labels": {
                            "上昇分岐": f"▲ {z1_t['p_up']}%",
                            "横ばい分岐": f"▶ {z1_t['p_flat']}%",
                            "下落分岐": f"▼ {z1_t['p_down']}%",
                        },
                        "dom_updates": {
                            "cdd-live-px": {"text": fmt_usdt(px_t)},
                            "cdd-live-jpy": {"text": fmt_jpy(px_t, usdjpy)},
                            "cdd-live-chg": {"text": f"{chg_t:+.2f}% (UTC日足比)", "color": chg_c_t},
                            "cdd-live-close": {"text": f"{fmt_usdt(tr_t['est_close_px'])} ({tr_t['est_close_chg']:+.2f}%)", "color": aura_t},
                            "cdd-hero-card": {"borderColor": aura_t},
                            "cdd-shock-banner": {"html": sh_html_t, "color": sh_c_t, "background": sh_bg_t, "border": f"1px solid {sh_c_t}"},
                        },
                    },
                )
            else:
                _dispatch_live_patch(
                    f"cdd_5m_{sym}",
                    {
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
                            "疑似CVD": tr_t["cvd_arr"],
                        },
                        "end_labels": {
                            "上昇分岐": f"▲ {s3_t['p_up']}%",
                            "横ばい分岐": f"▶ {s3_t['p_flat']}%",
                            "下落分岐": f"▼ {s3_t['p_down']}%",
                        },
                        "dom_updates": {
                            "cdd-live-px": {"text": fmt_usdt(px_t)},
                            "cdd-live-jpy": {"text": fmt_jpy(px_t, usdjpy)},
                            "cdd-live-chg": {"text": f"{chg_t:+.2f}% (UTC日足比)", "color": chg_c_t},
                            "cdd-live-close": {"text": f"{fmt_usdt(tr_t['est_close_px'])} ({tr_t['est_close_chg']:+.2f}%)", "color": aura_t},
                            "cdd-hero-card": {"borderColor": aura_t},
                            "cdd-shock-banner": {"html": sh_html_t, "color": sh_c_t, "background": sh_bg_t, "border": f"1px solid {sh_c_t}"},
                            "cdd-3w-up": {"text": f"▲上昇 {s3_t['p_up']}%"},
                            "cdd-3w-fl": {"text": f"▶横ばい {s3_t['p_flat']}%"},
                            "cdd-3w-dn": {"text": f"▼下落 {s3_t['p_down']}%"},
                        },
                    },
                )

        _cdd_live_patch()
