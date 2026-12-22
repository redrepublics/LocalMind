import streamlit as st
import streamlit.components.v1 as components
import requests
import json
import base64
import sqlite3
import os
import uuid
import hashlib
import hmac
import secrets
import html
from pathlib import Path
from io import BytesIO
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

# Ollama connection and model defaults are configurable per environment.
# If OLLAMA_URL is not supplied, try common native/Docker addresses.
OLLAMA_URL = os.environ.get("OLLAMA_URL", "").strip().rstrip("/")
DEFAULT_MODEL = os.environ.get("DEFAULT_MODEL", "").strip()
VISION_MODEL = os.environ.get("VISION_MODEL", "").strip()
IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}
MAX_IMAGE_BYTES = 10 * 1024 * 1024  # 10 MB, to limit RAM use on this PC
def load_app_version():
    """Read the displayed application version from VERSION.txt beside app.py."""
    version_file = Path(__file__).resolve().parent / "VERSION.txt"
    try:
        version = version_file.read_text(encoding="utf-8").strip()
        if version:
            return version
    except OSError:
        pass
    return os.environ.get("LOCALMIND_VERSION", "0.0.3")


APP_VERSION = load_app_version()

st.set_page_config(page_title="LocalMind", page_icon="✦", layout="wide")

# Persistent user data lives outside PyInstaller's temporary extraction directory.
DATA_ROOT = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "LocalMind" / "data"
DATA_ROOT.mkdir(parents=True, exist_ok=True)
DB_PATH = DATA_ROOT / "localmind_history.db"
LOGO_PATHS = [
    Path(__file__).resolve().parent / "assets" / "images" / "localmind-logo.png",
    Path(getattr(__import__("sys"), "_MEIPASS", "")) / "assets" / "images" / "localmind-logo.png",
    Path(__file__).resolve().parent / "assets" / "images" / "localmind-logo.webp",
    Path(getattr(__import__("sys"), "_MEIPASS", "")) / "assets" / "images" / "localmind-logo.webp",
]

def now_local():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def format_timestamp(value):
    """Показывает локальные дату и время сообщения."""
    try:
        return datetime.fromisoformat(value).astimezone().strftime("%d.%m.%Y %H:%M:%S")
    except (TypeError, ValueError):
        return value or ""


USERS_FILE = Path(os.environ.get("LOCALMIND_USERS_FILE", Path(__file__).resolve().parent / "users.yaml"))

def read_users():
    """Read the simple users.yaml file without requiring an external YAML package.

    Supported format:
    users:
      - username: "demo"
        password: "demo"
        status: "admin"
    """
    users = {}
    if not USERS_FILE.exists():
        return users

    current = {}
    for raw in USERS_FILE.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or line == "users:":
            continue
        if line.startswith("- "):
            if current:
                username = current.get("username", "")
                status = current.get("status", "")
                if username and status in ("admin", "user") and "password" in current:
                    users[username] = {"password": current["password"], "status": status}
            current = {}
            line = line[2:].strip()
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        key, value = key.strip(), value.strip()
        if key in ("username", "password", "status"):
            if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
                quote = value[0]
                value = value[1:-1]
                if quote == '"':
                    try:
                        value = json.loads('"' + value + '"')
                    except json.JSONDecodeError:
                        pass
            current[key] = value

    if current:
        username = current.get("username", "")
        status = current.get("status", "")
        if username and status in ("admin", "user") and "password" in current:
            users[username] = {"password": current["password"], "status": status}
    return users


def _yaml_quote(value):
    return json.dumps(str(value), ensure_ascii=False)


def write_users(users):
    USERS_FILE.parent.mkdir(parents=True, exist_ok=True)
    lines = ["# LocalMind demo users. Passwords are stored as plain text.", "users:"]
    for username, item in sorted(users.items()):
        lines.extend([
            f"  - username: {_yaml_quote(username)}",
            f"    password: {_yaml_quote(item['password'])}",
            f"    status: {_yaml_quote(item['status'])}",
        ])
    temp = USERS_FILE.with_suffix(".yaml.tmp")
    temp.write_text("\n".join(lines) + "\n", encoding="utf-8")
    temp.replace(USERS_FILE)


def add_user(username, password, status):
    username = username.strip()
    if not username or any(ch in username for ch in "\r\n") or len(username) > 64:
        raise ValueError("Логин должен быть длиной до 64 символов и не содержать переносы строк.")
    if not password:
        raise ValueError("Укажи пароль.")
    if status not in ("admin", "user"):
        raise ValueError("Недопустимая роль.")
    users = read_users()
    if username in users:
        raise ValueError("Пользователь с таким логином уже существует.")
    users[username] = {"password": password, "status": status}
    write_users(users)


def db_connect():
    con = sqlite3.connect(DB_PATH, timeout=30)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    return con

