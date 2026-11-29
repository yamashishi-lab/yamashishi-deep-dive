import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import unicodedata, hashlib, hmac, json, os, re, ssl, time, threading, sqlite3, traceback, secrets, math, copy
import urllib.parse, urllib.request, urllib.error, xml.etree.ElementTree as ET
from contextlib import contextmanager
from email.utils import parsedate_to_datetime
from datetime import datetime, timezone, timedelta

JST = timezone(timedelta(hours=9))
UTC = timezone.utc


def now_jst() -> datetime:
    return datetime.now(JST)


def now_utc() -> datetime:
    return datetime.now(UTC)


# =========================================================================
# 1. エラーログ ＆ シークレット・永続化基盤 (SQLite + Supabase サーキットブレーカー)
# =========================================================================
_ERROR_LOCK = threading.RLock()
_IN_ERROR_LOGGING = threading.local()
_FALLBACK_ERROR_LOGS = []
MAX_ERROR_LOGS = 300

DB_SQLITE_PATH = "yamashishi_crypto_core.db"
_DB_LOCK = threading.RLock()
_MEM_CACHE = {}
_MEM_HASH_CACHE = {}
_SUPABASE_FAIL_UNTIL = 0.0


def _safe_get_env_or_secret(k: str) -> str:
    val = os.environ.get(k)
    if val:
        return str(val).strip()
    try:
        if hasattr(st, "secrets") and k in st.secrets:
            return str(st.secrets[k]).strip()
    except Exception:
        pass
    return ""


def _get_sec_val(env_k: str, fpath: str, gen_fn):
    val = _safe_get_env_or_secret(env_k)
    if not val:
        if os.path.exists(fpath):
            try:
                with open(fpath, "r", encoding="utf-8") as f:
                    val = f.read().strip()
            except Exception:
                val = gen_fn()
        else:
            val = gen_fn()
            try:
                with open(fpath, "w", encoding="utf-8") as f:
                    f.write(val)
            except Exception:
                pass
    return val


SECRET_KEY = _get_sec_val(
    "SECRET_KEY",
    ".yamashishi_sys_seed.key",
    lambda: hashlib.sha3_512(f"{secrets.token_hex(64)}:{time.time_ns()}".encode()).hexdigest()
)
ADMIN_EMAIL = _safe_get_env_or_secret("ADMIN_EMAIL").strip().lower()
ADMIN_PASS = (_safe_get_env_or_secret("ADMIN_PASS") or secrets.token_hex(16)).strip()


def _get_supabase_config() -> tuple:
    global _SUPABASE_FAIL_UNTIL
    if time.time() < _SUPABASE_FAIL_UNTIL:
        return "", ""
    sb_url = _safe_get_env_or_secret("SUPABASE_URL").rstrip("/")
    sb_key = (
        _safe_get_env_or_secret("SUPABASE_KEY")
        or _safe_get_env_or_secret("SUPABASE_ANON_KEY")
        or _safe_get_env_or_secret("SUPABASE_SERVICE_ROLE_KEY")
    )
    if sb_url and sb_key:
        return sb_url, sb_key
    return "", ""


def _mark_supabase_down():
    global _SUPABASE_FAIL_UNTIL
    _SUPABASE_FAIL_UNTIL = time.time() + 60.0


def _supabase_rest_get(key: str):
    sb_url, sb_key = _get_supabase_config()
    if not sb_url or not sb_key:
        return False, None
    try:
        q_url = f"{sb_url}/rest/v1/kv_store?key=eq.{urllib.parse.quote(str(key), safe='')}&select=val&limit=1"
        req = urllib.request.Request(
            q_url,
            headers={
                "apikey": sb_key,
                "Authorization": f"Bearer {sb_key}",
                "Accept": "application/json",
                "User-Agent": "YamashishiCryptoLab/4.0"
            },
            method="GET"
        )
        with urllib.request.urlopen(req, context=ssl.create_default_context(), timeout=2.5) as resp:
            rows = json.loads(resp.read().decode("utf-8"))
            if isinstance(rows, list) and len(rows) > 0:
                raw_val = rows[0].get("val")
                parsed = json.loads(raw_val) if isinstance(raw_val, str) else raw_val
                return True, parsed
    except Exception:
        _mark_supabase_down()
    return False, None


def _supabase_rest_upsert(key: str, val) -> bool:
    sb_url, sb_key = _get_supabase_config()
    if not sb_url or not sb_key:
        return False
    try:
        u_url = f"{sb_url}/rest/v1/kv_store?on_conflict=key"
        payload = json.dumps({
            "key": str(key),
            "val": json.dumps(val, ensure_ascii=False),
            "updated_at": datetime.now(timezone.utc).isoformat()
        }, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(
            u_url,
            data=payload,
            headers={
                "apikey": sb_key,
                "Authorization": f"Bearer {sb_key}",
                "Content-Type": "application/json",
                "Prefer": "resolution=merge-duplicates,return=minimal",
                "User-Agent": "YamashishiCryptoLab/4.0"
            },
            method="POST"
        )
        with urllib.request.urlopen(req, context=ssl.create_default_context(), timeout=2.5) as resp:
            return 200 <= int(getattr(resp, "status", 200)) < 300
    except Exception:
        _mark_supabase_down()
        return False


@contextmanager
def get_db_cursor():
    conn = sqlite3.connect(DB_SQLITE_PATH, check_same_thread=False, timeout=10.0)
    for q in ("PRAGMA journal_mode=WAL;", "PRAGMA synchronous=NORMAL;", "PRAGMA busy_timeout=10000;"):
        conn.execute(q)
    cur = conn.cursor()
    try:
        yield cur
        conn.commit()
    except Exception as e:
        conn.rollback()
        record_system_error("db_transaction_error", e)
        raise
    finally:
        conn.close()


def init_sqlite_db():
    with _DB_LOCK:
        try:
            with get_db_cursor() as c:
                c.execute(
                    "CREATE TABLE IF NOT EXISTS kv_store ("
                    "key TEXT PRIMARY KEY, val TEXT, updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP);"
                )
        except Exception as e:
            record_system_error("init_sqlite_db", e)


def record_system_error(mod: str, err: Exception, ctx: str = ""):
    if getattr(_IN_ERROR_LOGGING, "active", False):
        return
    _IN_ERROR_LOGGING.active = True
    try:
        now = now_jst().strftime("%Y-%m-%d %H:%M:%S")
        e = {
            "id": hashlib.md5(f"{now}_{mod}_{err}_{time.time_ns()}".encode()).hexdigest()[:8],
            "time": now,
            "module": mod,
            "error_type": type(err).__name__,
            "message": str(err),
            "context": ctx,
            "traceback": traceback.format_exc()
        }
        with _ERROR_LOCK:
            _FALLBACK_ERROR_LOGS.insert(0, e)
            del _FALLBACK_ERROR_LOGS[MAX_ERROR_LOGS:]
            try:
                cur = db_get("crypto_system_error_logs", [])
                cur = cur if isinstance(cur, list) else []
                cur.insert(0, e)
                db_set("crypto_system_error_logs", cur[:MAX_ERROR_LOGS])
            except Exception:
                pass
    finally:
        _IN_ERROR_LOGGING.active = False


def get_system_error_logs() -> list:
    try:
        l = db_get("crypto_system_error_logs", None)
        if isinstance(l, list):
            return l
    except Exception:
        pass
    with _ERROR_LOCK:
        return list(_FALLBACK_ERROR_LOGS)


def clear_system_error_logs():
    with _ERROR_LOCK:
        _FALLBACK_ERROR_LOGS.clear()
    try:
        db_set("crypto_system_error_logs", [])
    except Exception:
        pass


def db_get(key: str, default_val):
    with _DB_LOCK:
        if key in _MEM_CACHE:
            return copy.deepcopy(_MEM_CACHE[key])
        try:
            with get_db_cursor() as cur:
                cur.execute("SELECT val FROM kv_store WHERE key = ?", (key,))
                row = cur.fetchone()
                if row:
                    val = json.loads(row[0])
                    _MEM_CACHE[key] = copy.deepcopy(val)
                    _MEM_HASH_CACHE[key] = hashlib.md5(str(row[0]).encode("utf-8")).hexdigest()
                    return copy.deepcopy(val)
        except Exception as e:
            record_system_error(f"db_get:{key}", e)

        sb_ok, sb_val = _supabase_rest_get(key)
        if sb_ok:
            _MEM_CACHE[key] = copy.deepcopy(sb_val)
            try:
                serialized_sb = json.dumps(sb_val, ensure_ascii=False)
                _MEM_HASH_CACHE[key] = hashlib.md5(serialized_sb.encode("utf-8")).hexdigest()
                with get_db_cursor() as cur:
                    cur.execute(
                        "INSERT INTO kv_store (key, val, updated_at) VALUES (?, ?, CURRENT_TIMESTAMP) "
                        "ON CONFLICT(key) DO UPDATE SET val=excluded.val, updated_at=CURRENT_TIMESTAMP;",
                        (key, serialized_sb)
                    )
            except Exception:
                pass
            return copy.deepcopy(sb_val)

        _MEM_CACHE[key] = copy.deepcopy(default_val)
        return copy.deepcopy(default_val)


def db_set(key: str, val):
    with _DB_LOCK:
        try:
            serialized = json.dumps(val, ensure_ascii=False)
            new_hash = hashlib.md5(serialized.encode("utf-8")).hexdigest()
        except Exception:
            serialized = None
            new_hash = ""
        if new_hash and _MEM_HASH_CACHE.get(key) == new_hash:
            _MEM_CACHE[key] = copy.deepcopy(val)
            return
        _MEM_CACHE[key] = copy.deepcopy(val)
        if new_hash:
            _MEM_HASH_CACHE[key] = new_hash
        try:
            payload_str = serialized if serialized is not None else json.dumps(val, ensure_ascii=False)
            with get_db_cursor() as cur:
                cur.execute(
                    "INSERT INTO kv_store (key, val, updated_at) VALUES (?, ?, CURRENT_TIMESTAMP) "
                    "ON CONFLICT(key) DO UPDATE SET val=excluded.val, updated_at=CURRENT_TIMESTAMP;",
                    (key, payload_str)
                )
        except Exception as e:
            record_system_error(f"db_set:{key}", e)
        try:
            if _get_supabase_config()[0]:
                threading.Thread(target=_supabase_rest_upsert, args=(key, copy.deepcopy(val)), daemon=True).start()
        except Exception:
            pass


init_sqlite_db()


# =========================================================================
# 2. 暗号化・認証・Gemini API（3段階認証フォールバック＋接続テスト完全維持）
# =========================================================================
GEMINI_MODELS = [
    "gemini-3-flash-preview",
    "gemini-3.1-pro-preview",
    "gemini-3.1-flash-lite-preview",
    "gemini-2.5-flash",
    "gemini-2.5-pro",
]
GEMINI_MODEL_DISPLAY_NAMES = {
    "gemini-3-flash-preview": "Gemini 3 Flash Preview (推奨・最新高速マルチモーダル)",
    "gemini-3.1-pro-preview": "Gemini 3.1 Pro Preview (最新フラッグシップ高推論モデル)",
    "gemini-3.1-flash-lite-preview": "Gemini 3.1 Flash-Lite Preview (超軽量・高速モデル)",
    "gemini-2.5-flash": "Gemini 2.5 Flash (従来標準モデル)",
    "gemini-2.5-pro": "Gemini 2.5 Pro (従来高推論モデル)",
}


def _derive_crypto_key(salt: bytes) -> bytes:
    return hashlib.pbkdf2_hmac("sha256", SECRET_KEY.encode(), salt, 60000, 32)


def _is_valid_gemini_key(k: str) -> bool:
    return bool(k) and ((k.startswith("AQ.") and len(k) >= 40) or (k.startswith("AIza") and len(k) >= 35))


def clean_k(k: str) -> str:
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", str(k or "")).strip().strip("\"'"))


