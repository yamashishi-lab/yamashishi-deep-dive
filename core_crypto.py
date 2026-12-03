import streamlit as st
import streamlit.components.v1 as components
import yfinance as yf
import pandas as pd
import numpy as np
import unicodedata, hashlib, hmac, json, os, re, ssl, time, threading, sqlite3, traceback, secrets, math, copy
import urllib.parse, urllib.request, urllib.error, xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from email.utils import parsedate_to_datetime
from datetime import datetime, timezone, timedelta

try:
    import requests
    from requests.adapters import HTTPAdapter
    _HAS_REQUESTS = True
except Exception:
    requests = None
    HTTPAdapter = None
    _HAS_REQUESTS = False

JST = timezone(timedelta(hours=9))
UTC = timezone.utc


def now_jst() -> datetime:
    return datetime.now(JST)


def now_utc() -> datetime:
    return datetime.now(UTC)


# =========================================================================
# 0. 全画面遷移・強制ページ最上部スクロールJSヘルパー（Android/iOS/PC完全対応）
# =========================================================================
def inject_force_scroll_top_js(trig_ts: int):
    """ボタン遷移・タブ切替時に全スクロールコンテナを0/60/180/420msで確実に最上部へ戻す"""
    try:
        ts_val = int(trig_ts or 0)
    except Exception:
        ts_val = 0
    if ts_val <= 0:
        return

    js_code = f"""<script>
    (function() {{
        try {{
            var pWin = window.parent;
            var pDoc = pWin.document;
            var trig = {ts_val};
            if (pWin._lastYamaScrollTs === trig) return;
            pWin._lastYamaScrollTs = trig;

            function forceTopOnce() {{
                try {{ pWin.scrollTo({{ top: 0, left: 0, behavior: 'instant' }}); }} catch (e) {{}}
                try {{ pDoc.documentElement.scrollTop = 0; }} catch (e) {{}}
                try {{ pDoc.body.scrollTop = 0; }} catch (e) {{}}
                var sels = [
                    'section.main',
                    'section[data-testid="stMain"]',
                    '[data-testid="stAppViewContainer"]',
                    '[data-testid="stMainBlockContainer"]',
                    'div.main'
                ];
                for (var i = 0; i < sels.length; i++) {{
                    var els = pDoc.querySelectorAll(sels[i]);
                    for (var j = 0; j < els.length; j++) {{
                        try {{
                            els[j].scrollTop = 0;
                            if (els[j].scrollTo) els[j].scrollTo({{ top: 0, left: 0, behavior: 'instant' }});
                        }} catch (e) {{}}
                    }}
                }}
                var anchor = pDoc.getElementById('page_top_anchor');
                if (anchor && anchor.scrollIntoView) {{
                    try {{ anchor.scrollIntoView({{ block: 'start', behavior: 'instant' }}); }} catch (e) {{}}
                }}
            }}

            forceTopOnce();
            setTimeout(forceTopOnce, 60);
            setTimeout(forceTopOnce, 180);
            setTimeout(forceTopOnce, 420);
        }} catch (err) {{}}
    }})();
    </script>"""
    components.html(js_code, height=0)


# =========================================================================
# 0.5 HTTPコネクションプーリング（Keep-Alive + gzip + urllibフォールバック）
# =========================================================================
class HttpStatusError(Exception):
    """requests / urllib 共通のHTTPステータス例外"""
    def __init__(self, code: int, body: str = "", reason: str = ""):
        self.code = int(code)
        self.body = str(body or "")
        self.reason = str(reason or f"HTTP {code}")
        super().__init__(f"HTTP {self.code}: {self.reason}")


@st.cache_resource
def _get_pooled_http_session():
    if not _HAS_REQUESTS:
        return None
    sess = requests.Session()
    adapter = HTTPAdapter(pool_connections=32, pool_maxsize=32, max_retries=0)
    sess.mount("https://", adapter)
    sess.mount("http://", adapter)
    sess.headers.update({
        "Accept-Encoding": "gzip, deflate",
        "Connection": "keep-alive",
    })
    return sess


def http_get_bytes(url: str, headers: dict = None, timeout: float = 4.5) -> bytes:
    req_headers = {"User-Agent": "YamashishiCryptoLab/4.5"}
    if isinstance(headers, dict):
        req_headers.update(headers)
    sess = _get_pooled_http_session()
    if sess is not None:
        try:
            resp = sess.get(url, headers=req_headers, timeout=timeout)
            if resp.status_code >= 400:
                raise HttpStatusError(resp.status_code, resp.text, resp.reason)
            return resp.content
        except HttpStatusError:
            raise
        except Exception:
            pass
    req = urllib.request.Request(url, headers=req_headers, method="GET")
    try:
        with urllib.request.urlopen(req, context=ssl.create_default_context(), timeout=timeout) as resp:
            return resp.read()
    except urllib.error.HTTPError as he:
        err_body = ""
        try:
            err_body = he.read().decode("utf-8", errors="replace")
        except Exception:
            pass
        raise HttpStatusError(he.code, err_body, str(he.reason)) from he


def http_post_json(url: str, payload: dict, headers: dict = None, timeout: float = 12.0) -> tuple:
    req_headers = {
        "Content-Type": "application/json",
        "User-Agent": "YamashishiCryptoLab/4.5",
    }
    if isinstance(headers, dict):
        req_headers.update(headers)
    body_bytes = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    sess = _get_pooled_http_session()
    if sess is not None:
        try:
            resp = sess.post(url, data=body_bytes, headers=req_headers, timeout=timeout)
            if resp.status_code >= 400:
                raise HttpStatusError(resp.status_code, resp.text, resp.reason)
            return resp.status_code, resp.content
        except HttpStatusError:
            raise
        except Exception:
            pass
    req = urllib.request.Request(url, data=body_bytes, headers=req_headers, method="POST")
    try:
        with urllib.request.urlopen(req, context=ssl.create_default_context(), timeout=timeout) as resp:
            return int(getattr(resp, "status", 200)), resp.read()
    except urllib.error.HTTPError as he:
        err_body = ""
        try:
            err_body = he.read().decode("utf-8", errors="replace")
        except Exception:
            pass
        raise HttpStatusError(he.code, err_body, str(he.reason)) from he


# =========================================================================
# 1. エラーログ ＆ シークレット・永続化基盤 (SQLite + Supabase 一括プリフェッチ)
# =========================================================================
_ERROR_LOCK = threading.RLock()
_IN_ERROR_LOGGING = threading.local()
_FALLBACK_ERROR_LOGS = []
MAX_ERROR_LOGS = 300

DB_SQLITE_PATH = "yamashishi_crypto_core.db"
_DB_LOCK = threading.RLock()
_MEM_CACHE = {}
_MEM_HASH_CACHE = {}
_PREFETCHED_KEYS = set()
_SUPABASE_CB_UNTIL = 0.0  # Supabase通信失敗時のサーキットブレーカー解除時刻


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
    global _SUPABASE_CB_UNTIL
    if time.time() < _SUPABASE_CB_UNTIL:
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


def _supabase_rest_get(key: str):
    global _SUPABASE_CB_UNTIL
    sb_url, sb_key = _get_supabase_config()
    if not sb_url or not sb_key:
        return False, None
    try:
        q_url = f"{sb_url}/rest/v1/kv_store?key=eq.{urllib.parse.quote(str(key), safe='')}&select=val&limit=1"
        raw = http_get_bytes(
            q_url,
            headers={
                "apikey": sb_key,
                "Authorization": f"Bearer {sb_key}",
                "Accept": "application/json",
            },
            timeout=2.5
        )
        rows = json.loads(raw.decode("utf-8"))
        if isinstance(rows, list) and len(rows) > 0:
            raw_val = rows[0].get("val")
            parsed = json.loads(raw_val) if isinstance(raw_val, str) else raw_val
            return True, parsed
    except Exception:
        _SUPABASE_CB_UNTIL = time.time() + 60.0
    return False, None


def _supabase_rest_upsert(key: str, val) -> bool:
    global _SUPABASE_CB_UNTIL
    sb_url, sb_key = _get_supabase_config()
    if not sb_url or not sb_key:
        return False
    try:
        u_url = f"{sb_url}/rest/v1/kv_store?on_conflict=key"
        status_code, _ = http_post_json(
            u_url,
            {
                "key": str(key),
                "val": json.dumps(val, ensure_ascii=False),
                "updated_at": datetime.now(timezone.utc).isoformat()
            },
            headers={
                "apikey": sb_key,
                "Authorization": f"Bearer {sb_key}",
                "Prefer": "resolution=merge-duplicates,return=minimal",
            },
            timeout=3.0
        )
        return 200 <= int(status_code) < 300
    except Exception:
        _SUPABASE_CB_UNTIL = time.time() + 60.0
        return False