def init_db():
    with db_connect() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS conversations (
            id TEXT PRIMARY KEY, title TEXT NOT NULL,
            created_at TEXT NOT NULL, updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            conversation_id TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
            role TEXT NOT NULL, content TEXT NOT NULL, display TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_messages_conversation ON messages(conversation_id, id);
        CREATE TABLE IF NOT EXISTS cleanup_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT, cleaned_at TEXT NOT NULL, reason TEXT NOT NULL,
            conversations_deleted INTEGER NOT NULL, messages_deleted INTEGER NOT NULL,
            size_before INTEGER NOT NULL, size_after INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS app_settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS user_settings (
            user_id TEXT NOT NULL, key TEXT NOT NULL, value TEXT NOT NULL,
            PRIMARY KEY(user_id, key)
        );
        CREATE TABLE IF NOT EXISTS auth_sessions (
            token_hash TEXT PRIMARY KEY,
            username TEXT NOT NULL,
            expires_at TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_auth_sessions_expiry ON auth_sessions(expires_at);
        """)
        cols = {row["name"] for row in con.execute("PRAGMA table_info(conversations)")}
        if "owner_id" not in cols:
            con.execute("ALTER TABLE conversations ADD COLUMN owner_id TEXT NOT NULL DEFAULT 'legacy'")
        con.execute("CREATE INDEX IF NOT EXISTS idx_conversations_owner ON conversations(owner_id, updated_at DESC)")

AUTH_COOKIE_NAME = "localmind_auth"
AUTH_SESSION_DAYS = 30


def browser_cookie_value():
    """Read the persistent browser cookie supplied by Streamlit's request context."""
    try:
        return st.context.cookies.get(AUTH_COOKIE_NAME, "")
    except Exception:
        return ""


def render_auth_cookie(token, max_age):
    """Set/clear the browser cookie and reload so the next request is authenticated."""
    try:
        forwarded_proto = st.context.headers.get("X-Forwarded-Proto", "")
    except Exception:
        forwarded_proto = ""
    secure = " Secure;" if forwarded_proto.lower() == "https" else ""
    # Token is generated with token_urlsafe and therefore safe to interpolate here.
    components.html(
        f"""<script>
        const cookie = "{AUTH_COOKIE_NAME}={token}; Path=/; Max-Age={int(max_age)}; SameSite=Lax;{secure}";
        window.parent.document.cookie = cookie;
        window.parent.location.reload();
        </script>""",
        height=0,
        width=0,
    )


def create_auth_session(username):
    token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    expires_at = (datetime.now().astimezone() + timedelta(days=AUTH_SESSION_DAYS)).isoformat(timespec="seconds")
    with db_connect() as con:
        con.execute(
            "INSERT INTO auth_sessions(token_hash,username,expires_at,created_at) VALUES(?,?,?,?)",
            (token_hash, username, expires_at, now_local()),
        )
        con.execute("DELETE FROM auth_sessions WHERE expires_at < ?", (now_local(),))
    return token


def validate_auth_session(token, current_users):
    if not token:
        return None
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    with db_connect() as con:
        row = con.execute(
            "SELECT username,expires_at FROM auth_sessions WHERE token_hash=?",
            (token_hash,),
        ).fetchone()
    if not row:
        return None
    try:
        if datetime.fromisoformat(row["expires_at"]) <= datetime.now().astimezone():
            revoke_auth_session(token)
            return None
    except (TypeError, ValueError):
        revoke_auth_session(token)
        return None
    username = row["username"]
    if username not in current_users:
        revoke_auth_session(token)
        return None
    return username


def revoke_auth_session(token):
    if not token:
        return
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    with db_connect() as con:
        con.execute("DELETE FROM auth_sessions WHERE token_hash=?", (token_hash,))


def logout_and_clear():
    token = st.session_state.get("auth_token") or browser_cookie_value()
    revoke_auth_session(token)
    for key in list(st.session_state.keys()):
        del st.session_state[key]
    render_auth_cookie("", 0)
    st.stop()


def setting_get(user_id, key, default):
    with db_connect() as con:
        row = con.execute("SELECT value FROM user_settings WHERE user_id=? AND key=?",
                          (user_id, key)).fetchone()
        if row is None and user_id == "legacy":
            row = con.execute("SELECT value FROM app_settings WHERE key=?", (key,)).fetchone()
    if not row:
        return default
    try:
        return json.loads(row["value"])
    except (ValueError, TypeError):
        return default

def setting_set(user_id, key, value):
    with db_connect() as con:
        con.execute("INSERT INTO user_settings(user_id,key,value) VALUES(?,?,?) "
                    "ON CONFLICT(user_id,key) DO UPDATE SET value=excluded.value",
                    (user_id, key, json.dumps(value, ensure_ascii=False)))

def assign_legacy_data(username):
    with db_connect() as con:
        con.execute("UPDATE conversations SET owner_id=? WHERE owner_id='legacy'", (username,))
        old = con.execute("SELECT key,value FROM app_settings").fetchall()
        for row in old:
            con.execute("INSERT OR IGNORE INTO user_settings(user_id,key,value) VALUES(?,?,?)",
                        (username, row["key"], row["value"]))

def db_size():
    return DB_PATH.stat().st_size if DB_PATH.exists() else 0

def get_models():
    """Discover Ollama and its installed models without assuming a fixed host."""
    global OLLAMA_URL
    candidates = [OLLAMA_URL] if OLLAMA_URL else [
        "http://ollama:11434", "http://host.docker.internal:11434",
        "http://127.0.0.1:11434", "http://localhost:11434",
    ]
    seen = set()
    for base_url in candidates:
        base_url = base_url.rstrip("/")
        if not base_url or base_url in seen:
            continue
        seen.add(base_url)
        try:
            response = requests.get(f"{base_url}/api/tags", timeout=4)
            response.raise_for_status()
            OLLAMA_URL = base_url
            return [item.get("name", "") for item in response.json().get("models", []) if item.get("name")]
        except requests.RequestException:
            continue
    return []

def configured_model(user_id, setting_key, env_value, available_models):
    if not available_models:
        return ""
    requested = setting_get(user_id, setting_key, "") or env_value
    return requested if requested in available_models else available_models[0]

def is_image_file(uploaded_file):
    return bool(uploaded_file and Path(uploaded_file.name).suffix.lower() in IMAGE_EXTENSIONS)

def choose_model(uploaded_file=None):
    return VISION_MODEL if is_image_file(uploaded_file) else DEFAULT_MODEL

def list_conversations(user_id):
    with db_connect() as con:
        return con.execute("SELECT * FROM conversations WHERE owner_id=? ORDER BY updated_at DESC",
                           (user_id,)).fetchall()

def load_messages(conversation_id, user_id):
    with db_connect() as con:
        rows = con.execute("""SELECT m.role,m.content,m.display,m.created_at
            FROM messages m JOIN conversations c ON c.id=m.conversation_id
            WHERE m.conversation_id=? AND c.owner_id=? ORDER BY m.id""",
            (conversation_id, user_id)).fetchall()
    return [dict(row) for row in rows]

def create_conversation(user_id):
    cid = str(uuid.uuid4())
    stamp = now_local()
    with db_connect() as con:
        con.execute("INSERT INTO conversations(id,title,created_at,updated_at,owner_id) VALUES(?,?,?,?,?)",
                    (cid, "Новый диалог", stamp, stamp, user_id))
    return cid

def save_message(cid, user_id, role, content, display):
    stamp = now_local()
    with db_connect() as con:
        owned = con.execute("SELECT 1 FROM conversations WHERE id=? AND owner_id=?", (cid, user_id)).fetchone()
        if not owned:
            raise PermissionError("Нет доступа к этому диалогу.")
        con.execute("INSERT INTO messages(conversation_id,role,content,display,created_at) VALUES(?,?,?,?,?)",
                    (cid, role, content, display, stamp))
        con.execute("UPDATE conversations SET updated_at=? WHERE id=? AND owner_id=?", (stamp, cid, user_id))
        if role == "user":
            count = con.execute("SELECT COUNT(*) FROM messages WHERE conversation_id=?", (cid,)).fetchone()[0]
            if count == 1:
                title = display.strip().replace("\n", " ")[:48] or "Новый диалог"
                con.execute("UPDATE conversations SET title=? WHERE id=? AND owner_id=?", (title, cid, user_id))
    return stamp

def delete_conversation(cid, user_id, reason="Удаление диалога"):
    before = db_size()
    with db_connect() as con:
        exists = con.execute("SELECT 1 FROM conversations WHERE id=? AND owner_id=?", (cid, user_id)).fetchone()
        if not exists:
            return 0, 0
        messages = con.execute("SELECT COUNT(*) FROM messages WHERE conversation_id=?", (cid,)).fetchone()[0]
        con.execute("DELETE FROM conversations WHERE id=? AND owner_id=?", (cid, user_id))
        con.execute("INSERT INTO cleanup_log(cleaned_at,reason,conversations_deleted,messages_deleted,size_before,size_after) "
                    "VALUES(?,?,?,?,?,?)", (now_local(), reason, 1, messages, before, db_size()))
    return 1, messages

def cleanup_old(user_id):
    cutoff = datetime.now().astimezone().date() - timedelta(days=int(st.session_state.retention_days))
    before = db_size()
    with db_connect() as con:
        rows = con.execute("SELECT id,updated_at FROM conversations WHERE owner_id=?", (user_id,)).fetchall()
        ids = []
        for row in rows:
            try:
                if datetime.fromisoformat(row["updated_at"]).astimezone().date() < cutoff:
                    ids.append(row["id"])
            except ValueError:
                continue
        if not ids:
            return 0, 0
        placeholders = ",".join("?" for _ in ids)
        msg_count = con.execute(f"SELECT COUNT(*) FROM messages WHERE conversation_id IN ({placeholders})", ids).fetchone()[0]
        con.execute(f"DELETE FROM conversations WHERE owner_id=? AND id IN ({placeholders})", [user_id, *ids])
        con.execute("INSERT INTO cleanup_log(cleaned_at,reason,conversations_deleted,messages_deleted,size_before,size_after) "
                    "VALUES(?,?,?,?,?,?)", (now_local(), f"Старше {st.session_state.retention_days} календарных дней",
                                             len(ids), msg_count, before, db_size()))
    with db_connect() as con:
        con.execute("VACUUM")
        con.execute("UPDATE cleanup_log SET size_after=? WHERE id=(SELECT MAX(id) FROM cleanup_log)", (db_size(),))
    return len(ids), msg_count

def cleanup_all(user_id):
    before = db_size()
    with db_connect() as con:
        c = con.execute("SELECT COUNT(*) FROM conversations WHERE owner_id=?", (user_id,)).fetchone()[0]
        m = con.execute("SELECT COUNT(*) FROM messages WHERE conversation_id IN "
                        "(SELECT id FROM conversations WHERE owner_id=?)", (user_id,)).fetchone()[0]
        con.execute("DELETE FROM conversations WHERE owner_id=?", (user_id,))
        con.execute("INSERT INTO cleanup_log(cleaned_at,reason,conversations_deleted,messages_deleted,size_before,size_after) "
                    "VALUES(?,?,?,?,?,?)", (now_local(), f"Полная очистка истории пользователя {user_id}", c, m, before, db_size()))
    with db_connect() as con:
        con.execute("VACUUM")
        con.execute("UPDATE cleanup_log SET size_after=? WHERE id=(SELECT MAX(id) FROM cleanup_log)", (db_size(),))
    return c, m

def cleanup_log_rows():
    with db_connect() as con:
        return con.execute("SELECT * FROM cleanup_log ORDER BY id DESC LIMIT 50").fetchall()

def extract_file(uploaded_file):
    name = uploaded_file.name.lower()
    data = uploaded_file.getvalue()
    if name.endswith(".pdf"):
        from pypdf import PdfReader
        return "\n".join(page.extract_text() or "" for page in PdfReader(BytesIO(data)).pages)
    if name.endswith(".docx"):
        from docx import Document
        return "\n".join(p.text for p in Document(BytesIO(data)).paragraphs)
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("cp1251", errors="replace")

def normalize_markdown(value):
    value = value.strip()
    lines = value.splitlines()
    if len(lines) >= 2 and lines[0].strip().lower() in ("```", "```md", "```markdown") and lines[-1].strip() == "```":
        return "\n".join(lines[1:-1]).strip()
    return value

def is_markdown_request(prompt):
    markers = ("markdown", "формат md", "в формате md", "сделай md", "оформи в md", "файл md", "разметке md")
    return any(x in prompt.lower() for x in markers)


init_db()

# Authentication is enforced before any chat/database content is rendered.
users = read_users()
if not users:
    st.title("Первичная настройка LocalMind")
    st.info("Создай первую учётную запись администратора. Данные будут записаны в users.yaml в открытом виде.")
    with st.form("initial_admin_form"):
        first_admin = st.text_input("Логин администратора")
        first_pass = st.text_input("Пароль", type="password")
        first_pass2 = st.text_input("Повтори пароль", type="password")
        create_first = st.form_submit_button("Создать администратора")
    if create_first:
        if first_pass != first_pass2:
            st.error("Пароли не совпадают.")
        else:
            try:
                add_user(first_admin, first_pass, "admin")
                assign_legacy_data(first_admin.strip())
                st.success("Администратор создан. Теперь войди в систему.")
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))
    st.stop()

