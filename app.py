import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import numpy as np
import hashlib, hmac, json, re, time, html, math
from concurrent.futures import ThreadPoolExecutor, as_completed

from core_crypto import (
    now_jst, now_utc, ADMIN_EMAIL, ADMIN_PASS, SECRET_KEY,
    GEMINI_MODELS, GEMINI_MODEL_DISPLAY_NAMES,
    CRYPTO_GENRES, CRYPTO_CORE_TICKERS, CRYPTO_METADATA_CACHE,
    get_style_spec, normalize_symbol, resolve_crypto_metadata,
    fmt_usdt, fmt_jpy, fmt_dual_px, fmt_qty, get_crypto_session_regime,
    fetch_usdjpy_rate, fetch_fear_and_greed,
    fetch_crypto_5m_cached, fetch_crypto_1d_cached, fetch_crypto_1wk_cached,
    fetch_exchange_spot_tickers, fetch_crypto_news_feed,
    load_symbol_intel, sync_lab_to_shared,
    db_get, db_set, record_system_error, get_system_error_logs, clear_system_error_logs,
    load_gemini_cfg, save_llm_encrypted, call_real_llm_api,
    gen_code, gen_tok, clean_k, sanitize_api_key
)
import deep_dive_crypto

st.set_page_config(
    page_title="YAMASHISHI CRYPTO LAB",
    page_icon="⚡",
    layout="centered",
    initial_sidebar_state="collapsed"
)

# =========================================================================
# 1. CSS（株式版YAMASHISHI LABと統一のスマホ最適化プロターミナルUI）
# =========================================================================
def inject_crypto_lab_css():
    css = """@import url('https://fonts.googleapis.com/css2?family=Cinzel:wght@600;800&family=Plus+Jakarta+Sans:wght@400;600;800&family=JetBrains+Mono:wght@500;700;800&display=swap');
html,body,[class*="css"]{font-family:'Plus Jakarta Sans',sans-serif;font-size:14px;background-color:#070b14;color:#e2e8f0;}
[data-stale="true"], .stApp, [data-testid="stAppViewContainer"], section.main, [data-testid="stVerticalBlock"] { opacity: 1 !important; transition: none !important; }
[data-testid="stStatusWidget"]{opacity:0!important;pointer-events:none!important;}
.block-container{padding-top:2.85rem!important;}
header[data-testid="stHeader"]{background:transparent!important;pointer-events:none!important;height:3.2rem!important;z-index:999980!important;}
header[data-testid="stHeader"] [data-testid="stToolbar"],header[data-testid="stHeader"] [data-testid="stActionButtons"]{display:none!important;}
section[data-testid="stSidebar"]{position:fixed!important;top:0!important;left:0!important;height:100vh!important;z-index:999995!important;width:330px!important;max-width:88vw!important;background:rgba(7,11,20,0.98)!important;backdrop-filter:blur(22px)!important;border-right:1px solid rgba(56,189,248,0.35)!important;transition:transform 0.24s ease!important;}
section[data-testid="stSidebar"]:not([aria-expanded="true"]){transform:translateX(-120%)!important;pointer-events:none!important;}
section[data-testid="stSidebar"][aria-expanded="true"]{transform:translateX(0)!important;pointer-events:auto!important;}
[data-testid="collapsedControl"],[data-testid="stSidebarCollapsedControl"],[data-testid="stSidebarCollapseButton"]{display:none!important;}
.fixed-top-nav-bar{position:fixed!important;top:8px!important;left:50%!important;transform:translateX(-50%)!important;z-index:999980!important;width:min(168px,calc(100vw - 8.5rem))!important;}
div[data-testid="stElementContainer"]:has(div.top-nav-marker){display:none!important;height:0!important;margin:0!important;padding:0!important;}
.fixed-top-nav-bar button{width:100%!important;height:28px!important;min-height:28px!important;padding:0 12px!important;background:rgba(11,15,25,0.92)!important;color:#7dd3fc!important;border:1.5px solid rgba(56,189,248,0.55)!important;border-radius:8px!important;font-family:'JetBrains Mono',monospace!important;font-size:11px!important;font-weight:800!important;}
div[data-testid="stElementContainer"]:has(div.top-breaking-news-marker){display:none!important;height:0!important;}
div[data-testid="stElementContainer"]:has(div.top-breaking-news-marker) + div[data-testid="stElementContainer"] button{
    width:100%!important;background:linear-gradient(90deg,rgba(127,29,29,0.95) 0%,rgba(185,28,28,0.95) 55%,rgba(127,29,29,0.95) 100%)!important;
    color:#ffffff!important;font-weight:800!important;font-size:11px!important;border:1px solid rgba(252,165,165,0.75)!important;border-left:4px solid #fde047!important;border-radius:7px!important;height:30px!important;justify-content:flex-start!important;overflow:hidden!important;white-space:nowrap!important;text-overflow:ellipsis!important;
}
div[data-testid="stElementContainer"]:has(div.card-action-dock-marker){display:none!important;height:0!important;}
div[data-testid="stElementContainer"]:has(div.card-action-dock-marker) + div[data-testid="stHorizontalBlock"]{
    display:grid!important;grid-template-columns:repeat(4,1fr)!important;gap:4px!important;margin-top:2px!important;margin-bottom:8px!important;background:rgba(7,11,20,0.85)!important;border:1px solid rgba(56,189,248,0.22)!important;border-radius:8px!important;padding:4px!important;
}
div[data-testid="stElementContainer"]:has(div.card-action-dock-marker) + div[data-testid="stHorizontalBlock"] button{
    height:26px!important;min-height:26px!important;padding:0 4px!important;font-size:10.2px!important;font-weight:800!important;border-radius:6px!important;background:linear-gradient(180deg,rgba(15,23,42,0.95) 0%,rgba(2,6,23,0.98) 100%)!important;color:#e2e8f0!important;border:1px solid rgba(56,189,248,0.32)!important;
}
div[data-testid="stElementContainer"]:has(div.card-action-dock-marker) + div[data-testid="stHorizontalBlock"] button[kind="primary"]{
    background:linear-gradient(135deg,rgba(14,116,144,0.48) 0%,rgba(30,58,138,0.58) 100%)!important;border:1px solid rgba(56,189,248,0.75)!important;color:#7dd3fc!important;
}
div[data-testid="stPills"] > div, div[data-testid="stRadio"] [role="radiogroup"]{display:flex!important;flex-wrap:nowrap!important;overflow-x:auto!important;scrollbar-width:none!important;gap:5px!important;}
div[data-testid="stPills"] > div::-webkit-scrollbar, div[data-testid="stRadio"] [role="radiogroup"]::-webkit-scrollbar{display:none!important;}
div[data-testid="stPills"] button, div[data-testid="stRadio"] label{flex-shrink:0!important;white-space:nowrap!important;font-size:11px!important;padding:4px 9px!important;min-height:28px!important;}
.brand-luxury{font-family:'Cinzel',serif!important;font-size:clamp(16px,4.2vw,22px)!important;font-weight:800!important;letter-spacing:2px!important;background:linear-gradient(90deg,#f8fafc 0%,#38bdf8 50%,#a855f7 100%);-webkit-background-clip:text;-webkit-text-fill-color:transparent;}
.glass-header{background:radial-gradient(circle at top right,rgba(168,85,247,0.14),transparent 60%),linear-gradient(145deg,#0f172a 0%,#070b14 100%);border:1px solid rgba(148,163,184,0.2);border-radius:12px;padding:10px 13px;margin-bottom:6px;}
.lab-thin-ribbon{display:flex!important;flex-wrap:nowrap!important;align-items:center!important;overflow-x:auto!important;scrollbar-width:none!important;gap:6px!important;padding:3px 2px!important;margin-bottom:6px!important;white-space:nowrap!important;}
.lab-thin-ribbon::-webkit-scrollbar{display:none!important;}
.lab-ribbon-chip{display:inline-flex;align-items:center;gap:4px;background:rgba(15,23,42,0.88);border:1px solid rgba(148,163,184,0.2);border-radius:6px;padding:3px 8px;font-family:'JetBrains Mono',monospace;font-size:10.5px;flex-shrink:0;}
.rank-card{background:linear-gradient(180deg,#0f172a 0%,#070b14 100%)!important;color:#f8fafc!important;border-radius:12px;padding:10px 12px;margin-top:6px;margin-bottom:3px;border:1px solid rgba(148,163,184,0.22);border-left:4px solid #10b981;font-variant-numeric:tabular-nums;}
.rank-card.card-dd-fused{border-left-color:#f97316;}
.card-top-meta{display:flex;align-items:center;justify-content:space-between;gap:4px;flex-wrap:wrap;margin-bottom:4px;}
.card-hero-row{display:flex;justify-content:space-between;align-items:flex-start;gap:8px;}
.card-kpi-right{text-align:right;flex-shrink:0;font-family:'JetBrains Mono',monospace;background:rgba(2,6,23,0.72);border:1px solid rgba(148,163,184,0.2);border-radius:8px;padding:4px 7px;}
.expect-badge{font-family:'JetBrains Mono',monospace;font-size:17px;font-weight:900;color:#fde047!important;line-height:1.1;}
.card-expect-bar-bg{width:100%;height:4px;background:rgba(15,23,42,0.95);border-radius:3px;overflow:hidden;margin-top:5px;}
.card-expect-bar-fill{height:100%;border-radius:3px;}
.card-mtf-strip{display:flex;align-items:center;justify-content:space-between;gap:4px;background:rgba(15,23,42,0.76);border:1px solid rgba(56,189,248,0.18);border-radius:6px;padding:3px 7px;margin-top:5px;font-family:'JetBrains Mono',monospace;font-size:9.8px;color:#cbd5e1;overflow-x:auto;scrollbar-width:none;white-space:nowrap;}
.card-action-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:4px;background:rgba(2,6,23,0.85);border:1px solid rgba(148,163,184,0.18);border-radius:8px;padding:5px;margin-top:5px;text-align:center;font-family:'JetBrains Mono',monospace;}
@media (max-width:640px){.card-action-grid{grid-template-columns:repeat(2,1fr);}}
.card-action-cell{padding:2px 4px;background:rgba(15,23,42,0.52);border-radius:5px;}
.card-action-lbl{font-size:9px;color:#94a3b8;font-weight:700;}
.card-action-val{font-size:11px;font-weight:800;margin-top:1px;}
.card-perf-strip{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:4px;background:rgba(15,23,42,0.82);border:1px solid rgba(56,189,248,0.22);border-radius:6px;padding:4px 8px;margin-top:5px;font-family:'JetBrains Mono',monospace;font-size:10.2px;color:#cbd5e1;}
.pill-badge{font-size:9.5px;padding:1.5px 5px;border-radius:5px;border:1px solid rgba(148,163,184,0.28);margin-right:3px;display:inline-block;white-space:nowrap!important;font-family:'JetBrains Mono',monospace;}
.quant-detail-drawer{margin-top:5px;background:rgba(2,6,23,0.72);border:1px solid rgba(148,163,184,0.18);border-radius:7px;padding:5px 9px;font-size:11px;cursor:pointer;}
.quant-detail-drawer summary{font-weight:800;color:#7dd3fc;}
.order-ticket-box{background:linear-gradient(135deg,#0f172a 0%,#082f49 100%);border:1.5px solid #38bdf8;border-radius:10px;padding:10px 12px;margin-bottom:10px;}
.order-ticket-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:6px;margin-top:6px;}
.order-ticket-cell{background:rgba(2,6,23,0.82);border:1px solid rgba(148,163,184,0.22);border-radius:6px;padding:6px 8px;font-family:'JetBrains Mono',monospace;}
.ai-council-box{background:#080c16;border:1px solid rgba(56,189,248,0.35);border-radius:10px;padding:12px;margin-top:10px;}
.council-scroll-window{max-height:380px;overflow-y:auto;padding-right:6px;display:flex;flex-direction:column;gap:6px;}
.chat-bubble-ai,.chat-bubble-agree,.chat-bubble-doubt{padding:9px 12px;border-radius:8px;font-size:12px;line-height:1.5;}
.chat-bubble-ai{background:rgba(15,23,42,0.9);border-left:3px solid #38bdf8;}
.chat-bubble-agree{background:rgba(6,78,59,0.68);border-left:3px solid #10b981;}
.chat-bubble-doubt{background:rgba(120,53,15,0.68);border-left:3px solid #f59e0b;}
.beginner-action-box{background:rgba(16,185,129,0.12);border:1px solid rgba(16,185,129,0.4);border-radius:10px;padding:12px 14px;font-size:12px;line-height:1.7;color:#d1fae5;}
.disclaimer-banner{background:rgba(15,23,42,0.65);border:1px solid rgba(148,163,184,0.15);border-radius:8px;padding:10px 14px;margin-top:25px;font-size:11px;line-height:1.6;color:#94a3b8;}
"""
    st.markdown(f'<div id="page_top_anchor"></div><style>{css}</style>', unsafe_allow_html=True)