def db_prefetch_keys(keys: list):
    """Supabase利用時に複数キーを1回の ?key=in.(...) RESTリクエストで一括取得しメモリ＆SQLiteへ展開"""
    global _SUPABASE_CB_UNTIL
    if not keys:
        return
    clean_keys = []
    with _DB_LOCK:
        for k in keys:
            ks = str(k or "").strip()
            if ks and ks not in _MEM_CACHE and ks not in _PREFETCHED_KEYS:
                clean_keys.append(ks)
        if not clean_keys:
            return
        for ks in clean_keys:
            _PREFETCHED_KEYS.add(ks)

    sb_url, sb_key = _get_supabase_config()
    if not sb_url or not sb_key:
        return

    try:
        quoted_items = []
        for k in clean_keys:
            esc = k.replace("\\", "\\\\").replace('"', '\\"')
            quoted_items.append(f'"{esc}"')
        in_clause = urllib.parse.quote(f"({','.join(quoted_items)})", safe="(),\"")
        q_url = f"{sb_url}/rest/v1/kv_store?key=in.{in_clause}&select=key,val"
        raw = http_get_bytes(
            q_url,
            headers={
                "apikey": sb_key,
                "Authorization": f"Bearer {sb_key}",
                "Accept": "application/json",
            },
            timeout=3.2
        )
        rows = json.loads(raw.decode("utf-8"))
        if not isinstance(rows, list):
            return

        sqlite_batch = []
        with _DB_LOCK:
            for r in rows:
                if not isinstance(r, dict):
                    continue
                rk = str(r.get("key") or "")
                if not rk:
                    continue
                raw_val = r.get("val")
                parsed = json.loads(raw_val) if isinstance(raw_val, str) else raw_val
                _MEM_CACHE[rk] = parsed
                serialized_sb = json.dumps(parsed, ensure_ascii=False)
                _MEM_HASH_CACHE[rk] = hashlib.md5(serialized_sb.encode("utf-8")).hexdigest()
                sqlite_batch.append((rk, serialized_sb))

        if sqlite_batch:
            with _DB_LOCK:
                try:
                    with get_db_cursor() as cur:
                        cur.executemany(
                            "INSERT INTO kv_store (key, val, updated_at) VALUES (?, ?, CURRENT_TIMESTAMP) "
                            "ON CONFLICT(key) DO UPDATE SET val=excluded.val, updated_at=CURRENT_TIMESTAMP;",
                            sqlite_batch
                        )
                except Exception:
                    pass
    except Exception:
        _SUPABASE_CB_UNTIL = time.time() + 60.0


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


def _clone_cache_obj(obj):
    """ミュータブル容器の破壊的変更を防ぎつつ、不要な深い再帰コピー負荷を抑える軽量クローン"""
    if obj is None or isinstance(obj, (str, int, float, bool)):
        return obj
    if isinstance(obj, dict):
        return copy.deepcopy(obj) if len(obj) <= 64 else json.loads(json.dumps(obj, ensure_ascii=False))
    if isinstance(obj, list):
        return copy.deepcopy(obj) if len(obj) <= 64 else json.loads(json.dumps(obj, ensure_ascii=False))
    return copy.deepcopy(obj)


def db_get(key: str, default_val, readonly: bool = False):
    with _DB_LOCK:
        if key in _MEM_CACHE:
            cached = _MEM_CACHE[key]
            return cached if readonly else _clone_cache_obj(cached)
        if key not in _PREFETCHED_KEYS:
            sb_ok, sb_val = _supabase_rest_get(key)
            if sb_ok:
                _MEM_CACHE[key] = sb_val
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
                return sb_val if readonly else _clone_cache_obj(sb_val)
        try:
            with get_db_cursor() as cur:
                cur.execute("SELECT val FROM kv_store WHERE key = ?", (key,))
                row = cur.fetchone()
                if row:
                    val = json.loads(row[0])
                    _MEM_CACHE[key] = val
                    _MEM_HASH_CACHE[key] = hashlib.md5(str(row[0]).encode("utf-8")).hexdigest()
                    if _get_supabase_config()[0]:
                        threading.Thread(target=_supabase_rest_upsert, args=(key, _clone_cache_obj(val)), daemon=True).start()
                    return val if readonly else _clone_cache_obj(val)
        except Exception as e:
            record_system_error(f"db_get:{key}", e)
        _MEM_CACHE[key] = _clone_cache_obj(default_val)
        return _MEM_CACHE[key] if readonly else _clone_cache_obj(default_val)


def db_set(key: str, val):
    with _DB_LOCK:
        try:
            serialized = json.dumps(val, ensure_ascii=False)
            new_hash = hashlib.md5(serialized.encode("utf-8")).hexdigest()
        except Exception:
            serialized = None
            new_hash = ""
        if new_hash and _MEM_HASH_CACHE.get(key) == new_hash:
            _MEM_CACHE[key] = _clone_cache_obj(val)
            return
        cloned_val = _clone_cache_obj(val)
        _MEM_CACHE[key] = cloned_val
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
                threading.Thread(target=_supabase_rest_upsert, args=(key, cloned_val), daemon=True).start()
        except Exception:
            pass


init_sqlite_db()


# =========================================================================
# 2. 暗号化・認証・Gemini API（認証方式キャッシュ＋429軽量1回フォールバック）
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