current_users = read_users()
active_username = st.session_state.get("authenticated_user")
active_token = st.session_state.get("auth_token")

# Recover authentication from the persistent browser cookie after app/container restarts.
if not active_username:
    browser_token = browser_cookie_value()
    restored_username = validate_auth_session(browser_token, current_users)
    if restored_username:
        active_username = restored_username
        active_token = browser_token
        st.session_state.authenticated_user = restored_username
        st.session_state.auth_token = browser_token
        st.session_state.authenticated_role = current_users[restored_username]["status"]

if active_username and active_username not in current_users:
    revoke_auth_session(active_token or browser_cookie_value())
    for key in list(st.session_state.keys()):
        del st.session_state[key]
    active_username = None
    active_token = None

if not active_username:
    st.title("✦ LocalMind")
    st.subheader("Вход в систему")
    with st.form("login_form"):
        login_name = st.text_input("Логин")
        login_password = st.text_input("Пароль", type="password")
        login_submit = st.form_submit_button("Войти", type="primary")
    if login_submit:
        record = read_users().get(login_name.strip())
        if record and hmac.compare_digest(login_password, record["password"]):
            token = create_auth_session(login_name.strip())
            st.session_state.authenticated_user = login_name.strip()
            st.session_state.authenticated_role = record["status"]
            st.session_state.auth_token = token
            st.session_state.active_conversation = None
            render_auth_cookie(token, AUTH_SESSION_DAYS * 24 * 60 * 60)
            st.stop()
        else:
            st.error("Неверный логин или пароль.")
    st.stop()