def sanitize_api_key(k: str) -> str:
    if not k:
        return ""
    norm = unicodedata.normalize("NFKC", str(k)).strip()
    m_aq = re.search(r"(AQ\.[0-9A-Za-z_\-\.]{40,70})", norm)
    if m_aq:
        return m_aq.group(1)
    m_aiza = re.search(r"(AIza[0-9A-Za-z_\-]{30,45})", norm)
    if m_aiza:
        return m_aiza.group(1)
    return re.sub(r"[^A-Za-z0-9_\-\.]", "", clean_k(norm))


def encrypt_secret_str(p: str) -> str:
    if not p:
        return ""
    salt = secrets.token_bytes(16)
    k = _derive_crypto_key(salt)
    try:
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        nonce = secrets.token_bytes(12)
        return "enc:" + (salt + nonce + AESGCM(k).encrypt(nonce, p.encode("utf-8"), None)).hex()
    except Exception:
        d = p.encode("utf-8")
        s = hashlib.sha256(k + salt).digest()
        while len(s) < len(d):
            s += hashlib.sha256(s + k).digest()
        xb = bytes([b ^ s[i] for i, b in enumerate(d)])
        return "xor:" + (salt + hmac.new(k, xb, hashlib.sha256).digest()[:16] + xb).hex()


def decrypt_secret_str(c: str) -> str:
    if not c or not (c.startswith("enc:") or c.startswith("xor:")):
        raw_plain = str(c or "").strip()
        return raw_plain if _is_valid_gemini_key(raw_plain) else ""
    try:
        sch, hd = c.split(":", 1)
        raw = bytes.fromhex(hd)
        res_str = ""
        if sch == "enc":
            from cryptography.hazmat.primitives.ciphers.aead import AESGCM
            res_str = AESGCM(_derive_crypto_key(raw[:16])).decrypt(raw[16:28], raw[28:], None).decode("utf-8")
        elif sch == "xor":
            salt, mac, xb = raw[:16], raw[16:32], raw[32:]
            k = _derive_crypto_key(salt)
            if not hmac.compare_digest(mac, hmac.new(k, xb, hashlib.sha256).digest()[:16]):
                return ""
            s = hashlib.sha256(k + salt).digest()
            while len(s) < len(xb):
                s += hashlib.sha256(s + k).digest()
            res_str = bytes([b ^ s[i] for i, b in enumerate(xb)]).decode("utf-8")
        clean_res = res_str.strip()
        return clean_res if _is_valid_gemini_key(clean_res) else ""
    except Exception as e:
        record_system_error("decrypt_secret_str", e)
    return ""


def load_gemini_cfg() -> dict:
    raw = db_get("crypto_llm", {})
    if not isinstance(raw, dict):
        raw = {}
    mod = str(raw.get("gemini_model") or raw.get("models", {}).get("gemini", "gemini-3-flash-preview")).strip() or "gemini-3-flash-preview"
    dec_k = sanitize_api_key(decrypt_secret_str(raw.get("enc_gemini_key") or raw.get("enc_keys", {}).get("gemini", "")))
    if not _is_valid_gemini_key(dec_k):
        env_k = sanitize_api_key(_safe_get_env_or_secret("GEMINI_API_KEY"))
        dec_k = env_k if _is_valid_gemini_key(env_k) else ""
    return {"model": mod, "api_key": dec_k}


def save_llm_encrypted(model: str, api_key: str):
    clean_m = re.sub(r"[^A-Za-z0-9_\-\.]", "", str(model or "").strip()) or "gemini-3-flash-preview"
    clean_api_k = sanitize_api_key(api_key)
    db_set("crypto_llm", {
        "provider": "gemini",
        "gemini_model": clean_m,
        "enc_gemini_key": encrypt_secret_str(clean_api_k) if clean_api_k else ""
    })
    try:
        st.session_state["last_working_gemini_model"] = ""
    except Exception:
        pass


def build_gemini_url(model: str) -> str:
    clean_m = str(model or "").strip()
    if clean_m.startswith("models/"):
        clean_m = clean_m[7:]
    clean_m = re.sub(r"[^A-Za-z0-9_\-\.]", "", clean_m) or "gemini-3-flash-preview"
    return f"https://generativelanguage.googleapis.com/v1beta/models/{clean_m}:generateContent"


def _gemini_safety_settings() -> list:
    return [
        {"category": c, "threshold": "BLOCK_NONE"}
        for c in [
            "HARM_CATEGORY_HARASSMENT",
            "HARM_CATEGORY_HATE_SPEECH",
            "HARM_CATEGORY_SEXUALLY_EXPLICIT",
            "HARM_CATEGORY_DANGEROUS_CONTENT"
        ]
    ]


def _gemini_headers(api_key: str = "", use_bearer: bool = False) -> dict:
    h = {"Content-Type": "application/json", "User-Agent": "YamashishiCryptoLab/4.0"}
    clean_k_val = sanitize_api_key(api_key)
    if clean_k_val:
        if use_bearer:
            h["Authorization"] = f"Bearer {clean_k_val}"
        else:
            h["x-goog-api-key"] = clean_k_val
    return h