_LLM_WORKING_ROUTE = {
    "key_hash": "",
    "model": "",
    "auth_mode": "",  # "x-goog-api-key" | "bearer" | "query"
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
    raw = db_get("crypto_llm", {}, readonly=True)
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
    _LLM_WORKING_ROUTE.update({"key_hash": "", "model": "", "auth_mode": ""})
    try:
        st.session_state["last_working_gemini_model"] = ""
        st.session_state["last_working_gemini_auth"] = ""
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
    h = {"Content-Type": "application/json", "User-Agent": "YamashishiCryptoLab/4.5"}
    clean_k_val = sanitize_api_key(api_key)
    if clean_k_val:
        if use_bearer:
            h["Authorization"] = f"Bearer {clean_k_val}"
        else:
            h["x-goog-api-key"] = clean_k_val
    return h


def _get_auth_attempts(api_key: str, preferred_mode: str = "") -> list:
    base_list = (
        [
            ("x-goog-api-key", "x-goog-api-key", False, False),
            ("bearer", "Authorization: Bearer", True, False),
            ("query", "URL ?key=", False, True),
        ]
        if api_key.startswith("AQ.")
        else [
            ("x-goog-api-key", "x-goog-api-key", False, False),
            ("query", "URL ?key=", False, True),
        ]
    )
    if preferred_mode:
        front = [x for x in base_list if x[0] == preferred_mode]
        rest = [x for x in base_list if x[0] != preferred_mode]
        return front + rest
    return base_list


@st.cache_data(ttl=3600)
def fetch_available_gemini_models(api_key: str) -> list:
    clean_k_val = sanitize_api_key(api_key)
    if not clean_k_val:
        return []
    url = "https://generativelanguage.googleapis.com/v1beta/models"
    for use_bearer in ([False, True] if clean_k_val.startswith("AQ.") else [False]):
        try:
            raw = http_get_bytes(url, headers=_gemini_headers(clean_k_val, use_bearer=use_bearer), timeout=8.0)
            data = json.loads(raw.decode("utf-8"))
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
    if not last_w:
        last_w = _LLM_WORKING_ROUTE.get("model", "")
    for cand in [str(primary_model or "").strip(), last_w] + (fetch_available_gemini_models(api_key) if api_key else []) + GEMINI_MODELS:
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


def _post_gemini_once(model: str, api_key: str, payload: dict, auth_mode: str, timeout: float = 14.0) -> str:
    base_url = build_gemini_url(model)
    if auth_mode == "query":
        _, raw = http_post_json(f"{base_url}?key={urllib.parse.quote(api_key)}", payload, headers=_gemini_headers(""), timeout=timeout)
    elif auth_mode == "bearer":
        _, raw = http_post_json(base_url, payload, headers=_gemini_headers(api_key, use_bearer=True), timeout=timeout)
    else:
        _, raw = http_post_json(base_url, payload, headers=_gemini_headers(api_key, use_bearer=False), timeout=timeout)
    return _extract_gemini_text(json.loads(raw.decode("utf-8")))


def test_single_llm_api(mod: str, key: str) -> tuple:
    clean_api_k = sanitize_api_key(key)
    if not clean_api_k:
        return False, "Gemini APIキーが空です。キーを入力してから実行してください。"
    if not _is_valid_gemini_key(clean_api_k):
        return False, f"APIキーの形式が正しくありません（入力値: {clean_api_k[:4]}...({len(clean_api_k)}文字)）。Google AI Studioのキー（AQ.〜 または AIza〜）を入力してください。"
    _LLM_WORKING_ROUTE.update({"key_hash": "", "model": "", "auth_mode": ""})
    try:
        st.session_state["last_working_gemini_model"] = ""
        st.session_state["last_working_gemini_auth"] = ""
    except Exception:
        pass
    candidates = _build_fallback_chain(mod, clean_api_k)
    model_errors = []
    key_preview = f"{clean_api_k[:6]}...{clean_api_k[-4:]} ({len(clean_api_k)}文字)"
    auth_attempts = _get_auth_attempts(clean_api_k)
    payload = {
        "contents": [{"role": "user", "parts": [{"text": "Respond with OK"}]}],
        "generationConfig": {"maxOutputTokens": 256},
        "safetySettings": _gemini_safety_settings()
    }
    kh = hashlib.sha256(clean_api_k.encode()).hexdigest()[:16]
    for idx, m_test in enumerate(candidates):
        for auth_mode, auth_label, _, _ in auth_attempts:
            try:
                txt = _post_gemini_once(m_test, clean_api_k, payload, auth_mode, timeout=12.0)
                _LLM_WORKING_ROUTE.update({"key_hash": kh, "model": m_test, "auth_mode": auth_mode})
                try:
                    st.session_state["last_working_gemini_model"] = m_test
                    st.session_state["last_working_gemini_auth"] = auth_mode
                except Exception:
                    pass
                fb_note = f" (※{mod}から自動フォールバック)" if m_test != mod else ""
                auth_note = f" / 認証方式: {auth_label}" if auth_mode != "x-goog-api-key" else ""
                return True, f"接続成功 [認識キー: {key_preview}] (稼働モデル: {m_test}{fb_note}{auth_note})\n応答: {txt.strip()[:40]}"
            except HttpStatusError as he:
                model_errors.append(f"・{m_test} [{auth_label}]: HTTP {he.code} ({re.sub(r'\\s+', ' ', he.body)[:120] or he.reason})")
                if he.code == 404:
                    break
                if he.code in (400, 401, 403):
                    time.sleep(0.05)
                    continue
                break
            except Exception as e:
                model_errors.append(f"・{m_test} [{auth_label}]: 通信例外 ({str(e)})")
                if auth_mode != "query":
                    time.sleep(0.05)
                    continue
                break
        if idx < len(candidates) - 1:
            time.sleep(0.05)
    return False, f"全候補モデルの接続テストに失敗しました [送信キー: {key_preview}]:\n" + ("\n".join(model_errors) if model_errors else "詳細エラー情報なし")


def call_real_llm_api(sys_p: str, user_p: str, expect_json: bool = False, max_tokens: int = 2048) -> tuple:
    cfg = load_gemini_cfg()
    api_key = sanitize_api_key(cfg.get("api_key", ""))
    sel_mod = cfg.get("model", "gemini-3-flash-preview")
    if not api_key:
        return None, ""

    kh = hashlib.sha256(api_key.encode()).hexdigest()[:16]
    cached_auth = ""
    cached_mod = ""
    try:
        cached_auth = str(st.session_state.get("last_working_gemini_auth", "") or "")
        cached_mod = str(st.session_state.get("last_working_gemini_model", "") or "")
    except Exception:
        pass
    if _LLM_WORKING_ROUTE.get("key_hash") == kh:
        cached_auth = cached_auth or _LLM_WORKING_ROUTE.get("auth_mode", "")
        cached_mod = cached_mod or _LLM_WORKING_ROUTE.get("model", "")

    gen_cfg = {"temperature": 0.85, "maxOutputTokens": int(max_tokens or 2048)}
    if expect_json:
        gen_cfg["responseMimeType"] = "application/json"
    payload = {
        "systemInstruction": {"parts": [{"text": sys_p}]},
        "contents": [{"role": "user", "parts": [{"text": user_p}]}],
        "generationConfig": gen_cfg,
        "safetySettings": _gemini_safety_settings()
    }

    def _record_success(m_ok: str, a_ok: str):
        _LLM_WORKING_ROUTE.update({"key_hash": kh, "model": m_ok, "auth_mode": a_ok})
        try:
            st.session_state["last_working_gemini_model"] = m_ok
            st.session_state["last_working_gemini_auth"] = a_ok
        except Exception:
            pass

    # 1. 既知の成功モデル＆認証方式がキャッシュされていれば1発で実行
    if cached_auth and cached_mod:
        try:
            out_txt = _post_gemini_once(cached_mod, api_key, payload, cached_auth, timeout=14.0)
            if out_txt:
                return out_txt, cached_mod
        except HttpStatusError as he:
            record_system_error("call_real_llm_api:http", he, f"Model: {cached_mod}, Auth: {cached_auth}, Code: {he.code}")
            if he.code == 429:
                # 429クォータ超過時は総当たりせず軽量モデルへ最大1回のみフォールバック
                lite_fb = next((m for m in ("gemini-3.1-flash-lite-preview", "gemini-2.5-flash") if m != cached_mod), "")
                if lite_fb:
                    try:
                        out_fb = _post_gemini_once(lite_fb, api_key, payload, cached_auth, timeout=14.0)
                        if out_fb:
                            return out_fb, lite_fb
                    except Exception as e_fb:
                        record_system_error("call_real_llm_api:429_fb", e_fb, f"Fallback: {lite_fb}")
                return None, ""
            if he.code not in (400, 401, 403, 404):
                return None, ""
        except Exception as e:
            record_system_error("call_real_llm_api", e, f"Model: {cached_mod}, Auth: {cached_auth}")

    # 2. 初回探索（認証方式確定後は総当たりしない）
    candidates = _build_fallback_chain(sel_mod, api_key)
    auth_attempts = _get_auth_attempts(api_key, cached_auth)
    for idx, cand in enumerate(candidates):
        for auth_mode, auth_label, _, _ in auth_attempts:
            try:
                out_txt = _post_gemini_once(cand, api_key, payload, auth_mode, timeout=14.0)
                if out_txt:
                    _record_success(cand, auth_mode)
                    return out_txt, cand
            except HttpStatusError as he:
                record_system_error("call_real_llm_api:http", he, f"Model: {cand}, Auth: {auth_label}, Code: {he.code}")
                if he.code == 429:
                    # 429検知時は軽量モデルへ最大1回だけフォールバックして即終了
                    lite_fb = next((m for m in ("gemini-3.1-flash-lite-preview", "gemini-2.5-flash") if m != cand), "")
                    if lite_fb:
                        try:
                            out_fb = _post_gemini_once(lite_fb, api_key, payload, auth_mode, timeout=14.0)
                            if out_fb:
                                _record_success(lite_fb, auth_mode)
                                return out_fb, lite_fb
                        except Exception as e_fb:
                            record_system_error("call_real_llm_api:429_fb", e_fb, f"Fallback: {lite_fb}")
                    return None, ""
                if he.code == 404:
                    break
                if he.code in (400, 401, 403):
                    time.sleep(0.05)
                    continue
                return None, ""
            except Exception as e:
                record_system_error("call_real_llm_api", e, f"Model: {cand}, Auth: {auth_label}")
                if auth_mode != "query":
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
        raw = f"{h.get('user-agent', '')}|{h.get('accept-language', '')}|{h.get('sec-ch-ua-platform', '')}"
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
# 3. 動的有効数字丸め（PEPE/SHIB/BONK等超低価格コイン完全対応）＆ フォーマット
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
        "atr_sl_mult": 0.45, "sl_min_pct": 0.006, "sl_max_pct": 0.025,
        "rr_mult": 1.8, "tp_min_pct": 0.011, "tp_max_pct": 0.050,
        "lot_mul": 1.35, "w": (1.3, 1.2, 2.4, 0.7, 0.3),
        "dur": "5分足確定後次バー始値約定 → 数時間〜24時間以内完結",
        "beg_title": "現物スキャルピング実戦講座"
    },
    "デイトレード": {
        "pfx": "デイトレード", "tf": "5m", "max_hold_days": 1,
        "atr_sl_mult": 0.75, "sl_min_pct": 0.010, "sl_max_pct": 0.038,
        "rr_mult": 2.0, "tp_min_pct": 0.020, "tp_max_pct": 0.080,
        "lot_mul": 1.25, "w": (1.45, 1.55, 1.30, 1.15, 0.65),
        "dur": "UTC日足切替(JST 9:00)〜当日セッション完結",
        "beg_title": "現物デイトレード実戦講座"
    },
    "スイングトレード": {
        "pfx": "スイングトレード", "tf": "1d", "max_hold_days": 10,
        "atr_sl_mult": 1.5, "sl_min_pct": 0.040, "sl_max_pct": 0.095,
        "atr_tp_mult": 3.2, "tp_min_pct": 0.080, "tp_max_pct": 0.250,
        "lot_mul": 1.0, "w": (1.7, 1.9, 0.9, 2.2, 1.3),
        "dur": "日足押し目確定翌UTC始値約定 → 最大10日保有",
        "beg_title": "現物スイングトレード実戦講座"
    },
    "バイ＆ホールド": {
        "pfx": "バイ＆ホールド", "tf": "1d", "max_hold_days": 20,
        "atr_sl_mult": 2.4, "sl_min_pct": 0.080, "sl_max_pct": 0.180,
        "atr_tp_mult": 5.0, "tp_min_pct": 0.160, "tp_max_pct": 0.450,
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
# 5. リアルデータ取得パイプライン（Keep-Alive Pool + OKX/Bybit/yfinance + 実板深度）
# =========================================================================
@st.cache_data(ttl=120)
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
        raw = http_get_bytes("https://api.alternative.me/fng/?limit=2", timeout=4.0)
        data = json.loads(raw.decode("utf-8"))
        rows = data.get("data") or []
        if rows:
            val = int(rows[0].get("value", 50))
            cls = str(rows[0].get("value_classification", "Neutral"))
            prev_v = int(rows[1].get("value", val)) if len(rows) >= 2 else val
            return {"value": val, "label": cls, "diff": val - prev_v}
    except Exception:
        pass
    return {"value": 50, "label": "Neutral", "diff": 0}


def _http_get_json(url: str, timeout: float = 4.5):
    raw = http_get_bytes(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
            "Accept": "application/json"
        },
        timeout=timeout
    )
    return json.loads(raw.decode("utf-8"))