current_user = active_username
current_role = read_users()[current_user]["status"]
safe_current_user = html.escape(current_user)
st.session_state.authenticated_role = current_role

defaults = {
    "temperature": setting_get(current_user, "temperature", 0.7),
    "max_tokens": setting_get(current_user, "max_tokens", 2048),
    "system_prompt": setting_get(current_user, "system_prompt", "Ты полезный AI-ассистент. Отвечай на русском языке, понятно и по существу."),
    "retention_days": setting_get(current_user, "retention_days", 30),
    "max_db_gb": setting_get(current_user, "max_db_gb", 1.0),
    "cleanup_prompts": setting_get(current_user, "cleanup_prompts", True),
    "active_conversation": None,
    "confirm_cleanup": False,
    "confirm_delete_all": False,
}
for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


st.markdown("""
<style>
/* Main workspace */
.stApp {background:#f2f6fa;color:#24384b}
/* Leave clear space below Streamlit's fixed top toolbar (fullscreen/deploy controls). */
.block-container {padding-top:4.25rem;padding-bottom:1.5rem;max-width:1600px}
h1,h2,h3 {color:#20394a}
[data-testid="stChatMessage"] {
    background:#ffffff;border:1px solid #dce6ef;border-radius:16px;
    padding:15px 18px;box-shadow:0 2px 8px rgba(31,55,78,.045);
    margin:12px 0;width:100%
}
/* Text labels replace the user and assistant avatars. */
[data-testid="stChatMessage"] [data-testid^="chatAvatar"] {
    display:none !important;
}
[data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-assistant"]) {
    background:#eaf8f3;border-color:#b9e3d4;
}
[data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-assistant"]) [data-testid="stChatMessageContent"] {
    margin-left:auto;margin-right:0
}
[data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-user"]) {
    background:#ffffff;border-color:#cbdced
}
.message-label {
    color:#587286;font-size:12px;font-weight:750;
    letter-spacing:.04em;margin:0 0 7px 0;
}
[data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-assistant"]) .message-label {
    color:#087b61;
}
/* Animated status shown only until the first response tokens arrive. */
.lm-thinking {
    display:inline-block;font-size:15px;font-weight:650;
    background:linear-gradient(100deg,#8aa49b 15%,#0b9878 35%,#a7e6d3 50%,#0b9878 65%,#8aa49b 85%);
    background-size:220% auto;background-clip:text;-webkit-background-clip:text;
    color:transparent;-webkit-text-fill-color:transparent;
    animation:lm-shimmer 1.7s linear infinite;
}
@keyframes lm-shimmer {
    to { background-position:220% center; }
}
@media (prefers-reduced-motion: reduce) {
    .lm-thinking { animation:none; }
}

/* Light, high-contrast left panel */
[data-testid="stSidebar"] {background:#e8f0f7;border-right:1px solid #d3e0eb}
[data-testid="stSidebar"] > div:first-child {background:#e8f0f7}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"],
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] p,
[data-testid="stSidebar"] span,
[data-testid="stSidebar"] small,
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] {
    color:#263d52 !important
}
[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3 {color:#18364e !important}
[data-testid="stSidebar"] [data-testid="stImage"] {
    display:flex;justify-content:center;margin:0 auto 10px
}
[data-testid="stSidebar"] [data-testid="stImage"] img {
    max-width:190px;max-height:145px;object-fit:contain
}
[data-testid="stSidebar"] [data-testid="stWidgetLabel"] label {color:#29445b !important}
[data-testid="stSidebar"] input,
[data-testid="stSidebar"] textarea,
[data-testid="stSidebar"] [data-baseweb="select"] > div {
    background:#ffffff !important;color:#20394a !important;
    border-color:#c7d6e3 !important
}
[data-testid="stSidebar"] .stButton button {
    width:100%;border-radius:10px;border:1px solid #c5d6e5;
    background:#ffffff;color:#23445e;font-weight:600
}
[data-testid="stSidebar"] .stButton button:hover {
    border-color:#19a985;color:#087b61;background:#f4fffb
}
.contact-card {
    border-top:1px solid #c4d4e1;margin-top:22px;padding-top:14px;
    font-size:13px;color:#334f65 !important
}
.contact-card a {color:#087f68 !important;text-decoration:none;font-weight:600}
.small-muted {font-size:12px;color:#526b7e !important}

/* Prominent message composer anchored at the bottom of the chat area */
[data-testid="stChatInput"] {
    border:2px solid #8fcdbd !important;border-radius:17px !important;
    background:#ffffff !important;padding:5px !important;
    box-shadow:0 7px 24px rgba(21,111,91,.12) !important
}
[data-testid="stChatInput"] textarea {
    background:#ffffff !important;color:#20394a !important;
    font-size:16px !important;min-height:54px !important
}
[data-testid="stChatInput"] textarea::placeholder {color:#71879a !important;opacity:1}
[data-testid="stChatInput"] button {
    background:#0b9878 !important;color:#ffffff !important;
    border-radius:12px !important
}
[data-testid="stChatInput"]::before {
    content:"ВАШЕ СООБЩЕНИЕ  ·  Enter — отправить";
    display:block;color:#27745f;font-size:11px;font-weight:750;
    letter-spacing:.07em;padding:4px 10px 0
}
[data-testid="stFileUploader"] {
    background:#ffffff;border:1px dashed #a9bdce;border-radius:13px;
    padding:9px 12px;margin-bottom:10px
}
</style>
""", unsafe_allow_html=True)