@st.cache_data(ttl=3600)
def fetch_available_gemini_models(api_key: str) -> list:
    clean_k_val = sanitize_api_key(api_key)
    if not clean_k_val:
        return []
    url = "https://generativelanguage.googleapis.com/v1beta/models"
    ctx = ssl.create_default_context()
    for use_bearer in ([False, True] if clean_k_val.startswith("AQ.") else [False]):
        try:
            req = urllib.request.Request(url, headers=_gemini_headers(clean_k_val, use_bearer=use_bearer), method="GET")
            with urllib.request.urlopen(req, context=ctx, timeout=8.0) as r:
                data = json.loads(r.read().decode("utf-8"))
                avail = [
                    m.get("name", "").replace("models/", "")
                    for m in data.get("models", [])
                    if "generateContent" in m.get("supportedGenerationMethods", [])
                    and not any(old in m.get("name", "") for old in ["gemini-1.", "gemini-2.0"])
                    and any(k in m.get("name", "") for k in ["flash", "pro"])
                    and not any(x in m.get("name", "") for x in ["image", "tts", "audio", "embedding", "vision", "deep-research"])
                ]
                if avail:
                    avail.sort(
                        key=lambda n: (
                            0 if ("gemini-3" in n and "flash" in n and "lite" not in n)
                            else (1 if ("gemini-3" in n and "pro" in n)
                                  else (2 if "gemini-3" in n
                                        else (3 if n == "gemini-2.5-flash"
                                              else (4 if n == "gemini-2.5-pro" else 5)))),
                            n
                        )
                    )
                    return avail
        except Exception:
            continue
    return []


def _build_fallback_chain(primary_model: str, api_key: str = "") -> list:
    chain = []
    try:
        last_w = str(st.session_state.get("last_working_gemini_model", "") or "").strip()
    except Exception:
        last_w = ""
    for cand in [last_w] + (fetch_available_gemini_models(api_key) if api_key else []) + [str(primary_model or "").strip()] + GEMINI_MODELS:
        if cand and cand not in chain:
            chain.append(cand)
    return chain[:6]


def _extract_gemini_text(resp_data: dict) -> str:
    cands = resp_data.get("candidates", [])
    if not cands or "content" not in cands[0]:
        return ""
    parts = cands[0]["content"].get("parts", [])
    non_thought = [p.get("text", "") for p in parts if "text" in p and not p.get("thought")]
    return "".join(non_thought) if non_thought else "".join([p.get("text", "") for p in parts if "text" in p])


def test_single_llm_api(mod: str, key: str) -> tuple:
    clean_api_k = sanitize_api_key(key)
    if not clean_api_k:
        return False, "Gemini APIキーが空です。キーを入力してから実行してください。"
    if not _is_valid_gemini_key(clean_api_k):
        return False, f"APIキーの形式が正しくありません（入力値: {clean_api_k[:4]}...({len(clean_api_k)}文字)）。Google AI Studioのキー（AQ.〜 または AIza〜）を入力してください。"
    try:
        st.session_state["last_working_gemini_model"] = ""
    except Exception:
        pass
    ctx = ssl.create_default_context()
    candidates = _build_fallback_chain(mod, clean_api_k)
    model_errors = []
    key_preview = f"{clean_api_k[:6]}...{clean_api_k[-4:]} ({len(clean_api_k)}文字)"
    auth_attempts = (
        [("x-goog-api-key", False, False), ("Authorization: Bearer", True, False), ("URL ?key=", False, True)]
        if clean_api_k.startswith("AQ.")
        else [("x-goog-api-key", False, False), ("URL ?key=", False, True)]
    )
    for idx, m_test in enumerate(candidates):
        base_url = build_gemini_url(m_test)
        d = json.dumps({
            "contents": [{"role": "user", "parts": [{"text": "Respond with OK"}]}],
            "generationConfig": {"maxOutputTokens": 256},
            "safetySettings": _gemini_safety_settings()
        }).encode("utf-8")
        for auth_label, use_bearer, use_query_key in auth_attempts:
            try:
                req = (
                    urllib.request.Request(f"{base_url}?key={urllib.parse.quote(clean_api_k)}", data=d, headers=_gemini_headers(""), method="POST")
                    if use_query_key
                    else urllib.request.Request(base_url, data=d, headers=_gemini_headers(clean_api_k, use_bearer=use_bearer), method="POST")
                )
                with urllib.request.urlopen(req, context=ctx, timeout=12.0) as r:
                    txt = _extract_gemini_text(json.loads(r.read().decode("utf-8")))
                    try:
                        st.session_state["last_working_gemini_model"] = m_test
                    except Exception:
                        pass
                    fb_note = f" (※{mod}から自動フォールバック)" if m_test != mod else ""
                    auth_note = f" / 認証方式: {auth_label}" if (use_bearer or use_query_key) else ""
                    return True, f"接続成功 [認識キー: {key_preview}] (稼働モデル: {m_test}{fb_note}{auth_note})\n応答: {txt.strip()[:40]}"
            except urllib.error.HTTPError as he:
                err_body = ""
                try:
                    err_body = he.read().decode("utf-8")
                except Exception:
                    pass
                model_errors.append(f"・{m_test} [{auth_label}]: HTTP {he.code} ({re.sub(r'\\s+', ' ', err_body)[:120] or he.reason})")
                if he.code == 404:
                    break
                if he.code in (400, 401, 403):
                    time.sleep(0.05)
                    continue
                break
            except Exception as e:
                model_errors.append(f"・{m_test} [{auth_label}]: 通信例外 ({str(e)})")
                if not use_query_key:
                    time.sleep(0.05)
                    continue
                break
        if idx < len(candidates) - 1:
            time.sleep(0.05)
    return False, f"全候補モデルの接続テストに失敗しました [送信キー: {key_preview}]:\n" + ("\n".join(model_errors) if model_errors else "詳細エラー情報なし")


def call_real_llm_api(sys_p: str, user_p: str, expect_json: bool = False) -> tuple:
    cfg = load_gemini_cfg()
    api_key = sanitize_api_key(cfg.get("api_key", ""))
    sel_mod = cfg.get("model", "gemini-3-flash-preview")
    if not api_key:
        return None, ""
    ctx = ssl.create_default_context()
    candidates = _build_fallback_chain(sel_mod, api_key)
    gen_cfg = {"temperature": 0.85, "maxOutputTokens": 4096}
    if expect_json:
        gen_cfg["responseMimeType"] = "application/json"
    d = json.dumps({
        "systemInstruction": {"parts": [{"text": sys_p}]},
        "contents": [{"role": "user", "parts": [{"text": user_p}]}],
        "generationConfig": gen_cfg,
        "safetySettings": _gemini_safety_settings()
    }).encode("utf-8")
    auth_attempts = (
        [("x-goog-api-key", False, False), ("Authorization: Bearer", True, False), ("URL ?key=", False, True)]
        if api_key.startswith("AQ.")
        else [("x-goog-api-key", False, False), ("URL ?key=", False, True)]
    )
    for idx, cand in enumerate(candidates):
        base_url = build_gemini_url(cand)
        for auth_label, use_bearer, use_query_key in auth_attempts:
            req = (
                urllib.request.Request(f"{base_url}?key={urllib.parse.quote(api_key)}", data=d, headers=_gemini_headers(""), method="POST")
                if use_query_key
                else urllib.request.Request(base_url, data=d, headers=_gemini_headers(api_key, use_bearer=use_bearer), method="POST")
            )
            try:
                with urllib.request.urlopen(req, context=ctx, timeout=14.0) as r:
                    out_txt = _extract_gemini_text(json.loads(r.read().decode("utf-8")))
                    if out_txt:
                        try:
                            st.session_state["last_working_gemini_model"] = cand
                        except Exception:
                            pass
                        return out_txt, cand
            except urllib.error.HTTPError as he:
                record_system_error("call_real_llm_api:http", he, f"Model: {cand}, Auth: {auth_label}, Code: {he.code}")
                if he.code == 404:
                    break
                if he.code in (400, 401, 403):
                    time.sleep(0.05)
                    continue
                if he.code in (429, 500, 503):
                    break
                return None, ""
            except Exception as e:
                record_system_error("call_real_llm_api", e, f"Model: {cand}, Auth: {auth_label}")
                if not use_query_key:
                    time.sleep(0.05)
                    continue
                break
        if idx < len(candidates) - 1:
            time.sleep(0.05)
    return None, ""


def gen_code(em: str) -> str:
    return hmac.new(SECRET_KEY.encode(), em.strip().lower().encode(), hashlib.sha256).hexdigest()[:8].upper()


def gen_tok(em: str, act: str) -> str:
    return hmac.new(
        SECRET_KEY.encode(),
        f"{em.strip().lower()}:{act}:{SECRET_KEY[:16]}:{int(time.time() // 86400)}".encode(),
        hashlib.sha256
    ).hexdigest()[:16]


PBKDF2_ROUNDS = 50000


def hash_pin(pin: str, user_salt: str = "") -> str:
    return hashlib.pbkdf2_hmac(
        "sha256",
        pin.strip().encode(),
        (f"{SECRET_KEY}:{user_salt.strip().lower()}" if user_salt else SECRET_KEY).encode(),
        PBKDF2_ROUNDS
    ).hex()[:24]


def verify_pin(stored: str, in_pin: str, em: str = "") -> bool:
    return bool(stored and in_pin) and hmac.compare_digest(stored, hash_pin(in_pin, em))