def _format_deriv_edge(fr_val: float, next_fr: float, oi_usd: float, oi_coins: float, source: str, basis_pct: float = 0.0, oi_chg_4h: float = 0.0) -> dict:
    res = {
        "valid": True,
        "funding_rate_pct": round(fr_val, 4),
        "next_funding_pct": round(next_fr, 4),
        "oi_usd": round(oi_usd, 0),
        "oi_coins": round(oi_coins, 2),
        "basis_pct": round(basis_pct, 3),
        "oi_chg_4h_pct": round(oi_chg_4h, 2),
        "source": source,
        "edge_label": f"⚖️ 需給バランス健全 (FR {fr_val:+.4f}%)",
        "edge_color": "#38bdf8",
        "bias_adj": 0.0,
    }
    if fr_val <= -0.015:
        res["edge_label"] = f"🔥 ショート踏み上げ燃料あり (FR {fr_val:+.4f}% / 現物買い追い風)"
        res["edge_color"] = "#10b981"
        res["bias_adj"] = 0.0045
    elif fr_val >= 0.05:
        res["edge_label"] = f"⚠️ ロング過熱・清算狩り警戒 (FR {fr_val:+.4f}% / 飛びつき厳禁)"
        res["edge_color"] = "#ef4444"
        res["bias_adj"] = -0.0040
    elif fr_val < 0.0:
        res["edge_label"] = f"🟢 売り方偏重・踏み上げ余地 (FR {fr_val:+.4f}%)"
        res["edge_color"] = "#6ee7b7"
        res["bias_adj"] = 0.0020
    return res


@st.cache_data(ttl=60)
def fetch_all_derivatives_bulk() -> dict:
    """1リクエストで全銘柄のFR・OI・ベーシスを一括取得し、OIスナップショット差分から4h変化率も自動算出"""
    raw_items = {}
    with ThreadPoolExecutor(max_workers=2) as ex:
        f_bybit = ex.submit(_http_get_json, "https://api.bybit.com/v5/market/tickers?category=linear", 4.5)
        f_okx = ex.submit(_http_get_json, "https://www.okx.com/api/v5/public/open-interest?instType=SWAP", 4.0)

        try:
            b_data = f_bybit.result()
            for r in ((b_data.get("result") or {}).get("list") or []):
                inst = str(r.get("symbol", ""))
                if not inst.endswith("USDT"):
                    continue
                sym = inst[:-4]
                fr_v = float(r.get("fundingRate") or 0.0) * 100.0
                oi_u = float(r.get("openInterestValue") or 0.0)
                oi_c = float(r.get("openInterest") or 0.0)
                mark_p = float(r.get("markPrice") or 0.0)
                idx_p = float(r.get("indexPrice") or 0.0)
                basis = ((mark_p - idx_p) / idx_p * 100.0) if idx_p > 0 and mark_p > 0 else 0.0
                raw_items[sym] = {
                    "fr": fr_v,
                    "next_fr": fr_v,
                    "oi_usd": oi_u,
                    "oi_coins": oi_c,
                    "source": "Bybit Linear Bulk",
                    "basis": basis,
                }
        except Exception:
            pass

        try:
            o_data = f_okx.result()
            for r in (o_data.get("data") or []):
                inst = str(r.get("instId", ""))
                if not inst.endswith("-USDT-SWAP"):
                    continue
                sym = inst.replace("-USDT-SWAP", "")
                oi_u = float(r.get("oiUsd") or 0.0)
                oi_c = float(r.get("oiCcy") or 0.0)
                if sym not in raw_items:
                    raw_items[sym] = {
                        "fr": 0.0,
                        "next_fr": 0.0,
                        "oi_usd": oi_u,
                        "oi_coins": oi_c,
                        "source": "OKX SWAP Bulk",
                        "basis": 0.0,
                    }
                elif raw_items[sym]["oi_usd"] <= 0 and oi_u > 0:
                    raw_items[sym]["oi_usd"] = oi_u
                    raw_items[sym]["oi_coins"] = oi_c
        except Exception:
            pass

    now_ts = int(time.time())
    oi_chg_map = {}
    try:
        snaps = db_get("crypto_oi_snapshots_v1", [], readonly=True)
        if not isinstance(snaps, list):
            snaps = []
        valid_snaps = [
            sp for sp in snaps
            if isinstance(sp, dict) and (now_ts - int(sp.get("ts", 0))) <= 172800 and isinstance(sp.get("oi"), dict)
        ]

        cur_oi_map = {
            s: round(float(v["oi_usd"]), 0)
            for s, v in raw_items.items()
            if float(v.get("oi_usd", 0.0)) > 0
        }

        if cur_oi_map and (not valid_snaps or (now_ts - int(valid_snaps[-1].get("ts", 0))) >= 1800):
            updated_snaps = list(valid_snaps)
            updated_snaps.append({"ts": now_ts, "oi": cur_oi_map})
            if len(updated_snaps) > 96:
                updated_snaps = updated_snaps[-96:]
            db_set("crypto_oi_snapshots_v1", updated_snaps)
            valid_snaps = updated_snaps

        ref_snap = None
        cands_1_4h = [
            sp for sp in valid_snaps
            if 3600 <= (now_ts - int(sp.get("ts", 0))) <= 16200
        ]
        if cands_1_4h:
            ref_snap = min(cands_1_4h, key=lambda sp: abs((now_ts - int(sp.get("ts", 0))) - 14400))

        if ref_snap and isinstance(ref_snap.get("oi"), dict):
            ref_oi_dict = ref_snap["oi"]
            for s, cur_u in cur_oi_map.items():
                prev_u = float(ref_oi_dict.get(s) or 0.0)
                if prev_u > 0:
                    oi_chg_map[s] = round(((cur_u - prev_u) / prev_u) * 100.0, 2)
    except Exception:
        pass

    bulk = {}
    for sym, info in raw_items.items():
        bulk[sym] = _format_deriv_edge(
            info["fr"],
            info["next_fr"],
            info["oi_usd"],
            info["oi_coins"],
            info["source"],
            basis_pct=info["basis"],
            oi_chg_4h=oi_chg_map.get(sym, 0.0),
        )
    return bulk