models = get_models()
DEFAULT_MODEL = configured_model(current_user, "text_model", DEFAULT_MODEL, models)
VISION_MODEL = configured_model(current_user, "vision_model", VISION_MODEL, models)

if "text_model_select" not in st.session_state:
    st.session_state.text_model_select = DEFAULT_MODEL
elif st.session_state.text_model_select not in models:
    st.session_state.text_model_select = DEFAULT_MODEL
if "vision_model_select" not in st.session_state:
    st.session_state.vision_model_select = VISION_MODEL
elif st.session_state.vision_model_select not in models:
    st.session_state.vision_model_select = VISION_MODEL

conversations = list_conversations(current_user)
if st.session_state.active_conversation not in [r["id"] for r in conversations]:
    st.session_state.active_conversation = conversations[0]["id"] if conversations else create_conversation(current_user)
    conversations = list_conversations(current_user)
active_id = st.session_state.active_conversation
messages = load_messages(active_id, current_user)

# LEFT CONTROL PANEL
with st.sidebar:
    logo = next((p for p in LOGO_PATHS if p.is_file()), None)
    if logo:
        st.image(str(logo), use_container_width=True)
    if current_role == "admin":
        with st.expander("👥 Управление пользователями", expanded=False):
            with st.form("add_user_form", clear_on_submit=True):
                new_username = st.text_input("Логин нового пользователя")
                new_password = st.text_input("Пароль", type="password")
                new_role = st.selectbox("Статус", ["user", "admin"])
                add_user_submit = st.form_submit_button("Добавить пользователя")
            if add_user_submit:
                try:
                    add_user(new_username, new_password, new_role)
                    st.success(f"Пользователь {new_username.strip()} создан.")
                    st.rerun()
                except ValueError as exc:
                    st.error(str(exc))
            st.caption("Пользователи из users.yaml:")
            for listed_name, item in read_users().items():
                st.caption(f'• {listed_name} — {item["status"]}')
    st.divider()
    st.markdown("### Ollama")
    if models:
        st.markdown(
            '<div style="font-size:15px;font-weight:700">'
            'Ollama <span style="color:#16a34a;font-weight:900">ON</span></div>',
            unsafe_allow_html=True,
        )
        st.caption(f"Подключение: {OLLAMA_URL}")
        st.selectbox("Модель для текста и документов", models,
                     key="text_model_select")
        st.selectbox("Модель для изображений", models,
                     key="vision_model_select")
        DEFAULT_MODEL = st.session_state.text_model_select
        VISION_MODEL = st.session_state.vision_model_select
        if st.button("Сохранить выбор моделей"):
            setting_set(current_user, "text_model", DEFAULT_MODEL)
            setting_set(current_user, "vision_model", VISION_MODEL)
            st.toast("Выбор моделей сохранён")
    else:
        st.markdown(
            '<div style="font-size:15px;font-weight:700">'
            'Ollama <span style="color:#dc2626;font-weight:900">OFF</span></div>',
            unsafe_allow_html=True,
        )
        st.caption("Сервис недоступен. Проверь Ollama и настройку OLLAMA_URL.")
    st.divider()
    st.markdown("### История чатов")
    if st.button("＋ Новый диалог", use_container_width=True):
        st.session_state.active_conversation = create_conversation(current_user)
        st.rerun()
    conversations = list_conversations(current_user)
    if conversations:
        labels = {r["id"]: f'{r["title"]} · {r["updated_at"][:10]}' for r in conversations}
        selected_id = st.selectbox("Сохранённые диалоги", list(labels), format_func=lambda x: labels[x],
                                   index=list(labels).index(active_id) if active_id in labels else 0,
                                   label_visibility="collapsed")
        if selected_id != active_id:
            st.session_state.active_conversation = selected_id
            st.rerun()
    with st.expander("⚙️ Настройки", expanded=False):
        st.markdown("**Параметры модели**")
        st.text_area("System prompt", key="system_prompt", height=110)
        st.slider("Temperature", 0.0, 2.0, 0.05, key="temperature")
        st.slider("Максимум токенов", 128, 8192, 128, key="max_tokens")
        if st.button("Сохранить настройки модели"):
            for k in ("system_prompt", "temperature", "max_tokens"):
                setting_set(current_user, k, st.session_state[k])
            st.toast("Настройки сохранены")
        st.divider()
        st.markdown("**Хранение истории**")
        st.number_input("Срок хранения до предложения очистки (календарных дней)", min_value=1, max_value=3650, key="retention_days")
        st.number_input("Порог размера базы (ГБ)", min_value=0.1, max_value=100.0, step=0.1, key="max_db_gb")
        st.checkbox("Показывать предложения об очистке", key="cleanup_prompts")
        if st.button("Сохранить настройки истории"):
            for k in ("retention_days", "max_db_gb", "cleanup_prompts"):
                setting_set(current_user, k, st.session_state[k])
            st.toast("Настройки истории сохранены")
        if current_role == "admin":
            st.caption(f"Файл базы: {DB_PATH}")
            st.caption(f"Общий размер базы: {db_size()/1024**3:.3f} ГБ")
        if current_role == "admin":
            st.divider()
            st.markdown("**Журнал очистки (администратор)**")
            logs = cleanup_log_rows()
            if logs:
                for item in logs[:10]:
                    st.caption(f'{item["cleaned_at"]} · {item["reason"]} · диалогов: {item["conversations_deleted"]}, сообщений: {item["messages_deleted"]}')
            else:
                st.caption("Операций очистки пока нет.")
    st.markdown("""
    <div class="contact-card">
      <b>Связаться</b><br>
      <span aria-hidden="true">✈️</span> Telegram: <a href="https://t.me/Gerebiov" target="_blank" rel="noopener noreferrer">@Gerebiov</a><br>
      <span aria-hidden="true">✉️</span> Email: <a href="mailto:zerebevvladislav@gmail.com">zerebevvladislav@gmail.com</a>
    </div>
    """, unsafe_allow_html=True)
    st.markdown(f'<div class="small-muted">LocalMind · v{APP_VERSION}</div>', unsafe_allow_html=True)