def get_raw_header_fp() -> str:
    try:
        h = {str(k).lower(): str(v) for k, v in dict(getattr(st.context, "headers", {}) or {}).items()}
        raw = f"{h.get('user-agent','')}|{h.get('accept-language','')}|{h.get('sec-ch-ua-platform','')}"
    except Exception:
        raw = "default_env"
    return hashlib.sha256(raw.encode()).hexdigest()[:12].upper()


def get_client_fp() -> str:
    raw = get_raw_header_fp()
    qf = st.query_params.get("dfp", "")
    if qf:
        st.session_state["client_dfp"] = qf
    dfp = st.session_state.get("client_dfp", "")
    return hashlib.sha256(f"{raw}|{dfp}".encode()).hexdigest()[:12].upper() if dfp else raw


# =========================================================================
# 3. 動的有効数字丸め ＆ フォーマット
# =========================================================================
def round_crypto_px(val: float) -> float:
    if val is None or (isinstance(val, float) and (np.isnan(val) or not math.isfinite(val))):
        return 0.0
    v = float(val)
    av = abs(v)
    if av == 0.0:
        return 0.0
    if av >= 1000.0:
        return round(v, 2)
    if av >= 1.0:
        return round(v, 4)
    if av >= 0.01:
        return round(v, 5)
    if av >= 0.0001:
        return round(v, 7)
    return float(f"{v:.6g}")


def fmt_usdt(val: float) -> str:
    if val is None or (isinstance(val, float) and (np.isnan(val) or not math.isfinite(val))):
        return "-"
    v = float(val)
    av = abs(v)
    if av >= 1000:
        return f"${v:,.2f}"
    if av >= 1.0:
        return f"${v:,.3f}"
    if av >= 0.01:
        return f"${v:,.4f}"
    if av >= 0.0001:
        return f"${v:,.6f}"
    return f"${v:,.8f}".rstrip("0").rstrip(".") if av > 0 else "$0.00"


def fmt_jpy(val_usdt: float, usdjpy: float) -> str:
    if val_usdt is None or (isinstance(val_usdt, float) and (np.isnan(val_usdt) or not math.isfinite(val_usdt))):
        return "-"
    vj = float(val_usdt) * max(float(usdjpy or 150.0), 1.0)
    av = abs(vj)
    if av >= 100:
        return f"¥{vj:,.0f}"
    if av >= 1.0:
        return f"¥{vj:,.2f}"
    if av >= 0.01:
        return f"¥{vj:,.4f}"
    return f"¥{vj:,.6f}".rstrip("0").rstrip(".") if av > 0 else "¥0"


def fmt_dual_px(val_usdt: float, usdjpy: float) -> str:
    return f"{fmt_usdt(val_usdt)} ({fmt_jpy(val_usdt, usdjpy)})"


def fmt_qty(qty: float) -> str:
    if qty is None or qty <= 0:
        return "0"
    if qty >= 10000:
        return f"{qty:,.0f}"
    if qty >= 10:
        return f"{qty:,.2f}"
    if qty >= 0.1:
        return f"{qty:,.4f}"
    return f"{qty:,.6f}"


# =========================================================================
# 4. 暗号資産ユニバース（5大セクター）・スタイル定義（現物LONG専念）
# =========================================================================
CRYPTO_GENRES = [
    "Major・基軸コア",
    "Layer1・Layer2",
    "DeFi・RWA金融",
    "AI・DePINインフラ",
    "Meme・ハイベータ"
]

CRYPTO_STYLE_SPEC = {
    "スキャルピング": {
        "pfx": "スキャルピング", "tf": "5m", "max_hold_days": 1,
        "atr_sl_mult": 0.45, "sl_min_pct": 0.006, "sl_max_pct": 0.030,
        "rr_mult": 1.8, "tp_min_pct": 0.011, "tp_max_pct": 0.060,
        "lot_mul": 1.35, "w": (1.3, 1.2, 2.4, 0.7, 0.3),
        "dur": "5分足確定後次バー始値約定 → 数時間〜24時間以内完結",
        "beg_title": "現物スキャルピング実戦講座"
    },
    "デイトレード": {
        "pfx": "デイトレード", "tf": "5m", "max_hold_days": 1,
        "atr_sl_mult": 0.75, "sl_min_pct": 0.010, "sl_max_pct": 0.045,
        "rr_mult": 2.0, "tp_min_pct": 0.020, "tp_max_pct": 0.095,
        "lot_mul": 1.25, "w": (1.45, 1.55, 1.30, 1.15, 0.65),
        "dur": "UTC日足切替(JST 9:00)〜当日セッション完結",
        "beg_title": "現物デイトレード実戦講座"
    },
    "スイングトレード": {
        "pfx": "スイングトレード", "tf": "1d", "max_hold_days": 10,
        "atr_sl_mult": 1.5, "sl_min_pct": 0.040, "sl_max_pct": 0.110,
        "atr_tp_mult": 3.2, "rr_mult": 2.15, "tp_min_pct": 0.080, "tp_max_pct": 0.280,
        "lot_mul": 1.0, "w": (1.7, 1.9, 0.9, 2.2, 1.3),
        "dur": "日足押し目確定翌UTC始値約定 → 最大10日保有",
        "beg_title": "現物スイングトレード実戦講座"
    },
    "バイ＆ホールド": {
        "pfx": "バイ＆ホールド", "tf": "1d", "max_hold_days": 20,
        "atr_sl_mult": 2.4, "sl_min_pct": 0.080, "sl_max_pct": 0.200,
        "atr_tp_mult": 5.0, "rr_mult": 2.25, "tp_min_pct": 0.160, "tp_max_pct": 0.500,
        "lot_mul": 0.85, "w": (0.8, 1.2, 0.4, 1.6, 2.8),
        "dur": "週足・日足岩盤支持帯で2回分割時間分散 → 中長期保有",
        "beg_title": "現物中長期ホールド実戦講座"
    }
}


def get_style_spec(style: str) -> dict:
    pfx = style.split(" ")[1] if " " in str(style) else str(style)
    return CRYPTO_STYLE_SPEC.get(pfx, CRYPTO_STYLE_SPEC["デイトレード"])


CRYPTO_CORE_TICKERS = [
    ("BTC", "Bitcoin (ビットコイン)", "Major・基軸コア", "デジタルゴールド・現物ETF機関資金の中核"),
    ("ETH", "Ethereum (イーサリアム)", "Major・基軸コア", "最大スマートコントラクト基盤・L2/RWA決済層"),
    ("SOL", "Solana (ソラナ)", "Major・基軸コア", "超高速L1チェーン・DEX出来高/ミーム主戦場"),
    ("XRP", "Ripple (リップル)", "Major・基軸コア", "国際送金インフラ・金融機関決済ネットワーク"),
    ("BNB", "BNB (ビルドアンドビルド)", "Major・基軸コア", "世界最大級取引所エコシステム・BNBチェーン"),
    ("ADA", "Cardano (カルダノ)", "Major・基軸コア", "学術検証ベースPoSブロックチェーン"),
    ("SUI", "Sui (スイ)", "Layer1・Layer2", "Move言語採用の並列処理次世代高速L1"),
    ("AVAX", "Avalanche (アバランチ)", "Layer1・Layer2", "サブネット機構・機関RWA/ゲーム向けL1"),
    ("NEAR", "NEAR Protocol", "Layer1・Layer2", "シャーディング実装・AIエージェント連携L1"),
    ("APT", "Aptos (アプトス)", "Layer1・Layer2", "Meta系Move言語・高スループットL1"),
    ("ARB", "Arbitrum (アービトラム)", "Layer1・Layer2", "Ethereum最大TVLを誇るOptimistic L2"),
    ("OP", "Optimism (オプティミズム)", "Layer1・Layer2", "Superchain構想の中核Ethereum L2"),
    ("TON", "Toncoin (トンコイン)", "Layer1・Layer2", "Telegram統合エコシステム・ミニアプリ経済圏"),
    ("SEI", "Sei (セイ)", "Layer1・Layer2", "トレーディング特化・並列化EVM高速L1"),
    ("LINK", "Chainlink (チェーンリンク)", "DeFi・RWA金融", "分散型オラクル独占・CCIPクロスチェーンRWA標準"),
    ("AAVE", "Aave (アーベ)", "DeFi・RWA金融", "最大手分散型レンディングプロトコル"),
    ("UNI", "Uniswap (ユニスワップ)", "DeFi・RWA金融", "DEX取引量首位・Unichain展開"),
    ("ONDO", "Ondo Finance", "DeFi・RWA金融", "米国債トークン化・RWAセクター筆頭格"),
    ("ENA", "Ethena (エセナ)", "DeFi・RWA金融", "合成ドルUSDe・デルタニュートラル利回り基盤"),
    ("MKR", "Maker / Sky", "DeFi・RWA金融", "分散型ステーブルコインDAI/USDS発行基盤"),
    ("TAO", "Bittensor (ビットテンサー)", "AI・DePINインフラ", "分散型AIモデル学習・推論ネットワーク首位"),
    ("RENDER", "Render (レンダー)", "AI・DePINインフラ", "分散型GPUレンダリング・AI計算資源DePIN"),
    ("FET", "Artificial Superintelligence", "AI・DePINインフラ", "自律型AIエージェント連合トークン"),
    ("WLD", "Worldcoin (ワールドコイン)", "AI・DePINインフラ", "人間証明World ID・AI時代ベーシックインカム構想"),
    ("AR", "Arweave (アーウィーブ)", "AI・DePINインフラ", "永続分散ストレージ・AO並列コンピュータ"),
    ("FIL", "Filecoin (ファイルコイン)", "AI・DePINインフラ", "最大規模の分散型データストレージDePIN"),
    ("DOGE", "Dogecoin (ドージコイン)", "Meme・ハイベータ", "ミームコイン時価総額首位・高流動性モメンタム"),
    ("PEPE", "Pepe (ペペ)", "Meme・ハイベータ", "Ethereum系最強ミーム・高ベータ資金指標"),
    ("WIF", "dogwifhat", "Meme・ハイベータ", "Solanaエコシステム象徴ミームコイン"),
    ("BONK", "Bonk (ボンク)", "Meme・ハイベータ", "Solanaコミュニティ主導ミーム・ボット連携"),
    ("SHIB", "Shiba Inu (シバイヌ)", "Meme・ハイベータ", "Shibarium L2展開・大型ミームエコシステム"),
    ("FLOKI", "Floki (フロキ)", "Meme・ハイベータ", "マルチチェーン展開・高ボラティリティミーム"),
]