@st.cache_data(ttl=30)
def fetch_crypto_derivatives_metrics(sym: str) -> dict:
    s = normalize_symbol(sym)
    res = {
        "valid": False,
        "funding_rate_pct": 0.0,
        "next_funding_pct": 0.0,
        "oi_usd": 0.0,
        "oi_coins": 0.0,
        "basis_pct": 0.0,
        "oi_chg_4h_pct": 0.0,
        "source": "-",
        "edge_label": "FR/OIデータ取得待機",
        "edge_color": "#94a3b8",
        "bias_adj": 0.0,
    }
    inst_okx = f"{s}-USDT-SWAP"
    try:
        with ThreadPoolExecutor(max_workers=2) as ex:
            f_fr = ex.submit(_http_get_json, f"https://www.okx.com/api/v5/public/funding-rate?instId={urllib.parse.quote(inst_okx)}", 3.0)
            f_oi = ex.submit(_http_get_json, f"https://www.okx.com/api/v5/public/open-interest?instType=SWAP&instId={urllib.parse.quote(inst_okx)}", 2.5)
            fr_data = f_fr.result()
            fr_rows = fr_data.get("data") or []
            if fr_rows:
                fr_val = float(fr_rows[0].get("fundingRate") or 0.0) * 100.0
                nfr_val = float(fr_rows[0].get("nextFundingRate") or fr_rows[0].get("fundingRate") or 0.0) * 100.0
                oi_u, oi_c = 0.0, 0.0
                try:
                    oi_data = f_oi.result()
                    oi_rows = oi_data.get("data") or []
                    if oi_rows:
                        oi_u = float(oi_rows[0].get("oiUsd") or 0.0)
                        oi_c = float(oi_rows[0].get("oiCcy") or 0.0)
                except Exception:
                    pass
                res = _format_deriv_edge(fr_val, nfr_val, oi_u, oi_c, "OKX SWAP")
    except Exception:
        pass

    if not res["valid"]:
        try:
            by_sym = f"{s}USDT"
            b_data = _http_get_json(f"https://api.bybit.com/v5/market/tickers?category=linear&symbol={urllib.parse.quote(by_sym)}", 3.0)
            b_rows = ((b_data.get("result") or {}).get("list") or [])
            if b_rows:
                fr_val = float(b_rows[0].get("fundingRate") or 0.0) * 100.0
                oi_val = float(b_rows[0].get("openInterestValue") or 0.0)
                oi_c = float(b_rows[0].get("openInterest") or 0.0)
                mark_p = float(b_rows[0].get("markPrice") or 0.0)
                idx_p = float(b_rows[0].get("indexPrice") or 0.0)
                basis = ((mark_p - idx_p) / idx_p * 100.0) if idx_p > 0 and mark_p > 0 else 0.0
                res = _format_deriv_edge(fr_val, fr_val, oi_val, oi_c, "Bybit Linear", basis_pct=basis)
        except Exception:
            pass

    if res["valid"]:
        try:
            oi_h = _http_get_json(f"https://api.bybit.com/v5/market/open-interest?category=linear&symbol={urllib.parse.quote(s + 'USDT')}&intervalTime=1h&limit=6", 2.5)
            o_list = ((oi_h.get("result") or {}).get("list") or [])
            if len(o_list) >= 5:
                oi_now = float(o_list[0].get("openInterest") or 0.0)
                oi_4h = float(o_list[4].get("openInterest") or 0.0)
                if oi_4h > 0:
                    res["oi_chg_4h_pct"] = round((oi_now - oi_4h) / oi_4h * 100.0, 2)
        except Exception:
            pass
    return res


@st.cache_data(ttl=15)
def fetch_orderbook_depth(sym: str, depth: int = 40) -> dict:
    """現物板の買い壁・売り壁・±1.5%圏内板不均衡率・スプレッドを解析（OKX → Bybit自動フェイルオーバー）"""
    s = normalize_symbol(sym)
    bids, asks, src = [], [], ""
    try:
        d = _http_get_json(f"https://www.okx.com/api/v5/market/books?instId={urllib.parse.quote(s + '-USDT')}&sz={min(int(depth), 100)}", timeout=3.0)
        rows = d.get("data") or []
        if rows:
            bids = [(float(x[0]), float(x[1])) for x in rows[0].get("bids", []) if float(x[0]) > 0 and float(x[1]) > 0]
            asks = [(float(x[0]), float(x[1])) for x in rows[0].get("asks", []) if float(x[0]) > 0 and float(x[1]) > 0]
            src = "OKX Spot Book"
    except Exception:
        pass

    if not bids or not asks:
        try:
            d = _http_get_json(f"https://api.bybit.com/v5/market/orderbook?category=spot&symbol={urllib.parse.quote(s + 'USDT')}&limit={min(int(depth), 50)}", timeout=3.0)
            res_b = d.get("result") or {}
            bids = [(float(x[0]), float(x[1])) for x in res_b.get("b", []) if float(x[0]) > 0 and float(x[1]) > 0]
            asks = [(float(x[0]), float(x[1])) for x in res_b.get("a", []) if float(x[0]) > 0 and float(x[1]) > 0]
            src = "Bybit Spot Book"
        except Exception:
            pass

    if not bids or not asks:
        return {"valid": False}

    mid = (bids[0][0] + asks[0][0]) * 0.5
    if mid <= 0:
        return {"valid": False}

    spread_pct = round(max((asks[0][0] - bids[0][0]) / mid * 100.0, 0.0), 3)
    lo_band, hi_band = mid * 0.985, mid * 1.015
    bid_usd_band = sum(p * q for p, q in bids if p >= lo_band)
    ask_usd_band = sum(p * q for p, q in asks if p <= hi_band)
    tot_band = max(bid_usd_band + ask_usd_band, 1.0)
    imb_pct = round(((bid_usd_band - ask_usd_band) / tot_band) * 100.0, 1)

    best_bid = max(bids, key=lambda x: x[0] * x[1])
    best_ask = max(asks, key=lambda x: x[0] * x[1])

    return {
        "valid": True,
        "source": src,
        "mid_px": round_crypto_px(mid),
        "spread_pct": spread_pct,
        "imbalance_pct": imb_pct,
        "bid_band_usd": round(bid_usd_band, 0),
        "ask_band_usd": round(ask_usd_band, 0),
        "bid_wall_px": round_crypto_px(best_bid[0]),
        "bid_wall_usd": round(best_bid[0] * best_bid[1], 0),
        "ask_wall_px": round_crypto_px(best_ask[0]),
        "ask_wall_usd": round(best_ask[0] * best_ask[1], 0),
    }


def compute_key_levels(df_1d: pd.DataFrame, df_5m: pd.DataFrame, ob: dict = None, liq_zones: list = None, poc_1wk: float = 0.0, asia_high: float = None, asia_low: float = None) -> dict:
    """MTF重要価格帯（前日高安・週足POC・MA25・Asia高安・実板壁・清算帯）の0.8%以内コンフルエンスを抽出"""
    levels = []
    curr_px = 0.0
    if df_5m is not None and not df_5m.empty:
        curr_px = float(df_5m["Close"].iloc[-1])
    elif df_1d is not None and not df_1d.empty:
        curr_px = float(df_1d["Close"].iloc[-1])

    if df_1d is not None and len(df_1d) >= 2:
        levels.append({"name": "前日高値(PDH)", "px": round_crypto_px(float(df_1d["High"].iloc[-2])), "type": "RES"})
        levels.append({"name": "前日安値(PDL)", "px": round_crypto_px(float(df_1d["Low"].iloc[-2])), "type": "SUP"})
        if len(df_1d) >= 25:
            levels.append({"name": "日足MA25", "px": round_crypto_px(float(df_1d["Close"].tail(25).mean())), "type": "PIVOT"})
    if poc_1wk and poc_1wk > 0:
        levels.append({"name": "週足POC", "px": round_crypto_px(poc_1wk), "type": "PIVOT"})
    if asia_high and asia_high > 0:
        levels.append({"name": "Asia高値", "px": round_crypto_px(asia_high), "type": "RES"})
    if asia_low and asia_low > 0:
        levels.append({"name": "Asia安値", "px": round_crypto_px(asia_low), "type": "SUP"})
    if isinstance(ob, dict) and ob.get("valid"):
        if ob.get("bid_wall_px", 0) > 0:
            levels.append({"name": "最強買い壁", "px": round_crypto_px(ob["bid_wall_px"]), "type": "SUP"})
        if ob.get("ask_wall_px", 0) > 0:
            levels.append({"name": "最強売り壁", "px": round_crypto_px(ob["ask_wall_px"]), "type": "RES"})
    for lz in (liq_zones or []):
        mid_z = (float(lz.get("lo", 0)) + float(lz.get("hi", 0))) * 0.5
        if mid_z > 0:
            levels.append({"name": lz.get("name", "清算帯"), "px": round_crypto_px(mid_z), "type": "RES" if lz.get("dir") == "UP" else "SUP"})

    levels = [x for x in levels if x["px"] > 0]
    levels.sort(key=lambda x: x["px"])

    confluences = []
    used = set()
    for i in range(len(levels)):
        if i in used:
            continue
        grp = [levels[i]]
        for j in range(i + 1, len(levels)):
            if abs(levels[j]["px"] - levels[i]["px"]) / max(levels[i]["px"], 1e-12) <= 0.008:
                grp.append(levels[j])
                used.add(j)
        if len(grp) >= 2:
            avg_p = round_crypto_px(float(np.mean([g["px"] for g in grp])))
            side_lbl = "強抵抗帯(RES)" if (curr_px > 0 and avg_p >= curr_px) else "強支持帯(SUP)"
            confluences.append({
                "px": avg_p,
                "side": side_lbl,
                "count": len(grp),
                "label": f"🔥 {side_lbl} {fmt_usdt(avg_p)} ({' + '.join(g['name'] for g in grp)})"
            })
    return {"levels": levels, "confluences": confluences}


def _fetch_okx_ohlcv(sym: str, interval: str, limit: int) -> pd.DataFrame:
    bar_map = {"1m": "1m", "5m": "5m", "15m": "15m", "1h": "1H", "1d": "1Dutc", "1wk": "1Wutc"}
    bar = bar_map.get(interval, "5m")
    inst_id = f"{normalize_symbol(sym)}-USDT"
    all_rows = []
    after_ts = ""
    remain = min(int(limit), 900)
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
    return df