# MAIN WORKSPACE: chat on the left, attachments in a dedicated right panel.
chat_col, files_col = st.columns([4.6, 1.25], gap="large")

with files_col:
    st.markdown(
        f'<div style="background:#ffffff;border:1px solid #dce6ef;border-radius:14px;padding:12px 14px;margin-bottom:8px">'
        f'<b>Здравствуйте, {safe_current_user}!</b><br><span style="font-size:12px;color:#71879a">Роль: {current_role}</span></div>',
        unsafe_allow_html=True
    )
    if st.button("Выйти из аккаунта", use_container_width=True, key="greeting_logout"):
        logout_and_clear()
    st.markdown(
        """<div style="background:#ffffff;border:1px solid #dce6ef;border-radius:14px;padding:12px 14px;margin-bottom:8px">
        <div style="font-weight:700;color:#20394a">📎 Вложения</div>
        <div style="font-size:12px;color:#71879a;margin-top:3px">Отдельная панель файлов</div>
        </div>""",
        unsafe_allow_html=True
    )
    st.caption("Файлы для текущего запроса")
    uploaded_file = st.file_uploader(
        "Выбрать файл или изображение",
        type=["txt", "md", "pdf", "docx", "csv", "json", "log", "py", "js",
              "html", "css", "xml", "yaml", "yml", "sql",
              "png", "jpg", "jpeg", "webp", "bmp"],
        label_visibility="collapsed"
    )
    analyze_file_clicked = st.button(
        "Проанализировать вложение",
        use_container_width=True,
        disabled=uploaded_file is None
    )
    if uploaded_file:
        st.success("Вложение готово")
        st.markdown(f"**{uploaded_file.name}**")
        st.caption(f"{uploaded_file.size / 1024:.1f} КБ")
        if is_image_file(uploaded_file):
            st.image(uploaded_file.getvalue(), use_container_width=True)
    else:
        st.info("Пока нет прикреплённых файлов.")