CRYPTO_METADATA_CACHE = {
    sym: {"name": nm, "genre": g, "theme": th}
    for sym, nm, g, th in CRYPTO_CORE_TICKERS
}


def normalize_symbol(raw: str) -> str:
    s = re.sub(r"[^A-Za-z0-9]", "", str(raw or "").strip().upper())
    for suffix in ("USDT", "USD", "JPY", "USDC"):
        if s.endswith(suffix) and len(s) > len(suffix):
            s = s[:-len(suffix)]
            break
    return s or "BTC"


def resolve_crypto_metadata(sym: str) -> dict:
    s = normalize_symbol(sym)
    if s in CRYPTO_METADATA_CACHE:
        return CRYPTO_METADATA_CACHE[s]
    meta = {"name": f"{s} (Crypto)", "genre": "Meme・ハイベータ", "theme": "取引所スキャン・急動意アルトコイン"}
    CRYPTO_METADATA_CACHE[s] = meta
    return meta


def get_crypto_session_regime() -> dict:
    h = now_jst().hour
    if 9 <= h < 15:
        return {
            "label": "アジア時間 (JST 9:00-15:00 / UTC 00:00-06:00)",
            "advice": "UTC 0:00（JST 9:00）の日足確定直後は初動レンジ（Asia High/Low）形成期です。VWAPへの押し目反発とBTCの方向一致を確認してください。"
        }
    if 15 <= h < 22:
        return {
            "label": "欧州ロンドン時間 (JST 15:00-22:00 / UTC 06:00-13:00)",
            "advice": "欧州勢の参入でAsia High/Lowのストップ狩り・ブレイクが起きやすい時間帯です。OB支持帯と出来高急増を確認してください。"
        }
    if h >= 22 or h < 5:
        return {
            "label": "米国NY時間 (JST 22:00-翌5:00 / UTC 13:00-20:00)",
            "advice": "米株・現物ETFフローが直撃する1日で最も値幅が出る時間帯です。+1.0R到達時の50%分割利確と逆指値ロックを厳守してください。"
        }
    return {
        "label": "早朝薄商い・清算狩り警戒期 (JST 5:00-9:00 / UTC 20:00-24:00)",
        "advice": "NY引け後からUTC日足確定前は板が薄くなりヒゲが出やすい時間帯です。無理な飛びつきは控え、JST 9:00の確定足を待機してください。"
    }