inject_crypto_lab_css()

# =========================================================================
# 2. 認証 ＆ 会員ストレージ
# =========================================================================
def load_mem() -> dict:
    db = db_get("crypto_mem", {})
    if not isinstance(db, dict):
        db = {}
    adm = ADMIN_EMAIL.strip().lower()
    if adm and adm not in db:
        ns = now_jst().strftime("%Y-%m-%d %H:%M")
        db[adm] = {"name": "管理者", "email": adm, "status": "approved", "passcode": gen_code(adm), "applied_at": ns}
        db_set("crypto_mem", db)
    return db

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

    st.markdown(
        '<div class="glass-header" style="text-align:center;padding:18px 12px;">'
        '<div class="brand-luxury">YAMASHISHI CRYPTO LAB</div>'
        '<div style="font-size:11px;color:#94a3b8;margin-top:4px;">SPOT LONG 3-TIER MTF × REALTIME EXCHANGE WS TERMINAL</div>'
        '</div>',
        unsafe_allow_html=True
    )
    tab_login, tab_apply = st.tabs(["🔑 コードログイン", "📩 新規会員登録申請"])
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
                    st.session_state["authenticated_user"] = cm
                    st.query_params["u"], st.query_params["t"] = cm, kt
                    st.rerun()
                else:
                    st.warning("⚠️ 未承認またはアクセスコードが異なります。")
    with tab_apply:
        with st.form("crypto_apply"):
            an = st.text_input("👤 お名前")
            am = st.text_input("📧 メールアドレス")
            if st.form_submit_button("📨 会員登録を申請する", use_container_width=True):
                if "@" not in am:
                    st.warning("⚠️ 正しいメールアドレスを入力してください。")
                else:
                    cm = am.strip().lower()
                    db[cm] = {
                        "name": an.strip() or "会員",
                        "email": cm,
                        "status": "pending",
                        "passcode": gen_code(cm),
                        "applied_at": now_jst().strftime("%Y-%m-%d %H:%M")
                    }
                    db_set("crypto_mem", db)
                    st.success("✅ 申請を受け付けました。管理者の承認をお待ちください。")
    st.stop()

check_auth()
cu_active = st.session_state.get("authenticated_user", "")

def _user_key(prefix: str, em: str) -> str:
    return f"{prefix}_{hashlib.md5(em.strip().lower().encode()).hexdigest()[:16]}"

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
# 3. 暗号資産 3階層MTF解析 ＆ リークフリー検証エンジン（現物LONG専念）
# =========================================================================
DEFAULT_AGENTS = {
    "IGNIS": {"name": "IGNIS", "icon": "🔥", "role_title": "短期モメンタム・セッション初動執行"},
    "TECHNOS": {"name": "TECHNOS", "icon": "📐", "role_title": "3階層MTF・価格帯出来高(LVN/HVN)解析"},
    "SENTINEL": {"name": "SENTINEL", "icon": "👁️", "role_title": "しこり壁・VWAP+2σ過熱・BTC連れ安監査"},
    "AEGIS": {"name": "AEGIS", "icon": "🛡️", "role_title": "リークフリー検証・SQN・円予算数量管理"},
    "NEXUS": {"name": "NEXUS", "icon": "👑", "role_title": "最終現物買い(LONG)執行裁定統括"},
}