with chat_col:
    header_col, action_col = st.columns([7, 1.5])
    with header_col:
        st.markdown("## Диалог")
        st.caption(f"Модели: {DEFAULT_MODEL or 'не выбрана'} для текста · {VISION_MODEL or 'не выбрана'} для изображений · История сохраняется автоматически")
    with action_col:
        if st.button("🗑 Очистить чат", help="Удалить только текущий диалог"):
            st.session_state.confirm_cleanup = True

    if st.session_state.confirm_cleanup:
        st.warning("Удалить текущий диалог без возможности восстановления?")
        c1, c2 = st.columns(2)
        with c1:
            if st.button("Да, удалить этот чат", type="primary"):
                delete_conversation(active_id, current_user, "Ручное удаление текущего диалога")
                st.session_state.active_conversation = None
                st.session_state.confirm_cleanup = False
                st.rerun()
        with c2:
            if st.button("Отмена"):
                st.session_state.confirm_cleanup = False
                st.rerun()

    # Threshold prompt is advisory only; no automatic deletion.
    if st.session_state.cleanup_prompts:
        old_count = 0
        cutoff = datetime.now().astimezone().date() - timedelta(days=int(st.session_state.retention_days))
        for row in conversations:
            try:
                if datetime.fromisoformat(row["updated_at"]).astimezone().date() < cutoff:
                    old_count += 1
            except ValueError:
                pass
        too_large = db_size() >= float(st.session_state.max_db_gb) * 1024**3
        if old_count or too_large:
            reasons = []
            if old_count:
                reasons.append(f"{old_count} диалог(ов) старше {st.session_state.retention_days} календарных дней")
            if too_large:
                reasons.append(f"размер базы достиг {st.session_state.max_db_gb:g} ГБ")
            st.warning("Можно очистить историю: " + "; ".join(reasons) + ". Автоматически ничего не удаляется.")
            if st.button("Просмотреть и очистить старые диалоги"):
                st.session_state.show_cleanup_review = True
        if st.session_state.get("show_cleanup_review", False):
            st.info(f"Будут удалены только диалоги, к которым не обращались более {st.session_state.retention_days} календарных дней. Журнал очистки останется.")
            a, b = st.columns(2)
            with a:
                if st.button("Подтвердить очистку старых", type="primary"):
                    deleted, msgs = cleanup_old(current_user)
                    st.session_state.show_cleanup_review = False
                    st.success(f"Удалено диалогов: {deleted}, сообщений: {msgs}.")
                    st.rerun()
            with b:
                if st.button("Не сейчас"):
                    st.session_state.show_cleanup_review = False
                    st.rerun()

    # Messages rendered from SQLite
    messages = load_messages(active_id, current_user)
    if messages:
        for idx, message in enumerate(messages):
            with st.chat_message(message["role"], avatar=("🧑‍🚀" if message["role"] == "user" else "🤖")):
                st.markdown(
                    f'<div class="message-label">{safe_current_user}</div>' if message["role"] == "user"
                    else '<div class="message-label">LocalMind</div>',
                    unsafe_allow_html=True,
                )
                st.markdown(message["display"])
                st.caption(format_timestamp(message.get("created_at")))
                if message["role"] == "assistant":
                    st.download_button("📥 Скачать ответ .md", message["display"],
                                       file_name=f"localmind_answer_{idx+1}.md",
                                       mime="text/markdown", key=f"download_{active_id}_{idx}")

# Root-level chat input is pinned to the bottom of the app viewport by Streamlit.
# Keeping it outside chat_col prevents it from moving with the conversation content.
prompt = st.chat_input("Напиши сообщение...")