# =========================================================================
# 5. リアルデータ一括取得パイプライン（1リクエスト一括・レート制限耐性・実板・OI履歴）
# =========================================================================
def _http_get_json(url: str, timeout: float = 5.0):
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
            "Accept": "application/json"
        }
    )
    with urllib.request.urlopen(req, context=ssl.create_default_context(), timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


@st.cache_data(ttl=180)
def fetch_usdjpy_rate() -> tuple:
    try:
        df = yf.Ticker("JPY=X").history(period="5d", interval="1d")
        if df is not None and not df.empty:
            cl = df["Close"].dropna().values.astype(float)
            if len(cl) >= 2:
                return round(float(cl[-1]), 2), round((cl[-1] - cl[-2]) / max(cl[-2], 1e-4) * 100.0, 2)
            if len(cl) == 1:
                return round(float(cl[-1]), 2), 0.0
    except Exception:
        pass
    return 150.0, 0.0


@st.cache_data(ttl=300)
def fetch_fear_and_greed() -> dict:
    try:
        data = _http_get_json("https://api.alternative.me/fng/?limit=2", timeout=4.0)
        rows = data.get("data") or []
        if rows:
            val = int(rows[0].get("value", 50))
            cls = str(rows[0].get("value_classification", "Neutral"))
            prev_v = int(rows[1].get("value", val)) if len(rows) >= 2 else val
            return {"value": val, "label": cls, "diff": val - prev_v}
    except Exception:
        pass
    return {"value": 50, "label": "Neutral", "diff": 0}


@st.cache_data(ttl=60)
def fetch_all_derivatives_bulk() -> dict:
    """1〜2リクエストで全銘柄のFR・OI・Mark/Indexベーシスを一括取得する高速エンジン"""
    bulk = {}
    # 1) Bybit Linear 一括ティッカー（全銘柄のFR, OI, MarkPrice, IndexPriceを1通信で取得）
    try:
        b_data = _http_get_json("https://api.bybit.com/v5/market/tickers?category=linear", timeout=5.0)
        for r in ((b_data.get("result") or {}).get("list") or []):
            inst = str(r.get("symbol", ""))
            if not inst.endswith("USDT"):
                continue
            sym = inst[:-4]
            if not sym or len(sym) > 12:
                continue
            fr_raw = r.get("fundingRate")
            if fr_raw in (None, ""):
                continue
            fr_pct = float(fr_raw) * 100.0
            oi_usd = float(r.get("openInterestValue") or 0.0)
            oi_coins = float(r.get("openInterest") or 0.0)
            mark_p = float(r.get("markPrice") or r.get("lastPrice") or 0.0)
            idx_p = float(r.get("indexPrice") or mark_p)
            basis_pct = ((mark_p - idx_p) / idx_p * 100.0) if idx_p > 0 else 0.0
            fr_apr = fr_pct * 3.0 * 365.0
            bulk[sym] = {
                "valid": True,
                "funding_rate_pct": round(fr_pct, 4),
                "next_funding_pct": round(fr_pct, 4),
                "fr_apr_pct": round(fr_apr, 1),
                "oi_usd": round(oi_usd, 0),
                "oi_coins": round(oi_coins, 2),
                "mark_px": mark_p,
                "index_px": idx_p,
                "basis_pct": round(basis_pct, 3),
                "source": "Bybit Linear",
            }
    except Exception:
        pass

    # 2) OKX SWAP OI 一括補完（1通信）
    try:
        oi_data = _http_get_json("https://www.okx.com/api/v5/public/open-interest?instType=SWAP", timeout=5.0)
        for r in (oi_data.get("data") or []):
            inst = str(r.get("instId", ""))
            if not inst.endswith("-USDT-SWAP"):
                continue
            sym = inst.replace("-USDT-SWAP", "")
            oi_u = float(r.get("oiUsd") or 0.0)
            oi_c = float(r.get("oiCcy") or 0.0)
            if sym in bulk:
                if oi_u > bulk[sym]["oi_usd"]:
                    bulk[sym]["oi_usd"] = round(oi_u, 0)
                    bulk[sym]["oi_coins"] = round(oi_c, 2)
                    bulk[sym]["source"] = "Bybit+OKX"
            else:
                bulk[sym] = {
                    "valid": True,
                    "funding_rate_pct": 0.0,
                    "next_funding_pct": 0.0,
                    "fr_apr_pct": 0.0,
                    "oi_usd": round(oi_u, 0),
                    "oi_coins": round(oi_c, 2),
                    "mark_px": 0.0,
                    "index_px": 0.0,
                    "basis_pct": 0.0,
                    "source": "OKX SWAP",
                }
    except Exception:
        pass

    for sym, d in bulk.items():
        fr = d["funding_rate_pct"]
        apr = d["fr_apr_pct"]
        basis = d["basis_pct"]
        if fr <= -0.015:
            d["edge_label"] = f"🔥 ショート踏み上げ燃料 (FR {fr:+.4f}% / 年率{apr:+.0f}% / ベーシス{basis:+.2f}%)"
            d["edge_color"] = "#10b981"
            d["bias_adj"] = 0.0045
        elif fr >= 0.05:
            d["edge_label"] = f"⚠️ ロング過熱・清算狩り警戒 (FR {fr:+.4f}% / 年率{apr:+.0f}%)"
            d["edge_color"] = "#ef4444"
            d["bias_adj"] = -0.0045
        elif fr < 0.0:
            d["edge_label"] = f"🟢 売り方偏重・スクイーズ余地 (FR {fr:+.4f}% / ベーシス{basis:+.2f}%)"
            d["edge_color"] = "#6ee7b7"
            d["bias_adj"] = 0.0020
        else:
            d["edge_label"] = f"⚖️ 需給バランス健全 (FR {fr:+.4f}% / 年率{apr:+.0f}%)"
            d["edge_color"] = "#38bdf8"
            d["bias_adj"] = 0.0
    return bulk


def fetch_crypto_derivatives_metrics(sym: str) -> dict:
    s = normalize_symbol(sym)
    bulk = fetch_all_derivatives_bulk()
    if s in bulk:
        return dict(bulk[s])
    return {
        "valid": False,
        "funding_rate_pct": 0.0,
        "next_funding_pct": 0.0,
        "fr_apr_pct": 0.0,
        "oi_usd": 0.0,
        "oi_coins": 0.0,
        "basis_pct": 0.0,
        "source": "-",
        "edge_label": "現物主導・先物データなし",
        "edge_color": "#94a3b8",
        "bias_adj": 0.0,
    }


@st.cache_data(ttl=120)
def fetch_crypto_oi_quadrant(sym: str, price_4h_chg_pct: float = 0.0) -> dict:
    """過去4時間のOI変化率と価格変化率から4象限需給を判定（Deep Dive・フォーカス専用）"""
    s = normalize_symbol(sym)
    oi_chg_4h = 0.0
    valid = False
    try:
        by_sym = f"{s}USDT"
        q = f"category=linear&symbol={urllib.parse.quote(by_sym)}&intervalTime=1h&limit=6"
        data = _http_get_json(f"https://api.bybit.com/v5/market/open-interest?{q}", timeout=4.0)
        rows = ((data.get("result") or {}).get("list") or [])
        if len(rows) >= 4:
            # Bybitは新しい順
            oi_now = float(rows[0].get("openInterest") or 0.0)
            oi_old = float(rows[min(4, len(rows) - 1)].get("openInterest") or 0.0)
            if oi_old > 0 and oi_now > 0:
                oi_chg_4h = round((oi_now - oi_old) / oi_old * 100.0, 2)
                valid = True
    except Exception:
        pass

    if not valid:
        return {
            "valid": False,
            "oi_chg_4h": 0.0,
            "price_chg_4h": round(price_4h_chg_pct, 2),
            "quadrant": "均衡レンジ",
            "signal": "現物板とVWAP基準で判断",
            "color": "#94a3b8",
            "score_adj": 0.0,
        }

    p_up = price_4h_chg_pct >= 0.25
    p_dn = price_4h_chg_pct <= -0.25
    o_up = oi_chg_4h >= 0.6
    o_dn = oi_chg_4h <= -0.6

    if p_up and o_up:
        q_lbl, sig, col, adj = "① 価格↑ × OI↑【新規ロング流入】", "本物の資金流入トレンド・現物買い最強追い風", "#10b981", 4.5
    elif p_up and o_dn:
        q_lbl, sig, col, adj = "② 価格↑ × OI↓【ショートカバー主体】", "踏み上げ買い戻し中心・高値飛びつき注意", "#fde047", 0.5
    elif p_dn and o_up:
        q_lbl, sig, col, adj = "③ 価格↓ × OI↑【新規ショート積み上げ】", "底打ち反転時の特大スクイーズ燃料蓄積", "#38bdf8", 2.0
    elif p_dn and o_dn:
        q_lbl, sig, col, adj = "④ 価格↓ × OI↓【ロング清算・投げ一巡】", "強制ロスカット一巡後の現物拾い場予兆", "#c084fc", 1.0
    else:
        q_lbl, sig, col, adj = "⚖️ OI・価格均衡【エネルギー充填期】", "次のブレイク待ち・VWAP引きつけ", "#94a3b8", 0.0

    return {
        "valid": True,
        "oi_chg_4h": oi_chg_4h,
        "price_chg_4h": round(price_4h_chg_pct, 2),
        "quadrant": q_lbl,
        "signal": sig,
        "color": col,
        "score_adj": adj,
    }


@st.cache_data(ttl=15)
def fetch_orderbook_depth(sym: str, depth: int = 40) -> dict:
    """OKX/Bybit 実板オーダーブック解析（±1%/±2%板厚偏り・最強買い壁・最強売り壁）"""
    s = normalize_symbol(sym)
    bids, asks, src = [], [], "-"
    try:
        inst = f"{s}-USDT"
        data = _http_get_json(f"https://www.okx.com/api/v5/market/books?instId={urllib.parse.quote(inst)}&sz={min(int(depth), 50)}", timeout=3.5)
        rows = data.get("data") or []
        if rows:
            bids = [(float(x[0]), float(x[1])) for x in (rows[0].get("bids") or []) if float(x[0]) > 0 and float(x[1]) > 0]
            asks = [(float(x[0]), float(x[1])) for x in (rows[0].get("asks") or []) if float(x[0]) > 0 and float(x[1]) > 0]
            if bids and asks:
                src = "OKX Spot Book"
    except Exception:
        pass

    if not bids or not asks:
        try:
            bsym = f"{s}USDT"
            data = _http_get_json(f"https://api.bybit.com/v5/market/orderbook?category=spot&symbol={urllib.parse.quote(bsym)}&limit={min(int(depth), 50)}", timeout=3.5)
            res = data.get("result") or {}
            bids = [(float(x[0]), float(x[1])) for x in (res.get("b") or []) if float(x[0]) > 0 and float(x[1]) > 0]
            asks = [(float(x[0]), float(x[1])) for x in (res.get("a") or []) if float(x[0]) > 0 and float(x[1]) > 0]
            if bids and asks:
                src = "Bybit Spot Book"
        except Exception:
            pass

    if not bids or not asks:
        return {"valid": False, "source": "-"}

    best_bid = max(p for p, _ in bids)
    best_ask = min(p for p, _ in asks)
    mid = (best_bid + best_ask) * 0.5
    spread_pct = round((best_ask - best_bid) / max(mid, 1e-12) * 100.0, 4)

    bid_1pct = sum(p * q for p, q in bids if p >= mid * 0.99)
    ask_1pct = sum(p * q for p, q in asks if p <= mid * 1.01)
    bid_2pct = sum(p * q for p, q in bids if p >= mid * 0.98)
    ask_2pct = sum(p * q for p, q in asks if p <= mid * 1.02)

    tot_1 = max(bid_1pct + ask_1pct, 1.0)
    tot_2 = max(bid_2pct + ask_2pct, 1.0)
    imb_1pct = round((bid_1pct / tot_1) * 100.0, 1)
    imb_2pct = round((bid_2pct / tot_2) * 100.0, 1)

    # 最強買い壁・最強売り壁
    bid_walls = [(p, p * q) for p, q in bids if p <= mid * 0.9985] or [(p, p * q) for p, q in bids]
    ask_walls = [(p, p * q) for p, q in asks if p >= mid * 1.0015] or [(p, p * q) for p, q in asks]
    sup_px, sup_usd = max(bid_walls, key=lambda x: x[1])
    res_px, res_usd = max(ask_walls, key=lambda x: x[1])

    if imb_2pct >= 62.0:
        bias_lbl, bias_col = f"🟢 買い板優勢 (Bid {imb_2pct:.0f}% : Ask {100-imb_2pct:.0f}%)", "#10b981"
    elif imb_2pct <= 38.0:
        bias_lbl, bias_col = f"🔴 売り板圧迫 (Bid {imb_2pct:.0f}% : Ask {100-imb_2pct:.0f}%)", "#ef4444"
    else:
        bias_lbl, bias_col = f"⚖️ 板バランス均衡 (Bid {imb_2pct:.0f}% : Ask {100-imb_2pct:.0f}%)", "#38bdf8"

    return {
        "valid": True,
        "source": src,
        "mid": round_crypto_px(mid),
        "spread_pct": spread_pct,
        "bid_1pct_usd": round(bid_1pct, 0),
        "ask_1pct_usd": round(ask_1pct, 0),
        "bid_2pct_usd": round(bid_2pct, 0),
        "ask_2pct_usd": round(ask_2pct, 0),
        "imb_1pct": imb_1pct,
        "imb_2pct": imb_2pct,
        "support_wall_px": round_crypto_px(sup_px),
        "support_wall_usd": round(sup_usd, 0),
        "resist_wall_px": round_crypto_px(res_px),
        "resist_wall_usd": round(res_usd, 0),
        "bias_label": bias_lbl,
        "bias_color": bias_col,
    }


def _fetch_okx_ohlcv(sym: str, interval: str, limit: int) -> pd.DataFrame:
    bar_map = {"1m": "1m", "5m": "5m", "15m": "15m", "1h": "1H", "1d": "1Dutc", "1wk": "1Wutc"}
    bar = bar_map.get(interval, "5m")
    inst_id = f"{normalize_symbol(sym)}-USDT"
    all_rows = []
    after_ts = ""
    remain = min(int(limit), 600)
    while remain > 0:
        batch = min(remain, 300)
        q = f"instId={urllib.parse.quote(inst_id)}&bar={bar}&limit={batch}"
        if after_ts:
            q += f"&after={after_ts}"
        data = _http_get_json(f"https://www.okx.com/api/v5/market/candles?{q}", timeout=4.5)
        rows = data.get("data") or []
        if not rows:
            break
        all_rows.extend(rows)
        after_ts = str(rows[-1][0])
        remain -= len(rows)
        if len(rows) < batch:
            break
    if not all_rows:
        return pd.DataFrame()
    recs = []
    for r in all_rows:
        try:
            ts = pd.to_datetime(int(r[0]), unit="ms", utc=True)
            recs.append((ts, float(r[1]), float(r[2]), float(r[3]), float(r[4]), float(r[5])))
        except Exception:
            continue
    if not recs:
        return pd.DataFrame()
    df = pd.DataFrame(recs, columns=["ts", "Open", "High", "Low", "Close", "Volume"]).set_index("ts").sort_index()
    df = df[~df.index.duplicated(keep="last")]
    df.attrs["source"] = "OKX"
    df.attrs["fetched_at"] = now_jst().strftime("%H:%M:%S")
    return df


def _fetch_bybit_ohlcv(sym: str, interval: str, limit: int) -> pd.DataFrame:
    bar_map = {"1m": "1", "5m": "5", "15m": "15", "1h": "60", "1d": "D", "1wk": "W"}
    bar = bar_map.get(interval, "5")
    symbol = f"{normalize_symbol(sym)}USDT"
    q = f"category=spot&symbol={urllib.parse.quote(symbol)}&interval={bar}&limit={min(int(limit), 600)}"
    data = _http_get_json(f"https://api.bybit.com/v5/market/kline?{q}", timeout=4.5)
    rows = ((data.get("result") or {}).get("list") or [])
    if not rows:
        return pd.DataFrame()
    recs = []
    for r in rows:
        try:
            ts = pd.to_datetime(int(r[0]), unit="ms", utc=True)
            recs.append((ts, float(r[1]), float(r[2]), float(r[3]), float(r[4]), float(r[5])))
        except Exception:
            continue
    if not recs:
        return pd.DataFrame()
    df = pd.DataFrame(recs, columns=["ts", "Open", "High", "Low", "Close", "Volume"]).set_index("ts").sort_index()
    df = df[~df.index.duplicated(keep="last")]
    df.attrs["source"] = "Bybit"
    df.attrs["fetched_at"] = now_jst().strftime("%H:%M:%S")
    return df


def _fetch_yf_crypto_ohlcv(sym: str, interval: str) -> pd.DataFrame:
    yf_sym = f"{normalize_symbol(sym)}-USD"
    period_map = {"1m": "2d", "5m": "15d", "15m": "30d", "1h": "60d", "1d": "2y", "1wk": "5y"}
    df = yf.Ticker(yf_sym).history(period=period_map.get(interval, "15d"), interval=interval, auto_adjust=True)
    if df is None or df.empty:
        return pd.DataFrame()
    df = df[["Open", "High", "Low", "Close", "Volume"]].dropna(subset=["Close"]).copy()
    if df.index.tz is None:
        df.index = df.index.tz_localize(UTC)
    else:
        df.index = df.index.tz_convert(UTC)
    df.attrs["source"] = "YF"
    df.attrs["fetched_at"] = now_jst().strftime("%H:%M:%S")
    return df


def fetch_crypto_ohlcv(sym: str, interval: str = "5m", limit: int = 300) -> pd.DataFrame:
    s = normalize_symbol(sym)
    fns = (
        lambda: _fetch_okx_ohlcv(s, interval, limit),
        lambda: _fetch_bybit_ohlcv(s, interval, limit),
        lambda: _fetch_yf_crypto_ohlcv(s, interval),
    )
    for idx_fn, fn in enumerate(fns):
        try:
            df = fn()
            if df is not None and not df.empty and len(df) >= 5:
                return df
        except urllib.error.HTTPError as he:
            if he.code == 429 and idx_fn == 0:
                time.sleep(0.12)
            continue
        except Exception:
            continue
    return pd.DataFrame()


@st.cache_data(ttl=45)
def fetch_crypto_5m_cached(sym: str, limit: int = 300) -> pd.DataFrame:
    return fetch_crypto_ohlcv(sym, "5m", limit)


@st.cache_data(ttl=15)
def fetch_crypto_1m_cached(sym: str, limit: int = 110) -> pd.DataFrame:
    return fetch_crypto_ohlcv(sym, "1m", limit)


@st.cache_data(ttl=90)
def fetch_crypto_15m_cached(sym: str, limit: int = 600) -> pd.DataFrame:
    return fetch_crypto_ohlcv(sym, "15m", limit)


@st.cache_data(ttl=1800)
def fetch_crypto_1d_cached(sym: str, limit: int = 260) -> pd.DataFrame:
    return fetch_crypto_ohlcv(sym, "1d", limit)


@st.cache_data(ttl=7200)
def fetch_crypto_1wk_cached(sym: str, limit: int = 160) -> pd.DataFrame:
    return fetch_crypto_ohlcv(sym, "1wk", limit)


@st.cache_data(ttl=60)
def fetch_exchange_spot_tickers() -> list:
    out = []
    stable_exclude = {"USDC", "USDT", "DAI", "FDUSD", "TUSD", "USDE", "EURC", "PYUSD", "USTC", "BUSD"}
    try:
        data = _http_get_json("https://www.okx.com/api/v5/market/tickers?instType=SPOT", timeout=4.5)
        for r in (data.get("data") or []):
            inst = str(r.get("instId", ""))
            if not inst.endswith("-USDT"):
                continue
            sym = inst.replace("-USDT", "")
            if sym in stable_exclude or len(sym) > 10:
                continue
            last_p = float(r.get("last") or 0.0)
            open24 = float(r.get("open24h") or 0.0)
            vol_usdt = float(r.get("volCcy24h") or 0.0)
            if last_p <= 0 or open24 <= 0 or vol_usdt < 3_000_000:
                continue
            chg = (last_p - open24) / open24 * 100.0
            out.append({"symbol": sym, "last": last_p, "chg_24h": round(chg, 2), "vol_usdt": vol_usdt, "source": "OKX"})
    except Exception:
        pass
    if not out:
        try:
            data = _http_get_json("https://api.bybit.com/v5/market/tickers?category=spot", timeout=4.5)
            for r in ((data.get("result") or {}).get("list") or []):
                inst = str(r.get("symbol", ""))
                if not inst.endswith("USDT"):
                    continue
                sym = inst[:-4]
                if sym in stable_exclude or len(sym) > 10:
                    continue
                last_p = float(r.get("lastPrice") or 0.0)
                chg = float(r.get("price24hPcnt") or 0.0) * 100.0
                vol_usdt = float(r.get("turnover24h") or 0.0)
                if last_p <= 0 or vol_usdt < 3_000_000:
                    continue
                out.append({"symbol": sym, "last": last_p, "chg_24h": round(chg, 2), "vol_usdt": vol_usdt, "source": "Bybit"})
        except Exception:
            pass
    out.sort(key=lambda x: (x["chg_24h"] * 0.6 + math.log10(max(x["vol_usdt"], 1.0)) * 2.5), reverse=True)
    return out


# =========================================================================
# 6. BTCレジーム・サーキットブレーカー判定エンジン
# =========================================================================
def evaluate_btc_market_regime(btc_5m: pd.DataFrame) -> dict:
    default_reg = {
        "regime": "RISK-ON",
        "badge": "🟢 RISK-ON（BTC安定）",
        "color": "#10b981",
        "ret_1h": 0.0,
        "vwap_gap_pct": 0.0,
        "alt_lot_mult": 1.0,
        "alt_score_adj": 0.0,
        "force_alt_grade_c": False,
        "advice": "BTC基軸は安定推移。アルトコインへの循環物色・押し目買いが機能しやすい環境です。",
    }
    if btc_5m is None or btc_5m.empty or len(btc_5m) < 20:
        return default_reg
    try:
        c = btc_5m["Close"].values.astype(float)
        h = btc_5m["High"].values.astype(float)
        l = btc_5m["Low"].values.astype(float)
        v = np.maximum(btc_5m["Volume"].values.astype(float), 1.0)
        cv = float(c[-1])
        ret_1h = round((cv - float(c[-13])) / max(float(c[-13]), 1e-9) * 100.0, 2) if len(c) >= 13 else 0.0

        today_u = now_utc().strftime("%Y-%m-%d")
        mask = (btc_5m.index.strftime("%Y-%m-%d") == today_u)
        if np.any(mask):
            vwap = float(np.sum(((h[mask] + l[mask] + c[mask]) / 3.0) * v[mask]) / max(np.sum(v[mask]), 1.0))
        else:
            vwap = float(np.sum(((h[-24:] + l[-24:] + c[-24:]) / 3.0) * v[-24:]) / max(np.sum(v[-24:]), 1.0))
        vwap_gap = round((cv - vwap) / max(vwap, 1e-9) * 100.0, 2)

        s_c = pd.Series(c)
        e9 = float(s_c.ewm(span=9, adjust=False).mean().iloc[-1])
        e20 = float(s_c.ewm(span=20, adjust=False).mean().iloc[-1])

        rets_5m = np.diff(c[-25:]) / np.maximum(c[-25:-1], 1e-9)
        vol_1h = float(np.std(rets_5m)) * math.sqrt(12.0) * 100.0

        if ret_1h <= -1.80 or vwap_gap <= -1.50:
            return {
                "regime": "CRASH_GUARD",
                "badge": f"🔴 BTC CRASH GUARD (1h {ret_1h:+.2f}% / VWAP {vwap_gap:+.2f}%)",
                "color": "#ef4444",
                "ret_1h": ret_1h,
                "vwap_gap_pct": vwap_gap,
                "alt_lot_mult": 0.50,
                "alt_score_adj": -10.0,
                "force_alt_grade_c": True,
                "advice": "BTC急落警報発令中！アルトコインは連れ安リスクが極めて高いため、全アルトを強制Grade-Cへ制限しロットを50%に圧縮します。",
            }
        if ret_1h <= -0.75 or vwap_gap < -0.35 or (e9 < e20 and vol_1h >= 0.85):
            return {
                "regime": "CAUTION",
                "badge": f"🟡 BTC CAUTION (1h {ret_1h:+.2f}% / VWAP {vwap_gap:+.2f}%)",
                "color": "#fde047",
                "ret_1h": ret_1h,
                "vwap_gap_pct": vwap_gap,
                "alt_lot_mult": 0.70,
                "alt_score_adj": -4.0,
                "force_alt_grade_c": False,
                "advice": "BTCが上値重いまたはボラ上昇中です。アルトはロット0.7倍・支持帯引きつけ重視で執行してください。",
            }
        return {
            "regime": "RISK-ON",
            "badge": f"🟢 BTC RISK-ON (1h {ret_1h:+.2f}% / VWAP {vwap_gap:+.2f}%)",
            "color": "#10b981",
            "ret_1h": ret_1h,
            "vwap_gap_pct": vwap_gap,
            "alt_lot_mult": 1.0,
            "alt_score_adj": 0.0,
            "force_alt_grade_c": False,
            "advice": "BTC基軸はVWAP上で堅調推移。アルトコインの押し目買い・ブレイク追随が機能しやすい地合いです。",
        }
    except Exception:
        return default_reg


@st.cache_data(ttl=180)
def fetch_crypto_news_feed(query_sym: str = "") -> list:
    urls = []
    if query_sym:
        s = normalize_symbol(query_sym)
        meta = resolve_crypto_metadata(s)
        nm = meta["name"].split(" ")[0]
        urls.append((f"https://news.google.com/rss/search?q={urllib.parse.quote(f'{s} OR {nm} 仮想通貨 OR 暗号資産 when:2d')}&hl=ja&gl=JP&ceid=JP:ja", "JP"))
        urls.append((f"https://news.google.com/rss/search?q={urllib.parse.quote(f'{s} crypto OR cryptocurrency when:2d')}&hl=en-US&gl=US&ceid=US:en", "EN"))
    else:
        urls.append((f"https://news.google.com/rss/search?q={urllib.parse.quote('ビットコイン OR 仮想通貨 OR 暗号資産 OR イーサリアム OR ソラナ when:1d')}&hl=ja&gl=JP&ceid=JP:ja", "JP"))
        urls.append((f"https://news.google.com/rss/search?q={urllib.parse.quote('Bitcoin OR Ethereum OR Solana OR Crypto ETF when:1d')}&hl=en-US&gl=US&ceid=US:en", "EN"))

    pos_kw = ["上昇", "急騰", "最高値", "承認", "流入", "買い", "提携", "採用", "SURGE", "RALLY", "ATH", "INFLOW", "APPROVAL", "BULL"]
    neg_kw = ["下落", "急落", "ハッキング", "流出", "規制", "訴訟", "暴落", "売り", "CRASH", "HACK", "OUTFLOW", "SEC", "LAWSUIT", "DROP"]
    items, seen = [], set()
    now_u = now_utc()

    for url, lang in urls:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, context=ssl.create_default_context(), timeout=3.5) as resp:
                for it in ET.fromstring(resp.read()).findall("./channel/item")[:12]:
                    title = re.sub(r"\s*-\s*[^-]+$", "", (it.findtext("title") or "").strip())
                    if not title:
                        continue
                    nk = re.sub(r"\W+", "", title.lower())[:26]
                    if nk in seen:
                        continue
                    seen.add(nk)
                    pub_raw = (it.findtext("pubDate") or "").strip()
                    age_h = 12.0
                    try:
                        dt_p = parsedate_to_datetime(pub_raw)
                        if dt_p:
                            if dt_p.tzinfo is None:
                                dt_p = dt_p.replace(tzinfo=UTC)
                            age_h = max(0.0, (now_u - dt_p.astimezone(UTC)).total_seconds() / 3600.0)
                    except Exception:
                        pass
                    if age_h > 48.0:
                        continue
                    tu = title.upper()
                    ph = sum(1 for k in pos_kw if k in tu)
                    nh = sum(1 for k in neg_kw if k in tu)
                    sent = "POS" if ph > nh else ("NEG" if nh > ph else "NEU")
                    age_lbl = f"{max(1, int(round(age_h * 60)))}分前" if age_h < 1.0 else f"{int(round(age_h))}時間前"
                    items.append({
                        "id": hashlib.md5(title.encode()).hexdigest()[:8],
                        "title": title,
                        "link": (it.findtext("link") or "").strip(),
                        "source": (it.findtext("source") or "Crypto Wire").strip(),
                        "lang": lang,
                        "sent": sent,
                        "age_h": round(age_h, 2),
                        "age_label": age_lbl,
                        "is_breaking": bool(age_h <= 1.0),
                        "impact_score": int(np.clip(64 + (ph + nh) * 5 + (18 if age_h <= 1.0 else (8 if age_h <= 4.0 else 0)), 45, 99)),
                    })
        except Exception:
            continue
    items.sort(key=lambda x: (1 if x["is_breaking"] else 0, x["impact_score"], -x["age_h"]), reverse=True)
    return items[:12]