def _fetch_bybit_ohlcv(sym: str, interval: str, limit: int) -> pd.DataFrame:
    bar_map = {"1m": "1", "5m": "5", "15m": "15", "1h": "60", "1d": "D", "1wk": "W"}
    bar = bar_map.get(interval, "5")
    symbol = f"{normalize_symbol(sym)}USDT"
    q = f"category=spot&symbol={urllib.parse.quote(symbol)}&interval={bar}&limit={min(int(limit), 700)}"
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
    df.attrs["source"] = "YahooFinance"
    return df


def fetch_crypto_ohlcv(sym: str, interval: str = "5m", limit: int = 300) -> pd.DataFrame:
    s = normalize_symbol(sym)
    for fn in (
        lambda: _fetch_okx_ohlcv(s, interval, limit),
        lambda: _fetch_bybit_ohlcv(s, interval, limit),
        lambda: _fetch_yf_crypto_ohlcv(s, interval),
    ):
        try:
            df = fn()
            if df is not None and not df.empty and len(df) >= 5:
                return df
        except HttpStatusError as he:
            if he.code == 429:
                continue
        except urllib.error.HTTPError as he:
            if he.code == 429:
                continue
        except Exception:
            continue
    return pd.DataFrame()


@st.cache_data(ttl=15)
def fetch_crypto_5m_cached(sym: str, limit: int = 300) -> pd.DataFrame:
    return fetch_crypto_ohlcv(sym, "5m", min(int(limit), 900))


@st.cache_data(ttl=10)
def fetch_crypto_1m_cached(sym: str, limit: int = 120) -> pd.DataFrame:
    return fetch_crypto_ohlcv(sym, "1m", limit)


@st.cache_data(ttl=90)
def fetch_crypto_15m_cached(sym: str, limit: int = 600) -> pd.DataFrame:
    return fetch_crypto_ohlcv(sym, "15m", limit)


@st.cache_data(ttl=1800)
def fetch_crypto_1d_cached(sym: str, limit: int = 250) -> pd.DataFrame:
    return fetch_crypto_ohlcv(sym, "1d", limit)


@st.cache_data(ttl=7200)
def fetch_crypto_1wk_cached(sym: str, limit: int = 150) -> pd.DataFrame:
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

    pos_kw = ["上昇", "急騰", "最高値", "承認", "流入", "買い", "提携", "採用", "上場", "SURGE", "RALLY", "ATH", "INFLOW", "APPROVAL", "BULL", "LISTING"]
    neg_kw = ["下落", "急落", "ハッキング", "流出", "規制", "訴訟", "暴落", "売り", "清算", "CRASH", "HACK", "OUTFLOW", "SEC", "LAWSUIT", "DROP", "LIQUIDAT"]
    items, seen = [], set()
    now_u = now_utc()

    def _fetch_rss_bytes(u_item):
        u_str, lang_str = u_item
        return lang_str, http_get_bytes(u_str, headers={"User-Agent": "Mozilla/5.0"}, timeout=3.5)

    with ThreadPoolExecutor(max_workers=2) as ex:
        futs = [ex.submit(_fetch_rss_bytes, u) for u in urls]
        for f in futs:
            try:
                lang, raw_xml = f.result()
                for it in ET.fromstring(raw_xml).findall("./channel/item")[:14]:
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
                        "is_breaking": bool(age_h <= 0.5),
                        "impact_score": int(np.clip(64 + (ph + nh) * 5 + (22 if age_h <= 0.5 else (12 if age_h <= 2.0 else 0)), 45, 99)),
                    })
            except Exception:
                continue
    items.sort(key=lambda x: (1 if x["is_breaking"] else 0, x["impact_score"], -x["age_h"]), reverse=True)
    return items[:12]


# =========================================================================
# 6. LAB × DEEP DIVE 銘柄単位の共有データ契約（軽量化＆上書き競合ゼロ設計）
# =========================================================================
def _intel_key(sym: str) -> str:
    return f"crypto_intel:{normalize_symbol(sym)}"


def _slim_lab_item_for_shared(lab_item: dict) -> dict:
    """共有ストレージ保存用に巨大な history_rows / recent_close_60 を除外した軽量コピーを返す"""
    if not isinstance(lab_item, dict):
        return {}
    slim = {k: v for k, v in lab_item.items() if k != "recent_close_60"}
    if isinstance(slim.get("forward_test"), dict):
        slim["forward_test"] = {k: v for k, v in slim["forward_test"].items() if k != "history_rows"}
    return slim


def load_symbol_intel(sym: str) -> dict:
    s = normalize_symbol(sym)
    ss_map = st.session_state.setdefault("crypto_shared_intel", {})
    if s in ss_map and isinstance(ss_map[s], dict):
        return ss_map[s]
    saved = db_get(_intel_key(s), {}, readonly=True)
    if not isinstance(saved, dict):
        saved = {}
    ss_map[s] = saved
    return saved


def sync_lab_to_shared(sym: str, lab_item: dict, council_turns: list = None, persist: bool = True) -> dict:
    s = normalize_symbol(sym)
    cur = dict(load_symbol_intel(s))
    cur["schema_version"] = 4
    cur["symbol"] = s
    cur["lab_full"] = _slim_lab_item_for_shared(lab_item)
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


# =========================================================================
# 7. 暗号資産IPO（公式新規上場・IEO/Launchpoolアナウンス ＆ 上場前・新規上場トラッカー）
# =========================================================================
def _extract_ticker_from_title(title: str) -> str:
    """公式アナウンス・IEOニュースタイトルからティッカー（例: (XYZ) / XYZ/USDT / XYZ/JPY）を安全抽出"""
    exclude = {
        "USDT", "USDC", "USD", "JPY", "EUR", "UTC", "JST", "SPOT", "PERP",
        "APR", "APY", "VIP", "API", "FAQ", "NEW", "LIVE", "IEO", "IDO",
        "DEX", "CEX", "ETH", "BTC", "SOL", "BNB", "OKX", "BYBIT", "APP",
        "GMO", "SBI", "NFT", "DAO", "RWA", "ETF", "SEC", "AIR", "WEB"
    }
    tu = str(title or "").upper()
    for m in re.findall(r"[\(（]([A-Z0-9]{2,10})[\)）]", tu):
        if m not in exclude and not m.isdigit():
            return m
    for m in re.findall(r"\b([A-Z0-9]{2,10})/(?:USDT|USDC|JPY|USD)\b", tu):
        if m not in exclude and not m.isdigit():
            return m
    return ""


@st.cache_data(ttl=180)
def fetch_crypto_ieo_news_feed() -> list:
    """国内取引所IEO（Coincheck/bitFlyer/GMOコイン等）＆ 海外Launchpool/IEO最新ニュースを並列RSSから100%実データ取得"""
    urls = [
        (
            f"https://news.google.com/rss/search?q={urllib.parse.quote('Coincheck IEO OR bitFlyer IEO OR GMOコイン IEO OR bitbank OR SBI VCトレード OR 仮想通貨 新規上場 OR IEO OR ローンチプール when:14d')}&hl=ja&gl=JP&ceid=JP:ja",
            "JP",
        ),
        (
            f"https://news.google.com/rss/search?q={urllib.parse.quote('Binance Launchpool OR OKX Jumpstart OR Bybit Launchpool OR Bitget Launchpool OR Crypto IEO OR New Listing when:7d')}&hl=en-US&gl=US&ceid=US:en",
            "EN",
        ),
    ]

    jp_dom_kw = ["COINCHECK", "コインチェック", "BITFLYER", "ビットフライヤー", "GMO", "BITBANK", "ビットバンク", "SBI", "DMM", "国内", "日本"]
    lp_kw = ["IEO", "LAUNCHPOOL", "LAUNCHPAD", "JUMPSTART", "TOKEN SPLASH", "ローンチプール", "ローンチパッド", "ジャンプスタート", "PRE-MARKET", "プレマーケット"]

    items = []
    seen = set()
    now_u = now_utc()

    def _fetch_rss(u_item):
        u_str, lang_str = u_item
        return lang_str, http_get_bytes(u_str, headers={"User-Agent": "Mozilla/5.0"}, timeout=4.0)

    with ThreadPoolExecutor(max_workers=2) as ex:
        futs = [ex.submit(_fetch_rss, u) for u in urls]
        for f in futs:
            try:
                lang, raw_xml = f.result()
                for it in ET.fromstring(raw_xml).findall("./channel/item")[:18]:
                    title = re.sub(r"\s*-\s*[^-]+$", "", (it.findtext("title") or "").strip())
                    if not title:
                        continue
                    nk = re.sub(r"\W+", "", title.lower())[:28]
                    if nk in seen:
                        continue
                    seen.add(nk)

                    pub_raw = (it.findtext("pubDate") or "").strip()
                    age_h = 24.0
                    pub_jst = "-"
                    try:
                        dt_p = parsedate_to_datetime(pub_raw)
                        if dt_p:
                            if dt_p.tzinfo is None:
                                dt_p = dt_p.replace(tzinfo=UTC)
                            dt_u = dt_p.astimezone(UTC)
                            age_h = max(0.0, (now_u - dt_u).total_seconds() / 3600.0)
                            pub_jst = dt_p.astimezone(JST).strftime("%Y-%m-%d %H:%M JST")
                    except Exception:
                        pass

                    max_age_h = 336.0 if lang == "JP" else 168.0
                    if age_h > max_age_h:
                        continue

                    if age_h < 1.0:
                        age_lbl = f"{max(1, int(round(age_h * 60)))}分前"
                    elif age_h < 48.0:
                        age_lbl = f"{int(round(age_h))}時間前"
                    else:
                        age_lbl = f"{int(age_h // 24)}日前"

                    tu = title.upper()
                    if lang == "JP" and (any(k in tu for k in jp_dom_kw) or "IEO" in tu):
                        cat_lbl, cat_col = "🇯🇵 国内IEO・上場", "#10b981"
                    elif any(k in tu for k in lp_kw):
                        cat_lbl, cat_col = "🚀 海外Launchpool・IEO", "#a855f7"
                    else:
                        cat_lbl, cat_col = "🆕 新規上場ニュース", "#38bdf8"

                    items.append({
                        "id": hashlib.md5(title.encode()).hexdigest()[:8],
                        "title": title,
                        "link": (it.findtext("link") or "").strip(),
                        "source": (it.findtext("source") or ("JP Crypto News" if lang == "JP" else "Global Crypto News")).strip(),
                        "lang": lang,
                        "category": cat_lbl,
                        "color": cat_col,
                        "ticker": _extract_ticker_from_title(title),
                        "age_h": round(age_h, 2),
                        "age_label": age_lbl,
                        "pub_jst": pub_jst,
                        "is_recent": bool(age_h <= 24.0),
                    })
            except Exception:
                continue

    items.sort(key=lambda x: x["age_h"])
    return items[:16]