with chat_col:
    if prompt or (uploaded_file and analyze_file_clicked):
        if not models:
            st.error("Ollama недоступна. Проверь её работу.")
            st.stop()
        image_payload = None
        image_attached = is_image_file(uploaded_file)
        selected_model = choose_model(uploaded_file)

        if selected_model not in models:
            st.error(f"Для этой задачи не найдена модель `{selected_model}`. Установи её через Ollama и повтори запрос.")
            st.stop()

        user_prompt = prompt or (
            "Проанализируй изображение и подробно опиши, что на нём изображено."
            if image_attached else
            "Проанализируй загруженный файл и подробно объясни его содержание."
        )
        display_text = user_prompt
        api_text = user_prompt

        if prompt and is_markdown_request(prompt):
            api_text += ("\n\nФормат ответа: выведи результат как единый Markdown-документ. "
                         "Используй заголовки, списки, таблицы и блоки кода. Не оборачивай весь документ во внешний ```markdown.")

        if uploaded_file:
            try:
                if image_attached:
                    image_bytes = uploaded_file.getvalue()
                    if len(image_bytes) > MAX_IMAGE_BYTES:
                        st.error("Изображение больше 10 МБ. Уменьши его размер и загрузи повторно.")
                        st.stop()
                    image_payload = base64.b64encode(image_bytes).decode("ascii")
                    api_text += f"\n\nПрикреплено изображение: {uploaded_file.name}"
                    display_text += f"\n\n🖼️ **Изображение:** {uploaded_file.name}"
                else:
                    file_text = extract_file(uploaded_file)
                    if not file_text.strip():
                        st.error("В файле не удалось найти текст. Если это скан PDF, сначала преобразуй нужную страницу в изображение.")
                        st.stop()
                    if len(file_text) > 40000:
                        file_text = file_text[:40000]
                        st.warning("Файл большой: использована первая часть (40 000 символов).")
                    api_text += f"\n\nСодержимое файла {uploaded_file.name}:\n```text\n{file_text}\n```"
                    display_text += f"\n\n📎 **Файл:** {uploaded_file.name}"
            except Exception as exc:
                st.error(f"Ошибка чтения вложения: {exc}")
                st.stop()
        user_stamp = save_message(active_id, current_user, "user", api_text, display_text)
        with st.chat_message("user", avatar="🧑‍🚀"):
            st.markdown(f'<div class="message-label">{safe_current_user}</div>', unsafe_allow_html=True)
            st.markdown(display_text)
            st.caption(format_timestamp(user_stamp))
        api_messages = []
        if st.session_state.system_prompt.strip():
            api_messages.append({"role": "system", "content": st.session_state.system_prompt})
        for item in load_messages(active_id, current_user):
            api_messages.append({"role": item["role"], "content": item["content"]})
        if image_payload and api_messages and api_messages[-1]["role"] == "user":
            api_messages[-1]["images"] = [image_payload]
        with st.chat_message("assistant", avatar="🤖"):
            st.markdown('<div class="message-label">LocalMind</div>', unsafe_allow_html=True)
            # Show an animated status immediately; the first streamed tokens replace it.
            answer_slot = st.empty()
            answer_slot.markdown(
                '<div class="lm-thinking">LocalMind думает</div>',
                unsafe_allow_html=True,
            )
            try:
                response = requests.post(
                    f"{OLLAMA_URL}/api/chat",
                    json={"model": selected_model, "messages": api_messages,
                          "options": {"temperature": st.session_state.temperature,
                                      "num_predict": st.session_state.max_tokens},
                          "stream": True},
                    stream=True, timeout=(10, 600)
                )
                response.raise_for_status()
                def generate():
                    for line in response.iter_lines():
                        if line:
                            data = json.loads(line)
                            chunk = data.get("message", {}).get("content", "")
                            if chunk:
                                yield chunk
                answer = normalize_markdown(answer_slot.write_stream(generate()))
                assistant_stamp = save_message(active_id, current_user, "assistant", answer, answer)
                st.caption(format_timestamp(assistant_stamp))
            except requests.exceptions.ConnectionError:
                answer_slot.empty()
                st.error("Не удалось подключиться к Ollama.")
            except requests.exceptions.Timeout:
                answer_slot.empty()
                st.error("Время ожидания ответа истекло.")
            except requests.exceptions.RequestException as exc:
                answer_slot.empty()
                st.error(f"Ошибка Ollama: {exc}")
            except Exception as exc:
                answer_slot.empty()
                st.error(f"Ошибка: {exc}")

    # Export and global history actions at the bottom of the chat column.
    bottom1, bottom2 = st.columns([1, 1])
    with bottom1:
        current_export = load_messages(active_id, current_user)
        if current_export:
            st.download_button("📤 Экспорт текущего диалога (JSON)",
                               json.dumps(current_export, ensure_ascii=False, indent=2),
                               file_name="localmind_chat.json", mime="application/json")
    with bottom2:
        if st.button("⚠️ Очистить всю мою историю"):
            st.session_state.confirm_delete_all = True
    if st.session_state.confirm_delete_all:
        st.error("Это удалит все ваши диалоги и сообщения. Данные других пользователей не затрагиваются.")
        yes, no = st.columns(2)
        with yes:
            if st.button("Подтверждаю полную очистку", type="primary"):
                c, m = cleanup_all(current_user)
                st.session_state.active_conversation = create_conversation(current_user)
                st.session_state.confirm_delete_all = False
                st.success(f"Удалено диалогов: {c}, сообщений: {m}.")
                st.rerun()
        with no:
            if st.button("Отмена полной очистки"):
                st.session_state.confirm_delete_all = False
                st.rerun()

st.markdown('<div style="text-align:center;color:#91a4aa;font-size:12px;padding:16px">LocalMind · Powered by Ollama · Local AI</div>', unsafe_allow_html=True)