def _run_crypto_walk_forward(df_5m: pd.DataFrame, df_1d: pd.DataFrame, sym: str, style: str, usdjpy: float, qty: float) -> dict:
    """直近14日間のリークフリー検証（5分足ベース・現物LONG・往復手数料0.15%反映）"""
    empty_res = {"win_count": 0, "lose_count": 0, "total_days": 0, "notrade_count": 0, "actual_win_rate": 0.0, "profit_factor": 0.0, "sqn": 0.0, "total_profit_jpy": 0.0, "history_rows": []}
    if df_5m is None or df_5m.empty or len(df_5m) < 120:
        return empty_res

    spec = get_style_spec(style)
    tmp = df_5m.copy()
    tmp["_d"] = tmp.index.strftime("%Y-%m-%d")
    today_u = now_utc().strftime("%Y-%m-%d")
    udates = [d for d in sorted(tmp["_d"].unique().tolist()) if d < today_u][-14:]
    if len(udates) < 3:
        return empty_res

    COST_RATE = 0.0015
    rows_out = []
    for d_str in reversed(udates):
        sub = tmp[tmp["_d"] == d_str]
        if len(sub) < 20:
            continue
        op = sub["Open"].values.astype(float)
        hi = sub["High"].values.astype(float)
        lo = sub["Low"].values.astype(float)
        cl = sub["Close"].values.astype(float)
        vo = np.maximum(sub["Volume"].values.astype(float), 1.0)
        hms = sub.index.strftime("%H:%M").tolist()

        # 最初の1時間（12本）のレンジとVWAPで順張り押し目シグナルを判定
        or_hi = float(np.max(hi[:12]))
        or_lo = float(np.min(lo[:12]))
        typ = (hi + lo + cl) / 3.0
        vwap_arr = np.cumsum(typ * vo) / np.cumsum(vo)

        entered = False
        entry_px = 0.0
        entry_hm = "-"
        tp_px = 0.0
        sl_px = 0.0
        half_done = False
        half_px = 0.0
        net_ret = 0.0
        exit_px = 0.0
        outcome = "⚪ 条件未達・見送り (NO TRADE)"
        rcat = "NOTRADE"

        for i in range(12, len(cl) - 1):
            if not entered:
                if cl[i] >= or_hi and cl[i] > vwap_arr[i] and cl[i] > op[i]:
                    entered = True
                    entry_px = float(op[i + 1]) * 1.0005
                    entry_hm = hms[i + 1]
                    sl_dist = float(np.clip(entry_px * spec["sl_min_pct"] * 1.4, entry_px * spec["sl_min_pct"], entry_px * spec["sl_max_pct"]))
                    tp_dist = sl_dist * float(spec["rr_mult"])
                    sl_px = entry_px - sl_dist
                    tp_px = entry_px + tp_dist
                    half_trig = entry_px + sl_dist
                continue

            if lo[i] <= sl_px:
                sl_fill = sl_px * 0.9995
                exit_px = (0.5 * half_px + 0.5 * sl_fill) if half_done else sl_fill
                net_ret = ((exit_px - entry_px) / entry_px) - COST_RATE
                rcat = "WIN" if net_ret > 0.002 else ("SCRATCH" if net_ret > -0.002 else "LOSE")
                outcome = f"{'⭕ 50%利確後建値撤退' if rcat != 'LOSE' else '🛡️ 逆指値損切'} ({net_ret*100:+.2f}%)"
                break
            if hi[i] >= tp_px:
                exit_px = (0.5 * half_px + 0.5 * tp_px) if half_done else tp_px
                net_ret = ((exit_px - entry_px) / entry_px) - COST_RATE
                rcat = "WIN"
                outcome = f"⭕ 目標TP到達完遂 ({net_ret*100:+.2f}%)"
                break
            if not half_done and hi[i] >= half_trig:
                half_done = True
                half_px = half_trig
                sl_px = max(sl_px, entry_px * (1.0 + COST_RATE + 0.0005))

        if entered and rcat == "NOTRADE":
            close_fill = float(cl[-1]) * 0.9995
            exit_px = (0.5 * half_px + 0.5 * close_fill) if half_done else close_fill
            net_ret = ((exit_px - entry_px) / entry_px) - COST_RATE
            rcat = "WIN" if net_ret > 0.002 else ("LOSE" if net_ret < -0.002 else "SCRATCH")
            outcome = f"{'⭕ UTC引け利確' if rcat == 'WIN' else ('🛡️ UTC引け損切' if rcat == 'LOSE' else '⚖️ 建値撤退')} ({net_ret*100:+.2f}%)"

        prof_jpy = 0.0 if rcat == "NOTRADE" else round(entry_px * qty * usdjpy * net_ret, 0)
        rows_out.append({
            "date": d_str,
            "entry_hm": entry_hm,
            "entry_str": fmt_usdt(entry_px) if rcat != "NOTRADE" else "待機",
            "exit_str": fmt_usdt(exit_px) if rcat != "NOTRADE" else "未約定",
            "outcome": outcome,
            "result_category": rcat,
            "return_pct": round(net_ret * 100.0, 2),
            "profit_jpy": prof_jpy,
        })

    traded = [r for r in rows_out if r["result_category"] != "NOTRADE"]
    wins = sum(1 for r in traded if r["result_category"] == "WIN")
    loses = sum(1 for r in traded if r["result_category"] == "LOSE")
    decisive = wins + loses
    wr = round((wins / decisive) * 100.0, 1) if decisive > 0 else 0.0
    gp = sum(r["profit_jpy"] for r in traded if r["profit_jpy"] > 0)
    gl = abs(sum(r["profit_jpy"] for r in traded if r["profit_jpy"] < 0))
    pf = round(gp / gl, 2) if gl > 0 else (99.0 if gp > 0 else 0.0)
    rets = [r["return_pct"] for r in traded]
    sqn = round(float(np.sqrt(len(rets)) * (np.mean(rets) / max(np.std(rets), 1e-4))), 2) if len(rets) >= 3 else 0.0

    return {
        "win_count": wins,
        "lose_count": loses,
        "total_days": len(traded),
        "notrade_count": len(rows_out) - len(traded),
        "actual_win_rate": wr,
        "profit_factor": pf,
        "sqn": sqn,
        "total_profit_jpy": round(sum(r["profit_jpy"] for r in traded), 0),
        "history_rows": rows_out,
    }