@st.cache_data(ttl=180)
def fetch_crypto_ipo_announcements() -> list:
    """Bybit公式アナウンスAPI（ja-JP / en-US 並列取得・新規上場・IEO・Launchpool・Pre-Market）を100%実データで取得"""
    items = []
    seen_urls = set()
    seen_titles = set()
    now_ts_ms = int(time.time() * 1000)

    def _fetch_locale(loc: str):
        url = f"https://api.bybit.com/v5/announcements/index?locale={loc}&type=new_crypto&limit=20"
        return loc, _http_get_json(url, timeout=4.5)

    with ThreadPoolExecutor(max_workers=2) as ex:
        futs = [ex.submit(_fetch_locale, loc) for loc in ("ja-JP", "en-US")]
        locale_results = []
        for f in futs:
            try:
                locale_results.append(f.result())
            except Exception:
                continue

    # ja-JP を先に評価して日本語記事を優先し、en-US の固有IEO/Launchpool/Pre-Market記事を補完マージ
    locale_results.sort(key=lambda x: 0 if x[0] == "ja-JP" else 1)

    for locale, data in locale_results:
        rows = ((data.get("result") or {}).get("list") or [])
        for r in rows:
            link = str(r.get("url") or "").strip()
            title = str(r.get("title") or "").strip()
            if not title:
                continue
            if link and link in seen_urls:
                continue
            norm_t = re.sub(r"\W+", "", title.lower())[:30]
            if norm_t and norm_t in seen_titles:
                continue

            tags = [str(t) for t in (r.get("tags") or []) if str(t).strip()]
            tu = (title + " " + " ".join(tags)).upper()
            ticker = _extract_ticker_from_title(title)

            # en-US 側は重複排除しつつ、ティッカー付きまたはIEO/Launchpool/Pre-Market/Spot重要アナウンスを取り込む
            if locale == "en-US":
                is_high_sig = any(
                    k in tu for k in ("LAUNCHPOOL", "LAUNCHPAD", "TOKEN SPLASH", "PRE-MARKET", "SPOT", "NEW LISTING")
                ) or bool(ticker)
                if not is_high_sig:
                    continue

            if link:
                seen_urls.add(link)
            if norm_t:
                seen_titles.add(norm_t)

            ts_ms = int(r.get("dateTimestamp") or r.get("startDateTimestamp") or 0)
            if ts_ms > 0:
                dt_jst = datetime.fromtimestamp(ts_ms / 1000.0, tz=JST)
                pub_jst = dt_jst.strftime("%Y-%m-%d %H:%M JST")
                age_h = max(0.0, (now_ts_ms - ts_ms) / 3_600_000.0)
                if age_h < 1.0:
                    age_lbl = f"{max(1, int(round(age_h * 60)))}分前"
                elif age_h < 48.0:
                    age_lbl = f"{int(round(age_h))}時間前"
                else:
                    age_lbl = f"{int(age_h // 24)}日前"
            else:
                pub_jst = "-"
                age_h = 999.0
                age_lbl = "-"

            if "LAUNCHPOOL" in tu or "LAUNCHPAD" in tu or "TOKEN SPLASH" in tu:
                cat_lbl, cat_col = "🚀 Launchpool / IEO", "#a855f7"
            elif "PRE-MARKET" in tu or "プレマーケット" in title:
                cat_lbl, cat_col = "⏳ Pre-Market上場前", "#f59e0b"
            elif "PERPETUAL" in tu or "無期限" in title:
                cat_lbl, cat_col = "⚡ 先物新規上場", "#38bdf8"
            else:
                cat_lbl, cat_col = "🆕 現物新規上場", "#10b981"

            items.append({
                "title": title,
                "desc": str(r.get("description") or "").strip()[:140],
                "url": link,
                "tags": tags[:4],
                "category": cat_lbl,
                "color": cat_col,
                "ticker": ticker,
                "pub_jst": pub_jst,
                "age_h": round(age_h, 2),
                "age_label": age_lbl,
                "ts_ms": ts_ms,
                "source": f"Bybit公式 ({locale})",
            })

    items.sort(key=lambda x: x["ts_ms"], reverse=True)
    return items[:20]