# =========================================================================
# 7. LAB × DEEP DIVE 銘柄単位の共有データ契約（上書き競合ゼロ設計）
# =========================================================================
def _intel_key(sym: str) -> str:
    return f"crypto_intel:{normalize_symbol(sym)}"


def load_symbol_intel(sym: str) -> dict:
    s = normalize_symbol(sym)
    ss_map = st.session_state.setdefault("crypto_shared_intel", {})
    if s in ss_map and isinstance(ss_map[s], dict):
        return ss_map[s]
    saved = db_get(_intel_key(s), {})
    if not isinstance(saved, dict):
        saved = {}
    ss_map[s] = saved
    return saved


def sync_lab_to_shared(sym: str, lab_item: dict, council_turns: list = None, persist: bool = True) -> dict:
    s = normalize_symbol(sym)
    cur = dict(load_symbol_intel(s))
    cur["schema_version"] = 4
    cur["symbol"] = s
    cur["lab_full"] = lab_item
    if isinstance(council_turns, list):
        cur["lab_council"] = council_turns
    cur["lab_updated_at"] = now_jst().strftime("%Y-%m-%d %H:%M:%S")
    st.session_state.setdefault("crypto_shared_intel", {})[s] = cur
    if persist:
        db_set(_intel_key(s), cur)
    return cur


def sync_dd_to_shared(sym: str, dd_result: dict, persist: bool = True) -> dict:
    s = normalize_symbol(sym)
    cur = dict(load_symbol_intel(s))
    cur["schema_version"] = 4
    cur["symbol"] = s
    cur["dd_result"] = dd_result
    cur["dd_updated_at"] = now_jst().strftime("%Y-%m-%d %H:%M:%S")
    st.session_state.setdefault("crypto_shared_intel", {})[s] = cur
    if persist:
        db_set(_intel_key(s), cur)
    return cur