def analyze_crypto_symbol(sym: str, style: str, usdjpy: float, btc_5m: pd.DataFrame, total_cap_jpy: float, risk_pct: float, active_boosts: set, news_items: list) -> dict:
    s = normalize_symbol(sym)
    meta = resolve_crypto_metadata(s)
    spec = get_style_spec(style)

    df_5m = fetch_crypto_5m_cached(s, 350)
    df_1d = fetch_crypto_1d_cached(s, 260)
    df_1wk = fetch_crypto_1wk_cached(s, 150)

    if df_5m is None or df_5m.empty or len(df_5m) < 25:
        return None

    c = df_5m["Close"].values.astype(float)
    o = df_5m["Open"].values.astype(float)
    h = df_5m["High"].values.astype(float)
    l = df_5m["Low"].values.astype(float)
    v = np.maximum(df_5m["Volume"].values.astype(float), 1.0)
    cv = float(c[-1])

    # UTC当日VWAP & RVOL
    today_u = now_utc().strftime("%Y-%m-%d")
    d_idx = df_5m.index.strftime("%Y-%m-%d")
    td_mask = (d_idx == today_u)
    if np.any(td_mask):
        tc, th, tl, tv = c[td_mask], h[td_mask], l[td_mask], v[td_mask]
        prev_day_close = float(c[~td_mask][-1]) if np.any(~td_mask) else float(o[td_mask][0])
        vwap_today = float(np.sum(((th + tl + tc) / 3.0) * tv) / max(np.sum(tv), 1.0))
    else:
        prev_day_close = float(c[-24]) if len(c) >= 24 else float(o[0])
        vwap_today = float(np.sum(((h[-24:] + l[-24:] + c[-24:]) / 3.0) * v[-24:]) / max(np.sum(v[-24:]), 1.0))

    day_ret = round((cv - prev_day_close) / max(prev_day_close, 1e-8) * 100.0, 2)
    rvol = round(float(np.mean(v[-6:])) / max(float(np.mean(v[-48:-6])) if len(v) >= 48 else float(np.mean(v)), 1.0), 2)

    # 30分イントラデイRS（対BTC超過リターン）
    stk_30m = (c[-1] - c[-7]) / max(c[-7], 1e-8) * 100.0 if len(c) >= 7 else 0.0
    btc_30m = 0.0
    if s != "BTC" and btc_5m is not None and len(btc_5m) >= 7:
        bc = btc_5m["Close"].values.astype(float)
        btc_30m = (bc[-1] - bc[-7]) / max(bc[-7], 1e-8) * 100.0
    rs_30m = round(stk_30m - btc_30m, 2)

    # RSI(14) & CLV資金フローZスコア
    diffs = np.diff(c[-30:])
    g, ls = np.maximum(diffs, 0.0), np.maximum(-diffs, 0.0)
    rsi = round(float(np.clip(100.0 - (100.0 / (1.0 + float(np.mean(g[-14:])) / max(float(np.mean(ls[-14:])), 1e-8))), 5.0, 95.0)), 1)
    clv = (2.0 * c[-20:] - h[-20:] - l[-20:]) / np.maximum(h[-20:] - l[-20:], 1e-8)
    sf = clv * v[-20:]
    ofi_z = round(float(np.clip((float(np.mean(sf[-6:])) - float(np.mean(sf))) / max(float(np.std(sf)), 1.0), -3.0, 3.0)), 2)

    # 効率性ER & 上ヒゲ拒絶圧力
    er_n = min(20, len(c) - 1)
    eff_pct = int(np.clip(round(abs(c[-1] - c[-1 - er_n]) / max(float(np.sum(np.abs(np.diff(c[-1 - er_n:])))), 1e-8) * 100.0), 1, 99))
    u_wick = round(float(np.clip(np.mean((h[-12:] - np.maximum(o[-12:], c[-12:])) / np.maximum(h[-12:] - l[-12:], 1e-8)) * 100.0, 0.0, 100.0)), 1)

    # 第2層：日足トレンド & ATR14 & 上値出来高構造(LVN/HVN)
    daily_score, ma25_val, ma75_val, daily_atr = 50, cv, cv, cv * 0.03
    ma_align_lbl = "MA均衡"
    vp_struct_lbl = "⚖️ 標準出来高分布"
    hvn_wall_px = 0.0
    if df_1d is not None and len(df_1d) >= 25:
        dc = df_1d["Close"].values.astype(float)
        dh = df_1d["High"].values.astype(float)
        dl = df_1d["Low"].values.astype(float)
        dv = np.maximum(df_1d["Volume"].values.astype(float), 1.0)
        ma5_v = float(np.mean(dc[-5:]))
        ma25_val = float(np.mean(dc[-25:]))
        ma75_val = float(np.mean(dc[-min(75, len(dc)):]))
        bull_po = bool(cv > ma5_v > ma25_val > ma75_val)
        ma_align_lbl = "🔥 強気PO(C>5>25>75)" if bull_po else ("📈 MA25上トレンド" if cv >= ma25_val else "📉 MA25割れ調整")
        daily_score = int(np.clip(50 + (18 if bull_po else (8 if cv >= ma25_val else -10)) + (6 if cv >= ma75_val else -5), 10, 99))
        prev_dc = np.roll(dc, 1); prev_dc[0] = dc[0]
        tr = np.maximum(dh - dl, np.maximum(np.abs(dh - prev_dc), np.abs(dl - prev_dc)))
        daily_atr = max(float(np.mean(tr[-14:])), cv * 0.018)

        # Volume Profile (LVN / HVN)
        hi_1y, lo_1y = float(np.max(dh[-180:])), float(np.min(dl[-180:]))
        bins = np.linspace(lo_1y, hi_1y + 1e-8, 21)
        vp_hist = np.bincount(np.clip(np.digitize((dh[-180:] + dl[-180:] + dc[-180:]) / 3.0, bins) - 1, 0, 19), weights=dv[-180:], minlength=20)
        vp_mean = max(float(np.mean(vp_hist)), 1.0)
        above_bins = [bi for bi in range(20) if bins[bi + 1] >= cv * 1.015 and bins[bi] <= cv * 1.12]
        if not above_bins and cv >= hi_1y * 0.98:
            vp_struct_lbl = "🚀 上値真空地帯(LVN・青天井)"
        elif above_bins:
            hvn_cands = [bi for bi in above_bins if vp_hist[bi] >= vp_mean * 1.8]
            if hvn_cands:
                hvn_wall_px = float(bins[min(hvn_cands)])
                vp_struct_lbl = f"🧱 直上しこり壁(HVN: {fmt_usdt(hvn_wall_px)})"
            elif float(np.mean([vp_hist[bi] for bi in above_bins])) <= vp_mean * 0.45:
                vp_struct_lbl = "🚀 上値真空地帯(LVN・青天井)"

    # 第1層：週足大局（POC & 成長率）
    weekly_score, poc_1wk, cagr_wk = 50, cv, 0.0
    if df_1wk is not None and len(df_1wk) >= 12:
        wc = df_1wk["Close"].values.astype(float)
        wh = df_1wk["High"].values.astype(float)
        wl = df_1wk["Low"].values.astype(float)
        wv = np.maximum(df_1wk["Volume"].values.astype(float), 1.0)
        yrs = max(len(wc) / 52.0, 0.25)
        cagr_wk = round(float(np.clip(((wc[-1] / max(wc[0], 1e-8)) ** (1.0 / yrs) - 1.0) * 100.0, -70.0, 250.0)), 1)
        wbins = np.linspace(float(np.min(wl)), float(np.max(wh)) + 1e-8, 16)
        wprof = np.bincount(np.clip(np.digitize((wh + wl + wc) / 3.0, wbins) - 1, 0, 14), weights=wv, minlength=15)
        pbin = int(np.argmax(wprof))
        poc_1wk = float((wbins[pbin] + wbins[pbin + 1]) * 0.5)
        weekly_score = int(np.clip(50 + (12 if cv >= poc_1wk else -6) + np.clip(cagr_wk * 0.4, -15, 22), 10, 99))

    # 3大コア・エンジンスコア統合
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

    # 関連ニュース反応
    rel_news = [n for n in news_items if s in n.get("title", "").upper() or meta["name"].split(" ")[0].upper() in n.get("title", "").upper()]
    news_adj = 0.0
    if rel_news:
        news_adj = 4.5 if rel_news[0]["sent"] == "POS" else (-6.5 if rel_news[0]["sent"] == "NEG" else 1.5)

    # TP / SL / ロット（現物LONG専用・円予算ベース）
    sl_dist = float(np.clip(daily_atr * float(spec["atr_sl_mult"]), cv * spec["sl_min_pct"], cv * spec["sl_max_pct"]))
    tp_dist = float(np.clip(sl_dist * float(spec.get("rr_mult", 2.0)), cv * spec["tp_min_pct"], cv * spec["tp_max_pct"]))
    sl_px = max(cv - sl_dist, cv * 0.3)
    tp_px = cv + tp_dist
    if hvn_wall_px > cv and tp_px > hvn_wall_px:
        tp_px = max(hvn_wall_px * 0.995, cv + sl_dist * 1.35)

    risk_jpy = float(total_cap_jpy) * (float(risk_pct) / 100.0)
    risk_per_unit_jpy = max((cv - sl_px) * usdjpy, cv * usdjpy * 0.005)
    raw_qty = (risk_jpy / risk_per_unit_jpy) * float(spec["lot_mul"])
    max_qty = float(total_cap_jpy) / max(cv * usdjpy, 1e-4)
    opt_qty = max(0.0001, min(raw_qty, max_qty))

    # 5条件実戦適格ゲート（現物LONG専用）
    c1_mtf = bool(cv >= vwap_today * 0.996 and cv >= ma25_val * 0.985)
    c2_er = bool(eff_pct >= 26)
    c3_flow = bool(ofi_z >= -0.15)
    c4_rvol = bool(rvol >= 0.85)
    c5_wick = bool(u_wick < 48.0)
    exec_score = int(c1_mtf) + int(c2_er) + int(c3_flow) + int(c4_rvol) + int(c5_wick)

    # リークフリー検証
    wf = _run_crypto_walk_forward(df_5m, df_1d, s, style, usdjpy, opt_qty)
    ft_bonus = 0.0
    if wf["total_days"] >= 3:
        if wf["actual_win_rate"] < 42.0 or wf["profit_factor"] < 0.90:
            ft_bonus = -8.0
            exec_score = min(exec_score, 3)
        elif wf["actual_win_rate"] >= 58.0 and wf["profit_factor"] >= 1.4:
            ft_bonus = 5.0

    expect_pct = round(float(np.clip(tech_win * 0.86 + ofi_z * 3.5 + rs_30m * 1.2 + news_adj + ft_bonus + 5.0, 8.0, 98.5)), 1)
    exec_grade = (
        "🟢 Grade-A: 即時現物買い適格（全5条件クリア）" if exec_score >= 5
        else ("🔵 Grade-B: 標準執行（VWAP押し目引きつけ）" if exec_score == 4
              else "🟡 Grade-C: 様子見・押し目待機（無理な飛びつき厳禁）")
    )

    # DEEP DIVE 連携結果があれば統合期待度を算出
    sh_intel = load_symbol_intel(s)
    dd_res = sh_intel.get("dd_result") if isinstance(sh_intel.get("dd_result"), dict) else None
    has_dd = bool(dd_res)
    fusion_expect = round(float(np.clip(expect_pct * 0.5 + float(dd_res.get("dd_score", expect_pct)) * 0.5, 8.0, 98.5)), 1) if has_dd else expect_pct

    return {
        "symbol": s,
        "name": meta["name"],
        "genre": meta["genre"],
        "theme": meta["theme"],
        "raw_close": cv,
        "raw_vwap": vwap_today,
        "raw_tp": tp_px,
        "raw_sl": sl_px,
        "price_usdt": fmt_usdt(cv),
        "price_jpy": fmt_jpy(cv, usdjpy),
        "vwap_usdt": fmt_usdt(vwap_today),
        "tp_usdt": fmt_usdt(tp_px),
        "tp_jpy": fmt_jpy(tp_px, usdjpy),
        "tp_pct": round((tp_px - cv) / cv * 100.0, 2),
        "sl_usdt": fmt_usdt(sl_px),
        "sl_jpy": fmt_jpy(sl_px, usdjpy),
        "sl_pct": round((sl_px - cv) / cv * 100.0, 2),
        "diff": day_ret,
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
        "exec_score": exec_score,
        "exec_grade": exec_grade,
        "qty": opt_qty,
        "pos_jpy": round(opt_qty * cv * usdjpy, 0),
        "style_name": spec["pfx"],
        "dur": spec["dur"],
        "forward_test": wf,
        "rel_news": rel_news,
    }