@st.cache_data(ttl=180)
def fetch_recent_crypto_listings(max_days: int = 90) -> list:
    """OKX公式マスタ(preopen上場前 + live上場済) ＆ Bybit Pre-Market(PreLaunch)から100%実データで取得"""
    stable_exclude = {"USDC", "USDT", "DAI", "FDUSD", "TUSD", "USDE", "EURC", "PYUSD", "USTC", "BUSD", "USDG", "RLUSD"}
    now_ms = int(time.time() * 1000)
    cutoff_ms = now_ms - int(max_days) * 86_400_000

    merged_candidates = {}

    with ThreadPoolExecutor(max_workers=2) as ex:
        f_okx_inst = ex.submit(_http_get_json, "https://www.okx.com/api/v5/public/instruments?instType=SPOT", 5.0)
        f_by_inst = ex.submit(_http_get_json, "https://api.bybit.com/v5/market/instruments-info?category=linear&status=PreLaunch", 4.5)

        try:
            inst_data = f_okx_inst.result()
            for r in (inst_data.get("data") or []):
                if str(r.get("quoteCcy", "")).upper() != "USDT":
                    continue
                st_str = str(r.get("state", "")).lower().strip()
                if st_str not in ("live", "preopen"):
                    continue
                sym = str(r.get("baseCcy", "")).upper().strip()
                if not sym or sym in stable_exclude or len(sym) > 12:
                    continue
                lt_raw = str(r.get("listTime") or "").strip()
                lt_ms = int(lt_raw) if lt_raw.isdigit() else 0

                if st_str == "preopen":
                    if lt_ms > 0 and lt_ms < now_ms - 86_400_000:
                        continue
                    merged_candidates[sym] = {
                        "symbol": sym,
                        "list_ms": lt_ms,
                        "is_pre_listing": True,
                        "exchanges": ["OKX Pre-Open"],
                    }
                else:
                    if lt_ms <= 0 or lt_ms < cutoff_ms:
                        continue
                    merged_candidates[sym] = {
                        "symbol": sym,
                        "list_ms": lt_ms,
                        "is_pre_listing": bool(lt_ms > now_ms),
                        "exchanges": ["OKX Spot"],
                    }
        except Exception:
            pass

        bybit_pre_symbols = set()
        try:
            by_inst = f_by_inst.result()
            for r in ((by_inst.get("result") or {}).get("list") or []):
                if str(r.get("quoteCoin", "")).upper() != "USDT":
                    continue
                sym = str(r.get("baseCoin", "")).upper().strip()
                if not sym or sym in stable_exclude or len(sym) > 12:
                    continue
                bybit_pre_symbols.add(sym)
                lt_raw = str(r.get("launchTime") or "").strip()
                lt_ms = int(lt_raw) if lt_raw.isdigit() else 0
                if sym in merged_candidates:
                    if "Bybit Pre-Market" not in merged_candidates[sym]["exchanges"]:
                        merged_candidates[sym]["exchanges"].append("Bybit Pre-Market")
                    if merged_candidates[sym]["list_ms"] <= 0 and lt_ms > 0:
                        merged_candidates[sym]["list_ms"] = lt_ms
                else:
                    merged_candidates[sym] = {
                        "symbol": sym,
                        "list_ms": lt_ms,
                        "is_pre_listing": True,
                        "exchanges": ["Bybit Pre-Market"],
                    }
        except Exception:
            pass

    if not merged_candidates:
        return []

    pre_list = [v for v in merged_candidates.values() if v["is_pre_listing"]]
    live_list = [v for v in merged_candidates.values() if not v["is_pre_listing"]]

    pre_list.sort(key=lambda x: (0 if x["list_ms"] > 0 else 1, x["list_ms"]))
    live_list.sort(key=lambda x: x["list_ms"], reverse=True)
    target_list = (pre_list + live_list)[:22]

    spot_map = {}
    bybit_linear_map = {}
    with ThreadPoolExecutor(max_workers=3) as ex:
        f_tk = ex.submit(_http_get_json, "https://www.okx.com/api/v5/market/tickers?instType=SPOT", 4.5)
        f_bt = ex.submit(_http_get_json, "https://api.bybit.com/v5/market/tickers?category=linear", 4.5) if bybit_pre_symbols else None
        f_drv = ex.submit(fetch_all_derivatives_bulk)

        try:
            tk_data = f_tk.result()
            for r in (tk_data.get("data") or []):
                inst = str(r.get("instId", ""))
                if not inst.endswith("-USDT"):
                    continue
                s = inst.replace("-USDT", "")
                last_p = float(r.get("last") or 0.0)
                open24 = float(r.get("open24h") or 0.0)
                vol_u = float(r.get("volCcy24h") or 0.0)
                chg_24 = ((last_p - open24) / open24 * 100.0) if open24 > 0 else 0.0
                spot_map[s] = {"last": last_p, "chg_24h": round(chg_24, 2), "vol_usdt": vol_u}
        except Exception:
            pass

        if f_bt is not None:
            try:
                bt_data = f_bt.result()
                for r in ((bt_data.get("result") or {}).get("list") or []):
                    inst = str(r.get("symbol", ""))
                    if not inst.endswith("USDT"):
                        continue
                    s = inst[:-4]
                    if s in bybit_pre_symbols:
                        last_p = float(r.get("lastPrice") or 0.0)
                        chg_24 = float(r.get("price24hPcnt") or 0.0) * 100.0
                        vol_u = float(r.get("turnover24h") or 0.0)
                        bybit_linear_map[s] = {"last": last_p, "chg_24h": round(chg_24, 2), "vol_usdt": vol_u}
            except Exception:
                pass

        bulk_deriv = f_drv.result()

    def _format_countdown(lt_ms: int) -> tuple:
        if lt_ms <= 0:
            return "日時調整中 (TBA)", "⏳ 上場前プレオープン中"
        dt_jst = datetime.fromtimestamp(lt_ms / 1000.0, tz=JST)
        jst_str = dt_jst.strftime("%Y-%m-%d %H:%M")
        rem_sec = int((lt_ms - now_ms) // 1000)
        if rem_sec <= 0:
            return jst_str, "🔥 まもなく取引開始"
        rem_d = rem_sec // 86400
        rem_h = (rem_sec % 86400) // 3600
        rem_m = (rem_sec % 3600) // 60
        if rem_d >= 1:
            return jst_str, f"⏳ 上場まであと{rem_d}日{rem_h}時間"
        if rem_h >= 1:
            return jst_str, f"⏳ 上場まであと{rem_h}時間{rem_m}分"
        return jst_str, f"🔥 まもなく上場（あと{max(1, rem_m)}分）"

    def _enrich_one(entry: dict, idx: int) -> dict:
        sym = entry["symbol"]
        lt_ms = entry["list_ms"]
        is_pre = bool(entry["is_pre_listing"])
        ex_label = " + ".join(entry["exchanges"])

        if is_pre:
            list_jst_str, age_badge = _format_countdown(lt_ms)
            pm = bybit_linear_map.get(sym, {})
            pm_px = float(pm.get("last") or 0.0)
            pm_chg = float(pm.get("chg_24h") or 0.0)
            pm_vol = float(pm.get("vol_usdt") or 0.0)
            return {
                "symbol": sym,
                "is_pre_listing": True,
                "exchanges_label": ex_label,
                "list_ms": lt_ms,
                "list_jst": list_jst_str,
                "days_since": -1,
                "age_badge": age_badge,
                "curr_px": round_crypto_px(pm_px) if pm_px > 0 else 0.0,
                "premarket_px": round_crypto_px(pm_px) if pm_px > 0 else 0.0,
                "chg_24h": pm_chg,
                "vol_usdt": pm_vol,
                "init_open": 0.0,
                "ath_px": 0.0,
                "atl_px": 0.0,
                "since_list_pct": None,
                "ath_dd_pct": None,
                "orderbook": {"valid": False},
                "deriv": bulk_deriv.get(sym) or {"valid": False},
                "phase_lbl": "⏳ 上場前カウントダウン（現物板オープン待機）" if pm_px <= 0 else "⚡ 上場前 Pre-Market 先行取引中",
                "phase_col": "#f59e0b",
            }

        dt_list_jst = datetime.fromtimestamp(lt_ms / 1000.0, tz=JST)
        days_since = max(0, int((now_ms - lt_ms) // 86_400_000))
        hours_since = max(1, int((now_ms - lt_ms) // 3_600_000))

        sp = spot_map.get(sym, {})
        curr_px = float(sp.get("last") or 0.0)
        chg_24h = float(sp.get("chg_24h") or 0.0)
        vol_usdt = float(sp.get("vol_usdt") or 0.0)

        df_1d = fetch_crypto_1d_cached(sym, 95)
        init_open, ath_px, atl_px = 0.0, 0.0, 0.0
        since_list_pct, ath_dd_pct = None, None
        if df_1d is not None and not df_1d.empty:
            init_open = float(df_1d["Open"].iloc[0])
            ath_px = float(df_1d["High"].max())
            atl_px = float(df_1d["Low"].min())
            if curr_px <= 0:
                curr_px = float(df_1d["Close"].iloc[-1])
            if init_open > 0 and curr_px > 0:
                since_list_pct = round((curr_px - init_open) / init_open * 100.0, 2)
            if ath_px > 0 and curr_px > 0:
                ath_dd_pct = round((curr_px - ath_px) / ath_px * 100.0, 2)

        if curr_px <= 0:
            return None

        ob = fetch_orderbook_depth(sym, 40) if idx < 10 else {"valid": False}
        drv = bulk_deriv.get(sym) or {"valid": False}

        if days_since <= 3:
            phase_lbl, phase_col = "🔥 上場初動期 (価格発見・乱高下警戒)", "#f59e0b"
        elif ath_dd_pct is not None and ath_dd_pct <= -45.0:
            phase_lbl, phase_col = "🧊 初期売り一巡・大幅調整圏", "#38bdf8"
        elif since_list_pct is not None and since_list_pct >= 10.0:
            phase_lbl, phase_col = "🚀 初値上抜け・強気価格発見", "#10b981"
        else:
            phase_lbl, phase_col = "⚖️ 上場後レンジ形成期", "#cbd5e1"

        return {
            "symbol": sym,
            "is_pre_listing": False,
            "exchanges_label": ex_label,
            "list_ms": lt_ms,
            "list_jst": dt_list_jst.strftime("%Y-%m-%d %H:%M"),
            "days_since": days_since,
            "age_badge": f"上場{hours_since}時間" if days_since < 1 else f"上場{days_since}日目",
            "curr_px": round_crypto_px(curr_px),
            "premarket_px": 0.0,
            "chg_24h": chg_24h,
            "vol_usdt": vol_usdt,
            "init_open": round_crypto_px(init_open) if init_open > 0 else 0.0,
            "ath_px": round_crypto_px(ath_px) if ath_px > 0 else 0.0,
            "atl_px": round_crypto_px(atl_px) if atl_px > 0 else 0.0,
            "since_list_pct": since_list_pct,
            "ath_dd_pct": ath_dd_pct,
            "orderbook": ob,
            "deriv": drv,
            "phase_lbl": phase_lbl,
            "phase_col": phase_col,
        }

    enriched_pre, enriched_live = [], []
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = [(entry["is_pre_listing"], ex.submit(_enrich_one, entry, i)) for i, entry in enumerate(target_list)]
        for is_pre_flag, f in futs:
            try:
                res = f.result()
                if res:
                    if is_pre_flag:
                        enriched_pre.append(res)
                    else:
                        enriched_live.append(res)
            except Exception:
                continue

    enriched_pre.sort(key=lambda x: (0 if x["list_ms"] > 0 else 1, x["list_ms"]))
    enriched_live.sort(key=lambda x: x["list_ms"], reverse=True)
    return enriched_pre + enriched_live
