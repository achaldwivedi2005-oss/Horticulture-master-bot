#!/usr/bin/env python3
"""
🌿 HORTICULTURE MASTER PRIME BOT v37.0
Major upgrades:
- Referral / Affiliate system (/invite + start=ref_XXXX + coins reward)
- Force channel join (English) before anything else
- YouTube completely removed
- Boss / ACCESS DENIED mode removed
- Admin contact: @Akash_dwivedii
- Richer MS Word reports + detailed chat leaderboard (Top 10 / Top 20 / All)
- Bot added to group/channel → instant admin notification
- Question Generator – Admin only
- Privacy features (/privacy, /deletedata)
- Coins system, referral leaderboard, welcome messages, many admin controls
- Extra unique features (daily bonus, anti-spam, group privacy toggles, etc.)
- /guestaccess on|off|status (admin guest private-chat switch)
- Sample-based default quiz report card, with report customization retained
- Green answer-key recognition and exports for Word/PDF question banks
- Multi-question DOCX/PDF imports, including optional embedded question images
- Per-quiz attempt history, detailed XLSX exports, and profile report cards
- Question-tag editing and configurable Admin Main Menu / Other buttons
"""

import os
import html
import re
import json
import base64
import time
import asyncio
import random
import math
import copy
import socket
import struct
import hashlib
import hmac
import logging
import datetime
import unicodedata
import sqlite3
import shutil
import zipfile
import uuid
import urllib.request
import urllib.error
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread, Lock, BoundedSemaphore
from io import BytesIO
from collections import deque

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ChatMemberUpdated, ChatMember, ChatPermissions, WebAppInfo, MenuButtonDefault, InputFile, KeyboardButton, ReplyKeyboardMarkup, ReplyKeyboardRemove, MessageEntity
from telegram.error import BadRequest, RetryAfter, Forbidden, NetworkError
from telegram.ext import (
    Application, CommandHandler, MessageHandler, CallbackQueryHandler,
    PollAnswerHandler, ContextTypes, filters, TypeHandler, ApplicationHandlerStop,
    ChatMemberHandler
)
from telegram.request import HTTPXRequest

from question_studio import (
    parse_question_text, extract_pdf_text, extract_docx_text, extract_matching_structure,
    build_generation_prompt, validate_generated_questions, is_duplicate, normalize_sequence_question,
    BulkQuestionEditError, prepare_bulk_question_updates, normalize_practice_question_for_import,
)
from jitendra_series_seed import seed_jitendra_series
from live_quiz_reporting import (
    append_compact_question_bank,
    build_live_quiz_ranking,
    build_live_quiz_document_plan,
    build_live_quiz_unauthenticated_rows,
    build_whatsapp_qr_png,
    build_official_platform_links,
    normalize_word_report_branding,
    promote_unauthenticated_player,
    record_unauthenticated_answer,
    serialize_telegram_entities,
)
from live_quiz_pdf import sync_create_pdf_report

# =========================================================
# 📦 EXTERNAL DEPENDENCIES
# =========================================================
try:
    from PIL import Image, ImageDraw, ImageFont
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

try:
    import pytesseract
    HAS_OCR = HAS_PIL
except ImportError:
    HAS_OCR = False

try:
    import PyPDF2
    HAS_PDF = True
except ImportError:
    HAS_PDF = False

try:
    import docx
    HAS_DOCX = True
except ImportError:
    HAS_DOCX = False

try:
    import reportlab
    HAS_REPORTLAB = True
except ImportError:
    HAS_REPORTLAB = False

try:
    import fitz  # PyMuPDF: preserves text colours when importing PDF answer keys.
    HAS_FITZ = True
except ImportError:
    HAS_FITZ = False

try:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    from openpyxl.chart import BarChart, Reference
    HAS_OPENPYXL = True
except ImportError:
    Workbook = None
    BarChart = Reference = None
    HAS_OPENPYXL = False

try:
    import clamd
    HAS_CLAMD = True
except ImportError:
    HAS_CLAMD = False

try:
    from google import genai
    HAS_GEMINI = True
except ImportError:
    genai = None
    HAS_GEMINI = False

try:
    from cryptography.fernet import Fernet, InvalidToken
    HAS_CRYPTO = True
except ImportError:
    Fernet = None
    InvalidToken = Exception
    HAS_CRYPTO = False

# =========================================================
# 🌿 HORTICULTURE MASTER PRIME BOT v37.0
# =========================================================

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger("HorticultureMasterPrime")
# Telegram HTTP requests include the bot token in their URL; never log those URLs.
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)

# =========================================================
# 🔑 CREDENTIALS & CONFIG
# =========================================================

ADMIN_ID = 5183668353
ADMIN_USERNAME = "Akash_dwivedii"
PRIME_PAYMENT_QR_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "prime_payment_299.png")
PRIME_REGISTRATION_URL = "https://horticulture-master-registration.onrender.com"
PRIME_PAYMENT_AMOUNT = 299          # official admin handle
BOT_TOKEN = os.getenv("BOT_TOKEN", "")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY") or os.getenv("GIMINI_API_KEY", "")  # accept legacy Render typo
MINI_APP_URL = os.getenv("MINI_APP_URL", "https://horticulture-master-miniapp.pages.dev/?v=40.8").strip() or "https://horticulture-master-miniapp.pages.dev/?v=40.8"  # Cloudflare Pages production Mini App

CHANNEL_USERNAME = "@Horticulturemaster"
GROUP_USERNAME = "@horticulturmasterquiz"
CHANNEL_LINK = "https://t.me/Horticulturemaster"
GROUP_LINK = "https://t.me/horticulturmasterquiz"
WHATSAPP_LINK = "https://chat.whatsapp.com/KLNOleZhkCv1AzzI6nhDg0?s=cl&p=a&ilr=0&amv=1"
GOOGLE_SITES = "https://sites.google.com/view/horticulture-master/home/icar-pg/previous-year-question_1"

# Referral reward
REFERRAL_REWARD_COINS = 50
REFERRAL_MIN_QUIZ_TO_REWARD = 1   # friend must play at least 1 quiz
EXTEND_TIME_COST = 10             # coins to extend live question
EXTEND_TIME_SECONDS = 20
STARS_PRIME_COST = 100            # Telegram Stars for 1 month Prime
STARS_GUEST_QUIZ_COST = 100       # Stars for guest to run a quiz

# =========================================================
# 💾 DATABASE & GLOBAL STATE
# =========================================================

RENDER_DISK_PATH = os.getenv("RENDER_DISK_PATH", "/var/data")
if not os.path.isdir(RENDER_DISK_PATH):
    # Local development remains self-contained; mount a Render persistent disk here.
    RENDER_DISK_PATH = os.getenv("DATA_DIR", os.path.dirname(os.path.abspath(__file__)))
os.makedirs(RENDER_DISK_PATH, exist_ok=True)
DB_FILE = os.getenv("DATABASE_PATH", os.path.join(RENDER_DISK_PATH, "horticulture_bot.db"))
LEGACY_DB_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "horticulture_bot.db")
if not os.path.exists(DB_FILE) and os.path.exists(LEGACY_DB_FILE):
    # Reuse an existing v30 database in place instead of starting a blank database.
    DB_FILE = LEGACY_DB_FILE
os.makedirs(os.path.dirname(os.path.abspath(DB_FILE)), exist_ok=True)

# PostgreSQL/Supabase support. SQLite remains available for local development.
DATABASE_URL = (os.getenv("DATABASE_URL") or os.getenv("SUPABASE_DB_URL") or "").strip()
USE_POSTGRES = bool(DATABASE_URL)

class _PostgresCursor:
    def __init__(self, cursor):
        self._cursor = cursor

    def execute(self, statement, params=None):
        sql = str(statement).strip()
        if sql.upper().startswith("PRAGMA "):
            self._cursor.execute("SELECT 1")
            return self
        sql = re.sub(r"\bINTEGER\s+PRIMARY\s+KEY\s+AUTOINCREMENT\b", "BIGSERIAL PRIMARY KEY", sql, flags=re.I)
        sql = re.sub(r"\bBEGIN\s+TRANSACTION\b", "BEGIN", sql, flags=re.I)
        if re.match(r"\s*INSERT\s+OR\s+IGNORE\s+INTO\b", sql, flags=re.I):
            sql = re.sub(r"\bINSERT\s+OR\s+IGNORE\s+INTO\b", "INSERT INTO", sql, count=1, flags=re.I)
            sql = sql.rstrip().rstrip(";") + " ON CONFLICT DO NOTHING"
        else:
            match = re.match(r"\s*INSERT\s+OR\s+REPLACE\s+INTO\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(([^)]+)\)(.*)", sql, flags=re.I | re.S)
            if match:
                table = match.group(1)
                columns = [item.strip().strip('"').strip(chr(96)) for item in match.group(2).split(",")]
                pk_map = {"users":"uid","quizzes":"quiz_id","groups":"gid","active_sessions":"sid","active_polls":"poll_id","premium":"uid","system":"key"}
                pk = pk_map.get(table)
                if not pk or pk not in columns:
                    raise RuntimeError("Unsupported INSERT OR REPLACE table in PostgreSQL adapter: " + table)
                updates = [col for col in columns if col != pk]
                suffix = match.group(3).strip().rstrip(";")
                sql = f"INSERT INTO {table} ({', '.join(columns)}){suffix} ON CONFLICT ({pk}) DO UPDATE SET " + ", ".join(f"{col}=EXCLUDED.{col}" for col in updates)
        sql = re.sub(r"\b(FROM|INTO|UPDATE|JOIN|TABLE IF NOT EXISTS)\s+groups\b", r'\1 "groups"', sql, flags=re.I)
        sql = sql.replace("?", "%s")
        self._cursor.execute(sql, params or ())
        return self

    def __getattr__(self, name):
        return getattr(self._cursor, name)


_POSTGRES_POOL = None
_POSTGRES_POOL_SEMAPHORE = None
_POSTGRES_POOL_LOCK = Lock()


def _get_postgres_pool(timeout=8.0):
    """Create one bounded, thread-safe pool and its matching admission semaphore."""
    global _POSTGRES_POOL, _POSTGRES_POOL_SEMAPHORE
    if _POSTGRES_POOL is None:
        with _POSTGRES_POOL_LOCK:
            if _POSTGRES_POOL is None:
                try:
                    from psycopg2.pool import ThreadedConnectionPool
                    from psycopg2.extras import DictCursor
                except ImportError as exc:
                    raise RuntimeError("Supabase mode requires psycopg2-binary. Install requirements.txt.") from exc
                max_connections = max(2, int(os.getenv("DB_POOL_MAX", "8")))
                _POSTGRES_POOL = ThreadedConnectionPool(
                    minconn=1,
                    maxconn=max_connections,
                    dsn=DATABASE_URL,
                    connect_timeout=max(5, int(timeout)),
                    sslmode="require",
                    cursor_factory=DictCursor,
                    application_name="horticulture-master-prime-v37",
                    keepalives=1,
                    keepalives_idle=30,
                    keepalives_interval=10,
                    keepalives_count=3,
                )
                _POSTGRES_POOL_SEMAPHORE = BoundedSemaphore(max_connections)
    return _POSTGRES_POOL


class _PostgresConnection:
    def __init__(self, connection, pool, semaphore):
        self._connection = connection
        self._pool = pool
        self._semaphore = semaphore
        self._returned = False

    def cursor(self):
        return _PostgresCursor(self._connection.cursor())

    def execute(self, statement, params=None):
        cur = self.cursor()
        cur.execute(statement, params)
        return cur

    def commit(self):
        return self._connection.commit()

    def rollback(self):
        return self._connection.rollback()

    def close(self):
        if self._returned:
            return
        self._returned = True
        try:
            if not self._connection.closed:
                self._connection.rollback()
            self._pool.putconn(self._connection, close=bool(self._connection.closed))
        except Exception:
            try:
                self._pool.putconn(self._connection, close=True)
            except Exception:
                pass
        finally:
            self._semaphore.release()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        try:
            if exc_type is None:
                self._connection.commit()
            else:
                self._connection.rollback()
        finally:
            self.close()
        return False

    def __getattr__(self, name):
        return getattr(self._connection, name)


def connect_database(db_path=None, timeout=20.0):
    if USE_POSTGRES:
        pool = _get_postgres_pool(timeout)
        semaphore = _POSTGRES_POOL_SEMAPHORE
        if not semaphore.acquire(timeout=max(1, int(timeout))):
            raise RuntimeError("Database connection pool is busy; retry the request shortly.")
        try:
            conn = pool.getconn()
            if conn.closed:
                pool.putconn(conn, close=True)
                conn = pool.getconn()
            return _PostgresConnection(conn, pool, semaphore)
        except Exception:
            semaphore.release()
            raise
    return sqlite3.connect(db_path or DB_FILE, timeout=timeout)

ANIMATION_ASSET_DIR = os.path.join(RENDER_DISK_PATH, "animation_assets")
os.makedirs(ANIMATION_ASSET_DIR, exist_ok=True)
AI_KEY_ENCRYPTION_FILE = os.path.join(RENDER_DISK_PATH, "ai_key_encryption.key")
BRANDING_BUNDLE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "branding_assets")
QUESTION_UPLOAD_LIMIT = 3
QUESTION_UPLOAD_WINDOW_SECONDS = 60
QUESTION_UPLOAD_MAX_BYTES = 15 * 1024 * 1024
question_upload_attempts = {}

AI_PROVIDER_PRESETS = {
    "openai": {"label": "OpenAI", "type": "openai", "base_url": "https://api.openai.com/v1", "model": "gpt-4o-mini"},
    "gemini": {"label": "Google Gemini", "type": "gemini", "base_url": "https://generativelanguage.googleapis.com", "model": "gemini-4-hydrogen"},
    "claude": {"label": "Anthropic Claude", "type": "anthropic", "base_url": "https://api.anthropic.com", "model": "claude-3-5-haiku-latest"},
    "grok": {"label": "xAI Grok", "type": "openai", "base_url": "https://api.x.ai/v1", "model": "grok-3-mini"},
    "groq": {"label": "Groq / hosted open models", "type": "openai", "base_url": "https://api.groq.com/openai/v1", "model": "llama-3.3-70b-versatile"},
    "openrouter": {"label": "OpenRouter / free models", "type": "openai", "base_url": "https://openrouter.ai/api/v1", "model": ""},
    "mistral": {"label": "Mistral", "type": "openai", "base_url": "https://api.mistral.ai/openai/v1", "model": "mistral-small-latest"},
    "meta": {"label": "Meta Llama (via OpenRouter)", "type": "openai", "base_url": "https://openrouter.ai/api/v1", "model": ""},
    "manus": {"label": "Manus (configure compatible API endpoint)", "type": "openai", "base_url": "", "model": ""},
    "custom": {"label": "Custom OpenAI-compatible API", "type": "openai", "base_url": "", "model": ""},
}

MAX_QUESTIONS = 1000
SPEED_BONUS_TIME = 5.0
HISTORY_PAGE_SIZE = 10
IST_TZ = datetime.timezone(datetime.timedelta(hours=5, minutes=30))

creation = {}
group_sessions = {}
leaderboard_views = {}
background_report_tasks = set()
quizzes = {}
saved_groups = {}
users_data = {}
banned_users = []
approved_users = []
premium_members = {}
system_data = {
    "service_mode": "public",
    "quiz_days": [],
    "auto_schedules": [],
    "premium_required": True,
    "guest_access_enabled": True,  # /guestaccess on|off — private chat guest switch
    "qr_file_id": None,
    "prime_business_connection_id": None,
    "prime_business_flows": {},
    "gemini_api_key": GEMINI_API_KEY,
    "feat_channel_force": True,
    "feat_revision_mode": True,
    "feat_ms_word_reports": True,
    "feat_auto_scheduler": True,
    "feat_broadcast": True,
    "feat_speed_bonus": True,
    "feat_referral": True,
    "feat_ai_quiz": True,
    "feat_privacy": True,
    "feat_group_welcome": True,
    "feat_extend_time": True,          # users can spend coins to +20s
    "feat_stars_prime": True,          # buy Prime with Telegram Stars
    "feat_guest_stars_quiz": True,     # guest can run quiz after 100 Stars
    "feat_guest_one_free": True,
    "feat_quiz_admin_approval": True,
    "feat_daily_challenge": True,
    "feat_practice_mode": True,
    "feat_revision_pack": True,
    "feat_bookmarks": True,
    "feat_share_groups": True,     # share/run quiz in groups
    "feat_share_channel": True,    # forward reports to channel
    "feat_create_quiz": True,
    "feat_rank": True,
    "feat_profile": True,
    "feat_college": True,
    "feat_stars_packages": True,
    "group_welcome_text": "🌿 Welcome to the group! Use /start in private chat with the bot to access full features.",
    "channel_welcome_text": "📢 Thanks for joining our channel!",
    "default_leaderboard_mode": "top10",
    "gemini_api_keys": [],  # backup keys list
    "daily_challenge_quiz_id": None,
    "quiz_of_day": None,
    "public_menu_buttons": ["daily_challenge", "question_of_day", "question_search", "practice_mode", "show_rank", "show_profile", "student_report_card", "show_invite", "buy_prime_stars", "stars_packages", "public_menu", "channel_link", "group_link", "admin_contact", "private_locked", "mainmenu"],
    "feat_question_of_day": True,
    "feat_ai_tutor": True,
    "ai_assistant": {"active_provider": "", "providers": {}, "public_enabled": False},
    "security_enabled": False,
    "security_mode": "monitor_only",
    "security_group_id": None,
    "security_activation_message": "🛡️ Horticulture Master Prime security monitoring is enabled. Scanner availability is shown in the admin dashboard.",
    "security_deactivation_message": "🛡️ Horticulture Master Prime security monitoring is disabled.",
    "security_stats": {"scanned": 0, "detected": 0, "failed": 0, "quarantined": 0},
    "security_logs": [],
    "security_quarantine": [],
    "quiz_splits": {},
    "pending_split_runs": [],
    "feat_gamification": True,
    "achievement_status": {"first_quiz": True, "100_questions": True, "500_questions": True, "perfect_score": True, "seven_day_streak": True, "thirty_day_streak": True, "quiz_master": True, "prime_scholar": True, "topper": True},
    "level_thresholds": {"Scholar": 100, "Expert": 500, "Master": 1500, "Prime Legend": 3000},
}
active_polls = {}
needs_save = False
bot_message_tracker = {}
bot_username = None          # filled on startup
last_polling_success = 0.0    # last successful Telegram getUpdates response

db_lock = asyncio.Lock()

def get_ai_encryption_box():
    """Build a stable encryption key that survives Render restarts and redeploys.

    Prefer a dedicated AI_KEY_ENCRYPTION_SECRET. BOT_TOKEN is the backwards-
    compatible fallback for existing deployments that cannot mount a disk.
    Never generate an ephemeral key: that would make saved provider keys
    unreadable after a free-instance restart.
    """
    if not HAS_CRYPTO:
        raise RuntimeError("Install cryptography to store provider keys securely.")
    secret = (os.getenv("AI_KEY_ENCRYPTION_SECRET") or os.getenv("BOT_TOKEN") or "").strip()
    if not secret:
        raise RuntimeError("Set BOT_TOKEN or AI_KEY_ENCRYPTION_SECRET before saving provider keys.")
    key = base64.urlsafe_b64encode(hashlib.sha256(
        b"HorticultureMasterPrime:AI-key-encryption:v1:" + secret.encode("utf-8")
    ).digest())
    return Fernet(key)

def encrypt_ai_key(value):
    return get_ai_encryption_box().encrypt(value.encode("utf-8")).decode("ascii")

def decrypt_ai_key(value):
    if not value:
        return ""
    try:
        return get_ai_encryption_box().decrypt(value.encode("ascii")).decode("utf-8")
    except (InvalidToken, ValueError, OSError):
        return ""

def ai_assistant_settings():
    settings = system_data.setdefault("ai_assistant", {})
    settings.setdefault("active_provider", "")
    settings.setdefault("providers", {})
    settings.setdefault("public_enabled", False)
    for provider, preset in AI_PROVIDER_PRESETS.items():
        cfg = settings["providers"].setdefault(provider, {})
        cfg.setdefault("base_url", preset["base_url"])
        cfg.setdefault("model", preset["model"])
        cfg.setdefault("encrypted_key", "")
    return settings

def ai_provider_config(provider=None):
    settings = ai_assistant_settings()
    provider = provider or settings.get("active_provider")
    if provider not in AI_PROVIDER_PRESETS:
        return None
    cfg = settings["providers"][provider]
    return {**AI_PROVIDER_PRESETS[provider], **cfg, "provider": provider}

AI_PROVIDER_ENV_KEYS = {
    "openai": ("OPENAI_API_KEY",),
    "gemini": ("GEMINI_API_KEY", "GIMINI_API_KEY"),
    "claude": ("ANTHROPIC_API_KEY", "CLAUDE_API_KEY"),
    "grok": ("XAI_API_KEY", "GROK_API_KEY"),
    "groq": ("GROQ_API_KEY",),
    "openrouter": ("OPENROUTER_API_KEY",),
    "mistral": ("MISTRAL_API_KEY",),
    "meta": ("OPENROUTER_API_KEY", "META_API_KEY"),
    "manus": ("MANUS_API_KEY",),
    "custom": ("CUSTOM_AI_API_KEY",),
}

def ai_provider_key(provider):
    cfg = ai_provider_config(provider)
    if not cfg:
        return ""
    saved = decrypt_ai_key(cfg.get("encrypted_key", ""))
    if saved:
        return saved
    for env_name in AI_PROVIDER_ENV_KEYS.get(provider, ()):
        value = os.getenv(env_name, "").strip()
        if value:
            return value
    return ""

def ai_provider_for_category(category):
    settings = ai_assistant_settings()
    routes = settings.setdefault("category_providers", {})
    preferred = str(routes.get(str(category or "").strip().lower()) or settings.get("active_provider") or "").strip().lower()
    if preferred in AI_PROVIDER_PRESETS and ai_provider_key(preferred):
        return preferred
    fallback_order = settings.get("fallback_providers", [])
    if not isinstance(fallback_order, list):
        fallback_order = []
    for name in fallback_order + ["gemini", "groq", "openrouter", "mistral", "openai", "claude", "grok", "meta", "manus", "custom"]:
        name = str(name or "").strip().lower()
        if name in AI_PROVIDER_PRESETS and ai_provider_key(name):
            return name
    return ""

def seed_bundled_branding_assets():
    """Copy the four supplied originals to persistent storage once, then keep database paths."""
    global needs_save
    if system_data.get("branding_assets_seeded"): 
        return
    assets = get_document_settings()["assets"]
    supplied = {
        "whatsapp_qr": "whatsapp_qr.png",
        "question_signature": "question_bank_signature.png",
        "report_branding": "report_branding.png",
        "verified_signature": "verified_signature.png",
    }
    target_dir = os.path.join(RENDER_DISK_PATH, "document_assets")
    os.makedirs(target_dir, exist_ok=True)
    for slot, filename in supplied.items():
        source = os.path.join(BRANDING_BUNDLE_DIR, filename)
        if assets.get(slot) or not os.path.isfile(source):
            continue
        target = os.path.join(target_dir, filename)
        if not os.path.isfile(target):
            shutil.copyfile(source, target)
        assets[slot] = target
    system_data["branding_assets_seeded"] = True
    needs_save = True

def _post_json(url, payload, headers):
    request = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=45) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"Provider returned HTTP {exc.code}.") from None
    except urllib.error.URLError:
        raise RuntimeError("Could not connect to the selected AI provider.") from None

def _sync_call_ai_provider_once(provider, prompt, max_chars=3900):
    cfg = ai_provider_config(provider)
    if not cfg:
        raise RuntimeError("Select an AI provider first.")
    api_key = ai_provider_key(provider)
    if not api_key:
        raise RuntimeError("No API key is set for the selected provider.")
    base_url = str(cfg.get("base_url", "")).rstrip("/")
    model = str(cfg.get("model", "")).strip()
    if not model:
        raise RuntimeError("Set a model name for the selected provider.")
    system_prompt = "You are Horticulture Master Assistant, a careful horticulture study assistant. Answer clearly. If uncertain, say so."
    if cfg["type"] == "gemini":
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model=model,
            contents=prompt,
            config={"system_instruction": system_prompt},
        )
        answer = (getattr(response, "text", None) or "").strip()
    elif cfg["type"] == "anthropic":
        data = _post_json(f"{base_url}/v1/messages", {"model": model, "max_tokens": min(16000, max(900, int(max_chars / 3))), "system": system_prompt, "messages": [{"role": "user", "content": prompt}]}, {"Content-Type": "application/json", "x-api-key": api_key, "anthropic-version": "2023-06-01"})
        answer = "\n".join(str(block.get("text", "")) for block in data.get("content", []) if block.get("type") == "text")
    else:
        if not base_url.startswith("https://"):
            raise RuntimeError("Set a secure HTTPS API base URL for this provider.")
        data = _post_json(f"{base_url}/chat/completions", {"model": model, "messages": [{"role": "system", "content": system_prompt}, {"role": "user", "content": prompt}], "temperature": 0.3}, {"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"})
        answer = str(data.get("choices", [{}])[0].get("message", {}).get("content", ""))
    answer = answer.strip()
    if not answer:
        raise RuntimeError("Provider returned an empty answer.")
    return answer[:max(1, int(max_chars))]

def sync_call_ai_provider(provider, prompt, max_chars=3900):
    """Try the selected provider first, then configured/available providers on failure."""
    settings = ai_assistant_settings()
    preferred = str(provider or settings.get("active_provider") or "").strip().lower()
    configured_order = settings.get("fallback_providers", [])
    if not isinstance(configured_order, list):
        configured_order = []
    default_order = ["gemini", "groq", "openrouter", "mistral", "openai", "claude", "grok", "meta", "manus", "custom"]
    candidates = []
    for name in [preferred] + configured_order + default_order:
        name = str(name or "").strip().lower()
        if name in AI_PROVIDER_PRESETS and name not in candidates and ai_provider_key(name):
            candidates.append(name)
    if not candidates:
        raise RuntimeError("No AI provider has a saved or environment API key. Configure at least one provider.")
    failures = []
    for name in candidates:
        cfg = ai_provider_config(name) or {}
        if not str(cfg.get("model", "")).strip() or (not str(cfg.get("base_url", "")).strip() and cfg.get("type") != "gemini"):
            failures.append(f"{name}: model/base URL not configured")
            continue
        try:
            answer = _sync_call_ai_provider_once(name, prompt, max_chars=max_chars)
            if name != preferred:
                logger.warning("AI provider fallback succeeded: requested=%s actual=%s", preferred or "auto", name)
            return answer
        except Exception as exc:
            safe_message = str(exc).replace("\n", " ")[:180]
            logger.warning("AI provider %s failed; trying next configured provider: %s", name, safe_message)
            failures.append(f"{name}: {safe_message}")
    raise RuntimeError("All configured AI providers failed. " + " | ".join(failures[:5]))

async def answer_with_ai(update, prompt):
    global needs_save
    uid = update.effective_user.id
    provider = ai_assistant_settings().get("active_provider")
    if not provider:
        await update.effective_message.reply_text("Horticulture Master Assistant is not configured yet.")
        return
    user = ensure_user(uid, update.effective_user.full_name, update.effective_user.username)
    today = datetime.datetime.now(IST_TZ).date().isoformat()
    usage = user.setdefault("assistant_usage", {"date": today, "count": 0})
    if usage.get("date") != today:
        usage.update({"date": today, "count": 0})
    if uid != ADMIN_ID and int(usage.get("count", 0)) >= 5:
        await update.effective_message.reply_text("Daily assistant limit reached (5 questions). Try again tomorrow.")
        return
    usage["count"] = int(usage.get("count", 0)) + 1
    needs_save = True
    await update.effective_message.reply_text("🌿 Horticulture Master Assistant is thinking…")
    try:
        answer = await asyncio.to_thread(sync_call_ai_provider, provider, prompt)
        await update.effective_message.reply_text(answer)
    except Exception as exc:
        logger.warning("Assistant request failed (%s)", exc.__class__.__name__)
        await update.effective_message.reply_text(str(exc)[:250])

async def init_db():
    logger.info("STARTUP_DB: init_db acquiring lock")
    async with db_lock:
        logger.info("STARTUP_DB: init_db connecting (postgres=%s)", USE_POSTGRES)
        conn = connect_database(DB_FILE, timeout=20.0)
        logger.info("STARTUP_DB: init_db connected")
        c = conn.cursor()
        c.execute("PRAGMA journal_mode=WAL;")
        c.execute("CREATE TABLE IF NOT EXISTS users (uid TEXT PRIMARY KEY, data TEXT)")
        c.execute("CREATE TABLE IF NOT EXISTS quizzes (quiz_id TEXT PRIMARY KEY, data TEXT)")
        c.execute("CREATE TABLE IF NOT EXISTS groups (gid TEXT PRIMARY KEY, data TEXT)")
        c.execute("CREATE TABLE IF NOT EXISTS system (key TEXT PRIMARY KEY, data TEXT)")
        c.execute("CREATE TABLE IF NOT EXISTS active_sessions (sid TEXT PRIMARY KEY, data TEXT)")
        c.execute("CREATE TABLE IF NOT EXISTS active_polls (poll_id TEXT PRIMARY KEY, data TEXT)")
        c.execute("CREATE TABLE IF NOT EXISTS premium (uid TEXT PRIMARY KEY, data TEXT)")
        # Additive v33 schema; no existing tables are renamed, dropped, or reset.
        c.execute("CREATE TABLE IF NOT EXISTS schema_migrations (version INTEGER PRIMARY KEY, applied_at TEXT NOT NULL)")
        # Weekly leaderboard baseline: mock/test-series scores count only from feature launch onward.
        c.execute("INSERT OR IGNORE INTO system(key,data) VALUES(?,?)", ("weekly_leaderboard_start", json.dumps(str(int(time.time())))))
        c.execute("CREATE TABLE IF NOT EXISTS gallery_categories (category_id TEXT PRIMARY KEY, data TEXT NOT NULL)")
        c.execute("CREATE TABLE IF NOT EXISTS gallery_entries (entry_id TEXT PRIMARY KEY, owner_uid TEXT, visibility TEXT NOT NULL DEFAULT 'UNPUBLISHED', status TEXT NOT NULL DEFAULT 'draft', original_path TEXT, framed_path TEXT, data TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL)")
        c.execute("CREATE TABLE IF NOT EXISTS gallery_audit (audit_id INTEGER PRIMARY KEY AUTOINCREMENT, entry_id TEXT, actor_uid TEXT NOT NULL, action TEXT NOT NULL, details TEXT, created_at TEXT NOT NULL)")
        c.execute("CREATE TABLE IF NOT EXISTS gallery_publications (publication_id TEXT PRIMARY KEY, entry_id TEXT NOT NULL, destination TEXT NOT NULL, chat_id TEXT, message_id INTEGER, scheduled_at TEXT, status TEXT NOT NULL, data TEXT NOT NULL, created_at TEXT NOT NULL)")
        c.execute("CREATE TABLE IF NOT EXISTS gallery_consents (consent_id TEXT PRIMARY KEY, entry_id TEXT NOT NULL, subject_uid TEXT NOT NULL, consent_status TEXT NOT NULL, recorded_at TEXT NOT NULL, revoked_at TEXT)")
        c.execute("CREATE TABLE IF NOT EXISTS miniapp_prime_members (uid TEXT PRIMARY KEY, starts_at TEXT NOT NULL, expires_at TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'active')")
        c.execute("CREATE TABLE IF NOT EXISTS miniapp_announcements (announcement_id TEXT PRIMARY KEY, message TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 1, sort_order INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL, updated_at TEXT NOT NULL)")
        c.execute("CREATE TABLE IF NOT EXISTS mock_tests (test_id TEXT PRIMARY KEY, status TEXT NOT NULL DEFAULT 'draft', starts_at TEXT, data TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL)")
        c.execute("CREATE TABLE IF NOT EXISTS mock_attempts (attempt_id TEXT PRIMARY KEY, test_id TEXT NOT NULL, uid TEXT NOT NULL, started_at TEXT NOT NULL, deadline_at TEXT NOT NULL, submitted_at TEXT, status TEXT NOT NULL, answers_json TEXT NOT NULL, result_json TEXT)")
        c.execute("CREATE TABLE IF NOT EXISTS mock_error_bank (error_id TEXT PRIMARY KEY, uid TEXT NOT NULL, test_id TEXT NOT NULL, attempt_id TEXT NOT NULL, question_id TEXT NOT NULL, question_json TEXT NOT NULL, user_answer TEXT, correct_answer TEXT, created_at TEXT NOT NULL)")
        c.execute("CREATE TABLE IF NOT EXISTS mock_bookmarks (bookmark_id TEXT PRIMARY KEY, uid TEXT NOT NULL, question_key TEXT NOT NULL, question_json TEXT NOT NULL, created_at TEXT NOT NULL, UNIQUE(uid, question_key))")
        c.execute("CREATE TABLE IF NOT EXISTS miniapp_presence (uid TEXT PRIMARY KEY, display_name TEXT NOT NULL, username TEXT, last_seen TEXT NOT NULL)")
        c.execute("CREATE TABLE IF NOT EXISTS community_flashcards (card_id TEXT PRIMARY KEY, uid TEXT NOT NULL, display_name TEXT NOT NULL, username TEXT, front TEXT NOT NULL, back TEXT NOT NULL, created_at TEXT NOT NULL)")
        c.execute("CREATE INDEX IF NOT EXISTS idx_community_flashcards_created ON community_flashcards(created_at)")
        c.execute("CREATE TABLE IF NOT EXISTS practice_questions (question_id TEXT PRIMARY KEY, topic TEXT NOT NULL, exam TEXT, year INTEGER, question_type TEXT NOT NULL DEFAULT 'mcq', question_json TEXT NOT NULL, created_at TEXT NOT NULL)")
        c.execute("CREATE TABLE IF NOT EXISTS test_series_category_locks (category TEXT PRIMARY KEY, locked INTEGER NOT NULL DEFAULT 0, updated_at TEXT NOT NULL)")
        c.execute("CREATE INDEX IF NOT EXISTS idx_practice_topic_exam ON practice_questions(topic, exam, year)")
        c.execute("CREATE TABLE IF NOT EXISTS certificates (certificate_id TEXT PRIMARY KEY, uid TEXT NOT NULL, test_id TEXT, status TEXT NOT NULL DEFAULT 'pending', data TEXT NOT NULL, pdf_path TEXT, png_path TEXT, issued_at TEXT)")
        c.execute("CREATE INDEX IF NOT EXISTS idx_gallery_visibility_status ON gallery_entries(visibility, status)")
        c.execute("CREATE INDEX IF NOT EXISTS idx_mock_attempt_user_test ON mock_attempts(uid, test_id)")
        c.execute("CREATE INDEX IF NOT EXISTS idx_mock_attempt_history ON mock_attempts(uid, status, submitted_at)")
        c.execute("CREATE INDEX IF NOT EXISTS idx_mock_attempt_deadline ON mock_attempts(status, deadline_at)")
        c.execute("CREATE INDEX IF NOT EXISTS idx_certificates_uid ON certificates(uid, status)")
        c.execute("INSERT OR IGNORE INTO schema_migrations(version, applied_at) VALUES (33, ?)", (datetime.datetime.now(IST_TZ).isoformat(),))
        practice_visibility_migration = c.execute("SELECT 1 FROM schema_migrations WHERE version=34").fetchone()
        if not practice_visibility_migration:
            c.execute("ALTER TABLE practice_questions ADD COLUMN access_tier TEXT NOT NULL DEFAULT 'premium'")
            c.execute("ALTER TABLE practice_questions ADD COLUMN is_golden INTEGER NOT NULL DEFAULT 0")
            c.execute("UPDATE practice_questions SET access_tier='public' WHERE topic IN (?,?)", ("General Horticulture · Basic horticulture", "General Horticulture · Botany , Genetic , Climate"))
            c.execute("INSERT OR IGNORE INTO schema_migrations(version, applied_at) VALUES (34, ?)", (datetime.datetime.now(IST_TZ).isoformat(),))
        # ICAR JRF PYQ seed library (one-time, idempotent migration).
        pyq_seed_migration = c.execute("SELECT 1 FROM schema_migrations WHERE version=35").fetchone()
        if not pyq_seed_migration:
            seed_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "icar_pyq_seed.json")
            if os.path.isfile(seed_path):
                try:
                    with open(seed_path, "r", encoding="utf-8") as seed_file:
                        seed_bundle = json.load(seed_file)
                    seed_sets = seed_bundle.get("datasets", [])
                    imported_sets = 0
                    for seed_set in seed_sets:
                        topic = str(seed_set.get("topic") or "").strip()[:80]
                        exam = str(seed_set.get("exam") or "ICAR JRF").strip()[:40]
                        year = int(seed_set.get("year") or 0)
                        access_tier = "public" if str(seed_set.get("access_tier") or "premium").lower() == "public" else "premium"
                        if not topic or not 1900 <= year <= 2100:
                            raise ValueError("Invalid ICAR PYQ seed set metadata")
                        slug = re.sub(r"[^A-Za-z0-9]+", "_", topic).strip("_").lower()[:48]
                        base_created = datetime.datetime.now(IST_TZ)
                        for position, source_question in enumerate(seed_set.get("questions", [])):
                            question = str(source_question.get("question") or "").strip()
                            options = source_question.get("options") if isinstance(source_question.get("options"), list) else []
                            correct = source_question.get("correct")
                            if not question or len(options) < 2 or correct is None:
                                continue
                            item = {
                                "question": question,
                                "options": [str(option).strip() for option in options],
                                "correct": correct,
                                "explanation": str(source_question.get("explanation") or "").strip(),
                                "source_question_id": str(source_question.get("source_question_id") or ""),
                                "source_question_number": source_question.get("source_question_number"),
                                "source_title": str(seed_set.get("source_file") or ""),
                                "question_format": str(source_question.get("question_format") or "mcq"),
                                "usage_categories": ["pyq"],
                                "order_index": position,
                            }
                            question_id = "icar_pyq_" + str(year) + "_" + slug + "_" + str(position + 1)
                            created_at = (base_created + datetime.timedelta(microseconds=position)).isoformat()
                            c.execute(
                                "INSERT OR IGNORE INTO practice_questions(question_id,topic,exam,year,question_type,question_json,created_at,access_tier,is_golden) VALUES(?,?,?,?,?,?,?,?,?)",
                                (question_id, topic, exam, year, "mcq", json.dumps(item, ensure_ascii=False), created_at, access_tier, 0),
                            )
                        imported_sets += 1
                    if seed_sets and imported_sets == len(seed_sets):
                        c.execute("INSERT OR IGNORE INTO schema_migrations(version, applied_at) VALUES (35, ?)", (datetime.datetime.now(IST_TZ).isoformat(),))
                        logger.info("ICAR PYQ seed import complete: sets=%s questions=%s", imported_sets, int(seed_bundle.get("total_questions") or 0))
                except Exception:
                    logger.exception("ICAR PYQ seed import failed; migration 35 will retry on next startup")
        # Safely organize My Quiz items without modifying existing Test Series rows.
        # Keep the current Mini Quiz (Mango in this database) as the single exception.
        # Route the other real horticulture quizzes into Mock Tests; PYQs stay separate.
        section_route_migration = c.execute("SELECT 1 FROM schema_migrations WHERE version=36").fetchone()
        if not section_route_migration:
            try:
                quiz_rows = c.execute("SELECT quiz_id,data FROM quizzes").fetchall()
                parsed = []
                mini_candidates = []
                for quiz_row in quiz_rows:
                    quiz_id = str(quiz_row["quiz_id"])
                    try:
                        quiz_data = json.loads(quiz_row["data"] or "{}")
                    except Exception:
                        continue
                    assigned = quiz_data.get("miniapp_assignments")
                    assigned = sorted({str(value) for value in assigned if value in ("test_series", "mini_quiz", "pyq", "mock_test")}) if isinstance(assigned, list) else []
                    created_order = float(quiz_data.get("created") or 0) if str(quiz_data.get("created") or "").replace(".", "", 1).isdigit() else 0.0
                    title = str(quiz_data.get("topic") or quiz_data.get("title") or quiz_data.get("subject") or "").strip()
                    questions = quiz_data.get("questions") if isinstance(quiz_data.get("questions"), list) else []
                    parsed.append((created_order, quiz_id, quiz_data, assigned, title, questions))
                    if "mini_quiz" in assigned and "pyq" not in assigned:
                        mini_candidates.append((created_order, quiz_id))
                mini_candidates.sort(key=lambda item: (item[0], item[1]))
                keep_mini_id = mini_candidates[0][1] if mini_candidates else None
                now = str(int(time.time()))
                moved_count = 0
                kept_mini_count = 0
                pyq_only_count = 0
                skipped_special_count = 0
                for _, quiz_id, quiz_data, assigned, title, raw_questions in parsed:
                    safe_id = re.sub(r"[^A-Za-z0-9_-]", "_", quiz_id)
                    prefix = "quizstudio_" + safe_id + "_"
                    mini_prefix = prefix + "mini_quiz_"
                    if "pyq" in assigned:
                        if "mini_quiz" in assigned:
                            c.execute("DELETE FROM practice_questions WHERE substr(question_id,1,?)=?", (len(mini_prefix), mini_prefix))
                            quiz_data["miniapp_assignments"] = [value for value in assigned if value != "mini_quiz"]
                            c.execute("UPDATE quizzes SET data=? WHERE quiz_id=?", (json.dumps(quiz_data, ensure_ascii=False), quiz_id))
                        pyq_only_count += 1
                        continue
                    if quiz_id == keep_mini_id:
                        kept_mini_count += 1
                        continue
                    normalized_title = re.sub(r"\s+", " ", title).strip().lower()
                    subject = str(quiz_data.get("subject") or "").strip().lower()
                    is_daily = quiz_id.startswith("auto_") or normalized_title == "daily challenge"
                    is_placeholder = normalized_title in ("", ".", "h", "ho", "server 1", "format check")
                    # The source PDF is already imported in the dedicated 2026 ICAR PYQ folder.
                    is_seeded_icar_pyq = normalized_title == "2026" and subject == "icar jrf"
                    if is_daily or is_placeholder or is_seeded_icar_pyq or len(raw_questions) < 10:
                        if "mini_quiz" in assigned:
                            c.execute("DELETE FROM practice_questions WHERE substr(question_id,1,?)=?", (len(mini_prefix), mini_prefix))
                            quiz_data["miniapp_assignments"] = [value for value in assigned if value != "mini_quiz"]
                            c.execute("UPDATE quizzes SET data=? WHERE quiz_id=?", (json.dumps(quiz_data, ensure_ascii=False), quiz_id))
                        skipped_special_count += 1
                        continue
                    new_sections = [value for value in assigned if value != "mini_quiz"]
                    if "mock_test" not in new_sections:
                        new_sections.append("mock_test")
                    new_sections = sorted(set(new_sections))
                    # Remove the old Mini Quiz copy only; the saved quiz source is retained.
                    if "mini_quiz" in assigned:
                        c.execute("DELETE FROM practice_questions WHERE substr(question_id,1,?)=?", (len(mini_prefix), mini_prefix))
                    chunks = [raw_questions[index:index + 50] for index in range(0, len(raw_questions), 50)]
                    category = str(quiz_data.get("subject") or "General Horticulture")
                    if category.strip().lower() in ("fruit science", "fruit science "):
                        category = "Fruit Science"
                    elif category.strip().lower() in ("vegetable science", "vegetables science"):
                        category = "Vegetable Science"
                    elif category.strip().lower() not in ("general horticulture", "horticulture"):
                        category = "General Horticulture"
                    else:
                        category = "General Horticulture"
                    for number, chunk in enumerate(chunks, 1):
                        mapped = []
                        for index, question in enumerate(chunk):
                            if not isinstance(question, dict):
                                continue
                            options = question.get("options") if isinstance(question.get("options"), list) else []
                            correct = question.get("correct", question.get("answer", question.get("answer_key", 0)))
                            if isinstance(correct, str) and len(correct) == 1 and correct.upper() in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
                                correct = ord(correct.upper()) - 65
                            if not isinstance(correct, (int, list)) or not options:
                                continue
                            mapped_question = {
                                "id": str(question.get("id", index)),
                                "question": str(question.get("question") or question.get("text") or ""),
                                "options": options,
                                "correct": correct,
                                "explanation": str(question.get("explanation") or ""),
                            }
                            mapped_question.update({key: question[key] for key in ("photo", "photo_url", "image_url", "image", "matching_rows", "list1_title", "list2_title", "image_index", "source_question_id") if key in question})
                            mapped.append(mapped_question)
                        if not mapped:
                            continue
                        test_id = prefix + "mock_test_s" + str(number)
                        test_data = {
                            "title": title + " · Mock Test · Set " + str(number),
                            "questions": mapped,
                            "duration_minutes": 120,
                            "test_type": "full_mock",
                            "series_category": category,
                            "marking": {"correct": 4, "incorrect": 1},
                            "source_quiz_id": quiz_id,
                            "source_section": "mock_test",
                            "is_locked": False,
                            "prime_only": True,
                            "access_tier": "premium",
                            "batch_number": number,
                        }
                        c.execute(
                            "INSERT INTO mock_tests(test_id,status,data,created_at,updated_at) VALUES(?,?,?,?,?) ON CONFLICT(test_id) DO UPDATE SET status='published',data=excluded.data,updated_at=excluded.updated_at",
                            (test_id, "published", json.dumps(test_data, ensure_ascii=False), now, now),
                        )
                    quiz_data["miniapp_assignments"] = new_sections
                    c.execute("UPDATE quizzes SET data=? WHERE quiz_id=?", (json.dumps(quiz_data, ensure_ascii=False), quiz_id))
                    moved_count += 1
                c.execute("INSERT OR IGNORE INTO schema_migrations(version, applied_at) VALUES (36, ?)", (datetime.datetime.now(IST_TZ).isoformat(),))
                logger.info("MY QUIZ ROUTING MIGRATION complete: moved=%s kept_mini_quiz=%s pyq_only=%s skipped_special=%s", moved_count, kept_mini_count, pyq_only_count, skipped_special_count)
            except Exception:
                logger.exception("MY QUIZ ROUTING MIGRATION failed; version 36 will retry on next startup")
        # Complete My Quiz section placement: one Mini Quiz stays; other valid
        # horticulture quiz sets are published under Mock Tests. Existing
        # standalone Test Series records and the dedicated PYQ seed folders stay intact.
        quiz_routing_v37 = c.execute("SELECT 1 FROM schema_migrations WHERE version=37").fetchone()
        if not quiz_routing_v37:
            try:
                quiz_rows = c.execute("SELECT quiz_id,data FROM quizzes").fetchall()
                parsed = []
                mini_candidates = []
                for quiz_row in quiz_rows:
                    quiz_id = str(quiz_row["quiz_id"])
                    try:
                        quiz_data = json.loads(quiz_row["data"] or "{}")
                    except Exception:
                        continue
                    assigned_value = quiz_data.get("miniapp_assignments")
                    assigned = sorted({str(value) for value in assigned_value if value in ("test_series", "mini_quiz", "pyq", "mock_test")}) if isinstance(assigned_value, list) else []
                    created_raw = str(quiz_data.get("created") or "").strip()
                    try:
                        created_order = float(created_raw) if created_raw else 0.0
                    except (TypeError, ValueError):
                        created_order = 0.0
                    title = str(quiz_data.get("topic") or quiz_data.get("title") or "").strip()
                    questions = quiz_data.get("questions") if isinstance(quiz_data.get("questions"), list) else []
                    parsed.append((created_order, quiz_id, quiz_data, assigned, title, questions))
                    if "mini_quiz" in assigned and "pyq" not in assigned:
                        mini_candidates.append((created_order, quiz_id))
                mini_candidates.sort(key=lambda item: (item[0], item[1]))
                keep_mini_id = mini_candidates[0][1] if mini_candidates else None
                now = str(int(time.time()))
                moved_quizzes = 0
                created_mock_tests = 0
                kept_mini = 0
                skipped_special = 0
                for _, quiz_id, quiz_data, assigned, title, raw_questions in parsed:
                    safe_id = re.sub(r"[^A-Za-z0-9_-]", "_", quiz_id)
                    prefix = "quizstudio_" + safe_id + "_"
                    mini_prefix = prefix + "mini_quiz_"
                    if "pyq" in assigned:
                        if "mini_quiz" in assigned:
                            c.execute("DELETE FROM practice_questions WHERE substr(question_id,1,?)=?", (len(mini_prefix), mini_prefix))
                            quiz_data["miniapp_assignments"] = [value for value in assigned if value != "mini_quiz"]
                            c.execute("UPDATE quizzes SET data=? WHERE quiz_id=?", (json.dumps(quiz_data, ensure_ascii=False), quiz_id))
                        skipped_special += 1
                        continue
                    if quiz_id == keep_mini_id:
                        kept_mini += 1
                        continue
                    normalized_title = re.sub(r"\s+", " ", title).strip().lower()
                    subject = str(quiz_data.get("subject") or "").strip().lower()
                    if (
                        quiz_id.startswith("auto_")
                        or normalized_title == "daily challenge"
                        or normalized_title in ("", ".", "h", "ho", "server 1", "format check")
                        or len(raw_questions) < 10
                        or (normalized_title == "2026" and subject == "icar jrf")
                        or "test_series" in assigned
                    ):
                        if "mini_quiz" in assigned:
                            c.execute("DELETE FROM practice_questions WHERE substr(question_id,1,?)=?", (len(mini_prefix), mini_prefix))
                            quiz_data["miniapp_assignments"] = [value for value in assigned if value != "mini_quiz"]
                            c.execute("UPDATE quizzes SET data=? WHERE quiz_id=?", (json.dumps(quiz_data, ensure_ascii=False), quiz_id))
                        skipped_special += 1
                        continue
                    new_sections = [value for value in assigned if value != "mini_quiz"]
                    if "mock_test" not in new_sections:
                        new_sections.append("mock_test")
                    new_sections = sorted(set(new_sections))
                    if "mini_quiz" in assigned:
                        c.execute("DELETE FROM practice_questions WHERE substr(question_id,1,?)=?", (len(mini_prefix), mini_prefix))
                    category = str(quiz_data.get("subject") or "General Horticulture").strip().lower()
                    if category == "fruit science":
                        category = "Fruit Science"
                    elif category in ("vegetable science", "vegetables science"):
                        category = "Vegetable Science"
                    else:
                        category = "General Horticulture"
                    chunks = [raw_questions[index:index + 50] for index in range(0, len(raw_questions), 50)]
                    made_for_quiz = 0
                    for number, chunk in enumerate(chunks, 1):
                        mapped = []
                        for index, question in enumerate(chunk):
                            if not isinstance(question, dict):
                                continue
                            options = question.get("options") if isinstance(question.get("options"), list) else []
                            correct = question.get("correct", question.get("answer", question.get("answer_key", 0)))
                            if isinstance(correct, str) and len(correct) == 1 and correct.upper() in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
                                correct = ord(correct.upper()) - 65
                            if not isinstance(correct, (int, list)) or not options:
                                continue
                            mapped_question = {
                                "id": str(question.get("id", index)),
                                "question": str(question.get("question") or question.get("text") or ""),
                                "options": options,
                                "correct": correct,
                                "explanation": str(question.get("explanation") or ""),
                            }
                            mapped_question.update({key: question[key] for key in ("photo", "photo_url", "image_url", "image", "matching_rows", "list1_title", "list2_title", "image_index", "source_question_id") if key in question})
                            mapped.append(mapped_question)
                        if not mapped:
                            continue
                        test_id = prefix + "mock_test_s" + str(number)
                        test_data = {
                            "title": title + " · Mock Test · Set " + str(number),
                            "questions": mapped,
                            "duration_minutes": 120,
                            "test_type": "full_mock",
                            "series_category": category,
                            "marking": {"correct": 4, "incorrect": 1},
                            "source_quiz_id": quiz_id,
                            "source_section": "mock_test",
                            "is_locked": False,
                            "prime_only": True,
                            "access_tier": "premium",
                            "batch_number": number,
                        }
                        c.execute(
                            "INSERT INTO mock_tests(test_id,status,data,created_at,updated_at) VALUES(?,?,?,?,?) ON CONFLICT(test_id) DO UPDATE SET status='published',data=excluded.data,updated_at=excluded.updated_at",
                            (test_id, "published", json.dumps(test_data, ensure_ascii=False), now, now),
                        )
                        made_for_quiz += 1
                    quiz_data["miniapp_assignments"] = new_sections
                    c.execute("UPDATE quizzes SET data=? WHERE quiz_id=?", (json.dumps(quiz_data, ensure_ascii=False), quiz_id))
                    moved_quizzes += 1
                    created_mock_tests += made_for_quiz
                c.execute("INSERT OR IGNORE INTO schema_migrations(version, applied_at) VALUES (37, ?)", (datetime.datetime.now(IST_TZ).isoformat(),))
                logger.info("MY QUIZ ROUTING MIGRATION v37 complete: moved_quizzes=%s created_mock_test_sets=%s kept_mini_quiz=%s skipped_special=%s", moved_quizzes, created_mock_tests, kept_mini, skipped_special)
            except Exception:
                logger.exception("MY QUIZ ROUTING MIGRATION v37 failed; version 37 will retry on next startup")
        # Permanently retire the legacy 100-question Pomegranate Mini Quiz.
        # The previous v36/v37 routing migrations intentionally kept one saved
        # Mini Quiz source; deleting only its practice rows was insufficient,
        # because a future assignment/import could recreate those rows.
        pomegranate_mini_cleanup_v40 = c.execute("SELECT 1 FROM schema_migrations WHERE version=40").fetchone()
        if not pomegranate_mini_cleanup_v40:
            try:
                quiz_rows = c.execute("SELECT quiz_id,data FROM quizzes").fetchall()
                removed_sources = 0
                removed_questions = 0
                mini_source_diagnostics = []
                for quiz_row in quiz_rows:
                    quiz_id = str(quiz_row["quiz_id"])
                    try:
                        quiz_data = json.loads(quiz_row["data"] or "{}")
                    except Exception:
                        continue
                    assigned_value = quiz_data.get("miniapp_assignments")
                    assigned = sorted({str(value) for value in assigned_value if value in ("test_series", "mini_quiz", "pyq", "mock_test")}) if isinstance(assigned_value, list) else []
                    if "mini_quiz" not in assigned:
                        continue
                    raw_questions = quiz_data.get("questions") if isinstance(quiz_data.get("questions"), list) else []
                    mini_source_diagnostics.append({
                        "quiz_id": quiz_id[:80],
                        "topic": str(quiz_data.get("topic") or "")[:100],
                        "title": str(quiz_data.get("title") or quiz_data.get("quiz_title") or "")[:100],
                        "subject": str(quiz_data.get("subject") or "")[:80],
                        "question_count": len(raw_questions),
                        "first_question": str((raw_questions[0] or {}).get("question") or (raw_questions[0] or {}).get("text") or "")[:140] if raw_questions and isinstance(raw_questions[0], dict) else "",
                    })
                    if len(raw_questions) != 100:
                        continue
                    # Match the quiz identity/metadata, not question text, so
                    # unrelated Pomology sets that mention pomegranate survive.
                    identity_fields = (
                        quiz_data.get("topic"),
                        quiz_data.get("title"),
                        quiz_data.get("subject"),
                        quiz_data.get("crop"),
                        quiz_data.get("quiz_title"),
                        quiz_data.get("quiz_name"),
                        quiz_data.get("name"),
                        quiz_data.get("category"),
                        quiz_data.get("crop_name"),
                        quiz_data.get("source_title"),
                        quiz_data.get("book_title"),
                        quiz_id,
                    )
                    identity = " ".join(str(value or "") for value in identity_fields).lower()
                    if not re.search(r"\bpomegranate\b", identity):
                        continue
                    safe_id = re.sub(r"[^A-Za-z0-9_-]", "_", quiz_id)
                    mini_prefix = "quizstudio_" + safe_id + "_mini_quiz_"
                    deleted = c.execute(
                        "DELETE FROM practice_questions WHERE substr(question_id,1,?)=?",
                        (len(mini_prefix), mini_prefix),
                    )
                    removed_questions += max(0, int(getattr(deleted, "rowcount", 0) or 0))
                    quiz_data["miniapp_assignments"] = [value for value in assigned if value != "mini_quiz"]
                    c.execute(
                        "UPDATE quizzes SET data=? WHERE quiz_id=?",
                        (json.dumps(quiz_data, ensure_ascii=False), quiz_id),
                    )
                    removed_sources += 1
                c.execute(
                    "INSERT OR IGNORE INTO schema_migrations(version, applied_at) VALUES (40, ?)",
                    (datetime.datetime.now(IST_TZ).isoformat(),),
                )
                logger.info(
                    "POMEGRANATE MINI QUIZ CLEANUP v40 complete: retired_sources=%s removed_question_rows=%s mini_quiz_sources=%s",
                    removed_sources,
                    removed_questions,
                    json.dumps(mini_source_diagnostics, ensure_ascii=False)[:4000],
                )
            except Exception:
                logger.exception("POMEGRANATE MINI QUIZ CLEANUP v40 failed; version 38 will retry on next startup")
        # Keep the approved 48-question Pomegranate Mini Quiz and permanently
        # retire the other saved Pomegranate quiz sources (22 + AI 20 + AI 10).
        pomegranate_mini_replace_v41 = c.execute("SELECT 1 FROM schema_migrations WHERE version=41").fetchone()
        if not pomegranate_mini_replace_v41:
            try:
                quiz_rows = c.execute("SELECT quiz_id,data FROM quizzes").fetchall()
                parsed_pomegranate = []
                keeper_id = "5183668353_1796906748222"
                for quiz_row in quiz_rows:
                    quiz_id = str(quiz_row["quiz_id"])
                    try:
                        quiz_data = json.loads(quiz_row["data"] or "{}")
                    except Exception:
                        continue
                    raw_questions = quiz_data.get("questions") if isinstance(quiz_data.get("questions"), list) else []
                    identity_fields = (
                        quiz_data.get("topic"), quiz_data.get("title"),
                        quiz_data.get("subject"), quiz_data.get("crop"),
                        quiz_data.get("quiz_title"), quiz_data.get("quiz_name"),
                        quiz_data.get("name"), quiz_data.get("category"),
                        quiz_data.get("crop_name"), quiz_data.get("source_title"),
                        quiz_data.get("book_title"), quiz_id,
                    )
                    identity = " ".join(str(value or "") for value in identity_fields).lower()
                    if re.search(r"\bpomegranate\b", identity):
                        parsed_pomegranate.append((quiz_id, quiz_data, raw_questions))
                keeper = next(
                    (item for item in parsed_pomegranate if item[0] == keeper_id and len(item[2]) == 48),
                    None,
                )
                if keeper is None:
                    keeper_candidates = [item for item in parsed_pomegranate if len(item[2]) == 48]
                    if len(keeper_candidates) == 1:
                        keeper = keeper_candidates[0]
                if keeper is None:
                    raise RuntimeError("The saved 48-question Pomegranate replacement source was not found; cleanup was not applied.")
                keep_id, keep_data, keep_questions = keeper
                now = str(int(time.time()))
                keep_safe_id = re.sub(r"[^A-Za-z0-9_-]", "_", keep_id)
                keep_prefix = "quizstudio_" + keep_safe_id + "_mini_quiz_"
                kept_topic = str(keep_data.get("topic") or keep_data.get("subject") or "Pomegranate")[:80]
                kept_exam = str(keep_data.get("exam") or "")[:40] or None
                raw_year = keep_data.get("year")
                keep_year = int(raw_year) if str(raw_year or "").isdigit() and 1900 <= int(raw_year) <= 2100 else None
                # Validate all 48 replacement questions before changing any old rows.
                prepared_keep = []
                for index, question in enumerate(keep_questions):
                    if not isinstance(question, dict):
                        continue
                    options = question.get("options") if isinstance(question.get("options"), list) else []
                    correct = question.get("correct", question.get("answer", question.get("answer_key")))
                    if isinstance(correct, str) and len(correct) == 1 and correct.upper() in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
                        correct = ord(correct.upper()) - 65
                    if not isinstance(correct, (int, list)) or not options:
                        continue
                    item = dict(question)
                    item.update({
                        "question": str(question.get("question") or question.get("text") or ""),
                        "options": options,
                        "correct": correct,
                        "explanation": str(question.get("explanation") or ""),
                        "source_question_id": question.get("source_question_id") or question.get("question_id"),
                    })
                    prepared_keep.append((keep_prefix + str(index + 1), item, 1 if question.get("is_golden") else 0))
                if len(prepared_keep) != 48:
                    raise RuntimeError("Pomegranate replacement source did not yield exactly 48 valid MCQs; cleanup was not applied.")
                # Rebuild the same stable question IDs from the approved 48-Q source.
                c.execute(
                    "DELETE FROM practice_questions WHERE substr(question_id,1,?)=?",
                    (len(keep_prefix), keep_prefix),
                )
                for question_id, item, is_golden in prepared_keep:
                    c.execute(
                        "INSERT INTO practice_questions(question_id,topic,exam,year,question_type,question_json,created_at,access_tier,is_golden) VALUES(?,?,?,?,?,?,?,?,?) ON CONFLICT(question_id) DO UPDATE SET topic=excluded.topic,exam=excluded.exam,year=excluded.year,question_type=excluded.question_type,question_json=excluded.question_json,created_at=excluded.created_at,access_tier=excluded.access_tier,is_golden=excluded.is_golden",
                        (question_id, kept_topic, kept_exam, keep_year, "mcq", json.dumps(item, ensure_ascii=False), now, "premium", is_golden),
                    )
                inserted_keep = len(prepared_keep)
                keep_assignments_value = keep_data.get("miniapp_assignments")
                keep_assignments = sorted({str(value) for value in keep_assignments_value if value in ("test_series", "mini_quiz", "pyq", "mock_test")}) if isinstance(keep_assignments_value, list) else []
                if "mini_quiz" not in keep_assignments:
                    keep_assignments.append("mini_quiz")
                    keep_assignments.sort()
                keep_data["miniapp_assignments"] = keep_assignments
                c.execute("UPDATE quizzes SET data=? WHERE quiz_id=?", (json.dumps(keep_data, ensure_ascii=False), keep_id))
                retired_sources = 0
                removed_rows = 0
                for quiz_id, quiz_data, raw_questions in parsed_pomegranate:
                    if quiz_id == keep_id:
                        continue
                    safe_id = re.sub(r"[^A-Za-z0-9_-]", "_", quiz_id)
                    mini_prefix = "quizstudio_" + safe_id + "_mini_quiz_"
                    deleted = c.execute(
                        "DELETE FROM practice_questions WHERE substr(question_id,1,?)=?",
                        (len(mini_prefix), mini_prefix),
                    )
                    removed_rows += max(0, int(getattr(deleted, "rowcount", 0) or 0))
                    assigned_value = quiz_data.get("miniapp_assignments")
                    assigned = sorted({str(value) for value in assigned_value if value in ("test_series", "mini_quiz", "pyq", "mock_test")}) if isinstance(assigned_value, list) else []
                    if "mini_quiz" in assigned:
                        quiz_data["miniapp_assignments"] = [value for value in assigned if value != "mini_quiz"]
                        c.execute("UPDATE quizzes SET data=? WHERE quiz_id=?", (json.dumps(quiz_data, ensure_ascii=False), quiz_id))
                    retired_sources += 1
                c.execute("INSERT OR IGNORE INTO schema_migrations(version, applied_at) VALUES (41, ?)", (datetime.datetime.now(IST_TZ).isoformat(),))
                remaining_rows = c.execute(
                    "SELECT COUNT(*) AS total FROM practice_questions WHERE lower(topic)='pomegranate' AND question_type='mcq'"
                ).fetchone()
                remaining_count = int(remaining_rows["total"] or 0) if remaining_rows else -1
                logger.info(
                    "POMEGRANATE MINI QUIZ REPLACEMENT v41 complete: kept_source=%s kept_questions=%s retired_sources=%s removed_question_rows=%s pomegranate_topic_rows=%s",
                    keep_id, inserted_keep, retired_sources, removed_rows, remaining_count,
                )
            except Exception:
                logger.exception("POMEGRANATE MINI QUIZ REPLACEMENT v41 failed; migration will retry on next startup")
        logger.info("STARTUP_DB: schema statements complete; committing")
        conn.commit()
        conn.close()
        logger.info("STARTUP_DB: init_db complete")

async def load_all_data():
    global quizzes, saved_groups, users_data, banned_users, approved_users, system_data, group_sessions, active_polls, premium_members, needs_save
    logger.info("STARTUP_DB: load_all_data begin")
    await init_db()
    logger.info("STARTUP_DB: init_db returned; loading persisted data")
    async with db_lock:
        logger.info("STARTUP_DB: load_all_data connecting")
        conn = connect_database(DB_FILE, timeout=20.0)
        logger.info("STARTUP_DB: load_all_data connected")
        c = conn.cursor()
        c.execute("PRAGMA journal_mode=WAL;")

        logger.info("STARTUP_DB: reading users")
        c.execute("SELECT * FROM users")
        rows = c.fetchall()
        logger.info("STARTUP_DB: users rows=%s", len(rows))
        for row in rows:
            users_data[row[0]] = json.loads(row[1])
        logger.info("STARTUP_DB: reading quizzes")
        c.execute("SELECT * FROM quizzes")
        rows = c.fetchall()
        logger.info("STARTUP_DB: quizzes rows=%s", len(rows))
        for row in rows:
            quizzes[row[0]] = json.loads(row[1])
        logger.info("STARTUP_DB: reading groups")
        c.execute("SELECT * FROM groups")
        rows = c.fetchall()
        logger.info("STARTUP_DB: groups rows=%s", len(rows))
        for row in rows:
            saved_groups[row[0]] = json.loads(row[1])
        logger.info("STARTUP_DB: reading active_sessions")
        c.execute("SELECT * FROM active_sessions")
        rows = c.fetchall()
        logger.info("STARTUP_DB: active_sessions rows=%s", len(rows))
        for row in rows:
            group_sessions[row[0]] = json.loads(row[1])
        logger.info("STARTUP_DB: reading active_polls")
        c.execute("SELECT * FROM active_polls")
        rows = c.fetchall()
        logger.info("STARTUP_DB: active_polls rows=%s", len(rows))
        for row in rows:
            active_polls[row[0]] = json.loads(row[1])
        logger.info("STARTUP_DB: reading premium")
        c.execute("SELECT * FROM premium")
        rows = c.fetchall()
        logger.info("STARTUP_DB: premium rows=%s", len(rows))
        for row in rows:
            premium_members[row[0]] = json.loads(row[1])

        logger.info("STARTUP_DB: reading system")
        c.execute("SELECT * FROM system")
        rows = c.fetchall()
        logger.info("STARTUP_DB: system rows=%s", len(rows))
        for row in rows:
            key = row[0]
            data = json.loads(row[1])
            if key == "banned":
                banned_users = data
            elif key == "approved":
                approved_users = data
            elif key == "system_data":
                system_data = data

        # ensure all keys exist
        defaults_added = False
        defaults = {
            "quiz_days": [], "auto_schedules": [], "premium_required": True,
            "guest_access_enabled": True,
            "qr_file_id": None, "gemini_api_key": GEMINI_API_KEY,
            "feat_channel_force": True, "feat_revision_mode": True,
            "feat_ms_word_reports": True, "feat_auto_scheduler": True,
            "feat_broadcast": True, "feat_speed_bonus": True,
            "feat_referral": True, "feat_ai_quiz": True, "feat_privacy": True,
            "feat_group_welcome": True, "feat_extend_time": True,
            "feat_stars_prime": True, "feat_guest_stars_quiz": True,
            "feat_guest_one_free": True,
            "feat_quiz_admin_approval": True,
            "feat_daily_challenge": True,
            "feat_practice_mode": True,
            "feat_revision_pack": True,
            "feat_bookmarks": True,
            "feat_share_groups": True,
            "feat_share_channel": True,
            "feat_create_quiz": True,
            "feat_rank": True,
            "feat_profile": True,
            "feat_college": True,
            "feat_stars_packages": True,
            "gemini_api_keys": [],
            "daily_challenge_quiz_id": None,
            "quiz_of_day": None,
            "public_menu_buttons": ["daily_challenge", "question_of_day", "question_search", "practice_mode", "show_rank", "show_profile", "student_report_card", "show_invite", "buy_prime_stars", "stars_packages", "public_menu", "channel_link", "group_link", "admin_contact", "private_locked", "mainmenu"],
            "feat_question_of_day": True,
            "feat_ai_tutor": True,
            "ai_assistant": {"active_provider": "", "providers": {}, "public_enabled": False},
            "security_enabled": False, "security_mode": "monitor_only", "security_group_id": None,
            "security_activation_message": "🛡️ Horticulture Master Prime security monitoring is enabled. Scanner availability is shown in the admin dashboard.",
            "security_deactivation_message": "🛡️ Horticulture Master Prime security monitoring is disabled.",
            "security_stats": {"scanned": 0, "detected": 0, "failed": 0, "quarantined": 0},
            "security_logs": [], "security_quarantine": [],
            "quiz_splits": {},
            "pending_split_runs": [],
            "feat_gamification": True,
            "achievement_status": {"first_quiz": True, "100_questions": True, "500_questions": True, "perfect_score": True, "seven_day_streak": True, "thirty_day_streak": True, "quiz_master": True, "prime_scholar": True, "topper": True},
            "level_thresholds": {"Scholar": 100, "Expert": 500, "Master": 1500, "Prime Legend": 3000},
            "group_welcome_text": "🌿 Welcome! Start the bot in private for full features.",
            "channel_welcome_text": "📢 Thanks for joining!",
            "default_leaderboard_mode": "top10"
        }
        for k, v in defaults.items():
            if k not in system_data:
                system_data[k] = v
                defaults_added = True
        # Migrate any legacy Gemini key into the encrypted provider store.
        legacy_gemini_key = system_data.get("gemini_api_key") or GEMINI_API_KEY
        gemini_cfg = ai_assistant_settings()["providers"]["gemini"]
        if legacy_gemini_key and not gemini_cfg.get("encrypted_key"):
            try:
                gemini_cfg["encrypted_key"] = encrypt_ai_key(legacy_gemini_key)
                needs_save = True
            except Exception as exc:
                logger.error("Could not migrate legacy Gemini key (%s)", exc.__class__.__name__)
        # Move existing installations off the retired Gemini 2.5 default without
        # overwriting a model explicitly selected by the admin.
        if gemini_cfg.get("model") in (None, "", "gemini-2.5-flash"):
            gemini_cfg["model"] = "gemini-4-hydrogen"
            needs_save = True
        # Never write provider secrets back into PostgreSQL as plaintext.
        if system_data.get("gemini_api_key") or system_data.get("gemini_api_keys"):
            needs_save = True
        system_data["gemini_api_key"] = ""
        system_data["gemini_api_keys"] = []
        if defaults_added:
            needs_save = True
        conn.close()
        logger.info("STARTUP_DB: load_all_data complete users=%s quizzes=%s polls=%s", len(users_data), len(quizzes), len(active_polls))

def _write_db_snapshot(snapshot):
    """Perform the potentially slow full-state database write outside the asyncio loop."""
    conn = None
    try:
        conn = connect_database(DB_FILE, timeout=20.0)
        c = conn.cursor()
        c.execute("PRAGMA journal_mode=WAL;")
        c.execute("BEGIN TRANSACTION")
        tables = (
            ("users", "uid", snapshot["users"]),
            ("quizzes", "quiz_id", snapshot["quizzes"]),
            ("groups", "gid", snapshot["groups"]),
            ("active_sessions", "sid", snapshot["sessions"]),
            ("active_polls", "poll_id", snapshot["polls"]),
            ("premium", "uid", snapshot["premium"]),
        )
        for table, key_column, records in tables:
            for key, value in records.items():
                c.execute(
                    f"INSERT OR REPLACE INTO {table} ({key_column}, data) VALUES (?, ?)",
                    (str(key), json.dumps(value, ensure_ascii=False)),
                )
        for key, value in (
            ("banned", snapshot["banned"]),
            ("approved", snapshot["approved"]),
            ("system_data", snapshot["system_data"]),
        ):
            c.execute(
                "INSERT OR REPLACE INTO system (key, data) VALUES (?, ?)",
                (key, json.dumps(value, ensure_ascii=False)),
            )
        c.execute("COMMIT")
        conn.close()
        return True
    except Exception as exc:
        if conn is not None:
            try:
                conn.rollback()
                conn.close()
            except Exception:
                pass
        logger.error("Database Save Error: %s", exc)
        return False


async def save_db_sync():
    """Snapshot in-memory state safely, then do database I/O on a worker thread."""
    async with db_lock:
        try:
            snapshot = {
                "users": copy.deepcopy(users_data),
                "quizzes": copy.deepcopy(quizzes),
                "groups": copy.deepcopy(saved_groups),
                "sessions": {
                    sid: copy.deepcopy({key: value for key, value in session.items() if key != "timer_task"})
                    for sid, session in group_sessions.items()
                },
                "polls": copy.deepcopy(active_polls),
                "premium": copy.deepcopy(premium_members),
                "banned": copy.deepcopy(banned_users),
                "approved": copy.deepcopy(approved_users),
                "system_data": copy.deepcopy(system_data),
            }
            return await asyncio.to_thread(_write_db_snapshot, snapshot)
        except Exception as exc:
            logger.error("Database snapshot failed: %s", exc)
            return False

def _force_remove_session_db_sync(sid):
    conn = None
    try:
        conn = connect_database(DB_FILE, timeout=20.0)
        c = conn.cursor()
        c.execute("PRAGMA journal_mode=WAL;")
        c.execute("DELETE FROM active_sessions WHERE sid = ?", (str(sid),))
        conn.commit()
    except Exception as e:
        logger.error("Force DB Remove Error: %s", e)
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass


async def force_remove_session_db(sid):
    # Keep SQLite I/O off the Telegram bot's async event loop.
    async with db_lock:
        await asyncio.to_thread(_force_remove_session_db_sync, sid)

async def auto_save_loop():
    global needs_save
    while True:
        try:
            await asyncio.sleep(15)
            if needs_save:
                # Clear before writing so changes arriving during the write can re-mark it.
                needs_save = False
                saved = await save_db_sync()
                if not saved:
                    needs_save = True
        except asyncio.CancelledError:
            break
        except Exception as e:
            logger.error(f"Auto save error: {e}")

async def cleanup_stale_sessions():
    global needs_save
    while True:
        await asyncio.sleep(3600)
        try:
            current_time = time.time()
            to_delete_creation = [uid for uid, st in creation.items() if current_time - st.get("start_time", current_time) > 7200]
            for uid in to_delete_creation:
                creation.pop(uid, None)
            to_delete_sessions = []
            for sid, sess in group_sessions.items():
                if not sess.get("running") and sess.get("state") == "lobby":
                    if current_time - sess.get("question_start", current_time) > 14400:
                        to_delete_sessions.append(sid)
            for sid in to_delete_sessions:
                group_sessions.pop(sid, None)
                needs_save = True
        except Exception as e:
            logger.error(f"Cleanup error: {e}")

async def resume_active_quizzes(context):
    global needs_save
    for sid, session in list(group_sessions.items()):
        if session.get("running"):
            logger.info(f"Resuming interrupted quiz {sid}")
            q_start = session.get("question_start", time.time())
            time_passed = time.time() - q_start
            quiz = quizzes.get(session.get("quiz_id"))
            if not quiz:
                group_sessions.pop(sid, None)
                continue
            idx = session.get("index", 0)
            if idx < len(session.get("questions", [])):
                q = session["questions"][idx]
                q_timer = get_question_timer(quiz, idx, q)
                remaining = max(0, q_timer - time_passed)
                session["timer_task"] = asyncio.create_task(group_timer(sid, context, remaining))
            else:
                await finish_group(sid, context)
            await asyncio.sleep(2)
    needs_save = True

# =========================================================
# 🛡️ ACCESS, PREMIUM, CHANNEL, REFERRAL HELPERS
# =========================================================

async def channel_membership_status(context, user_id):
    try:
        member = await context.bot.get_chat_member(chat_id=CHANNEL_USERNAME, user_id=user_id)
        return (
            member.status in ("member", "administrator", "creator")
            or (member.status == "restricted" and bool(getattr(member, "is_member", False)))
        )
    except Exception as exc:
        logger.warning("Channel membership check failed for user %s: %s", user_id, exc)
        return None


async def is_channel_member(context, user_id):
    return (await channel_membership_status(context, user_id)) is True

async def is_required_group_member(context, user_id):
    try:
        member = await context.bot.get_chat_member(chat_id=GROUP_USERNAME, user_id=user_id)
        return member.status in ("member", "administrator", "creator")
    except Exception:
        return False

async def is_premium(uid):
    uid_str = str(uid)
    return uid_str in premium_members and premium_members[uid_str].get("status") == "active"

async def is_banned(uid):
    return uid in banned_users

def ensure_user(uid, name="", username=""):
    global needs_save
    uid_str = str(uid)
    if uid_str not in users_data:
        users_data[uid_str] = {
            "name": name or "Unknown",
            "username": username,
            "xp": 0, "played": 0, "streak": 0, "last_play_date": "",
            "correct_answers": 0, "wrong_answers": 0, "fast_answers": 0,
            "is_blocked": False, "topic_stats": {},
            "monthly_xp": 0, "monthly_played": 0, "last_month": "",
            "is_premium": False,
            "coins": 0,
            "referred_by": None,
            "referral_rewarded": False,
            "referrals_count": 0,
            "daily_bonus_date": "",
            "privacy_accepted": False,
            "guest_live_played": 0,
            "stars_prime": False,
            "college": "",
            "bookmarks": [],
            "wrong_bank": [],
            "soft_bans": {},
            "questions_solved": 0, "achievements": [], "quiz_history": []
        }
        needs_save = True
    else:
        # migrate old users
        u = users_data[uid_str]
        if "coins" not in u:
            u["coins"] = 0
        if "referred_by" not in u:
            u["referred_by"] = None
        if "referral_rewarded" not in u:
            u["referral_rewarded"] = False
        if "referrals_count" not in u:
            u["referrals_count"] = 0
        if "daily_bonus_date" not in u:
            u["daily_bonus_date"] = ""
        if "privacy_accepted" not in u:
            u["privacy_accepted"] = False
        if "guest_live_played" not in u:
            u["guest_live_played"] = 0
        if "stars_prime" not in u:
            u["stars_prime"] = False
        if "college" not in u:
            u["college"] = ""
        if "bookmarks" not in u:
            u["bookmarks"] = []
        if "wrong_bank" not in u:
            u["wrong_bank"] = []
        if "soft_bans" not in u:
            u["soft_bans"] = {}
        u.setdefault("questions_solved", 0)
        u.setdefault("achievements", [])
        u.setdefault("quiz_history", [])
        u.setdefault("last_play_date", "")
        u.setdefault("streak", 0)
    return users_data[uid_str]


async def sharephone_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Offer Telegram's native own-contact sharing in the private bot chat."""
    message = update.effective_message
    if not update.effective_chat or update.effective_chat.type != "private":
        await message.reply_text("Please open the bot in a private chat and send /sharephone.")
        return
    keyboard = ReplyKeyboardMarkup(
        [[KeyboardButton("📱 Share my phone number", request_contact=True)]],
        resize_keyboard=True,
        one_time_keyboard=True,
    )
    await message.reply_text(
        "📱 Tap the button below to share your own Telegram phone contact. "
        "Only your own contact is accepted. You can cancel without sharing.",
        reply_markup=keyboard,
    )


async def phone_contact_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Persist a phone number only when Telegram confirms it belongs to the sender."""
    global needs_save
    user = update.effective_user
    message = update.effective_message
    contact = message.contact if message else None
    if not user or not contact:
        return
    if not contact.user_id or int(contact.user_id) != int(user.id):
        await message.reply_text(
            "❌ Please use Telegram's Share my phone number button to share your own contact.",
            reply_markup=ReplyKeyboardRemove(),
        )
        return
    phone = re.sub(r"[^+0-9]", "", str(contact.phone_number or ""))[:32]
    if len(re.sub(r"\D", "", phone)) < 7:
        await message.reply_text("❌ Telegram did not provide a valid phone number. Please try again.")
        return
    profile = ensure_user(user.id, user.full_name, user.username)
    profile["phone_number"] = phone
    profile["phone_verified"] = True
    profile["phone_verified_at"] = datetime.datetime.now(IST_TZ).isoformat()
    profile["phone_share_source"] = "telegram_contact"
    needs_save = True
    saved = await save_db_sync()
    if not saved:
        needs_save = True
        await message.reply_text(
            "⚠️ Your contact was received, but saving failed temporarily. Please try again.",
            reply_markup=ReplyKeyboardRemove(),
        )
        return
    masked = "•••• " + phone[-4:]
    await message.reply_text(
        "✅ Phone verified successfully. Saved number: " + masked,
        reply_markup=ReplyKeyboardRemove(),
    )


async def guestaccess_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin only: /guestaccess on | off | status"""
    global needs_save
    uid = update.effective_user.id
    if uid != ADMIN_ID:
        await update.effective_message.reply_text("❌ Admin only.")
        return
    args = [a.lower() for a in (context.args or [])]
    if not args or args[0] in ("status", "state"):
        st = "🟢 ON" if system_data.get("guest_access_enabled", True) else "🔴 OFF"
        await update.effective_message.reply_text(
            f"👤 *Guest access (private chat):* {st}\n\n"
            f"`/guestaccess on` — allow guests\n"
            f"`/guestaccess off` — only Prime / approved / Admin",
            parse_mode="Markdown",
        )
        return
    if args[0] in ("on", "enable", "1", "true"):
        system_data["guest_access_enabled"] = True
        needs_save = True
        await update.effective_message.reply_text("✅ Guest access *ON* — non-Prime users can use private chat (limited).", parse_mode="Markdown")
        return
    if args[0] in ("off", "disable", "0", "false"):
        system_data["guest_access_enabled"] = False
        needs_save = True
        await update.effective_message.reply_text("🔒 Guest access *OFF* — only Admin / Prime / approved in private chat.", parse_mode="Markdown")
        return
    await update.effective_message.reply_text("Usage: `/guestaccess on` | `off` | `status`", parse_mode="Markdown")


async def access_middleware(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Lightweight middleware – force channel + guest access switch. No Boss Mode."""
    global needs_save
    if update.business_connection or update.business_message:
        return
    if not update.effective_user:
        return

    uid = update.effective_user.id
    uid_str = str(uid)
    ensure_user(uid, update.effective_user.full_name, update.effective_user.username)

    if users_data[uid_str].get("is_blocked") or await is_banned(uid):
        raise ApplicationHandlerStop()

    # Admin / premium / approved always pass
    if uid == ADMIN_ID or uid in approved_users or await is_premium(uid):
        return

    # Groups, polls always pass
    if update.effective_chat and update.effective_chat.type in ["group", "supergroup", "channel"]:
        return
    if update.poll or update.poll_answer:
        return

    # Private non-premium users
    if update.effective_chat and update.effective_chat.type == "private":
        text = (update.message.text or "") if update.message else ""
        prime_subscription_request = text.strip().casefold() in {
            "prime subscription", "prime membership", "buy prime", "subscribe to prime"
        }
        prime_subscription_callback = bool(
            update.callback_query
            and update.callback_query.data in {"prime_membership", "guest_folder|prime_features"}
        )
        # Always allow core account commands and Prime purchase onboarding even when guest access is OFF.
        if text.startswith(("/start", "/invite", "/profile", "/quizhistory", "/privacy", "/deletedata", "/clear", "/guestaccess", "/sharephone")) or prime_subscription_request or prime_subscription_callback or (update.message and update.message.contact):
            return
        # Guest access switch (admin /guestaccess off)
        if not system_data.get("guest_access_enabled", True):
            if update.callback_query:
                try:
                    await update.callback_query.answer("Guest access is paused by Admin.", show_alert=True)
                except Exception:
                    pass
            try:
                await context.bot.send_message(
                    update.effective_chat.id,
                    "🔒 *Guest access is currently OFF.*\n\n"
                    "Only *Prime / approved* users can use private chat right now.\n"
                    f"Contact Admin: @{escape_markdown(ADMIN_USERNAME)}",
                    parse_mode="Markdown",
                )
            except Exception:
                pass
            raise ApplicationHandlerStop()

        # Guest access is enabled: public study, profile and community tools remain open.
        # Prime-only actions enforce permissions at the action itself.
        return


def track_msg(uid, msg_id):
    if uid not in bot_message_tracker:
        bot_message_tracker[uid] = deque(maxlen=100)
    bot_message_tracker[uid].append(msg_id)

# =========================================================
# ⚙️ UTILITIES
# =========================================================

TIMER_REGEX = re.compile(r"(?im)^(?:timer|time|duration)\s*[:\-]\s*(\d+)")
EXP_REGEX = re.compile(r"(?im)^(?:explanation|exp|solution)\s*[:\-]?\s*(.*)", re.DOTALL)
ANS_REGEX = re.compile(r"(?i)(?:\b|^\s*)(?:correct\s*answer|answer|ans|correct\s*option)\s*(?:is\s*)?[:=.\-]?\s*(?:option\s*|choice\s*)?[\(]?([a-e1-5])[\)]?(?:\s|$)")
OPT_MARKER_REGEX = re.compile(r"(?im)^options\s*[:\-]?\s*")
OPT_MATCH_REGEX = re.compile(r"(?im)^([^a-zA-Z0-9\(\)]*)[\(]?([a-e1-5])[\)\.\-:]+\s+")

def format_schedule_time(text):
    text = str(text).strip()
    if text.upper() in ["OFF", "SKIP", "NOT SET", "NO", "NONE"]:
        return "Off"
    match_full = re.search(r"(\d{1,2}/\d{1,2}/\d{4})\s+(\d{1,2})\s*[:\.]\s*(\d{2})\s*(AM|PM)?", text, re.IGNORECASE)
    if match_full:
        date_str = match_full.group(1)
        h, m, ampm = int(match_full.group(2)), int(match_full.group(3)), (match_full.group(4) or "").upper()
        if h == 0: h = 12
        if h > 12: h -= 12
        return f"{date_str} {h:02d}:{m:02d} {ampm}"
    match = re.search(r"(\d{1,2})\s*[:\.]\s*(\d{2})\s*(AM|PM)?", text, re.IGNORECASE)
    if match:
        h, m, ampm = int(match.group(1)), int(match.group(2)), (match.group(3) or "").upper()
        if not ampm:
            if h >= 24: h = 0
            if h == 0: ampm, h = "AM", 12
            elif h == 12: ampm = "PM"
            elif h > 12: h -= 12; ampm = "PM"
            else: ampm = "AM"
        else:
            if h == 0: h = 12
            if h > 12: h -= 12
        return f"{h:02d}:{m:02d} {ampm}"
    match_short = re.search(r"(\d{1,2})\s*(AM|PM)", text, re.IGNORECASE)
    if match_short:
        h, ampm = int(match_short.group(1)), match_short.group(2).upper()
        if h == 0: h = 12
        if h > 12: h -= 12
        return f"{h:02d}:00 {ampm}"
    return text.title()


async def light_anim(context, chat_id, frames, delay=0.45):
    """Simple sequential edit animation. Returns final message or None."""
    if not frames:
        return None
    try:
        msg = await context.bot.send_message(chat_id, frames[0], parse_mode="Markdown")
        for frame in frames[1:]:
            await asyncio.sleep(delay)
            try:
                await context.bot.edit_message_text(chat_id=chat_id, message_id=msg.message_id, text=frame, parse_mode="Markdown")
            except Exception:
                pass
        return msg
    except Exception:
        return None

def format_time(seconds):
    if seconds < 60:
        return f"{seconds:.1f}s"
    m = int(seconds // 60)
    s = seconds % 60
    return f"{m}m" if s == 0 else f"{m}m {s:.1f}s"

def ai_manager_keyboard():
    settings = ai_assistant_settings()
    rows = []
    for provider, preset in AI_PROVIDER_PRESETS.items():
        cfg = settings["providers"][provider]
        ready = bool(cfg.get("encrypted_key"))
        active = settings.get("active_provider") == provider
        rows.append([InlineKeyboardButton(
            f"{'🟢' if active else '⚪'} {preset['label']} · {'key set' if ready else 'no key'}",
            callback_data=f"ai_provider|{provider}")])
    public = settings.get("public_enabled", False)
    rows.extend([
        [InlineKeyboardButton(f"🌐 Public Assistant: {'ON' if public else 'OFF'}", callback_data="ai_public_toggle")],
        [InlineKeyboardButton("🔙 Admin Control", callback_data="admin_control")],
    ])
    return InlineKeyboardMarkup(rows)

def ai_provider_keyboard(provider):
    cfg = ai_provider_config(provider)
    if not cfg:
        return ai_manager_keyboard()
    key_state = "configured" if cfg.get("encrypted_key") else "not configured"
    buttons = [
        [InlineKeyboardButton("🔐 Set / Replace API Key", callback_data=f"ai_key|{provider}")],
        [InlineKeyboardButton("🗑 Remove API Key", callback_data=f"ai_key_delete|{provider}")],
        [InlineKeyboardButton(f"🧠 Model: {cfg.get('model') or 'not set'}", callback_data=f"ai_model|{provider}")],
        [InlineKeyboardButton(f"🔗 API endpoint: {cfg.get('base_url') or 'not set'}", callback_data=f"ai_base|{provider}")],
        [InlineKeyboardButton("✅ Make Active Provider", callback_data=f"ai_activate|{provider}")],
        [InlineKeyboardButton("🔙 Provider List", callback_data="ai_manager")],
    ]
    return key_state, InlineKeyboardMarkup(buttons)

ADMIN_MENU_CHOICES = [
    ("daily_challenge", "📅 Daily Challenge"), ("practice_mode", "🎯 Practice Mode"),
    ("question_of_day", "📅 Question of the Day"), ("question_search", "🔍 Search Questions"),
    ("revision_pack", "♻️ Fix My Mistakes"), ("weak_topics", "📉 Weak Topics"),
    ("newquiz", "➕ Create Quiz"), ("myquizzes", "📚 My Quizzes"),
    ("categories", "📂 Categories"), ("autoschedule_start", "📅 Schedule Quiz"),
    ("show_rank", "🏆 Rank"), ("referral_lb", "🎁 Invite / Referral LB"),
    ("my_bookmarks", "🔖 Bookmarks"), ("set_college", "🏫 Set College"),
    ("buy_prime_stars", "⭐ Buy Prime (Stars)"), ("stars_packages", "⭐ Stars Packages"),
    ("broadcast_setup", "📢 Broadcast"), ("groups", "👥 Groups"),
    ("public_menu", "🌐 Guest Menu"), ("clearchat_main", "🧹 Clean Chat"),
    ("show_profile", "👤 Profile /stats"), ("student_report_card", "🎓 Report Card"),
    ("my_quiz_history", "📚 My Quiz History"), ("my_quiz_export", "📊 Export XLSX"),
    ("assistant", "🌿 Horticulture Master Assistant"),
    ("admin_control", "🛠 Admin Control"), ("ai_quiz_start", "📚 Question Generator"),
    ("admin_pending_quizzes", "📥 Pending Quizzes"), ("admin_group_health", "📊 Group Health"),
    ("split_manager", "✂️ Quiz Split Manager"), ("achievement_manager", "🏅 Achievements & Levels"),
    ("public_menu_manage", "🎨 Public Menu Buttons"), ("document_customizer", "🎨 Customize Documents & Branding"),
    ("security_dashboard", "🛡️ Security Status"), ("ai_manager", "🤖 AI Providers & Assistant"),
]


def admin_menu_selection():
    return system_data.setdefault("admin_main_menu_buttons", [key for key, _ in ADMIN_MENU_CHOICES])


def main_menu(uid=None, is_prem=False):
    """Full menu – buttons always visible on /start."""
    buttons = [
        [InlineKeyboardButton("👤 Profile", callback_data="show_profile"),
         InlineKeyboardButton("🔗 Invite Link", callback_data="show_invite")],
        [InlineKeyboardButton("📅 Daily Challenge", callback_data="daily_challenge"),
         InlineKeyboardButton("🎯 Practice Mode", callback_data="practice_mode")],
        [InlineKeyboardButton("📅 Question of the Day", callback_data="question_of_day"),
         InlineKeyboardButton("🔍 Search Questions", callback_data="question_search")],
        [InlineKeyboardButton("♻️ Fix My Mistakes", callback_data="revision_pack"),
         InlineKeyboardButton("📉 Weak Topics", callback_data="weak_topics")],
        [InlineKeyboardButton("📂 Categories", callback_data="categories"),
         InlineKeyboardButton("📅 Schedule Quiz", callback_data="autoschedule_start")],
        [InlineKeyboardButton("🏆 Rank", callback_data="show_rank"),
         InlineKeyboardButton("🎁 Invite / Referral LB", callback_data="referral_lb")],
        [InlineKeyboardButton("🔖 Bookmarks", callback_data="my_bookmarks"),
         InlineKeyboardButton("🏫 Set College", callback_data="set_college")],
        [InlineKeyboardButton("⭐ Buy Prime (Stars)", callback_data="buy_prime_stars"),
         InlineKeyboardButton("⭐ Stars Packages", callback_data="stars_packages")],
        [InlineKeyboardButton("📢 Broadcast", callback_data="broadcast_setup"),
         InlineKeyboardButton("👥 Groups", callback_data="groups")],
        [InlineKeyboardButton("🌐 Guest Menu", callback_data="public_menu"),
         InlineKeyboardButton("🧹 Clean Chat", callback_data="clearchat_main")],
        [InlineKeyboardButton("👤 Profile /stats", callback_data="show_profile"),
         InlineKeyboardButton("🎓 Report Card", callback_data="student_report_card")]
    ]
    buttons.append([InlineKeyboardButton("🌿 Horticulture Master Assistant", callback_data="assistant")])
    if uid == ADMIN_ID:
        selected = set(admin_menu_selection())
        catalog = {key: InlineKeyboardButton(label, callback_data=key) for key, label in ADMIN_MENU_CHOICES}
        visible = [catalog[key] for key, _ in ADMIN_MENU_CHOICES
                   if key in selected and key not in ("newquiz", "myquizzes")]
        rows = [visible[i:i + 2] for i in range(0, len(visible), 2)]
        hidden = [key for key, _ in ADMIN_MENU_CHOICES if key not in selected]
        if hidden:
            rows.append([InlineKeyboardButton(f"📂 Other ({len(hidden)})", callback_data="admin_other_menu")])
        if MINI_APP_URL.startswith("https://"):
            rows.append([InlineKeyboardButton("📱 Preview Mini App", web_app=WebAppInfo(url=MINI_APP_URL))])
        rows.extend([
            [InlineKeyboardButton("✍️ Create a Manual Quiz", callback_data="newquiz"),
             InlineKeyboardButton("📚 My Quiz", callback_data="myquizzes")],
            [InlineKeyboardButton("🎨 Customize Admin Menu", callback_data="admin_menu_manage")],
        ])
        return InlineKeyboardMarkup(rows)
    if uid != ADMIN_ID:
        if not (is_prem or uid in approved_users):
            return public_menu()
        buttons.append([InlineKeyboardButton("✍️ Create a Manual Quiz", callback_data="newquiz"),
                        InlineKeyboardButton("📚 My Quiz", callback_data="myquizzes")])
        if MINI_APP_URL.startswith("https://"):
            buttons.append([InlineKeyboardButton("📱 Open Horticulture Mini App", web_app=WebAppInfo(url=MINI_APP_URL))])
    if uid == ADMIN_ID:
        if MINI_APP_URL.startswith("https://"):
            buttons.append([InlineKeyboardButton("📱 Preview Mini App", web_app=WebAppInfo(url=MINI_APP_URL))])
        buttons.append([InlineKeyboardButton("🛠 Admin Control", callback_data="admin_control")])
        buttons.append([InlineKeyboardButton("📚 Question Generator", callback_data="ai_quiz_start"),
                        InlineKeyboardButton("📥 Pending Quizzes", callback_data="admin_pending_quizzes")])
        buttons.append([InlineKeyboardButton("📊 Group Health", callback_data="admin_group_health")])
        buttons.append([InlineKeyboardButton("✂️ Quiz Split Manager", callback_data="split_manager")])
        buttons.append([InlineKeyboardButton("🏅 Achievements & Levels", callback_data="achievement_manager")])
        buttons.append([InlineKeyboardButton("🎨 Public Menu Buttons", callback_data="public_menu_manage")])
        buttons.append([InlineKeyboardButton("🎨 Customize Documents & Branding", callback_data="document_customizer")])
        buttons.append([InlineKeyboardButton("🛡️ Security Status", callback_data="security_dashboard")])
        buttons.append([InlineKeyboardButton("🔒 Private Bot", callback_data="service_mode|private_bot"),
                        InlineKeyboardButton("⭐ Private + Premium", callback_data="service_mode|private_premium"),
                        InlineKeyboardButton("🌐 Public", callback_data="service_mode|public")])
        buttons.append([InlineKeyboardButton("🤖 AI Providers & Assistant", callback_data="ai_manager")])
    return InlineKeyboardMarkup(buttons)

PRIME_FEATURE_GROUPS = {
    "study": ("📚 Study & Exam Preparation", [
        ("daily_challenge", "📅 Daily Challenge", "Daily horticulture MCQ challenge to keep preparation consistent."),
        ("practice_mode", "🎯 Practice Mode", "Self-paced practice from your own private quiz collection."),
        ("question_of_day", "❓ Question of the Day", "A daily selected question for quick revision."),
        ("question_search", "🔍 Search Questions", "Find questions by keyword, crop, topic or subject."),
        ("categories", "📂 Subject Categories", "Browse organized horticulture subject and crop categories."),
        ("revision_pack", "♻️ Fix My Mistakes", "Revisit questions you answered incorrectly and strengthen weak areas."),
        ("weak_topics", "📉 Weak Topics", "Identify topics that need more revision from your quiz performance."),
    ]),
    "quiz": ("📝 Quiz Creation & Management", [
        ("newquiz", "✍️ Create a Quiz", "Create custom MCQ quizzes with questions, options and correct answers."),
        ("myquizzes", "📚 My Quizzes", "Manage your own private quizzes; they are not shared with guests."),
        ("my_quiz_history", "🗂 Quiz History", "Review your previous quiz activity and saved records."),
        ("my_quiz_export", "📊 Export Quiz Data", "Export supported quiz records and performance data."),
        ("autoschedule_start", "🗓 Schedule Quiz", "Schedule your quiz for a selected date and time."),
    ]),
    "performance": ("🏆 Performance & Student Tools", [
        ("show_rank", "🏆 Rank & Leaderboard", "Check rankings and compare quiz performance."),
        ("student_report_card", "🎓 Report Card", "View your quiz report card and performance summary."),
        ("show_profile", "👤 Profile & Stats", "See your account, participation and learning statistics."),
        ("my_bookmarks", "🔖 Bookmarks", "Save useful questions for later revision."),
        ("set_college", "🏫 Set College", "Add or update your college details in your learner profile."),
        ("achievement_manager", "🏅 Achievements & Levels", "Track badges, milestones and learning achievements."),
    ]),
    "community": ("🤝 Community & Engagement", [
        ("show_invite", "🔗 Invite Friends", "Invite learners and earn referral rewards where enabled."),
        ("referral_lb", "🎁 Referral Leaderboard", "View referral participation and leaderboard."),
        ("groups", "👥 Groups", "Access connected quiz groups and community information."),
    ]),
}

def prime_feature_keyboard(group):
    info = PRIME_FEATURE_GROUPS.get(group)
    if not info:
        return InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Main Menu", callback_data="mainmenu")]])
    title, items = info
    rows = []
    for key, label, desc in items:
        rows.append([InlineKeyboardButton(label, callback_data=key)])
    rows.append([InlineKeyboardButton("⭐ Prime Membership & Plans", callback_data="prime_membership")])
    rows.append([InlineKeyboardButton("🔙 Prime Features", callback_data="guest_folder|prime_features")])
    return InlineKeyboardMarkup(rows)

def public_menu():
    """Guest landing page; premium catalogue is organized under one dedicated button."""
    rows = [
        [InlineKeyboardButton("⭐ Prime Features — Explore All Tools", callback_data="guest_folder|prime_features")],
        [InlineKeyboardButton("👤 My Profile", callback_data="show_profile"),
         InlineKeyboardButton("📊 Excel Report Card", callback_data="my_quiz_export")],
        [InlineKeyboardButton("📅 Question of the Day", callback_data="question_of_day"),
         InlineKeyboardButton("📈 QOD Profile", callback_data="qod_profile")],
        [InlineKeyboardButton("🔗 Invite Link", callback_data="show_invite"),
         InlineKeyboardButton("🎁 Referral Leaderboard", callback_data="referral_lb")],
        [InlineKeyboardButton("👥 Groups", callback_data="groups")],
        [InlineKeyboardButton("📢 Official Channel", url=CHANNEL_LINK),
         InlineKeyboardButton("💬 Quiz Group", url=GROUP_LINK)],
    ]
    if MINI_APP_URL.startswith("https://"):
        rows.append([InlineKeyboardButton("📱 Open Horticulture Mini App", web_app=WebAppInfo(url=MINI_APP_URL))])
    return InlineKeyboardMarkup(rows)


def split_ranges_from_sizes(total, sizes):
    if not sizes or any(int(size) <= 0 for size in sizes) or sum(int(size) for size in sizes) != total:
        raise ValueError("Part sizes must be positive and add up to the source question count.")
    ranges = []
    first = 1
    for size in sizes:
        last = first + int(size) - 1
        ranges.append((first, last))
        first = last + 1
    return ranges

def split_ranges_from_custom_ranges(raw, total):
    ranges = []
    for token in raw.split(","):
        match = re.fullmatch(r"\s*(\d+)\s*[-:]\s*(\d+)\s*", token)
        if not match:
            raise ValueError("Use ranges such as 1-20,21-40.")
        first, last = int(match.group(1)), int(match.group(2))
        if first < 1 or last < first or last > total:
            raise ValueError("Ranges must be within the quiz question numbers.")
        ranges.append((first, last))
    expected = 1
    for first, last in ranges:
        if first != expected:
            raise ValueError("Ranges must cover the quiz in order with no gaps or overlaps.")
        expected = last + 1
    if expected != total + 1:
        raise ValueError("Ranges must include every question exactly once.")
    return ranges

def save_quiz_split(source_id, ranges):
    source = quizzes.get(source_id)
    if not source:
        raise ValueError("Source quiz not found.")
    if source.get("split_parent"):
        raise ValueError("A generated part cannot be split again.")
    questions = source.get("questions", [])
    if not questions or ranges[-1][1] != len(questions):
        raise ValueError("Split ranges do not cover the complete source quiz.")
    split_id = f"split_{int(time.time() * 1000)}"
    part_ids = []
    for number, (first, last) in enumerate(ranges, 1):
        part_id = f"{split_id}_p{number}"
        part = copy.deepcopy(source)
        part.update({
            "quiz_id": part_id,
            "title": f"{source.get('title', source.get('topic', 'Quiz'))} — Part {number}/{len(ranges)}",
            "questions": copy.deepcopy(questions[first - 1:last]),
            "created": time.time(),
            "leaderboard": [],
            "split_parent": source_id,
            "split_id": split_id,
            "split_part": number,
            "split_total": len(ranges),
            "split_question_range": [first, last],
        })
        quizzes[part_id] = part
        part_ids.append(part_id)
    configs = system_data.setdefault("quiz_splits", {})
    configs[split_id] = {"split_id": split_id, "source_quiz_id": source_id, "part_ids": part_ids,
                         "ranges": [list(pair) for pair in ranges], "active": True,
                         "countdown_seconds": 0, "auto_continue": False, "group_id": None,
                         "created": time.time(), "settings_mode": "shared"}
    return split_id

def question_menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("✅ OK (Done)", callback_data="done"), InlineKeyboardButton("⚡ Add More", callback_data="addmore")],
        [InlineKeyboardButton("✏️ Edit Last", callback_data="editlast"), InlineKeyboardButton("↩️ Undo Last", callback_data="undolast")],
        [InlineKeyboardButton("🧹 Clear Chat", callback_data="clearchat_qs"), InlineKeyboardButton("🗑️ Clear All", callback_data="clearall")]
    ])

def timer_menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("20 sec", callback_data="timer_20"), InlineKeyboardButton("30 sec", callback_data="timer_30")],
        [InlineKeyboardButton("40 sec", callback_data="timer_40"), InlineKeyboardButton("45 sec", callback_data="timer_45")],
        [InlineKeyboardButton("60 sec", callback_data="timer_60"), InlineKeyboardButton("✏️ Custom", callback_data="timer_custom")]
    ])

def marking_menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("➕4 / ➖1", callback_data="mark_4_-1")],
        [InlineKeyboardButton("➕1 / ➖0.25", callback_data="mark_1_-0.25")],
        [InlineKeyboardButton("➕1 / 0", callback_data="mark_1_0")]
    ])

def difficulty_menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🟢 Easy", callback_data="diff_easy")],
        [InlineKeyboardButton("🟡 Medium", callback_data="diff_medium")],
        [InlineKeyboardButton("🔴 Hard", callback_data="diff_hard")],
        [InlineKeyboardButton("Mixed (default)", callback_data="diff_mixed")]
    ])

def qtype_menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📝 Direct Statement", callback_data="qtype_direct")],
        [InlineKeyboardButton("🔀 Assertion–Reason", callback_data="qtype_assertion")],
        [InlineKeyboardButton("🔢 1 / 2 / 3 / 4 Options", callback_data="qtype_1234")],
        [InlineKeyboardButton("Mixed / Any", callback_data="qtype_mixed")]
    ])

def shuffle_menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("❌ No Shuffle", callback_data="shuffle_none")],
        [InlineKeyboardButton("🔀 Questions", callback_data="shuffle_questions")],
        [InlineKeyboardButton("🔀 Answers", callback_data="shuffle_answers")],
        [InlineKeyboardButton("🔀 All", callback_data="shuffle_all")]
    ])

def mode_menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🏆 Live Quiz", callback_data="mode_live")],
        [InlineKeyboardButton("📝 Direct Polls", callback_data="mode_direct")]
    ])

def autodel_menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("1 min", callback_data="autodel_60")],
        [InlineKeyboardButton("5 min", callback_data="autodel_300")],
        [InlineKeyboardButton("15 min", callback_data="autodel_900")],
        [InlineKeyboardButton("30 min", callback_data="autodel_1800")],
        [InlineKeyboardButton("50 min", callback_data="autodel_3000")],
        [InlineKeyboardButton("120 min", callback_data="autodel_7200")],
        [InlineKeyboardButton("❌ Auto-Delete OFF", callback_data="autodel_0")]
    ])

def normalize(text):
    text = unicodedata.normalize("NFKC", text or "")
    # Word/PDF exports often insert these invisible characters before question
    # numbers. Removing them lets bulk imports split every question correctly.
    text = re.sub(r"[\u200b\u2060\ufeff]", "", text)
    return re.sub(r"\r\n?", "\n", text).strip()


def normalize_matching_question(question, options, answer_idx):
    """Keep List I/List II material in the prompt and only answer mappings in the poll."""
    if not re.search(r"\bmatch\b", question, re.I) or not re.search(r"list\s*i\b", question, re.I):
        return question, options, answer_idx

    mapping_pattern = re.compile(r"(?:^|[,;]\s*)[A-D]\s*[-:]\s*[1-4](?=\s*(?:[,;]|$))", re.I)
    mapping_indices = [i for i, option in enumerate(options) if len(mapping_pattern.findall(str(option))) >= 3]
    if len(mapping_indices) < 3:
        return question, options, answer_idx

    item_rows = []
    header = re.search(r"list\s*i\s*(?:\||/|and|&)\s*list\s*ii", question, re.I)
    if header:
        tail = question[header.end():]
        row_pattern = re.compile(
            r"(?:^|\s)([A-D])[.)]\s*(.*?)\s+([1-4])[.)]\s*(.*?)(?=\s*[A-D][.)]\s|$)", re.I | re.S
        )
        for match in row_pattern.finditer(tail):
            item_rows.append((match.group(1).upper(), match.group(2).strip(), match.group(3), match.group(4).strip()))
        if item_rows:
            question = question[:header.start()].rstrip(" :|\n")

    if not item_rows:
        for index, option in enumerate(options):
            if index in mapping_indices:
                continue
            match = re.match(r"^\s*(.*?)\s+([1-4])[.)]\s*(.+)$", str(option), re.S)
            if match:
                item_rows.append((chr(65 + len(item_rows)), match.group(1).strip(), match.group(2), match.group(3).strip()))
        if item_rows:
            question = re.sub(r"\s*List\s*I\s*(?:\||/|and|&)\s*List\s*II\s*", "", question, flags=re.I)

    if item_rows:
        left_width = max(12, min(28, max(len(f"{letter}. {left}") for letter, left, _, _ in item_rows)))
        rows = ["List I".ljust(left_width) + " | List II"]
        rows.extend(f"{letter}. {left}".ljust(left_width) + f" | {number}. {right}"
                    for letter, left, number, right in item_rows)
        question = question.rstrip() + "\n\n" + "\n".join(rows)

    compact_options = [options[index] for index in mapping_indices]
    if answer_idx in mapping_indices:
        answer_idx = mapping_indices.index(answer_idx)
    elif answer_idx == -1:
        answer_idx = -1
    elif 0 <= answer_idx < len(compact_options):
        # Explicit Answer: C refers to the C mapping choice even if the source
        # accidentally put the four matching rows in the poll option list.
        answer_idx = answer_idx
    else:
        answer_idx = 0
    return question, compact_options[:4], answer_idx
def format_math_display(value):
    """Convert common LaTeX math fragments to readable Telegram Unicode."""
    text = str(value or "")
    text = re.sub(r"\^\s*\\circ\s*\\text\{\s*([A-Za-z]+)\s*\}", r"°\1", text)
    text = re.sub(r"\\text\{\s*([^{}]+?)\s*\}", r"\1", text)
    replacements = {
        r"\circ": "°", r"\times": "×", r"\rightarrow": "→",
        r"\leq": "≤", r"\geq": "≥", r"\pm": "±", r"\%": "%",
    }
    for source, target in replacements.items():
        text = text.replace(source, target)
    return re.sub(r"\\([%#&_])", r"\1", text)


def format_quiz_prompt_text(value):
    """Keep assertion/reason and numbered statements readable in Telegram."""
    text = format_math_display(value).replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"\s+(Reason\s*\(R\)\s*:)", r"\n\n\1", text, flags=re.I)
    text = re.sub(r"\s+(Statements?\s*:)", r"\n\n\1", text, flags=re.I)
    text = re.sub(r"(?<!^)(?<!\n)(\s+)([1-9][.)]\s+)", r"\n\n\2", text)
    text = re.sub(r"(?<!\n)\s+(List\s*I\b)", r"\n\n\1", text, flags=re.I)
    text = re.sub(r"(?<!\n)(List\s*I\s*(?:\||/|and|&)\s*List\s*II)", r"\1\n", text, flags=re.I)
    return re.sub(r"\n{3,}", "\n\n", text).strip()



def format_telegram_question_text(question):
    """Format matching lists with two columns and keep Telegram Markdown safe."""
    text = str(question.get("question") or question.get("text") or "Question").strip()
    rows = question.get("matching_rows") or []
    if not rows:
        matching = extract_matching_structure(text)
        if matching:
            text = matching["question"]
            rows = matching["matching_rows"]
            question = {**question, **matching}
    safe_text = escape_markdown(format_quiz_prompt_text(text))
    if not isinstance(rows, list) or not rows:
        return safe_text
    left_title = escape_markdown(question.get("list1_title") or "List I")
    right_title = escape_markdown(question.get("list2_title") or "List II")
    lines = [f"*{left_title}*  |  *{right_title}*"]
    for index, row in enumerate(rows):
        left_marker = escape_markdown(row.get("left_marker") or chr(65 + index))
        right_marker = escape_markdown(row.get("right_marker") or (index + 1))
        left_value = escape_markdown(row.get("left") or row.get("list1") or "")
        right_value = escape_markdown(row.get("right") or row.get("list2") or "")
        lines.append(f"*{left_marker}.* {left_value}  |  *{right_marker}.* {right_value}")
        lines.append("────────────────────────")
    return safe_text + "\n\n" + "\n".join(lines)


def parse_question(block):
    block = normalize(block)
    if not block:
        return None
    image_tokens = re.findall(r"\[\[HMP_IMAGE_(\d+)\]\]", block)
    if image_tokens:
        block = re.sub(r"\[\[HMP_IMAGE_\d+\]\]", "", block)
    tag_match = re.search(r"(?im)^\s*(tag|exam|year|book|chapter)\s*:\s*(.+?)\s*$", block)
    question_tag_type = tag_match.group(1).strip().lower() if tag_match else ""
    question_tag = tag_match.group(2).strip() if tag_match else ""
    if tag_match:
        block = block[:tag_match.start()] + block[tag_match.end():]
    custom_timer = None
    timer_match = TIMER_REGEX.search(block)
    if timer_match:
        custom_timer = int(timer_match.group(1))
        block = block[:timer_match.start()] + block[timer_match.end():]
    source_id_match = re.search(r"(?i)question\s*id\s*[:#= -]+([A-Za-z0-9_-]+)", block)
    source_question_id = source_id_match.group(1) if source_id_match else None
    answer_idx = -1
    explanation = "No explanation provided."
    exp_match = EXP_REGEX.search(block)
    if exp_match:
        explanation = exp_match.group(1).strip()
        block = block[:exp_match.start()].strip()
    ans_match = ANS_REGEX.search(block)
    if ans_match:
        ans_str = ans_match.group(1).lower().strip()
        mapping = {"a": 0, "b": 1, "c": 2, "d": 3, "e": 4, "1": 0, "2": 1, "3": 2, "4": 3, "5": 4}
        answer_idx = mapping.get(ans_str, -1)
        block = re.sub(r"(?i)(?:\b|^\s*)(?:correct\s*answer|answer|ans|correct\s*option)\s*(?:is\s*)?[:=.\-]?\s*[\(]?[a-e1-5][\)]?(?:\s|$)", "", block).strip()
    lines = block.split('\n')
    block = '\n'.join([l for l in lines if not re.match(r"(?im)^(?:question\s*id.*)$", l.strip())])
    options = []
    q_lines = []
    opt_marker_match = OPT_MARKER_REGEX.search(block)
    if opt_marker_match:
        q_part = block[:opt_marker_match.start()].strip()
        opt_part = block[opt_marker_match.end():].strip()
        q_lines = q_part.split('\n')
        opt_matches = list(OPT_MATCH_REGEX.finditer(opt_part))
        if opt_matches:
            for i in range(len(opt_matches)):
                start = opt_matches[i].end()
                end = opt_matches[i + 1].start() if i + 1 < len(opt_matches) else len(opt_part)
                opt_text = opt_part[start:end].strip()
                prefix = opt_matches[i].group(1)
                if "✓" in prefix or "✅" in prefix or "✔" in prefix:
                    answer_idx = i
                options.append(opt_text)
        else:
            options = [l.strip() for l in opt_part.split('\n') if l.strip()]
    else:
        mode = "question"
        for line in block.split('\n'):
            line = line.strip()
            if not line:
                continue
            opt_match = re.match(r"^([^a-zA-Z0-9\(\)]*)[\(]?([a-e])[\)\.\-:]+\s+(.+)$", line, re.I)
            num_match = re.match(r"^([^a-zA-Z0-9\(\)]*)[\(]?([1-5])[\)\.\-:]+\s+(.+)$", line, re.I)
            if opt_match and mode in ["question", "options"]:
                prefix = opt_match.group(1)
                if "✓" in prefix or "✅" in prefix:
                    answer_idx = len(options)
                options.append(opt_match.group(3).strip())
                mode = "options"
            elif num_match and mode == "options":
                prefix = num_match.group(1)
                if "✓" in prefix or "✅" in prefix:
                    answer_idx = len(options)
                options.append(num_match.group(3).strip())
            else:
                if mode == "question":
                    q_lines.append(line)
                elif mode == "options" and options:
                    options[-1] += " " + line
        if len(options) < 2:
            options = []
            q_lines = []
            mode = "question"
            for line in block.split('\n'):
                line = line.strip()
                if not line:
                    continue
                num_match = re.match(r"^([^a-zA-Z0-9\(\)]*)[\(]?([1-5])[\)\.\-:]+\s+(.+)$", line, re.I)
                if num_match and mode in ["question", "options"]:
                    prefix = num_match.group(1)
                    if "✓" in prefix or "✅" in prefix:
                        answer_idx = len(options)
                    options.append(num_match.group(3).strip())
                    mode = "options"
                else:
                    if mode == "question":
                        q_lines.append(line)
                    elif mode == "options" and options:
                        options[-1] += " " + line
    question = "\n".join(q_lines).strip()
    question = re.sub(r"^(?:q|question|que)?\.?\s*\d+\s*[\.\:\-\)]?\s*", "", question, flags=re.I).strip()
    matching_data = extract_matching_structure(question)
    # Matching rows can be misclassified as MCQ options when a source file
    # places List-I/List-II below the question heading. Recover those rows
    # from the non-mapping options before normalizing the four poll choices.
    if not matching_data and re.search(r"\bmatch\b", question, re.I):
        mapping_pattern = re.compile(r"(?:^|[,;]\s*)[A-D]\s*[-:]\s*[1-4](?=\s*(?:[,;]|$))", re.I)
        mapping_indices = [i for i, option in enumerate(options)
                           if len(mapping_pattern.findall(str(option))) >= 3]
        if len(mapping_indices) >= 3:
            row_text = [str(option) for i, option in enumerate(options) if i not in mapping_indices]
            recovered = extract_matching_structure("\n".join([question] + row_text))
            if recovered and recovered.get("matching_rows"):
                matching_data = recovered
                if answer_idx in mapping_indices:
                    answer_idx = mapping_indices.index(answer_idx)
                options = [options[i] for i in mapping_indices][:4]
                question = recovered["question"]
    if matching_data:
        question = matching_data["question"]
    question, options, answer_idx = normalize_matching_question(question, options, answer_idx)
    question, options, answer_idx = normalize_sequence_question(question, options, answer_idx)
    if re.search(r"\b(?:arrange|sequence|order)\b", question, re.I) and len(options) > 4:
        return None
    if len(options) > 10:
        options = options[:10]
    if not question or len(options) < 2:
        return None
    answer_missing = answer_idx == -1
    if answer_idx == -1 or answer_idx >= len(options):
        answer_idx = 0
    result = {"question": question, "options": options, "correct": answer_idx, "explanation": explanation}
    if matching_data:
        result.update({key: matching_data[key] for key in ("matching_rows", "list1_title", "list2_title")})
    if question_tag:
        if question_tag_type == "book": result["book_tag"] = question_tag
        elif question_tag_type == "chapter": result["chapter_tag"] = question_tag
        else: result["tag"] = question_tag
    if source_question_id:
        result["source_question_id"] = source_question_id
    if answer_missing:
        result["answer_missing"] = True
    if custom_timer:
        result["timer"] = custom_timer
    if image_tokens:
        result["image_index"] = image_tokens[0]
    return result

def parse_many(text):
    """Parse as many MCQs as possible from bulk text/file. Tries multiple split strategies."""
    text = normalize(text)
    if not text:
        return []

    def _parse_parts(parts):
        out = []
        for part in parts:
            if not part or not str(part).strip():
                continue
            q = parse_question(str(part).strip())
            if q:
                out.append(q)
        return out

    candidates = []

    # Strategy 1: Q1. / Question 1 / Que. 1. The punctuation is optional so
    # headings such as "Q76" on their own line also start a new question.
    parts0 = re.split(r"(?im)^\s*(?:q|question|que)\.?\s*\d{1,4}\s*[\.\:\-\)]?\s*", text)
    candidates.append(_parse_parts(parts0))

    # Strategy 2: Q1. / Question 1 / Que. 1 with conventional punctuation
    parts1 = re.split(r"(?im)^\s*(?:q|question|que)\.?\s*\d+\s*[\.\:\-\)]\s*", text)
    candidates.append(_parse_parts(parts1))

    # Strategy 3: numbered lines 1) 1. 1:
    parts2 = re.split(r"(?im)^\s*\d{1,3}\s*[\.\:\-\)]\s+", "\n" + text)
    candidates.append(_parse_parts(parts2))

    # Strategy 4: blank-line separated blocks
    parts3 = re.split(r"\n\s*\n+", text)
    if len(parts3) > 1:
        candidates.append(_parse_parts(parts3))

    # Strategy 5: "Answer:" count driven – split before each new option block start
    # when many "Correct Answer" markers exist
    ans_marks = list(re.finditer(
        r"(?i)(?:correct\s*answer|answer|ans|correct\s*option)\s*[:\-]?\s*[\(]?[a-e1-5][\)]?",
        text
    ))
    if len(ans_marks) >= 2:
        chunks = []
        # split text roughly by answer markers regions - find starts of questions
        starts = [0]
        for m in re.finditer(r"(?im)^\s*(?:q|question|que)?\.?\s*\d+\s*[\.\:\-\)]\s+", text):
            starts.append(m.start())
        starts = sorted(set(starts))
        for i, s in enumerate(starts):
            e = starts[i + 1] if i + 1 < len(starts) else len(text)
            chunk = text[s:e].strip()
            if chunk:
                chunks.append(chunk)
        candidates.append(_parse_parts(chunks))

    # Strategy 6: whole text as one (only if small)
    if len(text) < 2500:
        one = parse_question(text)
        if one:
            candidates.append([one])

    # Pick strategy that extracted the MOST valid questions
    best = []
    for cand in candidates:
        if len(cand) > len(best):
            best = cand

    # Keep every source question during upload, including repeated entries.
    deduped = best

    # Prefer the source-aware parser when it finds at least as many questions and
    # resolves more answers (including separate answer-key tables and colored DOCX options).
    try:
        structured = parse_question_text(text, deduplicate=False)
        structured_questions = structured.get("questions", [])
        structured_answered = sum(1 for q in structured_questions if "correct" in q and not q.get("answer_missing"))
        legacy_answered = sum(1 for q in deduped if "correct" in q and not q.get("answer_missing"))
        has_structured_sequence = any(
            re.search(r"\b(?:arrange|sequence|order)\b", str(q.get("question", "")), re.I)
            and len(q.get("options", [])) == 4
            for q in structured_questions
        )
        # Matching questions must prefer the source-aware parser: the legacy
        # parser can mistake List-I/List-II rows for extra poll choices and
        # return only the four A-3/B-1 style mappings, losing both lists.
        has_structured_matching = any(
            isinstance(q.get("matching_rows"), list)
            and len(q.get("matching_rows", [])) >= 2
            and len(q.get("options", [])) == 4
            for q in structured_questions
        )
        if structured_questions and (
            has_structured_sequence
            or has_structured_matching
            or (len(structured_questions) >= len(deduped) and structured_answered >= legacy_answered)
        ):
            for index, question in enumerate(structured_questions):
                if index < len(deduped):
                    for key in ("tag","book_tag","chapter_tag","timer","image_index","photo","photo_source","photo_title","photo_credit","photo_license","photo_source_url"):
                        if key in deduped[index] and key not in question:
                            question[key] = deduped[index][key]
            deduped = structured_questions
    except Exception:
        logger.exception("Source-aware question parser fallback failed")
    return deduped

def build_question_photo_caption(question, caption):
    """Add readable attribution for web-sourced quiz images without breaking Telegram Markdown."""
    source = str(question.get("photo_source") or "").strip()
    if not source:
        return str(caption)[:1024]
    title = re.sub(r"<[^>]+>", "", str(question.get("photo_title") or "")).strip()
    credit = html.unescape(re.sub(r"<[^>]+>", "", str(question.get("photo_credit") or ""))).strip()
    license_name = re.sub(r"<[^>]+>", "", str(question.get("photo_license") or "")).strip()
    source_url = str(question.get("photo_source_url") or "").strip()
    attribution = [f"📷 [Image source]({source_url})" if source_url.startswith("https://commons.wikimedia.org/") else f"📷 Source: {source}"]
    if title:
        attribution.append(title[:100])
    if credit:
        attribution.append("Author: " + credit[:100])
    if license_name:
        attribution.append("License: " + license_name[:60])
    suffix = "\\n\\n" + " · ".join(attribution)
    base = str(caption)
    return (base[:max(0, 1024-len(suffix))] + suffix)[:1024]


def clean_markdown_name(name):
    return str(name or "Unknown").replace("*", "").replace("_", "").replace("`", "").replace("[", "").replace("]", "")

def escape_markdown(text):
    text = str(text or "")
    for ch in ("_", "*", "`", "["):
        text = text.replace(ch, "\\" + ch)
    return text

async def register_user(update):
    user = update.effective_user
    if not user:
        return
    ensure_user(user.id, user.full_name, user.username)

async def is_group_admin(context, chat_id, user_id):
    try:
        member = await context.bot.get_chat_member(chat_id, user_id)
        return member.status in ("administrator", "creator")
    except Exception:
        return False

def get_lobby_text(quiz, ready_count):
    sub = escape_markdown(quiz.get("subject", "Uncategorized"))
    top = escape_markdown(quiz.get("topic", "General"))
    stime = escape_markdown(str(quiz.get("schedule_time", "Manual Start")))
    qs = len(quiz.get("questions", []))
    tm = quiz.get("timer", 30)
    mc = quiz.get("mark_correct", 4)
    mw = quiz.get("mark_wrong", -1)
    diff = escape_markdown(str(quiz.get("difficulty", "mixed")).title())
    qtype = escape_markdown(str(quiz.get("qtype", "mixed")).title())
    ready_line = f"✅ Ready players: *{ready_count}*" if ready_count else "👆 Tap *I'M READY* to join"
    return (
        f"✨🌿 *Horticulture Master Prime* ⭐✨\n"
        f"🔴 *LIVE QUIZ LOBBY*\n\n"
        f"📚 *Category:* {sub}\n"
        f"📌 *Topic:* {top}\n"
        f"📊 *Level:* {diff} · *Type:* {qtype}\n"
        f"🕤 *Starts:* {stime}\n"
        f"❓ *Questions:* {qs}\n"
        f"⏱ *Time:* {tm}s / question\n"
        f"🎯 *Marking:* +{mc:g} / {mw:g}\n\n"
        f"{ready_line}\n"
        f"🔥 Get ready — Admin will start the quiz!"
    )

def get_user_rank_title(xp):
    if xp <= 500: return "Beginner"
    if xp <= 2000: return "Intermediate"
    if xp <= 5000: return "Advanced"
    if xp <= 10000: return "Expert"
    return "Horticulture Master Prime 👑"

def official_links_markup():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🌐 Google Sites", url=GOOGLE_SITES)],
        [InlineKeyboardButton("📢 Telegram Channel", url=CHANNEL_LINK)],
        [InlineKeyboardButton("💬 Telegram Group", url=GROUP_LINK)],
        [InlineKeyboardButton("🟢 WhatsApp Group", url=WHATSAPP_LINK)],
        [InlineKeyboardButton("👤 Contact Admin", url=f"https://t.me/{ADMIN_USERNAME}")]
    ])

# =========================================================
# 🟢 COMMAND HANDLERS
# =========================================================

async def profile_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    name = update.effective_user.full_name
    username = update.effective_user.username
    user = ensure_user(update.effective_user.id, name, username)
    user["username"] = username

    current_month = datetime.datetime.now(IST_TZ).strftime("%Y-%m")
    if user.get("last_month") != current_month:
        user["monthly_xp"] = 0
        user["monthly_played"] = 0
        user["last_month"] = current_month
        needs_save = True

    xp = user.get("xp", 0)
    streak = user.get("streak", 0)
    coins = user.get("coins", 0)
    name_clean = clean_markdown_name(user.get("name", name))
    rank = get_user_rank_title(xp)
    total_correct = user.get("correct_answers", 0)
    total_wrong = user.get("wrong_answers", 0)
    total_fast = user.get("fast_answers", 0)
    total_qs = total_correct + total_wrong
    accuracy = (total_correct / total_qs * 100) if total_qs > 0 else 0
    is_prem = await is_premium(update.effective_user.id)
    stars_badge = user.get("stars_prime") or (str(update.effective_user.id) in premium_members and premium_members.get(str(update.effective_user.id), {}).get("via") == "stars")
    if is_prem and stars_badge:
        prem_badge = " ⭐ *PRIME MEMBER* (Stars)"
    elif is_prem:
        prem_badge = " ⭐ *PRIME MEMBER*"
    else:
        prem_badge = ""

    if xp <= 500:
        next_tier, next_name = 501 - xp, "Intermediate"
    elif xp <= 2000:
        next_tier, next_name = 2001 - xp, "Advanced"
    elif xp <= 5000:
        next_tier, next_name = 5001 - xp, "Expert"
    elif xp <= 10000:
        next_tier, next_name = 10001 - xp, "Horticulture Master Prime 👑"
    else:
        next_tier, next_name = 0, "Max Level"

    text = (
        f"👤 *YOUR DETAILED PROFILE*{prem_badge}\n\n"
        f"📛 *Name:* {name_clean}\n"
        f"👑 *Rank:* {rank}\n"
        f"⭐ *Student Level:* {get_user_level(xp)}\n"
        f"🔥 *Current Streak:* {streak} Days\n"
        f"🪙 *Coins:* {coins}\n"
        f"👥 *Successful Referrals:* {user.get('referrals_count', 0)}\n\n"
        f"📅 *MONTHLY STATS ({current_month})*\n"
        f"✨ *Monthly XP:* {user.get('monthly_xp', 0):g}\n"
        f"📝 *Quizzes Played:* {user.get('monthly_played', 0)}\n\n"
        f"📊 *LIFETIME ANALYTICS*\n"
        f"✨ *Total XP:* {xp:g}\n"
        f"📝 *Total Played:* {user.get('played', 0)}\n"
        f"✅ *Correct Answers:* {total_correct}\n"
        f"❌ *Wrong Answers:* {total_wrong}\n"
        f"⚡ *Fast Answers:* {total_fast}\n"
        f"🎯 *Overall Accuracy:* {accuracy:.1f}%\n\n"
    )
    badges = [ACHIEVEMENT_DEFINITIONS[key][0] for key in user.get("achievements", []) if key in ACHIEVEMENT_DEFINITIONS]
    text += f"🏅 *Badges:* {', '.join(badges) if badges else 'None unlocked yet'}\n\n"
    if user.get("last_quiz_title"):
        text += (
            f"🕒 *LAST QUIZ DETAILS*\n"
            f"📚 *Topic:* {user.get('last_quiz_title')}\n"
            f"🏆 *Score:* {user.get('last_quiz_score', 0):g}\n"
            f"✅ *Correct:* {user.get('last_quiz_correct', 0)} | ❌ *Wrong:* {user.get('last_quiz_wrong', 0)}\n\n"
        )
    history = ensure_user_quiz_history(uid)
    text += f"🗂 *Quiz Attempts:* {len(history)}\n"
    if history:
        text += "\n📚 *RECENT QUIZZES*\n"
        for attempt in reversed(history[-5:]):
            category = escape_markdown(attempt.get("category", "Uncategorized"))
            topic = escape_markdown(attempt.get("topic", "General"))
            if attempt.get("legacy_record"):
                text += f"• *{category} · {topic}* — score {attempt.get('score', 0):g} · older version saved no answer breakdown\n"
            else:
                text += (f"• *{category} · {topic}* — ✅ {attempt.get('correct', 0)}"
                         f" / ❌ {attempt.get('wrong', 0)} / ⏭ {attempt.get('unanswered', 0)}\n")
        text += "\nUse the buttons below for the full history and Excel export.\n\n"
    else:
        text += "No saved quiz attempts yet.\n\n"
    if next_tier > 0:
        text += f"🎯 *Need {next_tier:g} more XP to reach {next_name}!*"
    else:
        text += f"🌟 *You have reached the highest possible rank!*"

    try:
        markup = InlineKeyboardMarkup([
            [InlineKeyboardButton("📚 All Quiz Attempts", callback_data="my_quiz_history"),
             InlineKeyboardButton("📊 Export XLSX", callback_data="my_quiz_export")],
            [InlineKeyboardButton("🎓 Download Report Card", callback_data="student_report_card")],
            [InlineKeyboardButton("📈 Question of the Day Profile", callback_data="qod_profile")],
            [InlineKeyboardButton("🔙 Main Menu", callback_data="mainmenu")],
        ])
        msg = await update.effective_message.reply_text(text, parse_mode="Markdown", reply_markup=markup)
        track_msg(update.effective_user.id, msg.message_id)
    except Exception as e:
        logger.error(f"Failed to send profile: {e}")


QUIZ_HISTORY_PAGE_SIZE = 5


def ensure_user_quiz_history(uid):
    """Backfill score-only legacy entries where old quiz leaderboards allow it."""
    global needs_save
    user = users_data.get(str(uid), {})
    history = user.setdefault("quiz_history", [])
    if user.get("is_blocked"):
        return history
    known_legacy = {str(item.get("quiz_id")) for item in history if item.get("legacy_record")}
    added = []
    for quiz_id, quiz in quizzes.items():
        if str(quiz_id) in known_legacy:
            continue
        entry = next((row for row in quiz.get("leaderboard", []) if str(row.get("user")) == str(uid)), None)
        if not entry:
            continue
        created = float(quiz.get("created", 0) or 0)
        added.append({
            "quiz_id": str(quiz_id), "title": str(quiz.get("title", quiz.get("topic", "Quiz"))),
            "category": str(quiz.get("subject", "Uncategorized")), "topic": str(quiz.get("topic", "General")),
            "date": "Legacy score", "timestamp": created, "mode": "Legacy best score",
            "score": float(entry.get("score", 0) or 0), "correct": None, "wrong": None,
            "unanswered": None, "accuracy": None, "fast": None, "time_seconds": None,
            "questions": [], "legacy_record": True,
        })
    if added:
        history.extend(added)
        history.sort(key=lambda item: float(item.get("timestamp", 0) or 0))
        needs_save = True
    return history


def excel_column_name(index):
    name = ""
    while index:
        index, remainder = divmod(index - 1, 26)
        name = chr(65 + remainder) + name
    return name


REPORT_SESSION = "2026–2027"


def build_quiz_topic_totals(history):
    """Aggregate all known answer counts by category and topic."""
    grouped = {}
    overall = {"attempts": 0, "correct": 0, "wrong": 0, "unanswered": 0, "score": 0.0}
    for attempt in history:
        category = str(attempt.get("category") or "Uncategorized")
        topic = str(attempt.get("topic") or "General")
        key = (category, topic)
        bucket = grouped.setdefault(key, {"attempts": 0, "correct": 0, "wrong": 0, "unanswered": 0, "score": 0.0, "known": 0})
        bucket["attempts"] += 1
        overall["attempts"] += 1
        for metric in ("correct", "wrong", "unanswered"):
            value = attempt.get(metric)
            if value is not None:
                bucket[metric] += int(value or 0)
                overall[metric] += int(value or 0)
        if attempt.get("correct") is not None or attempt.get("wrong") is not None:
            bucket["known"] += 1
        bucket["score"] += float(attempt.get("score") or 0)
        overall["score"] += float(attempt.get("score") or 0)
    return grouped, overall


def grouped_report_rows(history):
    grouped, overall = build_quiz_topic_totals(history)
    rows = [[f"Horticulture Master Report Session {REPORT_SESSION}"],
            ["Category", "Topic", "Quiz attempts", "Positive (correct)", "Negative (wrong)", "Unanswered", "Net correct", "Score total", "Breakdown available"]]
    categories = {}
    for (category, topic), data in sorted(grouped.items(), key=lambda item: (item[0][0].casefold(), item[0][1].casefold())):
        rows.append([category, topic, data["attempts"], data["correct"], data["wrong"], data["unanswered"],
                     data["correct"] - data["wrong"], data["score"], data["known"]])
        cat = categories.setdefault(category, {"attempts": 0, "correct": 0, "wrong": 0, "unanswered": 0, "score": 0.0, "known": 0})
        for field in cat:
            cat[field] += data[field]
    for category, data in sorted(categories.items(), key=lambda item: item[0].casefold()):
        rows.append([f"{category} TOTAL", "", data["attempts"], data["correct"], data["wrong"], data["unanswered"],
                     data["correct"] - data["wrong"], data["score"], data["known"]])
    rows.append(["ALL CATEGORIES TOTAL", "", overall["attempts"], overall["correct"], overall["wrong"], overall["unanswered"],
                 overall["correct"] - overall["wrong"], overall["score"], sum(x["known"] for x in grouped.values())])
    return rows, grouped, overall


def minimal_xlsx_workbook(sheets):
    """Create a basic standards-compliant XLSX if openpyxl is not installed."""
    from xml.sax.saxutils import escape
    output = BytesIO()
    sheet_xml = []
    safe_names = []
    for sheet_name, rows in sheets:
        safe_names.append(sheet_name)
        row_xml = []
        for row_index, row in enumerate(rows, 1):
            cells = []
            for col_index, value in enumerate(row, 1):
                ref = f"{excel_column_name(col_index)}{row_index}"
                if value is None:
                    cells.append(f'<c r="{ref}"/>')
                elif isinstance(value, (int, float)) and not isinstance(value, bool):
                    cells.append(f'<c r="{ref}" t="n"><v>{value}</v></c>')
                else:
                    text_value = re.sub(r"[\x00-\x08\x0B\x0C\x0E-\x1F]", "", str(value))
                    cells.append(f'<c r="{ref}" t="inlineStr"><is><t xml:space="preserve">{escape(text_value)}</t></is></c>')
            row_xml.append(f'<row r="{row_index}">{"".join(cells)}</row>')
        sheet_xml.append(f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>{"".join(row_xml)}</sheetData></worksheet>')
    workbook_sheets = "".join(
        f'<sheet name="{escape(name, {chr(34): "&quot;"})}" sheetId="{index}" r:id="rId{index}"/>'
        for index, name in enumerate(safe_names, 1)
    )
    workbook_xml = f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>{workbook_sheets}</sheets></workbook>'
    relationships = "".join(
        f'<Relationship Id="rId{index}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{index}.xml"/>'
        for index in range(1, len(sheets) + 1)
    )
    content_overrides = "".join(
        f'<Override PartName="/xl/worksheets/sheet{index}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        for index in range(1, len(sheets) + 1)
    )
    content_types = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                     '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                     '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                     '<Default Extension="xml" ContentType="application/xml"/>'
                     '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
                     + content_overrides + '</Types>')
    root_rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                 '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                 '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
                 '</Relationships>')
    workbook_rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                     '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                     + relationships + '</Relationships>')
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", content_types)
        archive.writestr("_rels/.rels", root_rels)
        archive.writestr("xl/workbook.xml", workbook_xml)
        archive.writestr("xl/_rels/workbook.xml.rels", workbook_rels)
        for index, xml in enumerate(sheet_xml, 1):
            archive.writestr(f"xl/worksheets/sheet{index}.xml", xml)
    output.seek(0)
    return output


def minimal_user_quiz_xlsx(history):
    headers = ["Date", "Category", "Topic", "Quiz", "Mode", "Score", "Correct", "Wrong", "Unanswered", "Accuracy %", "Fast", "Time (seconds)"]
    summary_rows = [[f"Horticulture Master Report Session {REPORT_SESSION}"], headers]
    totals = {"score": 0.0, "correct": 0, "wrong": 0, "unanswered": 0, "fast": 0, "time_seconds": 0.0}
    sheets = []
    used = {"Quiz Summary"}
    for index, attempt in enumerate(history, 1):
        summary_rows.append([
            attempt.get("date", ""), attempt.get("category", "Uncategorized"), attempt.get("topic", "General"),
            attempt.get("title", attempt.get("topic", "Quiz")), attempt.get("mode", "Quiz"), attempt.get("score", 0),
            attempt.get("correct"), attempt.get("wrong"), attempt.get("unanswered"), attempt.get("accuracy"),
            attempt.get("fast"), attempt.get("time_seconds"),
        ])
        for key in totals:
            totals[key] += attempt.get(key, 0) or 0
        raw_name = f"{index}_{attempt.get('topic', 'Quiz')}"
        sheet_name = re.sub(r"[\\/*?:\[\]]", "_", raw_name)[:31] or f"Quiz_{index}"
        base_name, suffix = sheet_name, 2
        while sheet_name in used:
            tail = f"_{suffix}"
            sheet_name = base_name[:31 - len(tail)] + tail
            suffix += 1
        used.add(sheet_name)
        rows = [
            ["Quiz Attempt", attempt.get("title", attempt.get("topic", "Quiz"))],
            ["Category", attempt.get("category", "Uncategorized")],
            ["Topic", attempt.get("topic", "General")], ["Date", attempt.get("date", "")],
            ["Mode", attempt.get("mode", "Quiz")], ["Score", attempt.get("score", 0)],
            ["Correct / Wrong / Unanswered", f"{attempt.get('correct', '—')} / {attempt.get('wrong', '—')} / {attempt.get('unanswered', '—')}"],
            [], ["Question #", "Tag", "Question", "Selected option", "Correct option", "Result", "Seconds", "Explanation"],
        ]
        if attempt.get("legacy_record"):
            rows.append(["Legacy attempt", "The older version saved only a best score for this quiz; per-question results were not stored."])
        for item in attempt.get("questions", []):
            rows.append([item.get("number", ""), item.get("tag", ""), item.get("question", ""),
                         item.get("selected_option", ""), item.get("correct_option", ""), item.get("status", "Unanswered"),
                         item.get("seconds", ""), item.get("explanation", "")])
        sheets.append((sheet_name, rows))
    summary_rows.extend([
        [], ["ALL QUIZZES TOTAL", "", "", "", "", totals["score"], totals["correct"], totals["wrong"], totals["unanswered"], "", totals["fast"], totals["time_seconds"]]
    ])
    topic_rows, grouped, overall = grouped_report_rows(history)
    analytics_rows = [[f"Analytics · Session {REPORT_SESSION}"], ["Category / Topic", "Positive", "Negative", "Visual (█ = 1 answer)"]]
    for (category, topic), data in sorted(grouped.items(), key=lambda item: (item[0][0].casefold(), item[0][1].casefold())):
        analytics_rows.append([f"{category} · {topic}", data["correct"], data["wrong"],
                               f"+ {'█' * min(data['correct'], 40)}  - {'█' * min(data['wrong'], 40)}"])
    analytics_rows.append(["ALL CATEGORIES", overall["correct"], overall["wrong"],
                           f"+ {'█' * min(overall['correct'], 40)}  - {'█' * min(overall['wrong'], 40)}"])
    return minimal_xlsx_workbook([("Quiz Summary", summary_rows), ("Category Topic Summary", topic_rows)] + sheets + [("Analytics", analytics_rows)])


def quiz_history_keyboard(page, page_count):
    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton("⬅️ Previous", callback_data=f"quiz_history_page|{page - 1}"))
    if page + 1 < page_count:
        nav.append(InlineKeyboardButton("Next ➡️", callback_data=f"quiz_history_page|{page + 1}"))
    rows = [nav] if nav else []
    rows.append([InlineKeyboardButton("📊 Export XLSX", callback_data="my_quiz_export")])
    rows.append([InlineKeyboardButton("👤 Profile", callback_data="show_profile"),
                 InlineKeyboardButton("🔙 Main Menu", callback_data="mainmenu")])
    return InlineKeyboardMarkup(rows)


def question_tags_keyboard(quiz_id, quiz, page=0):
    questions = quiz.get("questions", [])
    page_size = 10
    page_count = max(1, (len(questions) + page_size - 1) // page_size)
    page = max(0, min(int(page), page_count - 1))
    start = page * page_size
    rows = []
    for index in range(start, min(start + page_size, len(questions))):
        tag = str(questions[index].get("tag", ""))
        label = f"Q{index + 1} · {tag[:25]}" if tag else f"Q{index + 1} · No tag"
        rows.append([InlineKeyboardButton(label, callback_data=f"eq_tag_edit|{quiz_id}|{index}")])
    nav = []
    if page:
        nav.append(InlineKeyboardButton("⬅️ Previous", callback_data=f"eq_tags_page|{quiz_id}|{page - 1}"))
    if page + 1 < page_count:
        nav.append(InlineKeyboardButton("Next ➡️", callback_data=f"eq_tags_page|{quiz_id}|{page + 1}"))
    if nav:
        rows.append(nav)
    rows.append([InlineKeyboardButton("🔙 Quiz Edit", callback_data=f"editquiz|{quiz_id}")])
    return InlineKeyboardMarkup(rows), page, page_count


async def show_quiz_history(update: Update, context: ContextTypes.DEFAULT_TYPE, page=0):
    uid = str(update.effective_user.id)
    history = ensure_user_quiz_history(uid)
    page_count = max(1, (len(history) + QUIZ_HISTORY_PAGE_SIZE - 1) // QUIZ_HISTORY_PAGE_SIZE)
    page = max(0, min(int(page), page_count - 1))
    start = page * QUIZ_HISTORY_PAGE_SIZE
    chunk = list(reversed(history))[start:start + QUIZ_HISTORY_PAGE_SIZE]
    if not chunk:
        body = "No quiz attempts have been saved yet. New attempts will appear here after a quiz is completed."
    else:
        lines = ["📚 *YOUR QUIZ HISTORY*", f"Page {page + 1}/{page_count} · {len(history)} attempts", ""]
        for attempt in chunk:
            category = escape_markdown(attempt.get("category", "Uncategorized"))
            topic = escape_markdown(attempt.get("topic", "General"))
            date = escape_markdown(attempt.get("date", ""))
            if attempt.get("legacy_record"):
                lines.append(
                    f"*{category} · {topic}*\n{date} · best saved score {attempt.get('score', 0):g}\n"
                    "The older version did not keep correct/wrong answer details.\n"
                )
                continue
            lines.append(
                f"*{category} · {topic}*\n"
                f"{date} · {escape_markdown(attempt.get('mode', 'Quiz'))}\n"
                f"✅ {attempt.get('correct', 0)} correct · ❌ {attempt.get('wrong', 0)} wrong · "
                f"⏭ {attempt.get('unanswered', 0)} skipped\n"
                f"Score {attempt.get('score', 0):g} · Accuracy {attempt.get('accuracy', 0):.1f}%\n"
            )
        body = "\n".join(lines)
    markup = quiz_history_keyboard(page, page_count)
    target = update.callback_query.message if update.callback_query else update.effective_message
    if update.callback_query:
        try:
            await target.edit_text(body, parse_mode="Markdown", reply_markup=markup)
        except Exception:
            await target.reply_text(body, parse_mode="Markdown", reply_markup=markup)
    else:
        await target.reply_text(body, parse_mode="Markdown", reply_markup=markup)


async def quizhistory_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type != "private":
        await update.effective_message.reply_text("Open the bot in private chat to view your personal quiz history.")
        return
    await show_quiz_history(update, context, 0)


def sync_create_user_quiz_xlsx(uid):
    history = ensure_user_quiz_history(uid)
    if not history:
        return None
    if not HAS_OPENPYXL:
        return minimal_user_quiz_xlsx(history)
    workbook = Workbook()
    summary = workbook.active
    summary.title = "Quiz Summary"
    summary_headers = ["Date", "Category", "Topic", "Quiz", "Mode", "Score", "Correct", "Wrong", "Unanswered", "Accuracy %", "Fast", "Time (seconds)"]
    summary.append([f"Horticulture Master Report Session {REPORT_SESSION}"])
    summary.append(summary_headers)
    header_fill = PatternFill("solid", fgColor="006400")
    header_font = Font(bold=True, color="FFFFFF")
    for cell in summary[2]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center")

    used_titles = {"Quiz Summary"}
    totals = {"score": 0.0, "correct": 0, "wrong": 0, "unanswered": 0, "fast": 0, "time_seconds": 0.0}
    for index, attempt in enumerate(history, 1):
        summary.append([
            attempt.get("date", ""), attempt.get("category", "Uncategorized"), attempt.get("topic", "General"),
            attempt.get("title", attempt.get("topic", "Quiz")), attempt.get("mode", "Quiz"), attempt.get("score", 0),
            attempt.get("correct", 0), attempt.get("wrong", 0), attempt.get("unanswered", 0),
            attempt.get("accuracy", 0), attempt.get("fast", 0), attempt.get("time_seconds", 0),
        ])
        for key in totals:
            totals[key] += attempt.get(key, 0) or 0

        raw_name = f"{index}_{attempt.get('topic', 'Quiz')}"
        sheet_name = re.sub(r"[\\/*?:\[\]]", "_", raw_name)[:31] or f"Quiz_{index}"
        base_name, suffix = sheet_name, 2
        while sheet_name in used_titles:
            tail = f"_{suffix}"
            sheet_name = base_name[:31-len(tail)] + tail
            suffix += 1
        used_titles.add(sheet_name)
        sheet = workbook.create_sheet(sheet_name)
        sheet.append(["Quiz Attempt", attempt.get("title", attempt.get("topic", "Quiz"))])
        sheet.append(["Category", attempt.get("category", "Uncategorized")])
        sheet.append(["Topic", attempt.get("topic", "General")])
        sheet.append(["Date", attempt.get("date", "")])
        sheet.append(["Mode", attempt.get("mode", "Quiz")])
        sheet.append(["Score", attempt.get("score", 0)])
        sheet.append(["Correct / Wrong / Unanswered", f"{attempt.get('correct', 0)} / {attempt.get('wrong', 0)} / {attempt.get('unanswered', 0)}"])
        sheet.append([])
        detail_headers = ["Question #", "Tag", "Question", "Selected option", "Correct option", "Result", "Seconds", "Explanation"]
        sheet.append(detail_headers)
        for cell in sheet[sheet.max_row]:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center", wrap_text=True)
        if attempt.get("legacy_record"):
            sheet.append(["Legacy attempt", "The older version saved only a best score for this quiz; per-question results were not stored."])
        for item in attempt.get("questions", []):
            sheet.append([
                item.get("number", ""), item.get("tag", ""), item.get("question", ""),
                item.get("selected_option", ""), item.get("correct_option", ""), item.get("status", "Unanswered"),
                item.get("seconds", ""), item.get("explanation", ""),
            ])
        for col, width in enumerate([12, 22, 55, 35, 35, 16, 13, 55], 1):
            sheet.column_dimensions[chr(64 + col)].width = width
        sheet.freeze_panes = "A10"
        sheet.auto_filter.ref = f"A9:H{max(9, sheet.max_row)}"
        for row in sheet.iter_rows(min_row=10):
            for cell in row:
                cell.alignment = Alignment(vertical="top", wrap_text=True)

    summary.append([])
    summary.append(["ALL QUIZZES TOTAL", "", "", "", "", totals["score"], totals["correct"], totals["wrong"], totals["unanswered"], "", totals["fast"], totals["time_seconds"]])
    for cell in summary[summary.max_row]:
        cell.fill = header_fill
        cell.font = header_font
    for column, width in {"A": 16, "B": 22, "C": 24, "D": 35, "E": 18, "F": 14, "G": 12, "H": 12, "I": 15, "J": 14, "K": 12, "L": 18}.items():
        summary.column_dimensions[column].width = width
    summary.freeze_panes = "A3"
    summary.auto_filter.ref = f"A2:L{len(history)+2}"

    topic_rows, grouped, overall = grouped_report_rows(history)
    topic_sheet = workbook.create_sheet("Category Topic Summary")
    for row in topic_rows:
        topic_sheet.append(row)
    for cell in topic_sheet[2]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", wrap_text=True)
    for row in topic_sheet.iter_rows(min_row=3):
        if str(row[0].value or "").endswith("TOTAL"):
            for cell in row:
                cell.font = Font(bold=True)
                cell.fill = PatternFill("solid", fgColor="E2F0D9")
    for col, width in {"A": 30, "B": 30, "C": 16, "D": 20, "E": 18, "F": 16, "G": 16, "H": 16, "I": 20}.items():
        topic_sheet.column_dimensions[col].width = width
    topic_sheet.freeze_panes = "A3"
    topic_sheet.auto_filter.ref = f"A2:I{topic_sheet.max_row}"

    analytics = workbook.create_sheet("Analytics")
    analytics.append([f"Horticulture Master Analytics · Session {REPORT_SESSION}"])
    analytics.append(["Category / Topic", "Positive (correct)", "Negative (wrong)"])
    chart_rows = []
    for (category, topic), data in sorted(grouped.items(), key=lambda item: (item[0][0].casefold(), item[0][1].casefold())):
        chart_rows.append([f"{category} · {topic}", data["correct"], data["wrong"]])
    chart_rows.append(["ALL CATEGORIES", overall["correct"], overall["wrong"]])
    for row in chart_rows:
        analytics.append(row)
    for cell in analytics[2]:
        cell.fill = header_fill
        cell.font = header_font
    analytics.column_dimensions["A"].width = 42
    analytics.column_dimensions["B"].width = 22
    analytics.column_dimensions["C"].width = 22
    analytics.freeze_panes = "A3"
    if chart_rows:
        chart = BarChart()
        chart.type = "bar"
        chart.style = 10
        chart.title = f"Positive and negative answers · {REPORT_SESSION}"
        chart.y_axis.title = "Category / topic"
        chart.x_axis.title = "Answer count"
        chart.height = max(8, min(18, 4 + len(chart_rows) * 0.35))
        chart.width = 24
        data_ref = Reference(analytics, min_col=2, max_col=3, min_row=2, max_row=analytics.max_row)
        labels_ref = Reference(analytics, min_col=1, min_row=3, max_row=analytics.max_row)
        chart.add_data(data_ref, titles_from_data=True)
        chart.set_categories(labels_ref)
        analytics.add_chart(chart, "E2")
    output = BytesIO()
    workbook.save(output)
    output.seek(0)
    return output

async def tutor_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Prime-only, private horticulture tutor. The command is intentionally not in public menus."""
    global needs_save
    uid = update.effective_user.id
    if not system_data.get("feat_ai_tutor", True):
        await update.effective_message.reply_text("AI tutor is currently disabled.")
        return
    if update.effective_chat.type != "private" or (uid != ADMIN_ID and not await is_premium(uid)):
        await update.effective_message.reply_text("The AI tutor is available to Prime members in private chat.")
        return
    question = normalize(" ".join(context.args or []))
    if not question:
        await update.effective_message.reply_text("Ask a horticulture question after /tutor. Example: /tutor explain guava layering")
        return
    if len(question) > 1200:
        await update.effective_message.reply_text("Please keep each question under 1,200 characters.")
        return
    user = ensure_user(uid, update.effective_user.full_name, update.effective_user.username)
    today = datetime.datetime.now(IST_TZ).date().isoformat()
    usage = user.setdefault("tutor_usage", {"date": today, "count": 0})
    if usage.get("date") != today:
        usage.update({"date": today, "count": 0})
    if uid != ADMIN_ID and int(usage.get("count", 0)) >= 5:
        await update.effective_message.reply_text("Daily tutor limit reached (5 questions). Try again tomorrow.")
        return
    try:
        answer = await asyncio.to_thread(sync_call_ai_provider, ai_provider_for_category("telegram_assistant"), question)
        usage["count"] = int(usage.get("count", 0)) + 1
        needs_save = True
        await update.effective_message.reply_text(answer)
    except Exception as exc:
        logger.warning("AI tutor request failed (%s)", exc.__class__.__name__)
        await update.effective_message.reply_text("AI tutor is unavailable. Ask the admin to configure an AI provider.")

async def assistant_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if update.effective_chat.type != "private":
        await update.effective_message.reply_text("Horticulture Master Assistant works in private chat only.")
        return
    if uid != ADMIN_ID:
        await update.effective_message.reply_text("Horticulture Master Assistant is available to the admin only.")
        return
    question = normalize(" ".join(context.args or []))
    if question:
        if len(question) > 2000:
            await update.effective_message.reply_text("Please keep each question under 2,000 characters.")
            return
        await answer_with_ai(update, question)
    else:
        creation[uid] = {"mode": "wait_assistant_prompt"}
        await update.effective_message.reply_text("Send one horticulture question, up to 2,000 characters.")

async def invite_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Generate personal referral link."""
    if not system_data.get("feat_referral", True):
        await update.effective_message.reply_text("Referral system is currently disabled by Admin.")
        return
    uid = update.effective_user.id
    ensure_user(uid, update.effective_user.full_name, update.effective_user.username)
    global bot_username
    if not bot_username:
        me = await context.bot.get_me()
        bot_username = me.username
    link = f"https://t.me/{bot_username}?start=ref_{uid}"
    user = users_data[str(uid)]
    text = (
        f"🎁 *Your Personal Invite Link*\n\n"
        f"Share this link with your friends / college group:\n"
        f"`{link}`\n\n"
        f"When a friend joins using your link **and plays at least one quiz**, you will receive *{REFERRAL_REWARD_COINS} coins*.\n\n"
        f"📊 Your successful referrals: *{user.get('referrals_count', 0)}*\n"
        f"🪙 Your current coins: *{user.get('coins', 0)}*"
    )
    markup = InlineKeyboardMarkup([
        [InlineKeyboardButton("📤 Share Link", url=f"https://t.me/share/url?url={link}&text=Join%20Horticulture%20Master%20Prime%20Quiz%20Bot!")]
    ])
    await update.effective_message.reply_text(text, parse_mode="Markdown", reply_markup=markup)

async def privacy_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = (
        "🔒 *Privacy Policy – Horticulture Master Prime*\n\n"
        "We store only the data needed for quizzes and rankings:\n"
        "• Your Telegram ID, name, username\n"
        "• Quiz scores, XP, streak, coins\n"
        "• Referral information (if any)\n"
        "• Your phone number only if you voluntarily share your own contact through Telegram; it is used for account verification and is not public.\n\n"
        "We do **not** sell data. Group messages are never stored permanently.\n\n"
        "Commands:\n"
        "• /deletedata – Request permanent deletion of your data\n"
        "• /privacy – Show this message again\n\n"
        "For any concern contact Admin: @" + escape_markdown(ADMIN_USERNAME)
    )
    await update.effective_message.reply_text(text, parse_mode="Markdown")

async def deletedata_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    if uid not in users_data:
        await update.effective_message.reply_text("No data found for you.")
        return
    # soft delete – mark blocked + clear sensitive
    users_data[uid]["is_blocked"] = True
    users_data[uid]["name"] = "Deleted User"
    users_data[uid]["username"] = ""
    users_data[uid]["topic_stats"] = {}
    users_data[uid]["quiz_history"] = []
    for key in ("phone_number", "phone_verified", "phone_verified_at", "phone_share_source"):
        users_data[uid].pop(key, None)
    global needs_save
    needs_save = True
    await update.effective_message.reply_text(
        "✅ Your personal data has been marked for deletion / anonymized.\n"
        "You will no longer appear on public leaderboards.\n"
        "Contact Admin if you need complete removal from database."
    )

async def backup_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    try:
        await context.bot.send_chat_action(chat_id=update.effective_chat.id, action="upload_document")
        await save_db_sync()
        with open(DB_FILE, "rb") as db_file:
            await context.bot.send_document(
                chat_id=update.effective_chat.id,
                document=db_file,
                caption="💾 *Database Backup Completed!*",
                parse_mode="Markdown"
            )
    except Exception as e:
        await update.effective_message.reply_text(f"❌ Backup failed: {e}")

async def clear_chat_action(uid, chat_id, context):
    if uid in bot_message_tracker:
        for mid in list(bot_message_tracker[uid]):
            try:
                await context.bot.delete_message(chat_id=chat_id, message_id=mid)
            except Exception:
                pass
        bot_message_tracker[uid].clear()
    st = creation.get(uid)
    if st and "chat_msgs" in st:
        for mid in st["chat_msgs"]:
            try:
                await context.bot.delete_message(chat_id=chat_id, message_id=mid)
            except Exception:
                pass
        st["chat_msgs"] = []
    try:
        await context.bot.send_chat_action(chat_id=chat_id, action="typing")
    except Exception:
        pass
    anim_msg = await light_anim(context, chat_id, [
        "🧹 *Cleaning Chat...*",
        "♻️ *Removing old messages...*",
        "✨ *Chat Cleaned Successfully!*"
    ], delay=0.4)
    await asyncio.sleep(0.8)
    if anim_msg:
        try:
            await context.bot.delete_message(chat_id=chat_id, message_id=anim_msg.message_id)
        except Exception:
            pass

async def clear_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    chat_id = update.effective_chat.id
    if update.effective_message:
        try:
            await update.effective_message.delete()
        except Exception:
            pass
    await clear_chat_action(uid, chat_id, context)
    msg = await context.bot.send_message(
        chat_id,
        "🌱 *Horticulture Master Prime* v37.0\n\n"
        "✅ Referral / Invite System\n✅ Question Generator (Admin)\n✅ MS Word Reports\n✅ Auto-Scheduler\n✅ Privacy Controls\n\n"
        "👇 Select an option:",
        parse_mode="Markdown", reply_markup=main_menu(uid)
    )
    track_msg(uid, msg.message_id)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Main entry – force channel join (English) + handle referral deep-link."""
    global needs_save, bot_username
    uid = update.effective_user.id
    if await is_banned(uid):
        return

    user = update.effective_user
    ensure_user(uid, user.full_name, user.username)
    creation.pop(uid, None)

    # ---- Handle referral deep link ----
    ref_id = None
    if context.args:
        arg = context.args[0]
        if arg.startswith("ref_"):
            try:
                ref_id = int(arg.replace("ref_", ""))
            except Exception:
                pass

    if ref_id and ref_id != uid and system_data.get("feat_referral", True):
        u = users_data[str(uid)]
        if not u.get("referred_by"):
            u["referred_by"] = ref_id
            needs_save = True
            # notify referrer later when friend plays quiz

    # ---- Force Channel Join (English) ----
    # Keep /start available so guests can always see the join flow and menu.
    if system_data.get("feat_channel_force", True) and uid != ADMIN_ID:
        in_channel = await is_channel_member(context, uid)
        in_group = await is_required_group_member(context, uid)
        if not (in_channel and in_group):
            if not in_channel:
                prompt = "Please join the official channel first, then join the quiz group."
            else:
                prompt = "Channel membership verified. Please join the quiz group next."
            markup = InlineKeyboardMarkup([
                [InlineKeyboardButton("📢 Join Official Channel", url=CHANNEL_LINK)],
                [InlineKeyboardButton("💬 Join Quiz Group", url=GROUP_LINK)],
                [InlineKeyboardButton("✅ Verify Both", callback_data="verify_channel")]
            ])
            await context.bot.send_message(
                uid,
                f"🌿 *Welcome to Horticulture Master Prime!*\n\n{prompt}\n\nJoin both, then tap Verify.",
                parse_mode="Markdown",
                reply_markup=markup,
                disable_web_page_preview=True
            )
            return

    # ---- Normal start flow ----
    if update.effective_message:
        try:
            await update.effective_message.delete()
        except Exception:
            pass

    # Notify admin of new start (non-admin)
    if uid != ADMIN_ID:
        try:
            await context.bot.send_message(
                ADMIN_ID,
                f"🔔 *NEW USER STARTED*\n\n"
                f"👤 {clean_markdown_name(user.full_name)}\n"
                f"🆔 `{uid}`\n"
                f"💬 @{user.username or 'No Username'}\n"
                f"📎 Referral: {ref_id or 'None'}",
                parse_mode="Markdown"
            )
        except Exception:
            pass

    # Guest landing page: show the Prime feature catalogue, not private quiz content.
    if not (await is_premium(uid) or uid == ADMIN_ID or uid in approved_users):
        name = clean_markdown_name(user.full_name or "Friend")
        feature_count = sum(len(items) for _, items in PRIME_FEATURE_GROUPS.values())
        await context.bot.send_message(
            update.effective_chat.id,
            f"👋 *Welcome, {name}!*\n\n"
            "🌿 *HORTICULTURE MASTER PRIME*\n"
            "Explore the complete toolkit, grouped by purpose. Each feature includes a short description.\n\n"
            f"📚 *{feature_count} listed tools* across {len(PRIME_FEATURE_GROUPS)} categories.\n"
            "🔐 Prime membership is needed to activate Prime tools. Your quizzes remain private to their owner.",
            parse_mode="Markdown",
            reply_markup=public_menu()
        )
        return

    # Full access menu – personalized
    u = users_data.get(str(uid), {})
    name = clean_markdown_name(user.full_name or "Friend")
    coins = u.get("coins", 0)
    welcome = (
        f"🌱 *Welcome, {name}!*\n"
                f"*Horticulture Master Prime* v37.0\n\n"
        f"🪙 Your coins: *{coins}*\n"
        f"🎁 Invite friends → earn *{REFERRAL_REWARD_COINS} coins* each (/invite)\n"
        f"⭐ Buy 1-month Prime with *{STARS_PRIME_COST} Telegram Stars*\n"
        f"⏱️ In live quiz: spend *{EXTEND_TIME_COST} coins* for +{EXTEND_TIME_SECONDS}s\n\n"
        f"✅ Create Quiz · Schedule · Broadcast · Reports\n"
        f"👇 Select an option:"
    )
    msg = await context.bot.send_message(
        update.effective_chat.id,
        welcome,
        parse_mode="Markdown",
        reply_markup=main_menu(uid, True)
    )
    track_msg(uid, msg.message_id)
    await send_effect(context, update.effective_chat.id, "start")
    await send_effect(context, update.effective_chat.id, "welcome")

async def list_users_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    text = "👥 USERS WHO STARTED THE BOT:\n\n"
    count = 0
    for uid, data in users_data.items():
        prem = " ⭐" if await is_premium(int(uid)) else ""
        text += f"👤 {clean_markdown_name(data.get('name', 'Unknown'))} (@{data.get('username', 'No_User')}) ID:{uid}{prem}\n"
        count += 1
    final_text = f"📊 *Total Users:* {count}\n\n" + text
    if len(final_text) > 4000:
        for x in range(0, len(final_text), 4000):
            await update.effective_message.reply_text(final_text[x:x + 4000], parse_mode="Markdown")
    else:
        await update.effective_message.reply_text(final_text, parse_mode="Markdown")

async def approve_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global needs_save
    if update.effective_user.id != ADMIN_ID:
        return
    if not context.args:
        await update.effective_message.reply_text("⚠️ Usage: /approve USER_ID [mobile]", parse_mode="Markdown")
        return
    try:
        target = int(context.args[0])
        mobile = context.args[1] if len(context.args) > 1 else "Not provided"
        uid_str = str(target)
        premium_members[uid_str] = {
            "name": users_data.get(uid_str, {}).get("name", "Unknown"),
            "date": datetime.datetime.now(IST_TZ).strftime("%d-%m-%Y"),
            "mobile": mobile,
            "uid": target,
            "status": "active"
        }
        if target not in approved_users:
            approved_users.append(target)
        needs_save = True
        await update.effective_message.reply_text(f"✅ User {target} is now *⭐ PRIME MEMBER*.", parse_mode="Markdown")
        try:
            await context.bot.send_message(
                target,
                f"🟢 *Good News!*\n\nAdmin @{escape_markdown(ADMIN_USERNAME)} has activated your *⭐ Horticulture Master Prime Membership*.\n\nYou can now use all advanced features. Send /start to begin.",
                parse_mode="Markdown"
            )
        except Exception:
            pass
    except Exception:
        await update.effective_message.reply_text("❌ Invalid User ID.")

async def revoke_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global needs_save
    if update.effective_user.id != ADMIN_ID:
        return
    if not context.args:
        await update.effective_message.reply_text("⚠️ Usage: /revoke USER_ID", parse_mode="Markdown")
        return
    try:
        target = int(context.args[0])
        uid_str = str(target)
        if uid_str in premium_members:
            premium_members.pop(uid_str, None)
        if target in approved_users:
            approved_users.remove(target)
        needs_save = True
        await update.effective_message.reply_text(f"❌ User {target} Prime access revoked.", parse_mode="Markdown")
    except Exception:
        await update.effective_message.reply_text("❌ Invalid User ID.")

async def register_group(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global needs_save
    chat, user = update.effective_chat, update.effective_user
    if not chat or chat.type not in ("group", "supergroup"):
        await update.effective_message.reply_text("⚠️ Please use this command inside a group.")
        return
    if user.id != ADMIN_ID and not await is_group_admin(context, chat.id, user.id):
        await update.effective_message.reply_text("❌ Only group admins can register.")
        return
    group_record = saved_groups.setdefault(str(chat.id), {})
    group_record.update({
        "title": chat.title or str(chat.id),
        "type": chat.type,
        "registered_by": user.id,
    })
    group_record["bot_status"] = "active"
    needs_save = True
    await update.effective_message.reply_text(
        f"✅ Group Registered!\n\n📢 {escape_markdown(chat.title)}\n🆔 {chat.id}",
        parse_mode="Markdown"
    )

async def unregister_group(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global needs_save
    chat, user = update.effective_chat, update.effective_user
    if not chat or chat.type not in ("group", "supergroup"):
        return
    if user.id != ADMIN_ID and not await is_group_admin(context, chat.id, user.id):
        return
    gid = str(chat.id)
    if gid in saved_groups:
        saved_groups.pop(gid, None)
        needs_save = True
        await update.effective_message.reply_text("✅ Group unregistered.")

def store_leaderboard_view(view_id, snapshot):
    now = time.time()
    for key, saved in list(leaderboard_views.items()):
        if now - float(saved.get("created", now)) > 21600:
            leaderboard_views.pop(key, None)
    while len(leaderboard_views) >= 80:
        oldest = min(leaderboard_views, key=lambda key: leaderboard_views[key].get("created", 0))
        leaderboard_views.pop(oldest, None)
    snapshot["created"] = now
    leaderboard_views[str(view_id)] = snapshot


def render_leaderboard_view(view_id, mode="10", page=0):
    snapshot = leaderboard_views.get(str(view_id))
    if not snapshot:
        return "This leaderboard has expired. Run /rank or complete a new quiz to open a fresh leaderboard.", None

    mode = "all" if str(mode).lower() == "all" else "20" if str(mode) == "20" else "10"
    rows = snapshot.get("ranking", [])
    total = len(rows)
    page_size = 15
    if mode == "all":
        pages = max(1, (total + page_size - 1) // page_size)
        page = max(0, min(int(page or 0), pages - 1))
        start = page * page_size
        end = min(total, start + page_size)
    else:
        page = 0
        pages = 1
        start = 0
        end = min(total, int(mode))

    lines = list(snapshot.get("header", []))
    if lines and lines[-1] != "":
        lines.append("")
    is_live_quiz = snapshot.get("kind") == "live"
    label = "LEADERBOARD" if is_live_quiz else ("All Participants" if mode == "all" else f"Top {mode}")
    lines.append(f"🏆 *{label}*")
    if mode == "all" and total:
        lines.append(f"_Showing {start + 1}–{end} of {total} participants · Page {page + 1}/{pages}_")
    lines.append("")

    for rank, player in enumerate(rows[start:end], start + 1):
        medal = "🥇" if rank == 1 else "🥈" if rank == 2 else "🥉" if rank == 3 else f"{rank}."
        name = clean_markdown_name(player.get("name") or "Student")
        if snapshot.get("kind") == "xp":
            rank_title = get_user_rank_title(player.get("xp", 0))
            xp_code = chr(96) + str(f"{player.get('xp', 0):g}") + chr(96)
            streak_code = chr(96) + str(player.get("streak", 0)) + chr(96)
            lines.append(f"{medal} *{name}*\n   {escape_markdown(rank_title)} · XP: {xp_code} · 🔥 {streak_code}")
        else:
            lines.append(
                f"{medal} *{name}* — *{player.get('score', 0):g} pts*\n"
                f"   ✅ {player.get('correct', 0)} · ❌ {player.get('wrong', 0)} · ⚡ {player.get('fast', 0)} · ⏱ {format_time(player.get('time', 0))}"
            )
        lines.append("")

    if not total:
        lines.append("No participants are ranked yet.")

    buttons = []
    if not is_live_quiz:
        buttons.append([
            InlineKeyboardButton("Top 10", callback_data=f"lbview|{view_id}|10|0"),
            InlineKeyboardButton("Top 20", callback_data=f"lbview|{view_id}|20|0"),
            InlineKeyboardButton("All", callback_data=f"lbview|{view_id}|all|0"),
        ])
    if mode == "all" and pages > 1:
        nav = []
        if page > 0:
            nav.append(InlineKeyboardButton("← Previous", callback_data=f"lbview|{view_id}|all|{page - 1}"))
        if page < pages - 1:
            nav.append(InlineKeyboardButton("Next →", callback_data=f"lbview|{view_id}|all|{page + 1}"))
        if nav:
            buttons.append(nav)
    return "\n".join(lines).strip(), (InlineKeyboardMarkup(buttons) if buttons else None)


async def rank_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    if await is_banned(update.effective_user.id):
        return
    user = users_data.get(uid, {"xp": 0, "played": 0, "streak": 0, "coins": 0})
    lb = [
        {
            "uid": str(player_uid),
            "name": player.get("name") or "Student",
            "xp": player.get("xp", 0),
            "streak": player.get("streak", 0),
        }
        for player_uid, player in users_data.items()
        if not player.get("is_blocked")
    ]
    lb.sort(key=lambda player: player.get("xp", 0), reverse=True)
    view_id = f"rank_{uid}_{int(time.time() * 1000)}"
    header = [
        "🌍 *Horticulture Master Prime Leaderboard*",
        "",
        f"Your XP: *{user.get('xp', 0):g}* · Coins: *{user.get('coins', 0)}*",
        f"Quizzes played: *{user.get('played', 0)}* · Current streak: *{user.get('streak', 0)}*",
    ]
    store_leaderboard_view(view_id, {"kind": "xp", "chat_id": update.effective_chat.id, "header": header, "ranking": lb})
    mode = str(system_data.get("default_leaderboard_mode", "top10"))
    mode = "all" if mode == "all" else "20" if mode == "top20" else "10"
    text, markup = render_leaderboard_view(view_id, mode, 0)
    target = update.callback_query.message if update.callback_query else update.effective_message
    if update.callback_query:
        await target.edit_text(text, parse_mode="Markdown", reply_markup=markup)
        await update.callback_query.answer()
    else:
        msg = await target.reply_text(text, parse_mode="Markdown", reply_markup=markup)
        track_msg(update.effective_user.id, msg.message_id)

async def stats_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    players = sorted(users_data.values(), key=lambda x: x.get("xp", 0), reverse=True)
    text = (
        f"📊 *BOT ANALYTICS*\n\n"
        f"👥 Users: {len(users_data)}\n"
        f"⭐ Premium: {len(premium_members)}\n"
        f"📢 Groups: {len(saved_groups)}\n"
        f"📚 Quizzes: {len(quizzes)}\n\n"
        f"🏆 TOP 5\n"
    )
    for i, p in enumerate(players[:5], 1):
        text += f"{i}. {clean_markdown_name(p.get('name'))} — {p.get('xp', 0):g} XP\n"
    await update.effective_message.reply_text(text, parse_mode="Markdown")

async def ban_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global needs_save
    if update.effective_user.id != ADMIN_ID:
        return
    if not context.args:
        await update.effective_message.reply_text("Usage: /ban USER_ID")
        return
    try:
        target = int(context.args[0])
        if target not in banned_users:
            banned_users.append(target)
            needs_save = True
        await update.effective_message.reply_text(f"✅ User {target} banned.", parse_mode="Markdown")
    except Exception:
        await update.effective_message.reply_text("❌ Invalid User ID.")

async def unban_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global needs_save
    if update.effective_user.id != ADMIN_ID:
        return
    if not context.args:
        await update.effective_message.reply_text("Usage: /unban USER_ID")
        return
    try:
        target = int(context.args[0])
        if target in banned_users:
            banned_users.remove(target)
            needs_save = True
        await update.effective_message.reply_text(f"✅ User {target} unbanned.", parse_mode="Markdown")
    except Exception:
        await update.effective_message.reply_text("❌ Invalid User ID.")

async def stop_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global needs_save
    if update.effective_user.id != ADMIN_ID:
        return
    stopped = 0
    for sid, session in list(group_sessions.items()):
        if session.get("running"):
            session["running"] = False
            task = session.get("timer_task")
            if task:
                task.cancel()
            stopped += 1
    needs_save = True
    await update.effective_message.reply_text(f"🛑 Active quizzes stopped: {stopped}")

# =========================================================
# 💬 MESSAGE HANDLER
# =========================================================

def text_color_is_green(color):
    """Recognize common green answer-key colours from DOCX/PDF text runs."""
    try:
        if isinstance(color, int):
            red, green, blue = (color >> 16) & 255, (color >> 8) & 255, color & 255
        elif isinstance(color, str):
            value = color.lstrip("#")
            if len(value) != 6:
                return False
            red, green, blue = int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16)
        else:
            return False
        return green >= 70 and green > red * 1.15 and green > blue * 1.15
    except (TypeError, ValueError):
        return False


def sync_parse_pdf_payload(byte_array):
    images = {}
    if HAS_FITZ:
        try:
            pdf = fitz.open(stream=bytes(byte_array), filetype="pdf")
            page_text = []
            for page in pdf:
                lines = []
                page_question_open = False
                for block in page.get_text("dict").get("blocks", []):
                    if block.get("type") == 1 and block.get("image"):
                        if page_question_open:
                            image_key = str(len(images) + 1)
                            images[image_key] = bytes(block["image"])
                            lines.append(f"[[HMP_IMAGE_{image_key}]]")
                        continue
                    if block.get("type") != 0:
                        continue
                    for line in block.get("lines", []):
                        spans = line.get("spans", [])
                        value = "".join(span.get("text", "") for span in spans).strip()
                        if not value:
                            continue
                        if (any(text_color_is_green(span.get("color")) and span.get("text", "").strip() for span in spans)
                                and re.match(r"^(?:\s|[✓✅✔])*\(?[A-E1-5][)\.\-:]", value, re.I)):
                            value = "✓ " + value
                        lines.append(value)
                        if re.match(r"(?i)^\s*(?:q|question|que)\.?\s*\d+", value) or re.match(r"(?i)^\s*total\s+questions\s*:", value):
                            page_question_open = True
                        elif re.match(r"(?i)^\s*(?:explanation|solution)\s*:", value):
                            page_question_open = False
                        elif re.match(r"(?i)^\s*(?:join horticulture|click to join|horticulture master official)", value):
                            page_question_open = False
                        elif (not page_question_open and not re.match(r"(?i)^\s*(?:horticulture master|category\s*:|topic\s*:|options?\s*:|answer\s*:|tag\s*:|explanation\s*:)", value)
                              and not re.match(r"^\s*\(?[A-E1-5][)\.\-:]", value)):
                            page_question_open = True
                page_text.append("\n".join(lines))
            extracted = "\n".join(page_text).strip()
            if extracted:
                return {"text": extracted, "images": images}
        except Exception as exc:
            logger.warning("Colour-aware PDF parsing failed; using text fallback: %s", exc)
    if not HAS_PDF:
        return {"text": "", "images": images}
    reader = PyPDF2.PdfReader(BytesIO(byte_array))
    file_text = ""
    for page in reader.pages:
        extracted = page.extract_text()
        if extracted:
            file_text += extracted + "\n"
    return {"text": file_text, "images": images}


def sync_parse_pdf(byte_array):
    """Compatibility wrapper for call sites that only need extracted text."""
    return sync_parse_pdf_payload(byte_array).get("text", "")

def sync_parse_docx_payload(byte_array):
    if not HAS_DOCX:
        return {"text": "", "images": {}}
    file_text = ""
    images = {}
    try:
        from docx.document import Document as _Document
        from docx.oxml.text.paragraph import CT_P
        from docx.oxml.table import CT_Tbl
        from docx.table import Table
        from docx.text.paragraph import Paragraph
        doc_file = docx.Document(BytesIO(byte_array))
        current_question_open = False
        def paragraph_text_with_answer_color(paragraph):
            nonlocal current_question_open
            line = paragraph.text
            if re.match(r"(?i)^\s*(?:q|question|que)\.?\s*\d+", line) or re.match(r"(?i)^\s*total\s+questions\s*:", line):
                current_question_open = True
            if re.match(r"(?i)^\s*(?:join horticulture|click to join|horticulture master official)", line):
                current_question_open = False
            elif (line.strip() and not current_question_open
                  and not re.match(r"(?i)^\s*(?:horticulture master|category\s*:|topic\s*:|options?\s*:|answer\s*:|tag\s*:|explanation\s*:)", line)
                  and not re.match(r"^\s*\(?[A-E1-5][)\.\-:]", line)):
                current_question_open = True
            image_tokens = []
            if current_question_open:
                for blip in paragraph._p.xpath(".//a:blip"):
                    rel_id = blip.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed")
                    image_part = doc_file.part.related_parts.get(rel_id) if rel_id else None
                    if image_part is not None:
                        image_key = str(len(images) + 1)
                        images[image_key] = bytes(image_part.blob)
                        image_tokens.append(f"[[HMP_IMAGE_{image_key}]]")
            if image_tokens:
                line = (line + " " if line.strip() else "") + " ".join(image_tokens)
            if not line.strip():
                return line
            has_green_run = False
            for run in paragraph.runs:
                try:
                    rgb = str(run.font.color.rgb) if run.font.color and run.font.color.rgb else ""
                except Exception:
                    rgb = ""
                if run.text.strip() and text_color_is_green(rgb):
                    has_green_run = True
                    break
            if has_green_run and re.match(r"^(?:\s|[✓✅✔])*\(?[A-E1-5][)\.\-:]", line, re.I):
                line = "✓ " + line
            if re.match(r"(?i)^\s*(?:explanation|solution)\s*:", line):
                current_question_open = False
            return line

        for child in doc_file.element.body:
            if isinstance(child, CT_P):
                file_text += paragraph_text_with_answer_color(Paragraph(child, doc_file)) + "\n"
            elif isinstance(child, CT_Tbl):
                table = Table(child, doc_file)
                for row in table.rows:
                    cells = []
                    for cell in row.cells:
                        cell_lines = [paragraph_text_with_answer_color(p).strip() for p in cell.paragraphs]
                        cells.append(" ".join(part for part in cell_lines if part))
                    file_text += " | ".join(cells) + "\n"
                file_text += "\n"
    except Exception as e:
        logger.error(f"Advanced DOCX Parsing Error: {e}")
        doc_file = docx.Document(BytesIO(byte_array))
        file_text = "\n".join([para.text for para in doc_file.paragraphs])
    return {"text": file_text, "images": images}


def sync_parse_docx(byte_array):
    """Compatibility wrapper for call sites that only need extracted text."""
    return sync_parse_docx_payload(byte_array).get("text", "")

async def finalize_quiz(uid, context, target_message):
    global needs_save
    st = creation.get(uid)
    if not st:
        return

    if st.get("mode") in ("wait_ai_key", "wait_ai_model", "wait_ai_base"):
        if uid != ADMIN_ID or target_message.chat.type != "private":
            st["mode"] = "done"
            return
        provider = st.get("ai_provider")
        cfg = ai_provider_config(provider)
        if not cfg:
            st["mode"] = "done"
            await target_message.reply_text("Unknown provider. Open AI Providers & Assistant again.")
            return
        raw_value = (target_message.text or "").strip()
        if st["mode"] == "wait_ai_key":
            try:
                if not 12 <= len(raw_value) <= 1000 or any(ch.isspace() for ch in raw_value):
                    raise ValueError("key format")
                cfg["encrypted_key"] = encrypt_ai_key(raw_value)
                ai_assistant_settings()["active_provider"] = provider
                needs_save = True
                try: await target_message.delete()
                except Exception: pass
                st["mode"] = "done"
                await context.bot.send_message(ADMIN_ID, f"API key securely saved for {cfg['label']}. The key message was deleted when Telegram allowed it.", reply_markup=ai_manager_keyboard())
            except Exception as exc:
                try: await target_message.delete()
                except Exception: pass
                logger.warning("Provider key save failed (%s)", exc.__class__.__name__)
                await context.bot.send_message(ADMIN_ID, "Could not save that key. Check cryptography installation and try again.")
            return
        if st["mode"] == "wait_ai_model":
            if not 1 <= len(raw_value) <= 120:
                await target_message.reply_text("Send a model name up to 120 characters.")
                return
            cfg["model"] = raw_value
        else:
            if not raw_value and cfg["provider"] != "custom":
                await target_message.reply_text("Send an HTTPS API base URL.")
                return
            if raw_value and (not raw_value.startswith("https://") or len(raw_value) > 300):
                await target_message.reply_text("Only HTTPS API base URLs up to 300 characters are accepted.")
                return
            cfg["base_url"] = raw_value.rstrip("/")
        needs_save = True
        st["mode"] = "done"
        await target_message.reply_text(f"Saved {cfg['label']} settings.", reply_markup=ai_manager_keyboard())
        return

    if st.get("mode") == "wait_assistant_prompt":
        prompt = normalize(target_message.text or "")
        if target_message.chat.type != "private" or (uid != ADMIN_ID and not ai_assistant_settings().get("public_enabled")):
            st["mode"] = "done"
            await target_message.reply_text("Horticulture Master Assistant is available only in private chat when enabled.")
            return
        if not prompt or len(prompt) > 2000:
            await target_message.reply_text("Send a horticulture question from 1 to 2,000 characters.")
            return
        st["mode"] = "done"
        await answer_with_ai(update, prompt)
        return
    quiz_id = f"{uid}_{int(time.time() * 1000)}"
    sub = st.get("subject", "Uncategorized")
    top = st.get("topic", "General")
    quizzes[quiz_id] = {
        "quiz_id": quiz_id,
        "subject": sub,
        "topic": top,
        "title": f"{sub} - {top}",
        "questions": st["questions"],
        "timer": st["timer"],
        "mark_correct": st["mark_correct"],
        "mark_wrong": st["mark_wrong"],
        "shuffle": st["shuffle"],
        "mode": st["quiz_mode"],
        "auto_delete": st["auto_delete"],
        "schedule_time": st.get("schedule_time", "Off"),
        "end_message": st.get("end_message", ""),
        "end_message_entities": st.get("end_message_entities", []),
        "quiz_report_enabled": True,
        "question_bank_enabled": False,
        "question_bank_format": "word",
        "difficulty": st.get("difficulty", "mixed"),
        "qtype": st.get("qtype", "mixed"),
        "owner": uid,
        "created": time.time(),
        "leaderboard": [],
        "approved": uid == ADMIN_ID or not system_data.get("feat_quiz_admin_approval", True)
    }
    # Notify Admin when someone creates a quiz
    if uid != ADMIN_ID and system_data.get("feat_quiz_admin_approval", True):
        try:
            owner_name = users_data.get(str(uid), {}).get("name", "Unknown")
            await context.bot.send_message(
                ADMIN_ID,
                f"📝 *NEW QUIZ CREATED*\n\n"
                f"👤 By: {clean_markdown_name(owner_name)} (`{uid}`)\n"
                f"📚 {escape_markdown(sub)} – {escape_markdown(top)}\n"
                f"❓ Qs: {len(st['questions'])} | Diff: {st.get('difficulty','mixed')} | Type: {st.get('qtype','mixed')}\n"
                f"🆔 `{quiz_id}`\n\n"
                f"Approve so it can run in groups:",
                parse_mode="Markdown",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("✅ Approve Quiz", callback_data=f"approve_quiz|{quiz_id}")],
                    [InlineKeyboardButton("❌ Reject", callback_data=f"reject_quiz|{quiz_id}")]
                ])
            )
        except Exception as e:
            logger.error(f"Admin quiz notify error: {e}")
    needs_save = True
    creation.pop(uid, None)
    quiz = quizzes[quiz_id]
    auto_del_val = int(quiz.get("auto_delete", 0))
    del_text = "OFF" if auto_del_val == 0 else f"{auto_del_val // 60} mins"
    try:
        await target_message.edit_text("⏳ *Finalizing Quiz Settings...*", parse_mode="Markdown")
        await asyncio.sleep(0.35)
        await target_message.edit_text("💾 *Saving to Database...*", parse_mode="Markdown")
        await asyncio.sleep(0.35)
        await target_message.edit_text("✨ *Almost ready...*", parse_mode="Markdown")
        await asyncio.sleep(0.3)
    except Exception:
        pass
    text = (
        f"📚 *Quiz Ready!*\n\n"
        f"📖 Category: *{escape_markdown(quiz['subject'])}*\n"
        f"📌 Topic: *{escape_markdown(quiz['topic'])}*\n"
        f"🕤 Schedule: *{quiz['schedule_time']}*\n"
        f"❓ Questions: *{len(quiz['questions'])}*\n"
        f"⏱ Timer: *{quiz['timer']} sec*\n"
        f"🎯 Marking: *+{quiz['mark_correct']:g} / {quiz['mark_wrong']:g}*\n"
        f"🔀 Shuffle: *{quiz['shuffle']}*\n"
        f"🗑 Auto-Delete: *{del_text}*"
    )
    markup = InlineKeyboardMarkup([
        [InlineKeyboardButton("📢 Share Quiz", callback_data=f"share|{quiz_id}")],
        [InlineKeyboardButton("🔙 My Quizzes", callback_data="myquizzes")]
    ])
    try:
        await target_message.edit_text(text, parse_mode="Markdown", reply_markup=markup)
    except Exception:
        msg = await target_message.reply_text(text, parse_mode="Markdown", reply_markup=markup)
        track_msg(uid, msg.message_id)

ANIMATION_EVENTS = {
    "start": "Bot start screen", "welcome": "Welcome target_message", "quiz_start": "Quiz start",
    "correct": "Correct answer", "wrong": "Wrong answer", "quiz_complete": "Quiz completion",
    "leaderboard": "Leaderboard", "prime": "Prime activation", "achievement": "Achievement unlock",
    "referral": "Referral reward", "daily_bonus": "Daily bonus", "report_card": "Report card",
    "announcement": "Special announcement",
}
PUBLIC_MENU_CHOICES = [
    ("daily_challenge", "📅 Daily Challenge"), ("practice_mode", "🎯 Practice Mode"),
    ("question_of_day", "📅 Question of the Day"), ("question_search", "🔍 Search Questions"),
    ("revision_pack", "♻️ Fix My Mistakes"), ("weak_topics", "📉 Weak Topics"),
    ("newquiz", "➕ Create Quiz"), ("myquizzes", "📚 My Quizzes"),
    ("categories", "📂 Categories"), ("autoschedule_start", "📅 Schedule Quiz"),
    ("show_rank", "🏆 Rank"), ("referral_lb", "🎁 Referral Leaderboard"),
    ("my_bookmarks", "🔖 Bookmarks"), ("set_college", "🏫 Set College"),
    ("buy_prime_stars", "⭐ Buy Prime"), ("stars_packages", "⭐ Stars Packages"),
    ("groups", "👥 Groups"),
    ("public_menu", "🌐 Guest Menu"), ("clearchat_main", "🧹 Clean Chat"),
    ("show_profile", "👤 Profile"), ("show_invite", "🎁 Invite Friends"),
    ("student_report_card", "🎓 Report Card"),
    ("assistant", "🌿 Horticulture Master Assistant"),
    ("mini_app", "📱 Horticulture Mini App"),
    ("channel_link", "📢 Channel Link"), ("group_link", "💬 Quiz Group Link"),
    ("admin_contact", "👤 Admin Contact"), ("private_locked", "🔒 Prime Features"),
    ("mainmenu", "🏠 Main Menu"),
]
DOCUMENT_TYPES = {
    "word_question_bank": "Word Question Bank",
    "pdf_question_bank": "PDF Question Bank",
    "word_report": "Word Quiz Report",
    "student_report_card": "Student Report Card",
}
DEFAULT_DOCUMENT_SETTINGS = {
    "assets": {"main_logo": "", "whatsapp_qr": "", "question_signature": "", "report_branding": "", "verified_signature": ""},
    "asset_data": {},  # Base64 originals persist in the database across Render redeploys.
    "links": [
        {"title": "WhatsApp Group", "url": WHATSAPP_LINK, "targets": ["word_question_bank", "pdf_question_bank", "word_report", "student_report_card"], "enabled": True},
        {"title": "Telegram Channel", "url": CHANNEL_LINK, "targets": ["word_report", "student_report_card"], "enabled": True},
        {"title": "Quiz Group", "url": GROUP_LINK, "targets": ["word_report", "student_report_card"], "enabled": True},
    ],
    "types": {
        "word_question_bank": {"title": "Horticulture Master Prime Question Bank", "font": "Calibri", "font_size": 11, "heading_color": "006400", "body_color": "202020", "margin_inches": 0.7, "watermark": "", "header": "Horticulture Master Prime", "footer": "", "qr_caption": "Join Horticulture Master Official WhatsApp Group", "include_explanations": True, "include_answers": True},
        "pdf_question_bank": {"title": "Horticulture Master Prime Question Bank", "font": "Helvetica", "font_size": 11, "heading_color": "006400", "body_color": "202020", "margin_inches": 0.7, "watermark": "", "header": "Horticulture Master Prime", "footer": "", "qr_caption": "Join Horticulture Master Official WhatsApp Group", "include_explanations": True, "include_answers": True},
        # Matches the attached HM_Prime_Guava sample until the admin edits it.
        "word_report": {"title": "Horticulture Master", "font": "Calibri", "font_size": 11, "heading_color": "006400", "body_color": "202020", "margin_inches": 0.7, "watermark": "", "header": "", "footer": "Conducted by Horticulture Master", "qr_caption": "Join Horticulture Master Official WhatsApp Group"},
        "student_report_card": {"title": "Student Report Card", "font": "Calibri", "font_size": 11, "heading_color": "006400", "body_color": "202020", "margin_inches": 0.7, "watermark": "", "header": "Horticulture Master Prime", "footer": "Verified By Horticulture Master", "qr_caption": "Join Horticulture Master Official WhatsApp Group"},
    },
}

def get_document_settings():
    global needs_save
    current = system_data.setdefault("document_customization", copy.deepcopy(DEFAULT_DOCUMENT_SETTINGS))
    for key, value in DEFAULT_DOCUMENT_SETTINGS.items():
        if key not in current:
            current[key] = copy.deepcopy(value)
    current.setdefault("assets", {})
    current.setdefault("asset_data", {})
    for key, value in DEFAULT_DOCUMENT_SETTINGS["assets"].items():
        current["assets"].setdefault(key, value)
    current.setdefault("types", {})
    for doc_type, defaults in DEFAULT_DOCUMENT_SETTINGS["types"].items():
        current["types"].setdefault(doc_type, copy.deepcopy(defaults))
        for key, value in defaults.items():
            current["types"][doc_type].setdefault(key, value)
    # Persist the approved branding across existing installs, replacing the
    # legacy Prime title, repeated header and Team suffix in saved settings.
    report_cfg = current["types"].get("word_report", {})
    approved_branding = normalize_word_report_branding(report_cfg)
    if any(report_cfg.get(key) != value for key, value in approved_branding.items()):
        report_cfg.update(approved_branding)
        needs_save = True
    return current

def get_document_asset_path(slot):
    """Return a usable asset file, restoring it from database storage after redeploys."""
    global needs_save
    settings = get_document_settings()
    assets = settings.setdefault("assets", {})
    asset_data = settings.setdefault("asset_data", {})
    saved_path = assets.get(slot, "")
    if saved_path and os.path.isfile(saved_path):
        if slot not in asset_data:
            try:
                with open(saved_path, "rb") as source:
                    raw = source.read()
                ext = os.path.splitext(saved_path)[1] or ".png"
                asset_data[slot] = {"data": base64.b64encode(raw).decode("ascii"), "ext": ext}
                needs_save = True
            except OSError:
                pass
        return saved_path
    stored = asset_data.get(slot) or {}
    encoded = stored.get("data", "") if isinstance(stored, dict) else ""
    if not encoded:
        return ""
    try:
        raw = base64.b64decode(encoded, validate=True)
        ext = stored.get("ext", ".png")
        if ext not in (".png", ".jpg", ".jpeg", ".webp"):
            ext = ".png"
        target_dir = os.path.join(RENDER_DISK_PATH, "document_assets")
        os.makedirs(target_dir, exist_ok=True)
        target = os.path.join(target_dir, slot + ext)
        with open(target, "wb") as output:
            output.write(raw)
        assets[slot] = target
        needs_save = True
        return target
    except Exception as exc:
        logger.error("Could not restore document asset %s: %s", slot, exc)
        return ""

def document_customizer_keyboard():
    rows = [[InlineKeyboardButton(f"📄 {label}", callback_data=f"doc_type|{key}")] for key, label in DOCUMENT_TYPES.items()]
    rows.extend([
        [InlineKeyboardButton("🖼 Image & Signature Assets", callback_data="doc_assets")],
        [InlineKeyboardButton("🔗 Links", callback_data="doc_links")],
        [InlineKeyboardButton("👁 Preview Word Question Bank", callback_data="doc_preview|word_question_bank")],
        [InlineKeyboardButton("👁 Preview PDF Question Bank", callback_data="doc_preview|pdf_question_bank")],
        [InlineKeyboardButton("👁 Preview Word Quiz Report", callback_data="doc_preview|word_report")],
        [InlineKeyboardButton("👁 Preview Student Report Card", callback_data="doc_preview|student_report_card")],
        [InlineKeyboardButton("💾 Save All Changes", callback_data="doc_save")],
        [InlineKeyboardButton("♻️ Restore Defaults", callback_data="doc_restore_confirm")],
        [InlineKeyboardButton("🔙 Admin Control", callback_data="admin_control")],
    ])
    return InlineKeyboardMarkup(rows)

def document_type_keyboard(doc_type):
    fields = [("title", "Title"), ("font", "Font"), ("font_size", "Font Size"),
              ("heading_color", "Heading Colour Hex"), ("body_color", "Body Colour Hex"),
              ("margin_inches", "Margins in Inches"), ("header", "Header"), ("footer", "Footer"),
              ("watermark", "Watermark"), ("qr_caption", "QR Caption"),
              ("include_answers", "Toggle Answers"), ("include_explanations", "Toggle Explanations")]
    rows = [[InlineKeyboardButton(label, callback_data=f"doc_field|{doc_type}|{key}")] for key, label in fields
            if key in get_document_settings()["types"].get(doc_type, {})]
    rows.append([InlineKeyboardButton("🔙 Customizer", callback_data="document_customizer")])
    return InlineKeyboardMarkup(rows)

ANIMATION_PRESETS = [
    ("like_rain", "Like Rain", "❤️"), ("thumbs_rain", "Thumbs Up Rain", "👍"),
    ("star_rain", "Star Rain", "⭐"), ("celebration", "Celebration", "🎉"),
    ("fire", "Fire Effect", "🔥"), ("sparkle", "Sparkle / Magic", "✨"),
    ("diamond", "Diamond Effect", "💎"), ("rose", "Rose Animation", "🌹"),
    ("crown", "Crown Animation", "👑"), ("trophy", "Trophy Celebration", "🏆"),
    ("birthday", "Birthday / Achievement", "🎊"), ("hearts", "Floating Hearts", "💖"),
    ("rocket", "Rocket Launch", "🚀"), ("rainbow", "Rainbow Effect", "🌈"),
]

def animation_settings():
    settings = system_data.setdefault("animation_manager", {})
    library = settings.setdefault("library", {})
    for key, title, emoji in ANIMATION_PRESETS:
        library.setdefault(key, {"name": title, "type": key, "emoji": emoji, "enabled": True,
            "speed": 1.0, "duration": 3, "quantity": 18, "direction": "up",
            "frequency": 1.0, "caption": "", "background": "transparent"})
    settings.setdefault("assignments", {event: "" for event in ANIMATION_EVENTS})
    settings.setdefault("enabled", True)
    return settings

def animation_manager_keyboard():
    settings = animation_settings()
    rows = [[InlineKeyboardButton(f"{'🟢' if item.get('enabled', True) else '⚪'} {item.get('name', key)}",
                                  callback_data=f"anim_select|{key}")]
            for key, item in settings["library"].items()]
    rows.extend([[InlineKeyboardButton("➕ Add animation", callback_data="anim_add")],
                 [InlineKeyboardButton("🔗 Assign to events", callback_data="anim_assign")],
                 [InlineKeyboardButton(f"Manager {'ON' if settings.get('enabled') else 'OFF'} · Toggle", callback_data="anim_master")],
                 [InlineKeyboardButton("🔙 Admin Control", callback_data="admin_control")]])
    return InlineKeyboardMarkup(rows)

def animation_editor_keyboard(key):
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("Preview", callback_data=f"anim_preview|{key}"), InlineKeyboardButton("Enable / Disable", callback_data=f"anim_toggle|{key}")],
        [InlineKeyboardButton("Edit settings", callback_data=f"anim_edit|{key}")],
        [InlineKeyboardButton("Delete", callback_data=f"anim_delete|{key}")],
        [InlineKeyboardButton("🔙 Animation Library", callback_data="anim_manager")]])

def render_animation_gif(key, item):
    """Create a looping Telegram animation GIF in the configured persistent asset directory."""
    if not HAS_PIL:
        return None
    try:
        from PIL import Image, ImageDraw
        width, height = 420, 560
        count = max(6, min(30, int(float(item.get("duration", 3)) * 6)))
        quantity = max(5, min(45, int(item.get("quantity", 18))))
        speed = max(0.35, min(3.0, float(item.get("speed", 1))))
        rng = random.Random(key)
        particles = [(rng.randrange(width), rng.randrange(height), rng.randrange(5, 13), rng.randrange(0, 360)) for _ in range(quantity)]
        kind = item.get("type", key)
        color = (255, 80, 150, 230) if "heart" in kind or kind == "like_rain" else (255, 190, 40, 235)
        if kind in ("star_rain", "sparkle", "rainbow", "diamond"): color = (255, 220, 40, 235)
        elif kind in ("fire", "rocket"): color = (255, 90, 25, 235)
        elif kind == "thumbs_rain": color = (75, 170, 255, 235)
        frames = []
        for frame_idx in range(count):
            background = item.get("background", "transparent")
            bg = (18, 20, 38, 220) if background == "dark" else ((255, 255, 255, 220) if background == "light" else (0, 0, 0, 0))
            canvas = Image.new("RGBA", (width, height), bg)
            draw = ImageDraw.Draw(canvas, "RGBA")
            for px, py, radius, phase in particles:
                travel = int((frame_idx * (2 + speed * 2) + phase) % (max(width, height) + 80))
                direction = item.get("direction", "up")
                x = int((px + 26 * math.sin((frame_idx + phase) / 9)) % width)
                y = height - travel
                if direction in ("down", "left", "right"):
                    if direction == "down": y = travel - 40
                    elif direction == "left": x, y = width - travel, py
                    else: x, y = travel - 40, py
                rr = max(3, int(radius * (0.72 + 0.28 * math.sin((frame_idx + phase) / 4))))
                if kind in ("like_rain", "hearts"):
                    draw.ellipse((x-rr, y-rr, x, y), fill=color)
                    draw.ellipse((x, y-rr, x+rr, y), fill=color)
                    draw.polygon([(x-rr, y-rr//3), (x+rr, y-rr//3), (x, y+rr*2)], fill=color)
                elif kind in ("star_rain", "sparkle", "celebration", "birthday", "trophy", "crown", "diamond", "rainbow"):
                    draw.polygon([(x,y-rr*2),(x+rr//2,y-rr//2),(x+rr*2,y),(x+rr//2,y+rr//2),(x,y+rr*2),(x-rr//2,y+rr//2),(x-rr*2,y),(x-rr//2,y-rr//2)], fill=color)
                else:
                    draw.ellipse((x-rr,y-rr,x+rr,y+rr), fill=color)
            frames.append(canvas)
        path = os.path.join(ANIMATION_ASSET_DIR, f"{re.sub(r'[^a-zA-Z0-9_-]', '_', key)}.gif")
        frames[0].save(path, save_all=True, append_images=frames[1:], duration=90, loop=0, disposal=2)
        return path
    except Exception as exc:
        logger.warning("Could not render animation %s: %s", key, exc)
        return None

async def send_effect(context, chat_id, event, force=False):
    settings = animation_settings()
    if not settings.get("enabled", True): return
    key = settings["assignments"].get(event)
    item = settings["library"].get(key) if key else None
    if not item or not item.get("enabled", True): return
    if not force and random.random() > max(0.0, min(1.0, float(item.get("frequency", 1)))): return
    path = render_animation_gif(key, item)
    if not path: return
    try:
        with open(path, "rb") as animation_file:
            await context.bot.send_animation(chat_id=chat_id, animation=animation_file,
                caption=(item.get("caption") or item.get("emoji") or None), duration=int(item.get("duration", 3)))
    except Exception as exc:
        logger.warning("Telegram animation send failed for %s: %s", key, exc)

def clamav_command(command, payload=None):
    """Speak ClamD's bounded local socket protocol; no attachment is executed."""
    sock_path = os.getenv("CLAMD_SOCKET_PATH", "/var/run/clamav/clamd.ctl")
    client = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    client.settimeout(4.0)
    try:
        client.connect(sock_path)
        if payload is None:
            client.sendall(command.encode("ascii") + b"\0")
        else:
            client.sendall(b"zINSTREAM\0")
            for start in range(0, len(payload), 64 * 1024):
                part = payload[start:start + 64 * 1024]
                client.sendall(struct.pack("!I", len(part)) + part)
            client.sendall(struct.pack("!I", 0))
        data = b""
        while len(data) < 4096:
            part = client.recv(4096 - len(data))
            if not part: break
            data += part
            if b"\0" in data or data.endswith(b"\n"): break
        return data.decode("utf-8", errors="replace").strip("\0\r\n ")
    finally:
        client.close()

def clamav_status():
    try:
        answer = clamav_command("zPING")
        return "available" if answer == "PONG" else f"unexpected response: {answer[:80]}"
    except Exception as exc:
        return f"unavailable: {exc.__class__.__name__}"

async def security_group_progress(context, gid, title, stage, percent, detail, message=None, admin_uid=None):
    """Show scan progress in the selected group and keep controls in Admin's private chat."""
    admin_uid = int(admin_uid or ADMIN_ID)
    filled = max(0, min(10, int(percent / 10)))
    bar = "▰" * filled + "▱" * (10 - filled)
    body = (
        "🛡️ HORTICULTURE MASTER SECURITY SCAN\n"
        f"📢 Group: {title}\n\n"
        f"🔄 {stage}\n"
        f"{bar} {percent}%\n"
        f"{detail}\n\n"
        "Only Telegram-visible group information and tracked member IDs are checked."
    )
    hidden_progress = context.bot_data.setdefault("security_hidden_progress", set())
    private_controls = context.bot_data.setdefault("security_private_progress", {})

    if message is None:
        # The selected group receives progress text only — no Hide button is posted there.
        message = await context.bot.send_message(int(gid), body)
        progress_key = f"{gid}:{message.message_id}"
        try:
            private_message = await context.bot.send_message(
                admin_uid,
                f"🛡️ *Security scan running*\n\n"
                f"Group: *{escape_markdown(title)}*\n"
                f"{bar} *{percent}%*\n"
                f"{escape_markdown(stage)}\n"
                f"{escape_markdown(detail)}",
                parse_mode="Markdown",
                reply_markup=InlineKeyboardMarkup([[
                    InlineKeyboardButton(
                        "🙈 Hide Group Progress",
                        callback_data=f"security_progress_hide|{gid}|{message.message_id}",
                    )
                ]]),
            )
            private_controls[progress_key] = {
                "chat_id": admin_uid,
                "message_id": private_message.message_id,
            }
        except Exception as exc:
            logger.warning("Could not send private Security Center controls to Admin: %s", exc)
        return message

    progress_key = f"{gid}:{message.message_id}"
    is_hidden = progress_key in hidden_progress

    # While visible, update the selected group's progress message.
    if not is_hidden:
        try:
            await context.bot.edit_message_text(
                chat_id=int(gid),
                message_id=message.message_id,
                text=body,
            )
        except Exception as exc:
            logger.warning("Group scan progress edit failed for %s: %s", progress_key, exc)

    # The private Admin progress card keeps updating after the group message is hidden.
    control = private_controls.get(progress_key)
    if control:
        private_text = (
            f"🛡️ *Security scan {'hidden in group' if is_hidden else 'running'}*\n\n"
            f"Group: *{escape_markdown(title)}*\n"
            f"{bar} *{percent}%*\n"
            f"{escape_markdown(stage)}\n"
            f"{escape_markdown(detail)}"
        )
        markup = None if is_hidden else InlineKeyboardMarkup([[
            InlineKeyboardButton(
                "🙈 Hide Group Progress",
                callback_data=f"security_progress_hide|{gid}|{message.message_id}",
            )
        ]])
        try:
            await context.bot.edit_message_text(
                chat_id=int(control["chat_id"]),
                message_id=int(control["message_id"]),
                text=private_text,
                parse_mode="Markdown",
                reply_markup=markup,
            )
        except Exception as exc:
            logger.warning("Private scan progress update failed for %s: %s", progress_key, exc)
    return message


async def run_security_group_scan(context, gid, admin_uid):
    title = str(saved_groups.get(str(gid), {}).get("title") or gid)
    progress = None
    summary = {}
    try:
        progress = await security_group_progress(context, gid, title, "Initializing scanner", 5, "Preparing group security checks")
        await asyncio.sleep(0.7)
        scanner = await asyncio.to_thread(clamav_status)
        progress = await security_group_progress(context, gid, title, "Checking ClamAV scanner", 20, "Scanner status checked", progress)
        await asyncio.sleep(0.7)
        chat = await context.bot.get_chat(int(gid))
        bot_user = await context.bot.get_me()
        bot_member = await context.bot.get_chat_member(int(gid), bot_user.id)
        progress = await security_group_progress(context, gid, title, "Checking bot permissions", 40, f"Bot status: {bot_member.status}", progress)
        await asyncio.sleep(0.7)
        admins = await context.bot.get_chat_administrators(int(gid))
        progress = await security_group_progress(context, gid, title, "Auditing administrators", 55, f"Found {len(admins)} admins", progress)
        await asyncio.sleep(0.7)
        members = system_data.get("known_group_members", {}).get(str(gid), {})
        candidates = list(members.items()) if isinstance(members, dict) else []
        total = len(candidates)
        progress = await security_group_progress(context, gid, title, "Verifying tracked members", 60, f"Checking {total} tracked IDs", progress)
        active = left = unknown = 0
        for index, (member_id, profile) in enumerate(candidates, 1):
            try:
                result = await context.bot.get_chat_member(int(gid), int(member_id))
                status = str(result.status)
                profile["status"] = status
                profile["last_verified"] = int(time.time())
                if status in ("member", "administrator", "creator") or (status == "restricted" and bool(getattr(result, "is_member", False))):
                    active += 1
                elif status in ("left", "kicked", "banned"):
                    left += 1
                else:
                    unknown += 1
            except Exception:
                unknown += 1
            if total and (index == total or index % max(1, total // 8) == 0):
                percent = 60 + int(35 * index / total)
                progress = await security_group_progress(context, gid, title, "Verifying tracked members", percent, f"Checked {index}/{total} tracked IDs", progress)
                await asyncio.sleep(0.35)
        summary = {"scanner": scanner, "bot": str(bot_member.status), "admins": len(admins),
                   "checked": len(candidates), "active": active, "left": left, "unknown": unknown}
        add_security_log({"timestamp": datetime.datetime.now(IST_TZ).isoformat(), "chat_id": int(gid),
                          "status": "group_scan_complete", **summary})
        await security_group_progress(context, gid, title, "Security scan complete", 100,
                                      f"Scanner: {scanner} | Admins: {len(admins)} | Active: {active} | Left: {left} | Unknown: {unknown}", progress)
        await context.bot.send_message(
            admin_uid,
            "✅ GROUP SECURITY SCAN COMPLETE\n\n"
            f"Group: {title}\nClamAV: {scanner}\nBot status: {bot_member.status}\n"
            f"Admins: {len(admins)}\nTracked members checked: {len(candidates)}\n"
            f"Active: {active} | Left/banned: {left} | Unknown: {unknown}\n\n"
            "Telegram does not expose a complete historical member roster; only tracked IDs were checked."
        )
        global needs_save
        needs_save = True
    except Exception as exc:
        logger.exception("Security group scan failed for %s", gid)
        try:
            if progress:
                await security_group_progress(context, gid, title, "Scan could not complete", 100, f"Error: {exc.__class__.__name__}", progress)
            await context.bot.send_message(admin_uid, f"Security scan failed for {title}: {exc.__class__.__name__}")
        except Exception:
            pass


async def run_security_member_verification(context, gid, admin_uid):
    title = str(saved_groups.get(str(gid), {}).get("title") or gid)
    members = system_data.get("known_group_members", {}).get(str(gid), {})
    candidates = list(members.items()) if isinstance(members, dict) else []
    progress = await security_group_progress(context, gid, title, "Starting member verification", 5, "Preparing checks")
    active = left = unknown = 0
    for index, (member_id, profile) in enumerate(candidates, 1):
        try:
            result = await context.bot.get_chat_member(int(gid), int(member_id))
            status = str(result.status)
            profile["status"] = status
            profile["last_verified"] = int(time.time())
            if status in ("member", "administrator", "creator") or (status == "restricted" and bool(getattr(result, "is_member", False))):
                active += 1
            elif status in ("left", "kicked", "banned"):
                left += 1
            else:
                unknown += 1
        except Exception:
            unknown += 1
        if candidates and (index == len(candidates) or index % max(1, len(candidates) // 10) == 0):
            progress = await security_group_progress(context, gid, title, "Verifying members", 5 + int(90 * index / len(candidates)), f"Checked {index}/{len(candidates)} tracked members", progress)
            await asyncio.sleep(0.3)
    await security_group_progress(context, gid, title, "Member verification complete", 100, f"Active: {active} | Left/banned: {left} | Unknown: {unknown}", progress)
    add_security_log({"timestamp": datetime.datetime.now(IST_TZ).isoformat(), "chat_id": int(gid),
                      "status": "member_verification_complete", "checked": len(candidates),
                      "active": active, "left": left, "unknown": unknown})
    await context.bot.send_message(admin_uid, f"MEMBER VERIFICATION COMPLETE\n\n{title}\nChecked: {len(candidates)}\nActive: {active}\nLeft/banned: {left}\nUnknown: {unknown}")
    global needs_save
    needs_save = True


async def run_security_permission_check(context, gid, admin_uid):
    title = str(saved_groups.get(str(gid), {}).get("title") or gid)
    progress = await security_group_progress(context, gid, title, "Checking permissions", 15, "Reading bot permissions")
    await asyncio.sleep(0.7)
    bot_user = await context.bot.get_me()
    member = await context.bot.get_chat_member(int(gid), bot_user.id)
    admins = await context.bot.get_chat_administrators(int(gid))
    details = (
        f"Bot status: {member.status}\n"
        f"Delete messages: {bool(getattr(member, 'can_delete_messages', False))}\n"
        f"Restrict members: {bool(getattr(member, 'can_restrict_members', False))}\n"
        f"Invite users: {bool(getattr(member, 'can_invite_users', False))}\n"
        f"Administrators: {len(admins)}"
    )
    await security_group_progress(context, gid, title, "Permission audit complete", 100, details, progress)
    await context.bot.send_message(admin_uid, f"GROUP PERMISSIONS\n\n{title}\n{details}")

def add_security_log(entry):
    logs = system_data.setdefault("security_logs", [])
    logs.append(entry)
    system_data["security_logs"] = logs[-300:]

async def security_scan_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Monitor new group documents only; polls and all ordinary content are untouched."""
    global needs_save
    message = update.effective_message
    chat = update.effective_chat
    if not message or not chat or chat.type not in ("group", "supergroup") or not system_data.get("security_enabled"):
        return
    document = message.document
    if not document or message.poll or message.successful_payment:
        return
    stats = system_data.setdefault("security_stats", {"scanned": 0, "detected": 0, "failed": 0, "quarantined": 0})
    size = int(document.file_size or 0)
    filename = document.file_name or "attachment"
    record = {"timestamp": datetime.datetime.now(IST_TZ).isoformat(), "chat_id": chat.id,
              "message_id": message.message_id, "user_id": message.from_user.id if message.from_user else None,
              "file_id": document.file_id, "filename": filename[:180], "sha256": "", "status": "pending", "detection": ""}
    if size > 8 * 1024 * 1024:
        record["status"] = "skipped_size_limit"
        stats["failed"] = int(stats.get("failed", 0)) + 1
        add_security_log(record); needs_save = True
        return
    try:
        scanner_state = await asyncio.to_thread(clamav_status)
        if not scanner_state.startswith("available"):
            raise ConnectionError("ClamAV " + scanner_state)
        file = await context.bot.get_file(document.file_id)
        payload = bytes(await file.download_as_bytearray())
        record["sha256"] = hashlib.sha256(payload).hexdigest()
        if not payload or len(payload) > 8 * 1024 * 1024:
            raise ValueError("file exceeded safe scan size")
        result = await asyncio.to_thread(clamav_command, "", payload)
        stats["scanned"] = int(stats.get("scanned", 0)) + 1
        if result.endswith(": OK"):
            record["status"] = "clean"
        elif "FOUND" in result:
            detection = result.rsplit(":", 1)[-1].replace("FOUND", "").strip()
            record.update({"status": "confirmed_malware", "detection": detection[:180]})
            stats["detected"] = int(stats.get("detected", 0)) + 1
            qdir = os.path.join(RENDER_DISK_PATH, "security_quarantine")
            os.makedirs(qdir, exist_ok=True)
            quarantine_path = os.path.join(qdir, record["sha256"] + ".bin")
            with open(quarantine_path, "wb") as quarantine_file:
                quarantine_file.write(payload)
            record["quarantine_path"] = quarantine_path
            quarantine = system_data.setdefault("security_quarantine", [])
            quarantine.append(record.copy())
            system_data["security_quarantine"] = quarantine[-100:]
            stats["quarantined"] = int(stats.get("quarantined", 0)) + 1
        else:
            record.update({"status": "inconclusive", "detection": result[:180]})
            stats["failed"] = int(stats.get("failed", 0)) + 1
    except Exception as exc:
        record.update({"status": "scan_unavailable_or_failed", "detection": exc.__class__.__name__})
        stats["failed"] = int(stats.get("failed", 0)) + 1
    add_security_log(record)
    needs_save = True
    if record["status"] in ("scan_unavailable_or_failed", "inconclusive"):
        last_notice = float(system_data.get("security_last_degraded_notice", 0))
        if time.time() - last_notice > 600:
            system_data["security_last_degraded_notice"] = time.time()
            try: await context.bot.send_message(ADMIN_ID, f"🛡️ Scanner degraded: {record['status']} for {filename}. No content was changed or deleted.")
            except Exception: pass
        return
    if record["status"] != "confirmed_malware":
        return
    details = (f"🛡️ *Confirmed malware detection*\nFile: `{escape_markdown(filename)}`\n"
               f"Detection: `{escape_markdown(record['detection'])}`\nSHA-256: `{record['sha256']}`\n"
               f"Chat: `{chat.id}` · Message: `{message.message_id}`")
    mode = system_data.get("security_mode", "monitor_only")
    is_pdf = (filename.lower().endswith(".pdf") or document.mime_type == "application/pdf")
    try:
        if mode == "strict_confirmed" and not is_pdf:
            await context.bot.delete_message(chat_id=chat.id, message_id=message.message_id)
            details += "\nConfirmed infected attachment removed under strict mode."
        elif mode == "admin_approval" and not is_pdf:
            log_index = len(system_data.get("security_logs", [])) - 1
            await context.bot.send_message(ADMIN_ID, details + "\nAwaiting admin decision.", parse_mode="Markdown",
                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("Remove confirmed item", callback_data=f"security_remove|{log_index}")]]))
            return
        else:
            details += "\nNo deletion performed. PDF files are always excluded from automatic removal."
        await context.bot.send_message(ADMIN_ID, details, parse_mode="Markdown")
    except Exception as exc:
        try: await context.bot.send_message(ADMIN_ID, details + f"\nCould not remove message: {exc.__class__.__name__}", parse_mode="Markdown")
        except Exception: pass

async def prime_business_update_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle Prime QR and registration entirely inside the Admin's Telegram Business chat."""
    global needs_save, system_data

    connection = update.business_connection
    if connection:
        if not connection.user or int(connection.user.id) != ADMIN_ID:
            return
        # PTB 21.6 exposes can_reply directly; newer Bot API schemas may expose rights.can_reply.
        rights = getattr(connection, "rights", None)
        can_reply = bool(getattr(connection, "can_reply", False))
        if rights is not None:
            can_reply = bool(getattr(rights, "can_reply", False))
        if connection.is_enabled and can_reply:
            system_data["prime_business_connection_id"] = str(connection.id)
            logger.info("PRIME_BUSINESS: Admin account connection enabled with reply permission")
        else:
            if str(system_data.get("prime_business_connection_id") or "") == str(connection.id):
                system_data.pop("prime_business_connection_id", None)
            logger.warning(
                "PRIME_BUSINESS: connection disabled or can_reply permission missing; enabled=%s can_reply=%s",
                bool(connection.is_enabled), can_reply,
            )
        needs_save = True
        await save_db_sync()
        return

    message = update.business_message
    if not message or not message.business_connection_id or not message.from_user:
        return
    if message.chat.type != "private":
        return

    connection_id = str(system_data.get("prime_business_connection_id") or "")
    if not connection_id or str(message.business_connection_id) != connection_id:
        return

    student = message.from_user
    uid = int(student.id)
    if uid == ADMIN_ID or await is_banned(uid):
        return
    ensure_user(uid, student.full_name, student.username)

    flows = system_data.setdefault("prime_business_flows", {})
    uid_key = str(uid)
    request_text = normalize(message.text or "").casefold()
    is_prime_request = (
        "horticulture master prime payment request" in request_text
        and ("8_month" in request_text or "299" in request_text)
    )

    if is_prime_request:
        caption = (
            "⭐ HORTICULTURE MASTER PRIME\n\n"
            "Selected Plan: 8 Months\n"
            "Payment Amount: ₹299\n\n"
            "After completing the payment, please send the payment screenshot in this chat.\n"
            "Once your screenshot is received, the student registration form link will be sent automatically.\n\n"
            "Admin will verify the payment before activating your Prime Membership."
        )
        try:
            with open(PRIME_PAYMENT_QR_PATH, "rb") as qr_file:
                await context.bot.send_photo(
                    chat_id=message.chat_id,
                    photo=qr_file,
                    caption=caption,
                    business_connection_id=connection_id,
                    reply_to_message_id=message.message_id,
                )
            flows[uid_key] = {
                "plan": "8_month",
                "amount": 299,
                "chat_id": str(message.chat_id),
                "connection_id": connection_id,
                "student_name": student.full_name or "Telegram learner",
                "username": student.username or "",
                "started_at": int(time.time()),
            }
            needs_save = True
            await save_db_sync()
            logger.info("PRIME_BUSINESS: QR sent from Admin account to student_id=%s", uid)
        except Exception as exc:
            logger.exception("PRIME_BUSINESS: QR send failed for student_id=%s", uid)
            try:
                await context.bot.send_message(
                    chat_id=message.chat_id,
                    text="The payment QR could not be sent right now. Please try again or contact Admin.",
                    business_connection_id=connection_id,
                    reply_to_message_id=message.message_id,
                )
            except Exception:
                logger.exception("PRIME_BUSINESS: unable to send QR failure notice")
        return

    flow = flows.get(uid_key)
    if not flow or str(flow.get("connection_id") or "") != connection_id:
        return

    is_payment_proof = bool(message.photo) or bool(
        message.document
        and (
            (message.document.mime_type or "").startswith("image/")
            or message.document.mime_type == "application/pdf"
        )
    )
    if not is_payment_proof:
        return

    form_url = f"{PRIME_REGISTRATION_URL}/?telegram_id={uid}&source=bot_payment"
    try:
        await context.bot.send_message(
            chat_id=message.chat_id,
            text=(
                "✅ Payment screenshot received.\n\n"
                "Please complete your student registration using the button below. "
                "Your screenshot is already visible in this Admin chat. "
                "Admin will verify the payment before activating Prime Membership."
            ),
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("📝 Open Student Registration Form", url=form_url)
            ]]),
            business_connection_id=connection_id,
            reply_to_message_id=message.message_id,
        )
        flows.pop(uid_key, None)
        needs_save = True
        await save_db_sync()
        logger.info("PRIME_BUSINESS: registration form link sent from Admin account to student_id=%s", uid)
    except Exception:
        logger.exception("PRIME_BUSINESS: form link send failed for student_id=%s", uid)


def track_known_group_member(chat, user, status="seen"):
    """Persist member names/IDs only for group members visible in bot updates."""
    global needs_save
    if not chat or chat.type not in ("group", "supergroup") or not user or getattr(user, "is_bot", False):
        return
    gid = str(chat.id)
    uid = str(user.id)
    now = int(time.time())
    known_groups = system_data.setdefault("known_group_members", {})
    members = known_groups.setdefault(gid, {})
    previous = members.get(uid, {})
    name = str(getattr(user, "full_name", "") or getattr(user, "first_name", "") or uid)
    username = str(getattr(user, "username", "") or "")
    changed = (
        previous.get("name") != name
        or previous.get("username", "") != username
        or previous.get("status") != str(status)
        or now - int(previous.get("last_seen", 0) or 0) >= 300
    )
    if changed:
        members[uid] = {
            "uid": uid, "name": name, "username": username,
            "status": str(status), "last_seen": now,
        }
        if len(members) > 1000:
            oldest = sorted(members, key=lambda key: int(members[key].get("last_seen", 0) or 0))
            for old_uid in oldest[:len(members) - 1000]:
                members.pop(old_uid, None)
        needs_save = True
    saved = saved_groups.setdefault(gid, {})
    title = str(getattr(chat, "title", "") or saved.get("title") or gid)
    if saved.get("title") != title or saved.get("type") != chat.type or saved.get("bot_status") != "active":
        saved.update({"title": title, "type": chat.type, "bot_status": "active", "last_seen": now})
        needs_save = True


async def group_chat_member_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Track group membership and optionally challenge newly joined members."""
    change = update.chat_member
    if not change or change.chat.type not in ("group", "supergroup"):
        return
    member = change.new_chat_member
    user = getattr(member, "user", None)
    if not user:
        return
    new_status = getattr(member, "status", "unknown")
    old_status = getattr(change.old_chat_member, "status", "left")
    track_known_group_member(change.chat, user, new_status)
    joined = new_status in ("member", "restricted") and old_status in ("left", "kicked", "banned")
    if not joined or not system_data.get("security_new_member_verification", False):
        return
    if getattr(user, "is_bot", False) or user.id == ADMIN_ID:
        return
    first, second = random.randint(2, 8), random.randint(1, 9)
    answer = first + second
    gid = str(change.chat.id)
    pending = context.bot_data.setdefault("security_join_challenges", {})
    try:
        group_info = await context.bot.get_chat(change.chat.id)
        default_permissions = getattr(group_info, "permissions", None)
        permission_data = default_permissions.to_dict() if default_permissions else None
        pending[f"{gid}:{user.id}"] = {
            "answer": answer,
            "created_at": int(time.time()),
            "default_permissions": permission_data,
        }
        await context.bot.restrict_chat_member(
            chat_id=change.chat.id, user_id=user.id,
            permissions=ChatPermissions(can_send_messages=False),
        )
        choices = list({answer, answer + 1, max(0, answer - 1)})
        random.shuffle(choices)
        await context.bot.send_message(
            change.chat.id,
            f"👋 Welcome {user.mention_html()}!\n\nSolve {first} + {second} to unlock group messaging.",
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton(str(choice), callback_data=f"security_join_verify|{gid}|{user.id}|{choice}")
                for choice in choices
            ]]),
        )
    except Exception:
        pending.pop(f"{gid}:{user.id}", None)
        logger.exception("New member verification could not start in group %s", gid)


async def message_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global needs_save, system_data
    if not update.effective_user:
        return
    uid = update.effective_user.id
    if await is_banned(uid):
        return
    message = update.effective_message
    track_msg(uid, message.message_id)
    if message and message.chat and message.chat.type in ("group", "supergroup"):
        track_known_group_member(message.chat, update.effective_user, "seen")
    pending_question_action = context.user_data.get("hm_question_report_action") if uid == ADMIN_ID else None
    if pending_question_action:
        incoming = str(message.text or "").strip()
        if not incoming:
            await message.reply_text("Please send text for the question update.")
            return
        try:
            result = _question_report_apply(
                pending_question_action.get("report_id"),
                pending_question_action.get("action"),
                incoming
            )
        except Exception as exc:
            await message.reply_text(
                "I could not apply that change: " + str(exc)[:500] +
                "\nPlease correct the text and send it again, or use the Cancel button."
            )
            return
        context.user_data.pop("hm_question_report_action", None)
        notification_chat_id = pending_question_action.get("chat_id")
        notification_message_id = pending_question_action.get("message_id")
        if notification_chat_id and notification_message_id:
            try:
                await context.bot.edit_message_reply_markup(
                    chat_id=notification_chat_id,
                    message_id=notification_message_id,
                    reply_markup=None
                )
            except Exception:
                pass
        await message.reply_text(
            "✅ Question " + ("text updated" if result["action"] == "edit" else "replaced") +
            " successfully.\nQuestion ID: " + result["question_id"] +
            "\nSource: " + result["kind"]
        )
        return
    st = creation.get(uid)
    if not st:
        return

    if uid == ADMIN_ID and st.get("mode") == "wait_admin_group_id_lookup":
        raw_id = str(message.text or "").strip()
        try:
            target_id = str(int(raw_id))
        except (TypeError, ValueError):
            await message.reply_text("Send a numeric Telegram group ID or user ID. Example: -1001234567890")
            return
        target_num = int(target_id)
        selected_group_id = str(st.get("group_id") or "").strip()
        st["mode"] = "done"

        if target_num < 0 or target_id in saved_groups or target_id in system_data.get("known_group_members", {}):
            cached = saved_groups.get(target_id, {})
            resolved = None
            try:
                resolved = await context.bot.get_chat(target_num)
            except Exception:
                resolved = None
            title = str(getattr(resolved, "title", "") or cached.get("title") or "")
            chat_type = str(getattr(resolved, "type", "") or cached.get("type") or "group")
            if title:
                saved = saved_groups.setdefault(target_id, {})
                saved.update({"title": title, "type": chat_type})
                saved.setdefault("bot_status", "unknown")
                needs_save = True
                status = str(saved.get("bot_status", "unknown")).replace("_", " ").title()
                await message.reply_text(
                    f"✅ Group / Channel found\nName: {title}\nID: {target_id}\nType: {chat_type}\nBot status: {status}"
                )
            elif cached:
                await message.reply_text(
                    f"Group / Channel ID: {target_id}\nName: {cached.get('title') or 'Unknown'}\n"
                    f"Type: {cached.get('type') or 'unknown'}\nBot status: {cached.get('bot_status') or 'unknown'}"
                )
            else:
                await message.reply_text(
                    f"ID: {target_id}\nName: Unknown\nTelegram did not return chat details and this ID is not in the bot's saved group history."
                )
            return

        known_matches = []
        actor_matches = []
        for known_gid, group_info in saved_groups.items():
            if str(group_info.get("removed_by") or "") == target_id:
                actor_matches.append((group_info.get("title") or known_gid, group_info.get("removed_by_name") or "Unknown", "removed bot"))
            if str(group_info.get("added_by") or "") == target_id:
                actor_matches.append((group_info.get("title") or known_gid, group_info.get("added_by_name") or "Unknown", "added bot"))
        known_groups = system_data.get("known_group_members", {})
        for gid, members in known_groups.items():
            profile = members.get(target_id) if isinstance(members, dict) else None
            if profile:
                group_name = saved_groups.get(str(gid), {}).get("title", str(gid))
                known_matches.append((group_name, profile))
        if selected_group_id:
            try:
                chat_member = await context.bot.get_chat_member(
                    chat_id=int(selected_group_id), user_id=target_num
                )
                member_user = getattr(chat_member, "user", None)
                if member_user:
                    group_chat = None
                    try:
                        group_chat = await context.bot.get_chat(int(selected_group_id))
                    except Exception:
                        pass
                    if group_chat:
                        track_known_group_member(group_chat, member_user, getattr(chat_member, "status", "unknown"))
                    name = str(getattr(member_user, "full_name", "") or target_id)
                    username = str(getattr(member_user, "username", "") or "")
                    await message.reply_text(
                        f"✅ Member found in {getattr(group_chat, 'title', None) or selected_group_id}\n"
                        f"Name: {name}\nID: {target_id}\nUsername: @{username if username else 'not available'}\n"
                        f"Status: {getattr(chat_member, 'status', 'unknown')}"
                    )
                    return
            except Exception:
                pass

        user_record = users_data.get(target_id, {})
        if user_record.get("name"):
            username = str(user_record.get("username") or "")
            lines = [
                "✅ User found in the bot's records",
                f"Name: {user_record.get('name')}",
                f"ID: {target_id}",
                f"Username: @{username}" if username else "Username: not available",
            ]
            if known_matches:
                lines.append("Seen in groups: " + ", ".join(dict.fromkeys(x[0] for x in known_matches)))
            if actor_matches:
                lines.append("Group actions: " + "; ".join(f"{name} ({group_name}: {action})" for group_name, name, action in actor_matches))
            await message.reply_text("\n".join(lines))
        elif actor_matches:
            lines = [f"✅ User ID found in group activity", f"ID: {target_id}"]
            for group_name, name, action in actor_matches[:10]:
                lines.append(f"{name} — {action} in {group_name}")
            await message.reply_text("\n".join(lines))
        elif known_matches:
            group_name, profile = known_matches[0]
            username = str(profile.get("username") or "")
            await message.reply_text(
                f"✅ Tracked group member\nName: {profile.get('name') or 'Unknown'}\nID: {target_id}\n"
                f"Username: @{username if username else 'not available'}\nGroup: {group_name}\n"
                f"Status: {profile.get('status', 'unknown')}"
            )
        else:
            await message.reply_text(
                f"No saved name was found for user ID {target_id}.\n"
                "The bot can resolve names only for people it has seen in group updates/messages or in a prior bot interaction."
            )
        return

    if uid == ADMIN_ID and st.get("mode") == "wait_split_input":
        source = quizzes.get(st.get("split_source_id"))
        if not source:
            st["mode"] = "done"
            await message.reply_text("Source quiz was not found.")
            return
        total = len(source.get("questions", []))
        raw = normalize(message.text or "")
        try:
            split_mode = st.get("split_mode")
            if split_mode == "size":
                size = int(raw)
                if size <= 0: raise ValueError("Part size must be a positive number.")
                sizes = [size] * (total // size)
                if total % size: sizes.append(total % size)
                ranges = split_ranges_from_sizes(total, sizes)
            elif split_mode == "parts":
                count = int(raw)
                if count <= 0 or count > total: raise ValueError("Part count must be between 1 and the number of questions.")
                sizes = [total // count + (1 if i < total % count else 0) for i in range(count)]
                ranges = split_ranges_from_sizes(total, sizes)
            elif split_mode == "sizes":
                sizes = [int(part.strip()) for part in raw.split(",") if part.strip()]
                ranges = split_ranges_from_sizes(total, sizes)
            else:
                ranges = split_ranges_from_custom_ranges(raw, total)
        except (ValueError, TypeError) as exc:
            await message.reply_text(f"Invalid split: {exc}")
            return
        st["split_draft_ranges"] = [list(pair) for pair in ranges]
        st["mode"] = "split_preview"
        lines = [f"Part {i}: Questions {first}–{last} ({last-first+1} questions)" for i, (first, last) in enumerate(ranges, 1)]
        await message.reply_text(
            f"Preview split for {source.get('title', source.get('topic','Quiz'))}\nTotal questions: {total}\n\n" + "\n".join(lines) + "\n\nOriginal quiz remains unchanged. Save this split?",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("💾 Save Split", callback_data="split_save")], [InlineKeyboardButton("Cancel", callback_data="split_manager")]]))
        return

    if st.get("mode") == "wait_question_search":
        query_text = normalize(message.text or "").lower()
        if len(query_text) < 2:
            await message.reply_text("Send at least two characters to search.")
            return
        results = []
        for quiz_id, quiz in quizzes.items():
            if uid != ADMIN_ID and str(quiz.get("owner")) != str(uid) and not quiz.get("approved", True): continue
            metadata = f"{quiz.get('subject','')} {quiz.get('topic','')} {quiz.get('title','')}".lower()
            for number, question in enumerate(quiz.get("questions", []), 1):
                content = " ".join([str(question.get("question", "")), *map(str, question.get("options", [])), str(question.get("explanation", "")), metadata]).lower()
                if query_text in content:
                    results.append((quiz, number, question))
                    if len(results) >= 5: break
            if len(results) >= 5: break
        st["mode"] = "done"
        if not results:
            await message.reply_text("No matching questions found in accessible quizzes.")
            return
        blocks = []
        for i, (quiz, number, question) in enumerate(results, 1):
            options = "\n".join(f"{chr(65+j)}) {escape_markdown(str(option))}" for j, option in enumerate(question.get("options", [])))
            blocks.append(f"*{i}. {escape_markdown(quiz.get('topic', 'Quiz'))} · Q{number}*\n{escape_markdown(question.get('question',''))}\n{options}")
        await message.reply_text("🔍 *Question Search Results*\n\n" + "\n\n".join(blocks), parse_mode="Markdown")
        return

    if uid == ADMIN_ID and st.get("mode") == "wait_document_setting":
        doc_type = st.get("document_type")
        field = st.get("document_field")
        value = normalize(message.text or "")
        settings = get_document_settings()["types"].get(doc_type, {})
        if field not in settings:
            st["mode"] = "done"
            await message.reply_text("That document setting is unavailable.")
            return
        try:
            if field == "font_size":
                number = int(value)
                if not 7 <= number <= 24: raise ValueError()
                settings[field] = number
            elif field == "margin_inches":
                number = float(value)
                if not 0.25 <= number <= 1.5: raise ValueError()
                settings[field] = number
            elif field in ("heading_color", "body_color"):
                value = value.lstrip("#")
                if not re.fullmatch(r"[0-9a-fA-F]{6}", value): raise ValueError()
                settings[field] = value.upper()
            elif field in ("include_answers", "include_explanations"):
                settings[field] = value.lower() in ("on", "yes", "true", "1")
            elif field == "watermark":
                settings[field] = "" if value == "-" else value[:80]
            else:
                settings[field] = value[:160]
        except ValueError:
            await message.reply_text("Invalid value. Use 7–24 for font size, 0.25–1.5 for margins, or a six-digit hex colour.")
            return
        st["mode"] = "done"
        needs_save = True
        await message.reply_text(f"Saved {field} for {DOCUMENT_TYPES.get(doc_type, doc_type)}.", reply_markup=document_type_keyboard(doc_type))
        return

    if uid == ADMIN_ID and st.get("mode") == "wait_document_asset":
        slot = st.get("document_asset_slot")
        valid_slots = set(DEFAULT_DOCUMENT_SETTINGS["assets"])
        if slot not in valid_slots or not (message.document or message.photo):
            await message.reply_text("Send a PNG, JPG, or WEBP image. No file was changed.")
            return
        try:
            tg_file_obj = message.document or message.photo[-1]
            if int(getattr(tg_file_obj, "file_size", 0) or 0) > 5 * 1024 * 1024:
                await message.reply_text("Image is larger than the 5 MB limit.")
                return
            tg_file = await tg_file_obj.get_file()
            data_bytes = bytes(await tg_file.download_as_bytearray())
            from PIL import Image as PILImage
            with PILImage.open(BytesIO(data_bytes)) as im:
                if im.format not in ("PNG", "JPEG", "WEBP") or im.width < 32 or im.height < 32:
                    raise ValueError("Unsupported or invalid image.")
                ext = {"PNG": ".png", "JPEG": ".jpg", "WEBP": ".webp"}[im.format]
                im.verify()
            path = os.path.join(RENDER_DISK_PATH, "document_assets", slot + ext)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "wb") as asset_file:
                asset_file.write(data_bytes)
            settings = get_document_settings()
            settings["assets"][slot] = path
            settings.setdefault("asset_data", {})[slot] = {
                "data": base64.b64encode(data_bytes).decode("ascii"),
                "ext": ext,
            }
            st["mode"] = "done"
            needs_save = True
            await save_db_sync()
            await message.reply_text(f"Saved original image for {slot.replace('_', ' ')}. It will be restored automatically after future updates.", reply_markup=document_customizer_keyboard())
        except Exception as exc:
            await message.reply_text(f"Could not validate or save this image: {exc}")
        return

    if uid == ADMIN_ID and st.get("mode") == "wait_document_link":
        parts = [part.strip() for part in (message.text or "").split("|", 2)]
        if len(parts) != 3 or not parts[0] or not parts[1].startswith("https://"):
            await message.reply_text("Format: Title | https://example.org | word_question_bank,pdf_question_bank,word_report,student_report_card")
            return
        valid_types = set(DOCUMENT_TYPES)
        targets = [target.strip() for target in parts[2].split(",") if target.strip() in valid_types]
        if not targets:
            await message.reply_text("Choose at least one valid document target.")
            return
        get_document_settings()["links"].append({"title": parts[0][:70], "url": parts[1][:500], "targets": targets, "enabled": True})
        st["mode"] = "done"
        needs_save = True
        await message.reply_text("Link saved.", reply_markup=document_customizer_keyboard())
        return

    if uid == ADMIN_ID and st.get("mode") == "wait_security_group":
        value = normalize(message.text or "")
        if not re.fullmatch(r"-?\d{5,20}", value):
            await message.reply_text("Send the numeric Telegram group ID, for example -1001234567890.")
            return
        system_data["security_group_id"] = int(value)
        st["mode"] = "done"; needs_save = True
        await message.reply_text("Security monitoring group saved.")
        return

    if uid == ADMIN_ID and st.get("mode") == "wait_security_message":
        field = st.get("security_message_field")
        if field not in ("security_activation_message", "security_deactivation_message"):
            st["mode"] = "done"
            return
        system_data[field] = normalize(message.text or "")[:1000]
        st["mode"] = "done"; needs_save = True
        await message.reply_text("Security notification text saved.")
        return

    if uid == ADMIN_ID and st.get("mode") == "wait_level_threshold":
        parts = [part.strip() for part in (message.text or "").split("|", 1)]
        if len(parts) != 2 or not re.fullmatch(r"[A-Za-z ]{2,24}", parts[0]) or not parts[1].isdigit():
            await message.reply_text("Format: Level Name | XP threshold")
            return
        threshold = int(parts[1])
        if not 1 <= threshold <= 1000000:
            await message.reply_text("Threshold must be from 1 to 1,000,000 XP.")
            return
        system_data.setdefault("level_thresholds", {})[parts[0]] = threshold
        needs_save = True; st["mode"] = "done"
        await message.reply_text("Level threshold saved.")
        return

    if uid == ADMIN_ID and st.get("mode") == "wait_animation_name":
        title = normalize(message.text or "")[:48]
        if not title:
            await message.reply_text("Send a non-empty animation name.")
            return
        key = re.sub(r"[^a-z0-9]+", "_", title.lower()).strip("_")[:32] or f"custom_{int(time.time())}"
        library = animation_settings()["library"]
        if key in library: key = f"{key}_{int(time.time()) % 10000}"
        library[key] = {"name": title, "type": "custom", "emoji": "✨", "enabled": True,
                        "speed": 1.0, "duration": 3, "quantity": 18, "direction": "up",
                        "frequency": 1.0, "caption": "", "background": "transparent"}
        st.update({"mode": "wait_animation_value", "animation_key": key, "animation_field": "emoji"})
        needs_save = True
        await message.reply_text("Send the emoji to use for this effect (example: 💚).")
        return

    if uid == ADMIN_ID and st.get("mode") == "wait_animation_value":
        key, field = st.get("animation_key"), st.get("animation_field")
        item = animation_settings()["library"].get(key)
        value = normalize(message.text or "")
        if not item:
            st["mode"] = "done"
            await message.reply_text("That animation was removed.")
            return
        try:
            if field in ("speed", "duration", "quantity", "frequency"):
                number = float(value)
                limits = {"speed": (0.35, 3.0), "duration": (1, 5), "quantity": (5, 45), "frequency": (0, 1)}
                low, high = limits[field]
                if not low <= number <= high: raise ValueError()
                item[field] = int(number) if field in ("duration", "quantity") else number
            elif field == "direction":
                if value.lower() not in ("up", "down", "left", "right"): raise ValueError()
                item[field] = value.lower()
            elif field == "background":
                if value.lower() not in ("transparent", "dark", "light"): raise ValueError()
                item[field] = value.lower()
            elif field == "type":
                if value.lower() not in {preset[0] for preset in ANIMATION_PRESETS}: raise ValueError()
                item[field] = value.lower()
            elif field == "caption": item[field] = "" if value == "-" else value[:180]
            elif field == "emoji": item[field] = value[:8]
            else: raise ValueError()
        except ValueError:
            await message.reply_text("Invalid value. Please send a value in the range shown in the setting name.")
            return
        st["mode"] = "done"
        needs_save = True
        await message.reply_text(f"Saved {field} for {item.get('name')}.", reply_markup=animation_editor_keyboard(key))
        return

    # Broadcast
    if st.get("mode") == "wait_broadcast":
        if uid != ADMIN_ID:
            return
        st["mode"] = "done"
        await message.reply_text(
            "✅ Message received! Click the button below to forward it to all registered groups.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("📢 Forward to Registered Groups", callback_data=f"fw_bcast|{message.message_id}")],
                [InlineKeyboardButton("❌ Cancel", callback_data="mainmenu")]
            ])
        )
        return

    # Admin QR
    if st.get("mode") == "wait_qr_photo" and uid == ADMIN_ID:
        if message.photo:
            system_data["qr_file_id"] = message.photo[-1].file_id
            needs_save = True
            st["mode"] = "done"
            await message.reply_text("✅ *Payment QR saved successfully!*", parse_mode="Markdown",
                                     reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Admin Control", callback_data="admin_control")]]))
        else:
            await message.reply_text("❌ Please send a photo of the QR code.")
        return

    # Admin direct message a user
    if st.get("mode") == "wait_admin_dm" and uid == ADMIN_ID:
        text = normalize(message.text or "")
        parts = text.split(None, 1)
        if len(parts) < 2:
            await message.reply_text("❌ Format: USER_ID message")
            return
        try:
            target = int(parts[0])
            msg_body = parts[1]
            await context.bot.send_message(target, f"📩 *Message from Admin*\n\n{msg_body}", parse_mode="Markdown")
            st["mode"] = "done"
            await message.reply_text(f"✅ Message sent to `{target}`.", parse_mode="Markdown",
                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Admin", callback_data="admin_control")]]))
        except Exception as e:
            await message.reply_text(f"❌ Failed: {e}")
        return

    # Admin add premium
    if st.get("mode") == "wait_add_premium" and uid == ADMIN_ID:
        text = normalize(message.text or "")
        parts = text.split()
        if len(parts) < 1:
            await message.reply_text("❌ Send: USER_ID [mobile_number]")
            return
        try:
            target = int(parts[0])
            mobile = parts[1] if len(parts) > 1 else "Not provided"
            uid_str = str(target)
            name = users_data.get(uid_str, {}).get("name", "Unknown")
            premium_members[uid_str] = {
                "name": name,
                "date": datetime.datetime.now(IST_TZ).strftime("%d-%m-%Y"),
                "mobile": mobile,
                "uid": target,
                "status": "active"
            }
            if target not in approved_users:
                approved_users.append(target)
            needs_save = True
            st["mode"] = "done"
            await message.reply_text(
                f"✅ *{clean_markdown_name(name)}* ({target}) added as ⭐ Prime Member.",
                parse_mode="Markdown",
                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Admin Control", callback_data="admin_control")]])
            )
            try:
                await context.bot.send_message(
                    target,
                    f"🟢 *Congratulations!*\nYour *⭐ Horticulture Master Prime Membership* has been activated by Admin @{ADMIN_USERNAME}.\nSend /start to begin.",
                    parse_mode="Markdown"
                )
            except Exception:
                pass
            await send_effect(context, target, "prime")
        except Exception:
            await message.reply_text("❌ Invalid format. Send: USER_ID [mobile]")
        return

    # Admin AI quiz generation wizard
    if st.get("mode") == "wait_ai_topic" and uid == ADMIN_ID:
        topic = normalize(message.text or "")
        if not topic:
            await message.reply_text("❌ Please send a topic.")
            return
        st["ai_topic"] = topic
        st["mode"] = "wait_ai_count"
        await message.reply_text("How many questions? (e.g. 10, 20, 30)")
        return

    if st.get("mode") == "wait_ai_count" and uid == ADMIN_ID:
        if not (message.text or "").isdigit():
            await message.reply_text("❌ Please send a number.")
            return
        st["ai_count"] = min(50, max(1, int(message.text)))
        st["mode"] = "wait_ai_level"
        await message.reply_text("🎚 Select question difficulty:", reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("Easy", callback_data="ai_level|Easy"),
             InlineKeyboardButton("Moderate", callback_data="ai_level|Moderate")],
            [InlineKeyboardButton("Hard", callback_data="ai_level|Hard"),
             InlineKeyboardButton("Very Hard", callback_data="ai_level|Very Hard")],
            [InlineKeyboardButton("ASRB NET", callback_data="ai_level|ASRB NET")],
            [InlineKeyboardButton("❌ Cancel", callback_data="mainmenu")]
        ]))
        return

    if st.get("mode") == "wait_ai_prompt" and uid == ADMIN_ID:
        st["ai_custom_prompt"] = normalize(message.text or "")[:2500]
        await finish_ai_quiz_wizard(uid, st, context, message.chat_id)
        return

    # Admin set welcome texts
    if st.get("mode") == "wait_group_welcome" and uid == ADMIN_ID:
        system_data["group_welcome_text"] = message.text or ""
        needs_save = True
        st["mode"] = "done"
        await message.reply_text("✅ Group welcome message updated.", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Admin", callback_data="admin_control")]]))
        return
    if st.get("mode") == "wait_channel_welcome" and uid == ADMIN_ID:
        system_data["channel_welcome_text"] = message.text or ""
        needs_save = True
        st["mode"] = "done"
        await message.reply_text("✅ Channel welcome message updated.", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Admin", callback_data="admin_control")]]))
        return

    if st.get("mode") == "wait_college":
        name = normalize(message.text or "")[:80]
        u = ensure_user(uid)
        u["college"] = name
        needs_save = True
        st["mode"] = "done"
        await message.reply_text(f"🏫 College saved: *{escape_markdown(name)}*", parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Menu", callback_data="mainmenu")]]))
        return

    text = ""
    if message.photo and not message.poll:
        caption_text = normalize(message.caption)
        if caption_text:
            text = caption_text
        elif HAS_OCR and st.get("mode") in ("questions", "append_q", "edit", "wait_eq_text"):
            await context.bot.send_chat_action(chat_id=message.chat_id, action="typing")
            try:
                m_load = await message.reply_text("⏳ *Scanning Image using OCR...*", parse_mode="Markdown")
                file = await message.photo[-1].get_file()
                byte_array = await file.download_as_bytearray()
                def run_ocr():
                    img = Image.open(BytesIO(byte_array))
                    return pytesseract.image_to_string(img)
                ocr_text = await asyncio.to_thread(run_ocr)
                text = ocr_text.strip()
                await context.bot.delete_message(chat_id=message.chat_id, message_id=m_load.message_id)
            except Exception as e:
                logger.error(f"OCR Error: {e}")
                try:
                    await context.bot.delete_message(chat_id=message.chat_id, message_id=m_load.message_id)
                except Exception:
                    pass
    else:
        text = normalize(message.text)

    # custom timer etc. (kept similar to original)
    if st.get("mode") == "wait_custom_timer":
        if not text.isdigit():
            m = await message.reply_text("❌ Please send a valid number in seconds.")
            track_msg(uid, m.message_id)
            return
        st["timer"] = int(text)
        st["mode"] = "done"
        m = await message.reply_text(
            f"⏱️ Timer: *{st['timer']} seconds*\n\n📊 Select marking scheme:",
            parse_mode="Markdown", reply_markup=marking_menu()
        )
        track_msg(uid, m.message_id)
        return

    if st.get("mode") == "eq_wait_custom_timer":
        quiz = quizzes.get(st.get("qid"))
        if not quiz:
            return
        if not text.isdigit():
            m = await message.reply_text("❌ Please send a valid number.")
            track_msg(uid, m.message_id)
            return
        quiz["timer"] = int(text)
        needs_save = True
        st["mode"] = "done"
        m = await message.reply_text(
            f"✅ Timer updated to {quiz['timer']} seconds!",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back to Edit Menu", callback_data=f"editquiz|{st['qid']}")]])
        )
        track_msg(uid, m.message_id)
        return

    if st.get("mode") == "wait_auto_rand_count":
        if not text.isdigit():
            m = await message.reply_text("❌ Please send a valid number.")
            track_msg(uid, m.message_id)
            return
        count = int(text)
        quiz_id = st["qid"]
        rand_mode = st["rand_mode"]
        quiz = quizzes.get(quiz_id)
        if not quiz:
            return
        pool = []
        for qid, q_data in quizzes.items():
            if qid != quiz_id:
                if uid == ADMIN_ID or str(q_data.get("owner")) == str(uid):
                    pool.extend(q_data.get("questions", []))
        if len(pool) == 0:
            m = await message.reply_text(
                "❌ Not enough questions in your other quizzes to pull from.",
                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back", callback_data=f"editquiz|{quiz_id}")]])
            )
            track_msg(uid, m.message_id)
            st["mode"] = "done"
            return
        random.shuffle(pool)
        selected_qs = pool[:count]
        if rand_mode == "replace":
            quiz["questions"] = selected_qs
        else:
            quiz["questions"].extend(selected_qs)
        needs_save = True
        m = await message.reply_text(
            f"✅ *Successfully added {len(selected_qs)} random questions!*\n\n📚 Total Questions now: *{len(quiz['questions'])}*",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back to Edit Menu", callback_data=f"editquiz|{quiz_id}")]])
        )
        track_msg(uid, m.message_id)
        st["mode"] = "done"
        return

    if st.get("mode") == "wait_auto_count":
        if not text.isdigit():
            m = await message.reply_text("❌ Please send a valid number for question count.")
            track_msg(uid, m.message_id)
            return
        st["auto_count"] = int(text)
        st["mode"] = "wait_auto_time"
        m = await message.reply_text(
            f"✅ *Count Saved: {st['auto_count']}*\n\n🕤 Send the specific Date & Time for this to auto-start.\nExample: `25/08/2026 10:00 AM` or simply `10:00 AM` for today.",
            parse_mode="Markdown"
        )
        track_msg(uid, m.message_id)
        return

    if st.get("mode") == "wait_auto_time":
        if not text:
            return
        schedule_str = format_schedule_time(text)
        anim = await message.reply_text("⏳ *Generating Custom Scheduled Quiz...*", parse_mode="Markdown")
        await asyncio.sleep(0.4)
        pool = []
        for qid, q in quizzes.items():
            if st["auto_cat"] == "Random" or q.get("subject", "") == st["auto_cat"]:
                pool.extend(q.get("questions", []))
        if len(pool) == 0:
            await anim.edit_text("❌ No questions found for this selection. Try another category.")
            st["mode"] = "done"
            return
        random.shuffle(pool)
        selected_qs = pool[:st["auto_count"]]
        new_quiz_id = f"auto_{int(time.time() * 1000)}"
        quizzes[new_quiz_id] = {
            "quiz_id": new_quiz_id,
            "subject": f"Auto Scheduled - {st['auto_cat']}",
            "topic": "Daily Challenge",
            "title": f"Auto - {st['auto_cat']}",
            "questions": selected_qs,
            "timer": 30,
            "mark_correct": 4,
            "mark_wrong": -1,
            "shuffle": "all",
            "mode": "live",
            "auto_delete": 0,
            "schedule_time": schedule_str,
            "end_message": "",
            "quiz_report_enabled": True,
            "question_bank_enabled": False,
            "owner": uid,
            "created": time.time(),
            "leaderboard": []
        }
        system_data["auto_schedules"].append({
            "group_id": st["auto_gid"],
            "quiz_id": new_quiz_id,
            "trigger_time": schedule_str,
            "owner": uid
        })
        needs_save = True
        await anim.edit_text(
            f"✅ *Auto-Quiz Scheduled Successfully!*\n\n📢 Group: {st['auto_gname']}\n📚 Category: {st['auto_cat']}\n❓ Questions: {len(selected_qs)}\n🕤 Scheduled For: {schedule_str}",
            parse_mode="Markdown"
        )
        st["mode"] = "done"
        return

    # document upload
    if st["mode"] in ("questions", "append_q") and message.document:
        now = time.time()
        recent = [stamp for stamp in question_upload_attempts.get(uid, [])
                  if now - stamp < QUESTION_UPLOAD_WINDOW_SECONDS]
        if len(recent) >= QUESTION_UPLOAD_LIMIT:
            question_upload_attempts[uid] = recent
            await message.reply_text("Upload flood protection: maximum 3 question files per minute. Please wait before sending another file.")
            return
        recent.append(now)
        question_upload_attempts[uid] = recent
        if int(message.document.file_size or 0) > QUESTION_UPLOAD_MAX_BYTES:
            await message.reply_text("Question file exceeds the 15 MB limit. Split the file and upload the parts separately.")
            return
        if "chat_msgs" not in st:
            st["chat_msgs"] = []
        st["chat_msgs"].append(message.message_id)
        filename = (message.document.file_name or "").lower()
        if filename.endswith(('.txt', '.csv', '.pdf', '.docx')):
            await context.bot.send_chat_action(chat_id=message.chat_id, action="typing")
            try:
                file = await message.document.get_file()
                byte_array = await file.download_as_bytearray()
                file_text = ""
                embedded_images = {}
                if filename.endswith(('.txt', '.csv')):
                    file_text = ""
                    for enc in ("utf-8", "utf-16", "utf-16-le", "cp1252", "latin-1"):
                        try:
                            file_text = byte_array.decode(enc)
                            if file_text.strip():
                                break
                        except Exception:
                            continue
                    if not file_text.strip():
                        file_text = byte_array.decode("utf-8", errors="ignore")
                elif filename.endswith('.docx'):
                    if not HAS_DOCX:
                        m = await message.reply_text("❌ DOCX support missing. Run: pip install python-docx")
                        track_msg(uid, m.message_id)
                        return
                    parsed_docx = await asyncio.to_thread(sync_parse_docx_payload, byte_array)
                    file_text = parsed_docx.get("text", "")
                    embedded_images = parsed_docx.get("images", {})
                elif filename.endswith('.pdf'):
                    if not (HAS_PDF or HAS_FITZ):
                        m = await message.reply_text("❌ PDF support missing. Run: pip install PyMuPDF (green answer detection) or PyPDF2 (text extraction).")
                        track_msg(uid, m.message_id)
                        return
                    parsed_pdf = await asyncio.to_thread(sync_parse_pdf_payload, byte_array)
                    file_text = parsed_pdf.get("text", "")
                    embedded_images = parsed_pdf.get("images", {})
                if not file_text.strip():
                    m = await message.reply_text(
                        "❌ Could not extract text.\nTip: use *TXT/DOCX* for full upload. Scanned PDF needs OCR.",
                        parse_mode="Markdown"
                    )
                    track_msg(uid, m.message_id)
                    return
                try:
                    prog = await message.reply_text(f"⏳ Parsing… ({len(file_text)} characters)")
                except Exception:
                    prog = None
                qs = parse_many(file_text)
                missing_answer_count=sum(1 for q in qs if q.get("answer_missing"))
                qs=[q for q in qs if not q.get("answer_missing") and isinstance(q.get("correct"),int)]
                if missing_answer_count:
                    await message.reply_text(f"⚠️ {missing_answer_count} question(s) were not imported because the source did not provide a clear correct answer. No default option was assigned.")
                if embedded_images:
                    for question in qs:
                        image_index = question.pop("image_index", None)
                        image_data = embedded_images.get(str(image_index)) if image_index else None
                        if not image_data or len(image_data) > 5 * 1024 * 1024:
                            continue
                        try:
                            image_file = InputFile(image_data, filename=f"question_{image_index}.jpg")
                            uploaded_image = await context.bot.send_photo(message.chat_id, photo=image_file)
                            if uploaded_image.photo:
                                question["photo"] = uploaded_image.photo[-1].file_id
                            try:
                                await context.bot.delete_message(message.chat_id, uploaded_image.message_id)
                            except Exception:
                                pass
                        except Exception as image_exc:
                            logger.warning("Could not attach imported DOCX question image: %s", image_exc)
                if not qs:
                    tip = (
                        "❌ *No valid questions found.*\n\n"
                        "Format example (Answer and Explanation are optional):\n"
                        "`Q1. Question text`\n`A) opt`\n`B) opt`\n`C) opt`\n`D) opt`\n"
                        "`Answer: A`\n`Explanation: ...`"
                    )
                    if prog:
                        try:
                            await prog.edit_text(tip, parse_mode="Markdown")
                        except Exception:
                            await message.reply_text(tip, parse_mode="Markdown")
                    else:
                        await message.reply_text(tip, parse_mode="Markdown")
                    return
                base_list = st.get("questions", [])
                if st["mode"] == "append_q":
                    quiz = quizzes.get(st.get("qid")) or {}
                    base_list = quiz.get("questions", [])
                room = MAX_QUESTIONS - len(base_list)
                total_found = len(qs)
                missing_answer_count = sum(1 for q in qs if q.get("answer_missing"))
                qs = qs[: max(0, room)]
                if st["mode"] == "append_q":
                    quiz = quizzes.get(st.get("qid"))
                    quiz["questions"].extend(qs)
                    needs_save = True
                    msg_txt = (
                        f"✅ *Full file processed*\n\n"
                        f"🔍 Found in file: *{total_found}*\n"
                        f"➕ Added now: *{len(qs)}*\n"
                        f"📚 Total in quiz: *{len(quiz['questions'])}*"
                    )
                    if total_found > len(qs):
                        msg_txt += f"\n\n⚠️ Limit: max {MAX_QUESTIONS} questions per quiz."
                    if missing_answer_count:
                        msg_txt += f"\n\n⚠️ {missing_answer_count} imported question(s) have no answer key. They currently default to option A. Review them in Edit Quiz before running."
                        if filename.endswith(".pdf") and not HAS_FITZ:
                            msg_txt += "\nGreen answer colours in PDFs need PyMuPDF (`pip install PyMuPDF`); upload the PDF again after installing it."
                    m = await message.reply_text(
                        msg_txt, parse_mode="Markdown",
                        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back to Edit Menu", callback_data=f"editquiz|{st['qid']}")]])
                    )
                    st.setdefault("chat_msgs", []).append(m.message_id)
                    track_msg(uid, m.message_id)
                else:
                    st["questions"].extend(qs)
                    msg_txt = (
                        f"⚡ *Full file processed*\n\n"
                        f"🔍 Found in file: *{total_found}*\n"
                        f"➕ Added now: *{len(qs)}*\n"
                        f"📚 Total: *{len(st['questions'])}*"
                    )
                    if total_found > len(qs):
                        msg_txt += f"\n\n⚠️ Limit: max {MAX_QUESTIONS} questions per quiz."
                    if missing_answer_count:
                        msg_txt += f"\n\n⚠️ {missing_answer_count} imported question(s) have no answer key. They currently default to option A. Review them in Edit Quiz before running."
                        if filename.endswith(".pdf") and not HAS_FITZ:
                            msg_txt += "\nGreen answer colours in PDFs need PyMuPDF (`pip install PyMuPDF`); upload the PDF again after installing it."
                    m = await message.reply_text(msg_txt, parse_mode="Markdown", reply_markup=question_menu())
                    st.setdefault("chat_msgs", []).append(m.message_id)
                    track_msg(uid, m.message_id)
                if prog:
                    try:
                        await prog.delete()
                    except Exception:
                        pass
            except Exception as e:
                m = await message.reply_text(f"❌ Failed to process file: {e}")
                track_msg(uid, m.message_id)
            return
        else:
            m = await message.reply_text("❌ Please upload only `.txt`, `.csv`, `.pdf`, or `.docx` files.")
            track_msg(uid, m.message_id)
            return

    # subject / topic / schedule / end msg flows (same as original)
    if st["mode"] == "wait_subject":
        if not text:
            m = await message.reply_text("❌ Please send the Category/Subject as text.")
            track_msg(uid, m.message_id)
            return
        st["subject"] = text
        st["mode"] = "wait_topic"
        m = await message.reply_text("✅ *Category Saved!*\n\n📌 Now send the *Topic*:", parse_mode="Markdown")
        st.setdefault("chat_msgs", []).append(m.message_id)
        track_msg(uid, m.message_id)
        return

    if st["mode"] == "wait_topic":
        if not text:
            m = await message.reply_text("❌ Please send the Topic as text.")
            track_msg(uid, m.message_id)
            return
        st["topic"] = text
        st["mode"] = "questions"
        m = await message.reply_text(
            "✅ *Topic Saved!*\n\n⚡ Now send the questions (or upload a file).",
            parse_mode="Markdown", reply_markup=question_menu()
        )
        st.setdefault("chat_msgs", []).append(m.message_id)
        track_msg(uid, m.message_id)
        return

    if st["mode"] == "wait_schedule":
        if not text:
            return
        st["schedule_time"] = format_schedule_time(text)
        st["mode"] = "wait_end_msg"
        m = await message.reply_text(
            f"✅ *Schedule Saved as {st['schedule_time']}!*\n\n📝 Now send the *Final Message* (or type Skip):",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("❌ Skip", callback_data="skip_end_msg")]])
        )
        track_msg(uid, m.message_id)
        return

    if st["mode"] == "wait_end_msg":
        raw_end_text = str(message.text or message.caption or "")
        if not raw_end_text.strip():
            return
        is_skip = raw_end_text.strip().lower() == "skip"
        st["end_message"] = "" if is_skip else raw_end_text
        st["end_message_entities"] = [] if is_skip else serialize_telegram_entities(
            message.entities or message.caption_entities or []
        )
        await finalize_quiz(uid, context, message)
        return

    # edit specific fields
    if st["mode"] == "eq_spec_sub":
        if not text:
            return
        quiz = quizzes.get(st.get("qid"))
        if quiz:
            quiz["subject"] = text
            needs_save = True
        st["mode"] = "done"
        m = await message.reply_text(f"✅ Category updated to: {text}", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back", callback_data=f"editquiz|{st['qid']}")]]))
        track_msg(uid, m.message_id)
        return

    if st["mode"] == "eq_spec_top":
        if not text:
            return
        quiz = quizzes.get(st.get("qid"))
        if quiz:
            quiz["topic"] = text
            needs_save = True
        st["mode"] = "done"
        m = await message.reply_text(f"✅ Topic updated to: {text}", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back", callback_data=f"editquiz|{st['qid']}")]]))
        track_msg(uid, m.message_id)
        return

    if st["mode"] == "eq_spec_sch":
        if not text:
            return
        quiz = quizzes.get(st.get("qid"))
        if quiz:
            quiz["schedule_time"] = format_schedule_time(text)
            needs_save = True
        st["mode"] = "done"
        m = await message.reply_text(f"✅ Schedule updated to: {quiz['schedule_time']}", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back", callback_data=f"editquiz|{st['qid']}")]]))
        track_msg(uid, m.message_id)
        return

    if st["mode"] == "eq_spec_end":
        raw_end_text = str(message.text or message.caption or "")
        if not raw_end_text.strip():
            return
        quiz = quizzes.get(st.get("qid"))
        if quiz:
            is_skip = raw_end_text.strip().lower() == "skip"
            quiz["end_message"] = "" if is_skip else raw_end_text
            quiz["end_message_entities"] = [] if is_skip else serialize_telegram_entities(
                message.entities or message.caption_entities or []
            )
            needs_save = True
        st["mode"] = "done"
        m = await message.reply_text("✅ End Message updated!", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back", callback_data=f"editquiz|{st['qid']}")]]))
        track_msg(uid, m.message_id)
        return

    if st.get("mode") == "wait_q_tag":
        quiz = quizzes.get(st.get("qid"))
        index = int(st.get("edit_idx", -1))
        if not quiz or not (0 <= index < len(quiz.get("questions", []))):
            st["mode"] = "done"
            await message.reply_text("That quiz question is no longer available.")
            return
        tag = normalize(message.text or "")
        quiz["questions"][index]["tag"] = "" if tag.lower() in ("-", "none", "clear") else tag[:100]
        if not quiz["questions"][index]["tag"]:
            quiz["questions"][index].pop("tag", None)
        needs_save = True
        st["mode"] = "done"
        qid = st["qid"]
        markup, page, page_count = question_tags_keyboard(qid, quiz, index // 10)
        await message.reply_text(
            f"✅ Tag saved for Question {index + 1}. Send `-` to clear a tag.",
            parse_mode="Markdown", reply_markup=markup
        )
        return

    if st["mode"] == "bulk_rem_q":
        quiz = quizzes.get(st.get("qid"))
        if not quiz:
            return
        indices = set()
        for part in text.split(","):
            part = part.strip()
            if "-" in part:
                try:
                    start, end = map(int, part.split("-"))
                    for i in range(start, end + 1):
                        indices.add(i - 1)
                except Exception:
                    pass
            elif part.isdigit():
                indices.add(int(part) - 1)
        valid_indices = sorted([i for i in indices if 0 <= i < len(quiz["questions"])], reverse=True)
        if not valid_indices:
            m = await message.reply_text("❌ No valid question numbers found.")
            track_msg(uid, m.message_id)
            return
        for idx in valid_indices:
            quiz["questions"].pop(idx)
        needs_save = True
        st["mode"] = "done"
        m = await message.reply_text(
            f"✅ Successfully removed {len(valid_indices)} questions!\n\n📚 Total remaining: *{len(quiz['questions'])}*",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back", callback_data=f"editquiz|{st['qid']}")]])
        )
        track_msg(uid, m.message_id)
        return

    if st["mode"] == "wait_eq_num":
        quiz = quizzes.get(st.get("qid"))
        if not quiz:
            return
        if not text.isdigit():
            m = await message.reply_text("❌ Please send a valid number.")
            track_msg(uid, m.message_id)
            return
        idx = int(text) - 1
        if idx < 0 or idx >= len(quiz["questions"]):
            m = await message.reply_text(f"❌ Invalid. Send number between 1 and {len(quiz['questions'])}.")
            track_msg(uid, m.message_id)
            return
        st["edit_idx"] = idx
        st["mode"] = "wait_eq_text"
        m = await message.reply_text(
            f"✅ Editing *Question {idx + 1}*.\n\n📝 Send the question and its options. Answer, Explanation, Tag, and an attached image are optional.",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Cancel", callback_data=f"editquiz|{st['qid']}")]])
        )
        track_msg(uid, m.message_id)
        return

    if message.poll:
        if st["mode"] not in ("questions", "append_q"):
            m = await message.reply_text("❌ Send Category & Topic first.")
            track_msg(uid, m.message_id)
            return
        if message.poll.type != "quiz":
            m = await message.reply_text("❌ Please forward a Telegram Quiz Poll only.")
            track_msg(uid, m.message_id)
            return
        st["questions"].append({
            "question": message.poll.question,
            "options": [x.text for x in message.poll.options],
            "correct": message.poll.correct_option_id,
            "explanation": message.poll.explanation or "No explanation provided."
        })
        m = await message.reply_text(
            f"🗳️ *Poll Added!*\n\n📚 Total Questions: *{len(st['questions'])}*",
            parse_mode="Markdown", reply_markup=question_menu()
        )
        st.setdefault("chat_msgs", []).append(m.message_id)
        track_msg(uid, m.message_id)
        return

    if st["mode"] in ("questions", "append_q", "edit", "wait_eq_text"):
        if not text:
            m = await message.reply_text("❌ Could not read text.")
            track_msg(uid, m.message_id)
            return
        qs = parse_many(text)
        missing_answer_count=sum(1 for q in qs if q.get("answer_missing"))
        qs=[q for q in qs if not q.get("answer_missing") and isinstance(q.get("correct"),int)]
        if missing_answer_count:
            await message.reply_text(f"⚠️ {missing_answer_count} question(s) were skipped because the correct answer was missing or unclear. No default option was assigned.")
        # Bulk uploads skip cross-library duplicate checks for faster imports.
        duplicate_count=0
        if not qs:
            m = await message.reply_text("❌ *No new usable questions.* Add clear answers or remove repeated questions and try again.", parse_mode="Markdown")
            track_msg(uid, m.message_id)
            return
        if message.photo:
            qs[0]["photo"] = message.photo[-1].file_id
        if st["mode"] == "edit":
            st["questions"][-1] = qs[0]
            st["mode"] = "questions"
            m = await message.reply_text(f"✏️ *Last Question Updated!*\n\nTotal: {len(st['questions'])}", parse_mode="Markdown", reply_markup=question_menu())
            st.setdefault("chat_msgs", []).append(m.message_id)
            track_msg(uid, m.message_id)
            return
        elif st["mode"] == "wait_eq_text":
            idx = st["edit_idx"]
            quiz = quizzes.get(st.get("qid"))
            previous_question = quiz["questions"][idx]
            for metadata_key in ("source_question_id","book_tag","book_author","book_edition","chapter_tag","source_tag","tag","photo","photo_source","photo_title","photo_credit","photo_license","photo_source_url","timer"):
                if metadata_key not in qs[0] and metadata_key in previous_question:
                    qs[0][metadata_key] = previous_question[metadata_key]
            quiz["questions"][idx] = qs[0]
            needs_save = True
            qid = st["qid"]
            st["mode"] = "done"
            m = await message.reply_text(f"✅ *Question {idx + 1} Successfully Updated!*", parse_mode="Markdown",
                                         reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back", callback_data=f"editquiz|{qid}")]]))
            track_msg(uid, m.message_id)
            return
        elif st["mode"] == "append_q":
            room = MAX_QUESTIONS - len(quizzes.get(st.get("qid"), {}).get("questions", []))
            qs = qs[:room]
            quiz = quizzes.get(st.get("qid"))
            quiz["questions"].extend(qs)
            needs_save = True
            m = await message.reply_text(f"✅ *Questions Added!*\n\n➕ Added: {len(qs)}\n📚 Total: {len(quiz['questions'])}", parse_mode="Markdown",
                                         reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back", callback_data=f"editquiz|{st['qid']}")]]))
            st.setdefault("chat_msgs", []).append(m.message_id)
            track_msg(uid, m.message_id)
            return
        elif st["mode"] == "questions":
            room = MAX_QUESTIONS - len(st.get("questions", []))
            qs = qs[:room]
            st["questions"].extend(qs)
            preview = ""
            start_i = max(0, len(st["questions"]) - 5)
            for i, q in enumerate(st["questions"][start_i:], start_i + 1):
                preview += f"{i}. {q['question'][:70]}{'...' if len(q['question'])>70 else ''}\n"
            rem_btns = []
            for i in range(max(1, len(st["questions"]) - 2), len(st["questions"]) + 1):
                rem_btns.append(InlineKeyboardButton(f"🗑 Q{i}", callback_data=f"rem_q|{i-1}"))
            kb_rows = list(question_menu().inline_keyboard)
            if rem_btns:
                kb_rows.append(rem_btns)
            m = await message.reply_text(
                f"⚡ *Questions Added!*\n\n➕ Added: {len(qs)}\n📚 Total: *{len(st['questions'])}*\n\n"
                f"*Recent:*\n{preview}\nUse 🗑 to remove, or continue.",
                parse_mode="Markdown",
                reply_markup=InlineKeyboardMarkup(kb_rows)
            )
            st.setdefault("chat_msgs", []).append(m.message_id)
            track_msg(uid, m.message_id)
            return

# =========================================================
# QUIZ ENGINE (unchanged core + referral reward)
# =========================================================

def prepare_quiz_for_run(quiz):
    """Sanitize questions so Telegram polls never fail."""
    questions = []
    for original in quiz.get("questions", []):
        try:
            question_text = str(original.get("question", "Question")).strip() or "Question"
            raw_options = [str(o).strip() for o in (original.get("options") or []) if str(o).strip()]
            raw_correct = int(original.get("correct", 0))
            question_text, raw_options, normalized_correct = normalize_sequence_question(
                question_text, raw_options, raw_correct
            )
            if len(raw_options) > 4:
                logger.warning("Skipping malformed question with more than four options: %s", question_text[:100])
                continue
            opts = [format_math_display(option)[:100] for option in raw_options]
            if len(opts) < 2:
                continue
            correct = int(normalized_correct if normalized_correct is not None else raw_correct)
            if correct < 0 or correct >= len(opts):
                correct = 0
            q = {
                "question": format_math_display(question_text),
                "options": opts,
                "correct": correct,
                "explanation": format_math_display(original.get("explanation") or "Correct Answer!")[:200],
            }
            if original.get("photo"):
                q["photo"] = original["photo"]
            for photo_meta in ("photo_source", "photo_title", "photo_credit", "photo_license", "photo_source_url"):
                if original.get(photo_meta):
                    q[photo_meta] = original[photo_meta]
            # Matching lists are separate question metadata, not poll choices.
            # Keep them through the live-quiz sanitization step.
            for matching_key in ("matching_rows", "list1_title", "list2_title", "tag", "source_question_id"):
                if original.get(matching_key):
                    q[matching_key] = copy.deepcopy(original[matching_key])
            if original.get("timer"):
                try:
                    q["timer"] = max(5, min(600, int(original["timer"])))
                except Exception:
                    pass
            questions.append(q)
        except Exception as e:
            logger.error(f"Skip bad question: {e}")
    mode = quiz.get("shuffle", "none")
    if mode in ("questions", "all"):
        random.shuffle(questions)
    if mode in ("answers", "all"):
        for q in questions:
            opts_with_flags = [(opt, i == q["correct"]) for i, opt in enumerate(q["options"])]
            random.shuffle(opts_with_flags)
            q["options"] = [opt for opt, is_correct in opts_with_flags]
            q["correct"] = next((i for i, (_, is_correct) in enumerate(opts_with_flags) if is_correct), 0)
    return questions

async def start_quiz_from_lobby(sid, context, message=None):
    session = group_sessions.get(sid)
    if not session or session.get("state") != "lobby":
        return
    if session.get("running"):
        return
    quiz = quizzes.get(session["quiz_id"])
    if not quiz:
        try:
            if message:
                await message.edit_text("❌ Quiz data missing. Lobby closed.")
        except Exception:
            pass
        group_sessions.pop(sid, None)
        return
    questions = session.get("questions") or prepare_quiz_for_run(quiz)
    if not questions:
        try:
            if message:
                await message.edit_text("❌ No valid questions in this quiz.")
            else:
                await context.bot.send_message(session["chat_id"], "❌ No valid questions in this quiz.")
        except Exception:
            pass
        group_sessions.pop(sid, None)
        return
    session["questions"] = questions
    session["index"] = 0
    session["state"] = "running"
    session["running"] = True
    session["sent_msgs"] = session.get("sent_msgs") or []
    session["players"] = session.get("players") or {}
    session["answered"] = session.get("answered") or {}
    global needs_save
    needs_save = True
    start_text = (
        f"✨🌿 *Horticulture Master Prime* ⭐✨\n"
        f"🔴 *LIVE QUIZ STARTED*\n\n"
        f"📚 *{escape_markdown(quiz.get('subject', 'Uncategorized'))}*\n"
        f"📌 *{escape_markdown(quiz.get('topic', 'General'))}*\n"
        f"❓ Questions: *{len(questions)}* · ⏱ {quiz.get('timer', 30)}s each\n"
        f"🎯 Marking: *+{quiz.get('mark_correct', 4):g} / {quiz.get('mark_wrong', -1):g}*\n\n"
        f"🟢 *First question coming… Good luck!*"
    )
    if message:
        try:
            await message.edit_text(start_text, parse_mode="Markdown")
            session["sent_msgs"].append(message.message_id)
        except Exception:
            try:
                m = await context.bot.send_message(session["chat_id"], start_text, parse_mode="Markdown")
                session["sent_msgs"].append(m.message_id)
            except Exception:
                pass
    elif session.get("lobby_msg_id"):
        try:
            await context.bot.edit_message_text(
                chat_id=session["chat_id"],
                message_id=session["lobby_msg_id"],
                text=start_text,
                parse_mode="Markdown"
            )
            session["sent_msgs"].append(session["lobby_msg_id"])
        except Exception:
            try:
                m = await context.bot.send_message(session["chat_id"], start_text, parse_mode="Markdown")
                session["sent_msgs"].append(m.message_id)
            except Exception:
                pass
    await asyncio.sleep(0.8)
    await send_effect(context, session["chat_id"], "quiz_start")
    asyncio.create_task(send_group_question(sid, context))

def get_question_timer(quiz, idx, q):
    if q.get("timer"):
        try:
            return int(q["timer"])
        except Exception:
            pass
    return int(quiz.get("timer", 30))

async def send_group_question(sid, context):
    """Send next quiz poll safely – length limits, valid options, retries."""
    global needs_save
    session = group_sessions.get(sid)
    if not session or not session.get("running"):
        return
    questions = session.get("questions") or []
    idx = session.get("index", 0)
    try:
        if idx >= len(questions):
            await finish_group(sid, context)
            return
        q = questions[idx]
        quiz = quizzes.get(session.get("quiz_id")) or {}
        q_timer = max(5, min(600, get_question_timer(quiz, idx, q)))

        options = [str(x).strip()[:100] for x in (q.get("options") or []) if str(x).strip()]
        if len(options) < 2:
            logger.error(f"Q{idx+1} has <2 options – skipping")
            session["index"] = idx + 1
            await send_group_question(sid, context)
            return
        if len(options) > 10:
            options = options[:10]
        correct = int(q.get("correct", 0))
        if correct < 0 or correct >= len(options):
            correct = 0

        qtext = format_telegram_question_text(q)
        tag_line = f"✨ 🏷 ❰ {q['tag']} ❱ ✨\n" if q.get("tag") else ""
        tagged_text = tag_line + qtext
        # Telegram poll question max ~300 chars
        poll_question = f"Q{idx + 1}/{len(questions)}: {tagged_text}"
        needs_separate = (
            q.get("photo") or
            len(poll_question) > 280 or
            "\n" in qtext or
            bool(q.get("matching_rows")) or
            len(qtext) > 180
        )
        if needs_separate:
            body = f"📝 *Q{idx + 1}/{len(questions)}*\n{tag_line}{qtext}"
            if q.get("photo"):
                try:
                    m1 = await context.bot.send_photo(
                        session["chat_id"], q["photo"],
                        caption=build_question_photo_caption(q, body), parse_mode="Markdown"
                    )
                    session.setdefault("sent_msgs", []).append(m1.message_id)
                except Exception:
                    try:
                        m1 = await context.bot.send_photo(
                            session["chat_id"], q["photo"],
                            caption=f"Q{idx + 1}/{len(questions)}\n{tagged_text}"[:1024]
                        )
                        session.setdefault("sent_msgs", []).append(m1.message_id)
                    except Exception as e:
                        logger.error(f"Photo send failed: {e}")
            else:
                try:
                    m1 = await context.bot.send_message(session["chat_id"], body, parse_mode="Markdown")
                    session.setdefault("sent_msgs", []).append(m1.message_id)
                except Exception:
                    try:
                        m1 = await context.bot.send_message(
                            session["chat_id"], f"Q{idx + 1}/{len(questions)}\n{tagged_text}"
                        )
                        session.setdefault("sent_msgs", []).append(m1.message_id)
                    except Exception as e:
                        logger.error(f"Question text send failed: {e}")
            poll_question = f"Q{idx + 1}/{len(questions)}: Select the correct option."
        else:
            poll_question = poll_question[:300]

        explanation = str(q.get("explanation") or "Correct Answer!")[:200]
        max_retries = 3
        sent = False
        for attempt in range(max_retries):
            try:
                poll = await context.bot.send_poll(
                    chat_id=session["chat_id"],
                    question=poll_question[:300],
                    options=options,
                    type="quiz",
                    correct_option_id=correct,
                    explanation=explanation,
                    open_period=int(q_timer),
                    is_anonymous=False
                )
                active_polls[poll.poll.id] = {"sid": sid, "index": idx}
                session["active_poll"] = poll.poll.id
                session["question_start"] = time.time()
                session.setdefault("sent_msgs", []).append(poll.message_id)
                session["timer_task"] = asyncio.create_task(group_timer(sid, context, q_timer))
                needs_save = True
                sent = True
                # One compact extend-time button under the poll
                if system_data.get("feat_extend_time", True):
                    try:
                        ext = await context.bot.send_message(
                            session["chat_id"],
                            f"⏱️ Q{idx + 1}/{len(questions)} · +{EXTEND_TIME_SECONDS}s for {EXTEND_TIME_COST} coins",
                            reply_markup=InlineKeyboardMarkup([[
                                InlineKeyboardButton(
                                    f"➕ +{EXTEND_TIME_SECONDS}s ({EXTEND_TIME_COST}🪙)",
                                    callback_data=f"extend_time|{sid}"
                                )
                            ]])
                        )
                        session["sent_msgs"].append(ext.message_id)
                        session["extend_msg_id"] = ext.message_id
                    except Exception:
                        pass
                break
            except RetryAfter as e:
                logger.warning(f"Flood control {e.retry_after}s")
                await asyncio.sleep(e.retry_after + 1)
            except Exception as e:
                logger.error(f"Poll send attempt {attempt + 1}: {e}")
                # shorten question further and retry
                poll_question = f"Q{idx + 1}/{len(questions)}: Choose option"
                await asyncio.sleep(1.5)
        if not sent:
            logger.error(f"Skipping Q{idx + 1} after failed polls")
            session["index"] = idx + 1
            await asyncio.sleep(1)
            await send_group_question(sid, context)
    except Exception as e:
        logger.error(f"Critical send_group_question: {e}")
        try:
            await context.bot.send_message(
                session["chat_id"],
                "⚠️ Quiz error — finishing and saving scores…"
            )
        except Exception:
            pass
        await finish_group(sid, context)

async def group_timer(sid, context, seconds):
    try:
        # Telegram's poll open_period closes the question at its deadline.
        # Keep a short 0.5s delivery buffer, then advance without another full
        # second of idle time so the next question appears promptly.
        await asyncio.sleep(seconds + 0.5)
        session = group_sessions.get(sid)
        if not session or not session.get("running"):
            return
        session["index"] += 1
        await send_group_question(sid, context)
    except asyncio.CancelledError:
        pass
    except Exception as e:
        logger.error("Timer Error: %s", e)

async def poll_answer_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global needs_save, system_data
    answer = update.poll_answer
    if await is_banned(answer.user.id):
        return
    uid = answer.user.id
    info = active_polls.get(answer.poll_id)
    if not info:
        return
    sid = info["sid"]
    session = group_sessions.get(sid)
    if not session or not session.get("running"):
        return
    idx = info.get("index", session["index"])
    if idx >= len(session["questions"]):
        return
    # Keep a separate roster of all distinct voters, even when channel/Prime
    # eligibility prevents their answer from contributing to the scored table.
    participant_roster = session.setdefault("participants", {})
    participant_entry = participant_roster.setdefault(str(uid), {})
    participant_entry.update({
        "name": answer.user.full_name,
        "username": getattr(answer.user, "username", None) or "",
        "first_seen": participant_entry.get("first_seen", time.time()),
    })
    if system_data.get("feat_channel_force", True):
        member_status = await channel_membership_status(context, uid)
        participant_entry["channel_required"] = True
        participant_entry["channel_member"] = member_status
        participant_entry["eligibility"] = (
            "eligible" if member_status is True
            else "not_verified" if member_status is False
            else "verification_unavailable"
        )
    else:
        participant_entry["channel_required"] = False
        participant_entry["channel_member"] = None
        participant_entry["eligibility"] = "eligible"
    needs_save = True

    # Unsubscribed / unverifiable users still get their answers scored into a
    # report-only record. They do not enter the authenticated leaderboard and do
    # not receive XP, coins, referrals or personal quiz-history rewards.
    if system_data.get("feat_channel_force", True) and not participant_entry.get("channel_member"):
        if not participant_entry.get("channel_notice_sent"):
            try:
                if participant_entry.get("eligibility") == "verification_unavailable":
                    notice = (
                        "⚠️ *Channel verification is temporarily unavailable.*\n\n"
                        "Your answers will be recorded in the unauthenticated report section. "
                        "Your leaderboard eligibility will be checked again when the quiz ends."
                    )
                else:
                    notice = (
                        "⚠️ *Please join our official channel to qualify for the leaderboard.*\n\n"
                        f"📢 {CHANNEL_LINK}\n\n"
                        "Your answers will be recorded in the unauthenticated section, not the ranked leaderboard."
                    )
                await context.bot.send_message(
                    uid,
                    notice,
                    parse_mode="Markdown",
                    disable_web_page_preview=True
                )
            except Exception:
                pass
            participant_entry["channel_notice_sent"] = True
            needs_save = True

        q = session["questions"][idx]
        selected = answer.option_ids[0] if answer.option_ids else -1
        time_spent = time.time() - session.get("question_start", time.time())
        recorded = record_unauthenticated_answer(
            session=session,
            poll_id=answer.poll_id,
            user_id=uid,
            user_name=answer.user.full_name,
            question_index=idx,
            question=q,
            selected_index=selected,
            time_spent=time_spent,
            mark_correct=session.get("mark_correct", 4),
            mark_wrong=session.get("mark_wrong", -1),
            fast_threshold=SPEED_BONUS_TIME,
            speed_bonus_enabled=system_data.get("feat_speed_bonus", True),
        )
        if recorded:
            needs_save = True
            await send_effect(context, session["chat_id"], "correct" if selected == int(q.get("correct", 0)) else "wrong")
        return

    # If a participant subscribes during the quiz, preserve earlier answers and
    # move their report-only metrics into their authenticated player record.
    promote_unauthenticated_player(session, uid)

    # Live quiz participation is free for every user; Prime is not required.
    q = session["questions"][idx]
    quiz = quizzes.get(session["quiz_id"], {})
    quiz_subject = quiz.get("subject", "Uncategorized")
    answered = session.setdefault("answered", {})
    poll_users = answered.setdefault(answer.poll_id, [])
    if uid in poll_users:
        return
    poll_users.append(uid)
    player = session["players"].setdefault(str(uid), {
        "name": answer.user.full_name,
        "score": 0, "correct": 0, "wrong": 0,
        "fast_count": 0, "answered": 0, "time_taken": 0.0,
        "question_results": []
    })
    player["name"] = answer.user.full_name
    player["answered"] += 1
    time_spent = time.time() - session.get("question_start", time.time())
    player["time_taken"] += time_spent
    uid_str = str(uid)
    ensure_user(uid, answer.user.full_name, getattr(answer.user, "username", None) or "")
    users_data[uid_str]["name"] = answer.user.full_name
    users_data[uid_str]["username"] = getattr(answer.user, "username", None) or ""
    topic_stats = users_data[uid_str].setdefault("topic_stats", {})
    if quiz_subject not in topic_stats:
        topic_stats[quiz_subject] = {"correct": 0, "wrong": 0}
    selected = answer.option_ids[0] if answer.option_ids else -1
    option_list = q.get("options", [])
    correct_idx = int(q.get("correct", 0))
    player.setdefault("question_results", []).append({
        "number": int(idx) + 1,
        "question": str(q.get("question", "")),
        "tag": str(q.get("tag", "")),
        "selected_idx": selected,
        "selected_option": option_list[selected] if 0 <= selected < len(option_list) else "",
        "correct_idx": correct_idx,
        "correct_option": option_list[correct_idx] if 0 <= correct_idx < len(option_list) else "",
        "correct": selected == correct_idx,
        "seconds": round(time_spent, 2),
        "explanation": str(q.get("explanation", "")),
    })
    if selected == q["correct"]:
        player["correct"] += 1
        player["score"] += session["mark_correct"]
        topic_stats[quiz_subject]["correct"] += 1
        if system_data.get("feat_speed_bonus", True) and time_spent <= SPEED_BONUS_TIME:
            player["fast_count"] += 1
    else:
        player["wrong"] += 1
        player["score"] += session["mark_wrong"]
        topic_stats[quiz_subject]["wrong"] += 1
        # store for revision pack
        try:
            wb = users_data[uid_str].setdefault("wrong_bank", [])
            wb.append({"q": q.get("question", "")[:200], "topic": quiz_subject, "t": time.time()})
            users_data[uid_str]["wrong_bank"] = wb[-50:]
        except Exception:
            pass
    needs_save = True
    await send_effect(context, session["chat_id"], "correct" if selected == q["correct"] else "wrong")

async def delayed_delete_task(chat_id, msg_ids, delay_seconds, context):
    if delay_seconds > 0:
        await asyncio.sleep(delay_seconds)
        for msg_id in msg_ids:
            try:
                await context.bot.delete_message(chat_id=chat_id, message_id=msg_id)
                await asyncio.sleep(0.4)
            except Exception:
                pass

async def send_with_retry(context, chat_id, text=None, document=None, **kwargs):
    max_retries = 3
    for attempt in range(max_retries):
        try:
            if text:
                await context.bot.send_message(chat_id=chat_id, text=text, **kwargs)
            elif document:
                doc_msg = await context.bot.send_document(chat_id=chat_id, document=document, **kwargs)
                return doc_msg
            return True
        except NetworkError as e:
            if attempt < max_retries - 1:
                await asyncio.sleep(3)
            else:
                logger.error(f"Failed to send after {max_retries} attempts: {e}")
        except Exception as e:
            logger.error(f"Unexpected error in send_with_retry: {e}")
            return False
    return False

ACHIEVEMENT_DEFINITIONS = {
    "first_quiz": ("First Quiz", "played", 1),
    "100_questions": ("Century Solver", "questions_solved", 100),
    "500_questions": ("Question Master", "questions_solved", 500),
    "perfect_score": ("Perfect Score", "perfect_score", 1),
    "seven_day_streak": ("7-Day Streak", "streak", 7),
    "thirty_day_streak": ("30-Day Streak", "streak", 30),
    "quiz_master": ("Quiz Master", "played", 25),
    "prime_scholar": ("Prime Scholar", "prime", 1),
    "topper": ("Topper", "topper", 1),
}

def get_user_level(xp):
    thresholds = system_data.setdefault("level_thresholds", {"Scholar": 100, "Expert": 500, "Master": 1500, "Prime Legend": 3000})
    level = "Beginner"
    for label, threshold in sorted(thresholds.items(), key=lambda item: int(item[1])):
        if int(xp or 0) >= int(threshold): level = label
    return level

def award_eligible_achievements(user, perfect_score=False, topper=False):
    if not system_data.get("feat_gamification", True):
        return []
    enabled = system_data.setdefault("achievement_status", {})
    badges = user.setdefault("achievements", [])
    unlocked = []
    for key, (title, metric, threshold) in ACHIEVEMENT_DEFINITIONS.items():
        enabled.setdefault(key, True)
        if not enabled[key] or key in badges: continue
        value = {"perfect_score": int(perfect_score), "prime": int(user.get("is_premium") or user.get("stars_prime")), "topper": int(topper)}.get(metric, user.get(metric, 0))
        if int(value or 0) >= threshold:
            badges.append(key)
            unlocked.append(title)
    return unlocked

def build_quiz_attempt_record(quiz, session, player):
    """Create a durable per-user quiz attempt, including unanswered questions."""
    questions = session.get("questions", [])
    answered_by_number = {}
    for item in player.get("question_results", []):
        try:
            answered_by_number[int(item.get("number", 0))] = item
        except (TypeError, ValueError):
            continue
    details = []
    for index, question in enumerate(questions, 1):
        answer = answered_by_number.get(index)
        options = question.get("options", [])
        correct_idx = int(question.get("correct", 0))
        correct_option = options[correct_idx] if 0 <= correct_idx < len(options) else ""
        if answer:
            selected_idx = int(answer.get("selected_idx", -1))
            selected_option = answer.get("selected_option", "")
            is_correct = bool(answer.get("correct", selected_idx == correct_idx))
            status = "Correct" if is_correct else "Wrong"
            seconds = answer.get("seconds", "")
        else:
            selected_option = ""
            status = "Unanswered"
            seconds = ""
        details.append({
            "number": index,
            "tag": str(question.get("tag", "")),
            "question": str(question.get("question", "")),
            "matching_rows": copy.deepcopy(question.get("matching_rows") or []),
            "list1_title": str(question.get("list1_title") or "List I"),
            "list2_title": str(question.get("list2_title") or "List II"),
            "options": list(options),
            "selected_option": selected_option,
            "correct_option": correct_option,
            "status": status,
            "seconds": seconds,
            "explanation": str(question.get("explanation", "")),
        })
    answered = int(player.get("answered", 0))
    correct = int(player.get("correct", 0))
    wrong = int(player.get("wrong", 0))
    total = len(questions)
    return {
        "session_id": str(session.get("session_id", "")),
        "quiz_id": str(session.get("quiz_id", "")),
        "timestamp": time.time(),
        "title": str(quiz.get("title", quiz.get("topic", "Quiz"))),
        "category": str(quiz.get("subject", "Uncategorized")),
        "topic": str(quiz.get("topic", "General")),
        "date": datetime.datetime.now(IST_TZ).strftime("%d %b %Y %I:%M %p"),
        "mode": "Direct Polls" if session.get("direct") else "Live Quiz",
        "score": float(player.get("score", 0)),
        "correct": correct,
        "wrong": wrong,
        "unanswered": max(0, total - answered),
        "accuracy": round((correct / total * 100) if total else 0, 1),
        "fast": int(player.get("fast_count", 0)),
        "time_seconds": round(float(player.get("time_taken", 0)), 2),
        "questions": details,
    }


async def finish_group(sid, context):
    """End quiz + reward referrals + rich leaderboard + MS Word."""
    global needs_save, system_data
    session = group_sessions.pop(sid, None)
    if not session or not session.get("running"):
        return
    session["running"] = False
    needs_save = True
    question_bank_task = None
    finish_started_at = time.monotonic()
    try:
        task = session.get("timer_task")
        if task and task != asyncio.current_task():
            task.cancel()
        for pid, pinfo in list(active_polls.items()):
            if pinfo.get("sid") == sid:
                active_polls.pop(pid, None)
        quiz = quizzes.get(session["quiz_id"])
        if not quiz:
            return
        players = session.get("players", {})
        quiz_lb = quiz.setdefault("leaderboard", [])
        now_ist = datetime.datetime.now(IST_TZ)
        today_ist = now_ist.date().isoformat()
        current_month = now_ist.strftime("%Y-%m")
        if "quiz_days" not in system_data:
            system_data["quiz_days"] = []
        if today_ist not in system_data["quiz_days"]:
            system_data["quiz_days"].append(today_ist)
            system_data["quiz_days"].sort()
        valid_days = system_data["quiz_days"]

        # Channel status is captured when each poll answer arrives. Avoid a
        # second round of Telegram API checks here so the leaderboard is immediate.
        participant_registry = session.setdefault("participants", {})
        ranking = build_live_quiz_ranking(players, participant_registry)
        participant_count = len(ranking)
        unauthenticated_rows = build_live_quiz_unauthenticated_rows(
            participant_registry,
            session.get("unauthenticated_players", {}),
            players,
        )
        report_enabled = bool(system_data.get("feat_ms_word_reports", True) and quiz.get("quiz_report_enabled", True))
        question_bank_enabled = bool(quiz.get("question_bank_enabled", False))
        question_bank_format = quiz.get("question_bank_format", "word")
        delivery_plan = build_live_quiz_document_plan(report_enabled, question_bank_enabled, question_bank_format)

        # Publish the leaderboard before XP/history/referral bookkeeping or file generation.
        total_live_participants = len(ranking) + len(unauthenticated_rows)
        leaderboard_header = [
            "🏁 *QUIZ FINISHED!*",
            "",
            "🌿 *Horticulture Master*",
            f"📚 *{escape_markdown(quiz.get('subject', 'Uncategorized'))}* — *{escape_markdown(quiz.get('topic', 'General'))}*",
            f"❓ Questions: *{len(session['questions'])}*",
            f"⏱ Timer: *{quiz.get('timer', 30)}s* · Marking: *+{quiz.get('mark_correct', 4):g} / {quiz.get('mark_wrong', -1):g}*",
            f"👥 Total Participants: *{total_live_participants}*",
        ]
        store_leaderboard_view(
            sid,
            {"kind": "live", "chat_id": session["chat_id"], "header": leaderboard_header, "ranking": ranking},
        )
        default_mode = str(system_data.get("default_leaderboard_mode", "top10"))
        default_mode = "all" if default_mode == "all" else "20" if default_mode == "top20" else "10"
        leaderboard_text, leaderboard_markup = render_leaderboard_view(sid, default_mode, 0)
        leaderboard_sent = await send_with_retry(
            context,
            session["chat_id"],
            text=leaderboard_text,
            parse_mode="Markdown",
            reply_markup=leaderboard_markup,
        )
        logger.info(
            "LIVE_QUIZ_LEADERBOARD_SENT sid=%s elapsed=%.2fs participants=%s delivered=%s",
            sid,
            time.monotonic() - finish_started_at,
            total_live_participants,
            bool(leaderboard_sent),
        )

        # Cleanup cannot hold up the report or block the bot event loop.
        asyncio.create_task(force_remove_session_db(sid))

        channel_delivery_enabled = bool(system_data.get("feat_share_channel", True))
        report_destination = session["chat_id"]
        if delivery_plan["report_destination"] == "channel" and channel_delivery_enabled:
            report_destination = CHANNEL_USERNAME

        # The leaderboard has already been published. Generate and upload the
        # potentially large Word/PDF attachment in the background so later quiz
        # completion messages and auto-continue scheduling are not held up.
        if report_enabled:
            report_session = {
                "chat_id": session["chat_id"],
                "questions": copy.deepcopy(session["questions"]),
                "participants": copy.deepcopy(participant_registry),
            }
            report_quiz = copy.deepcopy(quiz)
            report_ranking = copy.deepcopy(ranking)
            report_unauthenticated = copy.deepcopy(unauthenticated_rows)
            report_task = asyncio.create_task(
                deliver_live_quiz_report_background(
                    sid,
                    report_session,
                    report_quiz,
                    report_ranking,
                    context,
                    report_unauthenticated,
                    delivery_plan["include_question_bank_in_report"],
                    report_destination,
                )
            )
            background_report_tasks.add(report_task)
            report_task.add_done_callback(background_report_tasks.discard)
            logger.info(
                "LIVE_QUIZ_REPORT_BACKGROUND_SCHEDULED sid=%s destination=%s questions=%s participants=%s",
                sid,
                report_destination,
                len(report_session["questions"]),
                total_live_participants,
            )

        guest_names = []
        ranked_ids = {str(x["uid"]) for x in ranking}
        for participant_id, item in participant_registry.items():
            if not isinstance(item, dict) or str(participant_id) in ranked_ids:
                continue
            if item.get("eligibility") in ("not_verified", "verification_unavailable"):
                guest_names.append(clean_markdown_name(item.get("name") or "Telegram user"))
        if guest_names:
            guest_lines = ["👤 *GUEST MEMBER*"] + [f"• {name}" for name in guest_names]
            await send_with_retry(context, session["chat_id"], text="\n".join(guest_lines), parse_mode="Markdown")

        if delivery_plan["send_separate_question_bank"]:
            bank_destination = CHANNEL_USERNAME if channel_delivery_enabled else session["chat_id"]
            question_bank_task = asyncio.create_task(
                send_automatic_question_bank(
                    quiz,
                    context,
                    bank_destination,
                    session["chat_id"],
                    total_live_participants,
                    report_enabled=report_enabled,
                )
            )

        for uid, p in players.items():
            uid_str = str(uid)
            u_data = ensure_user(int(uid), p["name"])
            session["session_id"] = sid
            u_data.setdefault("quiz_history", []).append(build_quiz_attempt_record(quiz, session, p))
            if u_data.get("last_month") != current_month:
                u_data["monthly_xp"] = 0
                u_data["monthly_played"] = 0
                u_data["last_month"] = current_month
            last_play = u_data.get("last_play_date", "")
            old_level = get_user_level(u_data.get("xp", 0))
            streak_bonus = 0
            if last_play != today_ist:
                try:
                    previous_day = datetime.date.fromisoformat(last_play)
                    consecutive = (now_ist.date() - previous_day).days == 1
                except Exception:
                    consecutive = False
                u_data["streak"] = int(u_data.get("streak", 0)) + 1 if consecutive else 1
                u_data["last_play_date"] = today_ist
                if system_data.get("feat_gamification", True) and u_data["streak"] in (7, 30):
                    streak_bonus = 25 if u_data["streak"] == 7 else 100
                    u_data["coins"] = int(u_data.get("coins", 0)) + streak_bonus
            u_data["xp"] += p["score"]
            u_data["played"] += 1
            u_data["monthly_xp"] += p["score"]
            u_data["monthly_played"] += 1
            u_data["correct_answers"] = u_data.get("correct_answers", 0) + p["correct"]
            u_data["wrong_answers"] = u_data.get("wrong_answers", 0) + p["wrong"]
            u_data["questions_solved"] = int(u_data.get("questions_solved", 0)) + p["correct"] + p["wrong"]
            u_data["fast_answers"] = u_data.get("fast_answers", 0) + p.get("fast_count", 0)
            u_data["last_quiz_title"] = quiz.get("title", "Unknown Quiz")
            u_data["last_quiz_score"] = p["score"]
            u_data["last_quiz_correct"] = p["correct"]
            u_data["last_quiz_wrong"] = p["wrong"]
            new_level = get_user_level(u_data.get("xp", 0))
            unlocked = award_eligible_achievements(
                u_data,
                perfect_score=(p.get("correct", 0) == len(session.get("questions", [])) and p.get("wrong", 0) == 0),
                topper=(bool(players) and p.get("score", 0) == max(player.get("score", 0) for player in players.values()) and p.get("correct", 0) > 0),
            )
            if unlocked or new_level != old_level or streak_bonus:
                notice = []
                if unlocked: notice.append("🏅 Unlocked: " + ", ".join(unlocked))
                if new_level != old_level: notice.append(f"⭐ New level: {new_level}")
                if streak_bonus: notice.append(f"🔥 {u_data['streak']}-day streak reward: +{streak_bonus} coins")
                try: await context.bot.send_message(int(uid), "\n".join(notice))
                except Exception: pass
                if unlocked: await send_effect(context, int(uid), "achievement")
                if streak_bonus: await send_effect(context, int(uid), "daily_bonus")

            # Live quiz completion is free for every participant; no Prime upsell.
            # ---- REFERRAL REWARD ----
            if system_data.get("feat_referral", True) and u_data.get("referred_by") and not u_data.get("referral_rewarded"):
                if u_data.get("played", 0) >= REFERRAL_MIN_QUIZ_TO_REWARD:
                    ref_uid = str(u_data["referred_by"])
                    if ref_uid in users_data:
                        referrer = users_data[ref_uid]
                        referrer["coins"] = referrer.get("coins", 0) + REFERRAL_REWARD_COINS
                        referrer["referrals_count"] = referrer.get("referrals_count", 0) + 1
                        u_data["referral_rewarded"] = True
                        needs_save = True
                        try:
                            await context.bot.send_message(
                                int(ref_uid),
                                f"🎉 *Congratulations!*\n\n"
                                f"Your friend *{clean_markdown_name(p['name'])}* joined using your invite link and played a quiz.\n"
                                f"You received *{REFERRAL_REWARD_COINS} coins*!\n\n"
                                f"🪙 Your total coins: {referrer['coins']}",
                                parse_mode="Markdown"
                            )
                            await send_effect(context, int(ref_uid), "referral")
                        except Exception:
                            pass

            existing = next((x for x in quiz_lb if str(x.get("user")) == str(uid)), None)
            if existing:
                if p["score"] > existing["score"]:
                    existing["score"] = p["score"]
                    existing["name"] = p["name"]
            else:
                quiz_lb.append({"user": int(uid), "name": p["name"], "score": p["score"]})

        quiz_lb.sort(key=lambda x: x.get("score", 0), reverse=True)
        needs_save = True



    except Exception as e:
        logger.error(f"Error during finish_group calculations: {e}")

    if question_bank_task:
        try:
            await question_bank_task
        except Exception as e:
            logger.error(f"Failed to deliver separate Question Bank: {e}")
    await send_effect(context, session["chat_id"], "quiz_complete")
    await send_effect(context, session["chat_id"], "leaderboard")
    if system_data.get("feat_ms_word_reports", True) and quiz.get("quiz_report_enabled", True):
        await send_effect(context, session["chat_id"], "report_card")

    try:
        end_msg = str(quiz.get("end_message", "") or "")
        if end_msg:
            saved_entities = quiz.get("end_message_entities") or []
            rich_entities = []
            for entity_data in saved_entities:
                try:
                    if isinstance(entity_data, dict):
                        rich_entities.append(MessageEntity.de_json(entity_data, context.bot))
                except Exception as entity_error:
                    logger.warning("Could not restore an End Message entity: %s", entity_error)
            if rich_entities:
                await send_with_retry(
                    context, session["chat_id"], text=end_msg,
                    entities=rich_entities, parse_mode=None,
                )
            else:
                # Backward compatibility for older saved quizzes that only stored Markdown text.
                await send_with_retry(context, session["chat_id"], text=end_msg, parse_mode="Markdown")
        auto_del_val = quiz.get("auto_delete", 0)
        delay_secs = int(auto_del_val) if isinstance(auto_del_val, (int, float, str)) and str(auto_del_val).isdigit() else 0
        if delay_secs > 0:
            asyncio.create_task(delayed_delete_task(session["chat_id"], session.get("sent_msgs", []), delay_secs, context))
    except Exception as e:
        logger.error(f"Error during final cleanup: {e}")
    split_id = quiz.get("split_id")
    split_cfg = system_data.get("quiz_splits", {}).get(split_id) if split_id else None
    current_part = int(quiz.get("split_part", 0) or 0)
    if split_cfg and split_cfg.get("auto_continue") and current_part < len(split_cfg.get("part_ids", [])):
        next_index = current_part
        ranges = split_cfg.get("ranges", [])
        countdown = max(0, int(split_cfg.get("countdown_seconds", 0)))
        split_cfg["group_id"] = session["chat_id"]
        pending = system_data.setdefault("pending_split_runs", [])
        pending[:] = [job for job in pending if not (job.get("split_id") == split_id and job.get("part_number") == next_index and job.get("chat_id") == session["chat_id"])]
        pending.append({"split_id": split_id, "part_number": next_index, "chat_id": session["chat_id"], "due_at": time.time() + countdown})
        if next_index < len(ranges):
            first, last = ranges[next_index]
            notice = f"🎯 Part {current_part} completed. Next: Part {current_part+1}, Questions {first}–{last}."
            notice += f"\n⏳ Starting in {countdown} seconds." if countdown else "\nThe next part will start shortly."
            try: await context.bot.send_message(session["chat_id"], notice)
            except Exception: pass
    needs_save = True

# =========================================================
# MS WORD REPORT (rich)
# =========================================================

def set_cell_background(cell, hex_color):
    try:
        from docx.oxml import parse_xml
        from docx.oxml.ns import nsdecls
        shading_elm = parse_xml(r'<w:shd {} w:fill="{}"/>'.format(nsdecls("w"), hex_color))
        cell._tc.get_or_add_tcPr().append(shading_elm)
    except Exception:
        pass

def add_hyperlink(paragraph, text, url):
    try:
        from docx.opc.constants import RELATIONSHIP_TYPE
        from docx.oxml.shared import OxmlElement, qn
        part = paragraph.part
        r_id = part.relate_to(url, RELATIONSHIP_TYPE.HYPERLINK, is_external=True)
        hyperlink = OxmlElement("w:hyperlink")
        hyperlink.set(qn("r:id"), r_id)
        new_run = OxmlElement("w:r")
        rPr = OxmlElement("w:rPr")
        c = OxmlElement("w:color")
        c.set(qn("w:val"), "0563C1")
        rPr.append(c)
        u = OxmlElement("w:u")
        u.set(qn("w:val"), "single")
        rPr.append(u)
        new_run.append(rPr)
        text_node = OxmlElement("w:t")
        text_node.text = text
        new_run.append(text_node)
        hyperlink.append(new_run)
        paragraph._p.append(hyperlink)
    except Exception:
        paragraph.add_run(f"{text} ({url})")

def add_hyperlinked_picture(paragraph, image_path, width, url):
    """Add a path or in-memory image with an external hyperlink relationship in DOCX."""
    if not image_path:
        return False
    if isinstance(image_path, (str, bytes, os.PathLike)) and not os.path.isfile(image_path):
        return False
    if hasattr(image_path, "seek"):
        image_path.seek(0)
    try:
        from docx.oxml import OxmlElement
        from docx.oxml.ns import qn
        from docx.opc.constants import RELATIONSHIP_TYPE
        run = paragraph.add_run()
        run.add_picture(image_path, width=width)
        rel_id = paragraph.part.relate_to(url, RELATIONSHIP_TYPE.HYPERLINK, is_external=True)
        link = OxmlElement("w:hyperlink")
        link.set(qn("r:id"), rel_id)
        paragraph._p.remove(run._r)
        link.append(run._r)
        paragraph._p.append(link)
        return True
    except Exception as exc:
        logger.warning("Could not hyperlink document image: %s", exc)
        return False

def document_url_for_target(target, title_contains):
    for link in get_document_settings().get("links", []):
        if link.get("enabled", True) and target in link.get("targets", []) and title_contains.lower() in link.get("title", "").lower():
            return link.get("url", "")
    defaults = {"whatsapp": WHATSAPP_LINK, "channel": CHANNEL_LINK, "group": GROUP_LINK}
    return defaults.get(title_contains.lower(), "")

def sync_create_word_report(quiz, session_questions, ranking, participants=None, unauthenticated=None, include_question_bank=False):
    try:
        from docx import Document
        from docx.shared import Inches, Pt, RGBColor
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        from docx.enum.table import WD_TABLE_ALIGNMENT
    except ImportError:
        return None
    try:
        doc = Document()
        document_cfg = get_document_settings()
        report_cfg = normalize_word_report_branding(document_cfg["types"]["word_report"])
        unauthenticated = list(unauthenticated or [])
        total_participants = len(ranking) + len(unauthenticated)
        all_report_rows = list(ranking) + list(unauthenticated)
        assets = document_cfg["assets"]
        try:
            section = doc.sections[0]
            margin = float(report_cfg.get("margin_inches", 0.7))
            section.top_margin = section.bottom_margin = section.left_margin = section.right_margin = Inches(margin)
            header = section.header
            header_para = header.paragraphs[0]
            header_para.text = ""
            header_para.style.font.color.rgb = RGBColor.from_string(report_cfg.get("heading_color", "006400"))
            header_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        except Exception:
            pass

        try:
            doc.styles["Normal"].font.name = report_cfg.get("font", "Calibri")
            doc.styles["Normal"].font.size = Pt(int(report_cfg.get("font_size", 11)))
        except Exception:
            pass
        logo_file = get_document_asset_path("main_logo") or None

        p_logo = doc.add_paragraph()
        p_logo.alignment = WD_ALIGN_PARAGRAPH.CENTER
        if logo_file:
            try:
                r_logo = p_logo.add_run()
                r_logo.add_picture(logo_file, width=Inches(2.0))
            except Exception:
                pass
        p_title = doc.add_paragraph()
        p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run_title = p_title.add_run("Horticulture Master\n")
        run_title.font.size = Pt(int(report_cfg.get("font_size", 11)) + 15)
        run_title.font.bold = True
        run_title.font.color.rgb = RGBColor.from_string(report_cfg.get("heading_color", "006400"))

        table_banner = doc.add_table(rows=1, cols=1)
        table_banner.alignment = WD_TABLE_ALIGNMENT.CENTER
        cell_banner = table_banner.rows[0].cells[0]
        set_cell_background(cell_banner, "006400")
        p_banner = cell_banner.paragraphs[0]
        p_banner.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run_banner = p_banner.add_run("FULL QUIZ REPORT CARD")
        run_banner.font.size = Pt(16)
        run_banner.font.bold = True
        run_banner.font.color.rgb = RGBColor(255, 255, 255)

        doc.add_paragraph()

        meta_table = doc.add_table(rows=7, cols=4)
        meta_table.alignment = WD_TABLE_ALIGNMENT.CENTER
        current_date = datetime.datetime.now(IST_TZ).strftime("%d %b %Y")
        current_time = datetime.datetime.now(IST_TZ).strftime("%I:%M %p")
        m_data = [
            ("Category", quiz.get("subject", "Uncategorized"), "Topic", quiz.get("topic", "General")),
            ("Total Questions", str(len(session_questions)), "Quiz Mode", "Live Quiz"),
            ("Timer / Q", f"{quiz.get('timer', 30)} Seconds", "Date", current_date),
            ("Time", current_time, "Marking Correct", f"+{quiz.get('mark_correct', 4):g}"),
            ("Marking Wrong", f"{quiz.get('mark_wrong', -1):g}", "Speed Bonus", f"≤ {SPEED_BONUS_TIME}s"),
            ("Total Participants", str(total_participants), "Authenticated", str(len(ranking))),
            ("Unauthenticated", str(len(unauthenticated)), "", "")
        ]
        for i, row_data in enumerate(m_data):
            row = meta_table.rows[i]
            r1 = row.cells[0].paragraphs[0].add_run(row_data[0] + " :" if row_data[0] else "")
            r1.bold = True
            row.cells[1].paragraphs[0].add_run(str(row_data[1]))
            r2 = row.cells[2].paragraphs[0].add_run(row_data[2] + " :" if row_data[2] else "")
            r2.bold = True
            row.cells[3].paragraphs[0].add_run(str(row_data[3]))

        doc.add_paragraph()

        table = doc.add_table(rows=1, cols=8)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        headers = ["Rank", "Name", "Score", "Correct", "Wrong", "Fast", "Time", "%"]
        for i, title in enumerate(headers):
            p = table.rows[0].cells[i].paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            r = p.add_run(title)
            r.font.bold = True
            r.font.size = Pt(9)
            r.font.color.rgb = RGBColor(255, 255, 255)
            set_cell_background(table.rows[0].cells[i], "006400")

        total_questions = max(len(session_questions), 1)
        for rank, p in enumerate(ranking, 1):
            cells = table.add_row().cells
            percentage = round((p["correct"] / total_questions) * 100, 2)
            values = [str(rank), str(p["name"]), str(p["score"]), str(p["correct"]), str(p["wrong"]), str(p["fast"]), format_time(p['time']), f"{percentage}%"]
            for i, val in enumerate(values):
                para = cells[i].paragraphs[0]
                para.alignment = WD_ALIGN_PARAGRAPH.CENTER
                run = para.add_run(val)
                run.font.size = Pt(9)
                if i == 2:
                    run.font.bold = True
                    run.font.color.rgb = RGBColor(0, 100, 0)
                if rank % 2 == 0:
                    set_cell_background(cells[i], "F5F5F5")

        # Keep question content out of the quiz report. Question banks are delivered
        # separately only when the quiz's Question Bank setting is enabled.

        # Keep every non-subscriber / unverified participant below the final
        # authenticated leaderboard row. Word will continue this table over as
        # many pages as required; no participant rows are truncated.
        if unauthenticated:
            doc.add_paragraph()
            unauth_heading = doc.add_paragraph()
            unauth_heading.alignment = WD_ALIGN_PARAGRAPH.CENTER
            unauth_title = unauth_heading.add_run("UNAUTHENTICATED MEMBERS")
            unauth_title.bold = True
            unauth_title.font.size = Pt(12)
            unauth_title.font.color.rgb = RGBColor(160, 90, 0)
            unauth_note = doc.add_paragraph(
                "These participants are not included in the authenticated ranking. "
                "Their answer statistics are recorded below."
            )
            unauth_note.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for run in unauth_note.runs:
                run.italic = True
                run.font.size = Pt(8)

            unauth_table = doc.add_table(rows=1, cols=8)
            unauth_table.alignment = WD_TABLE_ALIGNMENT.CENTER
            unauth_headers = ["No.", "Name", "Score", "Correct", "Wrong", "Fast", "Time", "%"]
            for column, label in enumerate(unauth_headers):
                header_cell = unauth_table.rows[0].cells[column]
                header_para = header_cell.paragraphs[0]
                header_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
                header_run = header_para.add_run(label)
                header_run.bold = True
                header_run.font.size = Pt(9)
                header_run.font.color.rgb = RGBColor(255, 255, 255)
                set_cell_background(header_cell, "8A5A00")
            try:
                from docx.oxml import OxmlElement
                from docx.oxml.ns import qn
                header_properties = unauth_table.rows[0]._tr.get_or_add_trPr()
                repeat_header = OxmlElement("w:tblHeader")
                repeat_header.set(qn("w:val"), "true")
                header_properties.append(repeat_header)
            except Exception:
                pass

            for row_number, person in enumerate(unauthenticated, 1):
                cells = unauth_table.add_row().cells
                correct_count = int(person.get("correct", 0) or 0)
                percentage = round((correct_count / total_questions) * 100, 2)
                values = [
                    str(row_number),
                    str(person.get("name") or "Unknown"),
                    f"{float(person.get('score', 0) or 0):g}",
                    str(correct_count),
                    str(int(person.get("wrong", 0) or 0)),
                    str(int(person.get("fast", 0) or 0)),
                    format_time(person.get("time", 0)),
                    f"{percentage:g}%",
                ]
                for column, value in enumerate(values):
                    paragraph = cells[column].paragraphs[0]
                    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    run = paragraph.add_run(value)
                    run.font.size = Pt(8)
                    if column == 2:
                        run.font.bold = True
                        run.font.color.rgb = RGBColor(160, 90, 0)
                    if row_number % 2 == 0:
                        set_cell_background(cells[column], "F8F4EC")
                status = str(person.get("status") or "")
                if status:
                    name_paragraph = cells[1].add_paragraph()
                    status_run = name_paragraph.add_run(status)
                    status_run.italic = True
                    status_run.font.size = Pt(7)
                    status_run.font.color.rgb = RGBColor(130, 90, 50)

        doc.add_paragraph()
        footer_table = doc.add_table(rows=1, cols=3)
        footer_table.alignment = WD_TABLE_ALIGNMENT.CENTER
        cell_sum = footer_table.rows[0].cells[0]
        set_cell_background(cell_sum, "F0F5F1")
        p_sum = cell_sum.paragraphs[0]
        p_sum.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_sum.add_run("SUMMARY").bold = True
        highest_score = max([float(p.get("score", 0) or 0) for p in all_report_rows]) if all_report_rows else 0
        avg_score = sum([float(p.get("score", 0) or 0) for p in all_report_rows]) / len(all_report_rows) if all_report_rows else 0
        sum_p = cell_sum.add_paragraph(
            f"\nTotal Participants: {total_participants}"
            f"\nAuthenticated: {len(ranking)}"
            f"\nUnauthenticated: {len(unauthenticated)}"
            f"\nTotal Questions: {total_questions}"
            f"\nHighest Score: {highest_score}"
            f"\nAverage Score: {avg_score:.2f}"
        )
        for r in sum_p.runs:
            r.font.color.rgb = RGBColor(0, 0, 0)

        cell_sig = footer_table.rows[0].cells[1]
        cell_sig.vertical_alignment = 1
        cell_sig.width = Inches(2.6)
        set_cell_background(cell_sig, "F0F5F1")
        cell_note = footer_table.rows[0].cells[2]
        set_cell_background(cell_note, "F0F5F1")
        p_note = cell_note.paragraphs[0]
        p_note.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_note.add_run("RULES & NOTE").bold = True
        note_p = cell_note.add_paragraph(
            f"\n• Fast Answer: within {SPEED_BONUS_TIME} seconds.\n"
            f"• Marking: +{quiz.get('mark_correct', 4):g} correct, {quiz.get('mark_wrong', -1):g} wrong.\n"
            f"• Keep learning and keep growing!"
        )
        for r in note_p.runs:
            r.font.color.rgb = RGBColor(0, 0, 0)



        doc.add_page_break()
        # Final platform page: Team branding first, then three direct platform QRs.
        team_branding_file = (
            get_document_asset_path("report_branding")
            or get_document_asset_path("verified_signature")
        )
        if team_branding_file and os.path.isfile(team_branding_file):
            p_brand = doc.add_paragraph()
            p_brand.alignment = WD_ALIGN_PARAGRAPH.CENTER
            try:
                # Match the opening main logo's 2-inch width.
                p_brand.add_run().add_picture(team_branding_file, width=Inches(2.0))
            except Exception as branding_error:
                logger.warning("Could not add final-page Team branding image: %s", branding_error)

        p_platform_title = doc.add_paragraph()
        p_platform_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        platform_title_run = p_platform_title.add_run("JOIN OFFICIAL PLATFORM")
        platform_title_run.bold = True
        platform_title_run.font.size = Pt(18)
        platform_title_run.font.color.rgb = RGBColor(0, 100, 0)

        p_platform_note = doc.add_paragraph()
        p_platform_note.alignment = WD_ALIGN_PARAGRAPH.CENTER
        platform_note_run = p_platform_note.add_run("Scan a QR code to join our official community.")
        platform_note_run.font.size = Pt(9)

        # Use the verified official platform URLs supplied for the report-card QR codes.
        # Do not let older saved document-customization URLs override these links.
        platform_links = build_official_platform_links(
            WHATSAPP_LINK,
            GROUP_LINK,
            CHANNEL_LINK,
        )
        platform_table = doc.add_table(rows=1, cols=len(platform_links))
        platform_table.alignment = WD_TABLE_ALIGNMENT.CENTER
        for column, platform in enumerate(platform_links):
            cell = platform_table.rows[0].cells[column]
            cell.vertical_alignment = 1
            qr_paragraph = cell.paragraphs[0]
            qr_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            try:
                qr_stream = BytesIO(build_whatsapp_qr_png(platform["url"], scale=3))
                if not add_hyperlinked_picture(qr_paragraph, qr_stream, Inches(1.15), platform["url"]):
                    qr_paragraph.add_run("QR unavailable")
            except Exception as qr_error:
                logger.warning("Could not generate %s report QR: %s", platform["label"], qr_error)
                qr_paragraph.add_run("QR unavailable")
            caption_paragraph = cell.add_paragraph()
            caption_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            caption_run = caption_paragraph.add_run(platform["label"])
            caption_run.bold = True
            caption_run.font.size = Pt(9)
            caption_run.font.color.rgb = RGBColor(0, 100, 0)
        if include_question_bank:
            doc.add_page_break()
            doc.add_heading("DETAILED QUESTION BANK", level=1)
            bank_count = append_compact_question_bank(doc, session_questions)
            signature = get_document_asset_path("question_signature")
            if signature and os.path.isfile(signature):
                p_sig = doc.add_paragraph()
                p_sig.alignment = WD_ALIGN_PARAGRAPH.RIGHT
                p_sig.add_run().add_picture(signature, width=Inches(1.5))
            logger.info("LIVE_QUIZ_WORD_QUESTION_BANK_RENDERED questions=%s", bank_count)

        if report_cfg.get("watermark"):
            doc.add_paragraph(report_cfg["watermark"]).alignment = WD_ALIGN_PARAGRAPH.CENTER
        # Keep only the single approved credit at the bottom of report pages.
        footer_para = doc.sections[0].footer.paragraphs[0]
        footer_para.text = "Conducted by Horticulture Master Team"
        footer_para.alignment = WD_ALIGN_PARAGRAPH.CENTER

        output = BytesIO()
        doc.save(output)
        output.seek(0)
        return output
    except Exception as e:
        logger.error(f"Sync Docx Gen error: {e}")
        return None

def sync_create_student_report_card(uid):
    """Build an individual Word report card with its own branding settings."""
    if not HAS_DOCX:
        return None
    try:
        from docx import Document
        from docx.shared import Inches, Pt, RGBColor
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        user = users_data.get(str(uid), {})
        cfg = get_document_settings()["types"]["student_report_card"]
        assets = get_document_settings()["assets"]
        is_prime = str(uid) in premium_members or user.get("is_premium", False)
        accent = "A87900" if is_prime else cfg.get("heading_color", "006400")
        doc = Document()
        section = doc.sections[0]
        margin = float(cfg.get("margin_inches", 0.7))
        section.top_margin = section.bottom_margin = section.left_margin = section.right_margin = Inches(margin)
        try:
            doc.styles["Normal"].font.name = cfg.get("font", "Calibri")
            doc.styles["Normal"].font.size = Pt(int(cfg.get("font_size", 11)))
        except Exception:
            pass
        header = section.header.paragraphs[0]
        header.text = cfg.get("header", "Horticulture Master Prime")
        header.alignment = WD_ALIGN_PARAGRAPH.CENTER
        header.runs[0].font.color.rgb = RGBColor.from_string(accent)
        logo = get_document_asset_path("main_logo")
        if logo and os.path.isfile(logo):
            p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.add_run().add_picture(logo, width=Inches(1.6))
        title = doc.add_paragraph(); title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = title.add_run(cfg.get("title", "Student Report Card")); run.bold = True
        run.font.size = Pt(int(cfg.get("font_size", 11)) + 12); run.font.color.rgb = RGBColor.from_string(accent)
        doc.add_paragraph(f"Student: {user.get('name', 'Student')}")
        if user.get("username"): doc.add_paragraph(f"Telegram: @{user['username']}")
        doc.add_paragraph(f"College: {user.get('college', 'Not set')}")
        doc.add_paragraph(f"Membership: {'Prime Scholar' if is_prime else 'Member'}")
        topics = user.get("topic_stats", {})
        correct = sum(int(v.get("correct", 0)) for v in topics.values())
        wrong = sum(int(v.get("wrong", 0)) for v in topics.values())
        attempted = correct + wrong
        total_questions = int(user.get("questions_solved", attempted))
        accuracy = (100 * correct / attempted) if attempted else 0
        stats = doc.add_table(rows=0, cols=2)
        stats.style = "Light Shading Accent 1"
        for label, value in [("Quizzes played", user.get("played", 0)), ("Questions solved", total_questions),
                             ("Correct", correct), ("Incorrect", wrong), ("Attempted", attempted),
                             ("Accuracy", f"{accuracy:.1f}%"), ("Coins", user.get("coins", 0)),
                              ("XP", user.get("xp", 0)), ("Current streak", user.get("streak", 0))]:
            cells = stats.add_row().cells; cells[0].text = str(label); cells[1].text = str(value)
        doc.add_heading("Topic Performance", level=2)
        for topic, data in sorted(topics.items(), key=lambda item: item[0].lower()):
            t_correct = int(data.get("correct", 0)); t_wrong = int(data.get("wrong", 0))
            t_attempted = t_correct + t_wrong
            doc.add_paragraph(f"{topic}: {t_correct}/{t_attempted} correct ({(100*t_correct/t_attempted):.1f}% accuracy)" if t_attempted else f"{topic}: no attempts", style="List Bullet")
        attempts = ensure_user_quiz_history(uid)
        if attempts:
            doc.add_heading("Quiz History", level=2)
            history_table = doc.add_table(rows=1, cols=7)
            history_table.style = "Light Shading Accent 1"
            for cell, label in zip(history_table.rows[0].cells, ["Date", "Category", "Topic", "Score", "Correct", "Wrong", "Accuracy"]):
                cell.text = label
            for attempt in reversed(attempts):
                cells = history_table.add_row().cells
                accuracy = attempt.get("accuracy")
                values = [attempt.get("date", ""), attempt.get("category", ""), attempt.get("topic", ""),
                          str(attempt.get("score", 0)), str(attempt.get("correct", 0) if attempt.get("correct") is not None else "—"),
                          str(attempt.get("wrong", 0) if attempt.get("wrong") is not None else "—"),
                          f"{accuracy:.1f}%" if accuracy is not None else "—"]
                for cell, value in zip(cells, values):
                    cell.text = str(value)
            doc.add_paragraph("Question level answers, skipped questions, and explanations are available in the Quiz History XLSX export.")
        doc.add_page_break()
        doc.add_heading("Connect with Horticulture Master", level=1)
        qr_path = get_document_asset_path("whatsapp_qr")
        whatsapp_url = document_url_for_target("student_report_card", "whatsapp")
        if qr_path and os.path.isfile(qr_path) and whatsapp_url:
            p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            add_hyperlinked_picture(p, qr_path, Inches(1.5), whatsapp_url)
            p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            add_hyperlink(p, cfg.get("qr_caption", "Join Horticulture Master Official WhatsApp Group"), whatsapp_url)
        for link in get_document_settings().get("links", []):
            if link.get("enabled", True) and "student_report_card" in link.get("targets", []):
                p = doc.add_paragraph(); add_hyperlink(p, link.get("title", "Link"), link.get("url", ""))
        verified = doc.add_paragraph(); verified.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        verified.add_run("Verified By\nHorticulture Master Team\n").bold = True
        verify_image = get_document_asset_path("verified_signature")
        if verify_image and os.path.isfile(verify_image):
            verified.add_run().add_picture(verify_image, width=Inches(1.2))
        if cfg.get("footer"): section.footer.paragraphs[0].text = cfg["footer"]
        out = BytesIO(); doc.save(out); out.seek(0); return out
    except Exception as exc:
        logger.error("Student report card generation failed: %s", exc)
        return None

async def create_word_report(session, quiz, ranking, context, unauthenticated=None, include_question_bank=False, destination_chat_id=None):
    report_started_at = time.monotonic()
    participant_roster = session.get("participants", {})
    unauthenticated = list(unauthenticated or [])
    use_pdf_report = bool(
        include_question_bank
        and str(quiz.get("question_bank_format", "word") or "word").strip().lower() == "pdf"
    )
    if use_pdf_report:
        official_links = build_official_platform_links(
            WHATSAPP_LINK,
            GROUP_LINK,
            CHANNEL_LINK,
        )
        team_branding_file = (
            get_document_asset_path("report_branding")
            or get_document_asset_path("verified_signature")
        )
        output = await asyncio.to_thread(
            sync_create_pdf_report,
            quiz,
            session["questions"],
            ranking,
            unauthenticated,
            get_document_asset_path("main_logo"),
            team_branding_file,
            official_links,
            True,
            get_document_asset_path("question_signature"),
        )
        extension = "pdf"
    else:
        output = await asyncio.to_thread(
            sync_create_word_report,
            quiz,
            session["questions"],
            ranking,
            participant_roster,
            unauthenticated,
            bool(include_question_bank),
        )
        extension = "docx"

    generation_seconds = time.monotonic() - report_started_at
    output_bytes = None
    if output:
        try:
            output_bytes = output.getbuffer().nbytes
        except Exception:
            pass
    logger.info(
        "LIVE_QUIZ_REPORT_GENERATION_FINISHED format=%s topic=%s seconds=%.2f bytes=%s generated=%s",
        "PDF" if use_pdf_report else "Word",
        quiz.get("topic", "Unknown"),
        generation_seconds,
        output_bytes,
        bool(output),
    )

    target_chat_id = destination_chat_id or session["chat_id"]
    if not output:
        logger.error(
            "Live quiz %s report generation returned no document for topic %s",
            "PDF" if use_pdf_report else "Word",
            quiz.get("topic", "Unknown"),
        )
        try:
            await context.bot.send_message(
                session["chat_id"],
                f"⚠️ {'PDF' if use_pdf_report else 'MS Word'} report could not be generated. Please check the bot's report-generation logs.",
            )
        except Exception:
            pass
        return False

    topic_clean = re.sub(r'\W+', '_', quiz.get("topic") or quiz.get("subject") or "Report")[:24]
    filename = f"Horticulture_Master_{topic_clean}.{extension}"
    output.name = filename
    report_title = "Quiz Report + Question Bank" if include_question_bank else "Quiz Report"
    category = quiz.get("subject") or quiz.get("category") or "Uncategorized"
    topic = quiz.get("topic") or "General"
    caption = (
        f"📄 *Horticulture Master — {report_title}*\n\n"
        f"👥 Total Participants: {len(ranking) + len(unauthenticated)}\n"
        f"📚 Category: *{escape_markdown(category)}*\n"
        f"🎯 Topic: *{escape_markdown(topic)}*\n\n"
        f"Conducted by *Horticulture Master Team*"
    )
    upload_started_at = time.monotonic()
    delivered = await send_with_retry(
        context,
        target_chat_id,
        document=output,
        filename=filename,
        caption=caption,
        parse_mode="Markdown",
        read_timeout=600,
        write_timeout=600,
        connect_timeout=120,
    )
    upload_seconds = time.monotonic() - upload_started_at
    logger.info(
        "LIVE_QUIZ_REPORT_UPLOAD_FINISHED format=%s topic=%s seconds=%.2f bytes=%s delivered=%s",
        "PDF" if use_pdf_report else "Word",
        quiz.get("topic", "Unknown"),
        upload_seconds,
        output_bytes,
        bool(delivered),
    )
    if not delivered:
        logger.error(
            "Live quiz %s report upload failed for quiz %s",
            "PDF" if use_pdf_report else "Word",
            quiz.get("topic", "Unknown"),
        )
        try:
            await context.bot.send_message(
                session["chat_id"],
                f"⚠️ {'PDF' if use_pdf_report else 'MS Word'} report could not be delivered. Please check the bot logs or destination permissions.",
            )
        except Exception:
            pass
        return False
    return True


async def deliver_live_quiz_report_background(
    sid, session, quiz, ranking, context, unauthenticated, include_question_bank, destination_chat_id
):
    """Generate and upload a live-quiz report without blocking quiz completion."""
    started_at = time.monotonic()
    try:
        delivered = await create_word_report(
            session,
            quiz,
            ranking,
            context,
            unauthenticated,
            include_question_bank=bool(include_question_bank),
            destination_chat_id=destination_chat_id,
        )
        logger.info(
            "LIVE_QUIZ_REPORT_BACKGROUND_FINISHED sid=%s elapsed=%.2fs delivered=%s",
            sid,
            time.monotonic() - started_at,
            bool(delivered),
        )
    except Exception:
        logger.exception("LIVE_QUIZ_REPORT_BACKGROUND_CRASHED sid=%s", sid)


def watermark_pil_image(img_bytes):
    try:
        img = Image.open(BytesIO(img_bytes)).convert("RGBA")
        txt = Image.new('RGBA', img.size, (255, 255, 255, 0))
        draw = ImageDraw.Draw(txt)
        w, h = img.size
        text = "© Horticulture Master"
        draw.text((w / 4, h - (h / 10)), text, fill=(0, 100, 0, 180))
        out = Image.alpha_composite(img, txt).convert("RGB")
        buf = BytesIO()
        out.save(buf, format="JPEG")
        return buf.getvalue()
    except Exception:
        return img_bytes

def sync_generate_word_doc(quiz, downloaded_photos):
    try:
        from docx import Document
        from docx.shared import Inches, Pt, RGBColor
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        doc = Document()
        doc_settings = get_document_settings()
        cfg = doc_settings["types"]["word_question_bank"]
        assets = doc_settings["assets"]
        try:
            section = doc.sections[0]
            margin = float(cfg.get("margin_inches", 0.7))
            section.top_margin = section.bottom_margin = section.left_margin = section.right_margin = Inches(margin)
            header = section.header
            header_para = header.paragraphs[0]
            header_para.text = cfg.get("header", "Horticulture Master Prime")
            header_para.style.font.color.rgb = RGBColor.from_string(cfg.get("heading_color", "006400"))
            header_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        except Exception:
            pass
        try:
            doc.styles["Normal"].font.name = cfg.get("font", "Calibri")
            doc.styles["Normal"].font.size = Pt(int(cfg.get("font_size", 11)))
        except Exception:
            pass
        logo_file = get_document_asset_path("main_logo") or None
        if logo_file and os.path.isfile(logo_file):
            p_logo = doc.add_paragraph()
            p_logo.alignment = WD_ALIGN_PARAGRAPH.CENTER
            r_logo = p_logo.add_run()
            r_logo.add_picture(logo_file, width=Inches(2.0))
        p_title = doc.add_paragraph()
        p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        qbank_title = str(cfg.get("title") or "Horticulture Master Question Bank").replace("Prime", "").replace("⭐", "").strip()
        if "Question Bank" not in qbank_title:
            qbank_title = "Horticulture Master Question Bank"
        run_title = p_title.add_run(qbank_title + "\n")
        run_title.font.size = Pt(int(cfg.get("font_size", 11)) + 13)
        run_title.font.bold = True
        run_title.font.color.rgb = RGBColor.from_string(cfg.get("heading_color", "006400"))
        doc.add_paragraph(f"Category: {quiz.get('subject', 'General')}")
        doc.add_paragraph(f"Topic: {quiz.get('topic', 'Quiz')}")
        doc.add_paragraph(f"Total Questions: {len(quiz['questions'])}\n")
        for idx, q in enumerate(quiz['questions']):
            if q.get("tag"):
                p_tag = doc.add_paragraph()
                p_tag.alignment = WD_ALIGN_PARAGRAPH.CENTER
                tag_run = p_tag.add_run(f"✨ 🏷 ❰ {q['tag']} ❱ ✨")
                tag_run.bold = True
                tag_run.font.color.rgb = RGBColor.from_string(cfg.get("heading_color", "006400"))
            p_q = doc.add_paragraph()
            r_q = p_q.add_run(f"Q{idx + 1}. {q['question']}")
            r_q.font.bold = True
            if q.get("source_question_id"):
                doc.add_paragraph("Question ID: " + str(q["source_question_id"]))
            for meta_key, meta_label in (("book_tag","Book"),("book_author","Author"),("book_edition","Edition"),("chapter_tag","Chapter"),("source_tag","Source")):
                if q.get(meta_key): doc.add_paragraph(meta_label + ": " + str(q[meta_key]))
            if q.get('photo') and q['photo'] in downloaded_photos:
                try:
                    img_bytes = downloaded_photos[q['photo']]
                    wm_img_bytes = watermark_pil_image(img_bytes)
                    doc.add_picture(BytesIO(wm_img_bytes), width=Inches(3.5))
                except Exception as e:
                    logger.error(f"Failed to embed photo: {e}")
            matching_rows = q.get("matching_rows") or []
            if isinstance(matching_rows, list) and matching_rows:
                match_table = doc.add_table(rows=1, cols=2)
                match_table.style = "Light Shading Accent 1"
                for cell, label in zip(
                    match_table.rows[0].cells,
                    [str(q.get("list1_title") or "List I"), str(q.get("list2_title") or "List II")]
                ):
                    cell.text = label
                    set_cell_background(cell, "DCEBDD")
                    for run in cell.paragraphs[0].runs:
                        run.bold = True
                for row_data in matching_rows:
                    cells = match_table.add_row().cells
                    left_marker = str(row_data.get("left_marker") or "")
                    right_marker = str(row_data.get("right_marker") or "")
                    cells[0].text = (left_marker + ". " if left_marker else "") + str(row_data.get("left") or row_data.get("list1") or "")
                    cells[1].text = (right_marker + ". " if right_marker else "") + str(row_data.get("right") or row_data.get("list2") or "")
            for opt_idx, opt in enumerate(q['options']):
                p_opt = doc.add_paragraph(f"   {chr(65 + opt_idx)}) {opt}")
                if cfg.get("include_answers", True) and opt_idx == q['correct']:
                    p_opt.runs[0].font.bold = True
                    p_opt.runs[0].font.color.rgb = RGBColor(0, 128, 0)
            exp = q.get('explanation', '')
            if cfg.get("include_explanations", True) and exp and exp != "No explanation provided.":
                p_exp = doc.add_paragraph()
                r_exp = p_exp.add_run(f"Explanation: {exp}")
                r_exp.font.italic = True
                r_exp.font.color.rgb = RGBColor(100, 100, 100)
            doc.add_paragraph()
        doc.add_page_break()
        final = doc.add_paragraph()
        final.alignment = WD_ALIGN_PARAGRAPH.CENTER
        whatsapp_url = document_url_for_target("word_question_bank", "whatsapp")
        qr_path = get_document_asset_path("whatsapp_qr")
        if qr_path and whatsapp_url:
            add_hyperlinked_picture(final, qr_path, Inches(1.8), whatsapp_url)
        caption = cfg.get("qr_caption", "Join Horticulture Master Official WhatsApp Group")
        p_caption = doc.add_paragraph()
        p_caption.alignment = WD_ALIGN_PARAGRAPH.CENTER
        if whatsapp_url:
            add_hyperlink(p_caption, caption, whatsapp_url)
        else:
            p_caption.add_run(caption)
        if whatsapp_url:
            p_click = doc.add_paragraph()
            p_click.alignment = WD_ALIGN_PARAGRAPH.CENTER
            add_hyperlink(p_click, "Click to Join WhatsApp", whatsapp_url)
        signature = get_document_asset_path("question_signature")
        if signature and os.path.isfile(signature):
            p_sig = doc.add_paragraph()
            p_sig.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            p_sig.add_run().add_picture(signature, width=Inches(1.5))
        if cfg.get("watermark"):
            doc.add_paragraph(cfg["watermark"]).alignment = WD_ALIGN_PARAGRAPH.CENTER
        if cfg.get("footer"):
            doc.sections[0].footer.paragraphs[0].text = cfg["footer"]
        output = BytesIO()
        doc.save(output)
        output.seek(0)
        return output
    except Exception as e:
        logger.error(f"Sync Docx Gen error: {e}")
        return None

def sync_generate_pdf_question_bank(quiz):
    """Create a readable, Word-style PDF question bank with matching tables and a linked QR page."""
    if not HAS_REPORTLAB:
        return None
    try:
        from xml.sax.saxutils import escape
        from reportlab.lib import colors
        from reportlab.lib.enums import TA_CENTER, TA_LEFT
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image as RLImage, PageBreak, Table, TableStyle
        from live_quiz_pdf import _office_font_names

        font_name, bold_font = _office_font_names()
        document_settings = get_document_settings()
        cfg = document_settings["types"]["pdf_question_bank"]
        margin = float(cfg.get("margin_inches", 0.7)) * inch
        output = BytesIO()
        doc = SimpleDocTemplate(
            output, pagesize=A4,
            leftMargin=margin, rightMargin=margin,
            topMargin=margin, bottomMargin=margin,
        )
        heading_hex = "#" + cfg.get("heading_color", "006400")
        body_hex = "#" + cfg.get("body_color", "202020")
        heading_color = colors.HexColor(heading_hex)
        body_color = colors.HexColor(body_hex)
        # Match the readable MS Word question-bank body size, even if an older
        # saved PDF customization contains a very small font-size value.
        base_font_size = max(11, min(16, int(cfg.get("font_size", 11))))
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            "HMPTitle", parent=styles["Title"], fontName=bold_font,
            fontSize=base_font_size + 13, leading=(base_font_size + 13) * 1.25,
            textColor=heading_color, alignment=TA_CENTER, spaceAfter=12,
        )
        body_style = ParagraphStyle(
            "HMPBody", parent=styles["BodyText"], fontName=font_name,
            fontSize=base_font_size, leading=base_font_size * 1.42,
            textColor=body_color, alignment=TA_LEFT, spaceAfter=5,
        )
        question_style = ParagraphStyle(
            "HMPQuestion", parent=body_style, fontSize=base_font_size + 0.5,
            leading=(base_font_size + 0.5) * 1.4, spaceBefore=8, spaceAfter=5,
        )
        metadata_style = ParagraphStyle(
            "HMPMetadata", parent=body_style, fontSize=base_font_size,
            leading=base_font_size * 1.35, spaceAfter=3,
        )
        option_style = ParagraphStyle(
            "HMPOption", parent=body_style, leftIndent=14,
            firstLineIndent=0, spaceAfter=3,
        )
        explanation_style = ParagraphStyle(
            "HMPExplanation", parent=body_style, fontSize=base_font_size,
            leading=base_font_size * 1.4, textColor=colors.HexColor("#555555"),
            leftIndent=12, spaceBefore=3, spaceAfter=7,
        )
        tag_style = ParagraphStyle(
            "HMPTag", parent=body_style, alignment=TA_CENTER,
            textColor=heading_color, spaceBefore=4, spaceAfter=3,
        )
        table_header_style = ParagraphStyle(
            "HMPMatchHeader", parent=body_style, fontSize=base_font_size,
            leading=base_font_size * 1.3, textColor=heading_color,
        )
        table_cell_style = ParagraphStyle(
            "HMPMatchCell", parent=body_style, fontSize=base_font_size,
            leading=base_font_size * 1.35, spaceAfter=0,
        )

        story = []
        logo = get_document_asset_path("main_logo")
        if logo and os.path.isfile(logo):
            logo_flowable = RLImage(logo, width=2.0 * inch, height=2.0 * inch, kind="proportional")
            logo_flowable.hAlign = "CENTER"
            story.extend([logo_flowable, Spacer(1, 8)])

        pdf_title = "Horticulture Master Question Bank"
        story.append(Paragraph(escape(pdf_title), title_style))
        story.append(Paragraph(f"<b>Category:</b> {escape(str(quiz.get('subject', 'General')))}", metadata_style))
        story.append(Paragraph(f"<b>Topic:</b> {escape(str(quiz.get('topic', 'Quiz')))}", metadata_style))
        story.append(Paragraph(f"<b>Total Questions:</b> {len(quiz.get('questions', []))}", metadata_style))
        story.append(Spacer(1, 8))

        for index, question in enumerate(quiz.get("questions", []), 1):
            if not isinstance(question, dict):
                continue
            question_text = str(question.get("question") or question.get("text") or "")
            matching_rows = question.get("matching_rows") or []
            if not matching_rows:
                parsed_matching = extract_matching_structure(question_text)
                if parsed_matching:
                    question_text = str(parsed_matching.get("question") or question_text)
                    matching_rows = parsed_matching.get("matching_rows") or []
                    list1_title = parsed_matching.get("list1_title") or question.get("list1_title") or "List I"
                    list2_title = parsed_matching.get("list2_title") or question.get("list2_title") or "List II"
                else:
                    list1_title = question.get("list1_title") or "List I"
                    list2_title = question.get("list2_title") or "List II"
            else:
                list1_title = question.get("list1_title") or "List I"
                list2_title = question.get("list2_title") or "List II"

            if question.get("tag"):
                story.append(Paragraph(f"<b>✨ 🏷 ❰ {escape(str(question['tag']))} ❱ ✨</b>", tag_style))
            story.append(Paragraph(
                f"<b>Q{index}. {escape(question_text).replace(chr(10), '<br/>')}</b>",
                question_style,
            ))
            if question.get("source_question_id"):
                story.append(Paragraph(
                    f"<b>Question ID:</b> {escape(str(question['source_question_id']))}",
                    metadata_style,
                ))
            for meta_key, meta_label in (
                ("book_tag", "Book"), ("book_author", "Author"),
                ("book_edition", "Edition"), ("chapter_tag", "Chapter"),
                ("source_tag", "Source"),
            ):
                if question.get(meta_key):
                    story.append(Paragraph(
                        f"<b>{meta_label}:</b> {escape(str(question[meta_key]))}",
                        metadata_style,
                    ))

            if isinstance(matching_rows, list) and matching_rows:
                table_data = [[
                    Paragraph(f"<b>{escape(str(list1_title))}</b>", table_header_style),
                    Paragraph(f"<b>{escape(str(list2_title))}</b>", table_header_style),
                ]]
                for row_index, row_data in enumerate(matching_rows):
                    row_data = row_data if isinstance(row_data, dict) else {}
                    left_marker = str(row_data.get("left_marker") or chr(65 + row_index))
                    right_marker = str(row_data.get("right_marker") or (row_index + 1))
                    left_value = str(row_data.get("left") or row_data.get("list1") or "")
                    right_value = str(row_data.get("right") or row_data.get("list2") or "")
                    table_data.append([
                        Paragraph(escape(left_marker + ". " + left_value), table_cell_style),
                        Paragraph(escape(right_marker + ". " + right_value), table_cell_style),
                    ])
                match_table = Table(
                    table_data,
                    colWidths=[doc.width * 0.5, doc.width * 0.5],
                    repeatRows=1,
                    hAlign="LEFT",
                )
                match_table.setStyle(TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#DCEBDD")),
                    ("GRID", (0, 0), (-1, -1), 0.6, colors.HexColor("#A8B9A8")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ]))
                story.extend([match_table, Spacer(1, 7)])

            correct = question.get("correct", question.get("answer"))
            if isinstance(correct, str) and len(correct.strip()) == 1 and correct.strip().upper() in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
                correct = ord(correct.strip().upper()) - 65
            correct_indices = set(correct if isinstance(correct, list) else ([correct] if isinstance(correct, int) else []))
            for option_idx, option in enumerate(question.get("options", [])):
                option_text = f"{chr(65 + option_idx)}) {escape(str(option))}"
                if cfg.get("include_answers", True) and option_idx in correct_indices:
                    option_text = f"<font color='#008000'><b>{option_text} ✓</b></font>"
                story.append(Paragraph(option_text, option_style))

            explanation = question.get("explanation", "")
            if cfg.get("include_explanations", True) and explanation and explanation != "No explanation provided.":
                story.append(Paragraph(
                    f"<i>Explanation: {escape(str(explanation)).replace(chr(10), '<br/>')}</i>",
                    explanation_style,
                ))
            story.append(Spacer(1, 8))

        story.append(PageBreak())
        story.append(Spacer(1, 0.8 * inch))
        story.append(Paragraph(
            "Join Horticulture Master",
            ParagraphStyle("JoinTitle", parent=title_style, fontSize=16, leading=20),
        ))
        whatsapp_url = document_url_for_target("pdf_question_bank", "whatsapp")
        qr_path = get_document_asset_path("whatsapp_qr")
        if qr_path and os.path.isfile(qr_path):
            class ClickableImage(RLImage):
                def __init__(self, filename, url, size):
                    super().__init__(filename, width=size, height=size, kind="proportional")
                    self.url = url
                    self.hAlign = "CENTER"
                def draw(self):
                    RLImage.draw(self)
                    if self.url:
                        self.canv.linkURL(self.url, (0, 0, self.drawWidth, self.drawHeight), relative=1, thickness=0)
            qr = ClickableImage(qr_path, whatsapp_url, 1.6 * inch)
            story.extend([qr, Spacer(1, 8)])
        caption = escape(cfg.get("qr_caption", "Join Horticulture Master Official WhatsApp Group"))
        if whatsapp_url:
            story.append(Paragraph(
                f"<link href='{escape(whatsapp_url)}' color='blue'>{caption}</link>",
                ParagraphStyle("QRCapt", parent=body_style, alignment=TA_CENTER),
            ))
            story.append(Paragraph(
                f"<link href='{escape(whatsapp_url)}' color='blue'>Click to Join WhatsApp</link>",
                ParagraphStyle("QRLink", parent=body_style, alignment=TA_CENTER),
            ))
        signature = get_document_asset_path("question_signature")
        if signature and os.path.isfile(signature):
            sig = RLImage(signature, width=1.4 * inch, height=0.5 * inch, kind="proportional")
            sig.hAlign = "RIGHT"
            story.extend([Spacer(1, 0.5 * inch), sig])

        def page_decor(canvas, page):
            canvas.saveState()
            canvas.setFillColor(heading_color)
            if cfg.get("header"):
                canvas.setFont(font_name, 8)
                canvas.drawCentredString(A4[0] / 2, A4[1] - margin / 2, cfg["header"])
            if cfg.get("footer"):
                canvas.setFont(font_name, 8)
                canvas.drawCentredString(A4[0] / 2, margin / 2, cfg["footer"])
            canvas.setFont("Helvetica", 8)
            canvas.drawRightString(A4[0] - margin, margin / 2, str(page))
            canvas.restoreState()

        doc.build(story, onFirstPage=page_decor, onLaterPages=page_decor)
        output.seek(0)
        return output
    except Exception as exc:
        logger.error("PDF question bank generation failed: %s", exc)
        return None


async def generate_word_doc(quiz, context, chat_id):
    if not HAS_DOCX:
        await context.bot.send_message(chat_id, "❌ DOCX support missing.")
        return
    m_anim = await context.bot.send_message(chat_id, "⏳ Generating MS Word Document... Please wait.")
    downloaded_photos = {}
    for q in quiz.get('questions', []):
        if q.get('photo'):
            try:
                file = await context.bot.get_file(q['photo'])
                img_bytes = await file.download_as_bytearray()
                downloaded_photos[q['photo']] = img_bytes
            except Exception as e:
                logger.error(f"Could not download photo: {e}")
    output = await asyncio.to_thread(sync_generate_word_doc, quiz, downloaded_photos)
    if output:
        topic_clean = re.sub(r'\W+', '_', quiz.get("topic", "Report"))[:20]
        filename = f"HM_Prime_QBank_{topic_clean}.docx"
        try:
            await context.bot.delete_message(chat_id=chat_id, message_id=m_anim.message_id)
        except Exception:
            pass
        cat = quiz.get("subject", "General")
        top = quiz.get("topic", "Quiz")
        await send_with_retry(
            context, chat_id, document=output, filename=filename,
            caption=f"📄 *Question Bank*\n\n📚 Category: *{escape_markdown(cat)}*\n📌 Topic: *{escape_markdown(top)}*",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("📢 Forward to Groups", callback_data=f"fw_doc|{filename}")],
                [InlineKeyboardButton("📢 Forward to Channel", callback_data=f"fw_doc_ch|{filename}")]
            ])
        )
    else:
        await context.bot.send_message(chat_id, "❌ Failed to generate MS Word file.")

async def generate_pdf_question_bank(quiz, context, chat_id):
    if not HAS_REPORTLAB:
        await context.bot.send_message(chat_id, "PDF export requires reportlab. Install the updated requirements.txt.")
        return
    result = await asyncio.to_thread(sync_generate_pdf_question_bank, quiz)
    if not result:
        await context.bot.send_message(chat_id, "Could not generate the PDF question bank.")
        return
    topic = re.sub(r"\W+", "_", quiz.get("topic", "Questions"))[:32]
    filename = f"HMP_QBank_{topic}.pdf"
    result.name = filename
    category = quiz.get("subject", "General")
    topic_name = quiz.get("topic") or "General"
    caption = (
        f"📄 *PDF Question Bank*\n\n"
        f"📚 Category: *{escape_markdown(category)}*\n"
        f"📌 Topic: *{escape_markdown(topic_name)}*"
    )
    await send_with_retry(
        context,
        chat_id,
        document=result,
        filename=filename,
        caption=caption,
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("📢 Forward to Groups", callback_data=f"fw_doc|{filename}")],
            [InlineKeyboardButton("📢 Forward to Channel", callback_data=f"fw_doc_ch|{filename}")],
        ]),
        read_timeout=600,
        write_timeout=600,
        connect_timeout=120,
    )



async def send_automatic_question_bank(quiz, context, destination_chat_id, notify_chat_id, total_participants, report_enabled=False):
    """Generate the optional live-quiz question bank and send it to the channel."""
    output_format = str(quiz.get("question_bank_format", "word") or "word").strip().lower()
    if output_format not in ("word", "pdf"):
        output_format = "word"

    if output_format == "pdf":
        output = await asyncio.to_thread(sync_generate_pdf_question_bank, quiz)
        extension = "pdf"
    else:
        photo_ids = list(dict.fromkeys(
            str(question.get("photo"))
            for question in quiz.get("questions", [])
            if question.get("photo")
        ))
        semaphore = asyncio.Semaphore(8)

        async def download_photo(photo_id):
            try:
                async with semaphore:
                    telegram_file = await context.bot.get_file(photo_id)
                    image_bytes = await telegram_file.download_as_bytearray()
                return photo_id, bytes(image_bytes)
            except Exception as exc:
                logger.warning("Auto Question Bank photo download failed for %s: %s", photo_id, exc)
                return photo_id, None

        photo_results = await asyncio.gather(*(download_photo(photo_id) for photo_id in photo_ids))
        downloaded_photos = {photo_id: data for photo_id, data in photo_results if data}
        output = await asyncio.to_thread(sync_generate_word_doc, quiz, downloaded_photos)
        extension = "docx"

    if not output:
        try:
            await context.bot.send_message(notify_chat_id, f"⚠️ Auto Question Bank ({output_format.upper()}) could not be generated.")
        except Exception:
            pass
        return

    topic_clean = re.sub(r'\W+', '_', quiz.get("topic", "Questions"))[:32]
    filename = f"Horticulture_Master_Question_Bank_{topic_clean}.{extension}"
    output.name = filename
    caption_title = f"Question Bank ({output_format.upper()})"
    report_note = "\n📝 Quiz Report: shared in group" if report_enabled else ""
    category = quiz.get("subject") or quiz.get("category") or "Uncategorized"
    topic = quiz.get("topic") or "General"
    caption = (
        f"📚 *{caption_title}*\n\n"
        f"👥 Total Participants: {int(total_participants)}\n"
        f"📚 Category: *{escape_markdown(category)}*\n"
        f"🎯 Topic: *{escape_markdown(topic)}*"
        f"{report_note}\n\n"
        f"Conducted by *Horticulture Master Team*"
    )
    try:
        await send_with_retry(
            context,
            destination_chat_id,
            document=output,
            filename=filename,
            caption=caption,
            parse_mode="Markdown",
            read_timeout=600,
            write_timeout=600,
            connect_timeout=120,
        )
    except Exception as exc:
        logger.error("Automatic Question Bank delivery failed: %s", exc)
        try:
            await context.bot.send_message(notify_chat_id, "⚠️ Auto Question Bank could not be delivered to the configured destination.")
        except Exception:
            pass


# =========================================================
# AI QUIZ CREATOR (Gemini – Admin only)
# =========================================================

async def finish_ai_quiz_wizard(uid, st, context, chat_id):
    topic = st.get("ai_topic", "")
    count = int(st.get("ai_count", 10))
    config = {
        "level": st.get("ai_level", "Moderate"),
        "formats": st.get("ai_formats", ["direct"]),
        "attach_photos": bool(st.get("ai_attach_photos")),
        "photo_scope": st.get("ai_photo_scope", "none"),
        "custom_prompt": st.get("ai_custom_prompt", "")
    }
    st["mode"] = "done"
    await context.bot.send_message(chat_id, f"📚 Preparing questions: {count} questions · {config['level']}...")
    await generate_ai_quiz(uid, topic, count, context, chat_id, config)


async def _commons_image_for_question(question_text):
    """Find a relevant freely reusable educational image on Wikimedia Commons."""
    try:
        terms = re.sub(r"[^A-Za-z0-9 ]", " ", str(question_text or ""))[:180]
        terms = " ".join(terms.split()[:12])
        if not terms: return None
        params = urllib.parse.urlencode({
            "action":"query", "generator":"search", "gsrsearch":terms,
            "gsrnamespace":6, "gsrlimit":5, "prop":"imageinfo",
            "iiprop":"url|extmetadata", "iiurlwidth":900, "format":"json"
        })
        url = "https://commons.wikimedia.org/w/api.php?" + params
        def fetch():
            req = urllib.request.Request(url, headers={"User-Agent":"HorticultureMasterBot/1.0 (educational quiz image search)"})
            with urllib.request.urlopen(req, timeout=8) as response:
                return json.loads(response.read().decode("utf-8"))
        data = await asyncio.to_thread(fetch)
        pages = (data.get("query") or {}).get("pages") or {}
        for page in pages.values():
            info = (page.get("imageinfo") or [{}])[0]
            image_url = info.get("thumburl") or info.get("url")
            if image_url and re.search(r"\.(jpg|jpeg|png|webp)(\?|$)", image_url, re.I):
                meta = info.get("extmetadata") or {}
                return {"url": image_url, "title": page.get("title",""),
                        "source_url": "https://commons.wikimedia.org/wiki/" + urllib.parse.quote(str(page.get("title","")).replace(" ", "_")),
                        "license": (meta.get("LicenseShortName") or {}).get("value",""),
                        "artist": (meta.get("Artist") or {}).get("value","")}
    except Exception as exc:
        logger.info("Commons image lookup skipped: %s", exc)
    return None


async def generate_ai_quiz(uid, topic, count, context, chat_id, config=None):
    """Generate quiz with Gemini + light progress animation."""
    global needs_save
    active_provider = ai_provider_for_category("quiz")
    if not active_provider:
        await context.bot.send_message(chat_id, "❌ No AI provider is configured for Bot Quiz. Set a provider key in Admin → AI Provider Studio and assign the Quiz category.")
        return

    # Light animation frames
    anim = await context.bot.send_message(chat_id, "📚 *Preparing your question set...*", parse_mode="Markdown")
    await asyncio.sleep(0.5)
    try:
        await context.bot.edit_message_text(
            chat_id=chat_id, message_id=anim.message_id,
            text=f"🧠 *Thinking about topic:* `{topic}`\n⏳ Preparing {count} questions...",
            parse_mode="Markdown"
        )
    except Exception:
        pass
    await asyncio.sleep(0.6)

    try:
        config = config or {}
        level = config.get("level", "Moderate")
        formats = config.get("formats") or ["direct"]
        format_guide = {
            "direct": "Direct conceptual/factual MCQs.",
            "statement": "Statement-based MCQs with numbered statements and options selecting the correct combination.",
            "matching": "Match List-I with List-II; options must represent pair combinations.",
            "assertion": "Assertion (A) and Reason (R), with standard four assertion-reason answer choices.",
            "four_statement": "Exactly four numbered statements; options identify which statements are correct.",
            "unique": "A fresh competitive-exam style such as sequence/order, odd-one-out, identify-the-correct-pair, case/application, or multi-concept MCQ."
        }
        chosen_formats = "\\n".join("- " + format_guide.get(x, x) for x in formats)
        custom = str(config.get("custom_prompt") or "").strip()
        prompt = (
            f"Generate exactly {count} rigorous MCQs for Indian agriculture/horticulture competitive exams on '{topic}'.\n"
            f"Difficulty: {level}. ASRB NET means advanced, research-oriented, technically precise questions.\n"
            f"Use these selected formats and distribute them across the quiz: {', '.join(formats)}.\n{chosen_formats}\n"
            "Rotate formats; do not make every question direct unless only direct is selected.\n"
            "For each question use Q1. ... then A) ... D) ..., Correct Answer: A, Explanation: ... .\n"
            "For every question, provide exactly four options labelled A-D and one unambiguous correct answer.\n"
            "For sequence/order questions, place all numbered action steps in the stem and use exactly four complete sequence permutations as the only answer options.\n"
            "For statement/matching/assertion formats, preserve the complete statements/lists and provide four plausible options.\n"
            "Do not guess facts, repeat questions, or invent citations.\n"
            "Do not add image markup or non-question commentary.\n"
            + (f"Additional admin instructions: {custom}\\n" if custom else "")
        )

        try:
            await context.bot.edit_message_text(
                chat_id=chat_id, message_id=anim.message_id,
                text="⚡ *Creating your question set...*\nPlease wait a few seconds.",
                parse_mode="Markdown"
            )
        except Exception:
            pass

        text = (await asyncio.to_thread(
            sync_call_ai_provider, active_provider, prompt, max_chars=60000
        )).strip()

        try:
            await context.bot.edit_message_text(
                chat_id=chat_id, message_id=anim.message_id,
                text="📝 *Parsing & saving questions...*",
                parse_mode="Markdown"
            )
        except Exception:
            pass
        await asyncio.sleep(0.4)

        qs = parse_many(text)
        if not qs:
            # try a softer parse fallback
            qs = parse_many(text.replace("Correct Answer:", "Answer:"))
        if not qs:
            try:
                await context.bot.edit_message_text(
                    chat_id=chat_id, message_id=anim.message_id,
                    text="❌ AI returned unparseable text.\nTry a simpler topic or fewer questions.",
                    parse_mode="Markdown"
                )
            except Exception:
                await context.bot.send_message(chat_id, "❌ AI returned unparseable text. Try again.")
            return

        # Never retain questions whose correct answer was not actually identified.
        qs = [
            q for q in qs
            if isinstance(q, dict)
            and not q.get("answer_missing")
            and isinstance(q.get("correct"), int)
            and not isinstance(q.get("correct"), bool)
            and len(q.get("options", [])) == 4
            and 0 <= q.get("correct", -1) < 4
        ]
        existing_questions=[]
        for existing_quiz in quizzes.values():
            existing_questions.extend(existing_quiz.get("questions",[]))
        try:
            with connect_database() as db:
                for row in db.execute("SELECT question_json FROM practice_questions WHERE question_type='mcq' ORDER BY created_at DESC").fetchall():
                    try: existing_questions.append(json.loads(row[0] or "{}"))
                    except Exception: pass
                for row in db.execute("SELECT data FROM mock_tests ORDER BY updated_at DESC").fetchall():
                    try: existing_questions.extend(json.loads(row[0] or "{}").get("questions",[]))
                    except Exception: pass
        except Exception:
            logger.exception("Could not load duplicate-check corpus")
        unique_questions=[]; duplicate_count=0
        for candidate in qs:
            duplicate,_,_=is_duplicate(candidate,existing_questions,threshold=0.90)
            if duplicate:
                duplicate_count+=1
                continue
            unique_questions.append(candidate)
            existing_questions.append(candidate)
        qs=unique_questions
        if not qs:
            await context.bot.edit_message_text(
                chat_id=chat_id,message_id=anim.message_id,
                text="❌ No new questions remained after answer validation and duplicate checking.",
                parse_mode="Markdown"
            )
            return

        # Attach relevant images sourced from Wikimedia Commons only when requested.
        image_count = 0
        if config.get("attach_photos"):
            scope = config.get("photo_scope", "all")
            image_semaphore = asyncio.Semaphore(4)

            async def attach_one_image(question):
                async with image_semaphore:
                    found = await _commons_image_for_question(question.get("question", ""))
                    if not found:
                        return False
                    question["photo"] = found["url"]
                    question["photo_source"] = "Wikimedia Commons"
                    question["photo_title"] = found.get("title", "")
                    question["photo_credit"] = found.get("artist", "")
                    question["photo_license"] = found.get("license", "")
                    question["photo_source_url"] = found.get("source_url", "")
                    return True

            selected_questions = [
                question for qi, question in enumerate(qs[:count])
                if scope != "occasional" or qi % 3 == 0
            ]
            image_results = await asyncio.gather(
                *(attach_one_image(question) for question in selected_questions),
                return_exceptions=True
            )
            image_count = sum(result is True for result in image_results)

        quiz_id = f"ai_{uid}_{int(time.time() * 1000)}"
        quizzes[quiz_id] = {
            "quiz_id": quiz_id,
            "subject": topic[:40],
            "topic": topic[:60],
            "title": topic[:40],
            "questions": qs[:count],
            "timer": 30,
            "mark_correct": 4,
            "mark_wrong": -1,
            "shuffle": "none",
            "mode": "live",
            "auto_delete": 0,
            "schedule_time": "Off",
            "end_message": "",
            "quiz_report_enabled": True,
            "question_bank_enabled": False,
            "owner": uid,
            "created": time.time(),
            "leaderboard": [],
        }
        needs_save = True

        try:
            await context.bot.edit_message_text(
                chat_id=chat_id, message_id=anim.message_id,
                text=(
                    f"✅ *Quiz Created Successfully!*\n\n"
                    f"📚 Topic: *{escape_markdown(topic)}*\n"
                    f"❓ Questions: *{len(qs[:count])}*\n"
                    f"🎚 Level: *{escape_markdown(level)}*\n"
                    f"🧩 Formats: *{escape_markdown(', '.join(formats))}*\n"
                    f"🖼️ Internet images attached: *{image_count}*\n\n"
                    f"You can now edit or share it from My Quizzes."
                ),
                parse_mode="Markdown",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("⚙️ Edit This Quiz", callback_data=f"editquiz|{quiz_id}")],
                    [InlineKeyboardButton("📚 My Quizzes", callback_data="myquizzes")],
                    [InlineKeyboardButton("🔙 Main Menu", callback_data="mainmenu")]
                ])
            )
        except Exception:
            await context.bot.send_message(
                chat_id,
                f"✅ *Quiz Created!*\n\n📚 Topic: {topic}\n❓ Questions: {len(qs[:count])}",
                parse_mode="Markdown",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("⚙️ Edit This Quiz", callback_data=f"editquiz|{quiz_id}")],
                    [InlineKeyboardButton("📚 My Quizzes", callback_data="myquizzes")]
                ])
            )
    except Exception as e:
        logger.error(f"Gemini error: {e}")
        try:
            msg = f"❌ *AI generation failed*\n\n`{str(e)[:180]}`\n\n"
            msg += "Admin can update the encrypted Gemini credential in AI Providers & Assistant."
            await context.bot.edit_message_text(
                chat_id=chat_id, message_id=anim.message_id,
                text=msg, parse_mode="Markdown"
            )
        except Exception:
            await context.bot.send_message(chat_id, f"❌ AI generation failed: {e}")

# =========================================================
# DIRECT POLLS + HISTORY + CALLBACKS (core kept + new admin)
# =========================================================

async def send_direct_polls_task(chat_id, quiz_id, context):
    global needs_save
    quiz = quizzes.get(quiz_id)
    if not quiz:
        return
    questions = prepare_quiz_for_run(quiz)
    sid = f"d_{int(time.time() * 1000)}_{random.randint(100, 999)}"
    group_sessions[sid] = {
        "chat_id": chat_id, "quiz_id": quiz_id, "questions": questions,
        "index": 0, "players": {}, "answered": {}, "running": True,
        "timer": 3600, "mark_correct": quiz.get("mark_correct", 1),
        "mark_wrong": quiz.get("mark_wrong", 0), "direct": True, "sent_msgs": []
    }
    session = group_sessions[sid]
    needs_save = True
    try:
        m = await context.bot.send_message(
            chat_id=chat_id,
            text=(
                f"✨🌿 *Horticulture Master Prime* ⭐✨\n\n"
                f"📚 *{escape_markdown(quiz.get('subject', 'Uncategorized'))}* - *{escape_markdown(quiz.get('topic', 'General'))}*\n\n"
                f"📊 Marking: *+{quiz.get('mark_correct', 1):g} / {quiz.get('mark_wrong', 0):g}*\n\n"
                f"👇 Quiz Started – Complete all questions."
            ),
            parse_mode="Markdown"
        )
        session["sent_msgs"].append(m.message_id)
    except Exception:
        return
    sent_count = 0
    failed_questions = []
    for idx, q in enumerate(questions):
        if not session["running"]:
            break
        session["question_start"] = time.time()
        tag_line = f"✨ 🏷 ❰ {escape_markdown(str(q.get('tag') or ''))} ❱ ✨\n" if q.get("tag") else ""
        tagged_question = tag_line + format_telegram_question_text(q)
        poll_question = f"Q{idx + 1}/{len(questions)}: {tagged_question}"
        needs_separate_msg = q.get("photo") or bool(q.get("matching_rows")) or len(poll_question) > 250 or "\n" in tagged_question or len(q['question']) > 200
        if needs_separate_msg:
            if q.get("photo"):
                try:
                    m1 = await context.bot.send_photo(chat_id, q["photo"], caption=f"📝 *Q{idx + 1}/{len(questions)}*\n{tagged_question[:1000]}", parse_mode="Markdown")
                    session["sent_msgs"].append(m1.message_id)
                except Exception as error:
                    logger.warning(f"Could not post prompt image for quiz {quiz_id}, Q{idx + 1}: {error}")
            else:
                try:
                    m1 = await context.bot.send_message(chat_id, f"📝 *Q{idx + 1}/{len(questions)}*\n{tagged_question}", parse_mode="Markdown")
                    session["sent_msgs"].append(m1.message_id)
                except Exception as error:
                    logger.warning(f"Could not post prompt for quiz {quiz_id}, Q{idx + 1}: {error}")
            poll_question = f"Q{idx + 1}/{len(questions)}: Select correct option."
        for attempt_no in range(1, 5):
            try:
                poll = await context.bot.send_poll(
                    chat_id=chat_id, question=poll_question,
                    options=[str(x)[:100] for x in q["options"]],
                    type="quiz", correct_option_id=q["correct"],
                    explanation=q.get("explanation", "Correct Answer!")[:200],
                    is_anonymous=False
                )
                active_polls[poll.poll.id] = {"sid": sid, "index": idx}
                session["sent_msgs"].append(poll.message_id)
                sent_count += 1
                needs_save = True
                break
            except RetryAfter as error:
                retry_wait = max(1, float(getattr(error, "retry_after", 2))) + 1
                logger.warning(f"Direct poll rate limited for quiz {quiz_id}, Q{idx + 1}; retrying in {retry_wait:.1f}s")
                await asyncio.sleep(retry_wait)
            except (NetworkError, TimeoutError, OSError) as error:
                if attempt_no >= 4:
                    logger.error(f"Direct poll send failed for quiz {quiz_id}, Q{idx + 1}: {error}")
                else:
                    await asyncio.sleep(min(2 ** attempt_no, 8))
            except Exception as error:
                logger.error(f"Direct poll send failed for quiz {quiz_id}, Q{idx + 1}: {error}")
                failed_questions.append(idx + 1)
                break
        else:
            failed_questions.append(idx + 1)
        # Telegram flood control is handled above; this steady pacing also
        # prevents long direct-poll batches from overwhelming a group chat.
        await asyncio.sleep(2.5)
    try:
        completion = f"📋 Direct poll upload finished: {sent_count}/{len(questions)} questions posted."
        if failed_questions:
            completion += "\n⚠️ Could not post: " + ", ".join(f"Q{x}" for x in failed_questions)
        result_msg = await context.bot.send_message(chat_id=chat_id, text=completion)
        session["sent_msgs"].append(result_msg.message_id)
    except Exception as error:
        logger.warning(f"Could not send direct poll completion summary for quiz {quiz_id}: {error}")
    await asyncio.sleep(5)
    session["session_id"] = sid
    for player_uid, player in session.get("players", {}).items():
        try:
            uid_int = int(player_uid)
        except (TypeError, ValueError):
            continue
        user = ensure_user(uid_int, player.get("name", "Unknown"))
        quiz_history = user.setdefault("quiz_history", [])
        quiz_history.append(build_quiz_attempt_record(quiz, session, player))
        current_month = datetime.datetime.now(IST_TZ).strftime("%Y-%m")
        if user.get("last_month") != current_month:
            user["monthly_xp"] = 0
            user["monthly_played"] = 0
            user["last_month"] = current_month
        user["played"] = int(user.get("played", 0)) + 1
        user["monthly_played"] = int(user.get("monthly_played", 0)) + 1
        user["correct_answers"] = int(user.get("correct_answers", 0)) + int(player.get("correct", 0))
        user["wrong_answers"] = int(user.get("wrong_answers", 0)) + int(player.get("wrong", 0))
        user["questions_solved"] = int(user.get("questions_solved", 0)) + int(player.get("correct", 0)) + int(player.get("wrong", 0))
        user["fast_answers"] = int(user.get("fast_answers", 0)) + int(player.get("fast_count", 0))
        user["last_quiz_title"] = quiz.get("title", quiz.get("topic", "Quiz"))
        user["last_quiz_score"] = float(player.get("score", 0))
        user["last_quiz_correct"] = int(player.get("correct", 0))
        user["last_quiz_wrong"] = int(player.get("wrong", 0))
    needs_save = True
    auto_del_val = int(quiz.get("auto_delete", 0))
    delay_secs = auto_del_val if str(auto_del_val).isdigit() else 0
    if delay_secs > 0:
        asyncio.create_task(delayed_delete_task(chat_id, session.get("sent_msgs", []), delay_secs, context))
    group_sessions.pop(sid, None)
    needs_save = True

async def show_history(update: Update, context: ContextTypes.DEFAULT_TYPE, page: int = 0, filter_cat: str = None):
    uid = update.effective_user.id
    is_admin = uid == ADMIN_ID
    if filter_cat:
        mine = [(qid, q) for qid, q in quizzes.items() if (str(q.get("owner")) == str(uid) or is_admin) and q.get("subject", "Uncategorized")[:40] == filter_cat]
        title_text = f"📂 Category: {escape_markdown(filter_cat)}"
    else:
        mine = [(qid, q) for qid, q in quizzes.items() if str(q.get("owner")) == str(uid) or is_admin]
        title_text = "📚 MY QUIZZES (ALL)"
    target = update.callback_query.message if update.callback_query else update.effective_message
    if not mine:
        text = f"{title_text}\n\n❌ No quizzes found here."
        markup = InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Main Menu", callback_data="mainmenu")]])
        if update.callback_query:
            await target.edit_text(text, parse_mode="Markdown", reply_markup=markup)
        else:
            msg = await target.reply_text(text, parse_mode="Markdown", reply_markup=markup)
            track_msg(uid, msg.message_id)
        return
    # PostgreSQL does not guarantee SELECT row order; sort by saved creation time so newly uploaded quizzes appear first.
    mine.sort(key=lambda item: float(item[1].get("created", 0) or 0), reverse=True)
    total_pages = max(1, (len(mine) + HISTORY_PAGE_SIZE - 1) // HISTORY_PAGE_SIZE)
    page = max(0, min(page, total_pages - 1))
    chunk = mine[page * HISTORY_PAGE_SIZE:(page + 1) * HISTORY_PAGE_SIZE]
    buttons = [[InlineKeyboardButton(f"📚 {escape_markdown(q.get('subject', 'Uncategorized'))} - {escape_markdown(q.get('topic', 'General'))}"[:40], callback_data=f"quizview|{qid}")] for qid, q in chunk]
    nav = []
    if page > 0:
        nav_data = f"catpage|{page - 1}|{filter_cat}" if filter_cat else f"histpage|{page - 1}"
        nav.append(InlineKeyboardButton("⬅️ Prev", callback_data=nav_data))
    if page < total_pages - 1:
        nav_data = f"catpage|{page + 1}|{filter_cat}" if filter_cat else f"histpage|{page + 1}"
        nav.append(InlineKeyboardButton("➡️ Next", callback_data=nav_data))
    if nav:
        buttons.append(nav)
    if filter_cat:
        buttons.append([InlineKeyboardButton("🔙 Categories", callback_data="categories")])
    buttons.append([InlineKeyboardButton("🔙 Main Menu", callback_data="mainmenu")])
    text = f"{title_text} — Page {page + 1}/{total_pages}\n\n👇 Select a quiz."
    markup = InlineKeyboardMarkup(buttons)
    if update.callback_query:
        try:
            await target.edit_text(text, parse_mode="Markdown", reply_markup=markup)
        except Exception:
            msg = await target.reply_text(text, parse_mode="Markdown", reply_markup=markup)
            track_msg(uid, msg.message_id)
    else:
        msg = await target.reply_text(text, parse_mode="Markdown", reply_markup=markup)
        track_msg(uid, msg.message_id)

async def show_categories(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    is_admin = uid == ADMIN_ID
    target = update.callback_query.message if update.callback_query else update.effective_message
    cats = set()
    for q in quizzes.values():
        if str(q.get("owner")) == str(uid) or is_admin:
            cats.add(q.get("subject", "Uncategorized")[:40])
    cats = sorted(list(cats))
    if not cats:
        text = "📂 *BROWSE BY CATEGORY*\n\n❌ You haven't created any quizzes yet."
        markup = InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Main Menu", callback_data="mainmenu")]])
        await target.edit_text(text, parse_mode="Markdown", reply_markup=markup)
        return
    buttons = [[InlineKeyboardButton(f"📁 {cat}", callback_data=f"catview|{cat}")] for cat in cats]
    buttons.append([InlineKeyboardButton("🔙 Main Menu", callback_data="mainmenu")])
    text = "📂 *BROWSE BY CATEGORY*\n\n👇 Select a Subject/Category:"
    await target.edit_text(text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(buttons))

def _question_report_fetch(report_id):
    with connect_database(DB_PATH, timeout=5) as db:
        if not USE_POSTGRES:
            db.row_factory = sqlite3.Row
        row = db.execute(
            "SELECT report_id,question_id,source_question_id,question_text,reason,source,topic,target_id,reporter_uid,reporter_name,created_at FROM miniapp_question_reports WHERE report_id=?",
            (str(report_id)[:80],)
        ).fetchone()
        return dict(row) if row else None


def _question_report_target(db, report):
    source = str(report.get("source") or "")
    question_id = str(report.get("question_id") or "")
    if source in ("test", "answer-review"):
        test_id = str(report.get("target_id") or "")
        if not test_id:
            raise ValueError("This report has no Test ID. Open the question from the Mini App and report it again to enable chat actions.")
        row = db.execute("SELECT data FROM mock_tests WHERE test_id=?", (test_id,)).fetchone()
        if not row:
            raise ValueError("The original Test Series / Mock Test could not be found.")
        try:
            test = json.loads(row["data"] or "{}")
        except Exception:
            raise ValueError("The saved test data is not valid JSON.")
        questions = test.get("questions") if isinstance(test, dict) else None
        if not isinstance(questions, list):
            raise ValueError("The original test has no editable question list.")
        matches = [i for i, q in enumerate(questions) if isinstance(q, dict) and str(q.get("id") or q.get("question_id") or q.get("source_question_id") or (i + 1)) == question_id]
        if len(matches) != 1:
            raise ValueError("Could not uniquely identify this question inside the original test. No changes were made.")
        return {"kind": "test", "test_id": test_id, "test": test, "index": matches[0], "question": dict(questions[matches[0]])}

    if source == "guest-preview":
        raise ValueError("This is a static Guest Preview sample, not a saved Question Bank item. It must be changed in the Guest Preview source.")
    topic = str(report.get("topic") or "")
    rows = []
    if topic:
        rows = db.execute(
            "SELECT question_id,topic,question_json FROM practice_questions WHERE question_id=? AND topic=?",
            (question_id, topic)
        ).fetchall()
    if not rows:
        rows = db.execute(
            "SELECT question_id,topic,question_json FROM practice_questions WHERE question_id=?",
            (question_id,)
        ).fetchall()
    if len(rows) != 1:
        raise ValueError("Could not uniquely find this question in the Practice Question Bank. No changes were made.")
    row = rows[0]
    try:
        question = json.loads(row["question_json"] or "{}")
    except Exception:
        question = {}
    if not isinstance(question, dict):
        raise ValueError("The saved question has an unsupported data format.")
    return {"kind": "practice", "question_id": str(row["question_id"]), "topic": str(row["topic"]), "question": question}


def _question_report_parse_replacement(raw_text):
    raw = str(raw_text or "").strip()
    if not raw:
        raise ValueError("The replacement is empty.")
    if raw.startswith("{"):
        try:
            payload = json.loads(raw)
        except Exception:
            raise ValueError("The JSON could not be read. Check the braces and commas.")
        if not isinstance(payload, dict):
            raise ValueError("The replacement JSON must be a question object.")
        question = str(payload.get("question") or payload.get("text") or "").strip()
        options = payload.get("options")
        correct = payload.get("correct", payload.get("answer", payload.get("answer_key")))
        explanation = str(payload.get("explanation") or payload.get("explanation_text") or "").strip()
        if not question or not isinstance(options, list) or not 2 <= len(options) <= 10:
            raise ValueError("JSON needs question and an options array containing 2–10 options.")
        options = [str(x).strip() for x in options]
        if isinstance(correct, str) and not correct.strip().isdigit():
            labels = [x.strip().upper() for x in re.split(r"[,/| ]+", correct) if x.strip()]
            if not labels or any(not re.fullmatch(r"[A-J]", x) for x in labels):
                raise ValueError("In JSON, correct must be an option index or option letter such as B or A,C.")
            indexes = [ord(x) - ord("A") for x in labels]
            if any(x >= len(options) for x in indexes):
                raise ValueError("The JSON answer refers to an option that does not exist.")
            correct_value = indexes[0] if len(indexes) == 1 else indexes
        elif isinstance(correct, list):
            try:
                correct_value = [int(x) for x in correct]
            except (TypeError, ValueError):
                raise ValueError("The JSON correct field must contain option indexes.")
            if not correct_value or any(x < 0 or x >= len(options) for x in correct_value):
                raise ValueError("The JSON correct field contains an invalid option index.")
        else:
            try:
                correct_value = int(correct)
            except (TypeError, ValueError):
                raise ValueError("Add a valid correct option index or letter.")
            if not 0 <= correct_value < len(options):
                raise ValueError("The JSON correct option index is outside the options array.")
        return question, options, correct_value, explanation

    lines = raw.splitlines()
    question_parts = []
    options = []
    answer_text = ""
    explanation_parts = []
    section = "question"
    for line in lines:
        stripped = line.strip()
        if not stripped:
            if section == "explanation":
                explanation_parts.append("")
            continue
        answer_match = re.match(r"^(?:answer|correct(?: answer)?)\s*:\s*(.+)$", stripped, re.I)
        explanation_match = re.match(r"^explanation\s*:\s*(.*)$", stripped, re.I)
        option_match = re.match(r"^([A-J])\s*[\).:\-]\s*(.+)$", stripped, re.I)
        question_match = re.match(r"^question\s*:\s*(.*)$", stripped, re.I)
        if question_match:
            section = "question"
            if question_match.group(1):
                question_parts.append(question_match.group(1).strip())
        elif option_match:
            section = "options"
            options.append(option_match.group(2).strip())
        elif answer_match:
            section = "answer"
            answer_text = answer_match.group(1).strip()
        elif explanation_match:
            section = "explanation"
            if explanation_match.group(1):
                explanation_parts.append(explanation_match.group(1).strip())
        elif section == "question":
            question_parts.append(stripped)
        elif section == "explanation":
            explanation_parts.append(stripped)
    question = "\n".join(question_parts).strip()
    if not question or not 2 <= len(options) <= 10:
        raise ValueError("Use the shown format with Question: and at least two option lines such as A. Option text.")
    if not answer_text:
        raise ValueError("Add the correct option using Answer: B (or Correct: B).")
    letters = [x.strip().upper() for x in re.split(r"[,/| ]+", answer_text) if x.strip()]
    if any(not re.fullmatch(r"[A-J]", x) for x in letters):
        raise ValueError("The Answer field must contain option letters such as B or A,C.")
    indexes = [ord(x) - ord("A") for x in letters]
    if len(set(indexes)) != len(indexes) or any(x >= len(options) for x in indexes):
        raise ValueError("The Answer field refers to an option that does not exist.")
    correct = indexes[0] if len(indexes) == 1 else indexes
    return question, options, correct, "\n".join(explanation_parts).strip()


def _question_report_apply(report_id, action, payload=None):
    report = _question_report_fetch(report_id)
    if not report:
        raise ValueError("Question report was not found.")
    action = str(action or "").lower()
    if action not in ("edit", "replace", "remove"):
        raise ValueError("Unknown question action.")
    replacement = _question_report_parse_replacement(payload) if action == "replace" else None
    with connect_database(DB_PATH, timeout=5) as db:
        if not USE_POSTGRES:
            db.row_factory = sqlite3.Row
        current = _question_report_target(db, report)
        if action == "remove":
            if current["kind"] == "practice":
                cursor = db.execute(
                    "DELETE FROM practice_questions WHERE question_id=? AND topic=?",
                    (current["question_id"], current["topic"])
                )
                if int(cursor.rowcount or 0) != 1:
                    raise ValueError("The original question was not deleted because its record changed or could not be found.")
            else:
                questions = current["test"].get("questions") or []
                if len(questions) <= 1:
                    raise ValueError("This is the only question in the test. Replace it instead of removing the last question.")
                del questions[current["index"]]
                current["test"]["questions"] = questions
                db.execute(
                    "UPDATE mock_tests SET data=?,updated_at=? WHERE test_id=?",
                    (json.dumps(current["test"], ensure_ascii=False), str(int(time.time())), current["test_id"])
                )
            return {"action": "remove", "question_id": report["question_id"], "kind": current["kind"]}

        question = dict(current["question"])
        if action == "edit":
            new_text = str(payload or "").strip()
            if not new_text:
                raise ValueError("Question text cannot be empty.")
            key = "question" if "question" in question or "text" not in question else "text"
            question[key] = new_text[:5000]
        else:
            new_text, options, correct, explanation = replacement
            question["question"] = new_text[:5000]
            question["options"] = options
            question["correct"] = correct
            question["explanation"] = explanation[:8000]
            question.pop("answer", None)
            question.pop("answer_key", None)
            question.pop("correct_answer", None)
            question.pop("answer_missing", None)

        if current["kind"] == "practice":
            db.execute(
                "UPDATE practice_questions SET question_json=? WHERE question_id=? AND topic=?",
                (json.dumps(question, ensure_ascii=False), current["question_id"], current["topic"])
            )
        else:
            current["test"]["questions"][current["index"]] = question
            db.execute(
                "UPDATE mock_tests SET data=?,updated_at=? WHERE test_id=?",
                (json.dumps(current["test"], ensure_ascii=False), str(int(time.time())), current["test_id"])
            )
    return {"action": action, "question_id": report["question_id"], "kind": current["kind"]}


async def callback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global needs_save, system_data
    query = update.callback_query
    # Acknowledge immediately so Telegram's short callback deadline is not
    # consumed by database checks, network requests, or concurrent handlers.
    try:
        await query.answer()
    except BadRequest as exc:
        if "Query is too old" in str(exc) or "query id is invalid" in str(exc):
            logger.warning("Ignoring expired callback query: %s", exc)
            return
        raise

    uid = query.from_user.id
    if await is_banned(uid):
        return
    data = query.data or ""
    if data.startswith("qrep|"):
        if uid != ADMIN_ID:
            if query.message:
                await query.message.reply_text("Only the Horticulture Master admin can use these question actions.")
            return
        parts = data.split("|", 2)
        if len(parts) != 3:
            return
        action, report_id = parts[1], parts[2]
        if action == "cancelinput":
            context.user_data.pop("hm_question_report_action", None)
            await query.edit_message_reply_markup(reply_markup=None)
            await query.message.reply_text("Question action cancelled.")
            return
        if action in ("edit", "replace"):
            report = _question_report_fetch(report_id)
            if not report:
                await query.message.reply_text("This question report could not be found.")
                return
            try:
                with connect_database(DB_PATH, timeout=5) as db:
                    if not USE_POSTGRES:
                        db.row_factory = sqlite3.Row
                    current = _question_report_target(db, report)
            except Exception as exc:
                await query.message.reply_text("Cannot edit this report: " + str(exc)[:500])
                return
            context.user_data["hm_question_report_action"] = {
                "report_id": report_id,
                "action": action,
                "chat_id": query.message.chat_id if query.message else None,
                "message_id": query.message.message_id if query.message else None
            }
            await query.edit_message_reply_markup(reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("Cancel question edit", callback_data="qrep|cancelinput|"+report_id)
            ]]))
            if action == "edit":
                await query.message.reply_text(
                    "✏️ Send only the corrected question text below. Existing options, answer and explanation will remain unchanged.\n\n"
                    + str(current["question"].get("question") or current["question"].get("text") or report.get("question_text") or "")[:1800]
                )
            else:
                await query.message.reply_text(
                    "♻️ Send the complete replacement question in this format:\n\n"
                    "Question: Full question text\n"
                    "A. First option\nB. Second option\nC. Third option\nD. Fourth option\n"
                    "Answer: B\nExplanation: Correct answer explanation\n\n"
                    "You may use 2–10 options. Keep the Answer line as option letters (for example B or A,C). "
                    "You can also send a full JSON question object with question, options, correct and explanation fields."
                )
            return
        if action == "remove":
            await query.edit_message_reply_markup(reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("✅ Confirm remove", callback_data="qrep|delete|"+report_id)],
                [InlineKeyboardButton("Cancel", callback_data="qrep|cancelinput|"+report_id)]
            ]))
            await query.message.reply_text("Confirm removing this question from its original question set. This cannot be undone.")
            return
        if action == "delete":
            try:
                result = _question_report_apply(report_id, "remove")
            except Exception as exc:
                await query.message.reply_text("Question was not removed: " + str(exc)[:500])
                return
            await query.edit_message_reply_markup(reply_markup=None)
            await query.message.reply_text("✅ Question removed from " + result["kind"] + " (Question ID: " + result["question_id"] + ").")
            return
        return
    guest_prime_keys = {item[0] for _, items in PRIME_FEATURE_GROUPS.values() for item in items}
    guest_free_keys = {"show_profile", "student_report_card", "my_quiz_export", "question_of_day", "qod_profile", "show_invite", "referral_lb"}
    if data in guest_prime_keys and data not in guest_free_keys and uid != ADMIN_ID and uid not in approved_users and not await is_premium(uid):
        await query.edit_message_text(
            "🔒 *Prime Membership Required*\\n\\n"
            "This tool is included in Horticulture Master Prime. Explore the feature catalogue or view membership plans below.\\n"
            "Your quizzes remain private to their owner and are never listed for guests.",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("⭐ View Prime Plans", callback_data="prime_membership")],
                [InlineKeyboardButton("🔙 Feature Catalogue", callback_data="guest_folder|prime_features")],
            ])
        )
        return
    if data == "prime_membership":
        request_text = "HORTICULTURE MASTER PRIME PAYMENT REQUEST | PLAN=8_MONTH | AMOUNT=299. Please send me the payment QR in this chat."
        admin_chat_url = "https://t.me/Akash_dwivedii?text=HORTICULTURE%20MASTER%20PRIME%20PAYMENT%20REQUEST%20%7C%20PLAN%3D8_MONTH%20%7C%20AMOUNT%3D299.%20Please%20send%20me%20the%20payment%20QR%20in%20this%20chat."
        await query.edit_message_text(
            "⭐ HORTICULTURE MASTER PRIME\n\n"
            "Continue in the Admin Telegram chat. Send the pre-filled request there. "
            "The payment QR and registration link will arrive in that same chat.",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("Continue in Admin Chat", url=admin_chat_url)
            ]])
        )
        return
    if data.startswith("guest_folder|prime_features"):
        total = sum(len(items) for _, items in PRIME_FEATURE_GROUPS.values())
        rows = []
        for key, (title, items) in PRIME_FEATURE_GROUPS.items():
            rows.append([InlineKeyboardButton(f"{title} ({len(items)})", callback_data=f"prime_category|{key}")])
        rows.extend([
            [InlineKeyboardButton("⭐ Prime Membership & Plans", callback_data="prime_membership")],
            [InlineKeyboardButton("🏠 Main Menu", callback_data="mainmenu")],
        ])
        await query.edit_message_text(
            f"⭐ *PRIME FEATURES CATALOGUE*\\n\\n{total} tools across {len(PRIME_FEATURE_GROUPS)} categories.\\nSelect a category to read what each tool does.\\n\\n🔒 Prime membership is required to activate these tools.",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(rows)
        )
        return
    if data.startswith("prime_category|"):
        group = data.split("|", 1)[1]
        info = PRIME_FEATURE_GROUPS.get(group)
        if not info:
            await query.answer("Category not found.", show_alert=True)
            return
        title, items = info
        lines = [f"*{title}*", ""]
        for _, label, desc in items:
            lines.append(f"*{label}* — {desc}")
        lines.extend(["", "🔒 Prime membership is required to activate these tools."])
        await query.edit_message_text(
            "\\n".join(lines),
            parse_mode="Markdown",
            reply_markup=prime_feature_keyboard(group)
        )
        return
    if data.startswith("guest_folder|"):
        folder = data.split("|", 1)[1]
        info = GUEST_FEATURE_GROUPS.get(folder)
        if not info:
            await query.answer("Folder not found.", show_alert=True)
            return
        title, items = info
        count = len(items) + (1 if folder == "extras" and MINI_APP_URL.startswith("https://") else 0)
        await query.edit_message_text(
            f"{title}\n\n{count} features in this folder.\n\nPrime membership is required only for premium-only tools.",
            reply_markup=guest_folder_keyboard(folder)
        )
        return

    if data == "ai_manager" or data.startswith(("ai_provider|", "ai_key|", "ai_key_delete|", "ai_model|", "ai_base|", "ai_activate|")) or data == "ai_public_toggle":
        if uid != ADMIN_ID or query.message.chat.type != "private":
            await query.answer("Admin private chat only.", show_alert=True)
            return
        if data == "ai_manager":
            creation[uid] = {"mode": "done"}
            await query.edit_message_text("🤖 *AI Providers & Horticulture Master Assistant*\n\nAdd a key in this private admin chat. Keys are encrypted in persistent storage and never displayed. Choose a provider:", parse_mode="Markdown", reply_markup=ai_manager_keyboard())
            return
        if data.startswith("ai_provider|"):
            provider = data.split("|", 1)[1]
            if provider not in AI_PROVIDER_PRESETS: return
            cfg = ai_provider_config(provider)
            state, markup = ai_provider_keyboard(provider)
            await query.edit_message_text(f"*{cfg['label']}*\nKey: {state}\nModel: `{escape_markdown(cfg.get('model') or 'not set')}`\nEndpoint: `{escape_markdown(cfg.get('base_url') or 'not set')}`", parse_mode="Markdown", reply_markup=markup)
            return
        if data.startswith("ai_key|"):
            provider = data.split("|", 1)[1]
            if provider not in AI_PROVIDER_PRESETS: return
            creation[uid] = {"mode": "wait_ai_key", "ai_provider": provider}
            await query.edit_message_text(f"Send the {AI_PROVIDER_PRESETS[provider]['label']} API key in this private chat. The bot will encrypt it, delete the key message when possible, and never echo it.", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("Cancel", callback_data="ai_manager")]]))
            return
        if data.startswith("ai_key_delete|"):
            provider = data.split("|", 1)[1]
            if provider not in AI_PROVIDER_PRESETS: return
            ai_assistant_settings()["providers"][provider]["encrypted_key"] = ""
            if ai_assistant_settings().get("active_provider") == provider:
                ai_assistant_settings()["public_enabled"] = False
            needs_save = True
            cfg = ai_provider_config(provider)
            state, markup = ai_provider_keyboard(provider)
            await query.edit_message_text(f"*{cfg['label']}*\nKey: {state}\nModel: `{escape_markdown(cfg.get('model') or 'not set')}`\nEndpoint: `{escape_markdown(cfg.get('base_url') or 'not set')}`", parse_mode="Markdown", reply_markup=markup)
            return
        if data.startswith("ai_model|"):
            provider = data.split("|", 1)[1]
            if provider not in AI_PROVIDER_PRESETS: return
            creation[uid] = {"mode": "wait_ai_model", "ai_provider": provider}
            await query.edit_message_text("Send the exact model ID from the provider dashboard.")
            return
        if data.startswith("ai_base|"):
            provider = data.split("|", 1)[1]
            if provider not in AI_PROVIDER_PRESETS: return
            creation[uid] = {"mode": "wait_ai_base", "ai_provider": provider}
            await query.edit_message_text("Send the HTTPS API base URL. For providers using the default endpoint, send the listed value unchanged.")
            return
        if data.startswith("ai_activate|"):
            provider = data.split("|", 1)[1]
            if provider not in AI_PROVIDER_PRESETS: return
            ai_assistant_settings()["active_provider"] = provider
            needs_save = True
            cfg = ai_provider_config(provider)
            state, markup = ai_provider_keyboard(provider)
            await query.edit_message_text(f"*{cfg['label']}*\nKey: {state}\nModel: `{escape_markdown(cfg.get('model') or 'not set')}`\nEndpoint: `{escape_markdown(cfg.get('base_url') or 'not set')}`", parse_mode="Markdown", reply_markup=markup)
            return
        settings = ai_assistant_settings()
        active = settings.get("active_provider")
        cfg = ai_provider_config(active) if active else None
        if not settings.get("public_enabled") and (not cfg or not cfg.get("encrypted_key") or not cfg.get("model") or not cfg.get("base_url")):
            await query.edit_message_text("Select an active provider and configure its key, model and endpoint before enabling public access.", reply_markup=ai_manager_keyboard())
            return
        settings["public_enabled"] = not settings.get("public_enabled", False)
        buttons = system_data.setdefault("public_menu_buttons", [])
        if settings["public_enabled"] and "assistant" not in buttons:
            buttons.append("assistant")
        if not settings["public_enabled"]:
            system_data["public_menu_buttons"] = [key for key in buttons if key != "assistant"]
        needs_save = True
        await query.edit_message_text("🌐 Public access updated. The assistant responds in private chats only; daily usage is limited to 5 requests per user. Public calls may incur charges from the selected provider.", reply_markup=ai_manager_keyboard())
        return

    if data == "assistant":
        if query.message.chat.type != "private":
            await query.answer("Open the bot in private chat to use the assistant.", show_alert=True)
            return
        if uid != ADMIN_ID:
            await query.answer("The assistant is available to the admin only.", show_alert=True)
            return
        creation[uid] = {"mode": "wait_assistant_prompt"}
        await query.edit_message_text("🌿 *Horticulture Master Assistant*\n\nSend your horticulture question (up to 2,000 characters).", parse_mode="Markdown")
        return

    if data == "mainmenu":
        is_prem = await is_premium(uid) or uid == ADMIN_ID
        await query.edit_message_text(
            "🌱 *Horticulture Master Prime* v37.0\n\n👇 Select an option:",
            parse_mode="Markdown", reply_markup=main_menu(uid, is_prem)
        )
        return

    if data == "public_menu":
        await query.edit_message_text(
            "🌐 *Public / Guest Menu*\n\n"
            "These features are free for everyone.\n"
            "Private tools (Create Quiz, Schedule, Broadcast…) need *Prime*.",
            parse_mode="Markdown",
            reply_markup=public_menu()
        )
        return

    if data == "private_locked":
        await query.answer(
            "🔒 Private features are only for Prime members.\nBuy Prime with Stars or contact Admin.",
            show_alert=True
        )
        return

    if data == "show_profile":
        await profile_cmd(update, context)
        return

    if data == "my_quiz_history" or data.startswith("quiz_history_page|"):
        if query.message.chat.type != "private":
            await query.answer("Open the bot in private chat to view your personal quiz history.", show_alert=True)
            return
        page = int(data.split("|", 1)[1]) if "|" in data else 0
        await show_quiz_history(update, context, page)
        return

    if data == "my_quiz_export":
        if query.message.chat.type != "private":
            await query.answer("Open the bot in private chat to export your personal quiz history.", show_alert=True)
            return
        if not ensure_user_quiz_history(uid):
            await query.answer("No completed quiz attempts are saved yet.", show_alert=True)
            return
        report = await asyncio.to_thread(sync_create_user_quiz_xlsx, uid)
        if report:
            filename = f"HMP_Quiz_History_{uid}.xlsx"
            report.name = filename
            await context.bot.send_document(query.message.chat_id, document=report, filename=filename,
                                            caption="Your quiz attempts, question answers, and overall totals.")
            await query.answer("Excel workbook created.")
        else:
            await query.answer("Could not generate the Excel workbook.", show_alert=True)
        return

    if data == "question_search":
        creation[uid] = {"mode": "wait_question_search"}
        await query.edit_message_text("🔍 Send a word or phrase to search in approved questions and your own quizzes.")
        return

    if data == "qod_profile":
        user = ensure_user(uid, query.from_user.full_name, query.from_user.username)
        total = int(user.get("qod_total_count", 0))
        correct = int(user.get("qod_correct_count", 0))
        accuracy = (correct / total * 100) if total else 0
        answered = user.get("qod_answers", [])
        await query.edit_message_text(
            "📈 *QUESTION OF THE DAY — MY PROFILE*\n\n"
            f"📝 Questions attempted: *{total}*\n"
            f"✅ Correct answers: *{correct}*\n"
            f"❌ Incorrect answers: *{max(0, total - correct)}*\n"
            f"🎯 Accuracy: *{accuracy:.1f}%*\n"
            f"📅 Saved answer records: *{len(answered)}*\n\n"
            "Your QOD progress is private and visible only to you.",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("📅 Answer Question of the Day", callback_data="question_of_day")],
                [InlineKeyboardButton("👤 My Profile", callback_data="show_profile")],
                [InlineKeyboardButton("🔙 Main Menu", callback_data="mainmenu")],
            ])
        )
        return

    if data == "question_of_day":
        if not system_data.get("feat_question_of_day", True):
            await query.answer("Question of the Day is turned off.", show_alert=True)
            return
        day_key = datetime.datetime.now(IST_TZ).date().isoformat()
        pool = [(qid, index, question) for qid, quiz in quizzes.items()
                if quiz.get("approved", True) or uid == ADMIN_ID
                for index, question in enumerate(quiz.get("questions", [])) if len(question.get("options", [])) >= 2]
        if not pool:
            await query.answer("No approved questions are available yet.", show_alert=True)
            return
        qid, index, question = random.Random(day_key).choice(pool)
        quiz = quizzes[qid]
        prompt = f"📅 *Question of the Day*\n{escape_markdown(quiz.get('subject',''))} · {escape_markdown(quiz.get('topic',''))}\n\n{escape_markdown(question.get('question',''))}"
        buttons = [[InlineKeyboardButton(f"{chr(65+i)}) {str(option)[:50]}", callback_data=f"qod_answer|{qid}|{index}|{i}")]
                   for i, option in enumerate(question.get("options", []))]
        await query.edit_message_text(prompt, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(buttons))
        return

    if data.startswith("qod_answer|"):
        parts = data.split("|")
        if len(parts) != 4: return
        _, qid, index_text, answer_text = parts
        quiz = quizzes.get(qid)
        try: question = quiz["questions"][int(index_text)]
        except (TypeError, KeyError, IndexError, ValueError): return
        selected = int(answer_text)
        if selected < 0 or selected >= len(question.get("options", [])): return
        user = ensure_user(uid, query.from_user.full_name, query.from_user.username)
        today = datetime.datetime.now(IST_TZ).date().isoformat()
        previous = user.setdefault("qod_answers", [])
        token = f"{today}:{qid}:{index_text}"
        if token in previous:
            await query.answer("You already answered today's question.", show_alert=True)
            return
        previous.append(token); user["qod_answers"] = previous[-30:]
        correct = int(question.get("correct", 0))
        is_correct = selected == correct
        user["qod_total_count"] = int(user.get("qod_total_count", 0)) + 1
        if is_correct:
            user["qod_correct_count"] = int(user.get("qod_correct_count", 0)) + 1
        if is_correct and system_data.get("feat_gamification", True):
            user["xp"] = int(user.get("xp", 0)) + 5
            user["coins"] = int(user.get("coins", 0)) + 1
        needs_save = True
        answer_caption = "✅ Correct" if is_correct else f"❌ Correct answer: {chr(65+correct)}"
        explanation = str(question.get("explanation", ""))[:180]
        feedback = f"{answer_caption}\n\n{explanation}"
        if query.message.chat.type == "private":
            await query.edit_message_text(feedback)
        else:
            await query.answer(feedback[:190], show_alert=True)
        return

    if data == "student_report_card":
        if query.message.chat.type != "private":
            await query.answer("Open the bot in private chat to download your report card.", show_alert=True)
            return
        output = await asyncio.to_thread(sync_create_student_report_card, uid)
        if output:
            output.name = f"HMP_Student_Report_Card_{uid}.docx"
            await context.bot.send_document(query.message.chat_id, document=output, filename=output.name, caption="Your personal Horticulture Master report card.")
        else:
            await query.answer("Could not generate the report card. Please try again later.", show_alert=True)
        return

    if data == "daily_challenge":
        if not system_data.get("feat_daily_challenge", True):
            await query.answer("Daily challenge disabled.", show_alert=True)
            return
        qid = system_data.get("daily_challenge_quiz_id")
        # fallback: pick latest quiz
        if not qid or qid not in quizzes:
            if quizzes:
                qid = sorted(quizzes.keys(), key=lambda k: quizzes[k].get("created", 0), reverse=True)[0]
        if not qid or qid not in quizzes:
            await query.edit_message_text(
                "📅 *Daily Challenge*\n\nNo quiz available yet. Admin can set one from My Quizzes → set as Daily.",
                parse_mode="Markdown",
                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Menu", callback_data="mainmenu")]])
            )
            return
        quiz = quizzes[qid]
        await query.edit_message_text(
            f"📅 *Daily Challenge*\n\n"
            f"📚 {escape_markdown(quiz.get('subject',''))} – {escape_markdown(quiz.get('topic',''))}\n"
            f"❓ {len(quiz.get('questions',[]))} questions\n\n"
            f"Share this quiz to a registered group to play live, or use Practice Mode.",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("📢 Share / Run in Group", callback_data=f"share|{qid}")],
                [InlineKeyboardButton("🎯 Practice this quiz", callback_data=f"practice_qid|{qid}")],
                [InlineKeyboardButton("🔙 Menu", callback_data="mainmenu")]
            ])
        )
        return

    if data == "practice_mode" or data.startswith("practice_qid|"):
        if not system_data.get("feat_practice_mode", True):
            await query.answer("Practice mode disabled.", show_alert=True)
            return
        qid = None
        if data.startswith("practice_qid|"):
            qid = data.split("|", 1)[1]
        else:
            # Quiz collections are private. Guests never receive a list of anyone's quizzes.
            is_member = await is_premium(uid) or uid == ADMIN_ID or uid in approved_users
            if not is_member:
                await query.edit_message_text(
                    "🔒 Practice Mode is a Prime feature. Quiz collections are private and are never shown to guests.",
                    reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⭐ View Prime Features", callback_data="guest_folder|prime_features")]])
                )
                return
            mine = [(qid, q) for qid, q in quizzes.items()
                    if str(q.get("owner")) == str(uid) or uid == ADMIN_ID]
            if not mine:
                await query.edit_message_text("🎯 No approved practice quizzes are available yet. Please check again later.", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙", callback_data="mainmenu")]]))
                return
            mine = sorted(mine, key=lambda x: x[1].get("created", 0), reverse=True)[:10]
            btns = [[InlineKeyboardButton(f"{q.get('subject','Q')[:20]} - {q.get('topic','')[:15]}", callback_data=f"practice_qid|{qid}")] for qid, q in mine]
            btns.append([InlineKeyboardButton("🔙 Menu", callback_data="mainmenu")])
            await query.edit_message_text("🎯 *Practice Mode* – pick a quiz (no timer, self-study):", parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(btns))
            return
        quiz = quizzes.get(qid)
        if not quiz:
            await query.answer("Quiz not found", show_alert=True)
            return
        if not (await is_premium(uid) or uid == ADMIN_ID or uid in approved_users):
            await query.answer("Prime membership is required. Private quizzes are not available to guests.", show_alert=True)
            return
        if uid != ADMIN_ID and str(quiz.get("owner")) != str(uid):
            await query.answer("This is a private quiz owned by another account.", show_alert=True)
            return
        # send first 5 questions as text practice
        lines = [f"🎯 *Practice:* {escape_markdown(quiz.get('title',''))}\n"]
        for i, q in enumerate(quiz.get("questions", [])[:5], 1):
            lines.append(f"*Q{i}.* {escape_markdown(q.get('question',''))[:200]}")
            for j, opt in enumerate(q.get("options", [])):
                mark = "✅" if j == q.get("correct") else f"{chr(65+j)})"
                lines.append(f"  {mark} {escape_markdown(str(opt)[:80])}")
            exp = q.get("explanation") or ""
            if exp and exp != "No explanation provided.":
                lines.append(f"  _Exp: {escape_markdown(exp[:120])}_")
            lines.append("")
        more = len(quiz.get("questions", [])) - 5
        if more > 0:
            lines.append(f"_…+{more} more in full quiz_")
        text = "\n".join(lines)[:3900]
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("📢 Run Live in Group", callback_data=f"share|{qid}")],
            [InlineKeyboardButton("🔙 Menu", callback_data="mainmenu")]
        ]))
        return

    if data == "revision_pack":
        u = ensure_user(uid)
        bank = u.get("wrong_bank") or []
        if not bank:
            await query.edit_message_text(
                "♻️ *Fix My Mistakes*\n\nNo saved wrong answers yet.\nPlay live quizzes — wrong questions will collect here.",
                parse_mode="Markdown",
                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Menu", callback_data="mainmenu")]])
            )
            return
        lines = ["♻️ *Your wrong-answer pack*\n"]
        for i, item in enumerate(bank[-10:], 1):
            lines.append(f"{i}. {escape_markdown(str(item.get('q',''))[:120])}")
        await query.edit_message_text("\n".join(lines)[:3900], parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Menu", callback_data="mainmenu")]]))
        return

    if data == "weak_topics":
        u = ensure_user(uid)
        stats = u.get("topic_stats") or {}
        if not stats:
            await query.edit_message_text("📉 Play more quizzes to see weak topics.", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙", callback_data="mainmenu")]]))
            return
        rows = []
        for top, d in stats.items():
            cor = d.get("correct", 0)
            tot = cor + d.get("wrong", 0)
            if tot >= 3:
                acc = cor / tot * 100
                rows.append((top, acc, tot))
        rows.sort(key=lambda x: x[1])
        text = "📉 *Weak → Strong topics*\n\n"
        for top, acc, tot in rows[:10]:
            text += f"• {escape_markdown(top)}: *{acc:.0f}%* ({tot} Qs)\n"
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙", callback_data="mainmenu")]]))
        return

    if data == "referral_lb":
        lb = sorted(users_data.values(), key=lambda x: x.get("referrals_count", 0), reverse=True)
        text = f"🎁 *Referral Leaderboard*\nReward: *{REFERRAL_REWARD_COINS} coins* / friend\n\n"
        for i, p in enumerate(lb[:10], 1):
            if p.get("referrals_count", 0) <= 0:
                continue
            text += f"{i}. {clean_markdown_name(p.get('name'))} — `{p.get('referrals_count',0)}` invites\n"
        text += f"\nYour invites: *{ensure_user(uid).get('referrals_count',0)}* · Coins: *{ensure_user(uid).get('coins',0)}*"
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("🔗 My Invite Link", callback_data="show_invite")],
            [InlineKeyboardButton("🔙 Menu", callback_data="mainmenu")]
        ]))
        return

    if data == "my_bookmarks":
        u = ensure_user(uid)
        bm = u.get("bookmarks") or []
        if not bm:
            await query.edit_message_text("🔖 No bookmarks yet.", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙", callback_data="mainmenu")]]))
            return
        text = "🔖 *Bookmarks*\n\n" + "\n".join(f"• {escape_markdown(str(x)[:100])}" for x in bm[-15:])
        await query.edit_message_text(text[:3900], parse_mode="Markdown", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙", callback_data="mainmenu")]]))
        return

    if data == "set_college":
        creation[uid] = {"mode": "wait_college", "start_time": time.time()}
        await query.edit_message_text("🏫 Send your *College / Batch* name (e.g. RVSKVV Indore):", parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Cancel", callback_data="mainmenu")]]))
        return

    if data == "stars_packages":
        await query.edit_message_text(
            f"⭐ *Telegram Stars Packages*\n\n"
            f"• *50★* → 7 days Prime\n"
            f"• *100★* → 30 days Prime (standard)\n"
            f"• *250★* → 90 days Prime\n\n"
            f"Tap below to pay *100★* (1 month). For other packs contact @{escape_markdown(ADMIN_USERNAME)}.",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("⭐ Pay 100 Stars (1 Month)", callback_data="buy_prime_stars")],
                [InlineKeyboardButton("👤 Contact Admin", url=f"https://t.me/{ADMIN_USERNAME}")],
                [InlineKeyboardButton("🔙 Menu", callback_data="mainmenu")]
            ])
        )
        return

    if data == "admin_pending_quizzes":
        if uid != ADMIN_ID:
            return
        pending = [(qid, q) for qid, q in quizzes.items() if not q.get("approved", True)]
        if not pending:
            await query.edit_message_text("✅ No pending quizzes.", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Admin", callback_data="admin_control")]]))
            return
        btns = []
        for qid, q in pending[:20]:
            btns.append([InlineKeyboardButton(f"✅ {q.get('title','quiz')[:30]}", callback_data=f"approve_quiz|{qid}")])
            btns.append([InlineKeyboardButton(f"❌ Reject {qid[-6:]}", callback_data=f"reject_quiz|{qid}")])
        btns.append([InlineKeyboardButton("🔙 Admin", callback_data="admin_control")])
        await query.edit_message_text(f"📥 *Pending quizzes:* {len(pending)}", parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(btns))
        return

    if data == "admin_group_health":
        if uid != ADMIN_ID:
            return
        text = "📊 *Group Health*\n\n"
        if not saved_groups:
            text += "No groups registered."
        else:
            for gid, info in list(saved_groups.items())[:25]:
                text += f"• {escape_markdown(info.get('title', gid))}\n  🆔 `{gid}`\n"
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Admin", callback_data="admin_control")]]))
        return

    if data == "admin_gemini_keys":
        if uid != ADMIN_ID: return
        await query.edit_message_text("🤖 *AI Providers & Horticulture Master Assistant*\n\nConfigure providers and submit API keys in this private admin chat. Keys are encrypted and never displayed.", parse_mode="Markdown", reply_markup=ai_manager_keyboard())
        return

    if data == "admin_rotate_gemini":
        if uid != ADMIN_ID:
            return
        cfg = ai_provider_config("gemini")
        state, markup = ai_provider_keyboard("gemini")
        await query.edit_message_text(f"*{cfg['label']}*\nKey: {state}\nModel: `{escape_markdown(cfg.get('model') or 'not set')}`\nEndpoint: `{escape_markdown(cfg.get('base_url') or 'not set')}`", parse_mode="Markdown", reply_markup=markup)
        return

    if data == "admin_pip_guide":
        if uid != ADMIN_ID:
            return
        await query.edit_message_text(
            "📦 *Server install commands*\n\n"
            "```\n"
            "pip install --upgrade 'google-genai>=3.8.0'\n"
            "pip install python-telegram-bot==21.6\n"
            "pip install python-docx PyPDF2 pytesseract pillow\n"
            "```\n"
            "On PythonAnywhere: open *Bash* console, run the lines, then restart the bot.\n"
            "Gemini key: paste in private chat via Admin → Gemini API Keys. It is encrypted and deleted when possible.",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙", callback_data="admin_gemini_keys")]])
        )
        return


    if data == "buy_prime_stars":
        if not system_data.get("feat_stars_prime", True):
            await query.answer("Stars payment is currently disabled by Admin.", show_alert=True)
            return
        # Telegram Stars invoice (XTR)
        try:
            from telegram import LabeledPrice
            prices = [LabeledPrice("Prime Membership – 1 Month", STARS_PRIME_COST)]
            await context.bot.send_invoice(
                chat_id=query.message.chat_id,
                title="Horticulture Master Prime – 1 Month",
                description="Unlock full features for 1 month (Create Quiz, Live tools, Revision, Reports).",
                payload=f"prime_{uid}",
                provider_token="",  # empty for Stars
                currency="XTR",
                prices=prices,
                start_parameter="prime"
            )
            await query.answer()
        except Exception as e:
            logger.error(f"Stars invoice error: {e}")
            await query.edit_message_text(
                f"⭐ *Buy Prime with Telegram Stars*\n\n"
                f"Cost: *{STARS_PRIME_COST} Stars* for 1 month.\n\n"
                f"If invoice fails, contact Admin @{escape_markdown(ADMIN_USERNAME)} and pay via QR / other method.\n"
                f"Error: `{str(e)[:120]}`",
                parse_mode="Markdown",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("👤 Contact Admin", url=f"https://t.me/{ADMIN_USERNAME}")],
                    [InlineKeyboardButton("🔙 Back", callback_data="mainmenu")]
                ])
            )
        return

    if data.startswith("approve_quiz|"):
        if uid != ADMIN_ID:
            return
        qid = data.split("|", 1)[1]
        if qid in quizzes:
            quizzes[qid]["approved"] = True
            needs_save = True
            owner = quizzes[qid].get("owner")
            await query.edit_message_text(f"✅ Quiz `{qid}` approved.")
            try:
                await context.bot.send_message(owner, f"✅ Your quiz *{escape_markdown(quizzes[qid].get('title',''))}* has been approved by Admin. You can now share it in groups!", parse_mode="Markdown")
            except Exception:
                pass
        return

    if data.startswith("reject_quiz|"):
        if uid != ADMIN_ID:
            return
        qid = data.split("|", 1)[1]
        if qid in quizzes:
            title = quizzes[qid].get("title", "")
            owner = quizzes[qid].get("owner")
            quizzes.pop(qid, None)
            needs_save = True
            await query.edit_message_text(f"❌ Quiz rejected & removed.")
            try:
                await context.bot.send_message(owner, f"❌ Your quiz *{escape_markdown(title)}* was not approved by Admin.", parse_mode="Markdown")
            except Exception:
                pass
        return

    if data.startswith("extend_time|"):
        # User spends coins to extend current question timer
        if not system_data.get("feat_extend_time", True):
            await query.answer("Extend Time is disabled by Admin.", show_alert=True)
            return
        parts = data.split("|")
        if len(parts) < 2:
            return
        sid = parts[1]
        session = group_sessions.get(sid)
        if not session or not session.get("running"):
            await query.answer("Quiz not running.", show_alert=True)
            return
        u = ensure_user(uid)
        if u.get("coins", 0) < EXTEND_TIME_COST:
            await query.answer(f"Need {EXTEND_TIME_COST} coins. You have {u.get('coins',0)}.", show_alert=True)
            return
        u["coins"] -= EXTEND_TIME_COST
        needs_save = True
        # Cancel old timer and start new with extra time
        task = session.get("timer_task")
        if task:
            task.cancel()
        session["timer_task"] = asyncio.create_task(group_timer(sid, context, EXTEND_TIME_SECONDS))
        await query.answer(f"✅ +{EXTEND_TIME_SECONDS}s added! (-{EXTEND_TIME_COST} coins)", show_alert=True)
        try:
            await context.bot.send_message(
                session["chat_id"],
                f"⏱️ *{clean_markdown_name(query.from_user.full_name)}* extended time by *{EXTEND_TIME_SECONDS}s* (spent {EXTEND_TIME_COST} coins)!",
                parse_mode="Markdown"
            )
        except Exception:
            pass
        return

    if data == "cancel":
        await query.edit_message_text("❌ Cancelled.", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Main Menu", callback_data="mainmenu")]]))
        return

    if data == "clearchat_main":
        await clear_chat_action(uid, query.message.chat_id, context)
        msg = await context.bot.send_message(
            query.message.chat_id,
            "🌱 *Horticulture Master Prime* v37.0\n\n👇 Select an option:",
            parse_mode="Markdown", reply_markup=main_menu(uid)
        )
        track_msg(uid, msg.message_id)
        return

    if data == "verify_channel":
        if await is_channel_member(context, uid) and await is_required_group_member(context, uid):
            await query.edit_message_text("✅ Channel and group membership verified! Sending menu...")
            # re-trigger start logic without deep link
            context.args = []
            await start(update, context)
        else:
            await query.answer("Pehle channel subscribe karein aur group join karein, phir verify karein.", show_alert=True)
        return

    if data.startswith("service_mode|"):
        if uid != ADMIN_ID: return
        mode = data.split("|", 1)[1]
        if mode not in ("private_bot", "private_premium", "public"): return
        system_data["service_mode"] = mode
        needs_save = True
        labels = {"private_bot": "Private Bot", "private_premium": "Private + Premium", "public": "Public"}
        await query.answer(f"Mode: {labels[mode]}", show_alert=True)
        return

    if data == "show_invite":
        await invite_cmd(update, context)
        return

    # ==================== ADMIN CONTROL ====================
    if data == "anim_manager":
        if uid != ADMIN_ID:
            return
        await query.edit_message_text("🎬 *Animations & Effects Library*", parse_mode="Markdown", reply_markup=animation_manager_keyboard())
        return

    if data == "anim_master":
        if uid != ADMIN_ID: return
        settings = animation_settings()
        settings["enabled"] = not settings.get("enabled", True)
        needs_save = True
        await query.edit_message_text("🎬 *Animations & Effects Library*", parse_mode="Markdown", reply_markup=animation_manager_keyboard())
        return

    if data.startswith("anim_select|"):
        if uid != ADMIN_ID: return
        key = data.split("|", 1)[1]
        item = animation_settings()["library"].get(key)
        if not item: return
        await query.edit_message_text(
            f"🎬 *{escape_markdown(item.get('name', key))}*\nType: {item.get('type')} · Emoji: {item.get('emoji')}\n"
            f"State: {'ON' if item.get('enabled') else 'OFF'} · Speed: {item.get('speed')} · Duration: {item.get('duration')}s · Quantity: {item.get('quantity')}\n"
            f"Direction: {item.get('direction')} · Frequency: {item.get('frequency')}",
            parse_mode="Markdown", reply_markup=animation_editor_keyboard(key))
        return

    if data.startswith("anim_preview|"):
        if uid != ADMIN_ID: return
        key = data.split("|", 1)[1]
        item = animation_settings()["library"].get(key)
        path = render_animation_gif(key, item) if item else None
        if path:
            with open(path, "rb") as preview_file:
                await context.bot.send_animation(query.message.chat_id, animation=preview_file, caption=item.get("caption") or item.get("name"))
            await query.answer("Preview sent below.")
        else:
            await query.answer("GIF preview needs Pillow (install requirements.txt).", show_alert=True)
        return

    if data.startswith("anim_toggle|"):
        if uid != ADMIN_ID: return
        key = data.split("|", 1)[1]
        item = animation_settings()["library"].get(key)
        if item:
            item["enabled"] = not item.get("enabled", True)
            needs_save = True
        await query.edit_message_text("🎬 *Animation setting*", parse_mode="Markdown", reply_markup=animation_editor_keyboard(key))
        return

    if data.startswith("anim_edit|"):
        if uid != ADMIN_ID: return
        key = data.split("|", 1)[1]
        fields = [("type", "Animation type"),
                  ("emoji", "Emoji"), ("speed", "Speed 0.35–3"), ("duration", "Duration in seconds (1–5)"),
                  ("quantity", "Quantity (5–45)"), ("direction", "Direction: up/down/left/right"),
                  ("frequency", "Frequency 0–1"), ("caption", "Caption (send '-' to clear)"),
                  ("background", "Background: transparent/dark/light")]
        buttons = [[InlineKeyboardButton(label, callback_data=f"anim_field|{key}|{field}")] for field, label in fields]
        buttons.append([InlineKeyboardButton("🔙 Back", callback_data=f"anim_select|{key}")])
        await query.edit_message_text("Choose a setting. Send its new value in the next message:", reply_markup=InlineKeyboardMarkup(buttons))
        return

    if data.startswith("anim_field|"):
        if uid != ADMIN_ID: return
        _, key, field = data.split("|", 2)
        creation[uid] = {"mode": "wait_animation_value", "animation_key": key, "animation_field": field}
        choices = ", ".join(preset[0] for preset in ANIMATION_PRESETS) if field == "type" else ""
        prompt = f"Send the new value for {field}: {choices}" if choices else f"Send the new value for {field}:"
        await query.edit_message_text(prompt, reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("Cancel", callback_data=f"anim_select|{key}")]]))
        return

    if data == "anim_add":
        if uid != ADMIN_ID: return
        creation[uid] = {"mode": "wait_animation_name"}
        await query.edit_message_text("Send a short name for the new animation:")
        return

    if data.startswith("anim_delete|"):
        if uid != ADMIN_ID: return
        key = data.split("|", 1)[1]
        settings = animation_settings()
        settings["library"].pop(key, None)
        for event, assigned in list(settings["assignments"].items()):
            if assigned == key: settings["assignments"][event] = ""
        try: os.remove(os.path.join(ANIMATION_ASSET_DIR, f"{key}.gif"))
        except OSError: pass
        needs_save = True
        await query.edit_message_text("Animation removed.", reply_markup=animation_manager_keyboard())
        return

    if data == "anim_assign":
        if uid != ADMIN_ID: return
        settings = animation_settings()
        buttons = []
        for event, label in ANIMATION_EVENTS.items():
            assigned = settings["assignments"].get(event)
            buttons.append([InlineKeyboardButton(f"{label}: {settings['library'].get(assigned, {}).get('name', 'Off')}", callback_data=f"anim_event|{event}")])
        buttons.append([InlineKeyboardButton("🔙 Library", callback_data="anim_manager")])
        await query.edit_message_text("Choose an event to assign its animation:", reply_markup=InlineKeyboardMarkup(buttons))
        return

    if data.startswith("anim_event|"):
        if uid != ADMIN_ID: return
        event = data.split("|", 1)[1]
        buttons = [[InlineKeyboardButton("Off", callback_data=f"anim_set|{event}|-")]]
        buttons.extend([[InlineKeyboardButton(item.get("name", key), callback_data=f"anim_set|{event}|{key}")]
                        for key, item in animation_settings()["library"].items()])
        buttons.append([InlineKeyboardButton("🔙 Events", callback_data="anim_assign")])
        await query.edit_message_text(f"Select the animation for {ANIMATION_EVENTS.get(event, event)}:", reply_markup=InlineKeyboardMarkup(buttons))
        return

    if data.startswith("anim_set|"):
        if uid != ADMIN_ID: return
        _, event, key = data.split("|", 2)
        animation_settings()["assignments"][event] = "" if key == "-" else key
        needs_save = True
        query.data = "anim_assign"
        await callback_handler(update, context)
        return

    if data == "public_menu_manage":
        if uid != ADMIN_ID:
            return
        selected = set(system_data.get("public_menu_buttons", []))
        buttons = [[InlineKeyboardButton(
            f"{'✅' if key in selected else '▫️'} {label}",
            callback_data=f"public_menu_toggle|{key}")]
            for key, label in PUBLIC_MENU_CHOICES]
        buttons.extend([
            [InlineKeyboardButton("✅ Show all safe buttons", callback_data="public_menu_all")],
            [InlineKeyboardButton("🔒 Default public buttons", callback_data="public_menu_default")],
            [InlineKeyboardButton("🔙 Admin Control", callback_data="admin_control")],
        ])
        await query.edit_message_text(
            "🎨 *Public Menu Buttons*\nToggle what regular users can see. Admin and AI controls are not part of this list and remain private.",
            parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(buttons))
        return

    if data.startswith("public_menu_toggle|"):
        if uid != ADMIN_ID:
            return
        key = data.split("|", 1)[1]
        valid_keys = {choice[0] for choice in PUBLIC_MENU_CHOICES}
        if key not in valid_keys:
            return
        selected = set(system_data.get("public_menu_buttons", []))
        if key in selected:
            selected.remove(key)
        else:
            selected.add(key)
        system_data["public_menu_buttons"] = sorted(selected)
        needs_save = True
        query.data = "public_menu_manage"
        await callback_handler(update, context)
        return

    if data == "public_menu_all":
        if uid != ADMIN_ID:
            return
        system_data["public_menu_buttons"] = [key for key, _ in PUBLIC_MENU_CHOICES]
        needs_save = True
        query.data = "public_menu_manage"
        await callback_handler(update, context)
        return

    if data == "public_menu_default":
        if uid != ADMIN_ID:
            return
        system_data["public_menu_buttons"] = [
            "daily_challenge", "question_of_day", "question_search", "practice_mode",
            "show_rank", "show_profile", "student_report_card", "show_invite",
            "buy_prime_stars", "stars_packages", "public_menu", "channel_link", "group_link",
            "admin_contact", "private_locked", "mainmenu"]
        needs_save = True
        query.data = "public_menu_manage"
        await callback_handler(update, context)
        return

    if data == "admin_menu_manage":
        if uid != ADMIN_ID or query.message.chat.type != "private":
            await query.answer("Admin private chat only.", show_alert=True)
            return
        selected = set(admin_menu_selection())
        choices = [InlineKeyboardButton(f"{'✅' if key in selected else '▫️'} {label}", callback_data=f"admin_menu_toggle|{key}")
                   for key, label in ADMIN_MENU_CHOICES]
        rows = [choices[i:i + 2] for i in range(0, len(choices), 2)]
        rows.extend([
            [InlineKeyboardButton("✅ Put all in Main Menu", callback_data="admin_menu_default")],
            [InlineKeyboardButton("🔙 Main Menu", callback_data="mainmenu")],
        ])
        await query.edit_message_text(
            "🎨 *Admin Menu Layout*\n\nToggle buttons to choose what stays on the main menu. Unselected buttons appear under *Other*.",
            parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(rows)
        )
        return

    if data.startswith("admin_menu_toggle|"):
        if uid != ADMIN_ID or query.message.chat.type != "private": return
        key = data.split("|", 1)[1]
        valid = {item[0] for item in ADMIN_MENU_CHOICES}
        if key not in valid: return
        selected = set(admin_menu_selection())
        if key in selected:
            selected.remove(key)
        else:
            selected.add(key)
        system_data["admin_main_menu_buttons"] = [item for item, _ in ADMIN_MENU_CHOICES if item in selected]
        needs_save = True
        query.data = "admin_menu_manage"
        await callback_handler(update, context)
        return

    if data == "admin_menu_default":
        if uid != ADMIN_ID or query.message.chat.type != "private": return
        system_data["admin_main_menu_buttons"] = [key for key, _ in ADMIN_MENU_CHOICES]
        needs_save = True
        query.data = "admin_menu_manage"
        await callback_handler(update, context)
        return

    if data == "admin_other_menu":
        if uid != ADMIN_ID: return
        selected = set(admin_menu_selection())
        other = [InlineKeyboardButton(label, callback_data=key) for key, label in ADMIN_MENU_CHOICES if key not in selected]
        rows = [other[i:i + 2] for i in range(0, len(other), 2)]
        rows.extend([
            [InlineKeyboardButton("🎨 Customize Admin Menu", callback_data="admin_menu_manage")],
            [InlineKeyboardButton("🔙 Main Menu", callback_data="mainmenu")],
        ])
        text = "📂 *Other admin buttons*\nTap a button to open it." if other else "Everything is already on the main menu."
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(rows))
        return

    if data.startswith("eq_tags|") or data.startswith("eq_tags_page|"):
        parts = data.split("|")
        quiz_id = parts[1]
        quiz = quizzes.get(quiz_id)
        if not quiz or (uid != ADMIN_ID and str(quiz.get("owner")) != str(uid)):
            await query.answer("You cannot edit this quiz.", show_alert=True)
            return
        page = int(parts[2]) if len(parts) > 2 else 0
        markup, page, page_count = question_tags_keyboard(quiz_id, quiz, page)
        await query.edit_message_text(
            f"🏷 Question Tags · Page {page + 1}/{page_count}\nSelect a question to set or clear its tag.",
            reply_markup=markup
        )
        return

    if data.startswith("eq_tag_edit|"):
        _, quiz_id, index_text = data.split("|", 2)
        quiz = quizzes.get(quiz_id)
        index = int(index_text)
        if not quiz or (uid != ADMIN_ID and str(quiz.get("owner")) != str(uid)) or not (0 <= index < len(quiz.get("questions", []))):
            await query.answer("You cannot edit this question.", show_alert=True)
            return
        current = quiz["questions"][index].get("tag", "")
        creation[uid] = {"mode": "wait_q_tag", "qid": quiz_id, "edit_idx": index}
        question_text = str(quiz["questions"][index].get("question", ""))[:500]
        await query.edit_message_text(
            f"🏷 Question {index + 1}\n\n{question_text}\n\nCurrent tag: {current or 'None'}\nSend the new tag, or send - to clear it.",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("Cancel", callback_data=f"eq_tags|{quiz_id}")]])
        )
        return

    if data == "split_manager":
        if uid != ADMIN_ID: return
        buttons = [[InlineKeyboardButton(f"{quiz.get('title', quiz.get('topic', 'Quiz'))[:42]} · {len(quiz.get('questions', []))} Qs", callback_data=f"split_choose|{qid}")]
                   for qid, quiz in list(quizzes.items())[:35] if quiz.get("questions") and not quiz.get("split_parent")]
        if not buttons: buttons.append([InlineKeyboardButton("No quizzes available", callback_data="admin_control")])
        for split_id, cfg in list(system_data.get("quiz_splits", {}).items())[-10:]:
            source = quizzes.get(cfg.get("source_quiz_id"), {})
            buttons.append([InlineKeyboardButton(f"📦 {source.get('topic', 'Split')} · {len(cfg.get('part_ids', []))} parts", callback_data=f"split_view|{split_id}")])
        buttons.append([InlineKeyboardButton("🔙 Admin Control", callback_data="admin_control")])
        await query.edit_message_text("✂️ *Quiz Split Manager*\nSelect an original quiz to preview an equal or custom split. The source quiz is retained unchanged.", parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(buttons))
        return

    if data.startswith("split_choose|"):
        if uid != ADMIN_ID: return
        qid = data.split("|", 1)[1]
        quiz = quizzes.get(qid)
        if not quiz: return
        buttons = [[InlineKeyboardButton("Automatic parts by question count", callback_data=f"split_mode|{qid}|size")],
                    [InlineKeyboardButton("Equal number of parts", callback_data=f"split_mode|{qid}|parts")],
                    [InlineKeyboardButton("Custom unequal sizes", callback_data=f"split_mode|{qid}|sizes")],
                    [InlineKeyboardButton("Manual question ranges", callback_data=f"split_mode|{qid}|ranges")],
                    [InlineKeyboardButton("🔙 Split Manager", callback_data="split_manager")]]
        await query.edit_message_text(f"Split *{escape_markdown(quiz.get('title', quiz.get('topic','Quiz')))}* ({len(quiz.get('questions', []))} questions). Choose a method:", parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(buttons))
        return

    if data.startswith("split_mode|"):
        if uid != ADMIN_ID: return
        _, qid, method = data.split("|", 2)
        if qid not in quizzes or method not in ("size", "parts", "sizes", "ranges"): return
        prompts = {"size": "Send the maximum question count per part (for example, 30). The last part may be smaller.",
                   "parts": "Send the number of equal parts to create.",
                   "sizes": "Send comma-separated part sizes that sum to the total (example: 25,25,35,35).",
                   "ranges": "Send consecutive inclusive ranges (example: 1-25,26-50,51-95)."}
        creation[uid] = {"mode": "wait_split_input", "split_source_id": qid, "split_mode": method}
        await query.edit_message_text(prompts[method], reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("Cancel", callback_data="split_manager")]]))
        return

    if data == "split_save":
        if uid != ADMIN_ID: return
        st = creation.get(uid, {})
        if st.get("mode") != "split_preview" or not st.get("split_draft_ranges"):
            await query.answer("No split preview is waiting to be saved.", show_alert=True)
            return
        try:
            split_id = save_quiz_split(st["split_source_id"], [tuple(pair) for pair in st["split_draft_ranges"]])
            st["mode"] = "done"
            needs_save = True
            await query.edit_message_text("✅ Split saved as separate quizzes. Original quiz and its questions remain intact.", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("Open Split", callback_data=f"split_view|{split_id}")], [InlineKeyboardButton("Split Manager", callback_data="split_manager")]]))
        except ValueError as exc:
            await query.answer(str(exc), show_alert=True)
        return

    if data.startswith("split_view|"):
        if uid != ADMIN_ID: return
        split_id = data.split("|", 1)[1]
        cfg = system_data.get("quiz_splits", {}).get(split_id)
        if not cfg: return
        source = quizzes.get(cfg.get("source_quiz_id"), {})
        ranges = cfg.get("ranges", [])
        rows = [f"Part {i}: Q{first}–{last}" for i, (first, last) in enumerate(ranges, 1)]
        buttons = [[InlineKeyboardButton(f"Share Part {i}", callback_data=f"split_share|{split_id}|{i-1}")] for i in range(len(cfg.get("part_ids", [])))]
        buttons.append([InlineKeyboardButton("🚀 Share Part 1 to start sequence", callback_data=f"split_start|{split_id}")])
        buttons.append([InlineKeyboardButton(f"Auto-start next: {'ON' if cfg.get('auto_continue') else 'OFF'}", callback_data=f"split_toggle_auto|{split_id}")])
        buttons.append([InlineKeyboardButton(f"Countdown: {cfg.get('countdown_seconds', 0)}s", callback_data=f"split_countdown|{split_id}")])
        buttons.append([InlineKeyboardButton("Delete Generated Parts", callback_data=f"split_delete_confirm|{split_id}")])
        buttons.append([InlineKeyboardButton("🔙 Split Manager", callback_data="split_manager")])
        await query.edit_message_text(f"✂️ *{escape_markdown(source.get('title', source.get('topic', 'Quiz')))}*\n\n" + "\n".join(rows) + "\n\nShared settings are copied to every part. The original is preserved.", parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(buttons))
        return

    if data.startswith("split_share|"):
        if uid != ADMIN_ID: return
        _, split_id, part_number = data.split("|", 2)
        cfg = system_data.get("quiz_splits", {}).get(split_id, {})
        parts = cfg.get("part_ids", [])
        try: part_id = parts[int(part_number)]
        except (ValueError, IndexError): return
        query.data = f"share|{part_id}"
        await callback_handler(update, context)
        return

    if data.startswith("split_start|"):
        if uid != ADMIN_ID: return
        split_id = data.split("|", 1)[1]
        query.data = f"split_share|{split_id}|0"
        await callback_handler(update, context)
        return

    if data.startswith("split_toggle_auto|"):
        if uid != ADMIN_ID: return
        split_id = data.split("|", 1)[1]
        cfg = system_data.get("quiz_splits", {}).get(split_id)
        if cfg:
            cfg["auto_continue"] = not bool(cfg.get("auto_continue", False))
            needs_save = True
            query.data = f"split_view|{split_id}"
            await callback_handler(update, context)
        return

    if data.startswith("split_countdown|"):
        if uid != ADMIN_ID: return
        split_id = data.split("|", 1)[1]
        cfg = system_data.get("quiz_splits", {}).get(split_id)
        if not cfg: return
        buttons = [[InlineKeyboardButton(f"{label}", callback_data=f"split_set_countdown|{split_id}|{seconds}")] for label, seconds in [("No countdown", 0), ("10 seconds", 10), ("30 seconds", 30), ("1 minute", 60), ("2 minutes", 120), ("5 minutes", 300), ("10 minutes", 600), ("15 minutes", 900), ("30 minutes", 1800)]]
        buttons.append([InlineKeyboardButton("🔙 Split", callback_data=f"split_view|{split_id}")])
        await query.edit_message_text("Set the gap before the next part. Auto-start can be enabled in the split settings.", reply_markup=InlineKeyboardMarkup(buttons))
        return

    if data.startswith("split_set_countdown|"):
        if uid != ADMIN_ID: return
        _, split_id, seconds = data.split("|", 2)
        cfg = system_data.get("quiz_splits", {}).get(split_id)
        if cfg:
            cfg["countdown_seconds"] = int(seconds); needs_save = True
            query.data = f"split_view|{split_id}"
            await callback_handler(update, context)
        return

    if data.startswith("split_delete_confirm|"):
        if uid != ADMIN_ID: return
        split_id = data.split("|", 1)[1]
        await query.edit_message_text("Delete only the generated split quizzes? The original quiz is preserved.", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("Confirm delete parts", callback_data=f"split_delete|{split_id}")], [InlineKeyboardButton("Cancel", callback_data=f"split_view|{split_id}")]]))
        return

    if data.startswith("split_delete|"):
        if uid != ADMIN_ID: return
        split_id = data.split("|", 1)[1]
        cfg = system_data.get("quiz_splits", {}).get(split_id)
        if cfg:
            for part_id in cfg.get("part_ids", []): quizzes.pop(part_id, None)
            system_data["quiz_splits"].pop(split_id, None)
            needs_save = True
        await query.edit_message_text("Generated parts removed; original quiz is unchanged.", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("Split Manager", callback_data="split_manager")]]))
        return

    if data == "document_customizer":
        if uid != ADMIN_ID: return
        get_document_settings()
        await query.edit_message_text("🎨 *Customize Documents & Branding*\nSettings are independent for each document type. Upload only your original approved assets.", parse_mode="Markdown", reply_markup=document_customizer_keyboard())
        return

    if data.startswith("doc_type|"):
        if uid != ADMIN_ID: return
        doc_type = data.split("|", 1)[1]
        if doc_type not in DOCUMENT_TYPES: return
        current = get_document_settings()["types"][doc_type]
        summary = "\n".join(f"{key}: {value}" for key, value in current.items())
        await query.edit_message_text(f"📄 *{DOCUMENT_TYPES[doc_type]} Settings*\n\n{escape_markdown(summary)}", parse_mode="Markdown", reply_markup=document_type_keyboard(doc_type))
        return

    if data.startswith("doc_field|"):
        if uid != ADMIN_ID: return
        _, doc_type, field = data.split("|", 2)
        if doc_type not in DOCUMENT_TYPES or field not in get_document_settings()["types"].get(doc_type, {}): return
        if field in ("include_answers", "include_explanations"):
            values = get_document_settings()["types"][doc_type]
            values[field] = not bool(values.get(field, True))
            needs_save = True
            query.data = f"doc_type|{doc_type}"
            await callback_handler(update, context)
            return
        creation[uid] = {"mode": "wait_document_setting", "document_type": doc_type, "document_field": field}
        await query.edit_message_text(f"Send the new value for {field}. Send '-' to clear optional text fields.", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("Cancel", callback_data=f"doc_type|{doc_type}")]]))
        return

    if data == "doc_assets":
        if uid != ADMIN_ID: return
        settings = get_document_settings()["assets"]
        slots = [("main_logo", "Main Horticulture Master Logo (top)"), ("whatsapp_qr", "WhatsApp QR"),
                 ("question_signature", "Question Bank Signature"), ("report_branding", "Report Card Branding Banner"),
                 ("verified_signature", "Horticulture Master Team Logo (signature area)")]
        buttons = [[InlineKeyboardButton(f"📤 {label} {'✅' if settings.get(key) else '—'}", callback_data=f"doc_asset_upload|{key}"),
                    InlineKeyboardButton("🗑", callback_data=f"doc_asset_delete|{key}")] for key, label in slots]
        buttons.append([InlineKeyboardButton("🔙 Customizer", callback_data="document_customizer")])
        await query.edit_message_text("🖼 *Document Branding Assets*\nUpload each logo once. Originals are saved in the database and automatically restored after bot updates or redeployments.\n\n• Main Horticulture Master Logo: top of report card\n• Horticulture Master Team Logo: beside the verification signature\n• Other assets: used in their matching documents.", parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(buttons))
        return

    if data.startswith("doc_asset_upload|"):
        if uid != ADMIN_ID: return
        slot = data.split("|", 1)[1]
        if slot not in DEFAULT_DOCUMENT_SETTINGS["assets"]: return
        creation[uid] = {"mode": "wait_document_asset", "document_asset_slot": slot}
        purpose = "This appears at the TOP of the report card." if slot == "main_logo" else ("This appears beside the verification signature at the BOTTOM of the report card." if slot == "verified_signature" else "This is reused automatically in matching documents.")
        await query.edit_message_text(f"Upload the {slot.replace('_', ' ')} as PNG, JPG, or WEBP (maximum 5 MB).\n\n{purpose}\nYou only need to upload it once; it will be kept in database storage across future updates.", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("Cancel", callback_data="doc_assets")]]))
        return

    if data.startswith("doc_asset_delete|"):
        if uid != ADMIN_ID: return
        slot = data.split("|", 1)[1]
        path = get_document_settings()["assets"].get(slot, "")
        if path and os.path.isfile(path):
            try: os.remove(path)
            except OSError: pass
        if slot in get_document_settings()["assets"]:
            get_document_settings()["assets"][slot] = ""
        get_document_settings().setdefault("asset_data", {}).pop(slot, None)
        needs_save = True
        query.data = "doc_assets"
        await callback_handler(update, context)
        return

    if data == "doc_links":
        if uid != ADMIN_ID: return
        links = get_document_settings()["links"]
        text = "🔗 *Document Links*\n\n" + ("\n".join(f"{i+1}. {escape_markdown(link.get('title',''))} — {escape_markdown(link.get('url',''))} ({', '.join(link.get('targets', []))})" for i, link in enumerate(links)) or "No links configured.")
        buttons = [[InlineKeyboardButton(f"🗑 Remove {i+1}: {link.get('title','')[:24]}", callback_data=f"doc_link_delete|{i}")] for i, link in enumerate(links)]
        buttons.extend([[InlineKeyboardButton("➕ Add link", callback_data="doc_link_add")], [InlineKeyboardButton("🔙 Customizer", callback_data="document_customizer")]])
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(buttons))
        return

    if data == "doc_link_add":
        if uid != ADMIN_ID: return
        creation[uid] = {"mode": "wait_document_link"}
        await query.edit_message_text("Send: Title | https://example.org | word_question_bank,pdf_question_bank,word_report,student_report_card")
        return

    if data.startswith("doc_link_delete|"):
        if uid != ADMIN_ID: return
        try:
            index = int(data.split("|", 1)[1])
            del get_document_settings()["links"][index]
            needs_save = True
        except (ValueError, IndexError):
            pass
        query.data = "doc_links"
        await callback_handler(update, context)
        return

    if data == "doc_save":
        if uid != ADMIN_ID: return
        needs_save = True
        await save_db_sync()
        await query.answer("Document settings saved to SQLite.", show_alert=True)
        return

    if data == "doc_restore_confirm":
        if uid != ADMIN_ID: return
        await query.edit_message_text("Restore all document customization settings to defaults? Uploaded image files will be kept.", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("Confirm", callback_data="doc_restore"), InlineKeyboardButton("Cancel", callback_data="document_customizer")]]))
        return

    if data == "doc_restore":
        if uid != ADMIN_ID: return
        system_data["document_customization"] = copy.deepcopy(DEFAULT_DOCUMENT_SETTINGS)
        needs_save = True
        await query.edit_message_text("Document settings restored. Uploaded assets remain available in the asset panel.", reply_markup=document_customizer_keyboard())
        return

    if data.startswith("doc_preview|"):
        if uid != ADMIN_ID: return
        doc_type = data.split("|", 1)[1]
        sample = {"subject": "Fruit Science", "topic": "Guava", "questions": [{"question": "Sample question", "options": ["Option A", "Option B", "Option C", "Option D"], "correct": 1, "explanation": "Sample explanation."}], "leaderboard": []}
        if doc_type == "pdf_question_bank":
            output = await asyncio.to_thread(sync_generate_pdf_question_bank, sample)
            filename = "HMP_document_preview.pdf"
        elif doc_type == "student_report_card":
            sample_uid = str(uid)
            original = users_data.get(sample_uid)
            if not original:
                users_data[sample_uid] = {"name": "Sample Student", "topic_stats": {"Guava": {"correct": 8, "wrong": 2}}, "played": 1, "xp": 50, "coins": 10}
            output = await asyncio.to_thread(sync_create_student_report_card, uid)
            if original is None: users_data.pop(sample_uid, None)
            filename = "HMP_report_card_preview.docx"
        elif doc_type == "word_report":
            output = await asyncio.to_thread(sync_create_word_report, sample, sample["questions"], [{"uid": uid, "name": "Sample Student", "score": 20, "correct": 1, "wrong": 0, "fast": 1, "time": 8}])
            filename = "HMP_quiz_report_preview.docx"
        else:
            output = await asyncio.to_thread(sync_generate_word_doc, sample, {})
            filename = "HMP_document_preview.docx"
        if output:
            output.name = filename
            await context.bot.send_document(query.message.chat_id, document=output, filename=filename, caption="Preview generated with current document settings.")
            await query.answer("Preview sent.")
        else:
            await query.answer("Preview unavailable. Install the document dependencies.", show_alert=True)
        return

    if data == "security_dashboard":
        if uid != ADMIN_ID: return
        status = await asyncio.to_thread(clamav_status)
        stats = system_data.get("security_stats", {})
        selected_group = str(system_data.get("security_group_id") or "")
        selected_title = saved_groups.get(selected_group, {}).get("title") or "Not selected"
        verification_on = bool(system_data.get("security_new_member_verification", False))
        text = (
            "🛡️ *HORTICULTURE MASTER — SECURITY CENTER*\n"
            "_Admin-only panel · Telegram chat interface_\n\n"
            "*🛡️ Security Scanner Status*\n"
            f"ClamAV Scanner: {escape_markdown(status)}\n"
            f"Real-time Protection: *{'ON' if system_data.get('security_enabled') else 'OFF'}*\n"
            f"Selected Group: *{escape_markdown(selected_title)}*\n"
            f"Threats Detected: *{stats.get('detected', 0)}*\n"
            f"Quarantine: *{stats.get('quarantined', 0)} files*\n"
            f"Files Scanned: *{stats.get('scanned', 0)}* · Failed: *{stats.get('failed', 0)}*\n"
            f"New Member Verification: *{'ON' if verification_on else 'OFF'}*\n"
            f"Security Logs: *{len(system_data.get('security_logs', []))}*"
        )
        buttons = [
            [InlineKeyboardButton("🔍 Scan Group", callback_data="security_scan_group_select"), InlineKeyboardButton("👥 Verify Members", callback_data="security_verify_group_select")],
            [InlineKeyboardButton("🔐 Check Permissions", callback_data="security_permissions_group_select")],
            [InlineKeyboardButton("📋 Security Logs", callback_data="security_logs"), InlineKeyboardButton("🗂 Quarantine", callback_data="security_quarantine")],
            [InlineKeyboardButton("🔄 Refresh Status", callback_data="security_dashboard")],
            [InlineKeyboardButton("👤 New Member Verification: " + ("ON" if verification_on else "OFF"), callback_data="security_new_member_toggle")],
            [InlineKeyboardButton("🛡️ Real-time Protection: " + ("ON" if system_data.get('security_enabled') else "OFF"), callback_data="security_toggle")],
            [InlineKeyboardButton("⚙️ Group Selection", callback_data="security_group_select")],
            [InlineKeyboardButton("🔙 Admin Control", callback_data="admin_control")],
        ]
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(buttons))
        return

    if data == "achievement_manager":
        if uid != ADMIN_ID: return
        status = system_data.setdefault("achievement_status", {})
        buttons = [[InlineKeyboardButton(f"{'✅' if status.get(key, True) else '▫️'} {title}", callback_data=f"achievement_toggle|{key}")]
                   for key, (title, metric, threshold) in ACHIEVEMENT_DEFINITIONS.items()]
        buttons.extend([[InlineKeyboardButton("➕ Add Level Threshold", callback_data="level_threshold_add")],
                        [InlineKeyboardButton("🔙 Admin Control", callback_data="admin_control")]])
        await query.edit_message_text(f"🏅 *Achievements & Levels*\nFeature: {'ON' if system_data.get('feat_gamification', True) else 'OFF'}\nLevels: {system_data.get('level_thresholds', {})}\n\nToggle badge awards or edit level thresholds.", parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(buttons))
        return

    if data.startswith("achievement_toggle|"):
        if uid != ADMIN_ID: return
        key = data.split("|", 1)[1]
        if key not in ACHIEVEMENT_DEFINITIONS: return
        state = system_data.setdefault("achievement_status", {})
        state[key] = not state.get(key, True); needs_save = True
        query.data = "achievement_manager"
        await callback_handler(update, context)
        return

    if data == "level_threshold_add":
        if uid != ADMIN_ID: return
        creation[uid] = {"mode": "wait_level_threshold"}
        await query.edit_message_text("Send: Level Name | XP threshold\nExample: Expert | 800")
        return

    if data in ("security_group_select", "security_scan_group_select", "security_verify_group_select", "security_permissions_group_select"):
        if uid != ADMIN_ID: return
        action = {"security_group_select": "dashboard", "security_scan_group_select": "scan",
                  "security_verify_group_select": "verify", "security_permissions_group_select": "permissions"}[data]
        groups = [(gid, info) for gid, info in saved_groups.items()
                  if info.get("type") in ("group", "supergroup") and info.get("bot_status") == "active"]
        if not groups:
            await query.answer("No saved active groups. Add the bot to a group first.", show_alert=True)
            return
        buttons = [[InlineKeyboardButton("👥 " + str(info.get("title") or gid)[:42],
                                         callback_data=f"security_select|{action}|{gid}")]
                   for gid, info in sorted(groups, key=lambda item: str(item[1].get("title") or item[0]).lower())[:40]]
        buttons.append([InlineKeyboardButton("🔙 Security Center", callback_data="security_dashboard")])
        await query.edit_message_text("📢 Select the Telegram group for this security action:", reply_markup=InlineKeyboardMarkup(buttons))
        return

    if data.startswith("security_select|"):
        if uid != ADMIN_ID: return
        parts = data.split("|", 2)
        if len(parts) != 3: return
        action, gid = parts[1], parts[2]
        if gid not in saved_groups or saved_groups[gid].get("type") not in ("group", "supergroup"):
            await query.answer("Group is not available.", show_alert=True)
            return
        system_data["security_group_id"] = gid
        needs_save = True
        await query.answer("Group selected")
        if action == "scan":
            await run_security_group_scan(context, gid, uid)
        elif action == "verify":
            await run_security_member_verification(context, gid, uid)
        elif action == "permissions":
            await run_security_permission_check(context, gid, uid)
        else:
            query.data = "security_dashboard"
            await callback_handler(update, context)
        return

    if data == "security_new_member_toggle":
        if uid != ADMIN_ID: return
        enabled = not bool(system_data.get("security_new_member_verification", False))
        system_data["security_new_member_verification"] = enabled
        needs_save = True
        await query.answer("New Member Verification " + ("ON" if enabled else "OFF"))
        query.data = "security_dashboard"
        await callback_handler(update, context)
        return

    if data.startswith("security_join_verify|"):
        parts = data.split("|")
        if len(parts) != 4: return
        gid, target_uid, selected = parts[1], int(parts[2]), int(parts[3])
        if query.from_user.id != target_uid:
            await query.answer("This verification button belongs to another member.", show_alert=True)
            return
        pending = context.bot_data.setdefault("security_join_challenges", {})
        key = f"{gid}:{target_uid}"
        challenge = pending.get(key)
        if not challenge or int(time.time()) - int(challenge.get("created_at", 0)) > 600:
            pending.pop(key, None)
            await query.answer("Verification expired. Please ask an admin for help.", show_alert=True)
            return
        if selected != int(challenge.get("answer", -1)):
            await query.answer("Incorrect answer. Try again.", show_alert=True)
            return
        try:
            permission_data = challenge.get("default_permissions")
            if permission_data:
                restore_permissions = ChatPermissions.de_json(permission_data, context.bot)
            else:
                group_info = await context.bot.get_chat(int(gid))
                restore_permissions = getattr(group_info, "permissions", None) or ChatPermissions.all_permissions()
            await context.bot.restrict_chat_member(
                chat_id=int(gid), user_id=target_uid,
                permissions=restore_permissions,
            )
            pending.pop(key, None)
            await query.edit_message_text("✅ Verification complete. You can now send messages.")
            await query.answer("Member verified.")
        except Exception as exc:
            await query.answer("Could not unrestrict member: " + exc.__class__.__name__, show_alert=True)
        return

    if data.startswith("security_progress_hide|"):
        if uid != ADMIN_ID: return
        if not query.message or query.message.chat.type != "private":
            await query.answer("Use the Hide button in the Admin's private bot chat.", show_alert=True)
            return
        parts = data.split("|", 2)
        if len(parts) != 3:
            await query.answer("Invalid progress reference.", show_alert=True)
            return
        gid, progress_message_id = parts[1], parts[2]
        progress_key = f"{gid}:{progress_message_id}"
        hidden_progress = context.bot_data.setdefault("security_hidden_progress", set())
        hidden_progress.add(progress_key)
        private_controls = context.bot_data.setdefault("security_private_progress", {})
        private_controls[progress_key] = {
            "chat_id": query.message.chat_id,
            "message_id": query.message.message_id,
        }
        try:
            await context.bot.delete_message(
                chat_id=int(gid),
                message_id=int(progress_message_id),
            )
            await query.answer("Group progress hidden. Scan continues in this private chat.")
            try:
                await query.edit_message_text(
                    "🙈 *Group progress hidden*\n\n"
                    "The security scan is still running. Further progress updates will appear here.",
                    parse_mode="Markdown",
                )
            except Exception:
                pass
        except Exception as exc:
            await query.answer("Could not hide group progress: " + exc.__class__.__name__, show_alert=True)
        return

    if data == "security_toggle":
        if uid != ADMIN_ID: return
        enabled = not bool(system_data.get("security_enabled", False))
        system_data["security_enabled"] = enabled
        needs_save = True
        group_id = system_data.get("security_group_id")
        if group_id:
            status = await asyncio.to_thread(clamav_status)
            notice = system_data.get("security_activation_message" if enabled else "security_deactivation_message", "")
            if enabled and not status.startswith("available"):
                notice += "\n⚠️ Scanner unavailable; protection is degraded and files will not be changed."
            try: await context.bot.send_message(int(group_id), notice)
            except Exception as exc: logger.warning("Security group notification failed: %s", exc)
        query.data = "security_dashboard"
        await callback_handler(update, context)
        return

    if data == "security_group_set":
        if uid != ADMIN_ID: return
        creation[uid] = {"mode": "wait_security_group"}
        await query.edit_message_text("Send the numeric group ID. To receive notifications the bot must be able to post in that group.")
        return

    if data == "security_mode_menu":
        if uid != ADMIN_ID: return
        buttons = [[InlineKeyboardButton(label, callback_data=f"security_mode|{mode}")] for mode, label in [
            ("monitor_only", "Monitor Only (default)"), ("admin_approval", "Admin Approval"), ("strict_confirmed", "Strict: confirmed malware only")]]
        buttons.append([InlineKeyboardButton("🔙 Dashboard", callback_data="security_dashboard")])
        await query.edit_message_text("Choose a mode. Normal files, polls, and all PDFs remain protected from removal.", reply_markup=InlineKeyboardMarkup(buttons))
        return

    if data.startswith("security_mode|"):
        if uid != ADMIN_ID: return
        mode = data.split("|", 1)[1]
        if mode not in ("monitor_only", "admin_approval", "strict_confirmed"): return
        system_data["security_mode"] = mode; needs_save = True
        query.data = "security_dashboard"
        await callback_handler(update, context)
        return

    if data == "security_test":
        if uid != ADMIN_ID: return
        status = await asyncio.to_thread(clamav_status)
        await query.answer("ClamAV " + status, show_alert=True)
        return

    if data == "security_update":
        if uid != ADMIN_ID: return
        try:
            proc = await asyncio.create_subprocess_exec("freshclam", "--quiet", stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=60)
            message_text = "Signature update completed." if proc.returncode == 0 else "freshclam failed: " + (stderr or stdout).decode("utf-8", errors="replace")[:240]
        except Exception as exc:
            message_text = f"Signature updater unavailable: {exc.__class__.__name__}. Install and configure ClamAV/freshclam on the host."
        await query.answer(message_text[:190], show_alert=True)
        return

    if data == "security_logs":
        if uid != ADMIN_ID: return
        logs = system_data.get("security_logs", [])[-12:]
        lines = [f"{entry.get('timestamp','')} · {entry.get('status','')} · {entry.get('filename','')} · {entry.get('detection','')}" for entry in logs]
        await query.edit_message_text("🛡️ *Recent Security Logs*\n\n" + ("\n".join(escape_markdown(x) for x in lines) or "No scan records."), parse_mode="Markdown", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Dashboard", callback_data="security_dashboard")]]))
        return

    if data == "security_quarantine":
        if uid != ADMIN_ID: return
        entries = system_data.get("security_quarantine", [])[-10:]
        buttons = [[InlineKeyboardButton(f"📦 {i+1}. {entry.get('filename','attachment')[:32]}", callback_data=f"security_restore|{i}")] for i, entry in enumerate(entries)]
        buttons.append([InlineKeyboardButton("🔙 Dashboard", callback_data="security_dashboard")])
        await query.edit_message_text("Quarantine contains only files positively identified by ClamAV. Restoring sends the original bytes to this admin chat.", reply_markup=InlineKeyboardMarkup(buttons))
        return

    if data.startswith("security_restore|"):
        if uid != ADMIN_ID: return
        entries = system_data.get("security_quarantine", [])[-10:]
        try: entry = entries[int(data.split("|", 1)[1])]
        except (ValueError, IndexError): return
        path = entry.get("quarantine_path", "")
        if os.path.isfile(path):
            with open(path, "rb") as quarantine_file:
                await context.bot.send_document(ADMIN_ID, document=quarantine_file, filename=entry.get("filename", "quarantined.bin"), caption="Quarantined item. Review before sharing.")
        else:
            await query.answer("Quarantine file is missing.", show_alert=True)
        return

    if data.startswith("security_remove|"):
        if uid != ADMIN_ID: return
        try: entry = system_data.get("security_logs", [])[int(data.split("|", 1)[1])]
        except (ValueError, IndexError): return
        filename = str(entry.get("filename", ""))
        if entry.get("status") != "confirmed_malware" or filename.lower().endswith(".pdf"):
            await query.answer("This item is not eligible for removal.", show_alert=True)
            return
        try:
            await context.bot.delete_message(chat_id=int(entry["chat_id"]), message_id=int(entry["message_id"]))
            entry["status"] = "admin_removed_confirmed_malware"
            needs_save = True
            await query.edit_message_text("Confirmed infected attachment removed. No other messages were affected.")
        except Exception as exc:
            await query.answer(f"Could not remove message: {exc.__class__.__name__}", show_alert=True)
        return

    if data.startswith("security_message|"):
        if uid != ADMIN_ID: return
        field = data.split("|", 1)[1]
        if field not in ("security_activation_message", "security_deactivation_message"): return
        creation[uid] = {"mode": "wait_security_message", "security_message_field": field}
        await query.edit_message_text("Send the notification text to use when protection is toggled.")
        return

    if data == "admin_control":
        if uid != ADMIN_ID:
            return
        prem_status = "🟢 ON" if system_data.get("premium_required", True) else "🔴 OFF"
        ch_force = "🟢 ON" if system_data.get("feat_channel_force", True) else "🔴 OFF"
        text = (
            f"🛠 *ADMIN CONTROL PANEL*\n\n"
            f"⭐ Premium Required: *{prem_status}*\n"
            f"📢 Channel Force Join: *{ch_force}*\n"
            f"👥 Premium Members: *{len(premium_members)}*\n"
            f"📷 QR Saved: *{'Yes' if system_data.get('qr_file_id') else 'No'}*\n"
            f"🤖 AI Provider: *{AI_PROVIDER_PRESETS.get(ai_assistant_settings().get('active_provider'), {}).get('label', 'Not selected')}*\n\n"
            f"Select an option:"
        )
        buttons = [
            [InlineKeyboardButton("➕ Add Premium", callback_data="admin_add_prem"),
             InlineKeyboardButton("➖ Remove Premium", callback_data="admin_rem_prem")],
            [InlineKeyboardButton("📋 Premium List", callback_data="admin_list_prem")],
            [InlineKeyboardButton("📷 Set / Update Payment QR", callback_data="admin_set_qr")],
            [InlineKeyboardButton(f"🔄 Toggle Premium ({prem_status})", callback_data="admin_toggle_prem")],
            [InlineKeyboardButton("⚙️ Feature Toggles", callback_data="admin_features")],
            [InlineKeyboardButton("🎬 Animations & Effects", callback_data="anim_manager")],
            [InlineKeyboardButton("🎨 Public Menu Buttons", callback_data="public_menu_manage")],
            [InlineKeyboardButton("🎨 Customize Documents & Branding", callback_data="document_customizer")],
            [InlineKeyboardButton("🛡️ Security Status", callback_data="security_dashboard")],
            [InlineKeyboardButton("✂️ Quiz Split Manager", callback_data="split_manager")],
            [InlineKeyboardButton("🏅 Achievements & Levels", callback_data="achievement_manager")],
            [InlineKeyboardButton("🤖 AI Providers & Assistant", callback_data="ai_manager")],
            [InlineKeyboardButton("📝 Set Group Welcome", callback_data="admin_set_gwelcome")],
            [InlineKeyboardButton("📝 Set Channel Welcome", callback_data="admin_set_cwelcome")],
            [InlineKeyboardButton("🏆 Default Leaderboard Mode", callback_data="admin_lb_mode")],
            [InlineKeyboardButton("📊 Full Stats", callback_data="admin_full_stats")],
            [InlineKeyboardButton("📢 Tracked Groups / Channels", callback_data="admin_active_groups")],
            [InlineKeyboardButton("🆔 Group & Member ID Lookup", callback_data="admin_group_id_lookup")],
            [InlineKeyboardButton("💬 Message a User", callback_data="admin_msg_user")],
            [InlineKeyboardButton("🔙 Main Menu", callback_data="mainmenu")]
        ]
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(buttons))
        return

    if data == "admin_features":
        if uid != ADMIN_ID:
            return
        def st(key):
            return "🟢 ON" if system_data.get(key, True) else "🔴 OFF"
        # All toggleable features
        feats = [
            ("feat_channel_force", "Channel force join"),
            ("feat_extend_time", "Extend time (coins)"),
            ("feat_speed_bonus", "Speed bonus"),
            ("feat_ms_word_reports", "MS Word reports"),
            ("feat_auto_scheduler", "Auto scheduler"),
            ("feat_broadcast", "Broadcast to groups"),
            ("feat_share_groups", "Share quiz → Groups"),
            ("feat_share_channel", "Forward → Channel"),
            ("feat_create_quiz", "Create quiz"),
            ("feat_ai_quiz", "Question Generator"),
            ("feat_ai_tutor", "Private Prime AI tutor"),
            ("feat_question_of_day", "Question of the Day"),
            ("feat_daily_challenge", "Daily challenge"),
            ("feat_practice_mode", "Practice mode"),
            ("feat_revision_pack", "Fix my mistakes"),
            ("feat_revision_mode", "Revision mode"),
            ("feat_bookmarks", "Bookmarks"),
            ("feat_referral", "Referral / invite"),
            ("feat_rank", "Global rank"),
            ("feat_stars_prime", "Stars → Prime"),
            ("feat_stars_packages", "Stars packages"),
            ("feat_guest_stars_quiz", "Guest Stars quiz"),
            ("feat_quiz_admin_approval", "Quiz admin approval"),
            ("feat_group_welcome", "Group welcome msg"),
            ("feat_privacy", "Privacy commands"),
            ("feat_college", "College tag"),
            ("feat_profile", "Profile"),
            ("feat_gamification", "Achievements, levels and streaks"),
        ]
        text = "⚙️ *ALL FEATURE TOGGLES*\n\nTap a button to ON/OFF.\n"
        buttons = []
        for key, label in feats:
            if key not in system_data:
                system_data[key] = True
            buttons.append([InlineKeyboardButton(
                f"{st(key)} {label}",
                callback_data=f"tog_{key}"
            )])
        buttons.append([InlineKeyboardButton("🔙 Admin Control", callback_data="admin_control")])
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(buttons))
        return

    if data.startswith("tog_feat_"):
        if uid != ADMIN_ID:
            return
        feat_key = data.replace("tog_", "")
        # allow toggling any feat_* key
        system_data[feat_key] = not system_data.get(feat_key, True)
        needs_save = True
        await query.answer(f"{feat_key}: {'ON' if system_data[feat_key] else 'OFF'}")
        query.data = "admin_features"
        await callback_handler(update, context)
        return

    if data == "admin_add_prem":
        if uid != ADMIN_ID:
            return
        creation[uid] = {"mode": "wait_add_premium"}
        await query.edit_message_text(
            "➕ *Add Premium Member*\n\nSend: `USER_ID [mobile]`\nExample: `5183668353 9876543210`",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Cancel", callback_data="admin_control")]])
        )
        return

    if data == "admin_rem_prem":
        if uid != ADMIN_ID:
            return
        if not premium_members:
            await query.edit_message_text("❌ No premium members yet.", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Admin", callback_data="admin_control")]]))
            return
        buttons = []
        for uid_str, info in list(premium_members.items())[:30]:
            buttons.append([InlineKeyboardButton(f"❌ {info.get('name', 'Unknown')[:20]} ({uid_str})", callback_data=f"admin_do_rem|{uid_str}")])
        buttons.append([InlineKeyboardButton("🔙 Admin", callback_data="admin_control")])
        await query.edit_message_text("➖ *Select member to remove:*", parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(buttons))
        return

    if data.startswith("admin_do_rem|"):
        if uid != ADMIN_ID:
            return
        target_uid = data.split("|")[1]
        if target_uid in premium_members:
            name = premium_members[target_uid].get("name", "Unknown")
            premium_members.pop(target_uid, None)
            try:
                tid = int(target_uid)
                if tid in approved_users:
                    approved_users.remove(tid)
            except Exception:
                pass
            needs_save = True
            await query.edit_message_text(f"✅ *{clean_markdown_name(name)}* removed from Premium.", parse_mode="Markdown",
                                          reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Admin", callback_data="admin_control")]]))
        return

    if data == "admin_list_prem":
        if uid != ADMIN_ID:
            return
        if not premium_members:
            await query.edit_message_text("❌ No premium members yet.", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Admin", callback_data="admin_control")]]))
            return
        text = "⭐ *PREMIUM MEMBERS LIST*\n\n"
        for i, (uid_str, info) in enumerate(premium_members.items(), 1):
            text += f"{i}. *{clean_markdown_name(info.get('name', 'Unknown'))}*\n   🆔 `{info.get('uid')}`\n   📱 {info.get('mobile', 'N/A')}\n   📅 {info.get('date', 'N/A')}\n\n"
        if len(text) > 4000:
            text = text[:3900] + "\n... (truncated)"
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Admin", callback_data="admin_control")]]))
        return

    if data == "admin_set_qr":
        if uid != ADMIN_ID:
            return
        creation[uid] = {"mode": "wait_qr_photo"}
        if system_data.get("qr_file_id"):
            try:
                await context.bot.send_photo(query.message.chat_id, photo=system_data["qr_file_id"], caption="📷 *Current Payment QR*\nSend new photo to update.", parse_mode="Markdown")
            except Exception:
                pass
        await query.edit_message_text(
            "📷 *Set / Update Payment QR*\n\nSend the QR code photo now.",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Cancel", callback_data="admin_control")]])
        )
        return

    if data == "admin_toggle_prem":
        if uid != ADMIN_ID:
            return
        current = system_data.get("premium_required", True)
        system_data["premium_required"] = not current
        needs_save = True
        new_status = "🟢 ON" if system_data["premium_required"] else "🔴 OFF"
        await query.edit_message_text(
            f"✅ Premium requirement is now *{new_status}*.",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Admin", callback_data="admin_control")]])
        )
        return

    if data == "admin_set_gemini":
        if uid != ADMIN_ID:
            return
        if query.message.chat.type != "private":
            await query.answer("Set provider keys only in the admin private chat.", show_alert=True)
            return
        creation[uid] = {"mode": "wait_ai_key", "ai_provider": "gemini"}
        await query.edit_message_text(
            "🤖 *Set Gemini API Key*\n\nSend your Gemini API key in this private chat. The key is encrypted and the message is deleted when possible.",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Cancel", callback_data="admin_control")]])
        )
        return

    if data == "admin_set_gwelcome":
        if uid != ADMIN_ID:
            return
        creation[uid] = {"mode": "wait_group_welcome"}
        await query.edit_message_text(
            "📝 *Set Group Welcome Message*\n\nSend the text that will be shown when bot is added to a group.",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Cancel", callback_data="admin_control")]])
        )
        return

    if data == "admin_set_cwelcome":
        if uid != ADMIN_ID:
            return
        creation[uid] = {"mode": "wait_channel_welcome"}
        await query.edit_message_text(
            "📝 *Set Channel Welcome Message*\n\nSend the text.",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Cancel", callback_data="admin_control")]])
        )
        return

    if data == "admin_lb_mode":
        if uid != ADMIN_ID:
            return
        current = system_data.get("default_leaderboard_mode", "top10")
        buttons = [
            [InlineKeyboardButton("Top 10" + (" ✅" if current == "top10" else ""), callback_data="set_lb|top10")],
            [InlineKeyboardButton("Top 20" + (" ✅" if current == "top20" else ""), callback_data="set_lb|top20")],
            [InlineKeyboardButton("All Participants" + (" ✅" if current == "all" else ""), callback_data="set_lb|all")],
            [InlineKeyboardButton("🔙 Admin", callback_data="admin_control")]
        ]
        await query.edit_message_text(
            "🏆 *Default Leaderboard View*\n\n"
            "Choose the default view for live quizzes and /rank. "
            "Participants can switch between Top 10, Top 20 and All at any time.",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(buttons)
        )
        return

    if data.startswith("set_lb|"):
        if uid != ADMIN_ID:
            return
        mode = data.split("|")[1]
        system_data["default_leaderboard_mode"] = mode
        needs_save = True
        display_mode = "All Participants" if mode == "all" else "Top 20" if mode == "top20" else "Top 10"
        await query.edit_message_text(f"✅ Default leaderboard view set to *{display_mode}*.", parse_mode="Markdown",
                                      reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Admin", callback_data="admin_control")]]))
        return

    if data == "admin_full_stats":
        if uid != ADMIN_ID:
            return
        text = (
            f"📊 *FULL BOT STATS*\n\n"
            f"👥 Total Users: {len(users_data)}\n"
            f"⭐ Premium: {len(premium_members)}\n"
            f"📢 Groups: {len(saved_groups)}\n"
            f"📚 Quizzes: {len(quizzes)}\n"
            f"🚫 Banned: {len(banned_users)}\n"
            f"🪙 Total Coins distributed (approx): {sum(u.get('coins',0) for u in users_data.values())}\n"
        )
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Admin", callback_data="admin_control")]]))
        return

    if data == "admin_group_id_lookup":
        if uid != ADMIN_ID:
            return
        if not saved_groups:
            text = (
                "🆔 *GROUP & MEMBER ID LOOKUP*\n\n"
                "No groups are saved yet. When the bot is added to a group, its ID and title will be saved automatically. "
                "You can also use /register inside a group.\n\n"
                "Choose Search ID to look up a numeric Telegram ID."
            )
            buttons = [[InlineKeyboardButton("🔎 Search Group / User ID", callback_data="admin_group_id_search")]]
        else:
            lines = ["🆔 *KNOWN GROUP / CHANNEL IDS*", ""]
            buttons = []
            ordered_groups = sorted(
                saved_groups.items(),
                key=lambda item: str(item[1].get("title", item[0])).lower()
            )
            for index, (gid, info) in enumerate(ordered_groups, 1):
                title = str(info.get("title") or "Unknown")
                status = str(info.get("bot_status") or "registered")
                lines.append(f"{index}. {escape_markdown(title)} — {gid} — {escape_markdown(status)}")
                if len(buttons) < 25:
                    buttons.append([InlineKeyboardButton(
                        f"👥 {title[:34]} · {status[:10]}",
                        callback_data=f"admin_group_members|{gid}"
                    )])
            lines.extend(["", "Choose a group to view tracked member IDs, or search a group/user ID."])
            text = "\n".join(lines)
            if len(text) > 3800:
                text = text[:3700] + "\n… list shortened; use Search ID for exact lookup."
            buttons.append([InlineKeyboardButton("🔎 Search Group / User ID", callback_data="admin_group_id_search")])
        buttons.append([InlineKeyboardButton("🔙 Admin Control", callback_data="admin_control")])
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(buttons))
        return

    if data.startswith("admin_group_members|"):
        if uid != ADMIN_ID:
            return
        gid = data.split("|", 1)[1]
        info = saved_groups.get(gid, {})
        title = str(info.get("title") or "Unknown")
        status = str(info.get("bot_status") or "registered")
        members = system_data.get("known_group_members", {}).get(gid, {})
        lines = [
            "👥 *GROUP DETAILS*",
            f"Name: {escape_markdown(title)}",
            f"Group ID: {gid}",
            f"Type: {escape_markdown(str(info.get('type') or 'unknown'))}",
            f"Bot status: {escape_markdown(status)}",
            f"Added by: {escape_markdown(str(info.get('added_by_name') or 'not recorded'))} ({str(info.get('added_by') or '—')})",
            f"Removed by: {escape_markdown(str(info.get('removed_by_name') or 'not recorded'))} ({str(info.get('removed_by') or '—')})",
            f"Tracked members: {len(members) if isinstance(members, dict) else 0}",
            "",
            "*Known member IDs:*",
        ]
        if isinstance(members, dict) and members:
            ordered_members = sorted(members.items(), key=lambda item: str(item[1].get("name", "")).lower())
            for index, (member_id, profile) in enumerate(ordered_members[:35], 1):
                member_name = escape_markdown(str(profile.get("name") or "Unknown"))
                member_status = escape_markdown(str(profile.get("status") or "seen"))
                lines.append(f"{index}. {member_name} — {member_id} ({member_status})")
            if len(ordered_members) > 35:
                lines.append(f"… and {len(ordered_members) - 35} more tracked members.")
        else:
            lines.append("No members have been tracked in this group yet.")
        lines.extend([
            "",
            "Telegram does not let bots download the complete existing member list. This list contains people the bot has seen in group messages or membership updates."
        ])
        text = "\n".join(lines)
        if len(text) > 3900:
            text = text[:3750] + "\n… list shortened."
        buttons = [
            [InlineKeyboardButton("🔎 Search Member ID in This Group", callback_data=f"admin_group_member_search|{gid}")],
            [InlineKeyboardButton("🔙 Group ID List", callback_data="admin_group_id_lookup")],
        ]
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(buttons))
        return

    if data == "admin_group_id_search":
        if uid != ADMIN_ID:
            return
        creation[uid] = {"mode": "wait_admin_group_id_lookup", "group_id": ""}
        await query.edit_message_text(
            "🔎 *Search Telegram ID*\n\n"
            "Send a Group / Channel ID (usually starts with -100) or a User ID.\n"
            "The bot will look up the saved group name or known user name.",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Group ID List", callback_data="admin_group_id_lookup")]])
        )
        return

    if data.startswith("admin_group_member_search|"):
        if uid != ADMIN_ID:
            return
        gid = data.split("|", 1)[1]
        creation[uid] = {"mode": "wait_admin_group_id_lookup", "group_id": gid}
        await query.edit_message_text(
            f"🔎 *Search Member ID*\n\nSend the Telegram User ID to check in {escape_markdown(saved_groups.get(gid, {}).get('title') or gid)}.",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Group Details", callback_data=f"admin_group_members|{gid}")]])
        )
        return

    if data == "admin_active_groups":
        if uid != ADMIN_ID:
            return
        text = "📢 *TRACKED GROUPS / CHANNELS*\n\n"
        if not saved_groups:
            text += "None yet. The bot saves group IDs when it is added, or use /register in a group."
        else:
            for i, (gid, info) in enumerate(saved_groups.items(), 1):
                status = str(info.get("bot_status") or "registered")
                text += (
                    f"{i}. {escape_markdown(info.get('title', gid))}\n"
                    f"   🆔 `{gid}`\n"
                    f"   🤖 Bot: {escape_markdown(status)} · Type: {escape_markdown(str(info.get('type') or 'unknown'))}\n"
                )
        await query.edit_message_text(text, parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Admin", callback_data="admin_control")]]))
        return

    if data == "admin_msg_user":
        if uid != ADMIN_ID:
            return
        creation[uid] = {"mode": "wait_admin_dm"}
        await query.edit_message_text(
            "💬 *Message a User*\n\n"
            "Send in this format:\n"
            "`USER_ID Your message here`\n\n"
            "Example:\n`5183668353 Hello, welcome to Prime!`",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Cancel", callback_data="admin_control")]])
        )
        return

    # Question Generator wizard callbacks
    if data.startswith("ai_level|"):
        if uid != ADMIN_ID: return
        st = creation.setdefault(uid, {})
        st["ai_level"] = data.split("|", 1)[1]
        st["ai_formats"] = []
        st["mode"] = "wait_ai_formats"
        labels = [
            ("direct", "Direct Questions"), ("statement", "Statement-based"),
            ("matching", "Matching Questions"), ("assertion", "Assertion & Reason"),
            ("four_statement", "Four-statement (select correct)"),
            ("unique", "New / Unique Format")
        ]
        buttons = [[InlineKeyboardButton(("☑ " if k in st["ai_formats"] else "☐ ") + label,
                    callback_data=f"ai_fmt|{k}")] for k, label in labels]
        buttons.append([InlineKeyboardButton("☑ All Formats", callback_data="ai_fmt_all")])
        buttons.append([InlineKeyboardButton("➡ Continue", callback_data="ai_formats_done")])
        buttons.append([InlineKeyboardButton("❌ Cancel", callback_data="mainmenu")])
        await query.edit_message_text("🧩 Select one or more question formats (tap to tick):", reply_markup=InlineKeyboardMarkup(buttons))
        return

    if data.startswith("ai_fmt|"):
        if uid != ADMIN_ID: return
        st = creation.setdefault(uid, {})
        key = data.split("|", 1)[1]
        selected = st.setdefault("ai_formats", [])
        if key in selected: selected.remove(key)
        else: selected.append(key)
        labels = [("direct","Direct Questions"),("statement","Statement-based"),("matching","Matching Questions"),
                  ("assertion","Assertion & Reason"),("four_statement","Four-statement (select correct)"),("unique","New / Unique Format")]
        buttons = [[InlineKeyboardButton(("☑ " if k in selected else "☐ ") + label, callback_data=f"ai_fmt|{k}")] for k,label in labels]
        buttons += [[InlineKeyboardButton("☑ All Formats" if len(selected)==len(labels) else "□ All Formats", callback_data="ai_fmt_all")],
                    [InlineKeyboardButton("➡ Continue", callback_data="ai_formats_done")],
                    [InlineKeyboardButton("❌ Cancel", callback_data="mainmenu")]]
        await query.edit_message_reply_markup(reply_markup=InlineKeyboardMarkup(buttons))
        return

    if data == "ai_fmt_all":
        if uid != ADMIN_ID: return
        st = creation.setdefault(uid, {})
        all_formats = ["direct","statement","matching","assertion","four_statement","unique"]
        st["ai_formats"] = [] if st.get("ai_formats") == all_formats else all_formats[:]
        labels = [("direct","Direct Questions"),("statement","Statement-based"),("matching","Matching Questions"),
                  ("assertion","Assertion & Reason"),("four_statement","Four-statement (select correct)"),("unique","New / Unique Format")]
        buttons = [[InlineKeyboardButton(("☑ " if k in st["ai_formats"] else "☐ ") + label, callback_data=f"ai_fmt|{k}")] for k,label in labels]
        buttons += [[InlineKeyboardButton(("☑ " if len(st["ai_formats"]) == len(all_formats) else "☐ ") + "All Formats", callback_data="ai_fmt_all")],
                    [InlineKeyboardButton("➡ Continue", callback_data="ai_formats_done")],
                    [InlineKeyboardButton("❌ Cancel", callback_data="mainmenu")]]
        await query.edit_message_reply_markup(reply_markup=InlineKeyboardMarkup(buttons))
        return

    if data == "ai_formats_done":
        if uid != ADMIN_ID: return
        st = creation.setdefault(uid, {})
        if not st.get("ai_formats"):
            await query.answer("Select at least one format.", show_alert=True); return
        st["mode"] = "wait_ai_photos"
        await query.edit_message_text("📷 Attach relevant images from the internet?", reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("✅ Yes", callback_data="ai_photos|yes"), InlineKeyboardButton("❌ No", callback_data="ai_photos|no")],
            [InlineKeyboardButton("Cancel", callback_data="mainmenu")]]))
        return

    if data.startswith("ai_photos|"):
        if uid != ADMIN_ID: return
        st = creation.setdefault(uid, {})
        st["ai_attach_photos"] = data.endswith("|yes")
        if st["ai_attach_photos"]:
            st["mode"] = "wait_ai_photo_scope"
            await query.edit_message_text("🖼️ Where should images be attached?", reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("All Questions", callback_data="ai_photo_scope|all")],
                [InlineKeyboardButton("Occasionally (selected questions)", callback_data="ai_photo_scope|occasional")],
                [InlineKeyboardButton("Back", callback_data="ai_formats_done")]]))
        else:
            st["ai_photo_scope"] = "none"
            st["mode"] = "wait_ai_prompt"
            await query.edit_message_text("✍️ Optional custom prompt / instructions. Send text, or tap Skip & Generate.",
                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⏭ Skip & Generate", callback_data="ai_prompt_skip")]]))
        return

    if data.startswith("ai_photo_scope|"):
        if uid != ADMIN_ID: return
        st = creation.setdefault(uid, {})
        st["ai_photo_scope"] = data.split("|",1)[1]
        st["mode"] = "wait_ai_prompt"
        await query.edit_message_text("✍️ Optional custom prompt / instructions. Send text, or tap Skip & Generate.",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⏭ Skip & Generate", callback_data="ai_prompt_skip")]]))
        return

    if data == "ai_prompt_skip":
        if uid != ADMIN_ID: return
        st = creation.setdefault(uid, {})
        st["ai_custom_prompt"] = ""
        await finish_ai_quiz_wizard(uid, st, context, query.message.chat_id)
        return

    # AI Quiz start
    if data == "ai_quiz_start":
        if uid != ADMIN_ID:
            return
        if not system_data.get("feat_ai_quiz", True):
            await query.answer("Question Generator is disabled.", show_alert=True)
            return
        creation[uid] = {"mode": "wait_ai_topic"}
        await query.edit_message_text(
            "🤖 *Question Generator*\n\nSend the topic (e.g. Vegetable Breeding, Fruit Science, Plant Pathology):",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Cancel", callback_data="mainmenu")]])
        )
        return

    # Broadcast
    if data == "broadcast_setup":
        if uid != ADMIN_ID:
            return
        if not system_data.get("feat_broadcast", True):
            await query.answer("Broadcast is disabled.", show_alert=True)
            return
        creation[uid] = {"mode": "wait_broadcast"}
        await query.edit_message_text(
            "📢 *Broadcast Mode*\n\nSend any message, photo or poll. Then you will get a forward button.",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Cancel", callback_data="mainmenu")]])
        )
        return

    if data.startswith("fw_bcast|"):
        if uid != ADMIN_ID:
            return
        msg_id = int(data.split("|")[1])
        sent = 0
        failed = 0
        for gid in saved_groups:
            try:
                await context.bot.copy_message(chat_id=gid, from_chat_id=query.message.chat_id, message_id=msg_id)
                await send_effect(context, gid, "announcement")
                sent += 1
                await asyncio.sleep(0.4)
            except Exception:
                failed += 1
        await query.edit_message_text(f"✅ Broadcast Complete!\n📤 Sent: {sent}\n❌ Failed: {failed}", parse_mode="Markdown",
                                      reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Main Menu", callback_data="mainmenu")]]))
        return

    if data.startswith("fw_doc|"):
        if uid != ADMIN_ID:
            return
        if not system_data.get("feat_share_groups", True):
            await query.answer("Share to groups disabled.", show_alert=True)
            return
        sent = 0
        for gid in saved_groups:
            try:
                await context.bot.copy_message(chat_id=gid, from_chat_id=query.message.chat_id, message_id=query.message.message_id)
                sent += 1
                await asyncio.sleep(0.4)
            except Exception:
                pass
        await query.answer(f"✅ Shared with {sent} groups!", show_alert=True)
        return

    if data.startswith("fw_doc_ch|"):
        if uid != ADMIN_ID:
            return
        if not system_data.get("feat_share_channel", True):
            await query.answer("Forward to channel is disabled by Admin.", show_alert=True)
            return
        try:
            # Forward only this document/message content — not a bot invite
            await context.bot.copy_message(
                chat_id=CHANNEL_USERNAME,
                from_chat_id=query.message.chat_id,
                message_id=query.message.message_id
            )
            await query.answer("✅ Content forwarded to Channel (not bot share)!", show_alert=True)
        except Exception as e:
            await query.answer(f"❌ Failed: {e}", show_alert=True)
        return

    # Auto schedule, newquiz, myquizzes, categories, rank, groups – same logic as original
    if data == "autoschedule_start":
        buttons = [[InlineKeyboardButton(f"📢 {info.get('title', gid)[:20]}", callback_data=f"autosched_g|{gid}")] for gid, info in saved_groups.items() if uid == ADMIN_ID or info.get("registered_by") == uid]
        buttons.append([InlineKeyboardButton("🔙 Back", callback_data="mainmenu")])
        if len(buttons) == 1:
            await query.edit_message_text("❌ No registered groups. Use /register first.")
        else:
            await query.edit_message_text("📅 *Auto-Scheduler*\n\nSelect group:", parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(buttons))
        return

    if data.startswith("autosched_g|"):
        gid = data.split("|")[1]
        group = saved_groups.get(gid)
        if not group:
            return
        cats = set()
        for q in quizzes.values():
            if str(q.get("owner")) == str(uid) or uid == ADMIN_ID:
                cats.add(q.get("subject", "Uncategorized")[:40])
        buttons = [[InlineKeyboardButton("🎲 Pure Random", callback_data=f"autosched_c|{gid}|Random")]]
        for cat in sorted(list(cats)):
            buttons.append([InlineKeyboardButton(f"📁 {cat}", callback_data=f"autosched_c|{gid}|{cat}")])
        buttons.append([InlineKeyboardButton("🔙 Cancel", callback_data="mainmenu")])
        await query.edit_message_text(f"📅 Group: {group.get('title')}\n\nSelect category:", parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(buttons))
        return

    if data.startswith("autosched_c|"):
        _, gid, cat = data.split("|", 2)
        group = saved_groups.get(gid)
        creation[uid] = {"mode": "wait_auto_count", "auto_gid": gid, "auto_gname": group.get("title"), "auto_cat": cat}
        await query.edit_message_text(f"📅 Category: {cat}\n\nSend number of questions (e.g. 10, 20, 50):", parse_mode="Markdown",
                                      reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Cancel", callback_data="mainmenu")]]))
        return

    if data == "newquiz":
        if not system_data.get("feat_create_quiz", True) and uid != ADMIN_ID:
            await query.answer("Create quiz is disabled by Admin.", show_alert=True)
            return
        creation[uid] = {
            "mode": "wait_subject", "start_time": time.time(),
            "subject": "", "topic": "", "questions": [],
            "timer": 30, "mark_correct": 4, "mark_wrong": -1,
            "shuffle": "none", "quiz_mode": "live", "auto_delete": 0, "chat_msgs": [],
            "difficulty": "mixed", "qtype": "mixed"
        }
        m = await context.bot.send_message(query.message.chat_id, "📝 *Please send the Category/Subject:*", parse_mode="Markdown")
        creation[uid]["chat_msgs"].append(m.message_id)
        track_msg(uid, m.message_id)
        return

    if data == "myquizzes":
        await show_history(update, context)
        return

    if data == "categories":
        await show_categories(update, context)
        return

    if data.startswith("catview|"):
        cat_name = data.split("|", 1)[1]
        await show_history(update, context, page=0, filter_cat=cat_name)
        return

    if data.startswith("catpage|"):
        parts = data.split("|", 2)
        try:
            page = int(parts[1])
        except Exception:
            page = 0
        cat_name = parts[2] if len(parts) > 2 else None
        await show_history(update, context, page=page, filter_cat=cat_name)
        return

    if data == "show_rank":
        await rank_cmd(update, context)
        return

    if data.startswith("lbview|"):
        parts = data.split("|")
        if len(parts) < 3:
            await query.answer("Invalid leaderboard view.", show_alert=True)
            return
        view_id = parts[1]
        mode = parts[2]
        try:
            page = int(parts[3]) if len(parts) > 3 else 0
        except (TypeError, ValueError):
            page = 0
        snapshot = leaderboard_views.get(str(view_id))
        if not snapshot or str(snapshot.get("chat_id")) != str(query.message.chat_id):
            await query.answer("This leaderboard has expired. Run a new quiz or /rank.", show_alert=True)
            return
        leaderboard_text, leaderboard_markup = render_leaderboard_view(view_id, mode, page)
        await query.edit_message_text(
            leaderboard_text,
            parse_mode="Markdown",
            reply_markup=leaderboard_markup,
        )
        await query.answer()
        return

    if data.startswith("histpage|"):
        try:
            page = int(data.split("|", 1)[1])
        except Exception:
            page = 0
        await show_history(update, context, page)
        return

    if data == "groups":
        visible = {gid: info for gid, info in saved_groups.items() if uid == ADMIN_ID or info.get("registered_by") == uid}
        text = "👥 *REGISTERED GROUPS*\n\n"
        if visible:
            for i, (gid, info) in enumerate(visible.items(), 1):
                text += f"{i}. {escape_markdown(info.get('title', gid))}\n"
        else:
            text += "❌ No registered groups."
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Main Menu", callback_data="mainmenu")]]))
        return

    # Question building buttons
    if data == "addmore":
        st = creation.get(uid)
        if st:
            st["mode"] = "questions"
            m = await context.bot.send_message(query.message.chat_id, "⚡ *Send more questions (or upload file).*", parse_mode="Markdown", reply_markup=question_menu())
            st.setdefault("chat_msgs", []).append(m.message_id)
            track_msg(uid, m.message_id)
        return

    if data == "editlast":
        st = creation.get(uid)
        if not st or not st["questions"]:
            await query.answer("❌ No questions found.", show_alert=True)
            return
        st["mode"] = "edit"
        m = await context.bot.send_message(query.message.chat_id, "✏️ *Send the corrected version of the last question.*", parse_mode="Markdown")
        st.setdefault("chat_msgs", []).append(m.message_id)
        track_msg(uid, m.message_id)
        return

    if data == "undolast":
        st = creation.get(uid)
        if st and st["questions"]:
            st["questions"].pop()
            await query.edit_message_text(f"↩️ Last question removed.\n\nTotal: {len(st['questions'])}", reply_markup=question_menu())
        return

    if data.startswith("rem_q|"):
        st = creation.get(uid)
        if not st or not st.get("questions"):
            return
        try:
            idx = int(data.split("|")[1])
            if 0 <= idx < len(st["questions"]):
                removed = st["questions"].pop(idx)
                await query.edit_message_text(
                    f"🗑 Removed Q{idx+1}: {removed['question'][:50]}...\n\n📚 Total now: {len(st['questions'])}",
                    reply_markup=question_menu()
                )
            else:
                await query.answer("Invalid index", show_alert=True)
        except Exception:
            await query.answer("Error", show_alert=True)
        return

    if data == "clearchat_qs":
        st = creation.get(uid)
        if st and "chat_msgs" in st:
            for mid in st["chat_msgs"]:
                try:
                    await context.bot.delete_message(chat_id=query.message.chat_id, message_id=mid)
                except Exception:
                    pass
            st["chat_msgs"] = []
            await query.answer("🧹 Chat cleared. Questions are still saved.", show_alert=True)
            m = await context.bot.send_message(query.message.chat_id, f"🧹 Chat view cleared.\n\n📚 Total saved: {len(st.get('questions', []))}", reply_markup=question_menu())
            st["chat_msgs"].append(m.message_id)
            track_msg(uid, m.message_id)
        return

    if data == "clearall":
        await query.edit_message_text(
            "⚠️ *Are you sure you want to clear all questions?*",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("✅ Yes, Clear", callback_data="confirm_clearall"), InlineKeyboardButton("❌ Cancel", callback_data="cancel_clearall")]
            ])
        )
        return

    if data == "confirm_clearall":
        st = creation.get(uid)
        if st:
            st["questions"] = []
            await query.edit_message_text("🗑️ All questions cleared.", reply_markup=question_menu())
        return

    if data == "cancel_clearall":
        st = creation.get(uid)
        if st:
            await query.edit_message_text(f"✅ Cancelled. Total Questions: {len(st.get('questions', []))}", reply_markup=question_menu())
        return

    if data == "done":
        st = creation.get(uid)
        if not st or not st["questions"]:
            await query.answer("❌ At least 1 question required.", show_alert=True)
            return
        # Show a safe HTML preview. Uploaded question text is untrusted content
        # and may contain Markdown/HTML special characters that break Telegram parsing.
        qlist = ""
        for i, q in enumerate(st["questions"][:15], 1):
            question_text = html.escape(str(q.get("question", ""))[:60])
            suffix = "..." if len(str(q.get("question", ""))) > 60 else ""
            qlist += f"{i}. {question_text}{suffix}\n"
        if len(st["questions"]) > 15:
            qlist += f"... +{len(st['questions'])-15} more\n"
        preview_text = (
            f"✅ <b>{len(st['questions'])} Questions Ready</b>\n\n{qlist}\n"
            f"You can still <b>Add More</b> or continue.\n\n"
            f"📊 Select <b>Difficulty Level</b> for this quiz:"
        )
        await query.edit_message_text(
            preview_text,
            parse_mode="HTML",
            reply_markup=difficulty_menu()
        )
        return

    if data.startswith("diff_"):
        st = creation.get(uid)
        if not st:
            return
        st["difficulty"] = data.replace("diff_", "")
        await query.edit_message_text(
            f"📊 Difficulty: *{st['difficulty'].title()}*\n\n"
            f"📝 Select *Question Type*:",
            parse_mode="Markdown",
            reply_markup=qtype_menu()
        )
        return

    if data.startswith("qtype_"):
        st = creation.get(uid)
        if not st:
            return
        st["qtype"] = data.replace("qtype_", "")
        await query.edit_message_text(
            f"📝 Type: *{st['qtype'].title()}*\n\n⏱️ *Select Timer:*",
            parse_mode="Markdown",
            reply_markup=timer_menu()
        )
        return

    if data == "timer_custom":
        st = creation.get(uid)
        if not st:
            return
        st["mode"] = "wait_custom_timer"
        await query.edit_message_text("✏️ *Send custom timer in seconds* (e.g. 15, 90):", parse_mode="Markdown")
        return

    if data.startswith("timer_"):
        st = creation.get(uid)
        if not st:
            return
        try:
            st["timer"] = int(data.split("_")[1])
        except Exception:
            st["timer"] = 30
        await query.edit_message_text(f"⏱️ Timer: *{st['timer']} seconds*\n\n📊 Select marking scheme:", parse_mode="Markdown", reply_markup=marking_menu())
        return

    if data.startswith("mark_"):
        st = creation.get(uid)
        if not st:
            return
        parts = data.split("_")
        st["mark_correct"] = float(parts[1])
        st["mark_wrong"] = float(parts[2])
        await query.edit_message_text(f"✅ Marking: +{st['mark_correct']:g} / {st['mark_wrong']:g}\n\n🔀 Select Shuffle:", reply_markup=shuffle_menu())
        return

    if data.startswith("shuffle_"):
        st = creation.get(uid)
        if not st:
            return
        st["shuffle"] = data.replace("shuffle_", "")
        await query.edit_message_text("🔀 Shuffle selected.\n\nSelect Quiz Mode:", reply_markup=mode_menu())
        return

    if data.startswith("mode_"):
        st = creation.get(uid)
        if not st:
            return
        st["quiz_mode"] = data.replace("mode_", "")
        await query.edit_message_text(
            "🗑️ *Auto-Delete feature:*\n\nDelete quiz polls after finish?",
            parse_mode="Markdown", reply_markup=autodel_menu()
        )
        return

    if data.startswith("autodel_"):
        st = creation.get(uid)
        if not st:
            return
        st["auto_delete"] = int(data.replace("autodel_", ""))
        st["mode"] = "wait_schedule"
        await query.edit_message_text(
            "🕤 *Scheduled Start:*\n\nSend time (e.g. `09:30 PM`) or skip.",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("❌ Skip / Manual Start", callback_data="skip_schedule")]])
        )
        return

    if data == "skip_schedule":
        st = creation.get(uid)
        if not st:
            return
        st["schedule_time"] = "Off"
        st["mode"] = "wait_end_msg"
        await query.edit_message_text(
            "📝 *Final Message:*\n\nSend a message to show after report, or Skip.",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("❌ Skip", callback_data="skip_end_msg")]])
        )
        return

    if data == "skip_end_msg":
        st = creation.get(uid)
        if not st:
            return
        st["end_message"] = ""
        st["end_message_entities"] = []
        await finalize_quiz(uid, context, query.message)
        return

    if data.startswith("ready|"):
        sid = data.split("|", 1)[1]
        session = group_sessions.get(sid)
        if not session or session.get("state") != "lobby":
            await query.answer("Lobby is closed.", show_alert=True)
            return
        if uid not in session.setdefault("ready_users", []):
            session["ready_users"].append(uid)
        quiz = quizzes.get(session.get("quiz_id")) or {}
        ready_n = len(session["ready_users"])
        markup = InlineKeyboardMarkup([
            [InlineKeyboardButton(f"✅ I'M READY — {ready_n}", callback_data=f"ready|{sid}")],
            [InlineKeyboardButton("🚀 START QUIZ", callback_data=f"startquiz|{sid}")]
        ])
        try:
            await query.edit_message_text(
                get_lobby_text(quiz, ready_n),
                parse_mode="Markdown",
                reply_markup=markup
            )
        except Exception:
            try:
                await query.edit_message_reply_markup(reply_markup=markup)
            except Exception:
                pass
        await query.answer(f"Ready! ({ready_n})")
        return

    if data.startswith("startquiz|"):
        sid = data.split("|", 1)[1]
        session = group_sessions.get(sid)
        if not session:
            await query.answer("Session not found.", show_alert=True)
            return
        if session.get("state") != "lobby":
            await query.answer("Quiz already started or closed.", show_alert=True)
            return
        # Owner, bot Admin, or group admin can start
        can_start = (
            uid == session.get("owner")
            or uid == ADMIN_ID
            or await is_group_admin(context, session["chat_id"], uid)
        )
        if not can_start:
            await query.answer("Only quiz owner / group admin can start.", show_alert=True)
            return
        await query.answer("Starting quiz…")
        await start_quiz_from_lobby(sid, context, query.message)
        return

    if data.startswith("sendgroup|"):
        parts = data.split("|")
        if len(parts) != 3:
            return
        quiz_id, gid = parts[1], parts[2]
        quiz, group = quizzes.get(quiz_id), saved_groups.get(gid)
        if not quiz or not group:
            await query.edit_message_text("❌ Quiz or group not found.")
            return
        if uid != ADMIN_ID and group.get("registered_by") != uid and str(quiz.get("owner")) != str(uid):
            await query.edit_message_text("❌ Not authorized for this group.")
            return
        if system_data.get("feat_quiz_admin_approval", True) and not quiz.get("approved", True) and uid != ADMIN_ID:
            await query.edit_message_text(
                "⏳ This quiz is *waiting for Admin approval*.\n"
                f"Once @{escape_markdown(ADMIN_USERNAME)} approves it, you can run it in groups.",
                parse_mode="Markdown"
            )
            return
        chat_id = int(gid)
        prepared = prepare_quiz_for_run(quiz)
        if not prepared:
            await query.edit_message_text("❌ This quiz has no valid questions (need ≥2 options each).")
            return
        if quiz.get("mode") == "direct":
            asyncio.create_task(send_direct_polls_task(chat_id, quiz_id, context))
            await query.edit_message_text(
                f"🚀 *Direct polls started*\n📢 {escape_markdown(group.get('title', gid))}",
                parse_mode="Markdown",
                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Quiz", callback_data=f"quizview|{quiz_id}")]])
            )
            return
        sid = f"s_{int(time.time() * 1000)}_{random.randint(100, 999)}"
        group_sessions[sid] = {
            "chat_id": chat_id,
            "quiz_id": quiz_id,
            "split_id": quiz.get("split_id"),
            "split_part": quiz.get("split_part"),
            "split_total": quiz.get("split_total"),
            "questions": prepared,
            "index": 0,
            "players": {},
            "answered": {},
            "running": False,
            "state": "lobby",
            "ready_users": [],
            "owner": uid,
            "timer": quiz.get("timer", 30),
            "mark_correct": quiz.get("mark_correct", 4),
            "mark_wrong": quiz.get("mark_wrong", -1),
            "question_start": 0,
            "sent_msgs": []
        }
        if quiz.get("split_id"):
            cfg = system_data.get("quiz_splits", {}).get(quiz["split_id"])
            if cfg:
                cfg["group_id"] = chat_id
        needs_save = True
        markup = InlineKeyboardMarkup([
            [InlineKeyboardButton("✅ I'M READY — 0", callback_data=f"ready|{sid}")],
            [InlineKeyboardButton("🚀 START QUIZ", callback_data=f"startquiz|{sid}")]
        ])
        try:
            msg = await context.bot.send_message(
                chat_id,
                get_lobby_text(quiz, 0),
                parse_mode="Markdown",
                reply_markup=markup
            )
            group_sessions[sid]["lobby_msg_id"] = msg.message_id
            group_sessions[sid]["sent_msgs"].append(msg.message_id)
        except Exception as e:
            logger.error("Group send error: %s", e)
            group_sessions.pop(sid, None)
            await query.edit_message_text(
                f"❌ *Cannot post in that group.*\n\n"
                f"Make sure:\n"
                f"1. Bot is *member* of the group\n"
                f"2. Bot can *send messages* & *polls*\n"
                f"3. Group is registered with /register\n\n"
                f"`{str(e)[:120]}`",
                parse_mode="Markdown"
            )
            return
        await query.edit_message_text(
            f"🚀 *Lobby opened in group!*\n\n"
            f"📢 {escape_markdown(group.get('title', gid))}\n"
            f"❓ {len(prepared)} questions ready\n\n"
            f"Players tap *I'M READY*, then owner/admin taps *START QUIZ*.",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🔙 Back to Quiz", callback_data=f"quizview|{quiz_id}")]
            ])
        )
        return

    if data.startswith("quizview|"):
        quiz_id = data.split("|", 1)[1]
        quiz = quizzes.get(quiz_id)
        if not quiz:
            await query.edit_message_text("❌ Quiz not found.")
            return
        if uid != ADMIN_ID and str(quiz.get("owner")) != str(uid):
            await query.edit_message_text("❌ This quiz doesn't belong to you.")
            return
        buttons = [
            [InlineKeyboardButton("📢 Share / Run in Group", callback_data=f"share|{quiz_id}")],
            [InlineKeyboardButton("⚙️ Edit Settings & Qs", callback_data=f"editquiz|{quiz_id}")],
            [InlineKeyboardButton("🗑️ Delete Quiz", callback_data=f"delquiz|{quiz_id}")],
            [InlineKeyboardButton("🔙 Back to My Quizzes", callback_data="myquizzes")]
        ]
        del_val = int(quiz.get("auto_delete", 0))
        del_str = "OFF" if del_val == 0 else f"{del_val // 60} mins"
        appr = quiz.get("approved", True)
        appr_txt = "✅ Approved" if appr else "⏳ Pending Admin approval"
        text = (
            f"📚 *{escape_markdown(quiz.get('subject', 'Uncategorized'))}*\n"
            f"📌 *{escape_markdown(quiz.get('topic', 'General'))}*\n\n"
            f"📝 Questions: *{len(quiz['questions'])}*\n"
            f"📊 Level: *{str(quiz.get('difficulty','mixed')).title()}* · Type: *{str(quiz.get('qtype','mixed')).title()}*\n"
            f"⏱️ Timer: *{quiz.get('timer', 30)}s*\n"
            f"🎯 Marking: *+{quiz.get('mark_correct', 4):g} / {quiz.get('mark_wrong', -1):g}*\n"
            f"🔀 Shuffle: {quiz.get('shuffle', 'none')} · Mode: {quiz.get('mode', 'live').title()}\n"
            f"🕘 Schedule: {quiz.get('schedule_time', 'Off')}\n"
            f"🗑️ Auto-Delete: {del_str}\n"
            f"📄 Quiz Report: *{'ON' if quiz.get('quiz_report_enabled', True) else 'OFF'}*\n"
            f"📚 Auto Question Bank: *{'ON' if quiz.get('question_bank_enabled', False) else 'OFF'}*\n"
            f"🔐 Status: *{appr_txt}*\n"
        )
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(buttons))
        return

    if data.startswith("miniappquiz|"):
        quiz_id = data.split("|", 1)[1]
        quiz = quizzes.get(quiz_id)
        if not quiz or (uid != ADMIN_ID and str(quiz.get("owner")) != str(uid)):
            await query.answer("Access denied.", show_alert=True)
            return
        safe_id = re.sub(r"[^A-Za-z0-9_-]", "_", quiz_id)
        section_labels = (
            ("mini_quiz", "Mini Quiz"),
            ("pyq", "PYQ"),
            ("test_series", "Test Series"),
            ("mock_test", "Mock Test"),
        )
        assigned = set()
        with connect_database() as db:
            for section, _label in section_labels:
                prefix = "quizstudio_" + safe_id + "_" + section + "_"
                if section in ("mini_quiz", "pyq"):
                    row = db.execute(
                        "SELECT 1 FROM practice_questions WHERE substr(question_id,1,?)=? LIMIT 1",
                        (len(prefix), prefix),
                    ).fetchone()
                else:
                    row = db.execute(
                        "SELECT 1 FROM mock_tests WHERE substr(test_id,1,?)=? AND status IN ('published','active','upcoming') LIMIT 1",
                        (len(prefix), prefix),
                    ).fetchone()
                if row:
                    assigned.add(section)
            # Recognize Test Series made by the older Mini App Test Series button.
            legacy = db.execute(
                "SELECT 1 FROM mock_tests WHERE test_id LIKE ? AND status IN ('published','active','upcoming') LIMIT 1",
                ("botquiz_" + quiz_id + "_s%",),
            ).fetchone()
            if legacy:
                assigned.add("test_series")
        quiz["miniapp_assignments"] = sorted(assigned)
        buttons = []
        for section, label in section_labels:
            is_added = section in assigned
            button_text = ("✅ Added · Remove from " if is_added else "➕ Add to ") + label
            buttons.append([InlineKeyboardButton(button_text, callback_data=f"miniappsection|{quiz_id}|{section}")])
        buttons.append([InlineKeyboardButton("🔙 Edit Quiz", callback_data=f"editquiz|{quiz_id}")])
        status_lines = [
            "📱 *Mini App Sections*",
            "",
            "Choose where this saved quiz should appear. Each section can be managed independently.",
            "",
        ]
        for section, label in section_labels:
            status_lines.append(("✅ " if section in assigned else "○ ") + label)
        await query.edit_message_text(
            "\n".join(status_lines),
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(buttons),
        )
        return

    if data.startswith("miniappsection|"):
        try:
            _, quiz_id, section = data.split("|", 2)
        except ValueError:
            await query.answer("Invalid Mini App section.", show_alert=True)
            return
        quiz = quizzes.get(quiz_id)
        allowed_sections = {"mini_quiz", "pyq", "test_series", "mock_test"}
        if section not in allowed_sections:
            await query.answer("Invalid Mini App section.", show_alert=True)
            return
        if not quiz or (uid != ADMIN_ID and str(quiz.get("owner")) != str(uid)):
            await query.answer("Access denied.", show_alert=True)
            return

        safe_id = re.sub(r"[^A-Za-z0-9_-]", "_", quiz_id)
        section_prefix = "quizstudio_" + safe_id + "_" + section + "_"
        now = str(int(time.time()))
        raw_questions = quiz.get("questions", [])
        label = {
            "mini_quiz": "Mini Quiz",
            "pyq": "PYQ",
            "test_series": "Test Series",
            "mock_test": "Mock Test",
        }[section]

        with connect_database() as db:
            if section in ("mini_quiz", "pyq"):
                active_row = db.execute(
                    "SELECT 1 FROM practice_questions WHERE substr(question_id,1,?)=? LIMIT 1",
                    (len(section_prefix), section_prefix),
                ).fetchone()
            else:
                active_row = db.execute(
                    "SELECT 1 FROM mock_tests WHERE substr(test_id,1,?)=? AND status IN ('published','active','upcoming') LIMIT 1",
                    (len(section_prefix), section_prefix),
                ).fetchone()
            if section == "test_series" and not active_row:
                active_row = db.execute(
                    "SELECT 1 FROM mock_tests WHERE test_id LIKE ? AND status IN ('published','active','upcoming') LIMIT 1",
                    ("botquiz_" + quiz_id + "_s%",),
                ).fetchone()
            is_enabled = not bool(active_row)

            if is_enabled and not raw_questions:
                await query.answer("This quiz has no questions to add.", show_alert=True)
                return

            if not is_enabled:
                if section in ("mini_quiz", "pyq"):
                    db.execute(
                        "DELETE FROM practice_questions WHERE substr(question_id,1,?)=?",
                        (len(section_prefix), section_prefix),
                    )
                else:
                    db.execute(
                        "UPDATE mock_tests SET status='archived',updated_at=? WHERE substr(test_id,1,?)=?",
                        (now, len(section_prefix), section_prefix),
                    )
                    if section == "test_series":
                        db.execute(
                            "UPDATE mock_tests SET status='archived',updated_at=? WHERE test_id LIKE ?",
                            (now, "botquiz_" + quiz_id + "_s%"),
                        )
            elif section in ("mini_quiz", "pyq"):
                db.execute(
                    "DELETE FROM practice_questions WHERE substr(question_id,1,?)=?",
                    (len(section_prefix), section_prefix),
                )
                topic = (
                    str(quiz.get("topic") or quiz.get("subject") or "Horticulture")[:80]
                    if section == "mini_quiz"
                    else ("PYQ · " + str(quiz.get("subject") or "Horticulture"))[:80]
                )
                exam = None
                if section == "pyq":
                    exam = str(quiz.get("exam") or "Previous Year Questions")[:40]
                year_value = quiz.get("year")
                year = int(year_value) if str(year_value or "").isdigit() and 1900 <= int(year_value) <= 2100 else None
                for index, question in enumerate(raw_questions, 1):
                    if not isinstance(question, dict):
                        continue
                    options = question.get("options") if isinstance(question.get("options"), list) else []
                    correct = question.get("correct", question.get("answer", question.get("answer_key")))
                    if isinstance(correct, str) and len(correct.strip()) == 1 and correct.strip().upper() in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
                        correct = ord(correct.strip().upper()) - 65
                    if isinstance(correct, list):
                        valid_correct = all(isinstance(value, int) and not isinstance(value, bool) and 0 <= value < len(options) for value in correct)
                    else:
                        valid_correct = isinstance(correct, int) and not isinstance(correct, bool) and 0 <= correct < len(options)
                    if not options or not valid_correct:
                        continue
                    item = dict(question)
                    item.update({
                        "question": str(question.get("question") or question.get("text") or ""),
                        "options": options,
                        "correct": correct,
                        "explanation": str(question.get("explanation") or ""),
                    })
                    db.execute(
                        "INSERT OR REPLACE INTO practice_questions(question_id,topic,exam,year,question_type,question_json,created_at,access_tier,is_golden) VALUES(?,?,?,?,?,?,?,?,?)",
                        (section_prefix + str(index), topic, exam, year, "mcq", json.dumps(item, ensure_ascii=False), now, "premium", 1 if question.get("is_golden") else 0),
                    )
            else:
                # Retire legacy Test Series rows so the new section-specific
                # records cannot appear twice in the Mini App.
                if section == "test_series":
                    db.execute(
                        "UPDATE mock_tests SET status='archived',updated_at=? WHERE test_id LIKE ?",
                        (now, "botquiz_" + quiz_id + "_s%"),
                    )
                db.execute(
                    "UPDATE mock_tests SET status='archived',updated_at=? WHERE substr(test_id,1,?)=?",
                    (now, len(section_prefix), section_prefix),
                )
                subject = str(quiz.get("subject") or "General Horticulture")
                category = subject if subject in ("Fruit Science", "Vegetable Science", "General Horticulture") else "General Horticulture"
                chunks = [raw_questions[i:i + 50] for i in range(0, len(raw_questions), 50)]
                marking_correct = float(quiz.get("mark_correct", 4) or 4)
                marking_wrong = abs(float(quiz.get("mark_wrong", -1) or 0))
                test_type = "test_series" if section == "test_series" else "full_mock"
                for batch_number, chunk in enumerate(chunks, 1):
                    mapped = []
                    for index, question in enumerate(chunk):
                        if not isinstance(question, dict):
                            continue
                        options = question.get("options") if isinstance(question.get("options"), list) else []
                        correct = question.get("correct", question.get("answer", question.get("answer_key", 0)))
                        if isinstance(correct, str) and len(correct.strip()) == 1 and correct.strip().upper() in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
                            correct = ord(correct.strip().upper()) - 65
                        if isinstance(correct, list):
                            valid_correct = all(isinstance(value, int) and not isinstance(value, bool) and 0 <= value < len(options) for value in correct)
                        else:
                            valid_correct = isinstance(correct, int) and not isinstance(correct, bool) and 0 <= correct < len(options)
                        if not options or not valid_correct:
                            continue
                        item = {
                            "id": str(question.get("id") or index),
                            "question": str(question.get("question") or question.get("text") or ""),
                            "options": options,
                            "correct": correct,
                            "explanation": str(question.get("explanation") or ""),
                        }
                        for field in ("matching_rows", "list1_title", "list2_title", "sequence_items", "sequence_direction", "photo", "photo_url", "image_url", "image", "source_question_id", "tag"):
                            if field in question:
                                item[field] = question[field]
                        mapped.append(item)
                    if not mapped:
                        continue
                    title_base = str(quiz.get("topic") or quiz.get("subject") or "Horticulture")
                    suffix = "Test Series" if section == "test_series" else "Mock Test"
                    test_id = section_prefix + "s" + str(batch_number)
                    test_data = {
                        "title": f"{title_base} · {suffix} · Set {batch_number}",
                        "questions": mapped,
                        "duration_minutes": 120,
                        "test_type": test_type,
                        "series_category": category,
                        "marking": {"correct": marking_correct, "incorrect": marking_wrong},
                        "source_quiz_id": quiz_id,
                        "source_section": section,
                        "is_locked": False,
                        "prime_only": True,
                        "access_tier": "premium",
                        "batch_number": batch_number,
                    }
                    db.execute(
                        "INSERT INTO mock_tests(test_id,status,data,created_at,updated_at) VALUES(?,?,?,?,?) ON CONFLICT(test_id) DO UPDATE SET status='published',data=excluded.data,updated_at=excluded.updated_at",
                        (test_id, "published", json.dumps(test_data, ensure_ascii=False), now, now),
                    )

            current = set(quiz.get("miniapp_assignments", []))
            if is_enabled:
                current.add(section)
            else:
                current.discard(section)
            quiz["miniapp_assignments"] = sorted(current)
            db.execute(
                "UPDATE quizzes SET data=? WHERE quiz_id=?",
                (json.dumps(quiz, ensure_ascii=False), quiz_id),
            )

        needs_save = True
        await query.answer(("Added to " if is_enabled else "Removed from ") + label)
        # CallbackQuery.data is read-only in python-telegram-bot. Refresh the
        # submenu directly instead of mutating the callback object and
        # recursively invoking callback_handler.
        section_labels = (
            ("mini_quiz", "Mini Quiz"),
            ("pyq", "PYQ"),
            ("test_series", "Test Series"),
            ("mock_test", "Mock Test"),
        )
        assigned = set(quiz.get("miniapp_assignments", []))
        buttons = []
        status_lines = [
            "📱 *Mini App Sections*",
            "",
            "Choose where this saved quiz should appear. Each section can be managed independently.",
            "",
        ]
        for section_key, section_label in section_labels:
            added = section_key in assigned
            status_lines.append(("✅ " if added else "○ ") + section_label)
            button_text = ("✅ Added · Remove from " if added else "➕ Add to ") + section_label
            buttons.append([InlineKeyboardButton(button_text, callback_data=f"miniappsection|{quiz_id}|{section_key}")])
        buttons.append([InlineKeyboardButton("🔙 Edit Quiz", callback_data=f"editquiz|{quiz_id}")])
        await query.edit_message_text(
            "\\n".join(status_lines),
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(buttons),
        )
        return

    if data.startswith("miniappact|"):
        _,quiz_id,action=data.split("|",2); quiz=quizzes.get(quiz_id)
        if not quiz or (uid!=ADMIN_ID and str(quiz.get("owner"))!=str(uid)):
            await query.answer("Access denied.",show_alert=True); return
        if action not in ("add","remove","lock","unlock","prime_on","prime_off"):
            await query.answer("Invalid action.",show_alert=True); return
        now=str(int(time.time()))
        with connect_database() as db:
            rows=db.execute("SELECT test_id,data FROM mock_tests WHERE test_id LIKE ?",("botquiz_"+quiz_id+"_s%",)).fetchall()
            if action=="add" and rows:
                db.execute("UPDATE mock_tests SET status='published',updated_at=? WHERE test_id LIKE ?",(now,"botquiz_"+quiz_id+"_s%"))
                for row in rows:
                    d=json.loads(row["data"] or "{}"); d["is_locked"]=False
                    db.execute("UPDATE mock_tests SET data=? WHERE test_id=?",(json.dumps(d,ensure_ascii=False),row["test_id"]))
            elif action=="add" and not rows:
                qs=quiz.get("questions",[]); subject=str(quiz.get("subject") or "General Horticulture")
                category=subject if subject in ("Fruit Science","Vegetable Science","General Horticulture") else "General Horticulture"
                for n in range(0,len(qs),10):
                    batch=[]
                    for ix,q in enumerate(qs[n:n+10]):
                        correct=q.get("correct",0)
                        if isinstance(correct,str) and len(correct)==1 and correct.upper() in "ABCD": correct=ord(correct.upper())-65
                        if not isinstance(correct,(int,list)): correct=0
                        batch.append({"id":str(n+ix),"question":str(q.get("question") or q.get("text") or ""),"options":q.get("options",[]),"correct":correct,"explanation":q.get("explanation","")})
                    if not batch: continue
                    tid="botquiz_"+quiz_id+"_s"+str(n//10+1)
                    data={"title":str(quiz.get("topic") or subject)+" · Set "+str(n//10+1),"questions":batch,"duration_minutes":120,"test_type":"test_series","series_category":category,"marking":{"correct":4,"incorrect":1},"source_quiz_id":quiz_id,"is_locked":False,"prime_only":True}
                    db.execute("INSERT INTO mock_tests(test_id,status,data,created_at,updated_at) VALUES(?,?,?,?,?) ON CONFLICT(test_id) DO UPDATE SET status='published',data=excluded.data,updated_at=excluded.updated_at",(tid,"published",json.dumps(data,ensure_ascii=False),now,now))
            elif action=="remove":
                db.execute("UPDATE mock_tests SET status='archived',updated_at=? WHERE test_id LIKE ?",(now,"botquiz_"+quiz_id+"_s%"))
            elif not rows:
                await query.answer("Add this quiz to Mini App first.",show_alert=True); return
            else:
                for row in rows:
                    d=json.loads(row["data"] or "{}")
                    if action=="lock": d["is_locked"]=True
                    elif action=="unlock": d["is_locked"]=False
                    elif action=="prime_on": d["prime_only"]=True
                    elif action=="prime_off": d["prime_only"]=False
                    db.execute("UPDATE mock_tests SET data=?,updated_at=? WHERE test_id=?",(json.dumps(d,ensure_ascii=False),now,row["test_id"]))
                if action=="unlock": db.execute("UPDATE mock_tests SET status='published',updated_at=? WHERE test_id LIKE ? AND status='archived'",(now,"botquiz_"+quiz_id+"_s%"))
        await query.edit_message_text("✅ Mini App quiz settings updated.",reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("📱 Open Mini App settings",callback_data=f"miniappquiz|{quiz_id}")],[InlineKeyboardButton("🔙 Edit Quiz",callback_data=f"editquiz|{quiz_id}")]])); return

    if data.startswith("eq_set_qbank_format|"):
        try:
            _, quiz_id, output_format = data.split("|", 2)
        except ValueError:
            await query.answer("Invalid Question Bank format.", show_alert=True)
            return
        quiz = quizzes.get(quiz_id)
        if not quiz or (uid != ADMIN_ID and str(quiz.get("owner")) != str(uid)):
            await query.answer("Access denied.", show_alert=True)
            return
        if output_format not in ("word", "pdf"):
            await query.answer("Choose MS Word or PDF.", show_alert=True)
            return
        quiz["question_bank_format"] = output_format
        needs_save = True
        await query.answer("Question Bank format set to " + ("MS Word" if output_format == "word" else "PDF"))
        query.data = f"editquiz|{quiz_id}"
        await callback_handler(update, context)
        return

    if data.startswith("eq_toggle_report|") or data.startswith("eq_toggle_qbank|"):
        quiz_id = data.split("|", 1)[1]
        quiz = quizzes.get(quiz_id)
        if not quiz or (uid != ADMIN_ID and str(quiz.get("owner")) != str(uid)):
            await query.answer("Access denied.", show_alert=True)
            return
        if data.startswith("eq_toggle_report|"):
            quiz["quiz_report_enabled"] = not quiz.get("quiz_report_enabled", True)
            state = "ON" if quiz["quiz_report_enabled"] else "OFF"
            await query.answer(f"Quiz Report {state}")
        else:
            quiz["question_bank_enabled"] = not quiz.get("question_bank_enabled", False)
            state = "ON" if quiz["question_bank_enabled"] else "OFF"
            await query.answer(f"Auto Question Bank {state}")
        needs_save = True
        query.data = f"editquiz|{quiz_id}"
        await callback_handler(update, context)
        return

    if data.startswith("editquiz|"):
        quiz_id = data.split("|", 1)[1]
        quiz = quizzes.get(quiz_id)
        if not quiz or (uid != ADMIN_ID and str(quiz.get("owner")) != str(uid)):
            await query.answer("❌ Access Denied.", show_alert=True)
            return
        buttons = [
            [InlineKeyboardButton("➕ Add Qs", callback_data=f"q_add|{quiz_id}"), InlineKeyboardButton("🎲 Random Qs", callback_data=f"eq_auto_rand|{quiz_id}")],
            [InlineKeyboardButton("🗑️ Delete Qs (Bulk)", callback_data=f"q_bulk|{quiz_id}"), InlineKeyboardButton("✏️ Specific Q", callback_data=f"eq_spec_q|{quiz_id}")],
            [InlineKeyboardButton("📖 View All Q/A", callback_data=f"eq_view_qs|{quiz_id}|0")],
            [InlineKeyboardButton("🏷 Question Tags", callback_data=f"eq_tags|{quiz_id}")],
            [InlineKeyboardButton("✏️ Category", callback_data=f"eq_menu_sub|{quiz_id}"), InlineKeyboardButton("✏️ Topic", callback_data=f"eq_menu_top|{quiz_id}")],
            [InlineKeyboardButton("⏱️ Timer", callback_data=f"eq_menu_timer|{quiz_id}"), InlineKeyboardButton("📊 Marking", callback_data=f"eq_menu_mark|{quiz_id}")],
            [InlineKeyboardButton("🔀 Shuffle", callback_data=f"eq_menu_shuf|{quiz_id}"), InlineKeyboardButton("🔄 Mode", callback_data=f"eq_menu_mode|{quiz_id}")],
            [InlineKeyboardButton("🕤 Schedule", callback_data=f"eq_menu_sch|{quiz_id}"), InlineKeyboardButton("🗑️ Auto-Delete", callback_data=f"eq_menu_autodel|{quiz_id}")],
            [InlineKeyboardButton("📱 Mini App Sections", callback_data=f"miniappquiz|{quiz_id}")],

            [InlineKeyboardButton("🏁 End Message", callback_data=f"eq_menu_end|{quiz_id}")],
            [InlineKeyboardButton(
                f"📄 Quiz Report: {'ON' if quiz.get('quiz_report_enabled', True) else 'OFF'}",
                callback_data=f"eq_toggle_report|{quiz_id}"
            )],
            [InlineKeyboardButton(
                f"📚 Auto Question Bank: {'ON' if quiz.get('question_bank_enabled', False) else 'OFF'}",
                callback_data=f"eq_toggle_qbank|{quiz_id}"
            )],
            [
                InlineKeyboardButton(
                    f"{'✅ ' if quiz.get('question_bank_format', 'word') == 'word' else ''}MS Word",
                    callback_data=f"eq_set_qbank_format|{quiz_id}|word"
                ),
                InlineKeyboardButton(
                    f"{'✅ ' if quiz.get('question_bank_format', 'word') == 'pdf' else ''}PDF",
                    callback_data=f"eq_set_qbank_format|{quiz_id}|pdf"
                ),
            ],
            [InlineKeyboardButton("📄 Download Word Question Bank", callback_data=f"eq_dl_word|{quiz_id}")],
            [InlineKeyboardButton("📕 Download PDF Question Bank", callback_data=f"eq_dl_pdf|{quiz_id}")],
            [InlineKeyboardButton("🔙 Back to Quiz", callback_data=f"quizview|{quiz_id}")]
        ]
        if uid == ADMIN_ID:
            buttons.insert(2, [InlineKeyboardButton("✂ Split Quiz", callback_data=f"split_choose|{quiz_id}")])
        auto_del_val = int(quiz.get('auto_delete', 0))
        auto_del_str = 'OFF' if auto_del_val == 0 else f"{auto_del_val // 60} mins"
        await query.edit_message_text(
            f"⚙️ *Edit Quiz*\n\n"
            f"📖 Category: *{escape_markdown(quiz.get('subject', 'Uncategorized'))}*\n"
            f"📌 Topic: *{escape_markdown(quiz.get('topic', 'General'))}*\n\n"
            f"📝 Total Qs: {len(quiz['questions'])}\n"
            f"⏱️ Timer: {quiz.get('timer', 30)}s\n"
            f"📊 Marking: +{quiz.get('mark_correct', 4):g} / {quiz.get('mark_wrong', -1):g}\n"
            f"🔀 Shuffle: {quiz.get('shuffle', 'none')}\n"
            f"🔄 Mode: {quiz.get('mode', 'live').title()}\n"
            f"🕤 Schedule: {quiz.get('schedule_time', 'Off')}\n"
            f"🗑️ Auto-Delete: {auto_del_str}\n"
            f"📄 Quiz Report: {'ON' if quiz.get('quiz_report_enabled', True) else 'OFF'}\n"
            f"📚 Auto Question Bank: {'ON' if quiz.get('question_bank_enabled', False) else 'OFF'}\n"
            f"📄 Question Bank Format: {'MS Word' if quiz.get('question_bank_format', 'word') == 'word' else 'PDF'}\n\n"
            "When Auto Question Bank is ON, MS Word is combined with the Quiz Report when that report is ON; PDF is sent as a separate file.",
            parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(buttons)
        )
        return

    if data.startswith("eq_move_q|"):
        try:
            _,quiz_id,index,delta=data.split("|",3)
            idx=int(index); step=int(delta)
        except Exception:
            await query.answer("Invalid question position.",show_alert=True); return
        quiz=quizzes.get(quiz_id)
        if not quiz or (uid!=ADMIN_ID and str(quiz.get("owner"))!=str(uid)): return
        questions=quiz.get("questions",[])
        target=idx+step
        if idx<0 or idx>=len(questions) or target<0 or target>=len(questions): return
        moved=questions.pop(idx); questions.insert(target,moved)
        quiz["questions"]=questions
        needs_save=True
        await query.edit_message_text(
            "✅ Question order saved. Open the refreshed list to confirm the new numbering.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("📖 Refresh Question List",callback_data=f"eq_view_qs|{quiz_id}|{target//5}")],
                [InlineKeyboardButton("🔙 Edit Quiz",callback_data=f"editquiz|{quiz_id}")]
            ])
        )
        return

    if data.startswith("eq_view_qs|"):
        parts=data.split("|"); quiz_id=parts[1]; page=max(0,int(parts[2] or 0)) if len(parts)>2 else 0
        quiz=quizzes.get(quiz_id)
        if not quiz or (uid!=ADMIN_ID and str(quiz.get("owner"))!=str(uid)): return
        questions=quiz.get("questions",[]); per_page=5; pages=max(1,(len(questions)+per_page-1)//per_page); page=min(page,pages-1)
        lines=[f"📖 *Question Bank · {page+1}/{pages}*",""]
        buttons=[]
        for idx,q in enumerate(questions[page*per_page:(page+1)*per_page],page*per_page):
            options=q.get("options",[]); correct=q.get("correct",q.get("answer"))
            if isinstance(correct,int): answer=chr(65+correct) if 0<=correct<len(options) else "Not set"
            elif isinstance(correct,list): answer=", ".join(chr(65+x) for x in correct if isinstance(x,int) and 0<=x<len(options)) or "Not set"
            else: answer=str(correct or "Not set")
            lines.append(f"*Q{idx+1}.* {escape_markdown(str(q.get('question',''))[:700])}")
            for oi,opt in enumerate(options):
                lines.append(f"{chr(65+oi)}. {escape_markdown(str(opt)[:250])}")
            lines.append(f"✅ *Answer:* {escape_markdown(answer)}")
            if q.get("explanation"): lines.append(f"💡 *Explanation:* {escape_markdown(str(q.get('explanation'))[:700])}")
            if q.get("source_question_id"): lines.append(f"🆔 *Question ID:* {escape_markdown(str(q.get('source_question_id')))}")
            if q.get("book_tag"): lines.append(f"📚 *Book:* {escape_markdown(str(q.get('book_tag')))}")
            if q.get("book_author"): lines.append(f"✍️ *Author:* {escape_markdown(str(q.get('book_author')))}")
            if q.get("book_edition"): lines.append(f"📕 *Edition:* {escape_markdown(str(q.get('book_edition')))}")
            if q.get("chapter_tag"): lines.append(f"📖 *Chapter:* {escape_markdown(str(q.get('chapter_tag')))}")
            if q.get("source_tag"): lines.append(f"🏷️ *Source:* {escape_markdown(str(q.get('source_tag')))}")
            lines.append("")
            buttons.append([InlineKeyboardButton("⬆️",callback_data=f"eq_move_q|{quiz_id}|{idx}|-1"),InlineKeyboardButton("⬇️",callback_data=f"eq_move_q|{quiz_id}|{idx}|1"),InlineKeyboardButton(f"✏️ Edit Q{idx+1}",callback_data=f"eq_edit_q|{quiz_id}|{idx}")])
        nav=[]
        if page>0: nav.append(InlineKeyboardButton("⬅️ Previous",callback_data=f"eq_view_qs|{quiz_id}|{page-1}"))
        if page<pages-1: nav.append(InlineKeyboardButton("Next ➡️",callback_data=f"eq_view_qs|{quiz_id}|{page+1}"))
        if nav: buttons.append(nav)
        buttons.append([InlineKeyboardButton("🔙 Edit Quiz",callback_data=f"editquiz|{quiz_id}")])
        await query.edit_message_text("\\n".join(lines)[:3900],parse_mode="Markdown",reply_markup=InlineKeyboardMarkup(buttons))
        return

    if data.startswith("eq_edit_q|"):
        _,quiz_id,index=data.split("|",2); quiz=quizzes.get(quiz_id)
        if not quiz or (uid!=ADMIN_ID and str(quiz.get("owner"))!=str(uid)): return
        idx=int(index)
        if idx<0 or idx>=len(quiz.get("questions",[])): return
        creation[uid]={"mode":"wait_eq_text","qid":quiz_id,"edit_idx":idx}
        q=quiz["questions"][idx]
        await query.edit_message_text(
            f"✏️ *Edit Q{idx+1}*\\n\\nCurrent question: {escape_markdown(str(q.get('question',''))[:500])}\\n\\nSend the complete corrected question, options, answer and explanation.",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Cancel",callback_data=f"editquiz|{quiz_id}")]])
        )
        return

    # remaining edit helpers (eq_*, q_*, delquiz, share) – kept functional
    if data.startswith("eq_auto_rand|"):
        quiz_id = data.split("|", 1)[1]
        buttons = [
            [InlineKeyboardButton("🔄 Reset & Replace All", callback_data=f"eq_ar_mode|{quiz_id}|replace")],
            [InlineKeyboardButton("➕ Append to Existing", callback_data=f"eq_ar_mode|{quiz_id}|append")],
            [InlineKeyboardButton("🔙 Cancel", callback_data=f"editquiz|{quiz_id}")]
        ]
        await query.edit_message_text("🎲 *Add Random Questions*\n\nReplace or Append?", parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(buttons))
        return

    if data.startswith("eq_ar_mode|"):
        _, quiz_id, rand_mode = data.split("|")
        creation[uid] = {"mode": "wait_auto_rand_count", "qid": quiz_id, "rand_mode": rand_mode}
        await query.edit_message_text("🎲 Send number of random questions to pull:", parse_mode="Markdown",
                                      reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Cancel", callback_data=f"editquiz|{quiz_id}")]]))
        return

    if data.startswith("eq_dl_word|") or data.startswith("eq_dl_pdf|"):
        fmt="word" if data.startswith("eq_dl_word|") else "pdf"
        quiz_id=data.split("|",1)[1]; quiz=quizzes.get(quiz_id)
        if not quiz or (uid!=ADMIN_ID and str(quiz.get("owner"))!=str(uid)): return
        buttons=[[InlineKeyboardButton("📩 Private Chat",callback_data=f"eq_export_target|{quiz_id}|{fmt}|private")]]
        if uid==ADMIN_ID and CHANNEL_USERNAME:
            buttons.append([InlineKeyboardButton("📢 Horticulture Master Channel",callback_data=f"eq_export_target|{quiz_id}|{fmt}|channel")])
        for gid,info in saved_groups.items():
            if uid==ADMIN_ID or info.get("registered_by")==uid:
                buttons.append([InlineKeyboardButton("👥 "+str(info.get("title",gid))[:28],callback_data=f"eq_export_target|{quiz_id}|{fmt}|{gid}")])
        buttons.append([InlineKeyboardButton("🔙 Back",callback_data=f"editquiz|{quiz_id}")])
        await query.edit_message_text("Choose where to send the "+("MS Word" if fmt=="word" else "PDF")+" question bank:",reply_markup=InlineKeyboardMarkup(buttons))
        return

    if data.startswith("eq_export_target|"):
        _,quiz_id,fmt,target=data.split("|",3); quiz=quizzes.get(quiz_id)
        if not quiz or (uid!=ADMIN_ID and str(quiz.get("owner"))!=str(uid)): return
        if target=="private": destination=query.message.chat_id
        elif target=="channel":
            if uid!=ADMIN_ID or not CHANNEL_USERNAME: await query.answer("Channel export is not available.",show_alert=True); return
            destination=CHANNEL_USERNAME
        else:
            if target not in saved_groups or (uid!=ADMIN_ID and saved_groups[target].get("registered_by")!=uid):
                await query.answer("Group not available.",show_alert=True); return
            destination=int(target)
        if fmt=="word": asyncio.create_task(generate_word_doc(quiz,context,destination))
        else: asyncio.create_task(generate_pdf_question_bank(quiz,context,destination))
        await query.answer("Export queued.")
        return

    if data.startswith("eq_menu_timer|"):
        quiz_id = data.split("|", 1)[1]
        buttons = [
            [InlineKeyboardButton("20 sec", callback_data=f"eq_val_timer|{quiz_id}|20"), InlineKeyboardButton("30 sec", callback_data=f"eq_val_timer|{quiz_id}|30")],
            [InlineKeyboardButton("40 sec", callback_data=f"eq_val_timer|{quiz_id}|40"), InlineKeyboardButton("45 sec", callback_data=f"eq_val_timer|{quiz_id}|45")],
            [InlineKeyboardButton("60 sec", callback_data=f"eq_val_timer|{quiz_id}|60"), InlineKeyboardButton("✏️ Custom", callback_data=f"eq_val_timer|{quiz_id}|custom")],
            [InlineKeyboardButton("🔙 Cancel", callback_data=f"editquiz|{quiz_id}")]
        ]
        await query.edit_message_text("⏱️ *Select New Timer:*", parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(buttons))
        return

    if data.startswith("eq_menu_mark|"):
        quiz_id = data.split("|", 1)[1]
        buttons = [
            [InlineKeyboardButton("➕4 / ➖1", callback_data=f"eq_val_mark|{quiz_id}|4|-1")],
            [InlineKeyboardButton("➕1 / ➖0.25", callback_data=f"eq_val_mark|{quiz_id}|1|-0.25")],
            [InlineKeyboardButton("➕1 / 0", callback_data=f"eq_val_mark|{quiz_id}|1|0")],
            [InlineKeyboardButton("🔙 Cancel", callback_data=f"editquiz|{quiz_id}")]
        ]
        await query.edit_message_text("📊 *Select New Marking:*", parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(buttons))
        return

    if data.startswith("eq_menu_shuf|"):
        quiz_id = data.split("|", 1)[1]
        buttons = [
            [InlineKeyboardButton("❌ No Shuffle", callback_data=f"eq_val_shuf|{quiz_id}|none")],
            [InlineKeyboardButton("🔀 Questions", callback_data=f"eq_val_shuf|{quiz_id}|questions")],
            [InlineKeyboardButton("🔀 Answers", callback_data=f"eq_val_shuf|{quiz_id}|answers")],
            [InlineKeyboardButton("🔀 All", callback_data=f"eq_val_shuf|{quiz_id}|all")],
            [InlineKeyboardButton("🔙 Cancel", callback_data=f"editquiz|{quiz_id}")]
        ]
        await query.edit_message_text("🔀 *Select Shuffle:*", parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(buttons))
        return

    if data.startswith("eq_menu_mode|"):
        quiz_id = data.split("|", 1)[1]
        buttons = [
            [InlineKeyboardButton("🏆 Live Quiz", callback_data=f"eq_val_mode|{quiz_id}|live")],
            [InlineKeyboardButton("📝 Direct Polls", callback_data=f"eq_val_mode|{quiz_id}|direct")],
            [InlineKeyboardButton("🔙 Cancel", callback_data=f"editquiz|{quiz_id}")]
        ]
        await query.edit_message_text("🔄 *Select Mode:*", parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(buttons))
        return

    if data.startswith("eq_menu_autodel|"):
        quiz_id = data.split("|", 1)[1]
        buttons = [
            [InlineKeyboardButton("1 min", callback_data=f"eq_val_autodel|{quiz_id}|60")],
            [InlineKeyboardButton("5 min", callback_data=f"eq_val_autodel|{quiz_id}|300")],
            [InlineKeyboardButton("15 min", callback_data=f"eq_val_autodel|{quiz_id}|900")],
            [InlineKeyboardButton("30 min", callback_data=f"eq_val_autodel|{quiz_id}|1800")],
            [InlineKeyboardButton("50 min", callback_data=f"eq_val_autodel|{quiz_id}|3000")],
            [InlineKeyboardButton("120 min", callback_data=f"eq_val_autodel|{quiz_id}|7200")],
            [InlineKeyboardButton("❌ OFF", callback_data=f"eq_val_autodel|{quiz_id}|0")],
            [InlineKeyboardButton("🔙 Cancel", callback_data=f"editquiz|{quiz_id}")]
        ]
        await query.edit_message_text("🗑️ *Auto-Delete Time:*", parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(buttons))
        return

    if data.startswith("eq_menu_sub|"):
        quiz_id = data.split("|", 1)[1]
        creation[uid] = {"mode": "eq_spec_sub", "qid": quiz_id}
        await query.edit_message_text("📝 Send new *Category*:", parse_mode="Markdown",
                                      reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Cancel", callback_data=f"editquiz|{quiz_id}")]]))
        return

    if data.startswith("eq_menu_top|"):
        quiz_id = data.split("|", 1)[1]
        creation[uid] = {"mode": "eq_spec_top", "qid": quiz_id}
        await query.edit_message_text("📌 Send new *Topic*:", parse_mode="Markdown",
                                      reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Cancel", callback_data=f"editquiz|{quiz_id}")]]))
        return

    if data.startswith("eq_menu_sch|"):
        quiz_id = data.split("|", 1)[1]
        creation[uid] = {"mode": "eq_spec_sch", "qid": quiz_id}
        await query.edit_message_text("🕤 Send new schedule time or `Off`:", parse_mode="Markdown",
                                      reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Cancel", callback_data=f"editquiz|{quiz_id}")]]))
        return

    if data.startswith("eq_menu_end|"):
        quiz_id = data.split("|", 1)[1]
        creation[uid] = {"mode": "eq_spec_end", "qid": quiz_id}
        await query.edit_message_text("🏁 Send new End Message (or `Skip`):", parse_mode="Markdown",
                                      reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Cancel", callback_data=f"editquiz|{quiz_id}")]]))
        return

    if data.startswith("eq_val_timer|"):
        _, quiz_id, val = data.split("|")
        if val == "custom":
            creation[uid] = {"mode": "eq_wait_custom_timer", "qid": quiz_id}
            await query.edit_message_text("✏️ Send custom timer in seconds:", parse_mode="Markdown",
                                          reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Cancel", callback_data=f"editquiz|{quiz_id}")]]))
            return
        if quiz_id in quizzes:
            quizzes[quiz_id]["timer"] = int(val)
            needs_save = True
        await query.answer("✅ Timer Updated!")
        query.data = f"editquiz|{quiz_id}"
        await callback_handler(update, context)
        return

    if data.startswith("eq_val_mark|"):
        _, quiz_id, c, w = data.split("|")
        if quiz_id in quizzes:
            quizzes[quiz_id]["mark_correct"] = float(c)
            quizzes[quiz_id]["mark_wrong"] = float(w)
            needs_save = True
        await query.answer("✅ Marking Updated!")
        query.data = f"editquiz|{quiz_id}"
        await callback_handler(update, context)
        return

    if data.startswith("eq_val_shuf|"):
        _, quiz_id, val = data.split("|")
        if quiz_id in quizzes:
            quizzes[quiz_id]["shuffle"] = val
            needs_save = True
        await query.answer("✅ Shuffle Updated!")
        query.data = f"editquiz|{quiz_id}"
        await callback_handler(update, context)
        return

    if data.startswith("eq_val_mode|"):
        _, quiz_id, val = data.split("|")
        if quiz_id in quizzes:
            quizzes[quiz_id]["mode"] = val
            needs_save = True
        await query.answer("✅ Mode Updated!")
        query.data = f"editquiz|{quiz_id}"
        await callback_handler(update, context)
        return

    if data.startswith("eq_val_autodel|"):
        _, quiz_id, val = data.split("|")
        if quiz_id in quizzes:
            quizzes[quiz_id]["auto_delete"] = int(val)
            needs_save = True
        await query.answer("✅ Auto-Delete Updated!")
        query.data = f"editquiz|{quiz_id}"
        await callback_handler(update, context)
        return

    if data.startswith("eq_spec_q|"):
        quiz_id = data.split("|", 1)[1]
        quiz = quizzes.get(quiz_id)
        if not quiz:
            return
        creation[uid] = {"mode": "wait_eq_num", "qid": quiz_id}
        await query.edit_message_text(
            f"✏️ *Edit Specific Question*\n\nThis quiz has {len(quiz['questions'])} questions.\nSend the question number (e.g. 5):",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Cancel", callback_data=f"editquiz|{quiz_id}")]])
        )
        return

    if data.startswith("q_bulk|"):
        quiz_id = data.split("|", 1)[1]
        quiz = quizzes.get(quiz_id)
        if not quiz or (uid != ADMIN_ID and str(quiz.get("owner")) != str(uid)):
            return
        creation[uid] = {"mode": "bulk_rem_q", "qid": quiz_id}
        await query.edit_message_text(
            "🗑️ *Bulk Delete*\n\nSend numbers: `1, 4, 5` or `2-6`",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Cancel", callback_data=f"editquiz|{quiz_id}")]])
        )
        return

    if data.startswith("q_add|"):
        quiz_id = data.split("|", 1)[1]
        quiz = quizzes.get(quiz_id)
        if not quiz or (uid != ADMIN_ID and str(quiz.get("owner")) != str(uid)):
            return
        creation[uid] = {"mode": "append_q", "qid": quiz_id}
        await query.edit_message_text(
            "⚡ Send questions or upload TXT, CSV, PDF, or DOCX. Include at least two labeled options; Answer, Explanation, Tag, and image are optional. They will be added to this quiz.",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Cancel", callback_data=f"editquiz|{quiz_id}")]])
        )
        return

    if data.startswith("delquiz|"):
        quiz_id = data.split("|", 1)[1]
        await query.edit_message_text(
            "⚠️ *ARE YOU SURE?*\n\nPermanently delete this quiz?",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("✅ Yes, Delete", callback_data=f"confirmdel|{quiz_id}")],
                [InlineKeyboardButton("❌ Cancel", callback_data=f"quizview|{quiz_id}")]
            ])
        )
        return

    if data.startswith("confirmdel|"):
        quiz_id = data.split("|", 1)[1]
        quiz = quizzes.get(quiz_id)
        if not quiz or (uid != ADMIN_ID and str(quiz.get("owner")) != str(uid)):
            return
        quizzes.pop(quiz_id, None)
        needs_save = True
        await query.edit_message_text("🗑️ *Quiz Deleted.*", parse_mode="Markdown",
                                      reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 My Quizzes", callback_data="myquizzes")]]))
        return

    if data.startswith("share|"):
        if not system_data.get("feat_share_groups", True):
            await query.answer("Share to groups is disabled by Admin.", show_alert=True)
            return
        quiz_id = data.split("|", 1)[1]
        # Only share QUIZ lobby to groups — never share the bot itself
        buttons = [[InlineKeyboardButton(
            f"📢 Run quiz in {info.get('title', gid)[:22]}",
            callback_data=f"sendgroup|{quiz_id}|{gid}"
        )] for gid, info in saved_groups.items() if uid == ADMIN_ID or info.get("registered_by") == uid]
        buttons.append([InlineKeyboardButton("🔙 Back", callback_data=f"quizview|{quiz_id}")])
        if len(buttons) == 1:
            await query.edit_message_text(
                "❌ No registered groups.\nUse /register inside a group (bot already added there)."
            )
        else:
            await query.edit_message_text(
                "📢 *Run this QUIZ in a group*\n\n"
                "Only the *quiz lobby* is posted in the group.\n"
                "Bot is *not* shared / promoted.",
                parse_mode="Markdown",
                reply_markup=InlineKeyboardMarkup(buttons)
            )
        return

async def error_handler(update, context):
    if isinstance(context.error, BadRequest) and "Message is not modified" in str(context.error):
        return
    logger.error("BOT ERROR: %r", context.error)

# =========================================================
# BOT ADDED TO GROUP / CHANNEL → NOTIFY ADMIN
# =========================================================

async def my_chat_member_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Track bot additions/removals and preserve the last-known chat title and ID."""
    global needs_save
    result: ChatMemberUpdated = update.my_chat_member
    if not result:
        return
    chat = result.chat
    old = result.old_chat_member
    new = result.new_chat_member
    gid = str(chat.id)
    saved = saved_groups.setdefault(gid, {})
    title = str(chat.title or saved.get("title") or "")
    if not title or title == "Unknown":
        try:
            refreshed = await context.bot.get_chat(chat.id)
            title = str(getattr(refreshed, "title", "") or title)
        except Exception:
            pass
    title = title or "Unknown"
    actor = result.from_user
    actor_name = str(getattr(actor, "full_name", "") or "Unknown")
    actor_id = str(getattr(actor, "id", "") or "")
    status_time = int(time.time())
    if new.status in (ChatMember.MEMBER, ChatMember.ADMINISTRATOR) and old.status in (ChatMember.LEFT, ChatMember.BANNED):
        saved.update({
            "title": title, "type": chat.type, "bot_status": "active",
            "last_bot_status_at": status_time, "added_by": actor_id,
            "added_by_name": actor_name,
        })
        needs_save = True
        try:
            await context.bot.send_message(
                ADMIN_ID,
                f"🔔 *BOT ADDED TO {'CHANNEL' if chat.type == 'channel' else 'GROUP'}*\n\n"
                f"📢 Title: {escape_markdown(title)}\n"
                f"🆔 Chat ID: `{chat.id}`\n"
                f"👤 Type: {chat.type}\n"
                f"👤 Added by: {escape_markdown(actor_name)} (`{actor_id}`)",
                parse_mode="Markdown"
            )
        except Exception:
            pass
        if system_data.get("feat_group_welcome", True) and chat.type in ("group", "supergroup"):
            try:
                await context.bot.send_message(chat.id, system_data.get("group_welcome_text", "Welcome!"))
                await send_effect(context, chat.id, "welcome")
            except Exception:
                pass
        if chat.type == "channel" and system_data.get("channel_welcome_text"):
            try:
                await context.bot.send_message(chat.id, system_data["channel_welcome_text"])
            except Exception:
                pass
    elif new.status in (ChatMember.LEFT, ChatMember.BANNED) and old.status in (ChatMember.MEMBER, ChatMember.ADMINISTRATOR):
        saved.update({
            "title": title, "type": chat.type, "bot_status": "removed",
            "last_bot_status_at": status_time, "removed_by": actor_id,
            "removed_by_name": actor_name,
        })
        needs_save = True
        try:
            await context.bot.send_message(
                ADMIN_ID,
                f"⚠️ *BOT REMOVED FROM {'CHANNEL' if chat.type == 'channel' else 'GROUP'}*\n\n"
                f"📢 {escape_markdown(title)}\n"
                f"🆔 Chat ID: `{chat.id}`\n"
                f"👤 Action by: {escape_markdown(actor_name)} (`{actor_id}`)\n\n"
                f"Use *Admin Control → Group & Member ID Lookup* to search this ID.",
                parse_mode="Markdown"
            )
        except Exception:
            pass

# =========================================================
# SCHEDULER
# =========================================================

async def schedule_checker(app: Application):
    while True:
        await asyncio.sleep(2)
        try:
            now_ist = datetime.datetime.now(IST_TZ)
            curr_time_str = now_ist.strftime("%I:%M %p").upper()
            curr_full_str = now_ist.strftime("%d/%m/%Y %I:%M %p").upper()
            for sid, session in list(group_sessions.items()):
                if session.get("state") == "lobby" and not session.get("running"):
                    quiz = quizzes.get(session.get("quiz_id"))
                    if not quiz:
                        continue
                    stime = str(quiz.get("schedule_time", "Off")).upper()
                    if curr_time_str == stime or curr_full_str == stime:
                        logger.info(f"Triggering scheduled quiz {sid}")
                        await start_quiz_from_lobby(sid, app, None)
            pending_splits = system_data.setdefault("pending_split_runs", [])
            for job in list(pending_splits):
                if float(job.get("due_at", 0)) > time.time():
                    continue
                cfg = system_data.get("quiz_splits", {}).get(job.get("split_id"))
                if not cfg or not cfg.get("active", True):
                    pending_splits.remove(job); needs_save = True; continue
                part_number = int(job.get("part_number", 0))
                part_ids = cfg.get("part_ids", [])
                if part_number >= len(part_ids):
                    pending_splits.remove(job); needs_save = True; continue
                already_running = any(s.get("split_id") == job.get("split_id") and s.get("split_part") == part_number + 1 and s.get("chat_id") == job.get("chat_id") for s in group_sessions.values())
                if already_running:
                    pending_splits.remove(job); needs_save = True; continue
                part_id = part_ids[part_number]
                part_quiz = quizzes.get(part_id)
                if not part_quiz:
                    pending_splits.remove(job); needs_save = True; continue
                chat_id = int(job["chat_id"])
                sid = f"split_{job['split_id']}_{part_number+1}_{int(time.time())}"
                group_sessions[sid] = {"chat_id": chat_id, "quiz_id": part_id,
                    "split_id": job["split_id"], "split_part": part_number+1, "split_total": len(part_ids),
                    "questions": prepare_quiz_for_run(part_quiz), "index": 0, "players": {}, "answered": {},
                    "running": False, "state": "lobby", "ready_users": [], "owner": part_quiz.get("owner", ADMIN_ID),
                    "timer": part_quiz.get("timer", 30), "mark_correct": part_quiz.get("mark_correct", 4),
                    "mark_wrong": part_quiz.get("mark_wrong", -1), "question_start": 0, "sent_msgs": []}
                try:
                    msg = await app.bot.send_message(chat_id, f"🎯 Split Part {part_number+1}/{len(part_ids)} is starting now.\nQuestions {cfg['ranges'][part_number][0]}–{cfg['ranges'][part_number][1]}\n\n" + get_lobby_text(part_quiz, 0), parse_mode="Markdown")
                    group_sessions[sid]["lobby_msg_id"] = msg.message_id
                    group_sessions[sid]["sent_msgs"].append(msg.message_id)
                    pending_splits.remove(job)
                    needs_save = True
                    await start_quiz_from_lobby(sid, app, msg)
                except Exception as exc:
                    group_sessions.pop(sid, None)
                    job["due_at"] = time.time() + 60
                    logger.error("Split part launch failed; retrying in 60 seconds: %s", exc)
            to_remove_auto = []
            if "auto_schedules" not in system_data:
                system_data["auto_schedules"] = []
            for i, sched in enumerate(system_data["auto_schedules"]):
                stime = sched.get("trigger_time", "").upper()
                if curr_time_str == stime or curr_full_str == stime:
                    logger.info(f"Triggering Auto-Schedule for Group {sched['group_id']}")
                    quiz_id = sched["quiz_id"]
                    quiz = quizzes.get(quiz_id)
                    chat_id = int(sched["group_id"])
                    if quiz and str(chat_id) in saved_groups:
                        sid = f"s_{int(time.time() * 1000)}_{random.randint(100, 999)}"
                        group_sessions[sid] = {
                            "chat_id": chat_id, "quiz_id": quiz_id,
                            "questions": prepare_quiz_for_run(quiz),
                            "index": 0, "players": {}, "answered": {},
                            "running": False, "state": "lobby", "ready_users": [],
                            "owner": sched["owner"], "timer": quiz.get("timer", 30),
                            "mark_correct": quiz.get("mark_correct", 4),
                            "mark_wrong": quiz.get("mark_wrong", -1), "question_start": 0
                        }
                        try:
                            msg = await app.bot.send_message(chat_id, get_lobby_text(quiz, 0), parse_mode="Markdown")
                            group_sessions[sid]["lobby_msg_id"] = msg.message_id
                            await start_quiz_from_lobby(sid, app, None)
                        except Exception as e:
                            logger.error(f"Failed to auto-start: {e}")
                    to_remove_auto.append(i)
            for i in reversed(to_remove_auto):
                system_data["auto_schedules"].pop(i)
                needs_save = True
        except asyncio.CancelledError:
            break
        except Exception as e:
            logger.error(f"Schedule checker error: {e}")

# =========================================================
# MAIN
# =========================================================


async def precheckout_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.pre_checkout_query
    await query.answer(ok=True)

async def successful_payment_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle Telegram Stars payment for Prime."""
    global needs_save
    payment = update.message.successful_payment
    uid = update.effective_user.id
    payload = payment.invoice_payload or ""
    if payload.startswith("prime_"):
        uid_str = str(uid)
        ensure_user(uid, update.effective_user.full_name, update.effective_user.username)
        premium_members[uid_str] = {
            "name": update.effective_user.full_name,
            "date": datetime.datetime.now(IST_TZ).strftime("%d-%m-%Y"),
            "mobile": "Stars",
            "uid": uid,
            "status": "active",
            "via": "stars",
            "stars_paid": payment.total_amount
        }
        if uid not in approved_users:
            approved_users.append(uid)
        u = ensure_user(uid, update.effective_user.full_name, update.effective_user.username)
        u["stars_prime"] = True
        u["is_premium"] = True
        needs_save = True
        await update.message.reply_text(
            f"🟢 *Payment successful!*\n\n"
            f"You paid *{payment.total_amount} Stars*.\n"
            f"⭐ *Prime Membership* activated for 1 month.\n\n"
            f"Send /start to open full menu.",
            parse_mode="Markdown"
        )
        await send_effect(context, uid, "prime")
        try:
            await context.bot.send_message(
                ADMIN_ID,
                f"⭐ *Stars payment received*\n👤 {clean_markdown_name(update.effective_user.full_name)} (`{uid}`)\n💰 {payment.total_amount} Stars",
                parse_mode="Markdown"
            )
        except Exception:
            pass

"""Small Telegram Mini App backend for v33. Uses Telegram initData on every API call."""
import hashlib
import hmac
import base64
import json
import os
import sqlite3
import time
import uuid
import urllib.request
from http.server import BaseHTTPRequestHandler
from urllib.parse import parse_qsl, parse_qs, urlparse


def validate_init_data(raw, bot_token, max_age=86400):
    if not raw or not bot_token:
        return None
    fields = dict(parse_qsl(raw, keep_blank_values=True))
    supplied = fields.pop("hash", "")
    check = "\n".join(f"{key}={value}" for key, value in sorted(fields.items()))
    secret = hmac.new(b"WebAppData", bot_token.encode(), hashlib.sha256).digest()
    expected = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(supplied, expected):
        return None
    try:
        if abs(int(time.time()) - int(fields.get("auth_date", "0"))) > max_age:
            return None
        return json.loads(fields["user"])
    except (ValueError, KeyError, json.JSONDecodeError):
        return None



def _parse_practice_question_text(raw_text):
    """Shared robust parser for numbered PDF, Word and manual question layouts."""
    return parse_question_text(raw_text, deduplicate=False).get("questions", [])



ICAR_PYQ_DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "icar_phd_jrf_srf")
_ICAR_PYQ_CATALOG_CACHE = None
_ICAR_PYQ_TEST_CACHE = {}
_ICAR_PYQ_MATCHING_OVERRIDES_CACHE = None


def load_icar_pyq_matching_overrides():
    """Read corrected List-I/List-II rows from the version-controlled GitHub question bank."""
    global _ICAR_PYQ_MATCHING_OVERRIDES_CACHE
    if _ICAR_PYQ_MATCHING_OVERRIDES_CACHE is None:
        override_path = os.path.join(ICAR_PYQ_DATA_DIR, "matching_overrides.json")
        if os.path.isfile(override_path):
            with open(override_path, "r", encoding="utf-8") as source_file:
                overrides = json.load(source_file)
            if not isinstance(overrides, dict):
                raise ValueError("Invalid ICAR PYQ matching overrides")
            _ICAR_PYQ_MATCHING_OVERRIDES_CACHE = overrides
        else:
            _ICAR_PYQ_MATCHING_OVERRIDES_CACHE = {}
    return _ICAR_PYQ_MATCHING_OVERRIDES_CACHE


def load_icar_pyq_catalog():
    global _ICAR_PYQ_CATALOG_CACHE
    if _ICAR_PYQ_CATALOG_CACHE is None:
        catalog_path = os.path.join(ICAR_PYQ_DATA_DIR, "catalog.json")
        with open(catalog_path, "r", encoding="utf-8") as source_file:
            catalog = json.load(source_file)
        if not isinstance(catalog, dict) or not isinstance(catalog.get("tests"), list):
            raise ValueError("Invalid ICAR Ph.D. JRF/SRF catalog")
        _ICAR_PYQ_CATALOG_CACHE = catalog
    return _ICAR_PYQ_CATALOG_CACHE


def load_icar_pyq_static_test(test_id):
    test_id = str(test_id or "").strip()
    if not test_id.startswith("icar_phd_jrf_srf__"):
        return None
    if test_id in _ICAR_PYQ_TEST_CACHE:
        return _ICAR_PYQ_TEST_CACHE[test_id]
    catalog = load_icar_pyq_catalog()
    entry = next((item for item in catalog["tests"] if str(item.get("test_id")) == test_id), None)
    if not entry:
        return None
    filename = os.path.basename(str(entry.get("file") or ""))
    if not filename.endswith(".json") or filename != entry.get("file"):
        raise ValueError("Invalid ICAR PYQ catalog filename")
    path = os.path.join(ICAR_PYQ_DATA_DIR, filename)
    with open(path, "r", encoding="utf-8") as source_file:
        test = json.load(source_file)
    if not isinstance(test, dict) or str(test.get("test_id")) != test_id:
        raise ValueError("ICAR PYQ static paper identity mismatch")
    questions = test.get("questions")
    if not isinstance(questions, list) or len(questions) != int(entry.get("question_count") or 120):
        raise ValueError("ICAR PYQ static paper question count mismatch")

    # Restore authoritative two-column matching lists extracted from the original
    # uploaded PDFs/DOCX files. Question IDs and answer keys remain unchanged.
    paper_key = test_id.replace("icar_phd_jrf_srf__", "", 1)
    paper_overrides = load_icar_pyq_matching_overrides().get(paper_key, {})
    if paper_overrides:
        for question in questions:
            if not isinstance(question, dict):
                continue
            source_id = str(question.get("source_question_id") or question.get("id") or "")
            corrected = paper_overrides.get(source_id)
            if not isinstance(corrected, list) or len(corrected) != 2:
                continue
            list1_values, list2_values = corrected
            if not isinstance(list1_values, list) or len(list1_values) != 4:
                continue
            if not isinstance(list2_values, list) or len(list2_values) not in (4, 5):
                continue
            question["list1"] = [
                {"label": label, "text": str(value)}
                for label, value in zip(("A", "B", "C", "D"), list1_values)
            ]
            question["list2"] = [
                {"label": label, "text": str(value)}
                for label, value in zip(("I", "II", "III", "IV", "V"), list2_values)
            ]
            question["list1_title"] = "List I"
            question["list2_title"] = "List II"
            question["matching_rows"] = []

    _ICAR_PYQ_TEST_CACHE[test_id] = test
    return test


class MiniAppHandler(BaseHTTPRequestHandler):
    db_path = ""
    bot_token = ""
    admin_id = 0
    asset_dir = ""

    def log_message(self, fmt, *args):
        return

    def _miniapp_allowed_origins(self):
        raw = os.getenv("MINIAPP_ALLOWED_ORIGIN", "")
        return {
            item.strip().rstrip("/")
            for item in raw.replace(";", ",").split(",")
            if item.strip()
        }

    def _cors_headers(self):
        origin = self.headers.get("Origin", "").rstrip("/")
        if origin and origin in self._miniapp_allowed_origins():
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Telegram-Init-Data, Cache-Control")
            self.send_header("Access-Control-Max-Age", "600")

    def do_OPTIONS(self):
        origin = self.headers.get("Origin", "").rstrip("/")
        if not origin or origin not in self._miniapp_allowed_origins():
            self.send_response(403)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        self.send_response(204)
        self._cors_headers()
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _json(self, status, value):
        data = json.dumps(value, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self._cors_headers()
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        try:
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            logger.debug("Mini App client disconnected before response completed")

    def _body(self):
        size = int(self.headers.get("Content-Length", "0"))
        if size < 0 or size > 7 * 1024 * 1024:
            raise ValueError("request_too_large")
        return json.loads(self.rfile.read(size) or b"{}")

    def _db(self):
        db = connect_database(self.db_path, timeout=5)
        if not USE_POSTGRES:
            db.row_factory = sqlite3.Row
        return db

    def _user(self):
        raw = self.headers.get("X-Telegram-Init-Data", "")
        user = validate_init_data(raw, self.bot_token)
        return user if user and str(user.get("id", "")).isdigit() else None

    def _is_admin(self, user):
        return str(user.get("id")) == str(self.admin_id)

    def _ensure_discussion_schema(self, db):
        db.execute("CREATE TABLE IF NOT EXISTS discussion_messages (message_id TEXT PRIMARY KEY, uid TEXT NOT NULL, display_name TEXT NOT NULL, message_text TEXT NOT NULL DEFAULT '', image_data TEXT NOT NULL DEFAULT '', image_mime TEXT NOT NULL DEFAULT '', question_id TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL)")
        db.execute("CREATE TABLE IF NOT EXISTS discussion_reports (report_id TEXT PRIMARY KEY, message_id TEXT NOT NULL, reporter_uid TEXT NOT NULL, reason TEXT NOT NULL, created_at TEXT NOT NULL)")
    def _discussion_cutoff(self):
        return str(int(time.time()) - 7 * 24 * 60 * 60)
    def _ensure_question_report_schema(self, db):
        db.execute("CREATE TABLE IF NOT EXISTS miniapp_question_reports (report_id TEXT PRIMARY KEY, question_id TEXT NOT NULL, source_question_id TEXT NOT NULL DEFAULT '', question_text TEXT NOT NULL DEFAULT '', reason TEXT NOT NULL DEFAULT '', source TEXT NOT NULL DEFAULT '', topic TEXT NOT NULL DEFAULT '', target_id TEXT NOT NULL DEFAULT '', reporter_uid TEXT NOT NULL, reporter_name TEXT NOT NULL DEFAULT 'Horticulture Learner', created_at TEXT NOT NULL)")
        if USE_POSTGRES:
            db.execute("ALTER TABLE miniapp_question_reports ADD COLUMN IF NOT EXISTS target_id TEXT NOT NULL DEFAULT ''")
            db.execute("ALTER TABLE miniapp_question_reports ENABLE ROW LEVEL SECURITY")
        else:
            columns = {str(row[1]) for row in db.execute("PRAGMA table_info(miniapp_question_reports)").fetchall()}
            if "target_id" not in columns:
                db.execute("ALTER TABLE miniapp_question_reports ADD COLUMN target_id TEXT NOT NULL DEFAULT ''")
    def _discussion_public(self, db):
        row = db.execute("SELECT data FROM system WHERE key=?", ("discussion_public",)).fetchone()
        try:
            return json.loads(row["data"] or "false") is True if row else False
        except Exception:
            return False
    def _discussion_prime(self, uid):
        with self._db() as db:
            row = db.execute("SELECT expires_at FROM miniapp_prime_members WHERE uid=? AND status='active'", (str(uid),)).fetchone()
        try:
            return bool(row and int(row["expires_at"] or 0) > int(time.time()))
        except (TypeError, ValueError):
            return False
    def _notify_community_admin(self, text, reply_markup=None):
        def send():
            try:
                payload = {"chat_id": str(self.admin_id), "text": str(text)[:3800], "disable_web_page_preview": "true"}
                if reply_markup:
                    payload["reply_markup"] = json.dumps(reply_markup, ensure_ascii=False)
                data = urllib.parse.urlencode(payload).encode()
                req = urllib.request.Request("https://api.telegram.org/bot" + self.bot_token + "/sendMessage", data=data, method="POST")
                with urllib.request.urlopen(req, timeout=8):
                    pass
            except Exception as exc:
                logger.warning("Mini App notification failed (%s)", exc.__class__.__name__)
        Thread(target=send, daemon=True).start()

    def _record_study(self, uid, user, points=0, played=0):
        global needs_save
        now=datetime.datetime.now(IST_TZ)
        today=now.date().isoformat()
        yesterday=(now.date()-datetime.timedelta(days=1)).isoformat()
        # Merge legacy Telegram-bot activity with Mini App SQL activity. This
        # prevents a new API profile or redeploy from resetting a consecutive streak.
        legacy_profile=users_data.get(str(uid)) or users_data.get(uid) or {}
        legacy_date=str(legacy_profile.get("last_play_date") or legacy_profile.get("last_study_date") or "")
        legacy_streak=int(legacy_profile.get("streak",0) or 0)
        with self._db() as db:
            row=db.execute("SELECT data FROM users WHERE uid=?",(uid,)).fetchone()
            try: stored=json.loads(row["data"] or "{}") if row else {}
            except Exception: stored={}
            profile=dict(legacy_profile)
            profile.update(stored)
            stored_date=str(stored.get("last_study_date") or "")
            stored_streak=int(stored.get("streak",0) or 0)
            # Recover the previous reset bug: SQL can say today/1 while the
            # legacy store still contains yesterday's higher streak.
            if stored_date==today and legacy_date==yesterday:
                last=today
                old_streak=max(stored_streak,legacy_streak+1)
            elif legacy_date>stored_date:
                last=legacy_date
                old_streak=legacy_streak
            elif stored_date>legacy_date:
                last=stored_date
                old_streak=stored_streak
            else:
                last=stored_date or legacy_date
                old_streak=max(stored_streak,legacy_streak)
            if last==today: streak=old_streak
            elif last==yesterday: streak=old_streak+1
            elif not last: streak=max(1,old_streak)
            else: streak=1
            profile["streak"]=streak
            profile["last_study_date"]=today
            profile["xp"]=max(int(stored.get("xp",0) or 0),int(legacy_profile.get("xp",0) or 0))+max(0,int(points))
            profile["played"]=max(int(stored.get("played",0) or 0),int(legacy_profile.get("played",0) or 0))+max(0,int(played))
            profile.setdefault("name",str(user.get("first_name") or "Horticulture Learner")[:80])
            if user.get("username"): profile["username"]=str(user.get("username"))[:40]
            if row: db.execute("UPDATE users SET data=? WHERE uid=?",(json.dumps(profile,ensure_ascii=False),uid))
            else: db.execute("INSERT INTO users(uid,data) VALUES(?,?)",(uid,json.dumps(profile,ensure_ascii=False),))
            # Mirror Mini App progress into the legacy in-memory profile too,
            # because Telegram quiz handlers still update that store.
            legacy_target=users_data.setdefault(str(uid),{})
            legacy_target["streak"]=streak
            legacy_target["last_play_date"]=today
            legacy_target["last_study_date"]=today
            legacy_target["xp"]=profile["xp"]
            legacy_target["played"]=profile["played"]
            legacy_target.setdefault("name",profile["name"])
            if user.get("username"): legacy_target["username"]=str(user.get("username"))[:40]
            needs_save=True

    def _with_question_photo_urls(self, questions, uid):
        """Expose Telegram photo file_ids to the Mini App through short-lived signed URLs."""
        result = []
        for question in questions:
            item = dict(question)
            photo = str(item.get("photo") or "").strip()
            if photo:
                if photo.startswith(("https://", "http://", "data:image/")):
                    item["photo_url"] = photo
                else:
                    expires = int(time.time()) + 1800
                    payload = f"{uid}|{photo}|{expires}"
                    signature = hmac.new(self.bot_token.encode(), payload.encode(), hashlib.sha256).hexdigest()
                    item["photo_url"] = (
                        f"/api/question-image/{urllib.parse.quote(photo, safe='')}"
                        f"?uid={urllib.parse.quote(str(uid))}&exp={expires}&sig={signature}"
                    )
            result.append(item)
        return result


    def do_GET(self):
        path = urlparse(self.path).path
        if path.startswith("/api/question-image/"):
            file_id = urllib.parse.unquote(path.rsplit("/", 1)[-1])
            params = urllib.parse.parse_qs(urlparse(self.path).query)
            uid = str((params.get("uid") or [""])[0])
            signature = str((params.get("sig") or [""])[0])
            try:
                expires = int((params.get("exp") or ["0"])[0])
            except Exception:
                expires = 0
            payload = f"{uid}|{file_id}|{expires}"
            expected = hmac.new(self.bot_token.encode(), payload.encode(), hashlib.sha256).hexdigest()
            if not uid.isdigit() or expires < int(time.time()) or expires > int(time.time()) + 1900 or not hmac.compare_digest(signature, expected):
                self.send_error(403)
                return
            try:
                api_url = f"https://api.telegram.org/bot{self.bot_token}/getFile?file_id={urllib.parse.quote(file_id, safe='')}"
                with urllib.request.urlopen(api_url, timeout=12) as response:
                    file_info = json.loads(response.read().decode("utf-8"))
                file_path = str((file_info.get("result") or {}).get("file_path") or "")
                if not file_info.get("ok") or not file_path:
                    self.send_error(404)
                    return
                image_url = f"https://api.telegram.org/file/bot{self.bot_token}/{file_path}"
                with urllib.request.urlopen(image_url, timeout=15) as response:
                    image_data = response.read(5 * 1024 * 1024 + 1)
                    content_type = response.headers.get("Content-Type", "image/jpeg")
                if len(image_data) > 5 * 1024 * 1024:
                    self.send_error(413)
                    return
                if not content_type.startswith("image/"):
                    content_type = "image/jpeg"
                self.send_response(200)
                self.send_header("Content-Type", content_type)
                self.send_header("Cache-Control", "private, max-age=900")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("Content-Length", str(len(image_data)))
                self.end_headers()
                self.wfile.write(image_data)
            except Exception:
                logger.exception("Mini App question image proxy failed")
                self.send_error(502)
            return

        if path in ("/", "/app"):
            # Route Telegram WebApp launches to the canonical, versioned Mini App.
            # This also upgrades previously sent /app buttons without asking users to find a new link.
            target_url = MINI_APP_URL
            if target_url.startswith("https://"):
                self.send_response(302)
                self.send_header("Location", target_url)
                self.send_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
                self.send_header("Pragma", "no-cache")
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            page = r'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no"><meta name="theme-color" content="#07090e"><title>Horticulture Master</title><script src="https://telegram.org/js/telegram-web-app.js"></script>
<style>
:root{--bg:#07140f;--panel:#10251b;--panel2:#142d21;--line:#254b36;--green:#a8f078;--mint:#5de0a0;--gold:#f5d47a;--muted:#9bb5a5;--white:#f3fff6}
*{box-sizing:border-box}body{margin:0;background:radial-gradient(ellipse at 85% -10%,#1d5133 0,transparent 38%),radial-gradient(ellipse at -10% 40%,#153a2a 0,transparent 35%),var(--bg);color:var(--white);font:15px Inter,system-ui,-apple-system,sans-serif;min-height:100vh;padding:0 0 86px;overflow-x:hidden}
#snow{position:fixed;inset:0;pointer-events:none;z-index:0;overflow:hidden}.flake,.starflake{position:absolute;top:-18px;animation:fall linear infinite}.flake{width:3px;height:3px;background:#e8fff2;border-radius:50%;opacity:.55}.starflake{color:#f5d47a;font-size:12px;text-shadow:0 0 8px #f5d47a}@keyframes fall{to{transform:translateY(110vh) translateX(25px);opacity:.08}}.ticker{display:flex;align-items:center;gap:10px;overflow:hidden;border:1px solid #d9ad4e66;background:#241f12;border-radius:12px;padding:9px 10px;margin:-5px 0 16px}.ticker-label{white-space:nowrap;color:#ffe49a;font-size:10px;font-weight:900}.ticker-window{overflow:hidden;white-space:nowrap;flex:1}.ticker-track{display:inline-flex;gap:48px;min-width:max-content;animation:tickermove 28s linear infinite}.ticker-track span{font-size:11px;color:#f3e7c4}@keyframes tickermove{to{transform:translateX(-50%)}}
.wrap{position:relative;z-index:1;max-width:620px;margin:auto;padding:18px 16px 30px}.top{display:flex;align-items:center;justify-content:space-between;margin-bottom:18px}.brand{display:flex;align-items:center;gap:10px}.brand-mark{display:block;width:58px;height:58px;flex:0 0 58px;object-fit:contain;filter:drop-shadow(0 0 7px #9ae78f88) drop-shadow(0 0 13px #f5d47a77)}.brandcopy{min-width:0}.brandname{display:flex;align-items:baseline;gap:6px;white-space:nowrap;font-weight:900;letter-spacing:.2px;font-size:clamp(12px,3.8vw,16px)}.brand-green{color:#9ae78f;text-shadow:0 0 8px #68e87880,0 0 20px #68e87844}.brand-gold{color:#f5d47a;text-shadow:0 0 9px #f5d47a99,0 0 22px #f2c44d66}.brandtag{font-size:10px;color:var(--muted);letter-spacing:1.6px;text-transform:uppercase;margin-top:2px}.avatar{width:38px;height:38px;border-radius:50%;border:1px solid #b5e99b88;background:#1b3a28;display:grid;place-items:center;color:var(--gold);font-weight:800;position:relative}.avatar.prime{border:2px solid #f5d47a;box-shadow:0 0 0 3px #f5d47a30,0 0 16px #f5d47a66}.avatar.prime:after{content:"★";position:absolute;right:-4px;bottom:-4px;width:16px;height:16px;border-radius:50%;display:grid;place-items:center;background:#f5d47a;color:#392600;font-size:10px;border:1px solid #fff0b8}.prime-star{display:inline-grid;place-items:center;width:17px;height:17px;border-radius:50%;background:linear-gradient(135deg,#ffe99a,#d99a22);color:#332000;font-size:10px;font-weight:900;border:1px solid #fff0b8;vertical-align:middle;margin-left:4px}.prime-avatar-wrap{position:relative;display:inline-flex;flex:0 0 auto}.prime-avatar-wrap .prime-avatar{width:42px;height:42px;border-radius:50%;display:grid;place-items:center;background:#203b2a;border:2px solid #f5d47a;box-shadow:0 0 0 3px #f5d47a2b;color:#ffe49a;font-weight:900}.prime-avatar-wrap .prime-avatar-star{position:absolute;right:-3px;bottom:-3px;width:17px;height:17px;border-radius:50%;display:grid;place-items:center;background:#f5d47a;color:#392600;font-size:10px;border:1px solid #fff0b8}.prime-row{border-color:#d9ad4e!important;box-shadow:0 0 0 1px #d9ad4e33,0 8px 24px #d99a2218;background:linear-gradient(110deg,#302918,#14251b 55%)}.prime-tag{color:#ffe49a;border:1px solid #d9ad4e;border-radius:30px;padding:4px 7px;font-size:10px;font-weight:900;white-space:nowrap;background:#6d501c55}
.eyebrow{color:var(--mint);font-size:11px;letter-spacing:2px;text-transform:uppercase;font-weight:800}.hero{border:1px solid #477a4f88;border-radius:25px;padding:22px 20px;background:linear-gradient(135deg,#1d432b 0%,#10291e 55%,#0c2017 100%);position:relative;overflow:hidden;box-shadow:0 14px 40px #0005}.hero:after{content:"";position:absolute;width:190px;height:190px;border-radius:50%;right:-70px;top:-90px;background:#9bea6b18;filter:blur(4px)}h1{font-size:26px;line-height:1.15;margin:9px 0 8px;max-width:300px}.hero p{margin:0;color:#c0d6c5;font-size:13px;line-height:1.5;max-width:290px}.hero-actions{display:flex;gap:9px;margin-top:18px;flex-wrap:wrap}.btn{border:0;border-radius:13px;padding:12px 16px;font-weight:800;font-size:13px;cursor:pointer;background:linear-gradient(120deg,#b7f27d,#71d99a);color:#102318;box-shadow:0 6px 18px #7be58a22}.btn.secondary{background:#ffffff0d;color:#e9fff0;border:1px solid #ffffff25;box-shadow:none}.section{margin-top:24px}.sectionhead{display:flex;align-items:center;justify-content:space-between;margin-bottom:12px}.sectionhead h2{font-size:16px;margin:0}.sub{font-size:11px;color:var(--muted)}.stats{display:grid;grid-template-columns:repeat(3,1fr);gap:9px;margin-top:15px}.stat{background:#ffffff09;border:1px solid #ffffff12;border-radius:15px;padding:12px}.stat b{display:block;font-size:18px;color:var(--gold)}.stat span{font-size:10px;color:var(--muted)}
.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}.tile{border:1px solid var(--line);background:linear-gradient(145deg,#142e21,#0d2017);border-radius:18px;padding:15px;min-height:116px;cursor:pointer;transition:transform .18s,border-color .18s}.tile:active{transform:scale(.97)}.tile .ico{font-size:25px;margin-bottom:9px}.tile b{font-size:13px;display:block}.tile small{display:block;color:var(--muted);font-size:10px;margin-top:4px;line-height:1.4}.wide{grid-column:span 2;min-height:auto;display:flex;align-items:center;gap:13px}.wide .ico{margin:0;font-size:28px}.quote{border:1px solid #796b3e66;background:linear-gradient(120deg,#332f1b,#1b281b);padding:16px;border-radius:18px}.quote p{margin:7px 0;color:#f6edce;font-size:13px;line-height:1.5}.quote small{color:var(--gold)}.plain-quote{margin:26px 4px 12px;text-align:center;color:#d9e8dc;font-size:13px;line-height:1.6}.plain-quote small{display:block;color:var(--gold);margin-top:4px}
.bottom{position:fixed;z-index:5;bottom:0;left:0;right:0;background:#08170fee;backdrop-filter:blur(18px);border-top:1px solid #ffffff16;display:flex;justify-content:space-around;padding:9px 4px calc(9px + env(safe-area-inset-bottom))}.nav{background:none;border:0;color:#8eaa98;font-size:10px;display:flex;flex-direction:column;align-items:center;gap:3px;min-width:58px}.nav span{font-size:19px}.nav.active{color:var(--green);font-weight:800}
.panel{border:1px solid var(--line);background:#10251b;border-radius:18px;padding:16px;margin:10px 0}.testrow{display:flex;justify-content:space-between;align-items:center;gap:10px}.testrow h3{font-size:14px;margin:0 0 5px}.testrow p{font-size:11px;color:var(--muted);margin:0}.pill{font-size:10px;color:var(--mint);border:1px solid #5de0a055;border-radius:30px;padding:5px 8px}.back{border:0;background:none;color:var(--mint);font-weight:800;padding:10px 0;cursor:pointer}.muted{color:var(--muted)}.qtext{font-size:17px;line-height:1.5;margin:15px 0}.option{display:block;width:100%;text-align:left;background:#183426;border:1px solid #2d5a40;border-radius:13px;padding:14px;color:#eaffef;margin:8px 0;font-size:13px}.option.selected{border-color:var(--green);background:#25472e}.palette{display:grid;grid-template-columns:repeat(6,1fr);gap:7px;margin:16px 0}.pal{border:1px solid #345842;background:#142b20;color:#cde6d2;border-radius:9px;padding:9px 0}.pal.done{background:#28553a;color:#fff}.pal.current{outline:2px solid var(--gold)}.bar{height:7px;background:#ffffff17;border-radius:10px;overflow:hidden;margin:10px 0}.bar i{display:block;height:100%;background:linear-gradient(90deg,var(--mint),var(--gold));width:0}.field{width:100%;padding:12px;border:1px solid #345842;background:#0a1a12;border-radius:11px;color:white;margin:7px 0}.hidden{display:none!important}
.panel,.tile,.stat{min-width:0;overflow-wrap:anywhere}.panel p,.panel .sub,.tile small,.stat span{white-space:normal;overflow-wrap:anywhere;line-height:1.55}.panel b,.panel h3,.tile b{overflow-wrap:anywhere}.profile-heading{display:flex;align-items:center;justify-content:space-between;gap:10px;margin:4px 0 12px}.profile-heading h2{font-size:19px;line-height:1.25;margin:0;min-width:0}.profile-refresh{flex:0 0 auto;padding:9px 12px;font-size:12px}.profile-heading+.panel{margin-top:8px}.profile-heading~.grid .tile{min-height:108px}.profile-heading~.grid .tile small{font-size:11px;line-height:1.5}.profile-heading~.grid .tile b{display:block!important;visibility:visible!important;opacity:1!important;color:#f3fff6!important;line-height:1.45}.profile-heading~.grid .tile small{display:block!important;visibility:visible!important;opacity:1!important;color:#b8d0c0!important;line-height:1.55}.profile-heading~.grid .tile{color:#f3fff6!important}.profile-heading+.panel .brand>div{min-width:0;flex:1}.profile-heading+.panel .brand b{display:block;color:#f3fff6;line-height:1.45}.profile-heading+.panel .brand .sub{display:block;color:#b8d0c0;line-height:1.55}@media(min-width:560px){.grid{grid-template-columns:repeat(3,1fr)}.wide{grid-column:span 3}}

#hm-splash{position:fixed;inset:0;z-index:50;display:flex;align-items:center;justify-content:center;flex-direction:column;gap:16px;padding:22px 16px 54px;overflow:hidden;background:radial-gradient(ellipse at 50% 34%,#1d5635 0%,#0b2116 49%,#06120d 100%);transition:opacity .42s cubic-bezier(.2,.75,.25,1),visibility .42s ease}
#hm-splash:before{content:"";position:absolute;width:290px;height:290px;left:50%;top:50%;transform:translate(-50%,-58%);border-radius:50%;background:radial-gradient(circle,#b7f27d16 0%,#f5d47a0b 42%,transparent 70%);pointer-events:none}
#hm-splash.done{opacity:0;visibility:hidden;pointer-events:none}
.hm-splash-logo-wrap{position:relative;width:min(43vw,166px);height:min(52vw,198px);display:grid;place-items:center;isolation:isolate;animation:hm-breathe 2.2s ease-in-out infinite;filter:drop-shadow(0 0 16px #9ae78f55) drop-shadow(0 0 28px #f5d47a45)}
.hm-splash-logo{display:block;width:100%;height:100%;object-fit:contain}
.hm-splash-logo-wrap:after{content:"";position:absolute;inset:0;pointer-events:none;mix-blend-mode:screen;background:linear-gradient(112deg,transparent 34%,#ffffff10 43%,#fff3bdc9 49%,#ffffff25 54%,transparent 64%);mask:url("/assets/miniapp_leaf_crown.png?v=37") center/contain no-repeat;-webkit-mask:url("/assets/miniapp_leaf_crown.png?v=37") center/contain no-repeat;animation:hm-shine 2.75s ease-in-out infinite}
.hm-splash-name{display:flex;justify-content:center;gap:7px;max-width:100%;font-size:clamp(17px,5.4vw,25px);font-weight:950;letter-spacing:.3px;white-space:nowrap;text-shadow:0 2px 16px #0008}
.hm-splash-name .brand-green{color:#a8f078}.hm-splash-name .brand-gold{color:#f5d47a}
.hm-please-wait{color:#e8f3e9;font-size:11px;font-weight:850;letter-spacing:3px;text-transform:uppercase;text-shadow:0 0 14px #8de6a655}
.hm-wait-dots{display:inline-block;min-width:17px;animation:hm-dots 1.15s steps(4,end) infinite}
.hm-version{position:absolute;bottom:calc(15px + env(safe-area-inset-bottom));left:0;right:0;text-align:center;color:#d6c17eaa;font-size:10px;font-weight:800;letter-spacing:2.4px}
@keyframes hm-shine{0%,12%{transform:translateX(-135%);opacity:0}24%{opacity:.95}62%,100%{transform:translateX(135%);opacity:0}}
@keyframes hm-dots{0%{opacity:.25}50%{opacity:1}100%{opacity:.35}}
@keyframes hm-breathe{0%,100%{transform:translateY(0) scale(1)}50%{transform:translateY(-5px) scale(1.035)}}
.leaf-fall{position:absolute;top:-24px;left:0;color:#9ae78f;font-size:15px;opacity:.65;animation:leafdrop linear infinite;filter:drop-shadow(0 0 4px #9ae78f55)}
@keyframes leafdrop{to{transform:translate3d(35px,110vh,0) rotate(480deg);opacity:.05}}
@media(prefers-reduced-motion:reduce){#hm-splash *,.leaf-fall,.hm-splash-logo-wrap,.hm-splash-logo-wrap:after,.hm-wait-dots{animation:none!important;transition:none!important}}

/* Horticulture Master mobile refresh: dark graphite, high contrast, warm gold accents. */
:root{--bg:#07090e;--panel:#111722;--panel2:#171e2a;--line:#303b4d;--green:#e7c56d;--mint:#8db8d8;--gold:#f4cc70;--muted:#b9c4d2;--white:#f5f7fb}
body{background:#07090e!important;color:#f5f7fb}
.hero{background:linear-gradient(135deg,#171d28 0%,#10151f 58%,#0b0f17 100%)!important;border-color:#343e50!important}
.tile{background:linear-gradient(145deg,#171e2a,#10151d)!important;border-color:#303b4d!important}
.panel{background:#111722!important;border-color:#303b4d!important}
.stat{background:#151b26!important;border-color:#303b4d!important}
.option{background:#171e2a!important;border-color:#3a4658!important;color:#f5f7fb!important}
.option.selected{background:#263342!important;border-color:#e7c56d!important;color:#fff!important}
.field{background:#0b1018!important;border-color:#39465a!important;color:#fff!important}
.bottom{background:#080b12f5!important;border-top-color:#303746!important}
.nav{color:#aab5c4!important}.nav.active{color:#f4cc70!important}
.back,.eyebrow,.pill{color:#e8c76f!important}.pill{border-color:#8b7441!important}
.btn{background:linear-gradient(120deg,#f4d78a,#d5a94d)!important;color:#17130a!important;box-shadow:0 5px 16px #0005!important}
.btn.secondary{background:#171e2a!important;color:#edf2fa!important;border:1px solid #465267!important;box-shadow:none!important}
.guest-cta{background:linear-gradient(120deg,#f4d78a,#d5a94d)!important;color:#17130a!important}
.guest-preview{border-color:#78643d!important;background:linear-gradient(145deg,#191b21,#111722)!important}
.brand-green,.hm-splash-name .brand-green{color:#e2d5ae!important;text-shadow:none!important}
#hm-splash{background:#07090e!important}
#hm-splash .hm-loading{color:#d8deea}
#hm-splash .hm-spinner{border-top-color:#f4cc70;border-right-color:#8db8d8}
.ticker{background:#171b23!important;border-color:#6d5c36!important}
.matching-table{background:#111722!important;border-color:#475368!important}
.matching-head{background:#222b38!important}
.matching-row{border-color:#384457!important}
.matching-cell+.matching-cell,.matching-head span+span{border-color:#384457!important}
.question-photo{background:#090d14!important;border-color:#3b4658!important}
.panel .sub,.tile small,.stat span,.muted{color:#b9c4d2!important}
button:focus-visible,[role="button"]:focus-visible{outline:2px solid #f4cc70!important;outline-offset:3px}
button:disabled{opacity:.65;cursor:not-allowed}
#snow{z-index:2!important}
.flake{width:5px!important;height:5px!important;background:rgba(255,255,255,.94)!important;border-radius:50%;filter:drop-shadow(0 0 5px #dbeafe)}
@media(max-width:380px){.wrap{padding-left:12px;padding-right:12px}.hero{padding:19px 16px}h1{font-size:24px}}
@media(prefers-reduced-motion:reduce){.ticker-track{animation:none!important}}


/* Guest demo quiz controls */
.guest-config{padding:18px!important}
.guest-check{display:flex;align-items:center;gap:10px;padding:12px 2px;color:var(--white);font-weight:700}
.guest-check input{width:19px;height:19px;accent-color:#e7c56d}
.guest-qgrid{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:7px;margin:12px 0 18px}
.guest-qnum{min-width:0;min-height:39px;border:1px solid #465267;border-radius:9px;background:#151d29;color:#e9eef7;font-weight:800;font-size:12px}
.guest-qnum.current{outline:2px solid #f4cc70;border-color:#f4cc70}
.guest-qnum.done{background:#263342;border-color:#8db8d8;color:#fff}
.guest-feedback{margin-top:14px!important;border-color:#59677b!important}
.guest-config select:disabled{opacity:.5}
.qtext{white-space:pre-line}
@media(max-width:360px){.guest-qgrid{grid-template-columns:repeat(5,minmax(0,1fr));gap:6px}.guest-qnum{min-height:36px}}

/* Trial UI: fixed 50 questions, no format selector/labels, responsive matching lists. */
.guest-config{padding:18px!important}
.guest-check{display:flex;align-items:center;gap:10px;padding:12px 2px;color:var(--white);font-weight:700}
.guest-check input{width:19px;height:19px;accent-color:#e7c56d}
.guest-match{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin:14px 0;padding:12px;border:1px solid #3c485a;border-radius:13px;background:#0d131d}
.guest-match>div{min-width:0}
.guest-match>div>b{display:block;padding:0 4px 8px;color:#e7c56d}
.guest-match-row{padding:9px 7px;border-top:1px solid #344054;color:#edf2fa;font-size:13px;line-height:1.4;overflow-wrap:anywhere}
.guest-question-image{margin:12px 0 16px;padding:10px;border:1px solid #465267;border-radius:14px;background:#0a1019;text-align:center}
.guest-question-image svg{display:block;width:100%;max-height:210px;margin:auto}
.guest-bookref{border-top:1px solid #39465a;padding-top:9px;margin-top:10px!important;font-size:11px;color:#c8d2df;line-height:1.5}
.guest-feedback{margin-top:14px!important;border-color:#59677b!important}
.guest-qgrid{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:7px;margin:12px 0 18px}
.guest-qnum{min-width:0;min-height:39px;border:1px solid #465267;border-radius:9px;background:#151d29;color:#e9eef7;font-weight:800;font-size:12px}
.guest-qnum.current{outline:2px solid #f4cc70;border-color:#f4cc70}
.guest-qnum.done{background:#263342;border-color:#8db8d8;color:#fff}
@media(max-width:380px){.guest-match{gap:6px;padding:8px}.guest-match-row{padding:8px 5px;font-size:12px}.guest-qgrid{grid-template-columns:repeat(5,minmax(0,1fr));gap:6px}.guest-qnum{min-height:36px}}
</style></head><body><div id="snow"></div><div id="hm-splash" role="status" aria-live="polite"><div class="hm-splash-logo-wrap"><img class="hm-splash-logo" src="/assets/miniapp_leaf_crown.png?v=37" alt="Horticulture Master official logo"></div><div class="hm-splash-name"><span class="brand-green">HORTICULTURE</span><span class="brand-gold">MASTER</span></div><div class="hm-please-wait">PLEASE WAIT<span class="hm-wait-dots">...</span></div><div class="hm-version">V37.0</div></div><main class="wrap">
<header class="top"><div class="brand"><img class="brand-mark" src="/assets/miniapp_leaf_crown.png?v=37" alt="Horticulture Master crown and leaves"><div class="brandcopy"><div class="brandname"><span class="brand-green">HORTICULTURE</span><span class="brand-gold">MASTER</span></div></div></div><div class="avatar" id="avatar">HM</div></header>
<div id="app"><div class="hero"><div class="eyebrow">Premium learning space</div><h1>Grow your knowledge.<br>Master your goals.</h1><p>Competitive exam preparation for the next generation of horticulture professionals.</p><div class="hero-actions"><button class="btn" onclick="showTests()">Explore Mock Tests</button><button class="btn secondary" onclick="showGames()">Play & Learn</button></div></div></div>
</main><nav class="bottom"><button class="nav active" onclick="home()"><span>⌂</span>Home</button><button class="nav" onclick="showTests()"><span>▤</span>Tests</button><button class="nav" onclick="showGames()"><span>♟</span>Games</button><button class="nav" onclick="showProfile()"><span>◉</span>Profile</button></nav>
<script src="/assets/chess.js"></script>
<script>
const tg=window.Telegram&&window.Telegram.WebApp?window.Telegram.WebApp:{initData:"",ready:function(){},expand:function(){},setHeaderColor:function(){},setBackgroundColor:function(){}};
tg.ready();tg.expand();try{tg.setHeaderColor("#07090e");tg.setBackgroundColor("#07090e")}catch(e){}
let userName="Student",userPhoto="",isAdmin=false,miniappPrime=false,streak=0,userXP=0,userPlayed=0,phoneVerified=false,phoneMasked="",tests=[],questions=[],answers={},current=0,attemptId="",deadline=0,timer=null,practiceQs=[],practiceIndex=0,practiceScore=0,practiceTopic="",practiceAnswered=false,gameBoard=["","","","","","","","",""],gameTurn="X";
function api(path,body){return fetch(path,{method:body?"POST":"GET",cache:"no-store",headers:{"Content-Type":"application/json","Cache-Control":"no-cache","X-Telegram-Init-Data":tg.initData||""},body:body?JSON.stringify(body):undefined}).then(async r=>{let d=await r.json();if(!r.ok)throw Error(d.message||d.detail||d.hint||d.error||"Request failed");return d})}function pingPresence(){if(document.visibilityState==="visible")api("/api/presence",{}).catch(()=>{})}document.addEventListener("visibilitychange",()=>{if(document.visibilityState==="visible")pingPresence()});window.addEventListener("focus",pingPresence);
function esc(s){return String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]))}
function hideSplash(){let el=document.getElementById("hm-splash");if(el)el.classList.add("done")}
function setPage(html){document.getElementById("app").innerHTML=html;window.scrollTo(0,0)}
function navActive(n){document.querySelectorAll(".nav").forEach((x,i)=>x.classList.toggle("active",i===n))}
function verifyPhone(){
 if(phoneVerified){alert("Your phone is already verified: "+phoneMasked);return}
 if(typeof tg.requestContact!=="function"){alert("Open the bot's private chat and send /sharephone to verify your phone.");return}
 try{tg.requestContact(function(status){
  if(status==="sent"||status==="allowed"||status===true){
   alert("Contact shared with Telegram. Your verification will appear here shortly.");
   setTimeout(refreshPhoneStatus,1200);setTimeout(refreshPhoneStatus,4000);
  }else if(status===false||status==="cancelled"||status==="denied"){alert("Contact sharing cancelled. No phone number was saved.")}
  else{setTimeout(refreshPhoneStatus,1500)}
 })}
 catch(e){alert("Telegram contact sharing is unavailable. Open the bot chat and send /sharephone.")}
}
async function refreshPhoneStatus(){try{const d=await api("/api/dashboard");phoneVerified=!!d.phone_verified;phoneMasked=d.phone_masked||"";const statusEl=document.getElementById("phoneStatus"),buttonEl=document.getElementById("phoneVerifyBtn");if(statusEl)statusEl.textContent=phoneVerified?"Verified · "+phoneMasked:"Not verified · Optional";if(buttonEl){buttonEl.textContent=phoneVerified?"Verified ✓":"Verify phone";buttonEl.className="btn "+(phoneVerified?"secondary":"")}}catch(e){}}
function loadHomeCounts(){return Promise.all([api("/api/mock/tests?kind=full_mock"),api("/api/test-series"),api("/api/practice/topics")]).then(([m,t,p])=>{const put=(id,n)=>{let e=document.getElementById(id);if(e)e.textContent=String(n)};put("countMocks",(m.tests||[]).length);put("countSeries",(t.tests||[]).length);put("countMini",(p.topics||[]).length)}).catch(()=>{})}
function home(){clearGuestDemoTimer();guestDemoFinished=true;navActive(0);const q=[['“The important thing is to never stop questioning.”','Albert Einstein'],['“Nothing in life is to be feared, it is only to be understood.”','Marie Curie'],['“Science is organized knowledge.”','Herbert Spencer'],['“The greatest enemy of knowledge is not ignorance, it is the illusion of knowledge.”','Stephen Hawking']][new Date().getDate()%4];setPage('<section class="hero"><div class="eyebrow">Your learning journey starts here</div><h1>Welcome back, '+esc(userName)+' 👋</h1><p>Build your exam confidence with focused practice, full-length tests and brain games.</p><div class="hero-actions"><button class="btn" onclick="showTests()">Start learning →</button><button class="btn secondary" onclick="showGames()">Play games</button><button class="btn guest-cta" onclick="guestDemoSetup()">⚡ Try free demo</button></div><div class="stats" id="homeCounts"><div class="stat"><b id="countMocks">—</b><span>Total Mock Tests</span></div><div class="stat"><b id="countMini">—</b><span>Mini Quiz Sets</span></div><div class="stat"><b id="countSeries">—</b><span>Test Series</span></div><div class="stat"><b>'+streak+'</b><span>Day streak 🔥</span></div></div></section><section class="section"><div class="panel guest-preview"><div class="testrow"><div><b>🌱 New here? Start with a quick challenge</b><p class="muted">5 horticulture questions · instant explanations · no login or coins needed</p></div><span class="pill">FREE</span></div><button class="btn guest-cta" style="width:100%;margin-top:12px" onclick="guestDemoSetup()">Start 1-minute demo →</button></div></section><section class="section"><div class="panel"><div class="testrow"><div><b>📱 Phone verification</b><p class="muted" id="phoneStatus">'+(phoneVerified?'Verified · '+esc(phoneMasked):'Not verified · Optional')+'</p></div><button id="phoneVerifyBtn" class="btn '+(phoneVerified?'secondary':'')+'" onclick="verifyPhone()">'+(phoneVerified?'Verified ✓':'Verify phone')+'</button></div></div></section><section class="section"><div class="sectionhead"><h2>Explore learning</h2><span class="sub">Choose your path</span></div><div class="grid"><div class="tile" onclick="showTests()"><div class="ico">📝</div><b>Test Series & Full Mock Tests</b><small>ICAR • CUET PG • SRF • NET</small></div><div class="tile" onclick="showFlashcards()"><div class="ico">🃏</div><b>Flash Cards</b><small>Create and share flashcards with the community</small></div><div class="tile" onclick="showGames()"><div class="ico">🧩</div><b>Mind Games</b><small>Train your focus and logic</small></div><div class="tile prime-row" onclick="showPrimePlans()"><div class="ico">⭐</div><b>Prime Membership</b><small>'+ (miniappPrime?'⭐ PRIME ACTIVE · All premium learning benefits':'Plans from ₹149 · Save up to ₹100') +'</small></div><div class="tile" onclick="showProfile()"><div class="ico">📊</div><b>My Profile</b><small>Track your learning journey</small></div><div class="tile" onclick="showPractice()"><div class="ico">📚</div><b>Question Bank</b><small>Topic-wise practice and revision</small></div><div class="tile" onclick="showLeaderboard()"><div class="ico">🏆</div><b>Leaderboard & Participants</b><small>Live participants and rankings</small></div><div class="tile" onclick="showStreak()"><div class="ico">🔥</div><b>Study Streak</b><small>Daily consistency and XP points</small></div></div></section>'+(isAdmin?'<section class="section"><div class="panel"><b>Admin Center</b><p class="muted">Manage question banks, test series and mock tests.</p><button class="btn" style="width:100%;margin:5px 0" onclick="practiceAdminPanel()">＋ Add Questions</button><button class="btn secondary" style="width:100%;margin:5px 0" onclick="adminPanel()">⚙ Test Admin</button><button class="btn secondary" style="width:100%;margin:5px 0" onclick="adminMockAttempts()">📊 Mock Test Attempts</button><button class="btn secondary" style="width:100%;margin:5px 0" onclick="myQuizAdminPanel()">📚 My Quiz · Mini App Management</button><button class="btn secondary" style="width:100%;margin:5px 0" onclick="aiProviderStudio()">🤖 AI Providers & Model Studio</button><input id="miniPrimeUid" class="field" placeholder="Telegram user ID to add / remove Prime member"><button class="btn secondary" style="width:100%;margin:5px 0" onclick="grantMiniPrime()">⭐ Add Prime Member · 3 months</button><button class="btn secondary" style="width:100%;margin:5px 0" onclick="revokeMiniPrime()">Remove Prime Member by ID</button><button class="btn secondary" style="width:100%;margin:5px 0" onclick="adminPrimeMembers()">⭐ View Prime Members</button><button class="btn secondary" style="width:100%;margin:5px 0" onclick="adminAnnouncements()">📢 Homepage Announcements</button><button class="btn secondary" style="width:100%;margin:5px 0" onclick="adminEffects()">❄️ Snow & Star Effects</button></div></section>':'')+'<div class="plain-quote">'+q[0]+'<small>— '+q[1]+'</small></div>');return loadHomeCounts()}



const GUEST_BOOKS={
 fruit:"T. K. Bose & V. A. Parthasarathy (eds.), Fruits: Tropical and Subtropical, Vol. 1, 4th revised & illustrated ed., Daya Publishing House, 2022 — relevant fruit-crop section.",
 handbook1:"ICAR, Handbook of Horticulture, 2nd enlarged & revised ed., 2019, Vol. 1 — General Horticulture; fruit, vegetable and tuber-crop production technologies.",
 handbook2:"ICAR, Handbook of Horticulture, 2nd enlarged & revised ed., 2019, Vol. 2 — flower, plantation and spice crops; plant protection and post-harvest management.",
 vegetable:"T. K. Bose, Vegetable Crops, Vol. 1, 3rd ed., Naya Prokash, 2002 — relevant vegetable-crop section.",
 propagation:"T. K. Bose, S. K. Mitra & M. K. Sadhu (eds.), Propagation of Tropical & Subtropical Horticultural Crops, Naya Prokash, 1986 — relevant propagation section.",
 breeding:"B. D. Singh, Plant Breeding: Principles and Methods, 11th ed., Kalyani Publishers, 2018 — relevant breeding-method / genetics section.",
 postharvest:"Adel A. Kader (technical ed.), Postharvest Technology of Horticultural Crops, 3rd ed., University of California Agriculture and Natural Resources, Publication 3311, 2002 — relevant post-harvest section.",
 nutrition:"T. K. Bose, S. K. Mitra & M. K. Sadhu (eds.), Mineral Nutrition of Fruit Crops, Naya Prokash, 1988 — relevant nutrient-deficiency section."
};
const guestDemoQuestions=[
 {q:"The image shows a longitudinal section of a guava fruit. Which botanical description is correct?",image:true,o:["A superior, dry, one-seeded fruit in which only the pericarp is edible","An inferior, many-seeded berry in which the fleshy thalamus and pericarp both contribute to the edible portion","A pome in which the edible tissue is exclusively the enlarged thalamus","A hesperidium with juice vesicles arising from the endocarp"],a:1,e:"Guava (Psidium guajava) is an inferior, many-seeded berry. The edible flesh includes the fused floral receptacle/thalamus together with the pericarp; it is not a pome or hesperidium.",r:GUEST_BOOKS.fruit},
 {q:"Match the fruit crop in List I with its botanical fruit type in List II.",l1:["A. Citrus","B. Apple","C. Mango","D. Grape"],l2:["I. Drupe","II. Hesperidium","III. Berry","IV. Pome"],o:["A–II, B–IV, C–I, D–III","A–IV, B–II, C–III, D–I","A–III, B–I, C–IV, D–II","A–II, B–III, C–IV, D–I"],a:0,e:"Citrus is a hesperidium; apple is a pome; mango is a drupe; and grape is a berry. The fruit-type terms describe differences in the origin and structure of the pericarp and associated floral tissues.",r:GUEST_BOOKS.fruit},
 {q:"In commercial guava, the flower-bearing shoots are primarily:",o:["Current-season vegetative shoots","Two-year-old leafless spurs only","Old scaffold branches exhibiting cauliflory","The previous season's fully dormant terminal buds only"],a:0,e:"Guava bears flowers singly or in small cymes in the leaf axils of current-season shoots. This is why pruning and the production of a fresh vegetative flush are important in crop regulation.",r:GUEST_BOOKS.fruit},
 {q:"Under North Indian conditions, which guava bahar is commonly regulated to obtain the winter crop with better fruit quality?",o:["Ambe bahar","Mrig bahar","Hasta bahar","All three bahars produce an identical winter crop"],a:1,e:"Mrig bahar generally flowers around June–July and produces fruit for the cooler winter harvest. Rainy-season fruit from Ambe bahar is often more exposed to fruit-fly pressure and may have poorer eating quality.",r:GUEST_BOOKS.fruit},
 {q:"Which vegetative propagation method is classically described as an economical commercial method for multiplying true-to-type guava plants through rooted shoots from headed-back mother plants?",o:["Mound layering (stooling)","Air layering of every terminal branch","T-budding on a mature guava canopy","Seed propagation followed by roguing"],a:0,e:"In stooling, the mother plant is headed back; new shoots are encouraged, their bases are treated to promote rooting and then covered with a moist rooting medium. Rooted shoots are separated as clonal plants.",r:GUEST_BOOKS.propagation},
 {q:"The ICAR-IIHR guava hybrids Arka Kiran and Arka Rashmi share which parentage?",o:["Kamsari × Purple Local","Allahabad Safeda × Triploid","Pant Prabhat × Arka Kiran","Apple Colour × Banarasi Surkha"],a:0,e:"The uploaded HM Prime Guava QBank identifies both Arka Kiran and Arka Rashmi as selections from the cross Kamsari × Purple Local. The hybrids are distinguished by their fruit-quality traits, not by different parentages.",r:GUEST_BOOKS.fruit},
 {q:"Which statement about guava ripening is correct?",o:["Guava is non-climacteric and does not show a respiratory rise during ripening","Guava is climacteric and shows a respiratory rise associated with ripening","Guava ripens only after exposure to frost","Guava is a dry indehiscent fruit and therefore has no ripening phase"],a:1,e:"Guava is classified as a climacteric fruit. Its ripening is associated with a respiratory rise and ethylene-related changes in texture, colour, aroma and eating quality.",r:GUEST_BOOKS.fruit+" "+GUEST_BOOKS.postharvest},
 {q:"In guava, newly emerged leaves becoming brittle together with hard, cracked or misshapen fruits most strongly indicate deficiency of:",o:["Boron","Nitrogen","Potassium","Magnesium"],a:0,e:"Boron deficiency affects growing points and cell-wall development. In guava it can be associated with brittle young foliage and corky, cracked or misshapen fruit symptoms.",r:GUEST_BOOKS.nutrition},
 {q:"The raised orange-red algal growth commonly called red rust on guava leaves is caused by:",o:["Cephaleuros virescens","Puccinia psidii","Alternaria alternata","Phytophthora nicotianae"],a:0,e:"Guava red rust is an algal disease associated with Cephaleuros species, especially C. virescens. It should not be confused with a true fungal rust caused by Puccinia.",r:GUEST_BOOKS.handbook2},
 {q:"A peach fruit follows the characteristic double-sigmoid growth pattern. The period of markedly reduced fruit growth (Stage II) is associated mainly with:",o:["Rapid cell division immediately after fruit set","Endocarp hardening and pit development","The final rapid enlargement immediately before harvest","Post-harvest softening after detachment"],a:1,e:"In stone fruits such as peach, Stage II is the lag phase in the double-sigmoid growth curve and coincides with endocarp hardening (pit hardening). Rapid mesocarp enlargement resumes in Stage III.",r:GUEST_BOOKS.fruit+" "+GUEST_BOOKS.handbook1},
 {q:"A one-hectare orchard is laid out on a hexagonal system with 6 m between adjacent trees. Ignoring roads and boundary losses, the approximate number of planting positions is:",o:["160","222","321","462"],a:2,e:"For a hexagonal system, area allotted per tree is approximately 0.866 × S². Thus, 10,000 ÷ (0.866 × 6²) = 10,000 ÷ 31.176 ≈ 321 planting positions.",r:GUEST_BOOKS.handbook1},
 {q:"Which crop is classically described as a calcifuge among the following fruit crops?",o:["Citrus","Date palm","Ber","Aonla"],a:0,e:"Citrus is commonly treated as a calcifuge crop and is sensitive to strongly calcareous/high-lime soils, where iron chlorosis can become a practical problem.",r:GUEST_BOOKS.fruit+" "+GUEST_BOOKS.handbook1},
 {q:"Which is the commercially important vegetative propagation method for cashew that is emphasized in Indian nursery practice?",o:["Softwood grafting","T-budding on old seedling trees","Hardwood cutting without a rootstock","Underground rhizome division"],a:0,e:"Softwood grafting is an established commercial method for clonal cashew propagation. It uses a selected scion on a suitable seedling rootstock and is covered in standard horticultural propagation texts.",r:GUEST_BOOKS.propagation},
 {q:"Which combination correctly describes many cultivated dessert bananas?",o:["Dry capsule; obligately seed-propagated","Berry; commonly parthenocarpic and climacteric","Drupe; non-climacteric and normally seed-bearing","Pome; apomictic only after cross-pollination"],a:1,e:"Botanically, banana is a berry. Many edible cultivars develop parthenocarpically and are harvested mature-green; ripening after harvest is climacteric.",r:GUEST_BOOKS.fruit+" "+GUEST_BOOKS.postharvest},
 {q:"The multiple fruit of pineapple, formed by fusion of the fruits and associated tissues of an entire inflorescence, is termed:",o:["Sorosis","Syconus","Pome","Hesperidium"],a:0,e:"Pineapple is a sorosis: the individual fruitlets and supporting tissues of the compact inflorescence become fused into a multiple fruit.",r:GUEST_BOOKS.handbook1},
 {q:"Which pair correctly identifies the ancestral wild form associated with the origin of cultivated cole crops (Brassica oleracea group)?",o:["Brassica oleracea var. sylvestris","Brassica rapa var. oleifera","Brassica napus var. napobrassica","Raphanus sativus var. niger"],a:0,e:"The cultivated cabbage, cauliflower, broccoli, kale and related cole crops were derived from the wild B. oleracea complex, commonly cited as B. oleracea var. sylvestris.",r:GUEST_BOOKS.vegetable+" "+GUEST_BOOKS.handbook1},
 {q:"Pithiness is a physiological disorder most characteristically associated with which vegetable crop?",o:["Radish","Tomato","Cucumber","Sweet potato"],a:0,e:"Pithiness in radish is associated with coarse, spongy or hollow internal tissue and is influenced by maturity and growing conditions.",r:GUEST_BOOKS.vegetable},
 {q:"Among cabbage, watermelon, potato and beet, which vegetable is generally the most salt-tolerant choice?",o:["Cabbage","Watermelon","Potato","Beet"],a:3,e:"Beet (Beta vulgaris) has comparatively high salinity tolerance among these options. This does not mean that salinity has no effect on yield; tolerance is relative and depends on cultivar, growth stage and soil conditions.",r:GUEST_BOOKS.vegetable+" "+GUEST_BOOKS.handbook1},
 {q:"The wild progenitor traditionally associated with cultivated cucumber is:",o:["Cucumis sativus var. hardwickii","Cucumis metuliferus","Cucumis melo var. agrestis","Cucumis anguria"],a:0,e:"Cucumis sativus var. hardwickii is recognised as the wild progenitor/close ancestral form of cultivated cucumber.",r:GUEST_BOOKS.vegetable},
 {q:"Sauerkraut is produced primarily by:",o:["Lactic acid fermentation of shredded cabbage","Acetic acid fermentation of cucumber slices","Alcoholic fermentation of tomato juice","Drying and milling of cauliflower curds"],a:0,e:"Sauerkraut is made by salting shredded cabbage and allowing lactic-acid bacteria to ferment its sugars under controlled conditions.",r:GUEST_BOOKS.vegetable+" "+GUEST_BOOKS.handbook1},
 {q:"Whiptail in cauliflower is associated with deficiency of which element, and the problem is especially likely where its availability is low?",o:["Molybdenum; strongly acidic soils","Boron; highly alkaline soils only","Calcium; waterlogged soils only","Iron; neutral soils with high organic matter"],a:0,e:"Whiptail is the characteristic molybdenum-deficiency disorder of cauliflower. Molybdenum availability declines in strongly acidic soils, so liming acid soils can improve availability.",r:GUEST_BOOKS.vegetable+" "+GUEST_BOOKS.handbook1},
 {q:"Assertion (A): Potato tuber is a modified underground stem. Reason (R): Its eyes are axillary buds associated with nodes, and the tuber bears scale-leaf scars and lenticels.",o:["Both A and R are true, and R correctly explains A","Both A and R are true, but R does not explain A","A is true, but R is false","A is false, but R is true"],a:0,e:"Both statements are true. The presence of nodes, internodes, scale-leaf scars and axillary buds (eyes) identifies the potato tuber as a modified stem rather than a root.",r:GUEST_BOOKS.vegetable+" "+GUEST_BOOKS.handbook1},
 {q:"Which statement correctly describes Tomato leaf curl New Delhi virus (ToLCNDV)?",o:["It is a bipartite begomovirus with DNA-A and DNA-B components","It is a monopartite potyvirus with a single positive-sense RNA genome","It is a viroid with no protein coat","It is a fungal pathogen transmitted through contaminated seed only"],a:0,e:"ToLCNDV is a bipartite begomovirus. Its genome is organized into DNA-A and DNA-B components; it is transmitted by whiteflies and can cause serious leaf-curl disease in susceptible crops.",r:GUEST_BOOKS.vegetable+" "+GUEST_BOOKS.handbook2},
 {q:"Which wild tomato relative is a recognized donor of drought tolerance in tomato improvement?",o:["Solanum pennellii","Solanum pimpinellifolium","Solanum lycopersicum var. cerasiforme","Solanum cheesmaniae"],a:0,e:"Solanum pennellii is a wild tomato relative widely used as a source of abiotic-stress traits, including drought-related tolerance, in tomato genetic and breeding research.",r:GUEST_BOOKS.vegetable+" "+GUEST_BOOKS.breeding},
 {q:"Match the pigment in List I with its principal crop source in List II.",l1:["A. Lycopene","B. Betalain (betacyanin)","C. β-carotene","D. Capsanthin"],l2:["I. Chilli","II. Beetroot","III. Carrot","IV. Tomato"],o:["A–IV, B–II, C–III, D–I","A–III, B–IV, C–I, D–II","A–II, B–I, C–IV, D–III","A–I, B–III, C–II, D–IV"],a:0,e:"Lycopene is prominent in tomato; beetroot contains betalain pigments including betacyanins; carrot is rich in β-carotene; and capsanthin contributes the red colour of ripe chilli.",r:GUEST_BOOKS.vegetable+" "+GUEST_BOOKS.handbook1},
 {q:"Match each vegetable crop in List I with its family in List II.",l1:["A. Tomato","B. Okra","C. Cucumber","D. Onion"],l2:["I. Malvaceae","II. Amaryllidaceae","III. Solanaceae","IV. Cucurbitaceae"],o:["A–III, B–I, C–IV, D–II","A–I, B–III, C–II, D–IV","A–IV, B–II, C–I, D–III","A–II, B–IV, C–III, D–I"],a:0,e:"Tomato belongs to Solanaceae; okra to Malvaceae; cucumber to Cucurbitaceae; and onion to Amaryllidaceae. These family placements are useful for crop-rotation and botanical classification questions.",r:GUEST_BOOKS.vegetable+" "+GUEST_BOOKS.handbook1},
 {q:"Match the flower crop in List I with its botanical family in List II.",l1:["A. Gladiolus","B. Marigold","C. Tuberose","D. Carnation"],l2:["I. Caryophyllaceae","II. Asparagaceae","III. Iridaceae","IV. Asteraceae"],o:["A–III, B–IV, C–II, D–I","A–II, B–III, C–I, D–IV","A–IV, B–I, C–III, D–II","A–I, B–II, C–IV, D–III"],a:0,e:"Gladiolus belongs to Iridaceae, marigold to Asteraceae, tuberose to Asparagaceae and carnation to Caryophyllaceae.",r:GUEST_BOOKS.handbook2},
 {q:"Removal of field heat from freshly harvested cut flowers by rapidly lowering their temperature is called:",o:["Pre-cooling","Stratification","Pulsing","Scarification"],a:0,e:"Pre-cooling removes field heat soon after harvest. It slows respiration and deterioration and is an important first step in maintaining cut-flower quality during storage and transport.",r:GUEST_BOOKS.postharvest+" "+GUEST_BOOKS.handbook2},
 {q:"Which orchid genus is classically treated as a temperate orchid in horticultural classification?",o:["Cymbidium","Vanda","Aerides","Phalaenopsis"],a:0,e:"Cymbidium includes many cool-growing orchid species and hybrids and is commonly categorized among temperate/cool-growing orchids in horticultural texts.",r:GUEST_BOOKS.handbook2},
 {q:"Which of the following is a warm-season turfgrass?",o:["Zoysia","Kentucky bluegrass","Creeping bentgrass","Perennial ryegrass"],a:0,e:"Zoysia is a warm-season turfgrass. Kentucky bluegrass, creeping bentgrass and perennial ryegrass are cool-season grasses.",r:GUEST_BOOKS.handbook2},
 {q:"The most widely used commercial method for propagating named garden rose cultivars on a selected rootstock is:",o:["Budding","Propagation through true seed","Corm division","Runner separation"],a:0,e:"Budding is widely used to multiply true-to-type rose cultivars on compatible rootstocks. Seed propagation does not reliably preserve the cultivar because progeny segregate.",r:GUEST_BOOKS.propagation+" "+GUEST_BOOKS.handbook2},
 {q:"For commercial chrysanthemum flowering control, the crop is classified primarily as:",o:["A short-day plant","A long-day plant","A day-neutral plant in all cultivars","A plant requiring continuous illumination for floral induction"],a:0,e:"Chrysanthemum is a short-day (more precisely, long-night) plant. Flower initiation is promoted when the uninterrupted dark period exceeds a cultivar-dependent critical duration.",r:GUEST_BOOKS.handbook2},
 {q:"Which plant growth regulator is most commonly used to promote adventitious root initiation in many horticultural cuttings?",o:["IBA","GA₃","BAP","Ethephon"],a:0,e:"Indole-3-butyric acid (IBA), an auxin, is widely used to promote adventitious rooting in cuttings. The effective concentration depends on species, tissue maturity and application method.",r:GUEST_BOOKS.propagation+" "+GUEST_BOOKS.handbook1},
 {q:"The capacity of a single living plant cell to regenerate into a complete plant under suitable in-vitro conditions is termed:",o:["Totipotency","Apomixis","Heterosis","Parthenocarpy"],a:0,e:"Totipotency is the developmental potential of a plant cell to regenerate a whole plant under appropriate culture conditions, including suitable nutrients and growth regulators.",r:GUEST_BOOKS.handbook1},
 {q:"Choose the correct general sequence for clonal micropropagation from an explant.",o:["Explant selection and sterilisation → aseptic establishment → multiplication → rooting → acclimatisation","Rooting → field transfer → explant selection → multiplication → sterilisation","Multiplication → field transfer → sterilisation → explant selection → rooting","Acclimatisation → explant selection → rooting → multiplication → aseptic establishment"],a:0,e:"A typical micropropagation pipeline begins with selection and surface sterilisation of the explant, followed by aseptic culture establishment, shoot multiplication, rooting and gradual acclimatisation (hardening) before field transfer.",r:GUEST_BOOKS.handbook1+" "+GUEST_BOOKS.propagation},
 {q:"A diploid crop has two independently assorting gene pairs (A/a and B/b). Assuming complete dominance at both loci, how many distinct genotypic classes are expected in the F₂ generation?",o:["9","16","6","4"],a:0,e:"For each locus, the F₂ generation has three genotypic classes (AA, Aa, aa). With two independently assorting loci, the number of combined genotypic classes is 3² = 9.",r:GUEST_BOOKS.breeding},
 {q:"In a diallel mating design involving 8 parents, with selfings and reciprocal crosses excluded, how many distinct F₁ crosses are possible?",o:["28","56","64","16"],a:0,e:"When reciprocals are excluded, the number of unique pairwise crosses is n(n−1)/2. For 8 parents: 8 × 7 ÷ 2 = 28.",r:GUEST_BOOKS.breeding},
 {q:"Colchicine induces chromosome doubling primarily by:",o:["Disrupting spindle microtubule formation and preventing normal chromosome segregation","Increasing crossing-over during pachytene","Promoting DNA methylation at centromeres","Stimulating cytokinesis without affecting mitosis"],a:0,e:"Colchicine binds tubulin and disrupts microtubule polymerisation, interfering with spindle formation. Chromosomes may replicate but fail to segregate normally, producing chromosome-doubled cells.",r:GUEST_BOOKS.breeding},
 {q:"The principal objective of backcross breeding is to:",o:["Transfer one or a few desired genes into an otherwise well-adapted recurrent parent","Create a completely novel population without retaining either parent","Increase heterozygosity at every locus over several generations","Select only for traits with very low heritability without a recurrent parent"],a:0,e:"Backcross breeding transfers a target gene (for example, disease resistance) from a donor into a recurrent parent while recovering most of the recurrent parent's genetic background through repeated backcrossing and selection.",r:GUEST_BOOKS.breeding},
 {q:"In the pedigree method of breeding self-pollinated crops, selection and records of ancestry are normally maintained:",o:["From segregating generations, with individual plant and family records","Only after a variety has been released","Only in the parental F₁ plants, with no later records","Only in the final bulk seed lot"],a:0,e:"The pedigree method records ancestry and selection history from segregating generations, enabling breeders to trace superior plants and evaluate their progenies/families through successive generations.",r:GUEST_BOOKS.breeding},
 {q:"Which statement best explains the use of genetic male sterility in hybrid seed production?",o:["It prevents functional pollen production in the female parent and can reduce the need for manual emasculation","It makes every plant in the hybrid completely seedless","It converts all cross-pollinated crops into apomictic crops","It ensures that the male parent cannot transmit nuclear genes"],a:0,e:"A male-sterile female line does not produce functional pollen, so cross-pollination by the designated male parent can produce hybrid seed without routine manual emasculation. The system still requires control of the pollen parent and seed purity.",r:GUEST_BOOKS.breeding+" "+GUEST_BOOKS.handbook1},
 {q:"In sporophytic or gametophytic self-incompatibility systems, the central biological outcome is that:",o:["Self or genetically incompatible pollen is rejected, reducing self-fertilisation","All pollen grains are prevented from germinating on every stigma","Only pollen from the same plant can fertilise the ovules","Fertilisation occurs before pollination"],a:0,e:"Self-incompatibility is a genetically controlled pollen–pistil recognition system that prevents fertilisation by self or incompatible pollen and promotes outcrossing.",r:GUEST_BOOKS.breeding},
 {q:"Which pairing of nutrient and its characteristic deficiency symptom is correct?",o:["Iron — interveinal chlorosis appearing first on young leaves","Magnesium — interveinal chlorosis appearing first on the youngest leaves","Nitrogen — marginal scorch restricted to old leaves only","Potassium — uniform chlorosis beginning at the shoot apex"],a:0,e:"Iron is relatively immobile in plants, so deficiency commonly appears first as interveinal chlorosis in young leaves. Magnesium is mobile and deficiency generally appears first on older leaves.",r:GUEST_BOOKS.nutrition+" "+GUEST_BOOKS.handbook1},
 {q:"Which statement best describes the major physiological roles of potassium in horticultural crops?",o:["Stomatal regulation, osmotic balance and activation of numerous enzymes","It forms the central atom of chlorophyll and is a structural component of DNA","It is incorporated into the peptide backbone of all proteins","It is the main constituent of middle lamella pectin"],a:0,e:"Potassium is important in osmotic regulation, stomatal movement, enzyme activation and assimilate transport. Magnesium is the central atom of chlorophyll; calcium is important in cell-wall structure and signalling.",r:GUEST_BOOKS.nutrition+" "+GUEST_BOOKS.handbook1},
 {q:"Which statement about ethylene and 1-methylcyclopropene (1-MCP) is correct?",o:["1-MCP binds to ethylene receptors and delays ethylene responses in treated produce","1-MCP is an ethylene-releasing compound that accelerates ripening","1-MCP directly converts starch into sucrose in all fruits","1-MCP is a fungicide that sterilises the fruit surface"],a:0,e:"1-MCP binds to ethylene receptors and inhibits ethylene perception for a period, delaying ripening and senescence in appropriately treated commodities. It is not an ethylene-releasing agent or a surface fungicide.",r:GUEST_BOOKS.postharvest},
 {q:"Controlled-atmosphere storage differs from ordinary cold storage because it:",o:["Maintains a deliberately modified O₂/CO₂ atmosphere, monitored and adjusted during storage","Uses only a higher temperature to accelerate ripening uniformly","Stores produce in complete vacuum irrespective of commodity tolerance","Relies exclusively on increasing ethylene concentration"],a:0,e:"Controlled-atmosphere storage regulates oxygen and carbon-dioxide concentrations, together with temperature and humidity, to slow respiration and senescence. Gas levels must remain within commodity-specific tolerance limits to avoid anaerobic injury.",r:GUEST_BOOKS.postharvest},
 {q:"Which set of handling conditions generally minimizes transpiration-driven water loss from fresh leafy vegetables after harvest?",o:["Low temperature, high relative humidity and reduced air movement","High temperature, low relative humidity and strong air movement","High temperature and low relative humidity in open trays","Direct sunlight with continuous warm-air circulation"],a:0,e:"Water loss is driven by the vapour-pressure gradient between produce and surrounding air. Lower temperature, high relative humidity and reduced air movement reduce the gradient and slow transpiration.",r:GUEST_BOOKS.postharvest+" "+GUEST_BOOKS.handbook2},
 {q:"A climacteric fruit is harvested mature-green for distant marketing. Which post-harvest pattern is most expected during normal ripening?",o:["A respiratory rise accompanied by ethylene-associated ripening changes","An irreversible cessation of respiration before colour change","No measurable change in cell-wall metabolism","Ripening only after seed germination"],a:0,e:"Climacteric fruits show a characteristic rise in respiration during ripening, associated with ethylene production/action and changes in firmness, colour, aroma and soluble solids.",r:GUEST_BOOKS.postharvest+" "+GUEST_BOOKS.fruit},
 {q:"In a fresh-produce pack, excessive film impermeability causes oxygen to fall too low. Which consequence is the greatest concern?",o:["Anaerobic respiration and development of off-flavours","A complete prevention of all microbial growth without quality effects","A guaranteed increase in vitamin C in every commodity","Permanent prevention of water loss without physiological injury"],a:0,e:"If oxygen falls below a commodity's tolerance threshold, fermentation/anaerobic metabolism can develop and cause off-flavours and tissue injury. Packaging permeability must be matched to commodity respiration and storage temperature.",r:GUEST_BOOKS.postharvest},
 {q:"Which pair of maturity indices is most useful for commercial harvest decisions in mango when combined with cultivar- and market-specific standards?",o:["Fruit shape/shoulder development and pulp/stone development, supported by specific gravity or dry-matter criteria","Leaf colour and current shoot length only","Seed coat colour of unrelated weeds in the orchard","Number of irrigation events since flowering, used alone"],a:0,e:"Mango maturity is assessed with a combination of external and internal indices such as fruit shape and shoulder development, pulp/stone development, specific gravity and dry matter. A single universal indicator is not reliable for all cultivars and markets.",r:GUEST_BOOKS.fruit+" "+GUEST_BOOKS.postharvest},
 {q:"A one-hectare orchard is planted at 6 m × 6 m square spacing. Ignoring paths and boundary losses, what is the approximate number of planting positions?",o:["278","321","192","462"],a:0,e:"At square spacing, area allotted per tree = 6 × 6 = 36 m². Therefore 10,000 ÷ 36 = 277.78, or approximately 278 planting positions per hectare.",r:GUEST_BOOKS.handbook1},
 {q:"Which statement best differentiates apomixis from parthenocarpy?",o:["Apomixis is seed/embryo formation without fertilisation; parthenocarpy is fruit development without fertilisation","Apomixis is fruit formation without pollination; parthenocarpy is pollen-tube growth without fertilisation","Both terms describe only vegetative propagation by cuttings","Parthenocarpy is embryo formation without meiosis, whereas apomixis is seedless fruit formation"],a:0,e:"Apomixis concerns asexual seed or embryo formation without fertilisation. Parthenocarpy concerns fruit development without fertilisation and commonly results in seedless fruit.",r:GUEST_BOOKS.handbook1+" "+GUEST_BOOKS.breeding},
 {q:"A horticultural crop has a diploid chromosome number of 2n = 48. A normal reduced gamete from that crop is expected to contain:",o:["24 chromosomes","48 chromosomes","12 chromosomes","96 chromosomes"],a:0,e:"Reduction division halves the chromosome number. A normal haploid gamete therefore contains n = 48 ÷ 2 = 24 chromosomes.",r:GUEST_BOOKS.breeding+" "+GUEST_BOOKS.handbook1},
 {q:"Which general rule is most appropriate when selecting a rootstock for a commercial fruit orchard?",o:["Rootstock should be compatible with the scion and adapted to the site's soil, climate and major biotic constraints","Rootstock should always be genetically identical to the scion","Rootstock choice should be based only on seed size","A rootstock with the highest vigour is always preferable, regardless of spacing or soil"],a:0,e:"Rootstock choice requires graft compatibility and adaptation to the target site, including soil conditions, climate, vigour control and resistance/tolerance to important pests or diseases. There is no universally best rootstock.",r:GUEST_BOOKS.fruit+" "+GUEST_BOOKS.propagation+" "+GUEST_BOOKS.handbook1},
 {q:"In orchard layout, the primary advantage of a hexagonal system over a square system at the same spacing between adjacent plants is that it:",o:["Accommodates more plants per unit area through a more efficient use of ground space","Eliminates the need for irrigation channels and roads","Guarantees uniform light interception at every latitude","Requires no boundary adjustment on irregular plots"],a:0,e:"The hexagonal system uses an equilateral-triangle arrangement and accommodates about 15.5% more plants than square planting at the same nearest-neighbour spacing, before allowing for roads and boundaries.",r:GUEST_BOOKS.handbook1},
 {q:"A guava lot intended for long-distance shipment is harvested at mature-green stage. Which sequence is most appropriate immediately after harvest?",o:["Gentle field handling → removal of field heat → sorting/grading → suitable packaging → temperature-managed transport","Ripen fully in direct sun → wash roughly → heap in a deep sack → dispatch","Apply ethylene immediately → expose to high temperature → pack wet fruit tightly","Delay shade and cooling until the fruit reaches the wholesale market"],a:0,e:"Good post-harvest practice begins with gentle handling and shade, followed by prompt removal of field heat, sorting/grading, suitable packaging and a temperature-managed chain. The exact cooling and storage conditions must be commodity-specific.",r:GUEST_BOOKS.postharvest+" "+GUEST_BOOKS.fruit},
 {q:"Which explanation best accounts for the higher chilling sensitivity of many tropical fruits compared with temperate fruits?",o:["Their tissues can suffer membrane and metabolic injury at temperatures above the freezing point but below their safe storage range","Tropical fruits contain no water and therefore freeze at room temperature","Chilling injury occurs only when produce is stored above 40°C","All tropical fruits are immune to low-temperature disorders"],a:0,e:"Chilling injury is a non-freezing low-temperature disorder. Sensitive tropical commodities may develop pitting, browning, uneven ripening or decay at temperatures that are too low for that commodity even though the tissue is not frozen.",r:GUEST_BOOKS.postharvest+" "+GUEST_BOOKS.handbook2}
];
// Keep the trial at exactly 50 questions; remove introductory recall items.
guestDemoQuestions.splice(14,1);
guestDemoQuestions.splice(27,6);
function guestTimerChanged(){const t=document.getElementById("guestTimerMinutes"),c=document.getElementById("guestTimerEnabled");if(t&&c)t.disabled=!c.checked;}
let guestDemoDrafts={},guestDemoSubmitted={},guestDemoIndex=0,guestDemoTimer=null,guestDemoTimeLeft=0,guestDemoFinished=false,guestDemoTimerEnabled=false,guestDemoNegativeMarking=false;
const guestDemoTotal=50;
const guestDemoGuavaSvg='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 188" role="img" aria-label="Illustration of a longitudinally cut guava fruit"><defs><linearGradient id="gskin" x2="1" y2="1"><stop stop-color="#a5c96a"/><stop offset="1" stop-color="#547b36"/></linearGradient><linearGradient id="gflesh" x2="0" y2="1"><stop stop-color="#fff8df"/><stop offset="1" stop-color="#ead9a9"/></linearGradient></defs><ellipse cx="160" cy="99" rx="133" ry="76" fill="url(#gskin)" stroke="#d3e4a0" stroke-width="3"/><ellipse cx="160" cy="99" rx="115" ry="60" fill="url(#gflesh)" stroke="#c6b783" stroke-width="2"/><ellipse cx="160" cy="100" rx="70" ry="39" fill="#f4e6c4" stroke="#d1bd8d" stroke-width="2"/><g fill="#b98d4c" stroke="#8e6739" stroke-width="1"><ellipse cx="125" cy="83" rx="6" ry="3.8"/><ellipse cx="143" cy="75" rx="6" ry="3.8"/><ellipse cx="163" cy="79" rx="6" ry="3.8"/><ellipse cx="184" cy="84" rx="6" ry="3.8"/><ellipse cx="202" cy="94" rx="6" ry="3.8"/><ellipse cx="116" cy="103" rx="6" ry="3.8"/><ellipse cx="137" cy="111" rx="6" ry="3.8"/><ellipse cx="158" cy="98" rx="6" ry="3.8"/><ellipse cx="177" cy="112" rx="6" ry="3.8"/><ellipse cx="196" cy="108" rx="6" ry="3.8"/><ellipse cx="147" cy="128" rx="6" ry="3.8"/><ellipse cx="171" cy="129" rx="6" ry="3.8"/></g><path d="M153 24 Q160 13 171 22" fill="none" stroke="#6f5433" stroke-width="7" stroke-linecap="round"/></svg>';
function clearGuestDemoTimer(){if(guestDemoTimer){clearInterval(guestDemoTimer);guestDemoTimer=null}}
function guestDemoSetup(){
 clearGuestDemoTimer();guestDemoFinished=false;
 setPage('<button class="back" onclick="home()">← Home</button><div class="hero"><div class="eyebrow">Free practice trial</div><h1>🌱 Horticulture Master Challenge</h1><p>50 challenging questions with explanations and a review of answers at the end.</p><div class="stats"><div class="stat"><b>50</b><span>Questions</span></div><div class="stat"><b>50</b><span>Marks (default)</span></div><div class="stat"><b>Optional</b><span>Timer</span></div></div></div><div class="panel guest-config"><label class="guest-check"><input id="guestTimerEnabled" type="checkbox" onchange="guestTimerChanged()"> Enable timer (optional)</label><label class="sub" for="guestTimerMinutes">TIME LIMIT</label><select id="guestTimerMinutes" class="field" disabled><option value="30">30 minutes</option><option value="45" selected>45 minutes</option><option value="60">60 minutes</option><option value="90">90 minutes</option></select><label class="guest-check"><input id="guestNegMarking" type="checkbox"> Use +4 / −1 marking (optional)</label><p class="muted">Without negative marking: +1 for a correct answer and 0 for an incorrect or unanswered question. Your demo does not use coins or affect your paid-test history.</p><button class="btn guest-cta" style="width:100%" onclick="guestDemoStart()">Start free trial →</button></div>');
}
function guestDemoStart(){
 clearGuestDemoTimer();guestDemoDrafts={};guestDemoSubmitted={};guestDemoIndex=0;guestDemoFinished=false;
 guestDemoTimerEnabled=!!document.getElementById("guestTimerEnabled")?.checked;
 guestDemoNegativeMarking=!!document.getElementById("guestNegMarking")?.checked;
 guestDemoTimeLeft=guestDemoTimerEnabled?Number(document.getElementById("guestTimerMinutes")?.value||45)*60:0;
 renderGuestDemo();
 if(guestDemoTimerEnabled){
  guestDemoTimer=setInterval(function(){
   if(guestDemoFinished){clearGuestDemoTimer();return}
   guestDemoTimeLeft=Math.max(0,guestDemoTimeLeft-1);
   const el=document.getElementById("guestTimer");if(el)el.textContent=guestDemoClock();
   if(guestDemoTimeLeft<=0)guestDemoFinish(true);
  },1000);
 }
}
function guestDemoClock(){return String(Math.floor(guestDemoTimeLeft/60)).padStart(2,"0")+":"+String(guestDemoTimeLeft%60).padStart(2,"0")}
function guestDemoIsCorrect(i){
 const q=guestDemoQuestions[i],v=guestDemoDrafts[i];
 return v!==undefined&&v!==null&&Number(v)===q.a;
}
function guestDemoCorrectText(q){return String.fromCharCode(65+q.a)+". "+q.o[q.a]}
function guestDemoCounts(){
 let correct=0,wrong=0,answered=0;
 guestDemoQuestions.forEach((q,i)=>{if(guestDemoSubmitted[i]){answered++;if(guestDemoIsCorrect(i))correct++;else wrong++}});
 const skipped=guestDemoTotal-answered,score=guestDemoNegativeMarking?correct*4-wrong:correct;
 return {correct,wrong,answered,skipped,score,maximum:guestDemoNegativeMarking?guestDemoTotal*4:guestDemoTotal};
}
function guestDemoPick(i){if(guestDemoSubmitted[guestDemoIndex])return;guestDemoDrafts[guestDemoIndex]=i;renderGuestDemo()}
function guestDemoCheck(){
 const i=guestDemoIndex,v=guestDemoDrafts[i];
 if(v===undefined||v===null){alert("Please select one of the four options.");return}
 guestDemoSubmitted[i]=true;renderGuestDemo();
}
function guestDemoGo(i){if(i<0||i>=guestDemoTotal)return;guestDemoIndex=i;renderGuestDemo()}
function guestDemoMove(delta){guestDemoGo(guestDemoIndex+delta)}
function guestDemoFinish(auto=false){
 if(guestDemoFinished)return;
 const pending=guestDemoQuestions.filter((q,i)=>!guestDemoSubmitted[i]).length;
 if(!auto&&pending&&!confirm("You have "+pending+" unanswered questions. Finish the demo now?"))return;
 guestDemoFinished=true;clearGuestDemoTimer();
 const c=guestDemoCounts(),pct=Math.round(c.correct/guestDemoTotal*100);
 const review=guestDemoQuestions.map((q,i)=>{
  if(guestDemoSubmitted[i]&&guestDemoIsCorrect(i))return "";
  return '<div class="panel"><div class="sub">QUESTION '+(i+1)+'</div><b>'+esc(q.q)+'</b><p class="muted">Correct answer: '+esc(guestDemoCorrectText(q))+'</p><p>'+esc(q.e)+'</p><p class="guest-bookref"><b>Book reference:</b> '+esc(q.r)+'</p></div>';
 }).filter(Boolean).join("");
 setPage('<button class="back" onclick="home()">← Home</button><div class="hero"><div class="eyebrow">'+(auto?"Time is up · Demo submitted":"Challenge complete")+'</div><h1>🌟 Your result</h1><p>You attempted '+c.answered+' of '+guestDemoTotal+' questions.</p><div class="stats"><div class="stat"><b>'+c.score+'</b><span>Total marks</span></div><div class="stat"><b>'+c.correct+'</b><span>Correct</span></div><div class="stat"><b>'+c.wrong+'</b><span>Incorrect</span></div><div class="stat"><b>'+c.skipped+'</b><span>Unanswered</span></div></div><div class="bar"><i style="width:'+pct+'%"></i></div><p>'+pct+'% correct · Maximum marks '+c.maximum+'</p></div><div class="hero-actions"><button class="btn guest-cta" onclick="guestDemoSetup()">Try again</button><button class="btn secondary" onclick="showPractice()">Explore question bank</button></div><div class="sectionhead"><h2>Review & explanations</h2><span class="pill">'+(review?"For revision":"All correct")+'</span></div>'+(review||'<div class="panel">Excellent! All your submitted answers are correct.</div>')+'<div class="panel"><p class="muted">This free demo does not use coins and does not affect your paid test history or leaderboard.</p></div>');
}
function renderGuestDemo(){
 if(guestDemoFinished)return;
 const q=guestDemoQuestions[guestDemoIndex],i=guestDemoIndex,submitted=!!guestDemoSubmitted[i],draft=guestDemoDrafts[i],correct=submitted&&guestDemoIsCorrect(i),counts=guestDemoCounts();
 const options=q.o.map((v,j)=>'<button class="option '+(Number(draft)===j?"selected":"")+'" '+(submitted?'disabled':'')+' aria-pressed="'+(Number(draft)===j)+'" onclick="guestDemoPick('+j+')">'+String.fromCharCode(65+j)+'. '+esc(v)+'</button>').join("");
 const listHtml=q.l1&&q.l2?'<div class="guest-match"><div><b>List I</b>'+q.l1.map((x,j)=>'<div class="guest-match-row">'+esc(x)+'</div>').join("")+'</div><div><b>List II</b>'+q.l2.map((x,j)=>'<div class="guest-match-row">'+esc(x)+'</div>').join("")+'</div></div>':"";
 const imageHtml=q.image?'<div class="guest-question-image">'+guestDemoGuavaSvg+'</div>':"";
 const feedback=submitted?'<div class="panel guest-feedback"><b style="color:'+(correct?'#e7c56d':'#ffaaa0')+'">'+(correct?(guestDemoNegativeMarking?"Correct! +4 marks":"Correct! +1 mark"):(guestDemoNegativeMarking?"Incorrect. −1 mark":"Incorrect. 0 marks"))+'</b><p>Correct answer: '+esc(guestDemoCorrectText(q))+'</p><p>'+esc(q.e)+'</p><p class="guest-bookref"><b>Book reference:</b> '+esc(q.r)+'</p></div>':"";
 const timer=guestDemoTimerEnabled?'<span class="pill" id="guestTimer">'+guestDemoClock()+'</span>':'<span class="pill">Untimed</span>';
 const previous=i>0?'<button class="btn secondary" onclick="guestDemoMove(-1)">← Previous</button>':'<span></span>';
 const next=i<guestDemoTotal-1?'<button class="btn secondary" onclick="guestDemoMove(1)">Next →</button>':'<button class="btn guest-cta" onclick="guestDemoFinish()">Finish trial</button>';
 setPage('<button class="back" onclick="home()">← Home</button><div class="sectionhead"><h2>🌱 Free Trial</h2>'+timer+'</div><div class="testrow sub"><span>Question '+(i+1)+' / '+guestDemoTotal+'</span><span>Score: '+counts.score+'</span></div><div class="bar"><i style="width:'+((i+1)/guestDemoTotal*100)+'%"></i></div><div class="panel"><div class="qtext">'+(i+1)+'. '+esc(q.q)+'</div>'+imageHtml+listHtml+options+feedback+(!submitted?'<button class="btn guest-cta" style="width:100%;margin-top:12px" onclick="guestDemoCheck()">Save answer</button>':'')+'</div><div class="testrow sub"><span>'+counts.answered+' answered · '+counts.skipped+' remaining</span><span>'+counts.correct+' correct · '+counts.wrong+' incorrect</span></div><div class="hero-actions" style="justify-content:space-between">'+previous+next+'</div><div class="sectionhead"><h2>Question navigator</h2><span class="sub">Tap a number</span></div><div class="guest-qgrid">'+guestDemoQuestions.map((item,j)=>'<button class="guest-qnum '+(j===i?"current ":"")+(guestDemoSubmitted[j]?"done":"")+'" onclick="guestDemoGo('+j+')" aria-label="Go to question '+(j+1)+'">'+(j+1)+'</button>').join("")+'</div><div class="panel"><p class="muted">Unanswered questions receive zero marks. Answers are locked after saving. Use the number grid to move between questions.</p></div>');
}

async function loadHome(){try{let d=await api("/api/dashboard");userName=d.name||"Student";isAdmin=!!d.admin;miniappPrime=!!d.miniapp_prime;window.hmEffects={...(d.effects||{}),snow:true};createEffects();phoneVerified=!!d.phone_verified;phoneMasked=d.phone_masked||"";streak=Number(d.streak||0);userXP=Number(d.xp||0);userPlayed=Number(d.played||0);userPhoto=(tg.initDataUnsafe&&tg.initDataUnsafe.user&&tg.initDataUnsafe.user.photo_url)||"";let av=document.getElementById("avatar");av.classList.toggle("prime",miniappPrime);if(userPhoto)av.innerHTML='<img src="'+esc(userPhoto)+'" alt="'+esc(userName)+'" style="width:100%;height:100%;border-radius:50%;object-fit:cover">';else av.textContent=(userName[0]||"H").toUpperCase();let t=await api("/api/mock/tests?kind=full_mock");tests=t.tests||[];pingPresence();setInterval(pingPresence,30000)}catch(e){userName="Guest";tests=[]}await Promise.all([home(),loadAnnouncements()]);await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));hideSplash()}
function showPractice(){navActive(1);setPage('<button class="back" onclick="home()">← Home</button><div class="sectionhead"><h2>📚 Horticulture Practice Hub</h2><span class="pill">10-question drills</span></div>'+(isAdmin?'<button class="btn secondary" style="width:100%;margin:8px 0" onclick="practiceAdminPanel()">＋ Upload / Manage Question Bank & PYQs</button>':'')+'<div class="grid"><div class="tile" onclick="showPYQ()"><div class="ico">📜</div><b>Previous Year Questions</b><small>ICAR JRF • SRF • ASRB NET</small></div><div class="tile" onclick="showFlashcards()"><div class="ico">🃏</div><b>Flashcards</b><small>Scientific names, families, varieties</small></div></div><button class="btn secondary" style="width:100%;margin:12px 0" onclick="showHandbookSeries()">📘 Handbook of Horticulture · JRF/SRF 12 Sets</button><div class="sectionhead" style="margin-top:20px"><h2>Topic-wise Mini Quizzes</h2><span class="sub">10 questions each</span></div><div id="topics" class="panel">Loading subjects…</div>');api("/api/practice/topics").then(d=>{let el=document.getElementById("topics");if(!el)return;let a=d.topics||[];if(!a.length){el.innerHTML="<b>Practice questions are being added.</b><p class=muted>Pomology, Olericulture, Floriculture and Post-Harvest Technology will appear here.</p>";return}el.innerHTML=a.map(x=>'<div class="testrow" style="padding:10px 0;border-bottom:1px solid #ffffff15"><div><b>'+esc(x.topic)+'</b><p class="muted">'+x.count+' questions available</p></div>'+(x.is_locked?'<span class="pill">⭐ Prime · Locked</span>':(x.count?'<button class="btn" data-topic="'+esc(x.topic)+'" onclick="startPractice(this.dataset.topic)">Start →</button>':'<span class="pill">Coming Soon</span>'))+'</div>').join("")}).catch(e=>{let el=document.getElementById("topics");if(el)el.textContent=e.message})}
function startPractice(topic,query="",limit=10){practiceTopic=topic||(query.includes("type=truefalse")?"Horti Rapid Fire":query.includes("type=origin")?"Crop Origin Match":"Previous Year Questions");practiceScore=0;practiceIndex=0;practiceAnswered=false;api("/api/practice/questions?topic="+encodeURIComponent(topic)+query+"&limit="+Math.max(1,Math.min(50,Number(limit)||10))).then(d=>{practiceQs=d.questions||[];if(topic.startsWith("Handbook JRF/SRF · Set "))practiceQs.sort((a,b)=>Number(a.order_index||0)-Number(b.order_index||0));if(!practiceQs.length){alert("This set has not been uploaded yet.");return}renderPractice()}).catch(e=>{if(e.message==="premium_required")showPrimePlans();else alert(e.message)})}
function renderPractice(){let q=practiceQs[practiceIndex];if(!q)return;setPage('<button class="back" onclick="showPractice()">← Practice Hub</button><div class="sectionhead"><h2>'+esc(practiceTopic)+'</h2><span class="pill">'+(practiceIndex+1)+' / '+practiceQs.length+'</span></div><div class="bar"><i style="width:'+((practiceIndex+1)/practiceQs.length*100)+'%"></i></div><div class="panel" style="'+(q.is_golden?'border:1px solid #d4a72c;box-shadow:0 0 18px #d4a72c55;background:linear-gradient(145deg,#2b230d,#10251b)':'')+'">'+(q.is_golden?'<div style="color:#ffd700;font-weight:900;text-shadow:0 0 9px #ffd70088;margin-bottom:8px">✨ GOLDEN QUESTION ✨</div>':'')+'<div class="sub">QUESTION '+(practiceIndex+1)+'</div>'+(q.photo_url?'<img src="'+esc(q.photo_url)+'" alt="Question image" style="display:block;width:100%;max-height:280px;object-fit:contain;border-radius:13px;margin:10px 0;background:#0a1a12">':'')+renderQuestionStem(q)+''+(q.options||[]).map((o,i)=>'<button class="option" id="pracopt'+i+'" onclick="answerPractice('+i+')">'+String.fromCharCode(65+i)+'. '+esc(o)+'</button>').join("")+'<div id="pracfeedback" class="muted" style="margin-top:12px"></div><button id="pracnext" class="btn" style="width:100%;margin-top:14px" disabled onclick="nextPractice()">'+(practiceIndex===practiceQs.length-1?"Finish drill":"Next question →")+'</button></div>')}
function answerPractice(i){if(practiceAnswered)return;practiceAnswered=true;let q=practiceQs[practiceIndex],ok=Array.isArray(q.correct)?q.correct.includes(i):Number(q.correct)===i;if(ok)practiceScore++;(q.options||[]).forEach((o,j)=>{let el=document.getElementById("pracopt"+j);if(el){el.disabled=true;if(Array.isArray(q.correct)?q.correct.includes(j):Number(q.correct)===j)el.style.borderColor="#8fe7a1";else if(j===i)el.style.borderColor="#e58f80"}});let fb=document.getElementById("pracfeedback");if(fb)fb.innerHTML=(ok?"<b style=color:#9bea9a>Correct! ✓</b>":"<b style=color:#ffb6a9>Incorrect</b>")+"<p>Correct answer: "+esc(Array.isArray(q.correct)?q.correct.map(x=>q.options[x]).join(", "):q.options[Number(q.correct)]||q.correct)+"</p>"+(q.explanation?'<p>'+esc(q.explanation)+'</p>':"")+(q.book_reference?'<p class="guest-bookref"><b>Book reference:</b> '+esc(q.book_reference)+'</p>':q.page_reference?'<p class="guest-bookref"><b>Book reference:</b> '+esc(q.page_reference)+'</p>':"");let n=document.getElementById("pracnext");if(n)n.disabled=false}
function nextPractice(){if(!practiceAnswered)return;practiceIndex++;practiceAnswered=false;if(practiceIndex>=practiceQs.length){api("/api/practice/complete",{score:practiceScore,total:practiceQs.length}).catch(()=>{});setPage('<button class="back" onclick="showPractice()">← Practice Hub</button><div class="hero"><div class="eyebrow">Drill completed</div><h1>Good work! 🌱</h1><div style="font-size:36px;color:var(--gold);font-weight:900">'+practiceScore+' / '+practiceQs.length+'</div><p>Your practice score</p></div><button class="btn" style="width:100%;margin-top:16px" onclick="startPractice(\''+esc(practiceTopic)+'\',\'\',50)">Retry set</button>');return}renderPractice()}
async function showHandbookSeries(){
 navActive(1);
 setPage('<button class="back" onclick="showPractice()">← Practice Hub</button><div class="hero"><div class="eyebrow">ICAR JRF / SRF preparation</div><h1>📘 Handbook of Horticulture</h1><p>12 sets · 50 questions per set · explanations with printed-page references.</p><div class="stats"><div class="stat"><b>600</b><span>Total questions</span></div><div class="stat"><b>50</b><span>Per set</span></div><div class="stat"><b>11</b><span>Prime sets</span></div></div></div><div id="handbookSetList" class="panel" style="margin-top:16px">Loading sets…</div>');
 try{
  const d=await api("/api/practice/topics"),byName=new Map((d.topics||[]).map(x=>[x.topic,x])),box=document.getElementById("handbookSetList");if(!box)return;
  const names=Array.from({length:12},(_,i)=>"Handbook JRF/SRF · Set "+String(i+1).padStart(2,"0"));
  box.innerHTML=names.map((name,i)=>{
   const x=byName.get(name)||{count:0,access_tier:i===0?"public":"premium",is_locked:i>0&&!miniappPrime&&!isAdmin};
   const locked=i>0&&!miniappPrime&&!isAdmin&&x.access_tier==="premium";
   const label=i===0?"FREE":"⭐ PRIME";
   const action=Number(x.count)>=50?(locked?'<button class="btn" onclick="showPrimePlans()">Unlock →</button>':'<button class="btn" data-topic="'+esc(name)+'" onclick="startPractice(this.dataset.topic,\'\',50)">Start set →</button>'):'<span class="pill">Awaiting import</span>';
   return '<div class="testrow" style="padding:13px 0;border-bottom:1px solid #ffffff16"><div style="min-width:0"><b>'+esc(name.replace("Handbook JRF/SRF · ","Set "))+'</b><p class="muted">'+(x.count||0)+'/50 questions · '+label+'</p></div>'+action+'</div>';
  }).join("");
 }catch(e){const box=document.getElementById("handbookSetList");if(box)box.textContent=e.message||"Unable to load sets."}
}
function showPYQ(){setPage('<button class="back" onclick="showPractice()">← Practice Hub</button><h2>📜 Previous Year Questions</h2>'+(isAdmin?'<button class="btn secondary" style="width:100%;margin:8px 0" onclick="practiceAdminPanel()">＋ Upload / Manage PYQs</button>':'')+'<p class="muted">Practice uploaded previous-year questions by exam and year. Explanations are shown only when provided with a question.</p><select id="pyqexam" class="field"><option value="">All exams</option><option>ICAR JRF</option><option>ICAR SRF</option><option>ASRB NET</option></select><select id="pyqyear" class="field"><option value="">All years</option>'+Array.from({length:15},(_,i)=>'<option>'+(2026-i)+'</option>').join("")+'</select><button class="btn" style="width:100%" onclick="loadPYQ()">Find questions</button><div id="pyqstatus" class="muted"></div>')}
function loadPYQ(){let e=document.getElementById("pyqexam").value,y=document.getElementById("pyqyear").value;startPractice("",(e?"&exam="+encodeURIComponent(e):"")+(y?"&year="+y:""))}
function showFlashcards(){navActive(1);setPage('<button class="back" onclick="home()">← Home</button><div class="sectionhead"><h2>🃏 Flash Cards</h2><span class="pill">Community learning</span></div><div class="panel"><b>Create a Flashcard</b><p class="muted">Share important updates, new varieties, scientific names, schemes and exam facts with the community.</p><label class="sub">Question / Front</label><textarea id="newFlashFront" class="field" rows="2" maxlength="240" placeholder="Write your question in English"></textarea><label class="sub">Answer / Back</label><textarea id="newFlashBack" class="field" rows="3" maxlength="500" placeholder="Write the answer in English"></textarea><button class="btn" style="width:100%;margin-top:10px" onclick="addCommunityFlashcard()">＋ Share Flashcard</button><div class="sub" id="flashSubmitStatus"></div></div><div class="grid" style="margin:14px 0"><button class="btn" onclick="loadCommunityFlashcards(false)">🌐 Community Feed</button><button class="btn secondary" onclick="loadCommunityFlashcards(true)">👤 My Flashcards</button></div><div class="sectionhead"><h2 id="communityFlashTitle">Community Flashcards</h2><span class="sub" id="communityFlashCount">Loading…</span></div><div id="communityFlashcards" class="panel">Loading flashcards…</div><div class="panel"><b>📚 Horticulture Master Study Cards</b><p class="muted">Explore admin-published scientific names, families, chromosome numbers and varieties.</p><button class="btn secondary" onclick="showSharedFlashcards()">Open Study Cards</button></div>');loadCommunityFlashcards(false)}
async function addCommunityFlashcard(){let f=document.getElementById("newFlashFront")?.value.trim(),b=document.getElementById("newFlashBack")?.value.trim(),s=document.getElementById("flashSubmitStatus");if(!f||!b){if(s)s.textContent="Enter both a question and an answer.";return}if(s)s.textContent="Sharing…";try{await api("/api/community/flashcards",{front:f,back:b});document.getElementById("newFlashFront").value="";document.getElementById("newFlashBack").value="";if(s)s.textContent="Your flashcard has been shared with the community.";await loadCommunityFlashcards(false)}catch(e){if(s)s.textContent=e.message||"Unable to share this flashcard."}}
async function loadCommunityFlashcards(mine){let box=document.getElementById("communityFlashcards");if(!box)return;let title=document.getElementById("communityFlashTitle"),count=document.getElementById("communityFlashCount");if(title)title.textContent=mine?"My Flashcards":"Community Flashcards";box.textContent="Loading flashcards…";try{let d=await api("/api/community/flashcards"+(mine?"?mine=1":"")),a=d.cards||[];if(count)count.textContent=a.length+" cards";box.innerHTML=a.length?a.map(x=>'<article class="panel" style="margin:0 0 10px"><div class="testrow"><div><b>'+esc(x.name||"Horticulture Learner")+'</b><div class="sub">'+(x.username?"@"+esc(x.username)+" · ":"")+new Date(x.created_at*1000).toLocaleString()+'</div></div><span class="pill">Shared</span></div><div style="margin-top:12px"><div class="eyebrow">QUESTION</div><b>'+esc(x.front)+'</b><div class="eyebrow" style="margin-top:12px">ANSWER</div><p class="muted" style="white-space:pre-wrap">'+esc(x.back)+'</p></div>'+(isAdmin?'<button class="btn secondary" style="margin-top:8px" onclick="deleteCommunityFlashcard(\''+esc(x.id)+'\')">Delete</button>':"")+'</article>').join(""):'<div class="muted">'+(mine?"You have not shared any flashcards yet.":"No community flashcards have been shared yet.")+'</div>'}catch(e){box.textContent=e.message||"Unable to load flashcards."}}
async function deleteCommunityFlashcard(id){if(!isAdmin||!confirm("Delete this community flashcard?"))return;try{await api("/api/admin/community-flashcards/delete",{id:id});loadCommunityFlashcards(false)}catch(e){alert(e.message)}}
function showSharedFlashcards(){api("/api/practice/questions?type=flashcard&limit=50").then(d=>{practiceQs=d.questions||[];practiceIndex=0;if(!practiceQs.length){alert("No study flashcards are available yet.");return}drawFlashcard()}).catch(e=>alert(e.message))}
async function grantMiniPrime(){let uid=document.getElementById("miniPrimeUid")?.value.trim();if(!uid){alert("Enter the Telegram user ID.");return}try{await api("/api/admin/miniapp-prime/activate",{uid:uid,active:true,duration_days:90});alert("⭐ Prime Members activated for 3 months.");document.getElementById("miniPrimeUid").value="";adminPrimeMembers()}catch(e){alert(e.message)}}async function revokeMiniPrime(){let uid=document.getElementById("miniPrimeUid")?.value.trim();if(!uid){alert("Enter the Telegram user ID to remove.");return}if(!confirm("Remove Prime Members access for ID "+uid+"?"))return;try{await api("/api/admin/miniapp-prime/activate",{uid:uid,active:false});alert("Prime Members access removed.");document.getElementById("miniPrimeUid").value=""}catch(e){alert(e.message)}}function showPrimePlans(){navActive(0);setPage('<button class="back" onclick="home()">← Home</button><div class="hero"><div class="eyebrow">Horticulture Master Prime</div><h1>Unlock your full learning potential ⭐</h1><p>Get premium access to exclusive question banks, mock tests and test series.</p></div><div class="section"><div class="sectionhead"><h2>Choose Your Membership</h2><span class="sub">Limited-time launch offer</span></div><div class="panel" style="border:1px solid #d9ad4e;background:linear-gradient(145deg,#302918,#14251b)"><div class="eyebrow">3-MONTH PLAN</div><h2 style="margin:8px 0;font-size:28px;color:#ffe49a">₹149 <del style="font-size:15px;color:#9bb5a5;font-weight:500">₹199</del></h2><p class="muted">Save ₹50 · Full Prime access for 3 months</p><button class="btn" style="width:100%;margin-top:10px" onclick="primeInterest(\'3_month\')">Get 3-Month Plan · ₹149</button></div><div class="panel" style="border:1px solid #d9ad4e;background:linear-gradient(145deg,#302918,#14251b)"><div class="testrow"><div class="eyebrow">8-MONTH PLAN</div><span class="prime-tag">BEST VALUE</span></div><h2 style="margin:8px 0;font-size:28px;color:#ffe49a">₹299 <del style="font-size:15px;color:#9bb5a5;font-weight:500">₹399</del></h2><p class="muted">Save ₹100 · Full Prime access for 8 months</p><button class="btn" style="width:100%;margin-top:10px" onclick="primeInterest(\'8_month\')">Get 8-Month Plan · ₹299</button></div><div class="panel"><b>Prime Membership Benefits</b><p class="muted">• Unlimited premium mock test attempts<br>• Exclusive premium test series and question banks<br>• Access to premium practice content<br>• Learn anytime during your membership</p></div></div>');}async function primeInterest(plan){const plans={"3_month":{label:"3 Months",price:149,original:199},"8_month":{label:"8 Months",price:299,original:399}};const p=plans[plan];if(!p)return;try{await api("/api/prime/interest",{plan:plan})}catch(e){}const msg="Hi, I am interested in the Horticulture Master Prime "+p.label+" Plan (₹"+p.price+"; regular price ₹"+p.original+"). Please share the QR code.";const url="https://t.me/Akash_dwivedii?text="+encodeURIComponent(msg);if(tg&&typeof tg.openTelegramLink==="function")tg.openTelegramLink(url);else window.open(url,"_blank")}async function adminMockAttempts(){if(!isAdmin)return;setPage('<button class="back" onclick="home()">← Home</button><h2>📊 Mock Test Attempts</h2><div id="mockAttemptList" class="panel">Loading attempts…</div>');try{let d=await api("/api/admin/mock-attempts"),el=document.getElementById("mockAttemptList");if(!el)return;let a=d.attempts||[];el.innerHTML='<b>'+a.length+' recent attempts</b>'+(a.map(x=>'<div class="testrow" style="padding:10px 0;border-bottom:1px solid #ffffff18"><div><b>'+esc(x.name)+'</b><p>'+esc(x.title)+'</p><p class="muted">ID: '+esc(x.uid)+' · '+esc(x.status)+' · '+esc(x.when||"")+(x.score!==null?' · Score '+esc(x.score)+' / '+esc(x.maximum):"")+(x.percentage!==null?' · '+Number(x.percentage).toFixed(1)+'%':"")+'</p></div></div>').join('')||'<p>No attempts yet.</p>')}catch(e){let el=document.getElementById("mockAttemptList");if(el)el.textContent=e.message}}async function adminPrimeMembers(){if(!isAdmin)return;setPage('<button class="back" onclick="home()">← Home</button><h2>⭐ Prime Members</h2><div id="primeMembers" class="panel">Loading members…</div>');try{let d=await api("/api/admin/miniapp-prime/list"),el=document.getElementById("primeMembers");if(!el)return;el.innerHTML='<div class="stats"><div class="stat"><b>'+d.active_count+'</b><span>Active</span></div><div class="stat"><b>'+d.total_count+'</b><span>Total records</span></div></div>'+((d.members||[]).map(m=>'<div class="testrow" style="padding:12px 0;border-bottom:1px solid #ffffff18"><div><b>'+esc(m.name)+'</b><p>ID: '+esc(m.uid)+' · '+(m.username?'@'+esc(m.username):'No username')+'</p><p class="muted">'+(m.active?'⭐ ACTIVE':'Expired / Removed')+' · Expires '+(m.expires_at?new Date(m.expires_at*1000).toLocaleDateString():'—')+'</p></div><button class="btn secondary" data-id="'+esc(m.uid)+'" onclick="adminRemovePrime(this.dataset.id)">Remove</button></div>').join('')||'<p>No Prime Members yet.</p>')}catch(e){let el=document.getElementById("primeMembers");if(el)el.textContent=e.message}}async function adminRemovePrime(uid){if(!confirm("Remove Prime access for "+uid+"?"))return;try{await api("/api/admin/miniapp-prime/activate",{uid:uid,active:false});adminPrimeMembers()}catch(e){alert(e.message)}}
async function adminAnnouncements(){if(!isAdmin)return;setPage('<button class="back" onclick="home()">← Home</button><h2>📢 Homepage Announcements</h2><p class="muted">Notices scroll horizontally on the homepage. Use this for quiz schedules, Prime offers, official website updates and important news.</p><input id="noticeId" type="hidden"><textarea id="noticeText" class="field" rows="3" placeholder="Write announcement (max 240 characters)"></textarea><button class="btn" style="width:100%" onclick="saveAnnouncement()">Publish / Update notice</button><div id="noticeList" class="panel">Loading announcements…</div>');loadAdminAnnouncements()}async function loadAdminAnnouncements(){try{let d=await api("/api/admin/announcements"),el=document.getElementById("noticeList");if(!el)return;el.innerHTML='<b>Saved notices</b>'+((d.announcements||[]).map(x=>'<div class="testrow" style="padding:10px 0;border-bottom:1px solid #ffffff18"><span>'+esc(x.message)+'</span><span><button class="btn secondary" data-id="'+esc(x.id)+'" data-message="'+esc(x.message)+'" onclick="editAnnouncement(this.dataset.id,this.dataset.message)">Edit</button> <button class="btn secondary" data-id="'+esc(x.id)+'" onclick="deleteAnnouncement(this.dataset.id)">Delete</button></span></div>').join('')||'<p>No announcements.</p>')}catch(e){let el=document.getElementById("noticeList");if(el)el.textContent=e.message}}function editAnnouncement(id,msg){document.getElementById("noticeId").value=id;document.getElementById("noticeText").value=msg}async function saveAnnouncement(){let message=document.getElementById("noticeText").value.trim(),id=document.getElementById("noticeId").value;if(!message){alert("Write an announcement first.");return}try{await api("/api/admin/announcements/save",{id:id||undefined,message:message,active:true});document.getElementById("noticeId").value="";document.getElementById("noticeText").value="";loadAdminAnnouncements();loadAnnouncements()}catch(e){alert(e.message)}}async function deleteAnnouncement(id){if(!confirm("Delete this announcement?"))return;try{await api("/api/admin/announcements/delete",{id:id});loadAdminAnnouncements();loadAnnouncements()}catch(e){alert(e.message)}}
function adminEffects(){if(!isAdmin)return;let fx=window.hmEffects||{snow:true,stars:true};setPage('<button class="back" onclick="home()">← Home</button><h2>✨ Mini App Visual Effects</h2><div class="panel"><label style="display:flex;align-items:center;gap:12px;padding:12px 0"><input id="snowToggle" type="checkbox" '+(fx.snow?'checked':'')+'> ❄️ Snowfall animation</label><label style="display:flex;align-items:center;gap:12px;padding:12px 0"><input id="starToggle" type="checkbox" '+(fx.stars?'checked':'')+'> ⭐ Starfall animation</label><button class="btn" style="width:100%" onclick="saveEffects()">Save effects settings</button></div>')}async function saveEffects(){let snow=document.getElementById("snowToggle").checked,stars=document.getElementById("starToggle").checked;try{await api("/api/admin/effects",{snow:snow,stars:stars});window.hmEffects={snow:snow,stars:stars};createEffects();alert("Visual effects settings saved.")}catch(e){alert(e.message)}}
async function aiProviderStudio(){if(!isAdmin)return;setPage('<button class="back" onclick="home()">← Home</button><h2>🤖 AI Provider & Model Studio</h2><p class="muted">Gemini, ChatGPT/OpenAI, Claude, Grok, Groq, OpenRouter, Mistral and custom HTTPS-compatible APIs. API keys are encrypted on the server and never displayed again.</p><div class="panel"><label class="sub">AI Provider</label><select id="aiProvider" class="field" onchange="loadAIProviderFields()"></select><label class="sub">Model ID / alias</label><input id="aiModel" class="field" placeholder="Provider model ID or supported alias (Auto only if supported)"><label class="sub">API Base URL (HTTPS)</label><input id="aiBase" class="field" placeholder="Provider default endpoint"><label class="sub">API Key (leave blank to keep saved key)</label><input id="aiKey" class="field" type="password" autocomplete="new-password" placeholder="Paste API key here"><label><input id="aiPublic" type="checkbox"> Allow non-admin users to use Telegram AI assistant</label><div id="aiKeyStatus" class="muted"></div><button class="btn" style="width:100%;margin-top:12px" onclick="saveAIProvider()">Save & Activate Provider</button></div><div id="aiProviderList" class="panel">Loading…</div>');try{let d=await api("/api/admin/ai-settings");window.hmAIProviders=d.providers||[];let sel=document.getElementById("aiProvider");sel.innerHTML=window.hmAIProviders.map(p=>'<option value="'+esc(p.id)+'">'+esc(p.label)+'</option>').join("");sel.value=d.active_provider||"gemini";document.getElementById("aiPublic").checked=!!d.public_enabled;loadAIProviderFields();document.getElementById("aiProviderList").innerHTML="<b>Provider key status</b>"+window.hmAIProviders.map(p=>'<p>'+esc(p.label)+' · '+(p.configured?'Key saved ✓':'Key not configured')+' · '+esc(p.model||'No model selected')+'</p>').join("")}catch(e){let el=document.getElementById("aiProviderList");if(el)el.textContent=e.message}}function loadAIProviderFields(){let p=(window.hmAIProviders||[]).find(x=>x.id===document.getElementById("aiProvider")?.value);if(!p)return;document.getElementById("aiModel").value=p.model||"";document.getElementById("aiBase").value=p.base_url||"";document.getElementById("aiKey").value="";document.getElementById("aiKeyStatus").textContent=p.configured?"API key already saved. Leave blank to keep it.":"No API key saved."}async function saveAIProvider(){let provider=document.getElementById("aiProvider").value,model=document.getElementById("aiModel").value.trim(),base_url=document.getElementById("aiBase").value.trim(),api_key=document.getElementById("aiKey").value,public_enabled=document.getElementById("aiPublic").checked;if(!model){alert("Enter a model ID or provider-supported alias.");return}let saved=(window.hmAIProviders||[]).find(p=>p.id===provider)?.configured;if(!api_key&&!saved){alert("Enter this provider's API key.");return}try{await api("/api/admin/ai-settings",{provider:provider,model:model,base_url:base_url,api_key:api_key,public_enabled:public_enabled});document.getElementById("aiKey").value="";alert("Provider saved and activated. API key is encrypted and hidden.");aiProviderStudio()}catch(e){alert(e.message)}}async function myQuizAdminPanel(){if(!isAdmin){alert("Admin access required");return}setPage('<button class="back" onclick="home()">← Home</button><h2>✏️ Edit Quiz · Section Placement</h2><p class="muted">Choose where each saved Bot quiz appears. Add or remove Test Series, Mini Quiz, PYQ and Mock Test independently; removing one destination will not remove the others.</p><div id="myquizadmin" class="panel">Loading your quizzes…</div>');try{let d=await api("/api/admin/my-quizzes"),el=document.getElementById("myquizadmin");if(!el)return;let a=d.quizzes||[];if(!a.length){el.textContent="No Bot quizzes found.";return}el.innerHTML=a.map(q=>'<div class="panel" style="margin:10px 0"><b>'+esc(q.title)+'</b><p class="muted">'+esc(q.subject)+' · '+q.questions+' questions</p><p class="muted">Current sections: '+((q.assigned_sections||[]).join(", ")||"None")+'</p>'+[['test_series','Test Series'],['mini_quiz','Mini Quiz'],['pyq','PYQ'],['mock_test','Mock Test']].map(([v,l])=>'<label style="display:block;padding:5px 0"><input type="checkbox" class="quizAssign" data-section="'+v+'" data-id="'+esc(q.id)+'" '+((q.assigned_sections||[]).includes(v)?'checked':'')+'> '+l+'</label>').join('')+'<button class="btn" style="width:100%;margin-top:10px" data-id="'+esc(q.id)+'" onclick="saveQuizAssignments(this.dataset.id)">Save section assignments</button></div>').join("")}catch(e){let el=document.getElementById("myquizadmin");if(el)el.textContent=e.message}}async function saveQuizAssignments(id){let nodes=Array.from(document.querySelectorAll(".quizAssign")).filter(x=>x.dataset.id===id),sections=nodes.filter(x=>x.checked).map(x=>x.dataset.section);if(!confirm("Apply these independent quiz sections: "+(sections.join(", ")||"None")+"?"))return;try{await api("/api/admin/my-quiz/manage",{quiz_id:id,action:"assign_sections",sections:sections});alert("Quiz sections updated.");myQuizAdminPanel()}catch(e){alert(e.message)}}async function manageMiniQuiz(id,action){try{await api("/api/admin/my-quiz/manage",{quiz_id:id,action:action});myQuizAdminPanel()}catch(e){alert(e.message)}}function showTests(kind="full_mock"){navActive(1);setPage('<button class="back" onclick="home()">← Home</button><div class="sectionhead"><h2>Tests & Test Series</h2><span class="pill">Exam practice</span></div><div class="hero-actions"><button class="btn '+(kind==='test_series'?'secondary':'')+'" onclick="showTests(\'full_mock\')">Full Mock Tests</button><button class="btn '+(kind==='full_mock'?'secondary':'')+'" onclick="showTests(\'test_series\')">Test Series</button></div><p class="muted">'+(kind==='test_series'?'Subject-wise practice grouped by horticulture science.':'Timed full-length exams with instant reports.')+'</p><div id="testlist"><div class="panel">Loading tests…</div></div>'+(isAdmin?'<div class="panel"><b>Admin tools</b><p class="muted">Upload, edit and lock Test Series categories.</p><button class="btn" style="width:100%;margin:6px 0" onclick="adminPanel()">＋ Manage test uploads</button><button class="btn secondary" style="width:100%;margin:6px 0" onclick="manageSeriesLocks()">🔒 Test Series locks</button></div>':''));let endpoint=kind==='test_series'?"/api/test-series":"/api/mock/tests?kind=full_mock";api(endpoint).then(d=>{let el=document.getElementById("testlist");if(!el)return;let a=d.tests||[];if(!a.length){el.innerHTML='<div class="panel"><b>'+ (kind==='test_series'?'No unlocked Test Series yet':'No Full Mock Tests yet')+'</b><p class="muted">New material will appear when uploaded by the admin.</p></div>';return}if(kind==='test_series'){let cats=['Fruit Science','Vegetable Science','General Horticulture'];el.innerHTML=cats.map(c=>{let group=a.filter(t=>t.series_category===c);return group.length?'<h3>'+esc(categoryLabel(c))+'</h3>'+group.map(renderTestCard).join(''):''}).join('')}else el.innerHTML=a.map(renderTestCard).join('')}).catch(e=>{let el=document.getElementById("testlist");if(el)el.textContent=e.message})}function categoryLabel(c){return c==="Fruit Science"?"Fruit Science (Pomology)":c==="Vegetable Science"?"Vegetable Science (Olericulture)":c}function renderTestCard(t){let upcoming=t.status==="upcoming",premium=t.access_tier==="premium",locked=premium&&!miniappPrime;let label=upcoming?"Upcoming":premium?"⭐ Premium": "🌐 Public";return '<div class="panel '+(premium?"prime-row":"")+'"><div class="testrow"><div><h3>'+esc(t.title)+'</h3><p>'+(t.questions_count||120)+' Questions · '+(t.duration_minutes||120)+' Minutes</p></div><span class="pill">'+label+'</span></div>'+(upcoming?'<button class="btn secondary" style="width:100%;margin-top:14px" disabled>Coming soon</button>':locked?'<button class="btn secondary" style="width:100%;margin-top:14px" onclick="primeInterest()">⭐ Unlock with Prime</button>':'<button class="btn" style="width:100%;margin-top:14px" onclick="startTest(this.dataset.id)" data-id="'+esc(t.id)+'">Start →</button>')+'</div>'}

async function startTest(id){try{let d=await api("/api/mock/start",{test_id:id});attemptId=d.attempt_id;questions=d.questions||[];answers={};current=0;deadline=d.deadline;renderQuestion();clearInterval(timer);timer=setInterval(updateTimer,1000);updateTimer()}catch(e){alert(e.message==="public_mock_attempt_used"?"You have already used your one attempt for this public mock test. Join Prime for unlimited premium mock tests.":e.message)}}
function updateTimer(){let sec=Math.max(0,deadline-Math.floor(Date.now()/1000));let el=document.getElementById("clock");if(el)el.textContent=String(Math.floor(sec/60)).padStart(2,"0")+":"+String(sec%60).padStart(2,"0");if(sec<=0){clearInterval(timer);submitTest(false)}}
function renderQuestionStem(q){let raw=String(q.question||q.text||"").replace(/\r/g,""),parts=raw.split("\n").map(x=>x.trim()).filter(Boolean),isMatch=/List\s*I/i.test(raw)&&/List\s*II/i.test(raw),rows=[];if(isMatch){for(const line of parts){if(!line.includes("|"))continue;let pair=line.split("|");if(pair.length>=2&&/^[A-D][.)]/i.test(pair[0].trim())&&/^\s*[1-4][.)]/.test(pair[1]))rows.push([pair[0].trim(),pair.slice(1).join("|").trim()])}}if(isMatch&&rows.length){let intro=parts.filter(x=>!x.includes("|")&&!/^List\s*I/i.test(x)).join("\n");return (intro?'<div class="qtext" style="white-space:pre-line">'+esc(intro)+'</div>':"")+'<div style="overflow-x:auto;margin:12px 0"><table style="width:100%;border-collapse:collapse;font-size:13px"><thead><tr><th style="text-align:left;padding:9px;border:1px solid #477a4f">List I</th><th style="text-align:left;padding:9px;border:1px solid #477a4f">List II</th></tr></thead><tbody>'+rows.map(r=>'<tr><td style="padding:9px;border:1px solid #345842;vertical-align:top">'+esc(r[0])+'</td><td style="padding:9px;border:1px solid #345842;vertical-align:top">'+esc(r[1])+'</td></tr>').join("")+'</tbody></table></div>'}return '<div class="qtext" style="white-space:pre-line">'+esc(raw)+'</div>';}
function renderQuestion(){let q=questions[current];if(!q)return;let key=String(q.id??current),chosen=answers[key];setPage('<div class="testrow"><span class="pill">MOCK TEST</span><b id="clock" style="color:var(--gold);font-size:19px">120:00</b></div><div class="bar"><i style="width:'+((current+1)/questions.length*100)+'%"></i></div><div class="sub">QUESTION '+(current+1)+' OF '+questions.length+'</div>'+(q.photo_url?'<img src="'+esc(q.photo_url)+'" alt="Question image" style="display:block;width:100%;max-height:300px;object-fit:contain;border-radius:13px;margin:12px 0;background:#0a1a12">':'')+'<div class="question-stem">'+renderQuestionStem(q)+'</div>'+(q.options||[]).map((o,i)=>'<button class="option '+(String(chosen)===String(i)?"selected":"")+'" onclick="chooseAnswer('+current+','+i+')">'+String.fromCharCode(65+i)+'. '+esc(o)+'</button>').join("")+'<div class="testrow" style="margin-top:18px"><button class="btn secondary" onclick="moveQuestion(-1)" '+(current===0?"disabled":"")+'>← Previous</button><button class="btn" onclick="moveQuestion(1)">'+(current===questions.length-1?"Review":"Next →")+'</button></div><div class="section"><div class="sectionhead"><h2>Question palette</h2><span class="sub">'+Object.keys(answers).length+' answered</span></div><div class="palette">'+questions.map((x,i)=>'<button class="pal '+(answers[String(x.id??i)]!==undefined?"done ":"")+(i===current?"current":"")+'" onclick="current='+i+';renderQuestion()">'+(i+1)+'</button>').join("")+'</div></div><button class="btn" style="width:100%" onclick="submitTest(true)">Submit test</button>');}
async function chooseAnswer(i,a){let q=questions[i],key=String(q.id??i);answers[key]=a;try{await api("/api/mock/answer",{attempt_id:attemptId,question_id:key,answer:a})}catch(e){alert(e.message)}renderQuestion()}
function moveQuestion(n){current=Math.max(0,Math.min(questions.length-1,current+n));renderQuestion()}
async function submitTest(confirmIt){if(confirmIt&&!confirm("Are you sure you want to submit this test?"))return;clearInterval(timer);try{let d=await api("/api/mock/submit",{attempt_id:attemptId}),r=d.result;setPage('<button class="back" onclick="home()">← Home</button><div class="hero"><div class="eyebrow">Test completed</div><h1>Your result is ready 🎉</h1><div style="font-size:38px;color:var(--gold);font-weight:900;margin:15px 0">'+Number(r.percentage).toFixed(1)+'%</div><p>Score '+r.score+' / '+r.maximum+'</p></div><div class="stats"><div class="stat"><b>'+r.correct+'</b><span>Correct</span></div><div class="stat"><b>'+r.incorrect+'</b><span>Incorrect</span></div><div class="stat"><b>'+r.unattempted+'</b><span>Skipped</span></div></div><button class="btn" style="width:100%;margin-top:20px" onclick="showTests()">Back to tests</button>')}catch(e){alert(e.message)}}
function adminPanel(){if(!isAdmin){alert("Admin access required");return}setPage('<button class="back" onclick="showTests()">← Tests</button><div class="hero-actions"><button class="btn secondary" onclick="practiceAdminPanel()">＋ Add Practice Questions</button></div><h2>Upload / Edit Test</h2><select id="test_export_target" class="field" multiple size="5"><option value="private">Send to Private Chat</option><option value="channel">Horticulture Master Channel</option></select><p class="muted">Upload Q/A text, TXT, CSV, PDF, MS Word or JSON; choose Full Mock Test or Test Series.</p><div id="testadminlist" class="panel">Loading saved tests…</div><input id="editid" type="hidden"><input id="duration_original" type="hidden"><input id="testtitle" class="field" placeholder="Test name"><select id="testkind" class="field" onchange="document.getElementById(\'seriescategory\').classList.toggle(\'hidden\',this.value!==\'test_series\')"><option value="full_mock">Mock Test</option><option value="test_series">Test Series</option></select><select id="testtier" class="field"><option value="public">Public – Everyone · One mock attempt</option><option value="premium">Premium – Prime Members · Unlimited attempts</option></select><select id="seriescategory" class="field hidden"><option value=\"Fruit Science\">Fruit Science (Pomology)</option><option value=\"Vegetable Science\">Vegetable Science (Olericulture)</option><option value=\"General Horticulture\">General Horticulture</option></select><input id="duration" class="field" type="number" value="120" min="1" max="600" placeholder="Duration in minutes"><select id="teststatus" class="field"><option value="published">Publish immediately</option><option value="upcoming">Show as Upcoming</option></select><input id="testbook" class="field" placeholder="Book / source title (optional)"><input id="testauthor" class="field" placeholder="Book author (optional)"><input id="testedition" class="field" placeholder="Book edition (optional)"><input id="testchapter" class="field" placeholder="Chapter / page range (optional)"><input id="testsource" class="field" placeholder="Source tag / publisher / exam (optional)"><select id="testimportmode" class="field"><option value="normal">Normal PDF / Word extraction</option><option value="extract">Source-only smart extraction</option><option value="generate">Generate new questions</option><option value="book_generate">Generate only from uploaded book</option></select><input id="testcount" class="field" type="number" min="1" max="100" value="20" placeholder="Number of questions"><select id="testlevel" class="field"><option>Easy</option><option selected>Moderate</option><option>Hard</option><option>Very Hard</option><option>ASRB NET</option></select><label class="sub">Question formats (select multiple)</label><select id="testformats" class="field" multiple size="5"><option value="direct" selected>Direct MCQ</option><option value="matching">Matching</option><option value="assertion_reason">Assertion–Reason</option><option value="four_statement">Four Statements / Correct Combination</option><option value="sequence">Sequence / Arrangement</option><option value="multiple_correct">Multiple Correct</option><option value="case_based">Case-based</option><option value="fill_blank">Fill in the Blank</option></select><textarea id="testprompt" class="field" rows="3" placeholder="Optional instructions / prompt"></textarea><input id="qfile" class="field" type="file" accept=".json,.txt,.csv,.pdf,.docx,application/json,text/plain"><p class="sub">Text format: Q1 / Question 1, options A–D, and Answer: A. Scanned image-only PDFs need OCR.</p><button class="btn" style="width:100%" onclick="uploadTest()">Save test</button><div id="uploadstatus" class="muted" style="margin-top:12px"></div>');fillExportTargets("test_export_target");api("/api/admin/mock-tests").then(d=>{let el=document.getElementById("testadminlist");if(!el)return;let a=d.tests||[];el.innerHTML='<b>Existing tests</b>'+(!a.length?'<p class="muted">No tests yet.</p>':a.map(t=>'<div class="testrow" style="margin-top:10px"><span>'+esc(t.title)+' · '+esc(t.test_type||"full_mock")+' · '+esc(categoryLabel(t.series_category||""))+' · '+(t.access_tier==="premium"?"⭐ Premium":"🌐 Public")+'</span><button class="btn secondary" data-test="'+esc(t.id)+'" onclick="editTest(this.dataset.test)">Edit Quiz</button><button class="btn secondary" data-test="'+esc(t.id)+'" onclick="editTestQuestions(this.dataset.test)">Questions / Answers</button><button class="btn secondary" data-test="'+esc(t.id)+'" onclick="exportTestSet(this.dataset.test,\'word\')">MS Word</button><button class="btn secondary" data-test="'+esc(t.id)+'" onclick="exportTestSet(this.dataset.test,\'pdf\')">PDF</button></div>').join(''))}).catch(e=>{let el=document.getElementById("testadminlist");if(el)el.textContent=e.message})}async function editTest(id){let d=await api("/api/admin/mock-tests"),t=(d.tests||[]).find(x=>x.id===id);if(!t)return;document.getElementById("editid").value=id;document.getElementById("testtitle").value=t.title||"";document.getElementById("testkind").value=t.test_type||"full_mock";document.getElementById("testtier").value=t.access_tier||"public";document.getElementById("seriescategory").value=t.series_category||"Fruit Science";document.getElementById("seriescategory").classList.toggle("hidden",t.test_type!=="test_series");document.getElementById("duration").value=t.duration_minutes||120;document.getElementById("duration_original").value=t.duration_minutes||120;document.getElementById("teststatus").value=t.status==="upcoming"?"upcoming":"published";document.getElementById("uploadstatus").textContent="Editing "+t.title+". Leave file empty to preserve questions."}async function editTestQuestions(id){try{let d=await api("/api/admin/mock-tests"),t=(d.tests||[]).find(x=>x.id===id);if(!t)return;let qs=t.questions||[];window.hmEditingTest={id:id,test:t,questions:qs};editTestQuestionsRender()}catch(e){alert(e.message)}}
function editTestQuestionsRender(){let s=window.hmEditingTest;if(!s)return;let qs=s.questions;setPage('<button class="back" onclick="adminPanel()">← Tests</button><h2>'+esc(s.test.title)+' · Questions</h2><p class="muted">'+qs.length+' questions · Full question, options, answer and explanation.</p>'+qs.map((q,i)=>'<div class="panel" style="margin:8px 0"><b>Q'+(i+1)+(q.source_question_id?' · ID '+esc(q.source_question_id):'')+'</b><p>'+esc(q.question||'')+'</p><p class="muted">'+(q.options||[]).map((o,j)=>String.fromCharCode(65+j)+') '+esc(o)).join('<br>')+'</p><p class="muted">Correct: '+(Number.isInteger(q.correct)?String.fromCharCode(65+q.correct):'Not set')+' · '+esc(q.explanation||'No explanation')+'</p>'+(q.book_tag?'<p class="muted">Book: '+esc(q.book_tag)+'</p>':'')+(q.book_author?'<p class="muted">Author: '+esc(q.book_author)+'</p>':'')+(q.book_edition?'<p class="muted">Edition: '+esc(q.book_edition)+'</p>':'')+(q.chapter_tag?'<p class="muted">Chapter: '+esc(q.chapter_tag)+'</p>':'')+(q.source_tag?'<p class="muted">Source: '+esc(q.source_tag)+'</p>':'')+'<button class="btn secondary" data-index="'+i+'" onclick="moveTestQuestion(this.dataset.index,-1)" '+(i===0?'disabled':'')+'>↑</button> <button class="btn secondary" data-index="'+i+'" onclick="moveTestQuestion(this.dataset.index,1)" '+(i===qs.length-1?'disabled':'')+'>↓</button> <button class="btn secondary" data-index="'+i+'" onclick="editTestQuestion(this.dataset.index)">Edit</button> <button class="btn secondary" data-index="'+i+'" onclick="deleteTestQuestion(this.dataset.index)">Delete</button></div>').join('')+'<button class="btn" style="width:100%" onclick="saveTestQuestionChanges()">Save all question changes</button>')}
function editTestQuestion(index){let s=window.hmEditingTest;if(!s)return;let q=s.questions[Number(index)],question=prompt("Question text",q.question||"");if(question===null)return;let options=prompt("Options (one per line)",(q.options||[]).join("\n"));if(options===null)return;let answer=prompt("Correct option letter (A, B, C...)",Number.isInteger(q.correct)?String.fromCharCode(65+q.correct):"");if(answer===null)return;let explanation=prompt("Explanation",q.explanation||"");if(explanation===null)return;let sourceQuestionId=prompt("Source Question ID",q.source_question_id||"");if(sourceQuestionId===null)return;let book=prompt("Book / source title",q.book_tag||"");if(book===null)return;let author=prompt("Book author",q.book_author||"");if(author===null)return;let edition=prompt("Book edition",q.book_edition||"");if(edition===null)return;let chapter=prompt("Chapter",q.chapter_tag||"");if(chapter===null)return;let sourceTag=prompt("Source tag",q.source_tag||"");if(sourceTag===null)return;let opts=options.split("\n").map(x=>x.trim()).filter(Boolean),correct=answer.trim().toUpperCase().charCodeAt(0)-65;if(opts.length<2||!Number.isInteger(correct)||correct<0||correct>=opts.length){alert("Select a valid correct answer and check options.");return}q.question=question;q.options=opts;q.correct=correct;q.explanation=explanation;for(const [k,v] of Object.entries({source_question_id:sourceQuestionId,book_tag:book,book_author:author,book_edition:edition,chapter_tag:chapter,source_tag:sourceTag})){if(v.trim())q[k]=v.trim();else delete q[k]}editTestQuestionsRender()}
function deleteTestQuestion(index){let s=window.hmEditingTest;if(!s||!confirm("Delete this question?"))return;s.questions.splice(Number(index),1);editTestQuestionsRender()}function moveTestQuestion(index,delta){let s=window.hmEditingTest;if(!s)return;let from=Number(index),to=from+Number(delta);if(to<0||to>=s.questions.length)return;let item=s.questions.splice(from,1)[0];s.questions.splice(to,0,item);editTestQuestionsRender()}
async function saveTestQuestionChanges(){let s=window.hmEditingTest;if(!s)return;try{let t=s.test;await api("/api/admin/mock-tests/update",{test_id:s.id,title:t.title,duration_minutes:t.duration_minutes||120,test_type:t.test_type||"full_mock",series_category:t.series_category||"",access_tier:t.access_tier||"public",marking:t.marking||{correct:4,incorrect:1},is_handbook_series:!!t.is_handbook_series,series_group:t.series_group||"",set_number:t.set_number||0,series_name:t.series_name||"HANDBOOK OF HORTICULTURE",series_code:t.series_code||"",series_order:t.series_order||0,difficulty_label:t.difficulty_label||"",series_badge:t.series_badge||"",brand_tag:t.brand_tag||"",source_mode:t.source_mode||"",source_title:t.source_title||"",source_date:t.source_date||"",source_reference:t.source_reference||"",questions:s.questions});alert("Question changes saved.");adminPanel()}catch(e){alert(e.message)}}
async function manageSeriesLocks(){try{let d=await api("/api/test-series/categories"),rows=d.categories||[];setPage('<button class="back" onclick="showTests(\'test_series\')">← Test Series</button><h2>🔒 Test Series access</h2><p class="muted">Locked categories are hidden from learners.</p>'+rows.map(c=>'<div class="panel testrow"><b>'+esc(categoryLabel(c.category))+'</b><button class="btn '+(c.locked?'':'secondary')+'" onclick="toggleSeriesLock(\''+esc(c.category)+'\','+(!c.locked)+')">'+(c.locked?'Locked · Unlock':'Unlocked · Lock')+'</button></div>').join(''))}catch(e){alert(e.message)}}async function toggleSeriesLock(category,locked){try{await api("/api/admin/test-series/category-lock",{category:category,locked:locked});manageSeriesLocks()}catch(e){alert(e.message)}}
function practiceAdminPanel(){if(!isAdmin){alert("Admin access required");return}setPage('<button class="back" onclick="adminPanel()">← Admin</button><h2>📚 Question Bank Manager</h2><div class="panel"><h3>📘 Import Handbook JRF/SRF · 12 Sets</h3><p class="muted">Upload the JSON bundle. It must contain exactly 12 sets × 50 questions. Set 1 is free; Sets 2–12 are Prime-only. Every question requires four options, one answer, an explanation and a printed-page reference.</p><input id="jrfSrfSetFile" class="field" type="file" accept=".json,application/json"><button class="btn" style="width:100%" onclick="uploadHandbookJrfSrfSets()">Import 12 sets</button><div id="jrfSrfUploadStatus" class="muted" style="margin-top:8px"></div></div><select id="p_export_target" class="field" multiple size="5"><option value="private">Send to Private Chat</option><option value="channel">Horticulture Master Channel</option></select><p class="muted">Add Previous Year Questions manually or extract MCQs from Microsoft Word (.docx), PDF, TXT, CSV or JSON files. Explanation is optional; questions can be saved without it. New content defaults to Premium; choose Public when needed.</p><div class="panel"><h3>＋ Add Questions</h3><input id="ptopic" class="field" placeholder="Topic / Set name (e.g. Pomology · Mango)"><select id="ptype" class="field"><option value="mcq">MCQs / PYQs</option><option value="flashcard">Flashcards</option><option value="truefalse">Rapid Fire True / False</option><option value="origin">Crop Origin Match</option></select><input id="pexam" class="field" placeholder="Exam (optional): ICAR JRF / ICAR SRF / ASRB NET"><input id="pyear" class="field" type="number" placeholder="Year (optional)"><input id="pbook" class="field" placeholder="Book / source title (optional)"><input id="pauthor" class="field" placeholder="Book author (optional)"><input id="pedition" class="field" placeholder="Book edition (optional)"><input id="pchapter" class="field" placeholder="Chapter / page range (optional)"><input id="psourcetag" class="field" placeholder="Source tag / publisher / exam (optional)"><select id="pimportmode" class="field"><option value="normal">Normal PDF / Word extraction</option><option value="extract">Source-only smart extraction</option><option value="generate">Generate new questions</option><option value="book_generate">Generate only from uploaded book</option></select><input id="pcount" class="field" type="number" min="1" max="100" value="20" placeholder="Number of questions"><select id="plevel" class="field"><option>Easy</option><option selected>Moderate</option><option>Hard</option><option>Very Hard</option><option>ASRB NET</option></select><label class="sub">Question formats (select multiple)</label><select id="pformats" class="field" multiple size="5"><option value="direct" selected>Direct MCQ</option><option value="matching">Matching</option><option value="assertion_reason">Assertion–Reason</option><option value="four_statement">Four Statements / Correct Combination</option><option value="sequence">Sequence / Arrangement</option><option value="multiple_correct">Multiple Correct</option><option value="case_based">Case-based</option><option value="fill_blank">Fill in the Blank</option></select><textarea id="pprompt" class="field" rows="3" placeholder="Optional instructions / prompt"></textarea><select id="ptier" class="field"><option value="premium">⭐ Premium · Prime Members</option><option value="public">🌐 Public · Everyone</option></select><label class="sub" style="display:flex;gap:9px;align-items:center;margin:12px 0"><input id="pgolden" type="checkbox"> ✨ Mark all uploaded questions as Golden</label><label class="sub">Manual Question Entry (Explanation is optional)</label><textarea id="pmanual" class="field" rows="8" placeholder="1. Which is the king of fruits?\nA) Apple\nB) Mango\nC) Guava\nD) Banana\nAnswer: B\nExplanation: Optional — you may leave this out."></textarea><p class="sub">Required: question, at least two options and correct answer. Optional: explanation. Separate questions with numbering (1., Q1., etc.).</p><label class="sub">Or Upload a Question File (Word / PDF / TXT / CSV / JSON)</label><input id="pfile" class="field" type="file" accept=".json,.txt,.csv,.pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"><button class="btn" style="width:100%" onclick="uploadPracticeBank()">Upload / Save Questions</button><div id="pstatus" class="muted"></div></div><div class="sectionhead"><h3>Manage Existing Question Sets</h3><span class="sub">Public / Premium · Golden tags</span></div><div id="practiceSetAdmin" class="panel">Loading existing sets…</div>');loadPracticeSetAdmin();fillExportTargets("p_export_target")}
async function loadPracticeSetAdmin(){try{let d=await api("/api/admin/practice-sets"),el=document.getElementById("practiceSetAdmin");if(!el)return;let sets=d.sets||[];window.hmPracticeSets=sets;el.innerHTML=sets.map(x=>'<div class="panel" style="margin:10px 0"><b>'+esc(x.topic)+'</b><p class="muted">'+x.count+' questions · '+(x.golden_count||0)+' Golden</p><label class="sub">Filter by book</label><select class="field" id="bookfilter_'+esc(x.topic).replace(/[^a-z0-9]/gi,'_')+'" data-topic="'+esc(x.topic)+'" onchange="togglePracticeSetQuestions(this.dataset.topic)"><option value="">All books</option>'+Array.from(new Set((x.questions||[]).map(q=>(q.question||{}).book_tag).filter(Boolean))).map(book=>'<option value="'+esc(book)+'">'+esc(book)+'</option>').join('')+'</select><div style="display:flex;gap:8px;flex-wrap:wrap"><select class="field" style="flex:1;min-width:140px" id="tier_'+esc(x.topic).replace(/[^a-z0-9]/gi,'_')+'"><option value="public" '+(x.access_tier==="public"?'selected':'')+'>🌐 Public</option><option value="premium" '+(x.access_tier==="premium"?'selected':'')+'>⭐ Premium</option></select><button class="btn secondary" data-topic="'+esc(x.topic)+'" onclick="savePracticeSetTier(this.dataset.topic,document.getElementById(\'tier_'+esc(x.topic).replace(/[^a-z0-9]/gi,'_')+'\').value)">Save</button><button class="btn secondary" data-topic="'+esc(x.topic)+'" onclick="togglePracticeSetQuestions(this.dataset.topic)">Questions / Golden tags</button><button class="btn secondary" data-topic="'+esc(x.topic)+'" onclick="exportPracticeSet(this.dataset.topic,\'word\')">Send Word</button><button class="btn secondary" data-topic="'+esc(x.topic)+'" onclick="downloadPracticeSet(this.dataset.topic)">⬇ Download DOCX</button><button class="btn secondary" data-topic="'+esc(x.topic)+'" onclick="exportPracticeSet(this.dataset.topic,\'pdf\')">PDF</button></div><div id="questions_'+esc(x.topic).replace(/[^a-z0-9]/gi,'_')+'"></div></div>').join("")||'<p>No question sets uploaded yet.</p>'}catch(e){let el=document.getElementById("practiceSetAdmin");if(el)el.textContent=e.message}}
async function exportPracticeSet(topic,format){try{let targets=Array.from(document.getElementById("p_export_target")?.selectedOptions||[]).map(x=>x.value);if(!targets.length)targets=["private"];let d=await api("/api/admin/question-export",{topic:topic,format:format,targets:targets});alert("Sent "+d.questions+" questions as "+format.toUpperCase()+" to "+targets.join(", ")+".")}catch(e){alert(e.message)}}
async function exportTestSet(id,format){try{let targets=Array.from(document.getElementById("test_export_target")?.selectedOptions||[]).map(x=>x.value);if(!targets.length)targets=["private"];let d=await api("/api/admin/question-export",{test_id:id,format:format,targets:targets});alert("Sent "+d.questions+" questions as "+format.toUpperCase()+" to "+targets.join(", ")+".")}catch(e){alert(e.message)}}
async function fillExportTargets(id){try{let d=await api("/api/admin/export-targets"),el=document.getElementById(id);if(!el)return;el.innerHTML='<option value="private" selected>Send to Private Chat</option>'+(d.channel?'<option value="channel">Horticulture Master Channel</option>':'')+(d.groups||[]).map(g=>'<option value="'+esc(g.id)+'">Group · '+esc(g.title)+'</option>').join('')}catch(e){}}
async function savePracticeSetTier(topic,tier){try{let d=await api("/api/admin/practice-questions/manage",{action:"set",topic:topic,access_tier:tier});alert("Updated "+d.updated+" questions in "+topic+" to "+tier.toUpperCase()+".");loadPracticeSetAdmin()}catch(e){alert(e.message)}}
async function togglePracticeSetQuestions(topic){
 try{
  let d=await api("/api/admin/practice-sets"),
      set=(d.sets||[]).find(x=>x.topic===topic),
      el=document.getElementById("questions_"+topic.replace(/[^a-z0-9]/gi,'_'));
  if(!el||!set)return;
  let filter=document.getElementById("bookfilter_"+topic.replace(/[^a-z0-9]/gi,'_'))?.value||"",
      all=set.questions||[],
      visible=all.filter(q=>!filter||(q.question||{}).book_tag===filter);
  el.innerHTML='<button class="btn" data-topic="'+esc(topic)+'" onclick="bulkEditPracticeQuestions(this.dataset.topic)">Bulk Edit / Correct Selected</button>'+visible.map(q=>{
   let v=q.question||{},
       opts=(v.options||[]).map((o,j)=>String.fromCharCode(65+j)+") "+esc(o)).join("<br>"),
       correct=Number.isInteger(v.correct)?String.fromCharCode(65+v.correct):"Not set",
       position=all.findIndex(item=>item.id===q.id);
   return '<div class="panel" style="margin:8px 0;padding:10px"><label class="sub"><input type="checkbox" class="practice-bulk" data-id="'+esc(q.id)+'"> Select for bulk edit</label><b>'+esc(q.id)+'</b> · '+(q.is_golden?'✨ Golden':'Standard')+'<p style="font-size:12px">'+esc(v.question||q.text||"Question")+'</p><p class="muted" style="font-size:11px">'+opts+'</p><p class="muted" style="font-size:11px">Correct: '+esc(correct)+' · '+esc(v.explanation||"No explanation")+'</p>'+(v.source_question_id?'<p class="muted">Question ID: '+esc(v.source_question_id)+'</p>':'')+(v.book_tag?'<p class="muted">Book: '+esc(v.book_tag)+'</p>':'')+(v.book_author?'<p class="muted">Author: '+esc(v.book_author)+'</p>':'')+(v.book_edition?'<p class="muted">Edition: '+esc(v.book_edition)+'</p>':'')+(v.chapter_tag?'<p class="muted">Chapter: '+esc(v.chapter_tag)+'</p>':'')+(v.source_tag?'<p class="muted">Source: '+esc(v.source_tag)+'</p>':'')+'<div class="hero-actions"><button class="btn secondary" data-topic="'+esc(topic)+'" data-qid="'+esc(q.id)+'" onclick="movePracticeSetQuestion(this.dataset.topic,this.dataset.qid,-1)" '+(position===0?'disabled':'')+'>↑</button><button class="btn secondary" data-topic="'+esc(topic)+'" data-qid="'+esc(q.id)+'" onclick="movePracticeSetQuestion(this.dataset.topic,this.dataset.qid,1)" '+(position===all.length-1?'disabled':'')+'>↓</button><button class="btn secondary" data-id="'+esc(q.id)+'" onclick="editPracticeQuestion(this.dataset.id)">Edit Q/A/Explanation</button><button class="btn secondary" data-id="'+esc(q.id)+'" onclick="deletePracticeQuestion(this.dataset.id)">Delete</button><button class="btn '+(q.is_golden?'':'secondary')+'" data-id="'+esc(q.id)+'" data-golden="'+(!q.is_golden)+'" onclick="setGoldenQuestion(this.dataset.id,this.dataset.golden===\'true\')">'+(q.is_golden?'✨ Golden ON':'☆ Mark Golden')+'</button></div></div>';
  }).join("")||'<p class="muted">No questions match this book filter.</p>';
 }catch(e){alert(e.message)}
}
async function bulkEditPracticeQuestions(topic){
 let container=document.getElementById("questions_"+topic.replace(/[^a-z0-9]/gi,'_'));
 if(!container)return;
 let ids=Array.from(container.querySelectorAll(".practice-bulk:checked")).map(x=>x.dataset.id).filter(Boolean);
 if(!ids.length){alert("Select at least one question first.");return}
 let answer=prompt("Set the correct option for ALL selected questions (A-D). Leave blank to keep existing answers.","");
 if(answer===null)return;
 let explanation=prompt("New explanation for all selected questions (blank keeps existing explanations).","");
 if(explanation===null)return;
 let book=prompt("Book/source title (blank keeps existing values).","");
 if(book===null)return;
 let author=prompt("Book author (blank keeps existing values).","");
 if(author===null)return;
 let edition=prompt("Book edition (blank keeps existing values).","");
 if(edition===null)return;
 let chapter=prompt("Chapter (blank keeps existing values).","");
 if(chapter===null)return;
 let source=prompt("Source tag (blank keeps existing values).","");
 if(source===null)return;
 let body={action:"bulk_edit",topic:topic,question_ids:ids};
 if(answer.trim()){
  let correct=answer.trim().toUpperCase().charCodeAt(0)-65;
  if(!Number.isInteger(correct)||correct<0||correct>3){alert("Enter a valid option letter A-D.");return}
  body.correct=correct;
 }
 if(explanation.trim())body.explanation=explanation.trim();
 if(book.trim())body.book_tag=book.trim();
 if(author.trim())body.book_author=author.trim();
 if(edition.trim())body.book_edition=edition.trim();
 if(chapter.trim())body.chapter_tag=chapter.trim();
 if(source.trim())body.source_tag=source.trim();
 if(Object.keys(body).length===3&&!Object.prototype.hasOwnProperty.call(body,"correct")&&!Object.prototype.hasOwnProperty.call(body,"explanation")){
  alert("Enter at least one bulk change.");return
 }
 try{
  let result=await api("/api/admin/practice-questions/manage",body);
  alert("Updated "+result.updated+" selected questions.");
  await loadPracticeSetAdmin();
  await togglePracticeSetQuestions(topic);
 }catch(e){alert(e.message)}
}
async function movePracticeSetQuestion(topic,qid,delta){let set=(window.hmPracticeSets||[]).find(x=>x.topic===topic);if(!set)return;let items=(set.questions||[]).slice(),from=items.findIndex(x=>x.id===qid),to=from+Number(delta);if(from<0||to<0||to>=items.length)return;let item=items.splice(from,1)[0];items.splice(to,0,item);let filter=document.getElementById("bookfilter_"+topic.replace(/[^a-z0-9]/gi,'_'))?.value||"";try{await api("/api/admin/practice-questions/manage",{action:"reorder",topic:topic,question_ids:items.map(x=>x.id)});await loadPracticeSetAdmin();let selector=document.getElementById("bookfilter_"+topic.replace(/[^a-z0-9]/gi,'_'));if(selector)selector.value=filter;await togglePracticeSetQuestions(topic)}catch(e){alert(e.message)}}
async function editPracticeQuestion(id){try{let d=await api("/api/admin/practice-sets"),q=null;for(let s of d.sets||[]){q=(s.questions||[]).find(x=>x.id===id);if(q)break}if(!q)return;let v=q.question||{},question=prompt("Question text",v.question||"");if(question===null)return;let options=prompt("Options (one per line)",(v.options||[]).join("\n"));if(options===null)return;let answer=prompt("Correct option letter (A, B, C...)",Number.isInteger(v.correct)?String.fromCharCode(65+v.correct):"");if(answer===null)return;let explanation=prompt("Explanation",v.explanation||"");if(explanation===null)return;let sourceQuestionId=prompt("Source Question ID",v.source_question_id||"");if(sourceQuestionId===null)return;let book=prompt("Book / source title",v.book_tag||"");if(book===null)return;let author=prompt("Book author",v.book_author||"");if(author===null)return;let edition=prompt("Book edition",v.book_edition||"");if(edition===null)return;let chapter=prompt("Chapter",v.chapter_tag||"");if(chapter===null)return;let sourceTag=prompt("Source tag",v.source_tag||"");if(sourceTag===null)return;let opts=options.split("\n").map(x=>x.trim()).filter(Boolean),correct=answer.trim().toUpperCase().charCodeAt(0)-65;if(!Number.isInteger(correct)||correct<0||correct>=opts.length||opts.length<2)throw new Error("Select a valid correct answer and check the options.");await api("/api/admin/practice-questions/manage",{action:"edit",question_id:id,question:question,options:opts,correct:correct,explanation:explanation,source_question_id:sourceQuestionId,book_tag:book,book_author:author,book_edition:edition,chapter_tag:chapter,source_tag:sourceTag});loadPracticeSetAdmin()}catch(e){alert(e.message)}}
async function deletePracticeQuestion(id){if(!confirm("Delete this question permanently?"))return;try{await api("/api/admin/practice-questions/manage",{action:"delete",question_id:id});loadPracticeSetAdmin()}catch(e){alert(e.message)}}
async function setGoldenQuestion(id,golden){try{await api("/api/admin/practice-questions/manage",{action:"question",question_id:id,is_golden:golden});loadPracticeSetAdmin()}catch(e){alert(e.message)}}
async function uploadPracticeBank(){let topic=document.getElementById("ptopic").value.trim(),type=document.getElementById("ptype").value,exam=document.getElementById("pexam").value.trim(),yv=document.getElementById("pyear").value,file=document.getElementById("pfile").files[0],manual=document.getElementById("pmanual").value.trim(),mode=document.getElementById("pimportmode").value;if(!topic||((mode==="normal"||mode==="extract"||mode==="book_generate")&&!file&&!manual)){alert("Enter a topic and provide the source file or manual text.");return}if((mode==="extract"||mode==="book_generate")&&!file){alert("Upload a PDF or Word source for this mode.");return}try{let body={topic:topic,question_type:type,exam:exam,year:yv?Number(yv):null,access_tier:document.getElementById("ptier").value,is_golden:document.getElementById("pgolden").checked,manual_text:manual,book_tag:document.getElementById("pbook").value.trim(),book_author:document.getElementById("pauthor").value.trim(),book_edition:document.getElementById("pedition").value.trim(),chapter_tag:document.getElementById("pchapter").value.trim(),source_tag:document.getElementById("psourcetag").value.trim(),ai_mode:mode==="normal"?"":mode,question_count:Number(document.getElementById("pcount").value||20),difficulty:document.getElementById("plevel").value,formats:Array.from(document.getElementById("pformats").selectedOptions).map(x=>x.value),custom_prompt:document.getElementById("pprompt").value.trim()};if(file){let bytes=new Uint8Array(await file.arrayBuffer()),binary="";for(let i=0;i<bytes.length;i++)binary+=String.fromCharCode(bytes[i]);body.file_base64=btoa(binary);body.file_name=file.name;if(file.name.toLowerCase().endsWith(".json")){let parsed=JSON.parse(await file.text());body.questions=Array.isArray(parsed)?parsed:(parsed.questions||[])}}let d=await api("/api/admin/practice-questions",body);document.getElementById("pstatus").textContent="Saved "+d.saved+" questions · Duplicates skipped: "+(d.duplicate_skipped||0)+" · Missing answers skipped: "+(d.missing_answers_skipped||0)+" · "+d.topic+" · "+d.access_tier.toUpperCase()+(d.book_tag?" · Book: "+d.book_tag:"")+(d.is_golden?" · Golden tag ON":"");document.getElementById("pmanual").value="";document.getElementById("pfile").value="";loadPracticeSetAdmin()}catch(e){alert(e.message)}}
async function uploadHandbookJrfSrfSets(){
 if(!isAdmin){alert("Admin access required");return}
 const file=document.getElementById("jrfSrfSetFile")?.files?.[0],status=document.getElementById("jrfSrfUploadStatus");
 if(!file){alert("Select the Handbook JRF/SRF JSON bundle first.");return}
 try{
  const bundle=JSON.parse(await file.text()),sets=Array.isArray(bundle)?bundle:bundle.sets;
  if(!Array.isArray(sets)||sets.length!==12)throw Error("The bundle must contain exactly 12 sets.");
  for(let i=0;i<12;i++){
   const qs=sets[i].questions;
   if(!Array.isArray(qs)||qs.length!==50)throw Error("Set "+(i+1)+" must contain exactly 50 questions.");
   for(let j=0;j<qs.length;j++){const q=qs[j];if(!q||!q.question||!Array.isArray(q.options)||q.options.length!==4||!Number.isInteger(q.correct)||q.correct<0||q.correct>3||!q.explanation||!(q.book_reference||q.page_reference))throw Error("Set "+(i+1)+", Q"+(j+1)+" requires 4 options, one answer, explanation and page reference.");}
  }
  status.textContent="Validated 12 × 50 questions. Importing…";let done=0,saved=0,duplicates=0;
  for(let i=0;i<12;i++){
   const s=sets[i],topic="Handbook JRF/SRF · Set "+String(i+1).padStart(2,"0");
   const body={topic,question_type:"mcq",exam:"ICAR JRF / SRF",access_tier:i===0?"public":"premium",book_tag:"Handbook of Horticulture",book_author:s.book_author||"",book_edition:s.book_edition||"",chapter_tag:s.coverage||s.title||topic,source_tag:"Handbook of Horticulture · JRF/SRF practice",questions:s.questions.map((q,j)=>({...q,order_index:Number(q.order_index??j+1)}))};
   const d=await api("/api/admin/practice-questions",body);done++;saved+=Number(d.saved||0);duplicates+=Number(d.duplicate_skipped||0);
   status.textContent="Imported "+done+"/12 sets · "+saved+"/600 questions saved…";
  }
  status.textContent="Import complete · "+saved+"/600 saved · "+duplicates+" duplicate(s) skipped. Set 1 is Public; Sets 2–12 are Prime.";
  await loadPracticeSetAdmin();
 }catch(e){status.textContent="Import stopped: "+(e.message||"Unable to import.");}
}
async function downloadPracticeSet(topic){
 if(!isAdmin)return;
 try{
  const response=await fetch("/api/admin/question-export",{method:"POST",cache:"no-store",headers:{"Content-Type":"application/json","Cache-Control":"no-cache","X-Telegram-Init-Data":tg.initData||""},body:JSON.stringify({topic,format:"word",download_only:true})});
  if(!response.ok){let data={};try{data=await response.json()}catch(e){}throw Error(data.message||data.error||"DOCX download failed")}
  const blob=await response.blob(),url=URL.createObjectURL(blob),a=document.createElement("a");a.href=url;a.download=(topic.replace(/[^a-z0-9_-]+/gi,"_")||"Horticulture_Set")+".docx";document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1200);
 }catch(e){alert(e.message||"Unable to download the Word file.")}
}

async function uploadTest(){let title=document.getElementById("testtitle").value.trim(),duration=Number(document.getElementById("duration").value),kind=document.getElementById("testkind").value,category=document.getElementById("seriescategory").value,file=document.getElementById("qfile").files[0],testId=document.getElementById("editid").value,mode=document.getElementById("testimportmode").value;if(!title){alert("Enter a test name");return}if((mode==="extract"||mode==="book_generate")&&!file){alert("Upload a PDF or Word source first.");return}if(!testId&&mode==="normal"&&!file){alert("Upload a PDF, Word or question file.");return}try{let originalDuration=Number(document.getElementById("duration_original").value||120);let body={title:title,test_type:kind,series_category:kind==="test_series"?category:"",access_tier:document.getElementById("testtier").value,test_id:testId||undefined,book_tag:document.getElementById("testbook").value.trim(),book_author:document.getElementById("testauthor").value.trim(),book_edition:document.getElementById("testedition").value.trim(),chapter_tag:document.getElementById("testchapter").value.trim(),source_tag:document.getElementById("testsource").value.trim(),ai_mode:mode==="normal"?"":mode,question_count:Number(document.getElementById("testcount").value||20),difficulty:document.getElementById("testlevel").value,formats:Array.from(document.getElementById("testformats").selectedOptions).map(x=>x.value),custom_prompt:document.getElementById("testprompt").value.trim()};if(!testId||duration!==originalDuration)body.duration_minutes=duration;if(file){let bytes=new Uint8Array(await file.arrayBuffer()),binary="";for(let i=0;i<bytes.length;i++)binary+=String.fromCharCode(bytes[i]);body.file_base64=btoa(binary);body.file_name=file.name;if(file.name.toLowerCase().endsWith(".json")){let parsed=JSON.parse(await file.text());body.questions=Array.isArray(parsed)?parsed:(parsed.questions||[])}}let d=await api(testId?"/api/admin/mock-tests/update":"/api/admin/mock-tests",body);document.getElementById("uploadstatus").textContent="Saved "+d.questions+" questions · "+(kind==="test_series"?category:"Full Mock Test");if(confirm("Save this test with status: "+(document.getElementById("teststatus").value==="upcoming"?"Upcoming":"Published")+"?")){await api("/api/admin/mock-tests/publish",{test_id:d.test_id,status:document.getElementById("teststatus").value});document.getElementById("uploadstatus").textContent="Test saved as "+document.getElementById("teststatus").value+"."}document.getElementById("editid").value="";adminPanel()}catch(e){alert(e.message)}}

function showGames(){navActive(2);setPage('<button class="back" onclick="home()">← Home</button><div class="sectionhead"><h2>Mind Games Arena</h2><span class="pill">Play & learn</span></div><div class="grid"><div class="tile" onclick="rapidFire()"><div class="ico">⚡</div><b>Horti Rapid Fire</b><small>True / False challenge</small></div><div class="tile" onclick="originMatch()"><div class="ico">🌍</div><b>Crop Origin Match</b><small>Match crops with their origin</small></div><div class="tile" onclick="hortiWordle()"><div class="ico">🔤</div><b>Horti Wordle</b><small>Alternating 4, 5 and 6 letter words</small></div><div class="tile" onclick="ticTacToe()"><div class="ico">⭕</div><b>Tic-Tac-Toe</b><small>Challenge the computer</small></div><div class="tile" onclick="puzzle()"><div class="ico">🧠</div><b>Brain Puzzle</b><small>Quick logic challenge</small></div><div class="tile" onclick="chessInfo()"><div class="ico">♟️</div><b>Chess Arena</b><small>Full rules · Computer / 2 players</small></div><div class="tile" onclick="showQuote()"><div class="ico">💡</div><b>Scientist Quotes</b><small>Get inspired</small></div></div>')}

function rapidFire(){startPractice("","&type=truefalse")}
function originMatch(){startPractice("","&type=origin")}
function ticTacToe(){gameBoard=["","","","","","","","",""];gameTurn="X";drawTic()}
function drawTic(){setPage('<button class="back" onclick="showGames()">← Games</button><h2>Tic-Tac-Toe</h2><p class="muted">You are X · Computer is O</p><div style="display:grid;grid-template-columns:repeat(3,1fr);gap:8px;max-width:330px;margin:20px auto">'+gameBoard.map((v,i)=>'<button onclick="ticMove('+i+')" style="height:95px;border-radius:16px;border:1px solid #376448;background:#163323;color:#b8f28b;font-size:38px;font-weight:900">'+v+'</button>').join("")+'</div><button class="btn secondary" style="width:100%" onclick="ticTacToe()">Restart</button>')}
function winner(b){let lines=[[0,1,2],[3,4,5],[6,7,8],[0,3,6],[1,4,7],[2,5,8],[0,4,8],[2,4,6]];for(let l of lines)if(b[l[0]]&&b[l[0]]===b[l[1]]&&b[l[1]]===b[l[2]])return b[l[0]];return b.every(Boolean)?"draw":""}
function ticMove(i){if(gameBoard[i]||winner(gameBoard))return;gameBoard[i]="X";if(!winner(gameBoard)){let best=-Infinity,moves=[];for(let j=0;j<9;j++)if(!gameBoard[j]){gameBoard[j]="O";let score=minimax(gameBoard,false,0);gameBoard[j]="";if(score>best){best=score;moves=[j]}else if(score===best)moves.push(j)}if(moves.length)gameBoard[moves[Math.floor(Math.random()*moves.length)]]="O"}drawTic();let w=winner(gameBoard);if(w)setTimeout(()=>alert(w==="draw"?"It's a draw!":w==="X"?"You win!":"Computer wins!"),100)}function minimax(b,maximizing,depth){let w=winner(b);if(w==="O")return 10-depth;if(w==="X")return depth-10;if(w==="draw")return 0;let score=maximizing?-Infinity:Infinity;for(let i=0;i<9;i++)if(!b[i]){b[i]=maximizing?"O":"X";let v=minimax(b,!maximizing,depth+1);b[i]="";score=maximizing?Math.max(score,v):Math.min(score,v)}return score}
let wordleRound=Number(localStorage.getItem("hmp_wordle_round")||0),wordleAnswer="",wordleLength=4,wordleGuesses=[],wordleFinished=false;const WORDS_BY_LENGTH={4:["SEED","LEAF","ROOT","CROP","PLOT","BUDS"],5:["MANGO","GUAVA","GRAPE","ONION","BERRY","YIELD","PEACH"],6:["TOMATO","BANANA","ORCHID","CITRUS","PAPAYA","CARROT","POLLEN"]};function hortiWordle(){wordleLength=[4,5,6][wordleRound%3];wordleAnswer=WORDS_BY_LENGTH[wordleLength][(Math.floor(Date.now()/86400000)+wordleRound)%WORDS_BY_LENGTH[wordleLength].length];wordleGuesses=[];wordleFinished=false;drawWordle()}function drawWordle(msg=""){let rows="";for(let r=0;r<6;r++){let guess=wordleGuesses[r]||"";rows+='<div style="display:flex;justify-content:center;gap:6px;margin:6px">'+Array.from({length:wordleLength},(_,i)=>{let ch=guess[i]||"",cls="";if(guess.length===wordleLength)cls=ch===wordleAnswer[i]?"background:#31824a":wordleAnswer.includes(ch)?"background:#a07e2b":"background:#25352d";return '<span style="width:42px;height:42px;border:1px solid #58705d;border-radius:8px;display:grid;place-items:center;font-weight:800;'+cls+'">'+ch+'</span>'}).join("")+'</div>'}setPage('<button class="back" onclick="showGames()">← Games</button><div class="sectionhead"><h2>🌱 Horti Wordle</h2><span class="pill">'+wordleLength+' letters · Round '+(wordleRound+1)+'</span></div><p class="muted">Guess a horticulture word in six tries. Word length rotates 4 → 5 → 6.</p><div class="panel" style="padding:10px">'+rows+'</div><div class="panel"><input id="wordguess" class="field" maxlength="'+wordleLength+'" placeholder="Enter '+wordleLength+' letters" onkeydown="if(event.key===&quot;Enter&quot;)submitWordle()"><button class="btn" style="width:100%" onclick="submitWordle()">Submit guess</button><p class="muted">'+esc(msg)+'</p>'+(wordleFinished?'<button class="btn" style="width:100%" onclick="nextWordle()">Next round →</button>':'')+'</div>')}function nextWordle(){wordleRound++;localStorage.setItem("hmp_wordle_round",wordleRound);hortiWordle()}function submitWordle(){if(wordleFinished)return;let el=document.getElementById("wordguess"),g=(el.value||"").trim().toUpperCase();if(g.length!==wordleLength||!/^[A-Z]+$/.test(g)){alert("Enter a "+wordleLength+"-letter word.");return}wordleGuesses.push(g);if(g===wordleAnswer){wordleFinished=true;drawWordle("Correct! The answer was "+wordleAnswer+".");return}if(wordleGuesses.length>=6){wordleFinished=true;drawWordle("Out of tries. The answer was "+wordleAnswer+".");return}drawWordle("Try again.")} 
function puzzle(){let a=Math.floor(Math.random()*8)+2,b=Math.floor(Math.random()*8)+2;setPage('<button class="back" onclick="showGames()">← Games</button><div class="panel"><div class="eyebrow">Quick brain challenge</div><h2>Number puzzle 🧠</h2><p class="qtext">If '+a+' plants produce '+(a*b)+' fruits, how many fruits will '+(a+2)+' plants produce at the same rate?</p><input id="panswer" class="field" type="number" placeholder="Your answer"><button class="btn" style="width:100%" onclick="checkPuzzle('+(a+2)*b+')">Check answer</button></div>')}
function checkPuzzle(n){let v=Number(document.getElementById("panswer").value);alert(v===n?"Correct! Great thinking 🌱":"Not quite. Try another puzzle!")}
let chessGame=null,chessSelected=null,chessTargets=[],chessMode="computer",chessMoveLog=[];
const chessGlyph={wp:"♙",wn:"♘",wb:"♗",wr:"♖",wq:"♕",wk:"♔",bp:"♟",bn:"♞",bb:"♝",br:"♜",bq:"♛",bk:"♚"};
function chessInfo(){if(typeof Chess==="undefined"){setPage('<button class="back" onclick="showGames()">← Games</button><div class="panel"><h2>Chess Arena</h2><p>Chess rules could not load. Check internet and retry.</p><button class="btn" onclick="chessInfo()">Retry</button></div>');return}chessGame=new Chess();chessSelected=null;chessTargets=[];chessMoveLog=[];chessMode="computer";drawChess()}
function setChessMode(m){chessMode=m;chessGame.reset();chessSelected=null;chessTargets=[];chessMoveLog=[];drawChess()}
function drawChess(){
 const board=chessGame.board(),last=chessGame.history({verbose:true}).slice(-1)[0];
 let h='<button class="back" onclick="showGames()">← Games</button><div class="sectionhead"><h2>♟ Chess Arena</h2><span class="pill">Full chess rules</span></div><div class="panel"><div class="testrow"><span class="muted">Game mode</span><span><button class="btn '+(chessMode==="computer"?"":"secondary")+'" onclick="setChessMode(\'computer\')" style="padding:8px">Vs Computer</button> <button class="btn '+(chessMode==="local"?"":"secondary")+'" onclick="setChessMode(\'local\')" style="padding:8px">2 Players</button></span></div><p class="muted" style="margin:10px 0">Turn: <b>'+(chessGame.turn()==="w"?"White":"Black")+'</b>'+(chessGame.in_check()?" · CHECK!":"")+'</p><div style="display:grid;grid-template-columns:repeat(8,1fr);border:3px solid #b9d8a2;border-radius:8px;overflow:hidden;max-width:440px;margin:12px auto">';
 for(let r=0;r<8;r++)for(let c=0;c<8;c++){
  const sq=String.fromCharCode(97+c)+(8-r),p=board[r][c],light=(r+c)%2===0,selected=chessSelected===sq,target=chessTargets.some(x=>x.to===sq),recent=last&&(last.from===sq||last.to===sq);
  const bg=selected?"#b5d66e":target?"#8abf75":recent?"#a2b879":light?"#e6edcf":"#668b62";
  const color=p&&p.color==="w"?"#fff":"#172318",glyph=p?chessGlyph[p.color+p.type]:"";
  h+='<button onclick="chessTap(\''+sq+'\')" style="aspect-ratio:1;border:0;position:relative;background:'+bg+';color:'+color+';text-shadow:'+(p&&p.color==="w"?"0 1px 3px #152719":"none")+';font-size:clamp(22px,6vw,38px);padding:0;line-height:1">'+glyph+(target&&!p?'<i style="position:absolute;width:22%;height:22%;border-radius:50%;background:#1a442c99;left:39%;top:39%"></i>':"")+(target&&p?'<i style="position:absolute;inset:3px;border:3px solid #e4b85d;border-radius:50%"></i>':"")+'</button>';
 }
 h+='</div><div class="testrow"><button class="btn secondary" onclick="chessUndo()">↶ Undo</button><button class="btn secondary" onclick="chessInfo()">↻ New Game</button></div><div id="chessstatus" class="muted" style="margin-top:12px;text-align:center">Tap a piece, then a highlighted square.</div></div><div class="panel"><b>Moves</b><p class="muted" style="line-height:1.8">'+(chessMoveLog.length?chessMoveLog.map((m,i)=>(i%2===0?Math.floor(i/2)+1+". ":"")+esc(m)).join("  "):"No moves yet")+'</p></div>';
 setPage(h);
 if(chessGame.game_over()){const status=chessGame.in_checkmate()?"Checkmate — "+(chessGame.turn()==="w"?"Black":"White")+" wins":chessGame.in_draw()?"Game drawn":"Game over";const el=document.getElementById("chessstatus");if(el)el.textContent=status}
}
function chessTap(sq){
 if(chessGame.game_over())return;
 const piece=chessGame.get(sq);
 if(chessSelected){const legal=chessTargets.find(x=>x.to===sq);if(legal){try{const made=chessGame.move({from:chessSelected,to:sq,promotion:"q"});if(made){chessMoveLog.push(made.san);chessSelected=null;chessTargets=[];drawChess();if(chessMode==="computer"&&chessGame.turn()==="b"&&!chessGame.game_over())setTimeout(chessComputerMove,350);return}}catch(e){}}}
 if(piece&&piece.color===chessGame.turn()&&(chessMode==="local"||piece.color==="w")){chessSelected=sq;chessTargets=chessGame.moves({square:sq,verbose:true})}else{chessSelected=null;chessTargets=[]}
 drawChess()
}
function chessComputerMove(){if(!chessGame||chessGame.game_over()||chessGame.turn()!=="b")return;const moves=chessGame.moves({verbose:true});if(!moves.length)return;const checks=moves.filter(m=>m.san.includes("+")||m.san.includes("#")),captures=moves.filter(m=>m.captured),pool=checks.length?checks:captures.length?captures:moves,m=pool[Math.floor(Math.random()*pool.length)],made=chessGame.move({from:m.from,to:m.to,promotion:"q"});if(made)chessMoveLog.push(made.san);chessSelected=null;chessTargets=[];drawChess()}
function chessUndo(){if(!chessGame)return;chessGame.undo();if(chessMode==="computer"&&chessGame.turn()==="b")chessGame.undo();chessMoveLog=chessGame.history();chessSelected=null;chessTargets=[];drawChess()}
function showStreak(){setPage('<button class="back" onclick="home()">← Home</button><div class="hero"><div class="eyebrow">Daily learning habit</div><h1>🔥 '+streak+' day streak</h1><p>Keep learning every day to grow your streak.</p></div><div class="stats"><div class="stat"><b>'+userXP+'</b><span>Total XP</span></div><div class="stat"><b>'+userPlayed+'</b><span>Practice sessions</span></div><div class="stat"><b>'+streak+'</b><span>Current streak</span></div></div><div class="panel"><b>How streaks work</b><p class="muted">Complete at least one topic drill or mock test each day. Your streak increases on consecutive days and resets after a missed day.</p></div><button class="btn" style="width:100%" onclick="showPractice()">Start a daily drill</button><button class="btn secondary" style="width:100%;margin-top:10px" onclick="showLeaderboard(&#39;streak&#39;)">🏆 View All-India Streak Rank</button>')}function showLeaderboard(mode="quiz"){let sel=["quiz","mock","weekly"].includes(mode)?mode:"quiz";setPage('<button class="back" onclick="home()">← Home</button><div class="sectionhead"><h2>🏆 Leaderboard</h2><span class="pill">Live rankings</span></div><div class="hero-actions"><button class="btn '+(sel==='weekly'?'':'secondary')+'" onclick="showLeaderboard(\'weekly\')">Weekly Leaderboard</button><button class="btn '+(sel==='quiz'?'':'secondary')+'" onclick="showLeaderboard(\'quiz\')">All-time Quiz</button><button class="btn '+(sel==='mock'?'':'secondary')+'" onclick="showLeaderboard(\'mock\')">All-time Mock</button></div><div id="leaderboard"><div class="panel">Loading participants…</div></div>');const target=sel==="weekly"?"/api/leaderboard/weekly":"/api/leaderboard?sort="+sel;api(target).then(d=>{let el=document.getElementById("leaderboard");if(!el)return;let a=d.participants||[];if(sel==="weekly"){let period=(d.week_start||"").slice(0,10)+" to "+(d.week_end||"").slice(0,10);let summary='<div class="panel"><b>This week · '+esc(period)+'</b><p class="muted">Scores reset every Monday (IST). Includes live group quizzes, mock tests and test series.</p><p class="muted">Mock tests and test series count only from the weekly leaderboard launch onwards.</p><p class="muted">🟢 '+Number(d.online_count||0)+' online now · '+Number(d.total||a.length)+' learners</p></div>';if(!a.length){el.innerHTML=summary+'<div class="panel">No weekly scores yet. Complete a live group quiz, mock test or test-series test to appear here.</div>';return}el.innerHTML=summary+a.map((x,i)=>'<div class="panel testrow '+(x.is_prime?'prime-row':'')+'"><div style="display:flex;align-items:center;gap:10px;min-width:0"><span class="prime-avatar-wrap"><span class="prime-avatar" style="'+(x.is_prime?'':'border-color:#53745e;box-shadow:none;color:#c9d8cd')+'">'+esc((x.name||"H").slice(0,1).toUpperCase())+'</span>'+(x.is_prime?'<i class="prime-avatar-star">★</i>':'')+'</span><div style="min-width:0"><b>#'+(i+1)+' · '+esc(x.name)+(x.is_prime?' <span class="prime-tag">⭐ PRIME</span>':'')+'</b><p>'+Number(x.live_quizzes||0)+' live quizzes · '+Number(x.mock_tests||0)+' mock tests · '+Number(x.test_series||0)+' test-series tests</p><p class="muted">'+Number(x.attempts||0)+' total attempts · '+Number(x.correct||0)+' correct · '+Number(x.accuracy||0).toFixed(1)+'% accuracy</p></div></div><span class="pill">'+Number(x.points||0).toFixed(1)+' pts</span></div>').join("");return}if(!a.length){el.innerHTML='<div class="panel">No leaderboard participants yet.</div>';return}el.innerHTML='<div class="panel"><b>'+Number(d.total||a.length)+' participants</b><p class="muted">🟢 '+Number(d.online_count||0)+' online now · '+(sel==="quiz"?"Ranked by all-time quiz practice points.":"Ranked by best full mock-test score.")+'</p></div>'+a.map((x,i)=>'<div class="panel testrow '+(x.is_prime?'prime-row':'')+'"><div style="display:flex;align-items:center;gap:10px"><span class="prime-avatar-wrap"><span class="prime-avatar" style="'+(x.is_prime?'':'border-color:#53745e;box-shadow:none;color:#c9d8cd')+'">'+esc((x.name||"H").slice(0,1).toUpperCase())+'</span>'+(x.is_prime?'<i class="prime-avatar-star">★</i>':'')+'</span><div><b>#'+(i+1)+' · '+esc(x.name)+(x.is_prime?' <span class="prime-tag">⭐ PRIME MEMBER</span>':'')+'</b><p>'+(x.online?'🟢 Online · ':'⚪ Offline · ')+(x.username?'@'+esc(x.username)+' · ':'')+(sel==="quiz"?Number(x.quiz_attempts||0)+' quizzes · '+Number(x.quiz_points||0)+' points':Number(x.mock_tests||0)+' tests · Best '+Number(x.best_percentage||0).toFixed(1)+'%')+' · 🔥 '+Number(x.streak||0)+' day streak</p></div></div><span class="pill">'+(sel==="quiz"?Number(x.quiz_points||0)+' pts':Number(x.best_percentage||0).toFixed(1)+'%')+'</span></div>').join("")}).catch(e=>{let el=document.getElementById("leaderboard");if(el)el.textContent=e.message})}
function showQuote(){navActive(2);let q=[["“The important thing is to never stop questioning.”","Albert Einstein"],["“Nothing in life is to be feared, it is only to be understood.”","Marie Curie"],["“Science is organized knowledge.”","Herbert Spencer"],["“The greatest enemy of knowledge is not ignorance, it is the illusion of knowledge.”","Stephen Hawking"]];let x=q[Math.floor(Math.random()*q.length)];setPage('<button class="back" onclick="showGames()">← Back</button><div class="quote" style="margin-top:20px"><div class="eyebrow">Scientist inspiration</div><p style="font-size:18px">“'+x[0].replace(/[“”]/g,"")+'”</p><small>— '+x[1]+'</small></div><button class="btn" style="margin-top:15px" onclick="showQuote()">New quote</button>')}
function showReview(){setPage('<button class="back" onclick="showProfile()">← Profile</button><div class="sectionhead"><h2>📌 Revision Bank</h2><span class="pill">Saved for revision</span></div><div id="reviewTabs"><button class="btn" onclick="loadReview(\'errors\')">Wrong Answers</button> <button class="btn secondary" onclick="loadReview(\'bookmarks\')">Bookmarks</button></div><div id="reviewlist" class="panel">Loading revision bank…</div>');loadReview("errors")}function loadReview(which){api("/api/mock/review").then(d=>{let a=d[which]||[],el=document.getElementById("reviewlist");if(!el)return;document.querySelectorAll("#reviewTabs button").forEach((b,i)=>b.className=(which==="errors"?i===0:i===1)?"btn":"btn secondary");if(!a.length){el.innerHTML="<p>No saved questions yet. Wrong mock-test answers will appear here automatically.</p>";return}el.innerHTML=a.map((q,i)=>'<div class="panel"><b>'+(i+1)+'. '+esc(q.question)+'</b>'+(q.options||[]).map((o,j)=>'<p class="muted">'+String.fromCharCode(65+j)+'. '+esc(o)+'</p>').join("")+(q.kind==="error"?'<p style="color:#ffb6a9">Your answer: '+esc(q.user_answer)+'</p>':"")+'<p style="color:var(--mint)">Correct answer: '+esc(q.correct)+'</p>'+(q.explanation?'<p class="muted">Explanation: '+esc(q.explanation)+'</p>':"")+(q.kind==="error"?'<button class="btn secondary" onclick="saveReviewBookmark(\''+q.id+'\','+i+')">☆ Bookmark</button>':"")+'</div>').join("")}).catch(e=>{let el=document.getElementById("reviewlist");if(el)el.textContent=e.message})}function saveReviewBookmark(id,index){api("/api/mock/review").then(d=>{let q=(d.errors||[]).find(x=>x.id===id);if(!q)return;api("/api/mock/bookmark",{question_key:"error:"+id,question:{question:q.question,options:q.options,correct:q.correct,explanation:q.explanation}}).then(()=>{alert("Question bookmarked");loadReview("bookmarks")})})}
function performanceChart(attempts){
 const values=attempts.slice(0,10).reverse().map(x=>Math.max(0,Math.min(100,Number(x.percentage||0))));
 if(!values.length)return "";
 const pts=values.map((v,i)=>((values.length===1?160:20+i*280/(values.length-1))+","+(92-v*0.78)).toFixed(1)).join(" ");
 const dots=values.map((v,i)=>'<circle cx="'+(values.length===1?160:20+i*280/(values.length-1))+'" cy="'+(92-v*0.78)+'" r="3.5" fill="#b7f27d"/>').join("");
 return '<div class="panel"><div class="testrow"><b>📈 Performance trend</b><span class="sub">Last '+values.length+' tests</span></div><svg viewBox="0 0 320 110" role="img" aria-label="Mock test percentage trend" style="width:100%;height:auto;margin-top:10px"><path d="M20 92 H300 M20 14 H300" stroke="#ffffff22" stroke-dasharray="3 4" fill="none"/><polyline points="'+pts+'" fill="none" stroke="#5de0a0" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>'+dots+'</svg><div class="testrow sub"><span>Older</span><span>Latest</span></div></div>';
}
async function refreshProfile(){const button=document.querySelector(".profile-refresh");if(button){button.disabled=true;button.textContent="Refreshing…"}try{const d=await api("/api/dashboard");userName=d.name||userName;streak=Number(d.streak||0);userXP=Number(d.xp||0);userPlayed=Number(d.played||0);phoneVerified=!!d.phone_verified;phoneMasked=d.phone_masked||"";miniappPrime=!!d.miniapp_prime;showProfile()}catch(e){const history=document.getElementById("history");if(history)history.innerHTML='<div class="panel">Refresh failed: '+esc(e.message)+'</div>';if(button){button.disabled=false;button.textContent="↻ Refresh"}}}
function showProfile(){navActive(3);let avatar=userPhoto?'<span class="prime-avatar-wrap"><img src="'+esc(userPhoto)+'" alt="'+esc(userName)+'" style="width:58px;height:58px;border-radius:50%;object-fit:cover;border:2px solid '+(miniappPrime?"#f5d47a":"#a8f078")+'">'+(miniappPrime?'<i class="prime-avatar-star">★</i>':'')+'</span>':'<div class="avatar '+(miniappPrime?'prime':'')+'" style="width:58px;height:58px">'+esc(userName[0]||"S")+'</div>';setPage('<button class="back" onclick="home()">← Home</button><div class="profile-heading"><h2>My Learning Profile</h2><button class="btn secondary profile-refresh" onclick="refreshProfile()">↻ Refresh</button></div><div class="panel"><div class="brand">'+avatar+'<div><b>'+esc(userName)+'</b><div class="sub">Horticulture Master learner'+(miniappPrime?' <span class="prime-star">★</span> <span class="prime-tag">PRIME MEMBER</span>':'')+'</div></div></div></div><div class="hero-actions"><button class="btn" onclick="showReview()">📌 Revision Bank</button><button class="btn secondary" onclick="showLeaderboard()">🏆 Leaderboard</button></div><div class="sectionhead"><h2>All Features</h2><span class="sub">Quick access</span></div><div class="grid"><div class="tile" onclick="showTests()"><b>📝 Tests & Test Series</b><small>Mock tests and subject-wise series</small></div><div class="tile" onclick="showPractice()"><b>📚 Mini Quiz & Question Bank</b><small>Topic-wise practice and PYQs</small></div><div class="tile" onclick="showFlashcards()"><b>🃏 Flash Cards</b><small>Create and revise cards</small></div><div class="tile" onclick="showGames()"><b>🧩 Mind Games</b><small>Rapid Fire, Wordle, Chess, puzzles</small></div><div class="tile" onclick="showReview()"><b>📌 Revision Bank</b><small>Wrong answers and bookmarks</small></div><div class="tile" onclick="showLeaderboard()"><b>🏆 Leaderboard</b><small>Quiz and mock rankings</small></div><div class="tile" onclick="showStreak()"><b>🔥 Study Streak & XP</b><small>Daily progress and achievements</small></div><div class="tile" onclick="primeInterest()"><b>⭐ Prime Membership</b><small>Membership and premium access</small></div></div><div class="sectionhead"><h2>Test performance</h2><span class="sub">Latest 50 attempts</span></div><div id="history"><div class="panel">Loading your results…</div></div>');api("/api/mock/history").then(d=>{let el=document.getElementById("history");if(!el)return;let a=d.attempts||[];if(!a.length){el.innerHTML='<div class="panel"><b>No completed tests yet</b><p class="muted">Your scores and performance analysis will appear here after your first mock test.</p></div>';return}let avg=a.reduce((n,x)=>n+Number(x.percentage||0),0)/a.length;el.innerHTML=performanceChart(a)+'<div class="stats"><div class="stat"><b>'+a.length+'</b><span>Tests completed</span></div><div class="stat"><b>'+avg.toFixed(1)+'%</b><span>Average score</span></div><div class="stat"><b>'+Math.max(...a.map(x=>Number(x.percentage||0))).toFixed(1)+'%</b><span>Best score</span></div></div>'+a.map(x=>'<div class="panel"><div class="testrow"><div><h3>'+esc(x.title)+'</h3><p>'+esc(x.submitted_at||"Completed")+'</p></div><span class="pill">'+Number(x.percentage||0).toFixed(1)+'%</span></div><div class="bar"><i style="width:'+Math.max(0,Math.min(100,Number(x.percentage||0)))+'%"></i></div><p class="sub">Score '+x.score+'/'+x.maximum+' · Correct '+x.correct+' · Incorrect '+x.incorrect+' · Skipped '+x.unattempted+'</p></div>').join("")}).catch(e=>{let el=document.getElementById("history");if(el)el.innerHTML='<div class="panel">Could not load history: '+esc(e.message)+'</div>'})}

function createEffects(){let root=document.getElementById("snow");if(!root)return;root.innerHTML="";let fx=window.hmEffects||{stars:true};let reduceMotion=!!(window.matchMedia&&window.matchMedia("(prefers-reduced-motion: reduce)").matches);for(let i=0;i<26;i++){let f=document.createElement("i");f.className="flake";let size=3+Math.random()*4;f.style.width=size+"px";f.style.height=size+"px";f.style.left=Math.random()*100+"%";f.style.animationDuration=(7+Math.random()*10)+"s";f.style.animationDelay=(-Math.random()*15)+"s";f.style.opacity=reduceMotion?"0.45":String(.35+Math.random()*.55);if(reduceMotion){f.style.top=(Math.random()*95)+"%";f.style.animation="none";f.style.position="absolute"}root.appendChild(f)}if(!reduceMotion){for(let i=0;i<4;i++){let f=document.createElement("i");f.className="starflake";f.textContent="✦";f.style.left=Math.random()*100+"%";f.style.animationDuration=(9+Math.random()*10)+"s";f.style.animationDelay=(-Math.random()*14)+"s";f.style.opacity=String(.3+Math.random()*.6);root.appendChild(f)}for(let i=0;i<6;i++){let leaf=document.createElement("i");leaf.className="leaf-fall";leaf.textContent=["❧","🍃","❦"][i%3];leaf.style.left=Math.random()*100+"%";leaf.style.animationDuration=(13+Math.random()*12)+"s";leaf.style.animationDelay=(-Math.random()*18)+"s";leaf.style.fontSize=(12+Math.random()*9)+"px";root.appendChild(leaf)}}}
async function loadAnnouncements(){try{let d=await api("/api/announcements"),a=d.announcements||[];let old=document.getElementById("announcementTicker");if(old)old.remove();if(!a.length)return;let el=document.createElement("div");el.id="announcementTicker";el.className="ticker";let msgs=a.map(x=>'<span>'+esc(x.message)+'</span>').join("");el.innerHTML='<span class="ticker-label">📢 NOTICE</span><div class="ticker-window"><div class="ticker-track">'+msgs+msgs+'</div></div>';document.querySelector(".top")?.after(el)}catch(e){}}
createEffects();loadHome();
</script><script src="/assets/handbook-series.js?v=20261212"></script><script src="/assets/icar-pyq.js?v=20261216"></script></body></html>'''

            page_bytes = page.encode("utf-8")
            self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8"); self.send_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0"); self.send_header("Pragma", "no-cache"); self.send_header("Expires", "0"); self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self' 'unsafe-inline' https://telegram.org; style-src 'self' 'unsafe-inline'; img-src 'self' data: https:; connect-src 'self' https:; font-src 'self' data: https:"); self.send_header("Content-Length", str(len(page_bytes))); self.end_headers(); self.wfile.write(page_bytes)
            return
        if path in ("/assets/miniapp_leaf_crown.png", "/assets/chess.js", "/assets/handbook-series.js", "/assets/icar-pyq.js"):
            asset_name = path.rsplit("/", 1)[-1]
            asset_filename = (
                "miniapp_chess.js" if asset_name == "chess.js"
                else "miniapp_handbook_series.js" if asset_name == "handbook-series.js"
                else asset_name
            )
            asset_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), asset_filename)
            if asset_name == "icar-pyq.js":
                asset_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "public", "icar-pyq.js")
            try:
                if asset_name == "miniapp_leaf_crown.png":
                    encoded_logo_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "miniapp_leaf_crown.b64")
                    with open(encoded_logo_path, "r", encoding="ascii") as asset_file:
                        asset_bytes = base64.b64decode(asset_file.read())
                else:
                    with open(asset_path, "rb") as asset_file:
                        asset_bytes = asset_file.read()
            except OSError:
                self._json(404, {"error": "not_found"}); return
            self.send_response(200)
            content_type = "image/png" if asset_name.endswith(".png") else "application/javascript; charset=utf-8"
            self._cors_headers()
            self.send_header("Content-Type", content_type)
            self.send_header("Cache-Control", "public, max-age=86400")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Length", str(len(asset_bytes)))
            self.end_headers()
            self.wfile.write(asset_bytes)
            return
        user = self._user()
        if not user:
            self._json(401, {"error": "invalid_or_expired_init_data"}); return
        uid = str(user["id"])
        if path == "/api/icar-pyq/catalog":
            try:
                catalog = load_icar_pyq_catalog()
                self._json(200, catalog)
            except Exception:
                logger.exception("ICAR_PYQ_CATALOG_READ_FAILED")
                self._json(500, {"error": "icar_pyq_catalog_unavailable"})
            return
        if path == "/api/icar-pyq/questions":
            params=urllib.parse.parse_qs(urlparse(self.path).query)
            test_id=str((params.get("test_id") or [""])[0]).strip()
            try:
                test=load_icar_pyq_static_test(test_id)
                if not test:
                    self._json(404,{"error":"icar_pyq_paper_not_found"}); return
                with self._db() as db:
                    prime_row=db.execute("SELECT expires_at FROM miniapp_prime_members WHERE uid=? AND status='active'",(uid,)).fetchone()
                is_prime=self._is_admin(user) or bool(prime_row and int(prime_row["expires_at"] or 0)>int(time.time()))
                if not is_prime:
                    self._json(403,{"error":"prime_membership_required","message":"This ICAR Ph.D. JRF/SRF paper is available to Prime Members only."}); return
                try: limit=max(1,min(120,int((params.get("limit") or ["120"])[0])))
                except Exception: limit=120
                shuffle=str((params.get("shuffle") or ["0"])[0]).strip().lower() in ("1","true","yes","on")
                questions=json.loads(json.dumps(test.get("questions",[]),ensure_ascii=False))
                if limit<len(questions):
                    questions=random.sample(questions,limit) if shuffle else questions[:limit]
                elif shuffle:
                    random.shuffle(questions)
                self._json(200,{"questions":questions,"total":len(questions),"paper_title":test.get("title",""),"source_brand":"Horticulture Master"})
            except Exception:
                logger.exception("ICAR_PYQ_QUESTIONS_READ_FAILED: %s",test_id)
                self._json(500,{"error":"icar_pyq_questions_unavailable"})
            return
        if path == "/api/admin/ai-settings":
            if not self._is_admin(user): self._json(403,{"error":"admin_only"}); return
            settings=ai_assistant_settings(); providers=[]
            for key,preset in AI_PROVIDER_PRESETS.items():
                cfg=ai_provider_config(key) or {}
                providers.append({"id":key,"label":preset["label"],"model":str(cfg.get("model") or ""),"base_url":str(cfg.get("base_url") or ""),"configured":bool(cfg.get("encrypted_key"))})
            self._json(200,{"active_provider":settings.get("active_provider") or "","public_enabled":bool(settings.get("public_enabled")),"providers":providers,"category_providers":settings.get("category_providers",{})}); return
        if path == "/api/dashboard":
            with self._db() as db:
                profile_row=db.execute("SELECT data FROM users WHERE uid=?",(uid,)).fetchone()
                prime_row=db.execute("SELECT expires_at FROM miniapp_prime_members WHERE uid=? AND status='active'",(uid,)).fetchone()
                snow_row=db.execute("SELECT data FROM system WHERE key='miniapp_snow'").fetchone(); stars_row=db.execute("SELECT data FROM system WHERE key='miniapp_stars'").fetchone()
            # Admin receives Prime entitlements in the Mini App without a paid membership row.
            miniapp_prime=self._is_admin(user) or bool(prime_row and int(prime_row["expires_at"] or 0)>int(time.time()))
            try: stored_profile=json.loads(profile_row["data"] or "{}") if profile_row else {}
            except Exception: stored_profile={}
            legacy_profile=users_data.get(str(uid)) or users_data.get(uid) or {}
            profile=dict(legacy_profile)
            profile.update(stored_profile)
            legacy_date=str(legacy_profile.get("last_play_date") or legacy_profile.get("last_study_date") or "")
            stored_date=str(stored_profile.get("last_study_date") or "")
            legacy_streak=int(legacy_profile.get("streak",0) or 0)
            stored_streak=int(stored_profile.get("streak",0) or 0)
            today_ist=datetime.datetime.now(IST_TZ).date()
            if stored_date==today_ist.isoformat() and legacy_date==(today_ist-datetime.timedelta(days=1)).isoformat():
                profile["last_study_date"]=stored_date
                profile["streak"]=max(stored_streak,legacy_streak+1)
            elif legacy_date>stored_date:
                profile["last_study_date"]=legacy_date
                profile["streak"]=legacy_streak
            elif legacy_date==stored_date and legacy_date:
                profile["last_study_date"]=stored_date
                profile["streak"]=max(legacy_streak,stored_streak)
            phone = str(profile.get("phone_number") or "")
            phone_verified = bool(profile.get("phone_verified") and phone)
            phone_masked = ("•••• " + phone[-4:]) if phone_verified and len(phone) >= 4 else ""
            self._json(200, {"name": profile.get("name") or user.get("first_name", "Student"), "streak": int(profile.get("streak",0) or 0), "xp": int(profile.get("xp",0) or 0), "played": int(profile.get("played",0) or 0), "last_study_date": profile.get("last_study_date",""), "phone_verified": phone_verified, "phone_masked": phone_masked, "miniapp_prime": miniapp_prime, "effects": {"snow": not (snow_row and snow_row["data"]=="0"), "stars": not (stars_row and stars_row["data"]=="0")}, "admin": self._is_admin(user), "modules": ["Home", "Take Quiz", "Full-Length Mock Test", "Practice", "Profile", "Leaderboard", "Horticulture News", "Digital Library", "Prime Membership", "🌟 Gallery", "Achievements", "My Certificates", "Support"]}); return
        if path in ("/api/announcements","/api/admin/announcements"):
            admin_list=path.startswith("/api/admin/")
            if admin_list and not self._is_admin(user): self._json(403,{"error":"admin_only"}); return
            with self._db() as db: rows=db.execute("SELECT announcement_id,message FROM miniapp_announcements "+("" if admin_list else "WHERE active=1 ")+"ORDER BY sort_order,created_at DESC LIMIT 50").fetchall()
            self._json(200,{"announcements":[{"id":x["announcement_id"],"message":x["message"]} for x in rows]}); return
        if path == "/api/community/flashcards":
            params=urllib.parse.parse_qs(urlparse(self.path).query); mine=(params.get("mine") or ["0"])[0]=="1"
            sql="SELECT card_id,uid,display_name,username,front,back,created_at FROM community_flashcards"; args=()
            if mine: sql+=" WHERE uid=?"; args=(uid,)
            sql+=" ORDER BY CAST(created_at AS BIGINT) DESC LIMIT 100"
            with self._db() as db: rows=db.execute(sql,args).fetchall()
            cards=[{"id":x["card_id"],"uid":str(x["uid"]),"name":x["display_name"],"username":x["username"] or "","front":x["front"],"back":x["back"],"created_at":int(x["created_at"] or 0)} for x in rows]
            self._json(200,{"cards":cards,"total":len(cards)}); return
        if path == "/api/admin/miniapp-prime/list":
            if not self._is_admin(user): self._json(403,{"error":"admin_only"}); return
            with self._db() as db:
                rows=db.execute("SELECT uid,starts_at,expires_at,status FROM miniapp_prime_members ORDER BY CAST(starts_at AS BIGINT) DESC").fetchall()
                presence=db.execute("SELECT uid,display_name,username FROM miniapp_presence").fetchall()
            pmap={str(x["uid"]):x for x in presence}; now=int(time.time()); items=[]
            for x in rows:
                p=pmap.get(str(x["uid"])); active=x["status"]=="active" and int(x["expires_at"] or 0)>now
                items.append({"uid":str(x["uid"]),"name":p["display_name"] if p else "Telegram user","username":p["username"] if p else "","starts_at":int(x["starts_at"] or 0),"expires_at":int(x["expires_at"] or 0),"active":active})
            self._json(200,{"members":items,"active_count":sum(1 for x in items if x["active"]),"total_count":len(items)}); return
        if path == "/api/admin/mock-attempts":
            if not self._is_admin(user): self._json(403,{"error":"admin_only"}); return
            with self._db() as db:
                rows=db.execute("SELECT a.attempt_id,a.uid,a.test_id,a.started_at,a.submitted_at,a.status,a.result_json,t.data AS test_data,p.display_name,p.username FROM mock_attempts a LEFT JOIN mock_tests t ON t.test_id=a.test_id LEFT JOIN miniapp_presence p ON p.uid=a.uid ORDER BY CAST(a.started_at AS BIGINT) DESC LIMIT 200").fetchall()
            items=[]
            for row in rows:
                try: result=json.loads(row["result_json"] or "{}")
                except Exception: result={}
                try: test=json.loads(row["test_data"] or "{}")
                except Exception: test={}
                items.append({"attempt_id":row["attempt_id"],"uid":str(row["uid"]),"name":row["display_name"] or ("@"+row["username"] if row["username"] else "Telegram user"),"username":row["username"] or "","title":test.get("title","Deleted test"),"status":row["status"],"when":row["submitted_at"] or row["started_at"],"score":result.get("score"),"maximum":result.get("maximum"),"percentage":result.get("percentage")})
            self._json(200,{"attempts":items}); return
        if path == "/api/gallery":
            with self._db() as db:
                rows = db.execute("SELECT entry_id,owner_uid,visibility,status,data FROM gallery_entries").fetchall()
                is_bot = db.execute("SELECT 1 FROM users WHERE uid=?", (uid,)).fetchone() is not None
                is_prime = db.execute("SELECT 1 FROM premium WHERE uid=?", (uid,)).fetchone() is not None
            items=[]
            for row in rows:
                vis=row["visibility"]
                if (row["status"] == "published" and vis=="PUBLIC") or (row["status"] == "published" and vis=="BOT_USERS_ONLY" and is_bot) or (row["status"] == "published" and vis=="PRIME_MEMBERS_ONLY" and is_prime) or (vis=="PRIVATE" and row["owner_uid"]==uid) or (uid==str(self.admin_id)):
                    raw=json.loads(row["data"])
                    item={key:raw[key] for key in ("title","caption","category","student_name","college","rank","marks","achievement","date") if key in raw}
                    item["id"]=row["entry_id"]; item["visibility"]=vis; items.append(item)
            self._json(200, {"items": items}); return
        if path.startswith("/api/gallery/image/"):
            eid=path.rsplit("/",1)[-1]
            with self._db() as db:
                row=db.execute("SELECT owner_uid,visibility,status,original_path FROM gallery_entries WHERE entry_id=?",(eid,)).fetchone()
                is_bot=db.execute("SELECT 1 FROM users WHERE uid=?",(uid,)).fetchone() is not None
                is_prime=db.execute("SELECT 1 FROM premium WHERE uid=?",(uid,)).fetchone() is not None
            if not row: self._json(404,{"error":"not_found"}); return
            vis=row["visibility"]
            allowed=self._is_admin(user) or (row["status"]=="published" and vis=="PUBLIC") or (row["status"]=="published" and vis=="BOT_USERS_ONLY" and is_bot) or (row["status"]=="published" and vis=="PRIME_MEMBERS_ONLY" and is_prime) or (vis=="PRIVATE" and row["owner_uid"]==uid)
            file_path=row["original_path"] or ""
            if not allowed or not file_path or not os.path.isfile(file_path): self._json(404,{"error":"not_found"}); return
            with open(file_path,"rb") as image_file: data=image_file.read(5*1024*1024+1)
            if len(data)>5*1024*1024: self._json(413,{"error":"image_too_large"}); return
            self.send_response(200); self._cors_headers(); self.send_header("Content-Type","image/jpeg"); self.send_header("Cache-Control","private, no-store"); self.send_header("X-Content-Type-Options","nosniff"); self.send_header("Content-Length",str(len(data))); self.end_headers(); self.wfile.write(data); return
        if path == "/api/leaderboard":
            cutoff=int(time.time())-90
            with self._db() as db:
                rows=db.execute("SELECT uid,data FROM users").fetchall()
                live=db.execute("SELECT uid,display_name,username FROM miniapp_presence WHERE CAST(last_seen AS BIGINT)>?",(cutoff,)).fetchall()
                prime_rows=db.execute("SELECT uid,expires_at,status FROM miniapp_prime_members").fetchall()
                attempts=db.execute("SELECT uid,result_json FROM mock_attempts WHERE status='submitted' AND result_json IS NOT NULL").fetchall()
            online_ids={str(x["uid"]) for x in live}; presence_by_uid={str(x["uid"]):x for x in live}; known_ids=set()
            prime_ids={str(x["uid"]) for x in prime_rows if x["status"]=="active" and int(x["expires_at"] or 0)>int(time.time())}
            best_by_user={}
            count_by_user={}
            for attempt in attempts:
                try: result=json.loads(attempt["result_json"] or "{}")
                except Exception: result={}
                uid0=str(attempt["uid"])
                pct=float(result.get("percentage",0) or 0)
                score=float(result.get("score",0) or 0)
                previous=best_by_user.get(uid0,(-1.0,-1.0))
                if (pct,score)>previous: best_by_user[uid0]=(pct,score)
                count_by_user[uid0]=count_by_user.get(uid0,0)+1
            people=[]
            for row in rows:
                try: profile=json.loads(row["data"] or "{}")
                except Exception: profile={}
                if profile.get("is_blocked"): continue
                uid0=str(row["uid"]); known_ids.add(uid0)
                bot_profile=users_data.get(uid0,{})
                presence=presence_by_uid.get(uid0)
                display=str(profile.get("name") or profile.get("first_name") or (presence["display_name"] if presence else None) or profile.get("username") or "Horticulture Learner")[:60]
                best=best_by_user.get(uid0,(0.0,0.0))
                people.append({"name":display,"username":str(profile.get("username") or "")[:40],"best_percentage":round(best[0],2),"best_score":round(best[1],2),"mock_tests":count_by_user.get(uid0,0),"quiz_points":int(profile.get("quiz_points",0) or 0)+int(bot_profile.get("xp",0) or 0),"quiz_attempts":int(profile.get("quiz_attempts",0) or 0)+int(bot_profile.get("played",0) or 0),"streak":int(profile.get("streak",0) or 0),"played":int(profile.get("played",0) or 0),"online":uid0 in online_ids,"is_prime":uid0 in prime_ids})
            for uid0,bot_profile in users_data.items():
                uid0=str(uid0)
                if uid0 in known_ids or not isinstance(bot_profile,dict) or bot_profile.get("is_blocked"): continue
                known_ids.add(uid0)
                presence=presence_by_uid.get(uid0)
                people.append({"name":str(bot_profile.get("name") or (presence["display_name"] if presence else None) or "Horticulture Learner")[:60],"username":str(bot_profile.get("username") or (presence["username"] if presence else ""))[:40],"best_percentage":0.0,"best_score":0.0,"mock_tests":0,"quiz_points":int(bot_profile.get("xp",0) or 0),"quiz_attempts":int(bot_profile.get("played",0) or 0),"streak":int(bot_profile.get("streak",0) or 0),"played":int(bot_profile.get("played",0) or 0),"online":uid0 in online_ids,"is_prime":uid0 in prime_ids})
            sort_mode=(urllib.parse.parse_qs(urlparse(self.path).query).get("sort") or ["mock"])[0]
            for uid0,presence in presence_by_uid.items():
                if uid0 in known_ids: continue
                people.append({"name":str(presence["display_name"] or "Horticulture Learner")[:60],"username":str(presence["username"] or "")[:40],"best_percentage":0.0,"best_score":0.0,"mock_tests":0,"quiz_points":0,"quiz_attempts":0,"streak":0,"played":0,"online":True,"is_prime":uid0 in prime_ids})
            people.sort(key=lambda x:((x["streak"],x["played"],x["best_percentage"]) if sort_mode=="streak" else (x["quiz_points"],x["quiz_attempts"],x["played"]) if sort_mode=="quiz" else (x["best_percentage"],x["best_score"],x["mock_tests"],x["streak"])),reverse=True)
            self._json(200,{"participants":people,"total":len(people),"online_count":len(online_ids),"ranking":"best_mock_percentage"}); return
        if path == "/api/leaderboard/weekly":
            now_ist = datetime.datetime.now(IST_TZ)
            week_start = datetime.datetime.combine(now_ist.date() - datetime.timedelta(days=now_ist.weekday()), datetime.time.min, tzinfo=IST_TZ)
            week_end = week_start + datetime.timedelta(days=7)
            week_start_ts = int(week_start.timestamp())
            week_end_ts = int(week_end.timestamp())
            with self._db() as db:
                baseline_row = db.execute("SELECT data FROM system WHERE key='weekly_leaderboard_start'").fetchone()
                try: baseline_ts = int(json.loads(baseline_row["data"])) if baseline_row else int(time.time())
                except Exception: baseline_ts = int(time.time())
                user_rows = db.execute("SELECT uid,data FROM users").fetchall()
                live_rows = db.execute("SELECT uid,display_name,username FROM miniapp_presence WHERE CAST(last_seen AS BIGINT)>?", (int(time.time())-90,)).fetchall()
                prime_rows = db.execute("SELECT uid,expires_at,status FROM miniapp_prime_members").fetchall()
                live_attempts = db.execute("SELECT uid,data FROM users").fetchall()
                mock_rows = db.execute("SELECT a.uid,a.submitted_at,a.result_json,t.data AS test_data FROM mock_attempts a JOIN mock_tests t ON t.test_id=a.test_id WHERE a.status='submitted' AND a.result_json IS NOT NULL AND CAST(a.submitted_at AS BIGINT)>=? AND CAST(a.submitted_at AS BIGINT)<? AND CAST(a.submitted_at AS BIGINT)>=?", (week_start_ts,week_end_ts,baseline_ts)).fetchall()
            online_ids={str(x["uid"]) for x in live_rows}
            presence_by_uid={str(x["uid"]):x for x in live_rows}
            prime_ids={str(x["uid"]) for x in prime_rows if x["status"]=="active" and int(x["expires_at"] or 0)>int(time.time())}
            people={}
            def weekly_person(uid0, profile=None):
                uid0=str(uid0)
                if uid0 not in people:
                    p=profile or {}
                    presence=presence_by_uid.get(uid0)
                    display=str(p.get("name") or p.get("first_name") or (presence["display_name"] if presence else None) or p.get("username") or "Horticulture Learner")[:60]
                    people[uid0]={"uid":uid0,"name":display,"username":str(p.get("username") or (presence["username"] if presence else "") or "")[:40],"live_quizzes":0,"mock_tests":0,"test_series":0,"attempts":0,"points":0.0,"correct":0,"wrong":0,"questions":0,"online":uid0 in online_ids,"is_prime":uid0 in prime_ids}
                return people[uid0]
            for row in user_rows:
                try: profile=json.loads(row["data"] or "{}")
                except Exception: profile={}
                if profile.get("is_blocked"): continue
                weekly_person(row["uid"],profile)
                for entry in profile.get("quiz_history",[]) or []:
                    try: ts=float(entry.get("timestamp",0) or 0)
                    except Exception: continue
                    if not (week_start_ts <= ts < week_end_ts): continue
                    # Only scheduled group live quizzes count; direct polls and legacy score-only rows are excluded.
                    if entry.get("mode") != "Live Quiz" or entry.get("legacy_record"): continue
                    p=weekly_person(row["uid"],profile)
                    correct=int(entry.get("correct",0) or 0); wrong=int(entry.get("wrong",0) or 0); unanswered=int(entry.get("unanswered",0) or 0)
                    p["live_quizzes"]+=1; p["attempts"]+=1; p["points"]+=float(entry.get("score",0) or 0)
                    p["correct"]+=correct; p["wrong"]+=wrong; p["questions"]+=correct+wrong+unanswered
            for row in mock_rows:
                try:
                    result=json.loads(row["result_json"] or "{}")
                    test=json.loads(row["test_data"] or "{}")
                except Exception: continue
                kind=str(test.get("test_type","full_mock")).lower()
                if kind not in ("full_mock","test_series"): continue
                p=weekly_person(row["uid"])
                if kind=="test_series": p["test_series"]+=1
                else: p["mock_tests"]+=1
                p["attempts"]+=1
                p["points"]+=float(result.get("score",0) or 0)
                p["correct"]+=int(result.get("correct",0) or 0)
                p["wrong"]+=int(result.get("incorrect",0) or 0)
                p["questions"]+=int(result.get("attempted",0) or 0)
            for uid0,presence in presence_by_uid.items():
                if uid0 not in people:
                    weekly_person(uid0,{"name":presence["display_name"],"username":presence["username"]})
            ranked=[]
            for p in people.values():
                p["points"]=round(p["points"],2)
                p["accuracy"]=round(100*p["correct"]/p["questions"],1) if p["questions"] else 0.0
                p["tests"]=p["mock_tests"]+p["test_series"]
                ranked.append(p)
            ranked.sort(key=lambda x:(x["points"],x["correct"],x["attempts"],x["accuracy"]),reverse=True)
            self._json(200,{"participants":ranked,"total":len(ranked),"online_count":len(online_ids),"week_start":week_start.isoformat(),"week_end":(week_end-datetime.timedelta(seconds=1)).isoformat(),"week_start_ts":week_start_ts,"week_end_ts":week_end_ts,"mock_series_counting_from":baseline_ts,"timezone":"Asia/Kolkata","ranking":"weekly_total_points"}); return
        if path == "/api/admin/export-targets":
            if not self._is_admin(user): self._json(403,{"error":"admin_only"}); return
            groups=[{"id":str(gid),"title":str(info.get("title") or gid)} for gid,info in saved_groups.items()]
            self._json(200,{"channel":CHANNEL_USERNAME,"groups":groups}); return
        if path == "/api/admin/practice-sets":
            if not self._is_admin(user): self._json(403,{"error":"admin_only"}); return
            with self._db() as db:
                rows=db.execute("SELECT topic,question_type,access_tier,COUNT(*) AS total,SUM(is_golden) AS golden_count FROM practice_questions GROUP BY topic,question_type,access_tier ORDER BY topic,question_type").fetchall()
                qs=db.execute("SELECT question_id,topic,question_type,question_json,is_golden,access_tier FROM practice_questions ORDER BY topic,created_at ASC").fetchall()
            sets={}
            for x in rows:
                item=sets.setdefault(x["topic"],{"topic":x["topic"],"count":0,"access_tier":x["access_tier"],"golden_count":0,"question_types":[],"counts_by_type":{},"questions":[]})
                item["count"]+=int(x["total"])
                item["golden_count"]+=int(x["golden_count"] or 0)
                qtype=str(x["question_type"] or "mcq")
                if qtype not in item["question_types"]: item["question_types"].append(qtype)
                item["counts_by_type"][qtype]=item["counts_by_type"].get(qtype,0)+int(x["total"])
                if x["access_tier"]=="premium": item["access_tier"]="premium"
            for x in qs:
                item=sets.get(x["topic"])
                if item is None: continue
                try: q=json.loads(x["question_json"] or "{}")
                except Exception: q={}
                item["questions"].append({"id":x["question_id"],"text":str(q.get("question") or q.get("text") or q.get("front") or "")[:180],"is_golden":bool(x["is_golden"]),"access_tier":x["access_tier"],"question_type":str(x["question_type"] or "mcq"),"question":q})
            for item in sets.values():
                item["question_types"].sort()
                item["questions"].sort(key=lambda entry: (entry.get("question",{}).get("order_index",1000000000),entry.get("id","")))
            self._json(200,{"sets":list(sets.values())}); return
        if path == "/api/practice/topics":
            with self._db() as db:
                prime_row=db.execute("SELECT expires_at FROM miniapp_prime_members WHERE uid=? AND status='active'",(uid,)).fetchone()
                rows=db.execute("SELECT topic,access_tier,COUNT(*) AS total FROM practice_questions WHERE question_type='mcq' GROUP BY topic,access_tier ORDER BY topic").fetchall()
            is_prime=bool(prime_row and int(prime_row["expires_at"] or 0)>int(time.time()))
            grouped={}
            for x in rows:
                item=grouped.setdefault(x["topic"],{"topic":x["topic"],"count":0,"access_tier":x["access_tier"],"is_locked":False})
                item["count"]+=int(x["total"])
                if x["access_tier"]=="premium": item["access_tier"]="premium"
            topics=[]
            for item in grouped.values():
                item["is_locked"]=item["access_tier"]=="premium" and not (is_prime or self._is_admin(user))
                topics.append(item)
            existing={x["topic"] for x in topics}
            for name in ("Pomology","Olericulture","Floriculture","Post-Harvest Technology"):
                if name not in existing: topics.append({"topic":name,"count":0,"access_tier":"premium","is_locked":not (is_prime or self._is_admin(user))})
            self._json(200,{"topics":topics}); return
        if path == "/api/practice/questions":
            params=urllib.parse.parse_qs(urlparse(self.path).query)
            topic=str((params.get("topic") or [""])[0])[:80]
            exam=str((params.get("exam") or [""])[0])[:40]
            year=str((params.get("year") or [""])[0])[:4]
            qtype=str((params.get("type") or ["mcq"])[0])[:20]
            try: limit=max(1,min(500,int((params.get("limit") or ["500"])[0])))
            except Exception: limit=500
            shuffle_questions = str((params.get("shuffle") or ["1"])[0]).strip().lower() not in ("0", "false", "off", "no")
            with self._db() as db:
                prime_row=db.execute("SELECT expires_at FROM miniapp_prime_members WHERE uid=? AND status='active'",(uid,)).fetchone()
                is_prime=bool(prime_row and int(prime_row["expires_at"] or 0)>int(time.time()))
                sql="SELECT question_id,topic,exam,year,question_json,access_tier,is_golden FROM practice_questions WHERE question_type=?"
                args=[qtype]
                if topic: sql+=" AND topic=?"; args.append(topic)
                if exam: sql+=" AND exam=?"; args.append(exam)
                if year.isdigit(): sql+=" AND year=?"; args.append(int(year))
                if not (is_prime or self._is_admin(user)):
                    if topic:
                        tier_row=db.execute("SELECT MAX(CASE WHEN access_tier='premium' THEN 1 ELSE 0 END) AS premium FROM practice_questions WHERE topic=? AND question_type=?",(topic,qtype)).fetchone()
                        if tier_row and int(tier_row["premium"] or 0):
                            self._json(403,{"error":"premium_required","message":"This question set is reserved for Prime Members."}); return
                    sql+=" AND access_tier='public'"
                sql+=(" ORDER BY RANDOM()" if shuffle_questions else " ORDER BY created_at ASC")+" LIMIT ?"; args.append(limit)
                rows=db.execute(sql,tuple(args)).fetchall()
            items=[]
            for x in rows:
                try: q=json.loads(x["question_json"] or "{}")
                except Exception: q={}
                q.update({"id":x["question_id"],"topic":x["topic"],"exam":x["exam"],"year":x["year"],"is_golden":bool(x["is_golden"])})
                if qtype=="origin": q["question"]=q.get("question") or ("What is the centre of origin of "+str(q.get("crop","this crop"))+"?")
                items.append(q)
            items=self._with_question_photo_urls(items, uid)
            self._json(200,{"questions":items,"total":len(items)}); return
        if path == "/api/mock/review":
            with self._db() as db:
                errors=db.execute("SELECT error_id,test_id,question_id,question_json,user_answer,correct_answer,created_at FROM mock_error_bank WHERE uid=? ORDER BY created_at DESC LIMIT 100",(uid,)).fetchall()
                marks=db.execute("SELECT bookmark_id,question_key,question_json,created_at FROM mock_bookmarks WHERE uid=? ORDER BY created_at DESC LIMIT 100",(uid,)).fetchall()
            def unpack_review(row,kind):
                try: q=json.loads(row["question_json"] or "{}")
                except Exception: q={}
                options=q.get("options",[])
                correct=q.get("correct",q.get("answer",q.get("answer_key")))
                user_answer=None
                if kind=="error":
                    try: correct=json.loads(row["correct_answer"] or "null")
                    except Exception: pass
                    try: user_answer=json.loads(row["user_answer"] or "null")
                    except Exception: user_answer=row["user_answer"]
                def answer_label(value):
                    vals=value if isinstance(value,list) else [value]
                    labels=[]
                    for v in vals:
                        if isinstance(v,int) and 0<=v<len(options): labels.append(str(options[v]))
                        elif v is not None: labels.append(str(v))
                    return ", ".join(labels) if labels else "Not available"
                item={"kind":kind,"id":row["error_id"] if kind=="error" else row["bookmark_id"],"question":q.get("question") or q.get("text") or q.get("front","Question"),"options":options,"explanation":q.get("explanation") or q.get("explanation_text") or q.get("back",""),"correct":answer_label(correct),"user_answer":answer_label(user_answer) if kind=="error" else None,"created_at":row["created_at"]}
                return item
            self._json(200,{"errors":[unpack_review(x,"error") for x in errors],"bookmarks":[unpack_review(x,"bookmark") for x in marks]}); return
        if path == "/api/admin/my-quizzes":
            if not self._is_admin(user): self._json(403,{"error":"admin_only"}); return
            linked={}
            with self._db() as db:
                rows=db.execute("SELECT test_id,status,data FROM mock_tests WHERE substr(test_id,1,8)='botquiz_'").fetchall()
            for row in rows:
                try: d=json.loads(row["data"] or "{}")
                except Exception: continue
                qid=str(d.get("source_quiz_id") or "")
                if qid:
                    item=linked.setdefault(qid,{"enabled":False,"locked":False,"prime_only":True,"sets":0})
                    item["enabled"]=row["status"] in ("published","active","upcoming") or item["enabled"]
                    item["locked"]=bool(d.get("is_locked",False))
                    item["prime_only"]=bool(d.get("prime_only",True))
                    item["sets"]+=1
            items=[]
            for qid,q in quizzes.items():
                if str(q.get("owner"))!=uid and not self._is_admin(user): continue
                state=linked.get(str(qid),{})
                assigned=q.get("miniapp_assignments") if isinstance(q.get("miniapp_assignments"),list) else (["test_series"] if state.get("enabled") else [])
                question_index=[]
                quiz_questions=q.get("questions",[]) if isinstance(q.get("questions"),list) else []
                ids_changed=False
                for question_number,question_item in enumerate(quiz_questions,1):
                    if not isinstance(question_item,dict): continue
                    internal_id=str(question_item.get("question_id") or "").strip()
                    if not internal_id:
                        internal_id="HMQ-"+uuid.uuid4().hex[:12].upper()
                        question_item["question_id"]=internal_id
                        ids_changed=True
                    question_index.append({"id":internal_id,"question":str(question_item.get("question") or question_item.get("text") or question_item.get("front") or "")[:500],"options":[str(option)[:250] for option in question_item.get("options",[])[:8]] if isinstance(question_item.get("options"),list) else [],"source_question_id":str(question_item.get("source_question_id") or "")[:100]})
                if ids_changed:
                    with self._db() as db:
                        db.execute("UPDATE quizzes SET data=? WHERE quiz_id=?",(json.dumps(q,ensure_ascii=False),str(qid)))
                    needs_save=True
                items.append({"id":str(qid),"title":str(q.get("topic") or q.get("subject") or "My Quiz"),"subject":str(q.get("subject") or "General Horticulture"),"questions":len(quiz_questions),"question_index":question_index,"question_ids":[item["id"] for item in question_index],"assigned_sections":assigned,"timer":int(q.get("timer",40) or 40),"mark_correct":float(q.get("mark_correct",4) if q.get("mark_correct") is not None else 4),"mark_wrong":float(q.get("mark_wrong",-1) if q.get("mark_wrong") is not None else -1),"shuffle":str(q.get("shuffle","none")),"mode":str(q.get("mode","live")),"schedule_time":str(q.get("schedule_time","Off") or "Off"),"auto_delete":int(q.get("auto_delete",0) or 0),"question_tags":[str(x.get("tag","") or "") for x in quiz_questions if isinstance(x,dict)],**state})
            self._json(200,{"quizzes":items}); return
        if path in ("/api/mock/tests","/api/admin/mock-tests"):
            admin_path=path.startswith("/api/admin/")
            if admin_path and not self._is_admin(user): self._json(403,{"error":"admin_only"}); return
            wanted=str((urllib.parse.parse_qs(urlparse(self.path).query).get("kind") or ["full_mock"])[0])
            with self._db() as db:
                rows=db.execute("SELECT test_id,status,data FROM mock_tests"+("" if admin_path else " WHERE status IN ('published','active','upcoming')")).fetchall()
                lock_rows=db.execute("SELECT category,locked FROM test_series_category_locks").fetchall()
                prime_row=db.execute("SELECT expires_at FROM miniapp_prime_members WHERE uid=? AND status='active'",(uid,)).fetchone()
            locks={str(x["category"]):bool(x["locked"]) for x in lock_rows}; items=[]
            is_prime=bool(prime_row and int(prime_row["expires_at"] or 0)>int(time.time()))
            for row in rows:
                item=json.loads(row["data"]); kind=item.get("test_type","full_mock"); category=item.get("series_category","")
                if not admin_path and (kind!=wanted or (kind=="test_series" and locks.get(category,False))): continue
                if not admin_path and item.get("source_quiz_id") and item.get("is_locked",False): continue
                item["id"]=row["test_id"]; item["status"]=row["status"]; item["test_type"]=kind
                if admin_path:
                    test_questions=item.get("questions",[]) if isinstance(item.get("questions"),list) else []
                    used_ids=set(); changed_ids=False
                    for question_item in test_questions:
                        if not isinstance(question_item,dict): continue
                        question_id=str(question_item.get("question_id") or question_item.get("id") or "").strip()
                        if not question_id or question_id.isdigit() or question_id in used_ids:
                            question_id="HMQ-"+uuid.uuid4().hex[:12].upper()
                            changed_ids=True
                        question_item["id"]=question_id
                        question_item["question_id"]=question_id
                        used_ids.add(question_id)
                    if changed_ids:
                        item["questions"]=test_questions
                        with self._db() as db:
                            db.execute("UPDATE mock_tests SET data=?,updated_at=? WHERE test_id=?",(json.dumps(item,ensure_ascii=False),str(int(time.time())),str(row["test_id"])))
                if kind=="test_series" and not item.get("is_handbook_series") and not item.get("access_tier_admin_set"): tier="premium"
                else: tier=item.get("access_tier") or ("premium" if item.get("source_quiz_id") and item.get("prime_only",True) else ("premium" if kind=="test_series" else "public"))
                item["access_tier"]=tier
                scheduled_at=int(item.get("scheduled_open_at") or 0)
                item["scheduled_open_at"]=scheduled_at
                if not admin_path and scheduled_at>int(time.time()) and row["status"] in ("published","active"): item["status"]="upcoming"
                item["questions_count"]=len(item.get("questions",[]));
                if not admin_path: item.pop("questions",None)
                items.append(item)
            self._json(200,{"tests":items}); return
        if path == "/api/test-series/categories":
            with self._db() as db: rows=db.execute("SELECT category,locked FROM test_series_category_locks").fetchall()
            state={str(x["category"]):bool(x["locked"]) for x in rows}; cats=["Fruit Science","Vegetable Science","General Horticulture"]
            self._json(200,{"categories":[{"category":c,"locked":state.get(c,False)} for c in cats]}); return
        if path == "/api/test-series":
            with self._db() as db:
                rows=db.execute("SELECT test_id,status,data FROM mock_tests WHERE status IN ('published','active','upcoming')").fetchall()
                lock_rows=db.execute("SELECT category,locked FROM test_series_category_locks").fetchall()
                prime_row=db.execute("SELECT expires_at FROM miniapp_prime_members WHERE uid=? AND status='active'",(uid,)).fetchone()
            locks={str(x["category"]):bool(x["locked"]) for x in lock_rows}; items=[]
            is_prime=bool(prime_row and int(prime_row["expires_at"] or 0)>int(time.time()))
            for row in rows:
                item=json.loads(row["data"])
                if item.get("test_type")!="test_series" or locks.get(item.get("series_category",""),False): continue
                if item.get("source_quiz_id") and item.get("is_locked",False): continue
                item["id"]=row["test_id"]; item["status"]=row["status"]
                if not item.get("is_handbook_series") and not item.get("access_tier_admin_set"): tier="premium"
                else: tier=item.get("access_tier") or ("premium" if item.get("source_quiz_id") and item.get("prime_only",True) else "premium")
                item["access_tier"]=tier
                scheduled_at=int(item.get("scheduled_open_at") or 0); item["scheduled_open_at"]=scheduled_at
                if scheduled_at>int(time.time()) and row["status"] in ("published","active"): item["status"]="upcoming"
                item["questions_count"]=len(item.get("questions",[])); item.pop("questions",None); items.append(item)
            self._json(200,{"tests":items}); return
        if path == "/api/my/statistics":
            # Combine Mini App attempts (mini quizzes, test series and mock tests)
            # with the learner's saved Telegram live-quiz history.
            with self._db() as db:
                rows = db.execute(
                    "SELECT a.attempt_id,a.test_id,a.submitted_at,a.result_json,t.data AS test_data "
                    "FROM mock_attempts a LEFT JOIN mock_tests t ON t.test_id=a.test_id "
                    "WHERE a.uid=? AND a.status='submitted' ORDER BY a.submitted_at DESC LIMIT 100",
                    (uid,),
                ).fetchall()
                profile_row = db.execute("SELECT data FROM users WHERE uid=?", (uid,)).fetchone()
            try:
                stored_profile = json.loads(profile_row["data"] or "{}") if profile_row else {}
            except Exception:
                stored_profile = {}
            legacy_profile = users_data.get(str(uid)) or users_data.get(uid) or {}
            profile = dict(legacy_profile)
            profile.update(stored_profile)

            attempts = []
            for row in rows:
                try:
                    result = json.loads(row["result_json"] or "{}")
                except Exception:
                    result = {}
                try:
                    test = json.loads(row["test_data"] or "{}")
                except Exception:
                    test = {}
                test_type = str(test.get("test_type") or "full_mock").lower()
                if test_type == "test_series":
                    activity_type, activity_label = "test_series", "Test Series"
                elif test_type in ("mini_quiz", "practice_quiz", "topic_quiz") or test.get("source_quiz_id"):
                    activity_type, activity_label = "mini_quiz", "Mini Quiz"
                else:
                    activity_type, activity_label = "mock_test", "Mock Test"
                try:
                    stamp = float(row["submitted_at"] or 0)
                    when = datetime.datetime.fromtimestamp(stamp, IST_TZ).strftime("%d %b %Y · %I:%M %p") if stamp else "Completed"
                except Exception:
                    stamp = 0
                    when = str(row["submitted_at"] or "Completed")
                total = int(result.get("total") or 0)
                correct = int(result.get("correct") or 0)
                incorrect = int(result.get("incorrect") or 0)
                unanswered = int(result.get("unattempted", result.get("unanswered", 0)) or 0)
                percentage = float(result.get("percentage") or 0)
                attempts.append({
                    "attempt_id": str(row["attempt_id"]),
                    "title": str(test.get("title") or activity_label),
                    "type": activity_type,
                    "type_label": activity_label,
                    "category": str(test.get("series_category") or test.get("topic") or activity_label),
                    "submitted_at": when,
                    "timestamp": stamp,
                    "score": float(result.get("score") or 0),
                    "maximum": float(result.get("maximum") or 0),
                    "percentage": percentage,
                    "correct": correct,
                    "incorrect": incorrect,
                    "unanswered": unanswered,
                    "total": total,
                })

            quiz_history = profile.get("quiz_history", [])
            if isinstance(quiz_history, list):
                for record in quiz_history[-100:]:
                    if not isinstance(record, dict):
                        continue
                    try:
                        correct = int(record.get("correct") or 0)
                        incorrect = int(record.get("wrong", record.get("incorrect", 0)) or 0)
                        unanswered = int(record.get("unanswered", record.get("unattempted", 0)) or 0)
                        questions = record.get("questions") if isinstance(record.get("questions"), list) else []
                        total = len(questions) or correct + incorrect + unanswered
                        stamp = float(record.get("timestamp") or 0)
                        percentage = float(record.get("accuracy") or (100 * correct / total if total else 0))
                        when = str(record.get("date") or (
                            datetime.datetime.fromtimestamp(stamp, IST_TZ).strftime("%d %b %Y · %I:%M %p")
                            if stamp else "Completed"
                        ))
                        attempts.append({
                            "attempt_id": "live-" + str(record.get("session_id") or record.get("quiz_id") or stamp),
                            "title": str(record.get("title") or record.get("topic") or "Live Quiz"),
                            "type": "live_quiz",
                            "type_label": "Live Quiz",
                            "category": str(record.get("category") or record.get("topic") or "Live Quiz"),
                            "submitted_at": when,
                            "timestamp": stamp,
                            "score": float(record.get("score") or 0),
                            "maximum": float(total),
                            "percentage": percentage,
                            "correct": correct,
                            "incorrect": incorrect,
                            "unanswered": unanswered,
                            "total": total,
                        })
                    except (TypeError, ValueError):
                        continue

            practice_history = profile.get("practice_attempts", [])
            if isinstance(practice_history, list):
                for record in practice_history[-200:]:
                    if not isinstance(record, dict):
                        continue
                    try:
                        source_kind = str(record.get("source_kind") or "mini").lower()
                        activity_type, activity_label = ("pyq_practice", "PYQ Practice") if source_kind == "pyq" else ("mini_quiz", "Mini Quiz")
                        correct = int(record.get("correct") or 0)
                        incorrect = int(record.get("incorrect") or 0)
                        unanswered = int(record.get("unanswered") or 0)
                        total = int(record.get("total") or correct + incorrect + unanswered)
                        stamp = float(record.get("timestamp") or 0)
                        percentage = float(record.get("percentage") or (100 * correct / total if total else 0))
                        when = str(record.get("date") or (
                            datetime.datetime.fromtimestamp(stamp, IST_TZ).strftime("%d %b %Y · %I:%M %p")
                            if stamp else "Completed"
                        ))
                        attempts.append({
                            "attempt_id": str(record.get("attempt_id") or ("practice-" + str(stamp))),
                            "title": str(record.get("topic") or activity_label),
                            "type": activity_type,
                            "type_label": activity_label,
                            "category": str(record.get("topic") or activity_label),
                            "submitted_at": when,
                            "timestamp": stamp,
                            "score": float(record.get("score") or 0),
                            "maximum": float(record.get("maximum") or total),
                            "percentage": percentage,
                            "correct": correct,
                            "incorrect": incorrect,
                            "unanswered": unanswered,
                            "total": total,
                        })
                    except (TypeError, ValueError):
                        continue

            attempts.sort(key=lambda item: float(item.get("timestamp") or 0), reverse=True)
            correct_total = sum(int(item.get("correct") or 0) for item in attempts)
            incorrect_total = sum(int(item.get("incorrect") or 0) for item in attempts)
            unanswered_total = sum(int(item.get("unanswered") or 0) for item in attempts)
            total_questions = sum(int(item.get("total") or 0) for item in attempts)
            attempted_questions = correct_total + incorrect_total
            percentages = [float(item.get("percentage") or 0) for item in attempts]
            profile_played = max(0, int(profile.get("played", 0) or 0))
            summary = {
                "total_attempts": max(len(attempts), profile_played),
                "recorded_attempts": len(attempts),
                "other_activity": max(0, profile_played - len(attempts)),
                "mini_quizzes": sum(1 for item in attempts if item["type"] == "mini_quiz"),
                "pyq_practice": sum(1 for item in attempts if item["type"] == "pyq_practice"),
                "test_series": sum(1 for item in attempts if item["type"] == "test_series"),
                "mock_tests": sum(1 for item in attempts if item["type"] == "mock_test"),
                "live_quizzes": sum(1 for item in attempts if item["type"] == "live_quiz"),
                "total_questions": total_questions,
                "questions_attempted": attempted_questions,
                "correct": correct_total,
                "incorrect": incorrect_total,
                "unanswered": unanswered_total,
                "accuracy": round(100 * correct_total / attempted_questions, 1) if attempted_questions else 0,
                "average_score": round(sum(percentages) / len(percentages), 1) if percentages else 0,
                "best_score": round(max(percentages), 1) if percentages else 0,
                "xp": max(0, int(profile.get("xp", 0) or 0)),
                "streak": max(0, int(profile.get("streak", 0) or 0)),
            }
            self._json(200, {"summary": summary, "attempts": attempts[:100]}); return
        if path == "/api/mock/history":
            with self._db() as db:
                rows=db.execute("SELECT a.attempt_id,a.test_id,a.submitted_at,a.result_json,t.data AS test_data FROM mock_attempts a LEFT JOIN mock_tests t ON t.test_id=a.test_id WHERE a.uid=? AND a.status='submitted' ORDER BY a.submitted_at DESC LIMIT 50",(uid,)).fetchall()
            items=[]
            for row in rows:
                try: result=json.loads(row["result_json"] or "{}")
                except Exception: result={}
                try: test=json.loads(row["test_data"] or "{}")
                except Exception: test={}
                items.append({"attempt_id":row["attempt_id"],"title":test.get("title","Mock Test"),"submitted_at":row["submitted_at"],"score":result.get("score",0),"maximum":result.get("maximum",0),"percentage":result.get("percentage",0),"correct":result.get("correct",0),"incorrect":result.get("incorrect",0),"unattempted":result.get("unattempted",0),"total":result.get("total",0)})
            self._json(200, {"attempts":items}); return
        if path == "/api/mock/resume":
            aid=urlparse(self.path).query.replace("attempt_id=", "", 1)[:64]
            with self._db() as db:
                row=db.execute("SELECT * FROM mock_attempts WHERE attempt_id=? AND uid=? AND status='running'",(aid,uid)).fetchone()
                if not row: self._json(404,{"error":"attempt_unavailable"}); return
                testrow=db.execute("SELECT data FROM mock_tests WHERE test_id=?",(row["test_id"],)).fetchone()
            test=json.loads(testrow["data"]); stored=json.loads(row["answers_json"] or "{}"); settings=stored.pop("__settings__",{}) if isinstance(stored.get("__settings__"),dict) else {}
            selected_ids=set(str(x) for x in settings.get("question_ids",[]))
            resume_questions=[q for i,q in enumerate(test.get("questions",[])) if not selected_ids or str(q.get("id") or q.get("question_id") or q.get("source_question_id") or i) in selected_ids]
            safe=self._with_question_photo_urls([{k:v for k,v in q.items() if k not in ("correct","answer","answer_key","explanation","book_reference","page_reference","reference_pages","source_title","source_date","source_reference","source_url")} for q in resume_questions], uid)
            self._json(200,{"attempt_id":aid,"deadline":int(row["deadline_at"]),"answers":stored,"questions":safe,"mode":settings.get("mode","exam"),"settings":settings}); return
        if path == "/api/admin/question-reports":
            if not self._is_admin(user):
                self._json(403, {"error":"admin_only"}); return
            with self._db() as db:
                self._ensure_question_report_schema(db)
                rows = db.execute("SELECT report_id,question_id,source_question_id,question_text,reason,source,topic,target_id,reporter_uid,reporter_name,created_at FROM miniapp_question_reports ORDER BY created_at DESC LIMIT 100").fetchall()
            reports = [{
                "report_id":str(row["report_id"]),
                "question_id":str(row["question_id"]),
                "source_question_id":str(row["source_question_id"] or ""),
                "question_text":str(row["question_text"] or ""),
                "reason":str(row["reason"] or ""),
                "source":str(row["source"] or ""),
                "topic":str(row["topic"] or ""),
                "target_id":str(row["target_id"] or ""),
                "reporter_uid":str(row["reporter_uid"]),
                "reporter_name":str(row["reporter_name"] or "Horticulture Learner"),
                "created_at":str(row["created_at"])
            } for row in rows]
            self._json(200, {"reports":reports}); return

        if path == "/api/discussion":
            admin = self._is_admin(user)
            prime = admin or self._discussion_prime(uid)
            with self._db() as db:
                self._ensure_discussion_schema(db)
                cutoff = self._discussion_cutoff()
                db.execute("DELETE FROM discussion_messages WHERE created_at < ?", (cutoff,))
                db.execute("DELETE FROM discussion_reports WHERE created_at < ?", (cutoff,))
                opened = self._discussion_public(db)
                rows = db.execute("SELECT message_id,uid,display_name,message_text,image_data,image_mime,question_id,created_at FROM discussion_messages ORDER BY created_at ASC LIMIT 150").fetchall() if admin or (prime and opened) else []
            allowed = bool(admin or (prime and opened))
            messages = [{"id":str(r["message_id"]),"uid":str(r["uid"]),"name":str(r["display_name"] or "Horticulture Learner"),"text":str(r["message_text"] or ""),"image":("data:"+str(r["image_mime"] or "image/jpeg")+";base64,"+str(r["image_data"])) if r["image_data"] else "","question_id":str(r["question_id"] or ""),"created_at":str(r["created_at"] or ""),"is_admin":str(r["uid"])==str(self.admin_id)} for r in rows]
            self._json(200, {"allowed":allowed,"public":opened,"admin":admin,"prime":prime,"messages":messages}); return
        self._json(404, {"error":"not_found"})

    def do_POST(self):
        global needs_save

        user=self._user()
        if not user: self._json(401,{"error":"invalid_or_expired_init_data"}); return
        uid=str(user["id"]); path=urlparse(self.path).path
        try: body=self._body()
        except Exception: self._json(400,{"error":"invalid_json"}); return
        if path == "/api/question/report":
            question_id = str(body.get("question_id") or "").strip()[:180]
            if not question_id:
                self._json(400, {"error":"question_id_required"}); return
            source_question_id = str(body.get("source_question_id") or "").strip()[:180]
            target_id = str(body.get("target_id") or "").strip()[:180]
            question_text = str(body.get("question") or "").strip()[:4000]
            reason = str(body.get("reason") or "").strip()[:1200] or "No additional details provided."
            source = str(body.get("source") or "question").strip()[:80]
            topic = str(body.get("topic") or "").strip()[:180]
            report_id = uuid.uuid4().hex
            created_at = str(int(time.time()))
            reporter_name = str(user.get("first_name") or "Horticulture Learner")
            last_name = str(user.get("last_name") or "").strip()
            if last_name:
                reporter_name += " " + last_name
            reporter_name = reporter_name[:100]
            with self._db() as db:
                self._ensure_question_report_schema(db)
                db.execute(
                    "INSERT INTO miniapp_question_reports(report_id,question_id,source_question_id,question_text,reason,source,topic,target_id,reporter_uid,reporter_name,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                    (report_id,question_id,source_question_id,question_text,reason,source,topic,target_id,uid,reporter_name,created_at)
                )
            def report_line(value, limit=900):
                return str(value or "").replace("\r", " ").replace("\n", " ").strip()[:limit]
            notification = (
                "⚠️ HORTICULTURE MASTER · QUESTION REPORT\n"
                "Question ID: " + report_line(question_id,180) + "\n"
                + ("Source Question ID: " + report_line(source_question_id,180) + "\n" if source_question_id else "")
                + "Section: " + report_line(source,80) + "\n"
                + "Topic/Test: " + report_line(topic,180) + "\n"
                + ("Test ID: " + report_line(target_id,180) + "\n" if target_id else "")
                + "Question: " + report_line(question_text,1100) + "\n"
                + "Problem: " + report_line(reason,900) + "\n"
                + "Reported by: " + report_line(reporter_name,100) + " (Telegram ID: " + uid + ")\n"
                + "Report ID: " + report_id
            )
            reply_markup = None
            if source != "guest-preview":
                reply_markup = {"inline_keyboard": [
                    [
                        {"text":"✏️ Edit question","callback_data":"qrep|edit|"+report_id},
                        {"text":"♻️ Replace","callback_data":"qrep|replace|"+report_id}
                    ],
                    [{"text":"🗑 Remove question","callback_data":"qrep|remove|"+report_id}]
                ]}
            self._notify_community_admin(notification[:3800], reply_markup=reply_markup)
            self._json(200, {"submitted":True}); return

        if path == "/api/practice/attempt":
            source_kind = str(body.get("source_kind") or "").strip().lower()
            mode = str(body.get("mode") or "practice").strip().lower()
            if source_kind not in ("mini", "pyq") or mode not in ("practice", "exam"):
                self._json(400, {"error": "invalid_practice_attempt"}); return
            try:
                total = int(body.get("total") or 0)
                correct = int(body.get("correct") or 0)
                incorrect = int(body.get("incorrect") or 0)
                unanswered = int(body.get("unanswered") or 0)
                score = float(body.get("score") or 0)
                maximum = float(body.get("maximum") or 0)
                percentage = float(body.get("percentage") if body.get("percentage") is not None else (100 * score / maximum if maximum else 0))
            except (TypeError, ValueError):
                self._json(400, {"error": "invalid_practice_result"}); return
            if total < 1 or total > 500 or min(correct, incorrect, unanswered) < 0 or correct + incorrect > total:
                self._json(400, {"error": "invalid_practice_result"}); return
            unanswered = max(unanswered, total - correct - incorrect)
            percentage = max(0.0, min(100.0, percentage))
            topic = str(body.get("topic") or "Practice").strip()[:180] or "Practice"
            stamp = int(time.time())
            when = datetime.datetime.fromtimestamp(stamp, IST_TZ).strftime("%d %b %Y · %I:%M %p")
            activity_id = "practice-" + uid + "-" + str(stamp) + "-" + str(int(time.time_ns() % 1000000))
            record = {
                "attempt_id": activity_id,
                "source_kind": source_kind,
                "mode": mode,
                "topic": topic,
                "total": total,
                "correct": correct,
                "incorrect": incorrect,
                "unanswered": unanswered,
                "score": score,
                "maximum": maximum,
                "percentage": percentage,
                "timestamp": stamp,
                "date": when,
            }
            with self._db() as db:
                row = db.execute("SELECT data FROM users WHERE uid=?", (uid,)).fetchone()
                try:
                    profile = json.loads(row["data"] or "{}") if row else {}
                except Exception:
                    profile = {}
                records = profile.get("practice_attempts", [])
                if not isinstance(records, list):
                    records = []
                records.append(record)
                profile["practice_attempts"] = records[-200:]
                legacy_profile = users_data.get(str(uid)) or {}
                legacy_played = int(legacy_profile.get("played", 0) or 0) if isinstance(legacy_profile, dict) else 0
                profile["played"] = max(int(profile.get("played", 0) or 0), legacy_played) + 1
                profile.setdefault("name", str(user.get("first_name") or "Horticulture Learner")[:80])
                payload = json.dumps(profile, ensure_ascii=False)
                if row:
                    db.execute("UPDATE users SET data=? WHERE uid=?", (payload, uid))
                else:
                    db.execute("INSERT INTO users(uid,data) VALUES(?,?)", (uid, payload))
            legacy_target = users_data.setdefault(str(uid), {})
            legacy_target["practice_attempts"] = profile["practice_attempts"]
            legacy_target["played"] = profile["played"]
            needs_save = True
            self._json(200, {"saved": True, "attempt_id": activity_id}); return
        if path == "/api/admin/ai-settings":
            if not self._is_admin(user): self._json(403,{"error":"admin_only"}); return
            if isinstance(body.get("category_routes"),dict):
                allowed_categories={"quiz","mini_quiz","mock_test","test_series","pyq","question_bank","telegram_assistant"}
                routes={}
                settings=ai_assistant_settings()
                for category,selected in body["category_routes"].items():
                    category=str(category).strip().lower()
                    selected=str(selected or "").strip().lower()
                    if category not in allowed_categories or (selected and selected not in AI_PROVIDER_PRESETS):
                        self._json(400,{"error":"invalid_category_route","category":category}); return
                    if selected and not settings["providers"][selected].get("encrypted_key"):
                        self._json(400,{"error":"provider_key_missing","provider":selected,"message":"Save this provider API key once in Provider Studio before assigning categories."}); return
                    routes[category]=selected
                settings["category_providers"]=routes
                needs_save=True
                self._json(200,{"saved":True,"category_providers":routes}); return
            provider=str(body.get("provider") or "").strip().lower()
            if provider not in AI_PROVIDER_PRESETS: self._json(400,{"error":"invalid_provider"}); return
            settings=ai_assistant_settings(); cfg=settings["providers"][provider]
            model=str(body.get("model") or "").strip()[:160]
            base_url=str(body.get("base_url") if body.get("base_url") is not None else cfg.get("base_url") or "").strip().rstrip("/")
            api_key=str(body.get("api_key") or "").strip()
            if not model: self._json(400,{"error":"model_required","message":"Enter a model ID or provider-supported alias."}); return
            if base_url and (not base_url.startswith("https://") or len(base_url)>300): self._json(400,{"error":"invalid_base_url","message":"Only HTTPS API endpoints up to 300 characters are accepted."}); return
            if provider=="custom" and not base_url: self._json(400,{"error":"base_url_required"}); return
            if api_key and (not 12<=len(api_key)<=1000 or any(ch.isspace() for ch in api_key)): self._json(400,{"error":"invalid_api_key"}); return
            if api_key:
                try: cfg["encrypted_key"]=encrypt_ai_key(api_key)
                except Exception as exc:
                    logger.warning("AI settings key encryption failed (%s)",exc.__class__.__name__)
                    self._json(500,{"error":"key_storage_unavailable","message":"Secure key storage is unavailable. Check server encryption configuration."}); return
            cfg["model"]=model; cfg["base_url"]=base_url
            settings["active_provider"]=provider
            settings["public_enabled"]=bool(body.get("public_enabled",settings.get("public_enabled",False)))
            if not cfg.get("encrypted_key"): self._json(400,{"error":"api_key_required","message":"Enter an API key before selecting this provider."}); return

            needs_save=True
            self._json(200,{"saved":True,"provider":provider,"model":model,"configured":True,"active_provider":provider,"public_enabled":settings["public_enabled"]}); return
        if path == "/api/community/flashcards":
            front=str(body.get("front","")).strip()[:240]; back=str(body.get("back","")).strip()[:500]
            if not front or not back: self._json(400,{"error":"Both the question and answer are required."}); return
            name=" ".join(str(user.get(k) or "") for k in ("first_name","last_name")).strip() or "Horticulture Learner"; username=str(user.get("username") or "")[:40]
            now=str(int(time.time())); card_id=uuid.uuid4().hex
            with self._db() as db:
                db.execute("INSERT INTO miniapp_presence(uid,display_name,username,last_seen) VALUES(?,?,?,?) ON CONFLICT(uid) DO UPDATE SET display_name=excluded.display_name,username=excluded.username,last_seen=excluded.last_seen",(uid,name[:80],username,now))
                db.execute("INSERT INTO community_flashcards(card_id,uid,display_name,username,front,back,created_at) VALUES(?,?,?,?,?,?,?)",(card_id,uid,name[:80],username,front,back,now))
            self._json(201,{"saved":True,"id":card_id}); return
        if path == "/api/admin/community-flashcards/delete":
            if not self._is_admin(user): self._json(403,{"error":"admin_only"}); return
            with self._db() as db: db.execute("DELETE FROM community_flashcards WHERE card_id=?",(str(body.get("id","")),))
            self._json(200,{"deleted":True}); return
        if path == "/api/admin/announcements/save":
            if not self._is_admin(user): self._json(403,{"error":"admin_only"}); return
            aid=str(body.get("id") or uuid.uuid4().hex); message=str(body.get("message","")).strip()[:240]; active=1 if body.get("active",True) else 0
            if not message: self._json(400,{"error":"announcement_required"}); return
            now=str(int(time.time()))
            with self._db() as db: db.execute("INSERT INTO miniapp_announcements(announcement_id,message,active,sort_order,created_at,updated_at) VALUES(?,?,?,0,?,?) ON CONFLICT(announcement_id) DO UPDATE SET message=excluded.message,active=excluded.active,updated_at=excluded.updated_at",(aid,message,active,now,now))
            self._json(200,{"saved":True,"id":aid}); return
        if path == "/api/admin/announcements/delete":
            if not self._is_admin(user): self._json(403,{"error":"admin_only"}); return
            with self._db() as db: db.execute("DELETE FROM miniapp_announcements WHERE announcement_id=?",(str(body.get("id","")),))
            self._json(200,{"deleted":True}); return
        if path == "/api/admin/effects":
            if not self._is_admin(user): self._json(403,{"error":"admin_only"}); return
            with self._db() as db:
                db.execute("INSERT INTO system(key,data) VALUES('miniapp_snow',?) ON CONFLICT(key) DO UPDATE SET data=excluded.data",("1" if body.get("snow") else "0",))
                db.execute("INSERT INTO system(key,data) VALUES('miniapp_stars',?) ON CONFLICT(key) DO UPDATE SET data=excluded.data",("1" if body.get("stars") else "0",))
            self._json(200,{"saved":True,"snow":bool(body.get("snow")),"stars":bool(body.get("stars"))}); return
        if path == "/api/prime/interest":
            # Legacy clients are directed to the Admin account chat; no QR is sent from the bot account.
            plan=str(body.get("plan") or "")
            if plan != "8_month":
                self._json(400,{"error":"invalid_prime_plan"}); return
            self._json(200,{
                "received":True,
                "qr_sent":False,
                "message":"Prime payment is now handled in the Admin Telegram chat. Please reopen the latest Mini App and select the ₹299 plan to continue there."
            })
            return
        if path == "/api/admin/gallery":
            if not self._is_admin(user): self._json(403,{"error":"admin_only"}); return
            title=str(body.get("title", "")).strip()[:120]
            visibility=str(body.get("visibility", "UNPUBLISHED"))
            if not title or visibility not in ("PUBLIC","PRIVATE","BOT_USERS_ONLY","PRIME_MEMBERS_ONLY","UNPUBLISHED"):
                self._json(400,{"error":"invalid_entry"}); return
            eid=uuid.uuid4().hex; now=time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime())
            fields={k:str(body.get(k,""))[:300] for k in ("title","caption","category","student_name","college","rank","marks","achievement","date")}
            image_path=None
            encoded=body.get("image_base64","")
            if encoded:
                if not body.get("consent_recorded") or not body.get("owner_uid"):
                    self._json(400,{"error":"subject_consent_required"}); return
                try:
                    image_bytes=base64.b64decode(encoded,validate=True)
                    if not 1<=len(image_bytes)<=5*1024*1024: raise ValueError()
                    from PIL import Image
                    import io
                    with Image.open(io.BytesIO(image_bytes)) as im:
                        if im.format not in ("PNG","JPEG","WEBP") or im.width>5000 or im.height>5000 or im.width<64 or im.height<64: raise ValueError()
                        im.verify()
                    image=Image.open(io.BytesIO(image_bytes)).convert("RGB")
                    os.makedirs(self.asset_dir,exist_ok=True); image_path=os.path.join(self.asset_dir,eid+".jpg"); image.save(image_path,"JPEG",quality=92)
                except Exception:
                    self._json(400,{"error":"invalid_image"}); return
            with self._db() as db:
                db.execute("INSERT INTO gallery_entries(entry_id,owner_uid,visibility,status,original_path,data,created_at,updated_at) VALUES(?,?,?,'draft',?,?,?,?)",(eid,str(body.get("owner_uid", "")) or None,visibility,image_path,json.dumps(fields),now,now))
                db.execute("INSERT INTO gallery_audit(entry_id,actor_uid,action,details,created_at) VALUES(?,?,?,?,?)",(eid,uid,"create", "Mini App admin API",now))
                if image_path:
                    db.execute("INSERT INTO gallery_consents(consent_id,entry_id,subject_uid,consent_status,recorded_at) VALUES(?,?,?,?,?)",(uuid.uuid4().hex,eid,str(body.get("owner_uid", "")),"requested",now))
            self._json(201,{"entry_id":eid,"status":"draft","visibility":visibility}); return
        if path == "/api/gallery/consent":
            eid=str(body.get("entry_id","")); grant=bool(body.get("grant",False)); now=time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime())
            with self._db() as db:
                row=db.execute("SELECT owner_uid FROM gallery_entries WHERE entry_id=?",(eid,)).fetchone()
                if not row or str(row["owner_uid"])!=uid: self._json(404,{"error":"entry_not_found"}); return
                status="granted" if grant else "revoked"
                db.execute("INSERT INTO gallery_consents(consent_id,entry_id,subject_uid,consent_status,recorded_at,revoked_at) VALUES(?,?,?,?,?,?)",(uuid.uuid4().hex,eid,uid,status,now,None if grant else now))
                if not grant: db.execute("UPDATE gallery_entries SET visibility='UNPUBLISHED',status='draft',updated_at=? WHERE entry_id=?",(now,eid))
            self._json(200,{"entry_id":eid,"consent":status}); return
        if path == "/api/admin/gallery/publish":
            if not self._is_admin(user): self._json(403,{"error":"admin_only"}); return
            eid=str(body.get("entry_id","")); visibility=str(body.get("visibility","PUBLIC")); confirm=body.get("confirm") is True
            if visibility not in ("PUBLIC","BOT_USERS_ONLY","PRIME_MEMBERS_ONLY","PRIVATE","UNPUBLISHED") or not confirm: self._json(400,{"error":"explicit_confirmation_required"}); return
            with self._db() as db:
                row=db.execute("SELECT owner_uid,original_path FROM gallery_entries WHERE entry_id=?",(eid,)).fetchone()
                if not row: self._json(404,{"error":"entry_not_found"}); return
                if visibility in ("PUBLIC","BOT_USERS_ONLY","PRIME_MEMBERS_ONLY") and row["original_path"]:
                    consent=db.execute("SELECT 1 FROM gallery_consents WHERE entry_id=? AND consent_status='granted' AND revoked_at IS NULL ORDER BY recorded_at DESC LIMIT 1",(eid,)).fetchone()
                    if not consent: self._json(403,{"error":"active_subject_consent_required"}); return
                status="published" if visibility!="UNPUBLISHED" else "draft"
                db.execute("UPDATE gallery_entries SET visibility=?,status=?,updated_at=? WHERE entry_id=?",(visibility,status,time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime()),eid))
                db.execute("INSERT INTO gallery_audit(entry_id,actor_uid,action,details,created_at) VALUES(?,?,?,?,?)",(eid,uid,"visibility_change",visibility,time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime())))
            self._json(200,{"entry_id":eid,"visibility":visibility,"status":status}); return
        if path in ("/api/admin/mock-tests","/api/admin/mock-tests/update"):
            if not self._is_admin(user): self._json(403,{"error":"admin_only"}); return
            title=str(body.get("title", "")).strip()[:120]; questions=body.get("questions"); duration=body.get("duration_minutes"); marking=body.get("marking",{}); kind=str(body.get("test_type","full_mock")); category=str(body.get("series_category","")); access_tier=str(body.get("access_tier","public"))
            if kind not in ("full_mock","test_series") or access_tier not in ("public","premium") or (kind=="test_series" and category not in ("Fruit Science","Vegetable Science","General Horticulture")):
                self._json(400,{"error":"invalid_test_type_or_category"}); return
            if not title or (duration is not None and (not isinstance(duration,int) or not 1<=duration<=600)): self._json(400,{"error":"invalid_test"}); return
            source_text=""
            if body.get("file_base64"):
                try:
                    raw=base64.b64decode(body["file_base64"],validate=True); name=str(body.get("file_name","upload.txt")).lower()
                    if len(raw)>5*1024*1024: raise ValueError("file_too_large")
                    if name.endswith(".pdf"):
                        txt=extract_pdf_text(raw)
                        if not txt.strip() and HAS_FITZ and HAS_OCR:
                            pdf=fitz.open(stream=raw,filetype="pdf"); pages=[]
                            for page in pdf:
                                pix=page.get_pixmap(matrix=fitz.Matrix(2,2)); img=Image.frombytes("RGB",[pix.width,pix.height],pix.samples)
                                pages.append(pytesseract.image_to_string(img))
                            txt="\n".join(pages)
                    elif name.endswith(".docx"): txt=extract_docx_text(raw)
                    else: txt=raw.decode("utf-8-sig")
                    source_text=txt
                    if name.endswith(".json"):
                        parsed=json.loads(txt); questions=parsed if isinstance(parsed,list) else parsed.get("questions",[])
                    else: questions=parse_question_text(txt, deduplicate=False).get("questions",[])
                except Exception as exc: self._json(400,{"error":"file_parse_failed","detail":str(exc)[:160]}); return
            ai_mode=str(body.get("ai_mode","")).strip().lower()
            if ai_mode in ("extract","generate","book_generate"):
                if ai_mode in ("extract","book_generate") and not source_text.strip():
                    self._json(400,{"error":"source_file_required","message":"Upload a PDF or Word source first."}); return
                active_ai_provider=ai_provider_for_category("pyq" if exam or str(body.get("category","")).lower()=="pyq" else "question_bank")
                if not active_ai_provider or not ai_provider_key(active_ai_provider):
                    self._json(400,{"error":"generation_unavailable","message":"Choose an AI provider and save its API key in the Admin AI Provider Studio."}); return
                existing_for_prompt=[]
                with self._db() as db:
                    for erow in db.execute("SELECT question_json FROM practice_questions WHERE question_type='mcq' ORDER BY created_at DESC LIMIT 5000").fetchall():
                        try: existing_for_prompt.append(json.loads(erow["question_json"] or "{}"))
                        except Exception: pass
                    for erow in db.execute("SELECT data FROM mock_tests ORDER BY updated_at DESC LIMIT 2000").fetchall():
                        try: existing_for_prompt.extend(json.loads(erow["data"] or "{}").get("questions",[]))
                        except Exception: pass
                for eq in quizzes.values(): existing_for_prompt.extend(eq.get("questions",[]))
                try:
                    if ai_mode=="extract":
                        prompt=("Extract every MCQ that is actually present in the supplied PDF/Word text. Preserve exact wording, "
                            "all statements, options, Question IDs and explanations. Do not create or infer missing answers. "
                            "Return plain text blocks with Q1, A)/B)/C)/D), Answer only if present, Question ID only if present, "
                            "and Explanation only if present. No preface or model/provider names.\\nSOURCE:\\n"+source_text[:60000])
                    else:
                        count=max(1,min(100,int(body.get("question_count",20) or 20)))
                        prompt=build_generation_prompt(body.get("topic") or title,count,str(body.get("difficulty","Moderate"))[:30],
                            body.get("formats") if isinstance(body.get("formats"),list) else ["direct"],
                            source_text if ai_mode=="book_generate" else "",str(body.get("custom_prompt","")),existing_for_prompt)
                    ai_text=sync_call_ai_provider(active_ai_provider,prompt,max_chars=60000)
                    if ai_mode=="extract": questions=parse_question_text(ai_text, deduplicate=False).get("questions",[])
                    else: questions=validate_generated_questions(ai_text,count)
                except Exception as exc:
                    logger.exception("Test question processing failed")
                    self._json(400,{"error":"question_processing_failed","message":str(exc)[:220]}); return
            if path.endswith("/update") and questions is None and not body.get("ai_mode"):
                tid=str(body.get("test_id",""));
                with self._db() as db:
                    row=db.execute("SELECT data,status FROM mock_tests WHERE test_id=?",(tid,)).fetchone()
                    if not row: self._json(404,{"error":"test_not_found"}); return
                    data=json.loads(row["data"] or "{}"); effective_duration=duration if duration is not None else int(data.get("duration_minutes",120) or 120); data.update({"title":title,"duration_minutes":effective_duration,"test_type":kind,"series_category":category,"access_tier":access_tier})
                    if kind=="test_series": data["access_tier_admin_set"]=True
                    for meta_key in ("series_name","series_code","series_group","series_order","set_number","difficulty_label","series_badge","brand_tag","source_mode","source_title","source_date","source_reference","is_handbook_series"):
                        if meta_key in body: data[meta_key]=body.get(meta_key)
                    db.execute("UPDATE mock_tests SET data=?,updated_at=? WHERE test_id=?",(json.dumps(data,ensure_ascii=False),str(int(time.time())),tid))
                self._json(200,{"test_id":tid,"status":row["status"],"questions":len(data.get("questions",[]))}); return
            if not isinstance(questions,list) or not 1<=len(questions)<=500: self._json(400,{"error":"invalid_test_questions"}); return
            missing_answers=sum(1 for q in questions if isinstance(q,dict) and (q.get("answer_missing") or "correct" not in q))
            if missing_answers:
                self._json(400,{"error":"missing_correct_answers","missing_answers":missing_answers,"message":"Some imported questions have no answer key. Correct them in the source and upload again; no default answer was assigned."}); return
            book_tag=str(body.get("book_tag","")).strip()[:160]; book_author=str(body.get("book_author","")).strip()[:120]; book_edition=str(body.get("book_edition","")).strip()[:80]; chapter_tag=str(body.get("chapter_tag","")).strip()[:120]; source_tag=str(body.get("source_tag","")).strip()[:160]
            for q in questions:
                if not isinstance(q,dict): self._json(400,{"error":"invalid_question"}); return
                if book_tag: q["book_tag"]=book_tag
                if book_author: q["book_author"]=book_author
                if book_edition: q["book_edition"]=book_edition
                if chapter_tag: q["chapter_tag"]=chapter_tag
                if source_tag: q["source_tag"]=source_tag
            handbook_import=bool(body.get("is_handbook_series"))
            handbook_group=str(body.get("series_group") or "")
            handbook_set=body.get("set_number")
            if handbook_import:
                category_map={"Basic Horticulture":"General Horticulture","Pomology":"Fruit Science","Olericulture":"Vegetable Science"}
                try: handbook_set=int(handbook_set)
                except (TypeError,ValueError): self._json(400,{"error":"invalid_handbook_set_number"}); return
                maximum={"Basic Horticulture":6,"Pomology":9,"Olericulture":8}.get(handbook_group,0)
                expected_category=category_map.get(handbook_group)
                if not expected_category or category!=expected_category or kind!="test_series" or handbook_set<1 or handbook_set>maximum:
                    self._json(400,{"error":"invalid_handbook_series_group_or_set"}); return
                should_be_public=(handbook_group=="Basic Horticulture" and handbook_set==1) or (handbook_group=="Pomology" and handbook_set==1)
                expected_tier="public" if should_be_public else "premium"
                if access_tier!=expected_tier:
                    self._json(400,{"error":"invalid_handbook_access_tier","expected":expected_tier,"received":access_tier}); return
                if body.get("strict_question_count") is not None:
                    try: strict_count=int(body.get("strict_question_count"))
                    except (TypeError,ValueError): self._json(400,{"error":"invalid_strict_question_count"}); return
                    if strict_count!=len(questions) or strict_count!=60:
                        self._json(400,{"error":"handbook_question_count_mismatch","expected":60,"received":len(questions)}); return
                expected_families={"statement_combination":30,"case_based":9,"integrated_analysis":9,"assertion_reason":5,"matching":3,"sequence":1,"direct":3}
                family_counts={}; seen_question_ids=set()
                for qi,q in enumerate(questions):
                    if not isinstance(q,dict) or not str(q.get("question") or q.get("text") or "").strip() or not isinstance(q.get("options"),list) or len(q.get("options",[]))!=4 or not isinstance(q.get("correct"),int) or isinstance(q.get("correct"),bool) or not 0<=q.get("correct",-1)<4 or not str(q.get("explanation") or "").strip():
                        self._json(400,{"error":"invalid_handbook_question","question":qi+1}); return
                    qid=str(q.get("question_id") or q.get("source_question_id") or q.get("id") or (handbook_group+"_S"+str(handbook_set)+"_Q"+str(qi+1)))
                    if qid in seen_question_ids: self._json(400,{"error":"duplicate_handbook_question_id","question_id":qid}); return
                    seen_question_ids.add(qid); q["id"]=qid; q["question_id"]=qid
                    family=str(q.get("format_family") or "").strip()
                    family_counts[family]=family_counts.get(family,0)+1
                    official=q.get("source_type")=="official_statistics" or q.get("source_mode")=="official_statistics"
                    if official:
                        if not (q.get("source_reference") or q.get("source_url")) or not q.get("source_date"):
                            self._json(400,{"error":"missing_official_source_reference","question":qi+1}); return
                    elif not (q.get("book_reference") or q.get("book_tag")) or not (q.get("page_reference") or (isinstance(q.get("reference_pages"),list) and q.get("reference_pages"))):
                        self._json(400,{"error":"missing_handbook_page_reference","question":qi+1}); return
                if len(questions)==60 and family_counts!=expected_families:
                    self._json(400,{"error":"invalid_handbook_question_mix","expected":expected_families,"received":family_counts}); return
            existing_questions=[]
            with self._db() as db:
                for row in db.execute("SELECT question_json FROM practice_questions WHERE question_type='mcq' ORDER BY created_at DESC").fetchall():
                    try: existing_questions.append(json.loads(row["question_json"] or "{}"))
                    except Exception: pass
                for row in db.execute("SELECT test_id,data FROM mock_tests WHERE test_id<>? ORDER BY updated_at DESC",(str(body.get("test_id","")),)).fetchall():
                    try: existing_questions.extend(json.loads(row["data"] or "{}").get("questions",[]))
                    except Exception: pass
            for qz in quizzes.values(): existing_questions.extend(qz.get("questions",[]))
            duplicate_skipped=0; unique_questions=[]
            if handbook_import:
                unique_questions=list(questions)
            else:
                for q in questions:
                    duplicate,_,_=is_duplicate(q,existing_questions,threshold=0.90)
                    if duplicate: duplicate_skipped+=1
                    else:
                        unique_questions.append(q); existing_questions.append(q)
            questions=unique_questions
            if not questions: self._json(400,{"error":"all_questions_duplicate","duplicate_skipped":duplicate_skipped}); return
            used_question_ids=set()
            for question_number,q in enumerate(questions,1):
                if not isinstance(q,dict) or not isinstance(q.get("options"),list) or len(q.get("options",[]))<2 or not isinstance(q.get("correct"),(int,list)): self._json(400,{"error":"invalid_question"}); return
                if isinstance(q.get("correct"),int) and not 0<=q["correct"]<len(q["options"]): self._json(400,{"error":"invalid_answer_index"}); return
                if isinstance(q.get("correct"),list) and any(not isinstance(x,int) or x<0 or x>=len(q["options"]) for x in q["correct"]): self._json(400,{"error":"invalid_answer_index"}); return
                internal_id=str(q.get("question_id") or q.get("id") or "").strip()
                if not internal_id or internal_id.isdigit() or internal_id in used_question_ids:
                    internal_id="HMQ-"+uuid.uuid4().hex[:12].upper()
                q["id"]=internal_id
                q["question_id"]=internal_id
                used_question_ids.add(internal_id)
            now=str(int(time.time())); tid=str(body.get("test_id") or ""); existing_data={}
            if path.endswith("/update"):
                with self._db() as db:
                    existing_row=db.execute("SELECT data FROM mock_tests WHERE test_id=?",(tid,)).fetchone()
                if not existing_row: self._json(404,{"error":"test_not_found"}); return
                existing_data=json.loads(existing_row["data"] or "{}")
                if duration is None: duration=int(existing_data.get("duration_minutes",120) or 120)
            if duration is None: duration=120
            data=existing_data
            data.update({"title":title,"questions":questions,"duration_minutes":duration,"test_type":kind,"series_category":category,"access_tier":access_tier})
            if kind=="test_series": data["access_tier_admin_set"]=True
            data["marking"]={"correct":float(marking.get("correct",data.get("marking",{}).get("correct",4))),"incorrect":max(0,float(marking.get("incorrect",data.get("marking",{}).get("incorrect",1))))}
            for meta_key in ("series_name","series_code","series_group","series_order","set_number","difficulty_label","series_badge","brand_tag","source_mode","source_title","source_date","source_reference","is_handbook_series"):
                if meta_key in body: data[meta_key]=body.get(meta_key)
            data["question_count"]=len(questions)
            with self._db() as db:
                if path.endswith("/update"):
                    db.execute("UPDATE mock_tests SET data=?,updated_at=? WHERE test_id=?",(json.dumps(data,ensure_ascii=False),now,tid))
                    status="updated"
                else:
                    tid=str(body.get("test_id") or uuid.uuid4().hex)[:80]
                    prior=db.execute("SELECT status FROM mock_tests WHERE test_id=?",(tid,)).fetchone()
                    if prior:
                        status=str(prior["status"] or "draft")
                        db.execute("UPDATE mock_tests SET data=?,updated_at=? WHERE test_id=?",(json.dumps(data,ensure_ascii=False),now,tid))
                    else:
                        status="draft"
                        db.execute("INSERT INTO mock_tests(test_id,status,data,created_at,updated_at) VALUES(?,'draft',?,?,?)",(tid,json.dumps(data,ensure_ascii=False),now,now))
            question_ids=[{"id":str(q.get("question_id") or q.get("id") or ""), "question":str(q.get("question") or q.get("text") or q.get("front") or "")[:160]} for q in questions]
            self._json(200 if path.endswith("/update") else 201,{"test_id":tid,"status":status,"questions":len(questions),"question_ids":question_ids,"duplicate_skipped":duplicate_skipped,"book_tag":book_tag}); return
        if path == "/api/admin/miniapp-prime/activate":
            if not self._is_admin(user): self._json(403,{"error":"admin_only"}); return
            target=str(body.get("uid","")).strip()
            active=bool(body.get("active",True))
            if not target.isdigit() or len(target)>20: self._json(400,{"error":"invalid_telegram_user_id"}); return
            now=int(time.time()); duration_days=max(1,min(365,int(body.get("duration_days",90) or 90))); expires=now+duration_days*24*60*60
            with self._db() as db:
                if active:
                    db.execute("INSERT INTO miniapp_prime_members(uid,starts_at,expires_at,status) VALUES(?,?,?,'active') ON CONFLICT(uid) DO UPDATE SET starts_at=excluded.starts_at,expires_at=excluded.expires_at,status='active'",(target,str(now),str(expires)))
                else:
                    db.execute("UPDATE miniapp_prime_members SET status='inactive' WHERE uid=?",(target,))
            self._json(200,{"uid":target,"active":active,"duration_days":duration_days if active else 0}); return
        if path == "/api/admin/my-quiz/manage":
            if not self._is_admin(user): self._json(403,{"error":"admin_only"}); return
            qid=str(body.get("quiz_id","")); action=str(body.get("action",""))
            quiz=quizzes.get(qid)
            if not quiz or (str(quiz.get("owner"))!=uid and not self._is_admin(user)):
                self._json(404,{"error":"quiz_not_found"}); return
            if action=="update_settings":
                try:
                    timer=max(5,min(3600,int(body.get("timer",quiz.get("timer",40)))))
                    mark_correct=float(body.get("mark_correct",quiz.get("mark_correct",4)))
                    mark_wrong=float(body.get("mark_wrong",quiz.get("mark_wrong",-1)))
                    shuffle=str(body.get("shuffle",quiz.get("shuffle","none")))
                    mode=str(body.get("mode",quiz.get("mode","live")))
                    schedule=format_schedule_time(str(body.get("schedule_time",quiz.get("schedule_time","Off"))).strip()[:100])
                    auto_delete=max(0,min(86400,int(body.get("auto_delete",quiz.get("auto_delete",0)))))
                    if shuffle not in ("none","questions","answers","all") or mode not in ("live","direct"): raise ValueError()
                    if not (-100<=mark_correct<=100 and -100<=mark_wrong<=100): raise ValueError()
                except (ValueError,TypeError):
                    self._json(400,{"error":"invalid_quiz_settings","message":"Check timer, marking, shuffle and mode values."}); return
                quiz.update({"timer":timer,"mark_correct":mark_correct,"mark_wrong":mark_wrong,"shuffle":shuffle,"mode":mode,"schedule_time":schedule,"auto_delete":auto_delete})

                needs_save=True
                self._json(200,{"saved":True,"settings":{"timer":timer,"mark_correct":mark_correct,"mark_wrong":mark_wrong,"shuffle":shuffle,"mode":mode,"schedule_time":schedule,"auto_delete":auto_delete}}); return
            if action=="tag_question":
                try: index=int(body.get("index",-1))
                except (ValueError,TypeError): index=-1
                questions=quiz.get("questions",[])
                if not 0<=index<len(questions): self._json(400,{"error":"invalid_question_index"}); return
                tag=str(body.get("tag","")).strip()[:100]
                if tag: questions[index]["tag"]=tag
                else: questions[index].pop("tag",None)
                needs_save=True
                self._json(200,{"saved":True,"index":index,"tag":tag}); return
            if action=="split_ranges":
                raw=str(body.get("ranges","")).strip()
                try:
                    ranges=split_ranges_from_custom_ranges(raw,len(quiz.get("questions",[])))
                    split_id=save_quiz_split(qid,ranges)
                except (ValueError,TypeError) as exc:
                    self._json(400,{"error":"invalid_split_ranges","message":str(exc)}); return
                needs_save=True
                self._json(200,{"saved":True,"split_id":split_id,"ranges":[list(x) for x in ranges]}); return
            if action=="assign_sections":
                allowed={"test_series","mini_quiz","pyq","mock_test"}
                sections=body.get("sections",[])
                if not isinstance(sections,list) or any(x not in allowed for x in sections):
                    self._json(400,{"error":"invalid_sections"}); return
                sections=sorted(set(sections))
                if "pyq" in sections:
                    sections=[section for section in sections if section!="mini_quiz"]
                raw_questions=quiz.get("questions",[])
                if sections and not raw_questions: self._json(400,{"error":"quiz_has_no_questions"}); return
                now=str(int(time.time())); prefix="quizstudio_"+re.sub(r"[^A-Za-z0-9_-]","_",qid)+"_"
                with self._db() as db:
                    for section in allowed:
                        section_prefix=prefix+section+"_"
                        if section not in sections:
                            db.execute("DELETE FROM practice_questions WHERE substr(question_id,1,?)=?",(len(section_prefix),section_prefix))
                            db.execute("UPDATE mock_tests SET status='archived',updated_at=? WHERE substr(test_id,1,?)=?",(now,len(section_prefix),section_prefix))
                            continue
                        if section in ("mini_quiz","pyq"):
                            topic=(str(quiz.get("topic") or quiz.get("subject") or "Horticulture")[:80] if section=="mini_quiz" else ("PYQ · "+str(quiz.get("subject") or "Horticulture"))[:80])
                            exam=str(quiz.get("exam") or "Previous Year Questions")[:40] if section=="pyq" else None
                            year=quiz.get("year")
                            year=int(year) if str(year or "").isdigit() and 1900<=int(year)<=2100 else None
                            for i,q in enumerate(raw_questions):
                                if not isinstance(q,dict): continue
                                opts=q.get("options") if isinstance(q.get("options"),list) else []
                                correct=q.get("correct",q.get("answer",q.get("answer_key")))
                                if isinstance(correct,str) and len(correct)==1 and correct.upper() in "ABCDEFGHIJKLMNOPQRSTUVWXYZ": correct=ord(correct.upper())-65
                                if not isinstance(correct,(int,list)) or not opts: continue
                                item={"question":str(q.get("question") or q.get("text") or ""),"options":opts,"correct":correct,"explanation":str(q.get("explanation") or ""),"source_question_id":q.get("source_question_id") or q.get("question_id")}
                                db.execute("INSERT OR REPLACE INTO practice_questions(question_id,topic,exam,year,question_type,question_json,created_at,access_tier,is_golden) VALUES(?,?,?,?,?,?,?,?,?)",(section_prefix+str(i+1),topic,exam,year,"mcq",json.dumps(item,ensure_ascii=False),now,"premium",1 if q.get("is_golden") else 0))
                        else:
                            chunks=[raw_questions[i:i+50] for i in range(0,len(raw_questions),50)]
                            for n,chunk in enumerate(chunks,1):
                                tid=section_prefix+"s"+str(n); mapped=[]
                                for i,q in enumerate(chunk):
                                    if not isinstance(q,dict): continue
                                    opts=q.get("options") if isinstance(q.get("options"),list) else []
                                    correct=q.get("correct",q.get("answer",q.get("answer_key",0)))
                                    if isinstance(correct,str) and len(correct)==1 and correct.upper() in "ABCDEFGHIJKLMNOPQRSTUVWXYZ": correct=ord(correct.upper())-65
                                    if not isinstance(correct,(int,list)): continue
                                    mapped.append({"id":str(q.get("id",i)),"question":str(q.get("question") or q.get("text") or ""),"options":opts,"correct":correct,"explanation":str(q.get("explanation") or "")})
                                if not mapped: continue
                                category=str(quiz.get("subject") or "General Horticulture")
                                if category not in ("Fruit Science","Vegetable Science","General Horticulture"): category="General Horticulture"
                                test_type="test_series" if section=="test_series" else "full_mock"
                                label="Test Series" if section=="test_series" else "Mock Test"
                                data={"title":str(quiz.get("topic") or quiz.get("subject") or "Horticulture")+" · "+label+" · Set "+str(n),"questions":mapped,"duration_minutes":120,"test_type":test_type,"series_category":category,"marking":{"correct":4,"incorrect":1},"source_quiz_id":qid,"source_section":section,"is_locked":False,"prime_only":True,"access_tier":"premium","batch_number":n}
                                db.execute("INSERT INTO mock_tests(test_id,status,data,created_at,updated_at) VALUES(?,?,?,?,?) ON CONFLICT(test_id) DO UPDATE SET status='published',data=excluded.data,updated_at=excluded.updated_at",(tid,"published",json.dumps(data,ensure_ascii=False),now,now))
                    quiz["miniapp_assignments"]=sections
                    db.execute("UPDATE quizzes SET data=? WHERE quiz_id=?",(json.dumps(quiz,ensure_ascii=False),qid))
                needs_save=True
                self._json(200,{"saved":True,"sections":sections}); return
            if action not in ("add","remove","lock","unlock","prime_on","prime_off"):
                self._json(400,{"error":"invalid_action"}); return
            now=str(int(time.time()))
            with self._db() as db:
                rows=db.execute("SELECT test_id,status,data FROM mock_tests WHERE test_id LIKE ?",("botquiz_"+qid+"_s%",)).fetchall()
                if action=="add" and rows:
                    db.execute("UPDATE mock_tests SET status='published',updated_at=? WHERE test_id LIKE ?",(now,"botquiz_"+qid+"_s%"))
                    for row in rows:
                        d=json.loads(row["data"] or "{}"); d["is_locked"]=False
                        db.execute("UPDATE mock_tests SET data=? WHERE test_id=?",(json.dumps(d,ensure_ascii=False),row["test_id"]))
                elif action=="add" and not rows:
                    raw_questions=quiz.get("questions",[])
                    if not raw_questions: self._json(400,{"error":"quiz_has_no_questions"}); return
                    subject=str(quiz.get("subject") or "General Horticulture")
                    category=subject if subject in ("Fruit Science","Vegetable Science","General Horticulture") else "General Horticulture"
                    chunks=[raw_questions[i:i+10] for i in range(0,len(raw_questions),10)]
                    for n,chunk in enumerate(chunks,1):
                        qs=[]
                        for i,q in enumerate(chunk):
                            if not isinstance(q,dict): continue
                            opts=q.get("options") or []
                            correct=q.get("correct",q.get("answer",q.get("answer_key",0)))
                            if isinstance(correct,str) and len(correct)==1 and correct.upper() in "ABCD": correct=ord(correct.upper())-65
                            if not isinstance(correct,(int,list)): correct=0
                            qs.append({"id":str(q.get("id",i)),"question":str(q.get("question") or q.get("text") or ""),"options":opts,"correct":correct,"explanation":str(q.get("explanation") or "")})
                        if not qs: continue
                        tid="botquiz_"+qid+"_s"+str(n)
                        data={"title":str(quiz.get("topic") or quiz.get("subject") or "My Quiz")+" · Set "+str(n),"questions":qs,"duration_minutes":120,"test_type":"test_series","series_category":category,"marking":{"correct":4,"incorrect":1},"source_quiz_id":qid,"is_locked":False,"prime_only":True,"batch_number":n}
                        db.execute("INSERT INTO mock_tests(test_id,status,data,created_at,updated_at) VALUES(?,?,?,?,?) ON CONFLICT(test_id) DO UPDATE SET status='published',data=excluded.data,updated_at=excluded.updated_at",(tid,"published",json.dumps(data,ensure_ascii=False),now,now))
                elif action=="remove":
                    db.execute("UPDATE mock_tests SET status='archived',updated_at=? WHERE test_id LIKE ?",(now,"botquiz_"+qid+"_s%"))
                else:
                    if not rows: self._json(404,{"error":"miniapp_series_not_added"}); return
                    for row in rows:
                        d=json.loads(row["data"] or "{}")
                        if action=="lock": d["is_locked"]=True
                        elif action=="unlock": d["is_locked"]=False
                        elif action=="prime_on": d["prime_only"]=True
                        elif action=="prime_off": d["prime_only"]=False
                        db.execute("UPDATE mock_tests SET data=?,updated_at=? WHERE test_id=?",(json.dumps(d,ensure_ascii=False),now,row["test_id"]))
                    if action=="unlock":
                        db.execute("UPDATE mock_tests SET status='published',updated_at=? WHERE test_id LIKE ? AND status='archived'",(now,"botquiz_"+qid+"_s%"))
            self._json(200,{"saved":True,"action":action}); return
        if path == "/api/admin/test-series/category-lock":
            if not self._is_admin(user): self._json(403,{"error":"admin_only"}); return
            category=str(body.get("category","")); locked=bool(body.get("locked"))
            if category not in ("Fruit Science","Vegetable Science","General Horticulture"): self._json(400,{"error":"invalid_category"}); return
            now=str(int(time.time()))
            with self._db() as db: db.execute("INSERT INTO test_series_category_locks(category,locked,updated_at) VALUES(?,?,?) ON CONFLICT(category) DO UPDATE SET locked=excluded.locked,updated_at=excluded.updated_at",(category,1 if locked else 0,now))
            self._json(200,{"category":category,"locked":locked}); return

        if path == "/api/admin/mock-tests/access":
            if not self._is_admin(user): self._json(403,{"error":"admin_only"}); return
            test_id=str(body.get("test_id") or "").strip()
            tier=str(body.get("access_tier") or "").strip().lower()
            requested_status=str(body.get("status") or "published").strip().lower()
            if not test_id or tier not in ("public","premium") or requested_status not in ("draft","published","upcoming"):
                self._json(400,{"error":"invalid_test_access_settings"}); return
            try:
                scheduled_at=int(body.get("scheduled_open_at") or 0)
                if scheduled_at<0 or scheduled_at>int(time.time())+10*365*24*60*60: raise ValueError()
            except (TypeError,ValueError):
                self._json(400,{"error":"invalid_scheduled_open_at"}); return
            now=int(time.time())
            with self._db() as db:
                row=db.execute("SELECT data,status FROM mock_tests WHERE test_id=?",(test_id,)).fetchone()
                if not row: self._json(404,{"error":"test_not_found"}); return
                data=json.loads(row["data"] or "{}")
                if data.get("test_type")!="test_series":
                    self._json(400,{"error":"not_a_test_series","message":"Access & schedule controls here are for Test Series sets."}); return
                data["access_tier"]=tier
                data["access_tier_admin_set"]=True
                if scheduled_at: data["scheduled_open_at"]=scheduled_at
                else: data.pop("scheduled_open_at",None)
                # A scheduled set is published in the background but remains visible as Coming Soon until its opening time.
                saved_status="published" if scheduled_at>now and requested_status!="draft" else requested_status
                db.execute("UPDATE mock_tests SET data=?,status=?,updated_at=? WHERE test_id=?",(json.dumps(data,ensure_ascii=False),saved_status,str(now),test_id))
            self._json(200,{"test_id":test_id,"access_tier":tier,"scheduled_open_at":scheduled_at,"status":saved_status,"scheduled":bool(scheduled_at>now and saved_status=="published")}); return
        if path == "/api/admin/mock-tests/publish":
            if not self._is_admin(user): self._json(403,{"error":"admin_only"}); return
            test_id=str(body.get("test_id","")); status=str(body.get("status","published")); now=str(int(time.time()))
            if status not in ("published","upcoming"): self._json(400,{"error":"invalid_test_status"}); return
            with self._db() as db:
                cur=db.execute("UPDATE mock_tests SET status=?,updated_at=? WHERE test_id=? AND status IN ('draft','published','upcoming','active')",(status,now,test_id))
                if cur.rowcount!=1: self._json(404,{"error":"test_not_found"}); return
            self._json(200,{"test_id":test_id,"status":status}); return
        if path == "/api/admin/question-export":
            if not self._is_admin(user): self._json(403,{"error":"admin_only"}); return
            fmt=str(body.get("format","pdf")).lower(); target=str(body.get("target","private")); targets=body.get("targets"); topic=str(body.get("topic","")).strip()[:80]; test_id=str(body.get("test_id","")).strip(); quiz_id=str(body.get("quiz_id","")).strip()
            if fmt not in ("pdf","word") or not BOT_TOKEN: self._json(400,{"error":"export_unavailable"}); return
            title="Question Bank"; questions=[]; data={}
            if test_id:
                with self._db() as db:
                    row=db.execute("SELECT data FROM mock_tests WHERE test_id=?",(test_id,)).fetchone()
                if not row: self._json(404,{"error":"test_not_found"}); return
                data=json.loads(row["data"] or "{}"); title=str(data.get("title") or "Test Series"); questions=data.get("questions",[])
            elif topic:
                with self._db() as db:
                    rows=db.execute("SELECT question_json FROM practice_questions WHERE topic=? AND question_type='mcq' ORDER BY created_at ASC",(topic,)).fetchall()
                title=topic
                for row in rows:
                    try: questions.append(json.loads(row["question_json"] or "{}"))
                    except Exception: pass
            elif quiz_id:
                quiz=quizzes.get(quiz_id)
                if not quiz: self._json(404,{"error":"quiz_not_found"}); return
                title=str(quiz.get("topic") or "Quiz"); questions=quiz.get("questions",[])
            else:
                self._json(400,{"error":"select_question_set"}); return
            if not questions: self._json(400,{"error":"no_questions"}); return
            questions.sort(key=lambda q:q.get("order_index",1000000000))
            requested_targets=targets if isinstance(targets,list) and targets else [target]
            destinations=[]
            for selected_target in requested_targets:
                selected_target=str(selected_target)
                if selected_target=="private": destination=str(uid)
                elif selected_target=="channel":
                    if not CHANNEL_USERNAME: self._json(400,{"error":"channel_not_configured"}); return
                    destination=CHANNEL_USERNAME
                else:
                    if selected_target not in saved_groups: self._json(404,{"error":"group_not_found","target":selected_target}); return
                    destination=str(selected_target)
                if destination not in destinations: destinations.append(destination)
            try:
                output=BytesIO()
                safe_title=re.sub(r"[^A-Za-z0-9_-]+","_",title)[:50] or "Questions"
                if fmt=="word":
                    if not HAS_DOCX: raise ValueError("MS Word export is unavailable")
                    document=docx.Document()
                    document.add_heading("Horticulture Master",0)
                    document.add_heading(title,1)
                    if data.get("is_handbook_series"):
                        brand=document.add_paragraph()
                        run=brand.add_run("✦ HANDBOOK OF HORTICULTURE ✦")
                        run.bold=True
                        run.font.color.rgb=docx.shared.RGBColor(202,161,55)
                        document.add_paragraph(str(data.get("series_group") or "")+" · Set "+str(data.get("set_number") or ""))
                    document.add_paragraph("Question Bank · Total Questions: "+str(len(questions)))
                    for index,q in enumerate(questions,1):
                        question_text=str(q.get("question") or q.get("text") or "")
                        matching_data=q.get("matching_rows") if isinstance(q.get("matching_rows"),list) else []
                        matching_info=None
                        if not matching_data and question_text:
                            try: matching_info=extract_matching_structure(question_text)
                            except Exception: matching_info=None
                            if matching_info and matching_info.get("matching_rows"):
                                question_text=str(matching_info.get("question") or question_text)
                                matching_data=matching_info.get("matching_rows") or []
                        question_lines=question_text.replace("\r\n","\n").replace("\r","\n").split("\n")
                        document.add_heading("Q"+str(index)+". "+(question_lines[0] if question_lines else ""),2)
                        for extra_line in question_lines[1:]:
                            if extra_line.strip(): document.add_paragraph(extra_line)
                        question_id=str(q.get("question_id") or q.get("id") or q.get("source_question_id") or "").strip()
                        if question_id: document.add_paragraph("Question ID: "+question_id)
                        if matching_data:
                            table=document.add_table(rows=1,cols=2)
                            table.style="Table Grid"
                            table.rows[0].cells[0].text=str((matching_info or {}).get("list1_title") or q.get("list1_title") or "List I")
                            table.rows[0].cells[1].text=str((matching_info or {}).get("list2_title") or q.get("list2_title") or "List II")
                            for row_index,row in enumerate(matching_data):
                                row=row if isinstance(row,dict) else {}
                                left_marker=str(row.get("left_marker") or chr(65+row_index))
                                right_marker=str(row.get("right_marker") or (row_index+1))
                                cells=table.add_row().cells
                                cells[0].text=left_marker+". "+str(row.get("left") or row.get("list1") or "")
                                cells[1].text=right_marker+". "+str(row.get("right") or row.get("list2") or "")
                        for meta_key,meta_label in (("book_tag","Book"),("book_author","Author"),("book_edition","Edition"),("chapter_tag","Chapter"),("topic","Topic"),("tag","Question tag"),("format_family","Question format"),("exam_level","Exam level"),("source_tag","Source tag")):
                            if q.get(meta_key): document.add_paragraph(meta_label+": "+str(q[meta_key]))
                        for oi,opt in enumerate(q.get("options",[])): document.add_paragraph(chr(65+oi)+". "+str(opt))
                        correct=q.get("correct",q.get("answer"))
                        if isinstance(correct,int): answer=chr(65+correct) if 0<=correct<len(q.get("options",[])) else "Not set"
                        elif isinstance(correct,list): answer=", ".join(chr(65+x) for x in correct if isinstance(x,int) and 0<=x<len(q.get("options",[]))) or "Not set"
                        else: answer=str(correct or "Not set")
                        p=document.add_paragraph(); p.add_run("Correct Answer: ").bold=True; p.add_run(answer)
                        if q.get("explanation"):
                            p=document.add_paragraph(); p.add_run("Explanation: ").bold=True; p.add_run(str(q["explanation"]))
                        reference_text=str(q.get("reference") or q.get("book_reference") or "").strip()
                        if reference_text: document.add_paragraph("Reference: "+reference_text)
                        if data.get("is_handbook_series"):
                            source_type=str(q.get("source_type") or q.get("source_mode") or "").lower()
                            is_official=source_type=="official_statistics" or bool(q.get("source_title") and q.get("source_date"))
                            if is_official:
                                if q.get("source_title"): document.add_paragraph("Official source: "+str(q["source_title"]))
                                if q.get("source_date"): document.add_paragraph("Publication date: "+str(q["source_date"]))
                                if q.get("page_reference"): document.add_paragraph("Source locator: "+str(q["page_reference"]))
                                if q.get("source_reference") or q.get("source_url"): document.add_paragraph("Official source URL: "+str(q.get("source_reference") or q.get("source_url")))
                            else:
                                pages=q.get("reference_pages") if isinstance(q.get("reference_pages"),list) else []
                                if pages:
                                    label="printed page" if len(pages)==1 else "printed pages"
                                    document.add_paragraph("Reference: Handbook of Horticulture, Volume I — "+label+" "+", ".join(str(x) for x in pages)+".")
                                elif q.get("page_reference"):
                                    document.add_paragraph("Reference: Handbook of Horticulture, Volume I — "+str(q["page_reference"]))
                                elif q.get("book_reference"):
                                    document.add_paragraph("Reference: "+str(q["book_reference"]))
                        else:
                            if q.get("book_reference"): document.add_paragraph("Book reference: "+str(q["book_reference"]))
                            if q.get("page_reference"): document.add_paragraph("Printed page reference: "+str(q["page_reference"]))
                            if q.get("reference_pages"): document.add_paragraph("Printed pages: "+", ".join(str(x) for x in q.get("reference_pages",[])))
                            if q.get("source_title"): document.add_paragraph("Official source: "+str(q["source_title"]))
                            if q.get("source_date"): document.add_paragraph("Source release date: "+str(q["source_date"]))
                            if q.get("source_reference") or q.get("source_url"): document.add_paragraph("Official source URL: "+str(q.get("source_reference") or q.get("source_url")))
                        if q.get("source_note"): document.add_paragraph("Source note: "+str(q["source_note"]))
                        photo=str(q.get("photo") or "").strip()
                        if photo.startswith("data:image/") and "," in photo:
                            try:
                                image_bytes=base64.b64decode(photo.split(",",1)[1],validate=True)
                                if image_bytes:
                                    document.add_paragraph("Question image:")
                                    document.add_picture(BytesIO(image_bytes),width=docx.shared.Inches(4.8))
                            except Exception:
                                document.add_paragraph("Question image: attached in the Mini App (not embeddable in this report).")
                        elif photo.startswith(("https://","http://")):
                            document.add_paragraph("Question image URL: "+photo[:500])
                        elif photo: document.add_paragraph("Question image: attached to the Mini App question.")
                    document.save(output); filename=safe_title+"_Question_Bank.docx"; mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                else:
                    if not HAS_REPORTLAB: raise ValueError("PDF export is unavailable")
                    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, KeepTogether, Table, TableStyle
                    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
                    from reportlab.lib.pagesizes import A4
                    from reportlab.lib import colors
                    from xml.sax.saxutils import escape
                    styles=getSampleStyleSheet(); styles.add(ParagraphStyle(name="HMQuestion",parent=styles["Heading3"],spaceBefore=10,spaceAfter=5))
                    styles.add(ParagraphStyle(name="HMAnswer",parent=styles["BodyText"],textColor=colors.darkgreen,spaceAfter=4))
                    story=[Paragraph("HORTICULTURE MASTER",styles["Title"]),Paragraph(escape(title),styles["Heading1"]),Paragraph("Question Bank · Total Questions: "+str(len(questions)),styles["BodyText"]),Spacer(1,12)]
                    for index,q in enumerate(questions,1):
                        question_text=str(q.get("question") or q.get("text") or "")
                        matching_data=q.get("matching_rows") if isinstance(q.get("matching_rows"),list) else []
                        matching_info=None
                        if not matching_data and question_text:
                            try: matching_info=extract_matching_structure(question_text)
                            except Exception: matching_info=None
                            if matching_info and matching_info.get("matching_rows"):
                                question_text=str(matching_info.get("question") or question_text)
                                matching_data=matching_info.get("matching_rows") or []
                        question_html=escape(question_text).replace("\r\n","<br/>").replace("\r","<br/>").replace("\n","<br/>")
                        block=[Paragraph("Q"+str(index)+". "+question_html,styles["HMQuestion"])]
                        question_id=str(q.get("question_id") or q.get("id") or q.get("source_question_id") or "").strip()
                        if question_id: block.append(Paragraph("Question ID: "+escape(question_id),styles["Italic"]))
                        if matching_data:
                            matching_table_data=[[
                                Paragraph(escape(str((matching_info or {}).get("list1_title") or q.get("list1_title") or "List I")),styles["BodyText"]),
                                Paragraph(escape(str((matching_info or {}).get("list2_title") or q.get("list2_title") or "List II")),styles["BodyText"]),
                            ]]
                            for row_index,row in enumerate(matching_data):
                                row=row if isinstance(row,dict) else {}
                                left_marker=str(row.get("left_marker") or chr(65+row_index))
                                right_marker=str(row.get("right_marker") or (row_index+1))
                                matching_table_data.append([
                                    Paragraph(escape(left_marker+". "+str(row.get("left") or row.get("list1") or "")),styles["BodyText"]),
                                    Paragraph(escape(right_marker+". "+str(row.get("right") or row.get("list2") or "")),styles["BodyText"]),
                                ])
                            block.append(Table(matching_table_data,colWidths=[225,225],repeatRows=1,style=TableStyle([("GRID",(0,0),(-1,-1),0.5,colors.HexColor("#A8B9A8")),("BACKGROUND",(0,0),(-1,0),colors.HexColor("#EAF2E8")),("VALIGN",(0,0),(-1,-1),"TOP"),("LEFTPADDING",(0,0),(-1,-1),6),("RIGHTPADDING",(0,0),(-1,-1),6),("TOPPADDING",(0,0),(-1,-1),5),("BOTTOMPADDING",(0,0),(-1,-1),5)])))
                        for oi,opt in enumerate(q.get("options",[])): block.append(Paragraph(chr(65+oi)+". "+escape(str(opt)),styles["BodyText"]))
                        correct=q.get("correct",q.get("answer"))
                        if isinstance(correct,int): answer=chr(65+correct) if 0<=correct<len(q.get("options",[])) else "Not set"
                        elif isinstance(correct,list): answer=", ".join(chr(65+x) for x in correct if isinstance(x,int) and 0<=x<len(q.get("options",[]))) or "Not set"
                        else: answer=str(correct or "Not set")
                        block.append(Paragraph("<b>Correct Answer:</b> "+escape(answer),styles["HMAnswer"]))
                        if q.get("explanation"): block.append(Paragraph("<b>Explanation:</b> "+escape(str(q["explanation"])),styles["BodyText"]))
                        reference_text=str(q.get("reference") or q.get("book_reference") or q.get("page_reference") or "").strip()
                        if reference_text: block.append(Paragraph("<b>Reference:</b> "+escape(reference_text),styles["Italic"]))
                        for meta_key,meta_label in (("book_tag","Book"),("book_author","Author"),("book_edition","Edition"),("chapter_tag","Chapter"),("source_tag","Source")):
                            if q.get(meta_key): block.append(Paragraph("<i>"+meta_label+":</i> "+escape(str(q[meta_key])),styles["Italic"]))
                        story.append(KeepTogether(block))
                    SimpleDocTemplate(output,pagesize=A4,title=title).build(story); filename=safe_title+"_Question_Bank.pdf"; mime="application/pdf"
                if body.get("download_only"):
                    if fmt != "word":
                        self._json(400,{"error":"docx_download_only"}); return
                    payload=output.getvalue()
                    self.send_response(200)
                    self.send_header("Content-Type",mime)
                    self.send_header("Content-Disposition",'attachment; filename="'+filename+'"')
                    self.send_header("Cache-Control","no-store")
                    self._cors_headers()
                    self.send_header("X-Content-Type-Options","nosniff")
                    self.send_header("Content-Length",str(len(payload)))
                    self.end_headers()
                    self.wfile.write(payload)
                    return
                delivered=[]
                for destination in destinations:
                    boundary="----HorticultureMaster"+uuid.uuid4().hex
                    parts=[]
                    def field(name,value):
                        parts.append(b"--"+boundary.encode()+b"\r\nContent-Disposition: form-data; name=\""+name.encode()+b"\"\r\n\r\n"+str(value).encode()+b"\r\n")
                    field("chat_id",destination)
                    field("caption","Horticulture Master · "+title+" · "+str(len(questions))+" Questions")
                    parts.append(b"--"+boundary.encode()+b"\r\nContent-Disposition: form-data; name=\"document\"; filename=\""+filename.encode()+b"\"\r\nContent-Type: "+mime.encode()+b"\r\n\r\n"+output.getvalue()+b"\r\n")
                    parts.append(b"--"+boundary.encode()+b"--\r\n")
                    request=urllib.request.Request("https://api.telegram.org/bot"+BOT_TOKEN+"/sendDocument",data=b"".join(parts),headers={"Content-Type":"multipart/form-data; boundary="+boundary})
                    with urllib.request.urlopen(request,timeout=35) as response: telegram_result=json.loads(response.read().decode("utf-8"))
                    if not telegram_result.get("ok"): raise ValueError(str(telegram_result.get("description") or "Telegram delivery failed"))
                    delivered.append(destination)
                self._json(200,{"sent":True,"format":fmt,"targets":delivered,"questions":len(questions),"filename":filename}); return
            except Exception as exc:
                logger.exception("Question bank export failed")
                self._json(400,{"error":"export_failed","message":str(exc)[:180]}); return
        if path == "/api/admin/practice-questions/manage":
            if not self._is_admin(user): self._json(403,{"error":"admin_only"}); return
            action=str(body.get("action",""))
            tier=str(body.get("access_tier","premium")).lower()
            if tier not in ("public","premium"): self._json(400,{"error":"invalid_access_tier"}); return
            with self._db() as db:
                if action=="bulk_edit":
                    topic=str(body.get("topic","")).strip()[:80]
                    question_ids=body.get("question_ids")
                    if not topic or not isinstance(question_ids,list) or not 1<=len(question_ids)<=200 or any(not isinstance(x,str) or not x.strip() for x in question_ids):
                        self._json(400,{"error":"invalid_bulk_question_selection"}); return
                    question_ids=list(dict.fromkeys(x.strip()[:80] for x in question_ids))
                    placeholders=",".join("?" for _ in question_ids)
                    rows=db.execute("SELECT question_id,question_json FROM practice_questions WHERE topic=? AND question_type='mcq' AND question_id IN ("+placeholders+")",(topic,*question_ids)).fetchall()
                    if len(rows)!=len(question_ids):
                        self._json(404,{"error":"bulk_questions_not_found","selected":len(question_ids),"found":len(rows)}); return
                    try:
                        plan=prepare_bulk_question_updates(rows,body)
                    except BulkQuestionEditError as exc:
                        self._json(exc.status,{"error":exc.code,**exc.details}); return
                    updates=plan["updates"]
                    for encoded,qid in updates:
                        if not plan["golden_updated"]:
                            db.execute("UPDATE practice_questions SET question_json=? WHERE question_id=?",(encoded,qid))
                        else:
                            db.execute("UPDATE practice_questions SET question_json=?,is_golden=? WHERE question_id=?",(encoded,1 if plan["is_golden"] else 0,qid))
                    self._json(200,{"updated":len(updates),"topic":topic,"correct_updated":plan["correct_updated"],"explanation_updated":plan["explanation_updated"],"golden_updated":plan["golden_updated"]}); return
                if action=="reorder":
                    topic=str(body.get("topic","")).strip()[:80]
                    ordered_ids=body.get("question_ids")
                    if not topic or not isinstance(ordered_ids,list) or not ordered_ids or any(not isinstance(x,str) for x in ordered_ids): self._json(400,{"error":"invalid_question_order"}); return
                    rows=db.execute("SELECT question_id,question_json FROM practice_questions WHERE topic=? AND question_type='mcq'",(topic,)).fetchall()
                    current_ids=[str(row["question_id"]) for row in rows]
                    if len(ordered_ids)!=len(current_ids) or set(ordered_ids)!=set(current_ids): self._json(400,{"error":"question_order_mismatch","expected":len(current_ids)}); return
                    by_id={str(row["question_id"]):row["question_json"] for row in rows}
                    for position,qid in enumerate(ordered_ids):
                        try: q=json.loads(by_id[qid] or "{}")
                        except Exception: q={}
                        q["order_index"]=position
                        db.execute("UPDATE practice_questions SET question_json=? WHERE question_id=?",(json.dumps(q,ensure_ascii=False),qid))
                    self._json(200,{"updated":len(ordered_ids),"topic":topic}); return
                if action=="set":
                    topic=str(body.get("topic","")).strip()[:80]
                    if not topic: self._json(400,{"error":"topic_required"}); return
                    cur=db.execute("UPDATE practice_questions SET access_tier=? WHERE topic=?",(tier,topic))
                    self._json(200,{"updated":cur.rowcount,"topic":topic,"access_tier":tier}); return
                if action=="question":
                    qid=str(body.get("question_id","")).strip()[:80]
                    if not qid: self._json(400,{"error":"question_id_required"}); return
                    golden=1 if body.get("is_golden") else 0
                    cur=db.execute("UPDATE practice_questions SET is_golden=? WHERE question_id=?",(golden,qid))
                    self._json(200,{"updated":cur.rowcount,"question_id":qid,"is_golden":bool(golden)}); return
                if action=="tag":
                    qid=str(body.get("question_id","")).strip()[:80]
                    tag=str(body.get("tag","")).strip()[:100]
                    if not qid: self._json(400,{"error":"question_id_required"}); return
                    row=db.execute("SELECT question_json FROM practice_questions WHERE question_id=?",(qid,)).fetchone()
                    if not row: self._json(404,{"error":"question_not_found"}); return
                    try: q=json.loads(row["question_json"] or "{}")
                    except Exception: q={}
                    if tag: q["tag"]=tag
                    else: q.pop("tag",None)
                    cur=db.execute("UPDATE practice_questions SET question_json=? WHERE question_id=?",(json.dumps(q,ensure_ascii=False),qid))
                    self._json(200,{"updated":cur.rowcount,"question_id":qid,"tag":tag}); return
                if action=="edit":
                    qid=str(body.get("question_id","")).strip()[:80]
                    qtype=str(body.get("question_type","mcq")).strip().lower()
                    if not qid: self._json(400,{"error":"question_id_required"}); return
                    row=db.execute("SELECT question_json,question_type FROM practice_questions WHERE question_id=?",(qid,)).fetchone()
                    if not row: self._json(404,{"error":"question_not_found"}); return
                    saved_type=str(row["question_type"] or qtype)
                    try: q=json.loads(row["question_json"] or "{}")
                    except Exception: q={}
                    if saved_type=="flashcard":
                        front=str(body.get("front",body.get("question",q.get("front","")))).strip()[:5000]
                        back=str(body.get("back",q.get("back",""))).strip()[:8000]
                        if not front or not back:
                            self._json(400,{"error":"invalid_flashcard_edit","message":"Both front and back are required."}); return
                        q.update({"front":front,"back":back,"question":front,"explanation":str(body.get("explanation",q.get("explanation",""))).strip()[:8000]})
                    elif saved_type=="origin":
                        question=str(body.get("question",q.get("question",""))).strip()[:5000]
                        crop=str(body.get("crop",q.get("crop",""))).strip()[:300]
                        origin=str(body.get("origin",q.get("origin",""))).strip()[:300]
                        options=body.get("options",q.get("options",[]))
                        correct=body.get("correct",q.get("correct"))
                        if not question or not isinstance(options,list) or len(options)<2 or not isinstance(correct,int) or isinstance(correct,bool) or not 0<=correct<len(options):
                            self._json(400,{"error":"invalid_origin_edit","message":"Question, at least two options and one correct answer are required."}); return
                        q.update({"question":question,"crop":crop,"origin":origin,"options":[str(x).strip() for x in options],"correct":correct,"explanation":str(body.get("explanation",q.get("explanation",""))).strip()[:8000]})
                    else:
                        question=str(body.get("question","")).strip()[:5000]
                        options=body.get("options")
                        correct=body.get("correct")
                        if saved_type=="truefalse" and not options: options=["True","False"]
                        if not question or not isinstance(options,list) or len(options)<2 or not isinstance(correct,int) or isinstance(correct,bool) or not 0<=correct<len(options):
                            self._json(400,{"error":"invalid_question_edit","message":"Question, at least two options and one valid answer are required."}); return
                        q.update({"question":question,"options":[str(x).strip() for x in options],"correct":correct,"explanation":str(body.get("explanation","")).strip()[:8000]})
                    for key in ("source_question_id","book_tag","book_author","book_edition","chapter_tag","source_tag","tag","reference","book_reference","page_reference","source_reference"):
                        if key in body:
                            value=str(body.get(key) or "").strip()[:300]
                            if value: q[key]=value
                            else: q.pop(key,None)
                    q.pop("answer_missing",None)
                    cur=db.execute("UPDATE practice_questions SET question_json=? WHERE question_id=?",(json.dumps(q,ensure_ascii=False),qid))
                    self._json(200,{"updated":cur.rowcount,"question_id":qid,"question_type":saved_type}); return
                if action=="delete":
                    qid=str(body.get("question_id","")).strip()[:80]
                    if not qid: self._json(400,{"error":"question_id_required"}); return
                    cur=db.execute("DELETE FROM practice_questions WHERE question_id=?",(qid,))
                    self._json(200,{"deleted":cur.rowcount,"question_id":qid}); return
            self._json(400,{"error":"invalid_action"}); return
        if path == "/api/admin/practice-questions":
            if not self._is_admin(user): self._json(403,{"error":"admin_only"}); return
            topic=str(body.get("topic","")).strip()[:80]
            exam=str(body.get("exam","")).strip()[:40]
            year=body.get("year")
            qtype=str(body.get("question_type","mcq")).strip().lower()
            tier=str(body.get("access_tier","premium")).lower()
            mark_golden=1 if body.get("is_golden") else 0
            preview_only=bool(body.get("preview_only",False))
            qs=body.get("questions",[])
            if not isinstance(qs,list): qs=[]
            if body.get("manual_text") and not qs and isinstance(body.get("manual_text"),str):
                qs=_parse_practice_question_text(body.get("manual_text",""))
            extracted=""
            if body.get("file_base64"):
                try:
                    raw=base64.b64decode(str(body.get("file_base64")),validate=True)
                    name=str(body.get("file_name","")).lower()
                    if name.endswith(".pdf"):
                        extracted=extract_pdf_text(raw)
                        if not extracted.strip() and HAS_FITZ and HAS_OCR:
                            pdf=fitz.open(stream=raw,filetype="pdf"); parts=[]
                            for page in pdf:
                                pix=page.get_pixmap(matrix=fitz.Matrix(2,2)); img=Image.frombytes("RGB",[pix.width,pix.height],pix.samples)
                                parts.append(pytesseract.image_to_string(img))
                            extracted="\n".join(parts)
                    elif name.endswith(".docx"):
                        extracted=extract_docx_text(raw)
                    elif name.endswith(".json"):
                        parsed=json.loads(raw.decode("utf-8-sig"))
                        qs=parsed if isinstance(parsed,list) else parsed.get("questions",[])
                        if not isinstance(qs,list): raise ValueError("JSON must contain a question array.")
                    else:
                        extracted=raw.decode("utf-8-sig",errors="replace")
                    if not qs and extracted.strip():
                        qs=_parse_practice_question_text(extracted)
                except Exception as exc:
                    self._json(400,{"error":"file_import_failed","message":str(exc)[:180]}); return
            ai_mode=str(body.get("ai_mode","")).strip().lower()
            source_text=str(extracted or body.get("manual_text","") or "")
            if ai_mode in ("extract","generate","book_generate"):
                if ai_mode in ("extract","book_generate") and not source_text.strip():
                    self._json(400,{"error":"source_file_required","message":"Upload a PDF or Word source first."}); return
                active_ai_provider=ai_provider_for_category("question_bank")
                if not active_ai_provider or not ai_provider_key(active_ai_provider):
                    self._json(400,{"error":"generation_unavailable","message":"Choose an AI provider and save its API key in the Admin AI Provider Studio."}); return
                existing_for_prompt=[]
                with self._db() as db:
                    for erow in db.execute("SELECT question_json FROM practice_questions WHERE question_type=? ORDER BY created_at DESC LIMIT 5000",(qtype,)).fetchall():
                        try: existing_for_prompt.append(json.loads(erow["question_json"] or "{}"))
                        except Exception: pass
                for eq in quizzes.values():
                    existing_for_prompt.extend(eq.get("questions",[]))
                with self._db() as db:
                    for test_row in db.execute("SELECT data FROM mock_tests ORDER BY updated_at DESC").fetchall():
                        try: existing_for_prompt.extend(json.loads(test_row["data"] or "{}").get("questions",[]))
                        except Exception: pass
                try:
                    if ai_mode=="extract":
                        prompt=("Extract every MCQ that is actually present in the supplied PDF/Word text. "
                            "Preserve wording, statements, matching lists, options, Question IDs and explanations. "
                            "Do not create, rewrite, supplement or infer any question, answer or explanation. "
                            "If the source has no answer key for a question, leave its answer missing. "
                            "Return plain text blocks: Q1. question; A) option ...; Answer: A only when source proves it; "
                            "Question ID: ... only if present; Explanation: ... only if present. "
                            "Do not add a preface or any provider/model mention.\nSOURCE:\n"+source_text[:60000])
                        extracted_text=sync_call_ai_provider(active_ai_provider,prompt,max_chars=60000).strip()
                        qs=_parse_practice_question_text(extracted_text)
                    else:
                        count=max(1,min(100,int(body.get("question_count",20) or 20)))
                        level=str(body.get("difficulty","Moderate"))[:30]
                        formats=body.get("formats") if isinstance(body.get("formats"),list) else ["direct"]
                        prompt=build_generation_prompt(topic,count,level,formats,
                            source_text if ai_mode=="book_generate" else "",
                            str(body.get("custom_prompt","")),existing_for_prompt)
                        generated_text=sync_call_ai_provider(active_ai_provider,prompt,max_chars=60000)
                        qs=validate_generated_questions(generated_text,count)
                except Exception as exc:
                    logger.exception("Question Studio processing failed")
                    self._json(400,{"error":"question_processing_failed","message":str(exc)[:220]}); return
            if tier not in ("public","premium") or not topic or not isinstance(qs,list) or not 1<=len(qs)<=1000 or qtype not in ("mcq","flashcard","truefalse","origin"):
                self._json(400,{"error":"invalid_question_bank","hint":"Check the topic, question type and question count (1–1000)."}); return
            if year not in (None,"") and (not isinstance(year,int) or isinstance(year,bool) or year<1900 or year>2100):
                self._json(400,{"error":"invalid_year"}); return
            book_tag=str(body.get("book_tag","")).strip()[:160]
            book_author=str(body.get("book_author","")).strip()[:120]
            book_edition=str(body.get("book_edition","")).strip()[:80]
            chapter_tag=str(body.get("chapter_tag","")).strip()[:120]
            source_tag=str(body.get("source_tag","")).strip()[:160]
            allowed_usage={"quiz","mini_quiz","mock_test","test_series","pyq"}
            usage_categories=body.get("usage_categories",["pyq"] if exam else ["quiz","mini_quiz","mock_test","test_series","pyq"])
            if not isinstance(usage_categories,list): usage_categories=[]
            usage_categories=sorted({str(x).strip().lower() for x in usage_categories if str(x).strip().lower() in allowed_usage})
            if not usage_categories: usage_categories=["question_bank"]
            with self._db() as db:
                existing=[]
                for existing_row in db.execute("SELECT question_json FROM practice_questions WHERE question_type=? ORDER BY created_at DESC",(qtype,)).fetchall():
                    try: existing.append(json.loads(existing_row["question_json"] or "{}"))
                    except Exception: pass
                if qtype=="mcq":
                    for existing_quiz in quizzes.values():
                        existing.extend(existing_quiz.get("questions",[]))
                    for test_row in db.execute("SELECT data FROM mock_tests ORDER BY updated_at DESC").fetchall():
                        try: existing.extend(json.loads(test_row["data"] or "{}").get("questions",[]))
                        except Exception: pass
            ready=[]; rejected=[]; duplicate_skipped=0; missing_answer_count=0
            for index,raw_q in enumerate(qs,1):
                try:
                    q,duplicate_probe=normalize_practice_question_for_import(raw_q,qtype)
                except ValueError as exc:
                    reason=str(exc)
                    if "Correct answer" in reason: missing_answer_count+=1
                    question_label=""
                    if isinstance(raw_q,dict):
                        question_label=str(raw_q.get("question") or raw_q.get("front") or raw_q.get("crop") or "")[:180]
                    rejected.append({"index":index,"question":question_label,"reason":reason})
                    continue
                if book_tag: q["book_tag"]=book_tag
                if book_author: q["book_author"]=book_author
                if book_edition: q["book_edition"]=book_edition
                if chapter_tag: q["chapter_tag"]=chapter_tag
                if source_tag: q["source_tag"]=source_tag
                q["usage_categories"]=usage_categories
                duplicate,duplicate_ref,duplicate_score=is_duplicate(duplicate_probe,existing,threshold=0.90)
                if duplicate:
                    duplicate_skipped+=1
                    rejected.append({"index":index,"question":str(q.get("question") or q.get("front") or "")[:180],"reason":"Duplicate question/card.","duplicate_of":duplicate_ref})
                    continue
                ready.append(q)
                existing.append(duplicate_probe)
            if preview_only:
                self._json(200,{"preview":True,"topic":topic,"question_type":qtype,"preview_count":len(ready),"parsed_count":len(qs),"valid_count":len(ready),"duplicate_skipped":duplicate_skipped,"missing_answers_skipped":missing_answer_count,"rejected":rejected,"questions":ready,"access_tier":tier,"is_golden":bool(mark_golden),"book_tag":book_tag,"chapter_tag":chapter_tag,"usage_categories":usage_categories}); return
            if rejected:
                self._json(422,{"error":"question_validation_failed","message":"Some questions are invalid or duplicates. Review the draft and preview again before publishing.","parsed_count":len(qs),"valid_count":len(ready),"duplicate_skipped":duplicate_skipped,"missing_answers_skipped":missing_answer_count,"rejected":rejected}); return
            if not ready:
                self._json(400,{"error":"no_valid_questions","message":"No valid questions are ready to publish."}); return
            now=str(int(time.time())); saved=0; question_ids=[]
            with self._db() as db:
                for q in ready:
                    question_id="HMQ-"+uuid.uuid4().hex[:12].upper()
                    q["question_id"]=question_id
                    db.execute("INSERT INTO practice_questions(question_id,topic,exam,year,question_type,question_json,created_at,access_tier,is_golden) VALUES(?,?,?,?,?,?,?,?,?)",(question_id,topic,exam or None,int(year) if year not in (None,"") else None,qtype,json.dumps(q,ensure_ascii=False),now,tier,mark_golden))
                    question_ids.append({"id":question_id,"question":str(q.get("question") or q.get("front") or q.get("crop") or "")[:160]})
                    saved+=1
            self._json(201,{"saved":saved,"question_ids":question_ids,"topic":topic,"question_type":qtype,"access_tier":tier,"is_golden":bool(mark_golden),"duplicate_skipped":duplicate_skipped,"missing_answers_skipped":missing_answer_count,"parsed_count":len(qs),"valid_count":len(ready),"book_tag":book_tag,"chapter_tag":chapter_tag,"usage_categories":usage_categories}); return
        if path == "/api/practice/complete":
            try:
                score=int(body.get("score",0)); total=int(body.get("total",0))
            except Exception:
                self._json(400,{"error":"invalid_score"}); return
            if total<1 or total>50 or score<0 or score>total:
                self._json(400,{"error":"invalid_score"}); return
            self._record_study(uid,user,points=score*3,played=1)
            with self._db() as db:
                row=db.execute("SELECT data FROM users WHERE uid=?",(uid,)).fetchone(); profile=json.loads(row["data"] or "{}") if row else {}
                profile["quiz_points"]=int(profile.get("quiz_points",0) or 0)+score*3; profile["quiz_attempts"]=int(profile.get("quiz_attempts",0) or 0)+1
                db.execute("UPDATE users SET data=? WHERE uid=?",(json.dumps(profile,ensure_ascii=False),uid))
            self._json(200,{"saved":True,"score":score,"total":total}); return
        if path == "/api/presence":
            name=str(user.get("first_name") or "Horticulture Learner")[:80]
            username=str(user.get("username") or "")[:40]
            with self._db() as db:
                db.execute("INSERT INTO miniapp_presence(uid,display_name,username,last_seen) VALUES(?,?,?,?) ON CONFLICT(uid) DO UPDATE SET display_name=excluded.display_name,username=excluded.username,last_seen=excluded.last_seen",(uid,name,username,str(int(time.time()))))
            self._json(200,{"online":True}); return
        if path == "/api/mock/bookmark":
            q=body.get("question")
            if not isinstance(q,dict) or not q.get("question") and not q.get("text"):
                self._json(400,{"error":"invalid_question"}); return
            key=str(body.get("question_key") or uuid.uuid4().hex)[:180]; now=str(int(time.time()))
            with self._db() as db:
                db.execute("INSERT INTO mock_bookmarks(bookmark_id,uid,question_key,question_json,created_at) VALUES(?,?,?,?,?) ON CONFLICT(uid,question_key) DO NOTHING",(uuid.uuid4().hex,uid,key,json.dumps(q,ensure_ascii=False),now))
            self._json(200,{"saved":True}); return
        if path=="/api/mock/start":
            test_id=str(body.get("test_id",""))
            with self._db() as db:
                row=db.execute("SELECT data,status FROM mock_tests WHERE test_id=?",(test_id,)).fetchone()
                now=int(time.time())
                is_static_icar_pyq = False
                if row:
                    if row["status"] not in ("published","active"):
                        self._json(404,{"error":"test_unavailable"}); return
                    test=json.loads(row["data"])
                else:
                    try:
                        test=load_icar_pyq_static_test(test_id)
                    except Exception:
                        logger.exception("ICAR_PYQ_STATIC_LOAD_FAILED: %s",test_id)
                        self._json(500,{"error":"icar_pyq_unavailable"}); return
                    if not test:
                        self._json(404,{"error":"test_unavailable"}); return
                    is_static_icar_pyq = True
                    now=int(time.time()); scheduled_at=int(test.get("scheduled_open_at") or 0)
                    if scheduled_at>now:
                        open_date=datetime.datetime.fromtimestamp(scheduled_at,datetime.timezone.utc).strftime("%d %b %Y %H:%M UTC")
                        self._json(403,{"error":"test_not_open","message":"This test opens on "+open_date+"."}); return
                kind=str(test.get("test_type","full_mock"))
                if kind=="test_series" and not test.get("is_handbook_series") and not test.get("access_tier_admin_set"): tier="premium"
                else: tier=test.get("access_tier") or ("premium" if kind=="test_series" or (test.get("source_quiz_id") and test.get("prime_only",True)) else "public")
                if tier=="premium" or (test.get("source_quiz_id") and test.get("prime_only",True)):
                    prime_row=db.execute("SELECT expires_at FROM miniapp_prime_members WHERE uid=? AND status='active'",(uid,)).fetchone()
                    if not (self._is_admin(user) or (prime_row and int(prime_row["expires_at"] or 0)>now)): self._json(403,{"error":"prime_membership_required"}); return
                if test.get("is_locked",False): self._json(403,{"error":"quiz_locked"}); return
                if tier=="public" and kind=="full_mock":
                    prime_row=db.execute("SELECT expires_at FROM miniapp_prime_members WHERE uid=? AND status='active'",(uid,)).fetchone()
                    is_prime=bool(prime_row and int(prime_row["expires_at"] or 0)>int(time.time()))
                    if not (is_prime or self._is_admin(user)):
                        prior=db.execute("SELECT COUNT(*) AS n FROM mock_attempts WHERE uid=? AND test_id=?",(uid,test_id)).fetchone()
                        if int(prior["n"] or 0)>=1: self._json(403,{"error":"public_mock_attempt_used"}); return
                mode=str(body.get("mode","exam")).strip().lower()
                if mode not in ("exam","practice"): self._json(400,{"error":"invalid_test_mode"}); return
                all_questions=test.get("questions",[])
                if not isinstance(all_questions,list) or not all_questions: self._json(400,{"error":"test_has_no_questions"}); return
                handbook=bool(test.get("is_handbook_series"))
                try: requested_count=int(body.get("question_count",len(all_questions)))
                except (TypeError,ValueError): self._json(400,{"error":"invalid_question_count"}); return
                if requested_count<1 or requested_count>len(all_questions):
                    self._json(400,{"error":"invalid_question_count","maximum":len(all_questions)}); return
                shuffle_questions=bool(body.get("shuffle_questions",False))
                if requested_count<len(all_questions):
                    selected=random.sample(list(all_questions),requested_count) if shuffle_questions else list(all_questions)[:requested_count]
                else:
                    selected=list(all_questions)
                if shuffle_questions:
                    random.shuffle(selected)
                for qi,q in enumerate(selected):
                    if not q.get("id"): q["id"]=str(q.get("question_id") or q.get("source_question_id") or qi+1)
                try:
                    duration=int(body.get("duration_minutes",test.get("duration_minutes",120)))
                    if duration<0 or duration>600: raise ValueError()
                    base_marking=test.get("marking",{}) if isinstance(test.get("marking"),dict) else {}
                    default_positive=4 if handbook else 1
                    default_negative=1 if handbook else 0
                    marking=body.get("marking") if isinstance(body.get("marking"),dict) else base_marking
                    positive=float(marking.get("correct",base_marking.get("correct",default_positive)))
                    negative=float(marking.get("incorrect",base_marking.get("incorrect",default_negative)))
                    if not (0<=positive<=100 and 0<=negative<=100): raise ValueError()
                except (TypeError,ValueError):
                    self._json(400,{"error":"invalid_duration_or_marking"}); return
                settings={"mode":mode,"marking":{"correct":positive,"incorrect":negative},"question_ids":[str(q.get("id") or q.get("question_id") or q.get("source_question_id") or i) for i,q in enumerate(selected)],"question_count":len(selected),"handbook":handbook}
                now=int(time.time()); attempt=uuid.uuid4().hex
                deadline=now+duration*60 if duration else 0
                db.execute("INSERT INTO mock_attempts(attempt_id,test_id,uid,started_at,deadline_at,status,answers_json) VALUES(?,?,?,?,?,'running',?)",(attempt,test_id,uid,str(now),str(deadline),json.dumps({"__settings__":settings},ensure_ascii=False)))
            private_fields=("correct","answer","answer_key","explanation","book_reference","page_reference","reference_pages","source_title","source_date","source_url","source_type","source_mode","source_note","source_answer_note")
            safe_questions=[{k:v for k,v in q.items() if k not in private_fields} for q in selected]
            safe=self._with_question_photo_urls(safe_questions, uid)
            self._json(201,{"attempt_id":attempt,"deadline":deadline,"questions":safe,"mode":mode,"question_count":len(selected)}); return
        if path in ("/api/mock/answer","/api/mock/submit"):
            aid=str(body.get("attempt_id",""))
            with self._db() as db:
                row=db.execute("SELECT * FROM mock_attempts WHERE attempt_id=? AND uid=?",(aid,uid)).fetchone()
                if not row or row["status"]!="running": self._json(404,{"error":"attempt_unavailable"}); return
                saved=json.loads(row["answers_json"] or "{}")
                settings=saved.get("__settings__",{}) if isinstance(saved.get("__settings__"),dict) else {}
                answers={k:v for k,v in saved.items() if k!="__settings__"}
                if path.endswith("answer"):
                    if int(row["deadline_at"] or 0)>0 and int(time.time())>=int(row["deadline_at"]): path="/api/mock/submit"
                    else:
                        qid=str(body.get("question_id","")); answer=body.get("answer")
                        testrow=db.execute("SELECT data FROM mock_tests WHERE test_id=?",(row["test_id"],)).fetchone()
                        if testrow:
                            live_questions=json.loads(testrow["data"]).get("questions",[])
                        else:
                            static_test=load_icar_pyq_static_test(row["test_id"])
                            live_questions=(static_test or {}).get("questions",[])
                        selected_ids=set(str(x) for x in settings.get("question_ids",[]))
                        valid_ids={str(q.get("id") or q.get("question_id") or q.get("source_question_id") or i):q for i,q in enumerate(live_questions)}
                        if qid not in valid_ids or (selected_ids and qid not in selected_ids) or (answer is not None and not isinstance(answer,(int,list))): self._json(400,{"error":"invalid_answer"}); return
                        q=valid_ids[qid]; options=q.get("options",[]); choices=answer if isinstance(answer,list) else ([] if answer is None else [answer])
                        if any(not isinstance(choice,int) or choice<0 or choice>=len(options) for choice in choices): self._json(400,{"error":"invalid_answer_option"}); return
                        answers[qid]=answer
                        saved["__settings__"]=settings; saved.update(answers)
                        db.execute("UPDATE mock_attempts SET answers_json=? WHERE attempt_id=?",(json.dumps(saved,ensure_ascii=False),aid))
                        response={"saved":True,"deadline":int(row["deadline_at"])}
                        if settings.get("mode")=="practice":
                            expected=q.get("correct")
                            is_scored=expected is not None and q.get("is_scored",True) is not False
                            expected_list=expected if isinstance(expected,list) else ([] if expected is None else [expected])
                            chosen=answer if isinstance(answer,list) else [answer]
                            correct=(set(chosen)==set(expected_list)) if is_scored else None
                            answer_label=", ".join(chr(65+x) for x in expected if isinstance(x,int) and 0<=x<len(options)) if isinstance(expected,list) else (chr(65+expected) if isinstance(expected,int) and 0<=expected<len(options) else ("Not scored — answer key unavailable or question dropped in source" if expected is None else str(expected)))
                            response.update({"correct":correct,"is_scored":is_scored,"correct_index":expected if isinstance(expected,int) else None,"correct_answer":answer_label,"explanation":q.get("explanation",""),"book_reference":q.get("book_reference",""),"page_reference":q.get("page_reference",""),"reference_pages":q.get("reference_pages",[]),"source_title":q.get("source_title",""),"source_date":q.get("source_date",""),"source_reference":q.get("source_reference") or q.get("source_url",""),"source_question_id":q.get("source_question_id") or q.get("id",""),"source_answer_note":q.get("source_answer_note",""),"book_title":q.get("book_title") or q.get("book_tag",""),"book_tag":q.get("book_tag") or q.get("book_title",""),"book_author":q.get("book_author",""),"book_edition":q.get("book_edition",""),"chapter_tag":q.get("chapter_tag",""),"format_family":q.get("format_family",""),"sequence_items":q.get("sequence_items",[]),"sequence_direction":q.get("sequence_direction",""),"list1_title":q.get("list1_title","List I"),"list2_title":q.get("list2_title","List II"),"list1":q.get("list1",[]),"list2":q.get("list2",[]),"matching_rows":q.get("matching_rows",[])})
                        self._json(200,response); return
                testrow=db.execute("SELECT data FROM mock_tests WHERE test_id=?",(row["test_id"],)).fetchone()
                if testrow:
                    test=json.loads(testrow["data"])
                else:
                    test=load_icar_pyq_static_test(row["test_id"])
                    if not test:
                        self._json(404,{"error":"test_unavailable"}); return
                all_qs=test.get("questions",[])
                selected_ids=set(str(x) for x in settings.get("question_ids",[]))
                qs=[q for i,q in enumerate(all_qs) if not selected_ids or str(q.get("id") or q.get("question_id") or q.get("source_question_id") or i) in selected_ids]
                marking=settings.get("marking") if isinstance(settings.get("marking"),dict) else test.get("marking",{})
                positive=float(marking.get("correct",1)); negative=float(marking.get("incorrect",0))
                correct=attempted=scored_total=unscored_total=0
                answer_review=[]
                for i,q in enumerate(qs):
                    qid=str(q.get("id") or q.get("question_id") or q.get("source_question_id") or i)
                    ans=answers.get(qid)
                    expected=q.get("correct")
                    source_id=str(q.get("source_question_id") or q.get("id") or qid)
                    source_reference=str(q.get("source_reference") or ("Horticulture Master, Question ID: "+source_id if source_id else "Horticulture Master"))
                    base_review={"question":q.get("question") or q.get("text") or "","options":q.get("options",[]),"user_answer":ans,"source_question_id":source_id,"source_reference":source_reference,"source_answer_note":q.get("source_answer_note",""),"format_family":q.get("format_family",""),"list1_title":q.get("list1_title","List I"),"list2_title":q.get("list2_title","List II"),"list1":q.get("list1",[]),"list2":q.get("list2",[]),"matching_rows":q.get("matching_rows",[]),"source_note":q.get("source_note","")}
                    if expected is None or q.get("is_scored",True) is False:
                        unscored_total+=1
                        base_review.update({"is_correct":None,"scoring_status":"unscored","correct_index":None,"correct_answer":"Not scored — answer key unavailable or question dropped in source","explanation":q.get("explanation",""),"book_reference":q.get("book_reference",""),"page_reference":q.get("page_reference",""),"reference_pages":q.get("reference_pages",[])})
                        answer_review.append(base_review)
                        continue
                    scored_total+=1
                    expected_list=expected if isinstance(expected,list) else [expected]
                    chosen=ans if isinstance(ans,list) else ([] if ans is None else [ans])
                    ok=(set(chosen)==set(expected_list)) if ans is not None else False
                    if ans is not None:
                        attempted+=1
                        correct+=int(ok)
                        if not ok:
                            db.execute("INSERT INTO mock_error_bank(error_id,uid,test_id,attempt_id,question_id,question_json,user_answer,correct_answer,created_at) VALUES(?,?,?,?,?,?,?,?,?)",(uuid.uuid4().hex,uid,row["test_id"],aid,qid,json.dumps(q,ensure_ascii=False),json.dumps(ans,ensure_ascii=False),json.dumps(expected,ensure_ascii=False),str(int(time.time()))))
                    answer_label=", ".join(chr(65+x) for x in expected if isinstance(x,int) and 0<=x<len(q.get("options",[]))) if isinstance(expected,list) else (chr(65+expected) if isinstance(expected,int) and 0<=expected<len(q.get("options",[])) else str(expected))
                    base_review.update({"is_correct":ok,"scoring_status":"scored","correct_index":expected if isinstance(expected,int) else None,"correct_answer":answer_label,"explanation":q.get("explanation",""),"book_reference":q.get("book_reference",""),"page_reference":q.get("page_reference",""),"reference_pages":q.get("reference_pages",[]),"source_title":q.get("source_title",""),"source_date":q.get("source_date",""),"book_title":q.get("book_title") or q.get("book_tag",""),"book_tag":q.get("book_tag") or q.get("book_title",""),"book_author":q.get("book_author",""),"book_edition":q.get("book_edition",""),"chapter_tag":q.get("chapter_tag",""),"sequence_items":q.get("sequence_items",[]),"sequence_direction":q.get("sequence_direction","")})
                    answer_review.append(base_review)
                score=correct*positive-(attempted-correct)*negative
                now=int(time.time())
                unattempted=max(0,scored_total-attempted)
                maximum=scored_total*positive
                result={"total":len(qs),"scored_total":scored_total,"unscored":unscored_total,"attempted":attempted,"correct":correct,"incorrect":attempted-correct,"unattempted":unattempted,"score":score,"maximum":maximum,"percentage":(100*score/maximum) if maximum else 0,"time_taken":max(0,now-int(row["started_at"])),"mode":settings.get("mode","exam"),"marking":{"correct":positive,"incorrect":negative},"answer_review":answer_review}
                db.execute("UPDATE mock_attempts SET status='submitted',submitted_at=?,result_json=? WHERE attempt_id=? AND status='running'",(str(now),json.dumps(result,ensure_ascii=False),aid))
            self._record_study(uid,user,points=max(0,correct*10-(attempted-correct)*2),played=1)
            self._json(200,{"result":result}); return
        if path == "/api/discussion/state":
            if not self._is_admin(user): self._json(403, {"error":"admin_only"}); return
            opened = bool(body.get("public"))
            with self._db() as db:
                self._ensure_discussion_schema(db)
                db.execute("INSERT INTO system(key,data) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET data=excluded.data", ("discussion_public", json.dumps(opened)))
            self._json(200, {"saved":True,"public":opened}); return
        if path == "/api/discussion/message":
            admin = self._is_admin(user)
            if not (admin or self._discussion_prime(uid)): self._json(403, {"error":"prime_required","message":"Prime membership is required to enter this discussion."}); return
            message_text = str(body.get("text") or "").strip()[:2000]
            image_data = str(body.get("image_base64") or "")
            image_mime = str(body.get("image_mime") or "")
            if not message_text and not image_data: self._json(400, {"error":"message_required"}); return
            if image_data:
                if image_mime not in ("image/jpeg","image/png","image/webp"): self._json(400, {"error":"invalid_image"}); return
                try: raw_image = base64.b64decode(image_data, validate=True)
                except Exception: self._json(400, {"error":"invalid_image"}); return
                if len(raw_image) > 1500000: self._json(413, {"error":"image_too_large","message":"Choose a photo smaller than 1.5 MB."}); return
                image_data = base64.b64encode(raw_image).decode("ascii")
            with self._db() as db:
                self._ensure_discussion_schema(db)
                opened = self._discussion_public(db)
                if not admin and not opened: self._json(403, {"error":"discussion_closed","message":"The admin has not opened the discussion yet."}); return
                message_id = uuid.uuid4().hex
                name = "Horticulture Master" if admin else str(user.get("first_name") or "Horticulture Learner")[:80]
                db.execute("INSERT INTO discussion_messages(message_id,uid,display_name,message_text,image_data,image_mime,question_id,created_at) VALUES(?,?,?,?,?,?,?,?)", (message_id,uid,name,message_text,image_data,image_mime,"",str(int(time.time()))))
            self._json(201, {"saved":True,"id":message_id}); return
        if path == "/api/discussion/report":
            if not (self._is_admin(user) or self._discussion_prime(uid)): self._json(403, {"error":"prime_required"}); return
            message_id = str(body.get("message_id") or "")[:80]
            reason = str(body.get("reason") or "Needs admin review").strip()[:500]
            if not message_id: self._json(400, {"error":"message_required"}); return
            with self._db() as db:
                self._ensure_discussion_schema(db)
                row = db.execute("SELECT display_name,message_text FROM discussion_messages WHERE message_id=?", (message_id,)).fetchone()
                if not row: self._json(404, {"error":"message_not_found"}); return
                db.execute("INSERT INTO discussion_reports(report_id,message_id,reporter_uid,reason,created_at) VALUES(?,?,?,?,?)", (uuid.uuid4().hex,message_id,uid,reason,str(int(time.time()))))
            self._notify_community_admin("Discussion message report\nFrom: "+("Horticulture Master" if self._is_admin(user) else str(user.get("first_name") or uid))+"\nMessage by: "+str(row["display_name"])+"\nReason: "+reason+"\nMessage: "+str(row["message_text"] or "[photo]")[:1200])
            self._json(200, {"reported":True}); return
        if path == "/api/discussion/delete":
            if not self._is_admin(user): self._json(403, {"error":"admin_only"}); return
            message_id = str(body.get("message_id") or "")[:80]
            with self._db() as db:
                self._ensure_discussion_schema(db)
                db.execute("DELETE FROM discussion_reports WHERE message_id=?", (message_id,))
                db.execute("DELETE FROM discussion_messages WHERE message_id=?", (message_id,))
            self._json(200, {"deleted":True}); return
        self._json(404,{"error":"not_found"})



async def setgeminikey_cmd(update, context):
    """Begin a private, admin-only Gemini key setup; the key arrives in the next message."""
    uid = update.effective_user.id if update.effective_user else 0
    chat = update.effective_chat
    if uid != ADMIN_ID or not chat or chat.type != "private":
        if update.effective_message:
            await update.effective_message.reply_text("This command is available only to the bot owner in private chat.")
        return
    creation[uid] = {"mode": "wait_ai_key", "ai_provider": "gemini"}
    await update.effective_message.reply_text(
        "🔐 Send your Gemini API key in your next private message. "
        "It will be encrypted in persistent storage and the key message will be deleted when Telegram allows it. "
        "The bot will never display the saved key."
    )


def main():
    """Render-safe startup: bind PORT first, then run Telegram polling."""
    wait_for_staging_token = str(os.getenv("STAGING_WAIT_FOR_BOT_TOKEN", "")).strip().lower() in ("1", "true", "yes")
    # 1) Health server FIRST so Render detects an open port
    class HealthHandler(MiniAppHandler):
        db_path = DB_FILE
        bot_token = BOT_TOKEN
        admin_id = ADMIN_ID
        asset_dir = os.path.join(RENDER_DISK_PATH, "gallery_originals")

        def do_GET(self):
            if urlparse(self.path).path.startswith("/api/") or urlparse(self.path).path in ("/", "/app", "/assets/miniapp_leaf_crown.png", "/assets/chess.js", "/assets/handbook-series.js", "/assets/icar-pyq.js"):
                return MiniAppHandler.do_GET(self)
            ready = self.path.rstrip("/") == "/ready"
            is_ready = bool(bot_username) or wait_for_staging_token
            status = 200 if (not ready or is_ready) else 503
            self.send_response(status)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()
            self.wfile.write(b"ready" if is_ready else (b"starting" if ready else b"Horticulture Master Prime Bot is running"))

        def do_POST(self):
            return MiniAppHandler.do_POST(self)

        def do_HEAD(self):
            ready = self.path.rstrip("/") == "/ready"
            is_ready = bool(bot_username) or wait_for_staging_token
            self.send_response(200 if (not ready or is_ready) else 503)
            self.end_headers()

        def log_message(self, format, *args):
            return

    port = int(os.getenv("PORT", "10000"))
    health_server = None
    try:
        health_server = ThreadingHTTPServer(("0.0.0.0", port), HealthHandler)
        Thread(target=health_server.serve_forever, daemon=True).start()
        logger.info("Health server listening on 0.0.0.0:%s", port)
    except Exception as e:
        logger.error("Health server failed to bind port %s: %s", port, e)

    # 2) Token check
    token = (BOT_TOKEN or "").strip()
    if not token:
        if wait_for_staging_token:
            logger.warning("STAGING_BOOTSTRAP: waiting for a dedicated staging BOT_TOKEN; Telegram polling is disabled.")
            try:
                while True:
                    time.sleep(60)
            except KeyboardInterrupt:
                logger.info("STAGING_BOOTSTRAP: shutdown requested.")
            return
        raise RuntimeError("BOT_TOKEN is empty. Set BOT_TOKEN in Render Environment Variables.")

    # API-only staging mode: serve the Telegram Mini App API with the configured
    # bot token, but never start getUpdates polling alongside the production bot.
    disable_polling = str(os.getenv("DISABLE_TELEGRAM_POLLING", "")).strip().lower() in ("1", "true", "yes")
    if disable_polling:
        logger.warning("STAGING_API_ONLY: Telegram polling disabled; Mini App API remains available.")
        try:
            while True:
                time.sleep(60)
        except KeyboardInterrupt:
            logger.info("STAGING_API_ONLY: shutdown requested.")
        return

    # 3) Event loop for Python 3.10+ / 3.12 (fixes: no current event loop)
    try:
        loop = asyncio.get_event_loop()
        if loop.is_closed():
            raise RuntimeError("closed")
    except Exception:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

    async def post_init(application):
        global bot_username, needs_save

        # Respect the Menu Button setting configured in BotFather.
        # Reset any older per-bot/per-chat override to Telegram's default.
        try:
            default_menu = MenuButtonDefault()
            await application.bot.set_chat_menu_button(menu_button=default_menu)
            if ADMIN_ID:
                await application.bot.set_chat_menu_button(
                    chat_id=ADMIN_ID,
                    menu_button=default_menu,
                )
            logger.info("MINIAPP_MENU_DEFAULT_RESET: BotFather default restored; menu is not forced on")
        except Exception:
            logger.exception("MINIAPP_MENU_DEFAULT_RESET_FAILED")

        logger.info("STARTUP: loading database")
        try:
            await load_all_data()
        except Exception:
            logger.exception("STARTUP: load_all_data failed")
            raise
        logger.info("STARTUP: database loaded; preparing bot")
        try:
            seed_result = seed_jitendra_series(connect_database)
            logger.info("JITENDRA_SERIES_SEED: %s", seed_result)
        except Exception:
            logger.exception("JITENDRA_SERIES_SEED_FAILED: existing bot data was left intact")
        ai_assistant_settings()
        seed_bundled_branding_assets()
        if needs_save:
            logger.info("STARTUP: startup defaults queued for background autosave; skipping blocking full-database rewrite")

        # Clear any leftover webhook so polling works alone.
        try:
            await application.bot.delete_webhook(drop_pending_updates=True)
        except Exception as e:
            logger.warning("delete_webhook: %s", e)
        asyncio.create_task(auto_save_loop())
        asyncio.create_task(cleanup_stale_sessions())
        asyncio.create_task(schedule_checker(application))
        asyncio.create_task(resume_active_quizzes(application))

    t_request = HTTPXRequest(
        connection_pool_size=32,
        read_timeout=120.0,
        write_timeout=120.0,
        connect_timeout=120.0,
        pool_timeout=60.0,
    )
    app = (
        Application.builder()
        .token(token)
        .request(t_request)
        .concurrent_updates(16)
        .post_init(post_init)
        .build()
    )

    # PTB ExtBot attributes are read-only; do not monkey-patch get_updates.
    # Readiness is set after Telegram authentication succeeds in post_init.

    app.add_handler(TypeHandler(Update, access_middleware), group=-1)
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("guestaccess", guestaccess_cmd))
    app.add_handler(CommandHandler("sharephone", sharephone_cmd))
    app.add_handler(CommandHandler("invite", invite_cmd))
    app.add_handler(CommandHandler("profile", profile_cmd))
    app.add_handler(CommandHandler("quizhistory", quizhistory_cmd))
    app.add_handler(CommandHandler("tutor", tutor_cmd))
    app.add_handler(CommandHandler("assistant", assistant_cmd))
    app.add_handler(CommandHandler("setgeminikey", setgeminikey_cmd))
    app.add_handler(CommandHandler("privacy", privacy_cmd))
    app.add_handler(CommandHandler("deletedata", deletedata_cmd))
    app.add_handler(CommandHandler("backup", backup_cmd))
    app.add_handler(CommandHandler("clear", clear_cmd))
    app.add_handler(CommandHandler("users", list_users_cmd))
    app.add_handler(CommandHandler("register", register_group))
    app.add_handler(CommandHandler("unregister", unregister_group))
    app.add_handler(CommandHandler("history", show_history))
    app.add_handler(CommandHandler("rank", rank_cmd))
    app.add_handler(CommandHandler("stats", stats_cmd))
    app.add_handler(CommandHandler("ban", ban_cmd))
    app.add_handler(CommandHandler("unban", unban_cmd))
    app.add_handler(CommandHandler("approve", approve_cmd))
    app.add_handler(CommandHandler("revoke", revoke_cmd))
    app.add_handler(CommandHandler("stop", stop_cmd))
    app.add_handler(PollAnswerHandler(poll_answer_handler))
    app.add_handler(CallbackQueryHandler(callback_handler))
    app.add_handler(MessageHandler(filters.SUCCESSFUL_PAYMENT, successful_payment_handler))
    app.add_handler(MessageHandler(filters.CONTACT, phone_contact_handler))
    app.add_handler(MessageHandler(filters.ALL & ~filters.COMMAND, message_handler))
    app.add_handler(MessageHandler(filters.Document.ALL, security_scan_handler), group=1)
    app.add_handler(TypeHandler(Update, prime_business_update_handler), group=2)
    app.add_handler(ChatMemberHandler(my_chat_member_handler, ChatMemberHandler.MY_CHAT_MEMBER))
    app.add_handler(ChatMemberHandler(group_chat_member_handler, ChatMemberHandler.CHAT_MEMBER))
    from telegram.ext import PreCheckoutQueryHandler
    app.add_handler(PreCheckoutQueryHandler(precheckout_handler))
    app.add_error_handler(error_handler)

    logger.info("🌿 Horticulture Master Prime Bot v37.0 starting polling with 8 concurrent update workers…")
    try:
        app.run_polling(
            allowed_updates=Update.ALL_TYPES,
            timeout=60,
            drop_pending_updates=True,
            close_loop=False,
        )
    finally:
        if health_server:
            health_server.shutdown()


if __name__ == "__main__":
    main()