@st.cache_data(ttl=60)
def scan_crypto_universe(style: str, usdjpy: float, total_cap_jpy: float, risk_pct: float, boosts_tuple: tuple) -> list:
    active_boosts = set(boosts_tuple)
    # 取引所全USDT現物ランキングから急動意銘柄を最大8銘柄追加発掘
    universe = list(CRYPTO_CORE_TICKERS)
    seen = {x[0] for x in universe}
    for tk in fetch_exchange_spot_tickers()[:18]:
        s = tk["symbol"]
        if s not in seen and tk["chg_24h"] >= 3.5:
            seen.add(s)
            meta = resolve_crypto_metadata(s)
            universe.append((s, meta["name"], meta["genre"], f"取引所急騰スキャン (+{tk['chg_24h']:.1f}%)"))
            if len(universe) >= 38:
                break

    btc_5m = fetch_crypto_5m_cached("BTC", 350)
    news_items = fetch_crypto_news_feed("")
    results = []

    with ThreadPoolExecutor(max_workers=8) as ex:
        futs = {
            ex.submit(analyze_crypto_symbol, sym, style, usdjpy, btc_5m, total_cap_jpy, risk_pct, active_boosts, news_items): sym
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
    return results

# =========================================================================
# 4. 5名クオンツ監査官AI合議 ＆ カード描画
# =========================================================================
def generate_crypto_council(r: dict, uq: str = "") -> tuple:
    sym = r["symbol"]
    nm = r["name"]
    st_name = r["style_name"]
    has_key = bool(load_gemini_cfg().get("api_key"))

    if has_key:
        sys_p = (
            "あなたは暗号資産（現物LONG専念）のクオンツ監査委員会5名（IGNIS / TECHNOS / SENTINEL / AEGIS / NEXUS）です。"
            "以下の実測指標に基づき、論理的かつ簡潔なJSON配列のみ出力してください。"
            '[{"speaker":"アイコン 名前","role_label":"専門スタンス","tone":"agree|doubt|normal","text":"内容"}]'
        )
        user_p = (
            f"銘柄: {sym}/USDT ({nm}) / スタイル: {st_name} / グレード: {r['exec_grade']}\n"
            f"現在値: {r['price_usdt']} ({r['price_jpy']}) / 前日比: {r['diff']:+.2f}% / 対BTC 30分RS: {r['rs_30m']:+.2f}%\n"
            f"VWAP: {r['vwap_usdt']} / TP目標: {r['tp_usdt']} ({r['tp_pct']:+.2f}%) / SL逆指値: {r['sl_usdt']} ({r['sl_pct']:+.2f}%)\n"
            f"日足: {r['ma_align']} / 出来高構造: {r['vp_struct']} / RVOL: {r['rvol']}x / CLVフローZ: {r['ofi_z']}\n"
            f"14日検証: 勝率{r['forward_test']['actual_win_rate']}% / PF={r['forward_test']['profit_factor']} / SQN={r['forward_test']['sqn']}\n"
            f"質問: {uq if uq else '現物買いの優位性とリスク監査合議'}"
        )
        raw_txt, used_m = call_real_llm_api(sys_p, user_p, expect_json=True)
        if raw_txt:
            try:
                cleaned = re.sub(r"```json|```", "", raw_txt).strip()
                m = re.search(r"\[.*\]", cleaned, re.DOTALL)
                parsed = json.loads(m.group(0) if m else cleaned)
                if isinstance(parsed, list) and parsed:
                    return parsed, f"🔵 Gemini AI生成クオンツ監査合議 ({used_m})"
            except Exception:
                pass

    # API未接続時フォールバック（統計ルールベース推論）
    wf = r["forward_test"]
    turns = [
        {
            "speaker": "🔥 IGNIS",
            "role_label": "短期モメンタム執行 [統計推論]",
            "tone": "agree" if r["diff"] >= 0 else "doubt",
            "text": f"{sym}/USDTは現在 {r['price_usdt']}（{r['price_jpy']} / 24h {r['diff']:+.2f}%）、対BTC超過リターン(30m RS)は {r['rs_30m']:+.2f}% です。当日VWAP（{r['vwap_usdt']}）付近への押し目反発と陽線確定後の次バー始値で現物買いを執行します。"
        },
        {
            "speaker": "📐 TECHNOS",
            "role_label": "3階層MTF・出来高構造解析 [統計推論]",
            "tone": "normal",
            "text": f"週足POC={r['poc_1wk_str']}（年率{r['cagr_wk']:+.1f}%）×日足「{r['ma_align']}」×上値構造「{r['vp_struct']}」を統合評価。目標TPは {r['tp_usdt']}（{r['tp_jpy']}）に設定しています。"
        },
        {
            "speaker": "👁️ SENTINEL",
            "role_label": "過熱・しこり壁リスク監査 [統計推論]",
            "tone": "doubt",
            "text": f"上ヒゲ拒絶圧力は {r['upper_wick']}%、RSIは {r['rsi']}% です。急騰直後の高値掴みを避け、逆指値 {r['sl_usdt']}（{r['sl_jpy']}）割れでは機械的に撤退します。"
        },
        {
            "speaker": "🛡️ AEGIS",
            "role_label": "検証・円予算数量管理 [統計推論]",
            "tone": "agree",
            "text": f"直近14日リークフリー検証（勝率 {wf['actual_win_rate']}% / PF={wf['profit_factor']} / SQN={wf['sqn']}）と許容リスクから推奨購入数量 {fmt_qty(r['qty'])} {sym}（約¥{r['pos_jpy']:,.0f}）を算出。+1.0R到達時に50%分割利確＋建値ロックを実行します。"
        },
        {
            "speaker": "👑 NEXUS",
            "role_label": "最終執行裁定統括 [統計推論]",
            "tone": "normal",
            "text": f"【{r['exec_grade']}】期待度 {r['fusion_expect_pct']}%。{r['dur']} のルールに従い現物LONGで執行します。"
        }
    ]
    return turns, "⚙️ 統計ルールベース自動推論（API未接続時）"

def render_crypto_card(r: dict, usdjpy: float, rank: int = None, kp: str = "card", is_focused: bool = False):
    sym = r["symbol"]
    dc = "#10b981" if r["diff"] >= 0 else "#ef4444"
    ds = "+" if r["diff"] > 0 else ""
    rk_h = f'<span class="pill-badge" style="background:#f59e0b;color:#0f172a;border:none;font-weight:900;">#{rank}</span>' if rank else ""
    side_badge = '<span class="pill-badge" style="background:rgba(16,185,129,0.2);border-color:#34d399;color:#a7f3d0;font-weight:900;">SPOT LONG</span>'
    ex_sc = r["exec_score"]
    ex_col = "#6ee7b7" if ex_sc >= 5 else ("#7dd3fc" if ex_sc == 4 else "#fde047")
    ex_badge = f'<span class="pill-badge" style="color:{ex_col};font-weight:800;">{html.escape(r["exec_grade"].split(":")[0])}</span>'
    dd_badge = '<span class="pill-badge" style="background:rgba(249,115,22,0.25);border-color:#f97316;color:#fdba74;font-weight:900;">🔥 DD統合済</span>' if r["has_dd"] else ""

    disp_exp = r["fusion_expect_pct"]
    exp_w = int(np.clip(round(disp_exp), 5, 100))
    wf = r["forward_test"]
    tot_p_jpy = wf["total_profit_jpy"]
    tot_p_col = "#10b981" if tot_p_jpy >= 0 else "#ef4444"

    st.markdown(
        f'<div class="rank-card{" card-dd-fused" if r["has_dd"] else ""}">'
        f'<div class="card-top-meta"><div>{rk_h}{side_badge}{ex_badge}{dd_badge}</div>'
        f'<span style="font-size:10px;color:#94a3b8;font-family:\'JetBrains Mono\',monospace;">{html.escape(r["genre"])}</span></div>'
        f'<div class="card-hero-row"><div style="min-width:0;flex:1;">'
        f'<div style="font-size:15.5px;font-weight:800;color:#f8fafc;">{html.escape(r["name"])} <span style="font-size:11.5px;color:#38bdf8;font-family:\'JetBrains Mono\',monospace;">[{sym}/USDT]</span></div>'
        f'<div style="font-size:10.5px;color:#94a3b8;margin-top:1px;">{html.escape(r["theme"])}</div>'
        f'<div style="font-size:11.2px;color:#e2e8f0;margin-top:3px;font-family:\'JetBrains Mono\',monospace;">現在値: <b>{r["price_usdt"]}</b> <span style="color:#fde047;">({r["price_jpy"]})</span> (<span style="color:{dc};font-weight:800;">{ds}{r["diff"]}%</span>)</div>'
        f'</div><div class="card-kpi-right">'
        f'<div style="font-size:8.8px;color:#fde047;font-weight:800;">{"FUSION EXPECT" if r["has_dd"] else "LAB EXPECT"}</div>'
        f'<div class="expect-badge">{disp_exp}%</div>'
        f'<div style="font-size:9.5px;color:#94a3b8;">テク強度 {r["tech_win"]}pt</div>'
        f'</div></div>'
        f'<div class="card-expect-bar-bg"><div class="card-expect-bar-fill" style="width:{exp_w}%;background:linear-gradient(90deg,#0284c7,#10b981,#fde047);"></div></div>'
        f'<div class="card-mtf-strip">'
        f'<span>週足:<b style="color:#c084fc;">{r["weekly_score"]}pt</b></span>'
        f'<span>日足:<b style="color:#38bdf8;">{r["daily_score"]}pt</b></span>'
        f'<span>RVOL:<b style="color:#fde047;">{r["rvol"]}x</b></span>'
        f'<span>対BTC30m:<b style="color:{"#34d399" if r["rs_30m"]>=0 else "#fb7185"};">{r["rs_30m"]:+.2f}%</b></span>'
        f'<span>RSI:<b>{r["rsi"]}%</b></span>'
        f'</div>'
        f'<div class="card-action-grid">'
        f'<div class="card-action-cell"><div class="card-action-lbl">① 押し目買い目安</div><div class="card-action-val" style="color:#38bdf8;">{r["vwap_usdt"]}</div></div>'
        f'<div class="card-action-cell"><div class="card-action-lbl">② 最終利確 TP</div><div class="card-action-val" style="color:#10b981;">{r["tp_usdt"]} ({r["tp_pct"]:+.1f}%)</div></div>'
        f'<div class="card-action-cell"><div class="card-action-lbl">③ 厳格逆指値 SL</div><div class="card-action-val" style="color:#ef4444;">{r["sl_usdt"]} ({r["sl_pct"]:+.1f}%)</div></div>'
        f'<div class="card-action-cell"><div class="card-action-lbl">④ 推奨数量 (円換算)</div><div class="card-action-val" style="color:#f8fafc;">{fmt_qty(r["qty"])} {sym}</div></div>'
        f'</div>'
        f'<div class="card-perf-strip">'
        f'<span>📊 14日検証: 勝率 <b style="color:#fde047;">{wf["actual_win_rate"]}%</b> ({wf["win_count"]}勝{wf["lose_count"]}敗)</span>'
        f'<span>PF <b style="color:#38bdf8;">{wf["profit_factor"]}</b> ｜ SQN <b style="color:#c084fc;">{wf["sqn"]}</b> ｜ 累計 <b style="color:{tot_p_col};">{tot_p_jpy:+,.0f}円</b></span>'
        f'</div>'
        f'<details class="quant-detail-drawer"><summary>📂 3階層MTF・円換算OCO・全指標を展開</summary>'
        f'<div style="font-size:11px;color:#cbd5e1;margin-top:6px;line-height:1.6;">'
        f'<b>■ 週足大局:</b> POC={r["poc_1wk_str"]} / 年率成長={r["cagr_wk"]:+.1f}% ｜ <b>■ 日足中期:</b> {html.escape(r["ma_align"])} / {html.escape(r["vp_struct"])}<br>'
        f'<b>■ 日本円換算ターゲット:</b> 現在 {r["price_jpy"]} → TP {r["tp_jpy"]} / SL {r["sl_jpy"]}（投資額目安 ¥{r["pos_jpy"]:,.0f}）<br>'
        f'<b>■ 需給ミクロ指標:</b> CLV資金フローZ=<b>{r["ofi_z"]}</b> / 効率性ER=<b>{r["eff_pct"]}%</b> / 上ヒゲ圧力=<b>{r["upper_wick"]}%</b>'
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
        half_px = r["raw_close"] + (r["raw_close"] - r["raw_sl"])
        st.markdown(
            f'<div class="order-ticket-box">'
            f'<div style="font-size:12.5px;font-weight:900;color:#38bdf8;">📱 現物取引所即発注用・OCOオーダーチケット（{r["style_name"]}）</div>'
            f'<div class="order-ticket-grid">'
            f'<div class="order-ticket-cell"><div style="font-size:9.5px;color:#94a3b8;">① 購入数量</div><div style="font-size:12px;font-weight:900;color:#6ee7b7;">{fmt_qty(r["qty"])} {sym} (¥{r["pos_jpy"]:,.0f})</div></div>'
            f'<div class="order-ticket-cell"><div style="font-size:9.5px;color:#94a3b8;">② 推奨押し目目安</div><div style="font-size:12px;font-weight:800;color:#f8fafc;">{r["vwap_usdt"]}</div></div>'
            f'<div class="order-ticket-cell"><div style="font-size:9.5px;color:#fde047;">③ +1.0R 半分利確</div><div style="font-size:12px;font-weight:800;color:#fde047;">{fmt_usdt(half_px)}</div></div>'
            f'<div class="order-ticket-cell"><div style="font-size:9.5px;color:#10b981;">④ 最終利確 TP</div><div style="font-size:12px;font-weight:900;color:#10b981;">{r["tp_usdt"]}</div></div>'
            f'<div class="order-ticket-cell"><div style="font-size:9.5px;color:#ef4444;">⑤ 必須・逆指値 SL</div><div style="font-size:12px;font-weight:900;color:#ef4444;">{r["sl_usdt"]}</div></div>'
            f'</div></div>',
            unsafe_allow_html=True
        )
        turns, eng_st = generate_crypto_council(r)
        sync_lab_to_shared(sym, r, council_turns=turns, persist=True)
        bubbles = "".join([
            f'<div class="{"chat-bubble-agree" if t.get("tone")=="agree" else ("chat-bubble-doubt" if t.get("tone")=="doubt" else "chat-bubble-ai")}">'
            f'<div style="font-weight:700;color:#38bdf8;font-size:11px;">{html.escape(t.get("speaker",""))} <span style="color:#94a3b8;font-size:10px;">[{html.escape(t.get("role_label",""))}]</span></div>'
            f'<div>{html.escape(t.get("text",""))}</div></div>'
            for t in turns
        ])
        st.markdown(
            f'<div class="ai-council-box"><div style="font-size:10.5px;color:#6ee7b7;font-weight:800;margin-bottom:6px;">{html.escape(eng_st)}</div>'
            f'<div class="council-scroll-window">{bubbles}</div></div>',
            unsafe_allow_html=True
        )

# =========================================================================
# 5. セッション初期化 ＆ サイドバー
# =========================================================================
for k, v in {
    "navigation_page": "TOP",
    "watchlist": load_watchlist(cu_active),
    "focused_crypto_item": None,
    "active_category": "🏆 総合TOP5",
    "scroll_top_trig": 0,
    "dd_target_symbol": "BTC",
    "dd_target_style": "デイトレード",
}.items():
    if k not in st.session_state:
        st.session_state[k] = v

if st.session_state.get("navigation_page") != "DEEP_DIVE":
    with st.container():
        st.markdown('<div class="top-nav-marker"></div>', unsafe_allow_html=True)
        if st.button("トップに戻る", key="top_nav_crypto", use_container_width=True):
            st.session_state["navigation_page"] = "TOP"
            st.session_state["focused_crypto_item"] = None
            st.session_state["active_category"] = "🏆 総合TOP5"
            st.rerun()

with st.sidebar:
    adm_c_sb = ADMIN_EMAIL.strip().lower()
    is_admin_u = bool(adm_c_sb and cu_active == adm_c_sb)
    st.markdown(f'<div style="background:rgba(15,23,42,0.8);border:1px solid rgba(56,189,248,0.25);border-radius:8px;padding:8px 10px;margin-bottom:10px;"><div style="font-size:10px;color:#38bdf8;font-weight:800;">{"👑 MASTER ADMIN" if is_admin_u else "⚛️ CRYPTO MEMBER"}</div><div style="font-size:11.5px;color:#f8fafc;">{html.escape(cu_active)}</div></div>', unsafe_allow_html=True)

    if is_admin_u:
        if st.button("🖥️ 統合管理センターを開く", use_container_width=True):
            st.session_state["navigation_page"] = "ADMIN"
            st.rerun()

    style_list = [
        "⚡ デイトレード (UTC日足切替・セッション完結)",
        "🚀 スキャルピング (5分足モメンタム回転)",
        "📈 スイングトレード (数日〜2週間トレンド)",
        "💎 バイ＆ホールド (週足・日足分割ホールド)",
    ]
    investment_style = st.selectbox("トレードスタイル", style_list, index=0)
    ac_b = set()
    if st.checkbox("⚛️ 量子ボラティリティ＆効率性ER", value=True):
        ac_b.add("core_vol")
    if st.checkbox("🏛️ 機関CLV資金フロー＆対BTC RS", value=True):
        ac_b.add("core_inst")
    if st.checkbox("🔥 出来高スパイク＆24hモメンタム", value=True):
        ac_b.add("core_mom")
    if not ac_b:
        ac_b = {"core_vol", "core_inst", "core_mom"}

    total_capital_jpy = st.number_input("総投資資金 (円)", min_value=10000, max_value=1000000000, value=1000000, step=50000)
    risk_tolerance_pct = st.slider("1トレード許容リスク (%)", 0.5, 5.0, 2.0, 0.5)

    if st.button("🚪 ログアウト", use_container_width=True):
        st.session_state["authenticated_user"] = None
        st.query_params.clear()
        st.rerun()

# =========================================================================
# 6. ルーティング分岐（DEEP DIVE / ADMIN / TOP）
# =========================================================================
nav_page = st.session_state.get("navigation_page", "TOP")

if nav_page == "DEEP_DIVE":
    deep_dive_crypto.render_crypto_deep_dive_page(
        init_symbol=st.session_state.get("dd_target_symbol", "BTC"),
        init_style=st.session_state.get("dd_target_style", "デイトレード"),
    )
    st.stop()

if nav_page == "ADMIN" and ADMIN_EMAIL and cu_active == ADMIN_EMAIL.strip().lower():
    st.markdown("### 👑 CRYPTO LAB 統合管理センター")
    if st.button("⬅️ メイン画面に戻る", use_container_width=True, type="primary"):
        st.session_state["navigation_page"] = "TOP"
        st.rerun()
    t_gem, t_mem, t_err = st.tabs(["🔑 Gemini API設定", "👥 会員管理", "⚠️ エラーログ"])
    with t_gem:
        gcfg = load_gemini_cfg()
        ink = sanitize_api_key(st.text_input("Gemini API Key", value=gcfg.get("api_key", ""), type="password"))
        inm = st.selectbox("デフォルトモデル", GEMINI_MODELS, index=0)
        if st.button("💾 暗号化保存", type="primary", use_container_width=True):
            save_llm_encrypted(inm, ink)
            st.success("✅ 保存しました。")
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
            st.success("エラーログはありません。")
    st.stop()

# =========================================================================
# 7. TOPメイン画面（CRYPTO LAB）
# =========================================================================
usdjpy, usdjpy_diff = fetch_usdjpy_rate()
fng = fetch_fear_and_greed()
all_news = fetch_crypto_news_feed("")
sess_info = get_crypto_session_regime()

with st.spinner("⚛️ 全暗号資産スキャン・3階層MTF・リークフリー検証を実行中..."):
    all_crypto = scan_crypto_universe(
        investment_style, usdjpy, float(total_capital_jpy), float(risk_tolerance_pct), tuple(sorted(list(ac_b)))
    )

btc_it = next((x for x in all_crypto if x["symbol"] == "BTC"), None)
eth_it = next((x for x in all_crypto if x["symbol"] == "ETH"), None)
sol_it = next((x for x in all_crypto if x["symbol"] == "SOL"), None)

def _chip(lbl: str, val_s: str, chg_v: float) -> str:
    c = "#10b981" if chg_v >= 0 else "#ef4444"
    return f'<div class="lab-ribbon-chip"><span style="color:#94a3b8;">{lbl}</span><b style="color:#f8fafc;">{val_s}</b><span style="color:{c};font-weight:800;">{chg_v:+.2f}%</span></div>'

ribbon_html = (
    (_chip("BTC", btc_it["price_usdt"], btc_it["diff"]) if btc_it else "")
    + (_chip("ETH", eth_it["price_usdt"], eth_it["diff"]) if eth_it else "")
    + (_chip("SOL", sol_it["price_usdt"], sol_it["diff"]) if sol_it else "")
    + _chip("USD/JPY", f"¥{usdjpy:.2f}", usdjpy_diff)
    + f'<div class="lab-ribbon-chip"><span style="color:#94a3b8;">F&G</span><b style="color:#fde047;">{fng["value"]} ({html.escape(fng["label"])})</b></div>'
)

st.markdown(
    f'<div class="glass-header">'
    f'<div style="display:flex;justify-content:space-between;align-items:baseline;flex-wrap:wrap;gap:6px;">'
    f'<div class="brand-luxury">YAMASHISHI CRYPTO LAB</div>'
    f'<div style="font-size:10px;color:#94a3b8;font-family:\'JetBrains Mono\',monospace;">SPOT LONG 3-TIER MTF × DEEP DIVE FUSION</div>'
    f'</div>'
    f'<div style="font-size:10.5px;color:#7dd3fc;margin-top:3px;">🕒 {html.escape(sess_info["label"])}</div>'
    f'<div class="lab-thin-ribbon" style="margin-top:6px;margin-bottom:0;">{ribbon_html}</div>'
    f'</div>',
    unsafe_allow_html=True
)

if all_news:
    top_n = all_news[0]
    st.markdown('<div class="top-breaking-news-marker"></div>', unsafe_allow_html=True)
    if st.button(f"🚨 [{top_n['age_label']}] {top_n['title'][:40]}… ▶ ニュース一覧", key="top_crypto_news_btn", use_container_width=True):
        st.session_state["active_category"] = "🚨 クリプト速報ニュース"
        st.rerun()

# フォーカスモード
foc_item = st.session_state.get("focused_crypto_item")
if foc_item:
    latest_match = next((x for x in all_crypto if x["symbol"] == foc_item["symbol"]), foc_item)
    st.markdown("### 🔵 暗号資産 詳細・5名監査官合議フォーカス")
    render_crypto_card(latest_match, usdjpy, kp="foc", is_focused=True)
    st.stop()

# ティッカー検索バー
sc1, sc2 = st.columns([3.8, 1.0])
in_q = sc1.text_input("ティッカー検索", placeholder="ティッカー入力 (例: BTC / SOL / SUI / PEPE / TAO)", label_visibility="collapsed")
if sc2.button("🔍 診断", use_container_width=True) and in_q.strip():
    q_sym = normalize_symbol(in_q)
    found = next((x for x in all_crypto if x["symbol"] == q_sym), None)
    if not found:
        with st.spinner(f"📡 {q_sym}/USDT の3階層MTFデータを解析中..."):
            btc_5m_tmp = fetch_crypto_5m_cached("BTC", 350)
            found = analyze_crypto_symbol(q_sym, investment_style, usdjpy, btc_5m_tmp, float(total_capital_jpy), float(risk_tolerance_pct), ac_b, all_news)
    if found:
        st.session_state["focused_crypto_item"] = found
        st.rerun()
    else:
        st.warning(f"⚠️ `{q_sym}` の取引所データが見つかりませんでした。")

# 5大セクター資金ローテーション・リボン
sec_pills = []
for g in CRYPTO_GENRES:
    g_items = [x for x in all_crypto if x["genre"] == g]
    if g_items:
        avg_rs = round(float(np.mean([x["rs_30m"] for x in g_items])), 2)
        col_s = "#6ee7b7" if avg_rs >= 0 else "#fca5a5"
        sec_pills.append(f'<div class="lab-ribbon-chip"><span style="color:#f8fafc;font-weight:800;">{html.escape(g.split("・")[0])}</span><span style="color:{col_s};font-weight:800;">{avg_rs:+.2f}%</span></div>')
if sec_pills:
    st.markdown(f'<div class="lab-thin-ribbon"><span class="lab-ribbon-chip" style="color:#e9d5ff;font-weight:800;">🧭 5大セクター資金流</span>{"".join(sec_pills)}</div>', unsafe_allow_html=True)

cats = [
    "🏆 総合TOP5",
    "🔥 出来高＆モメンタムTOP10",
    "🏦 CLV資金フロー＆対BTC強気TOP10",
    "🚨 クリプト速報ニュース",
    "📋 監視シート",
    "📓 トレード日誌＆AI監査",
] + [f"📂 {g}" for g in CRYPTO_GENRES]

if hasattr(st, "pills"):
    sel_cat = st.pills("カテゴリ", cats, default=st.session_state.get("active_category", "🏆 総合TOP5"), selection_mode="single", label_visibility="collapsed") or "🏆 総合TOP5"
else:
    sel_cat = st.radio("カテゴリ", cats, index=0, horizontal=True, label_visibility="collapsed")
st.session_state["active_category"] = sel_cat

if sel_cat == "🏆 総合TOP5":
    for idx, r in enumerate(all_crypto[:5], 1):
        render_crypto_card(r, usdjpy, rank=idx, kp="top5")
elif sel_cat == "🔥 出来高＆モメンタムTOP10":
    for idx, r in enumerate(sorted(all_crypto, key=lambda x: x["rvol"] * 10 + x["diff"], reverse=True)[:10], 1):
        render_crypto_card(r, usdjpy, rank=idx, kp="mom")
elif sel_cat == "🏦 CLV資金フロー＆対BTC強気TOP10":
    for idx, r in enumerate(sorted(all_crypto, key=lambda x: x["ofi_z"] * 10 + x["rs_30m"], reverse=True)[:10], 1):
        render_crypto_card(r, usdjpy, rank=idx, kp="flow")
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
    if st.button("⚡ 総合TOP3を監視シートへ一括登録", use_container_width=True):
        for it in all_crypto[:3]:
            wl[it["symbol"]] = it
        save_watchlist(cu_active, wl)
        st.rerun()
    if not wl:
        st.info("監視中の暗号資産はまだありません。各カードの『⭐ 監視』から追加できます。")
    for sym_k, item_v in list(wl.items()):
        latest_v = next((x for x in all_crypto if x["symbol"] == sym_k), item_v)
        render_crypto_card(latest_v, usdjpy, kp=f"wl_{sym_k}")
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
                f'<div class="rank-card" style="border-left-color:{"#38bdf8" if st_j=="OPEN" else "#10b981"};">'
                f'<div><b>{html.escape(je.get("name",""))} [{sym_j}/USDT]</b> ({fmt_qty(qty_j)} {sym_j}) ｜ 状態: <b>{st_j}</b></div>'
                f'<div style="font-size:11px;color:#cbd5e1;margin-top:3px;">取得値: {fmt_usdt(ep_j)} ({fmt_jpy(ep_j, uj_j)}) ｜ 計画TP: {fmt_usdt(je.get("tp_usdt",0))} ｜ 計画SL: {fmt_usdt(je.get("sl_usdt",0))}</div>'
                f'</div>',
                unsafe_allow_html=True
            )
            if st_j == "OPEN":
                ja, jb, jc = st.columns([2.2, 1.3, 1.0])
                ex_px = ja.number_input("決済価格(USDT)", min_value=0.000001, value=ep_j, format="%.4f", key=f"cj_ex_{jid}", label_visibility="collapsed")
                if jb.button("💰 決済確定＆監査", key=f"cj_cls_{jid}", use_container_width=True, type="primary"):
                    rate = (ex_px - ep_j) / max(ep_j, 1e-8)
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
        render_crypto_card(r, usdjpy, rank=idx, kp=f"g_{tgt_g}")

st.markdown(
    '<div class="disclaimer-banner"><b>⚖️ 重要免責事項</b><br>'
    '本システム「YAMASHISHI CRYPTO LAB」は暗号資産の公開市場データ（OKX / Bybit / Yahoo Finance）および数理アルゴリズムに基づく研究シミュレーション・情報提供を目的としており、特定の暗号資産の売買推奨や投資助言を行うものではありません。暗号資産取引には価格変動・流動性・システムリスクが伴います。最終的な投資判断はご自身の責任にて行ってください。</div>',
    unsafe_allow_html=True
)
