#!/usr/bin/env python3
"""
🌿 HORTICULTURE MASTER PRIME BOT v31.0
Official upgrade of v30.0 – Full production release

CHANGES IN v31.0 (FULL FEATURE SET):
- Security overhaul: no hardcoded tokens / API keys
- Dual Force Join (Channel + Quiz Group)
- Exact Prime identity: "Horticulture master prime ⭐"
- Dark-golden colour constants for Prime reports
- Modern Gemini SDK (google-genai + gemini-2.5-flash)
- Telegram Stars packages: 50★=7d / 100★=30d / 250★=90d
- Full Interactive Tagging (tag last / all / bulk / edit / clear)
- ICAR Exam Simulator (up to 120 questions, +4/-1)
- Achievement System + Weekly Championship
- Full Excel Profile Analysis (3 sheets) with Prime styling
- Safe SQLite migrations + payments table
- Admin command protection (private only)
- Render health endpoints
- All v30.0 features preserved
"""

import os
import re
import json
import time
import asyncio
import random
import logging
import datetime
import sqlite3
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread
from io import BytesIO
from collections import deque

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ChatMemberUpdated, ChatMember
from telegram.error import BadRequest, RetryAfter, Forbidden, NetworkError
from telegram.ext import (
    Application, CommandHandler, MessageHandler, CallbackQueryHandler,
    PollAnswerHandler, ContextTypes, filters, TypeHandler, ApplicationHandlerStop,
    ChatMemberHandler
)
from telegram.request import HTTPXRequest

# =========================================================
# 📦 EXTERNAL DEPENDENCIES
# =========================================================
try:
    import pytesseract
    from PIL import Image, ImageDraw, ImageFont
    HAS_OCR = True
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
    from google import genai
    HAS_GEMINI = True
    USE_OLD_GEMINI = False
except ImportError:
    try:
        import google.generativeai as genai
        HAS_GEMINI = True
        USE_OLD_GEMINI = True
    except ImportError:
        HAS_GEMINI = False
        USE_OLD_GEMINI = False

try:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    HAS_OPENPYXL = True
except ImportError:
    HAS_OPENPYXL = False

try:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.colors import HexColor
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    HAS_REPORTLAB = True
except ImportError:
    HAS_REPORTLAB = False

# =========================================================
# 🌿 HORTICULTURE MASTER PRIME BOT v30.0
# =========================================================

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger("HorticultureMasterPrime_v31")

# =========================================================
# 🔑 CREDENTIALS & CONFIG
# =========================================================

ADMIN_ID = 5183668353
ADMIN_USERNAME = "Akash_dwivedii"          # official admin handle
BOT_TOKEN = os.getenv("BOT_TOKEN")
if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN environment variable is required")

CHANNEL_USERNAME = "@Horticulturemaster"
CHANNEL_LINK = "https://t.me/Horticulturemaster"
GROUP_USERNAME = "@horticulturmasterquiz"
GROUP_LINK = "https://t.me/horticulturmasterquiz"
WHATSAPP_LINK = "https://chat.whatsapp.com/KLNOleZhkCv1AzzI6nhDg0?s=cl&p=a&ilr=0&amv=1"
GOOGLE_SITES = "https://sites.google.com/view/horticulture-master/home/icar-pg/previous-year-question_1"

# Referral reward
REFERRAL_REWARD_COINS = 50
REFERRAL_MIN_QUIZ_TO_REWARD = 1   # friend must play at least 1 quiz
EXTEND_TIME_COST = 10             # coins to extend live question
EXTEND_TIME_SECONDS = 20
STARS_PRIME_COST = 100            # legacy
STARS_GUEST_QUIZ_COST = 100
# v31 Stars packages (XTR)
STARS_PACKAGES = {
    50:  {"days": 7,  "label": "7 Days Prime"},
    100: {"days": 30, "label": "30 Days Prime"},
    250: {"days": 90, "label": "90 Days Prime"},
}
PRIME_IDENTITY = "Horticulture master prime ⭐"
PRIME_COLOR_DARK = "8B6914"
PRIME_COLOR_GOLD = "B8860B"
PRIME_COLOR_LIGHT = "C49A35"

# =========================================================
# 💾 DATABASE & GLOBAL STATE
# =========================================================

DB_FILE = "horticulture_bot.db"

MAX_QUESTIONS = 1000
SPEED_BONUS_TIME = 5.0
HISTORY_PAGE_SIZE = 10
IST_TZ = datetime.timezone(datetime.timedelta(hours=5, minutes=30))

creation = {}
group_sessions = {}
quizzes = {}
saved_groups = {}
users_data = {}
banned_users = []
approved_users = []
premium_members = {}
system_data = {
    "quiz_days": [],
    "auto_schedules": [],
    "premium_required": True,
    "guest_access_enabled": True,  # /guestaccess on|off — private chat guest switch
    "qr_file_id": None,
    "gemini_api_key": os.getenv("GEMINI_API_KEY", ""),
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
    "feat_question_tags": True,
    "feat_custom_marking": True,
    "feat_group_force": True,
    "group_welcome_text": "🌿 Welcome to the group! Use /start in private chat with the bot to access full features.",
    "channel_welcome_text": "📢 Thanks for joining our channel!",
    "default_leaderboard_mode": "top10",
    "gemini_api_keys": [],  # backup keys list
    "daily_challenge_quiz_id": None,
    "quiz_of_day": None,
}
active_polls = {}
needs_save = False
bot_message_tracker = {}
bot_username = None          # filled on startup

db_lock = asyncio.Lock()

async def init_db():
    async with db_lock:
        conn = sqlite3.connect(DB_FILE, timeout=20.0)
        c = conn.cursor()
        c.execute("PRAGMA journal_mode=WAL;")
        c.execute("CREATE TABLE IF NOT EXISTS users (uid TEXT PRIMARY KEY, data TEXT)")
        c.execute("CREATE TABLE IF NOT EXISTS quizzes (quiz_id TEXT PRIMARY KEY, data TEXT)")
        c.execute("CREATE TABLE IF NOT EXISTS groups (gid TEXT PRIMARY KEY, data TEXT)")
        c.execute("CREATE TABLE IF NOT EXISTS system (key TEXT PRIMARY KEY, data TEXT)")
        c.execute("CREATE TABLE IF NOT EXISTS active_sessions (sid TEXT PRIMARY KEY, data TEXT)")
        c.execute("CREATE TABLE IF NOT EXISTS active_polls (poll_id TEXT PRIMARY KEY, data TEXT)")
        c.execute("CREATE TABLE IF NOT EXISTS premium (uid TEXT PRIMARY KEY, data TEXT)")
        c.execute("CREATE TABLE IF NOT EXISTS payments (id INTEGER PRIMARY KEY AUTOINCREMENT, uid TEXT, full_name TEXT, username TEXT, stars_amount INTEGER, plan_days INTEGER, telegram_payment_charge_id TEXT UNIQUE, paid_at TEXT, expires_at TEXT)")
        c.execute("CREATE TABLE IF NOT EXISTS schema_version (version INTEGER PRIMARY KEY)")
        c.execute("SELECT version FROM schema_version LIMIT 1")
        row = c.fetchone()
        if not row:
            c.execute("INSERT INTO schema_version (version) VALUES (31)")
        conn.commit()
        conn.close()

async def load_all_data():
    global quizzes, saved_groups, users_data, banned_users, approved_users, system_data, group_sessions, active_polls, premium_members
    await init_db()
    async with db_lock:
        conn = sqlite3.connect(DB_FILE, timeout=20.0)
        c = conn.cursor()
        c.execute("PRAGMA journal_mode=WAL;")

        c.execute("SELECT * FROM users")
        for row in c.fetchall():
            users_data[row[0]] = json.loads(row[1])
        c.execute("SELECT * FROM quizzes")
        for row in c.fetchall():
            quizzes[row[0]] = json.loads(row[1])
        c.execute("SELECT * FROM groups")
        for row in c.fetchall():
            saved_groups[row[0]] = json.loads(row[1])
        c.execute("SELECT * FROM active_sessions")
        for row in c.fetchall():
            group_sessions[row[0]] = json.loads(row[1])
        c.execute("SELECT * FROM active_polls")
        for row in c.fetchall():
            active_polls[row[0]] = json.loads(row[1])
        c.execute("SELECT * FROM premium")
        for row in c.fetchall():
            premium_members[row[0]] = json.loads(row[1])

        c.execute("SELECT * FROM system")
        for row in c.fetchall():
            key = row[0]
            data = json.loads(row[1])
            if key == "banned":
                banned_users = data
            elif key == "approved":
                approved_users = data
            elif key == "system_data":
                system_data = data

        # ensure all keys exist
        defaults = {
            "quiz_days": [], "auto_schedules": [], "premium_required": True,
            "guest_access_enabled": True,
            "qr_file_id": None, "gemini_api_key": os.getenv("GEMINI_API_KEY", ""),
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
    "feat_question_tags": True,
    "feat_custom_marking": True,
    "feat_group_force": True,
            "gemini_api_keys": [],
            "daily_challenge_quiz_id": None,
            "quiz_of_day": None,
            "group_welcome_text": "🌿 Welcome! Start the bot in private for full features.",
            "channel_welcome_text": "📢 Thanks for joining!",
            "default_leaderboard_mode": "top10"
        }
        for k, v in defaults.items():
            if k not in system_data:
                system_data[k] = v
        # Keep Gemini key if we have a default and DB had None/empty
        env_key = os.getenv("GEMINI_API_KEY", "")
        if env_key:
            system_data["gemini_api_key"] = env_key
        elif not system_data.get("gemini_api_key"):
            system_data["gemini_api_key"] = defaults.get("gemini_api_key") or ""
        conn.close()

async def save_db_sync():
    global needs_save
    async with db_lock:
        try:
            conn = sqlite3.connect(DB_FILE, timeout=20.0)
            c = conn.cursor()
            c.execute("PRAGMA journal_mode=WAL;")
            c.execute("BEGIN TRANSACTION")

            for k, v in users_data.items():
                c.execute("INSERT OR REPLACE INTO users (uid, data) VALUES (?, ?)", (str(k), json.dumps(v)))
            for k, v in quizzes.items():
                c.execute("INSERT OR REPLACE INTO quizzes (quiz_id, data) VALUES (?, ?)", (str(k), json.dumps(v)))
            for k, v in saved_groups.items():
                c.execute("INSERT OR REPLACE INTO groups (gid, data) VALUES (?, ?)", (str(k), json.dumps(v)))
            for k, v in group_sessions.items():
                session_copy = v.copy()
                session_copy.pop("timer_task", None)
                c.execute("INSERT OR REPLACE INTO active_sessions (sid, data) VALUES (?, ?)", (str(k), json.dumps(session_copy)))
            for k, v in active_polls.items():
                c.execute("INSERT OR REPLACE INTO active_polls (poll_id, data) VALUES (?, ?)", (str(k), json.dumps(v)))
            for k, v in premium_members.items():
                c.execute("INSERT OR REPLACE INTO premium (uid, data) VALUES (?, ?)", (str(k), json.dumps(v)))

            c.execute("INSERT OR REPLACE INTO system (key, data) VALUES (?, ?)", ("banned", json.dumps(banned_users)))
            c.execute("INSERT OR REPLACE INTO system (key, data) VALUES (?, ?)", ("approved", json.dumps(approved_users)))
            c.execute("INSERT OR REPLACE INTO system (key, data) VALUES (?, ?)", ("system_data", json.dumps(system_data)))
            c.execute("COMMIT")
            conn.close()
        except Exception as e:
            logger.error(f"Database Save Error: {e}")

async def force_remove_session_db(sid):
    async with db_lock:
        try:
            conn = sqlite3.connect(DB_FILE, timeout=20.0)
            c = conn.cursor()
            c.execute("PRAGMA journal_mode=WAL;")
            c.execute("DELETE FROM active_sessions WHERE sid = ?", (str(sid),))
            conn.commit()
            conn.close()
        except Exception as e:
            logger.error(f"Force DB Remove Error: {e}")

async def auto_save_loop():
    global needs_save
    while True:
        try:
            await asyncio.sleep(15)
            if needs_save:
                await save_db_sync()
                needs_save = False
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

async def is_channel_member(context, user_id):
    try:
        member = await context.bot.get_chat_member(chat_id=CHANNEL_USERNAME, user_id=user_id)
        return member.status in ("member", "administrator", "creator")
    except Exception:
        return False

async def is_group_member(context, user_id):
    """Check membership in official quiz group."""
    try:
        member = await context.bot.get_chat_member(chat_id=GROUP_USERNAME, user_id=user_id)
        return member.status in ("member", "administrator", "creator")
    except Exception:
        return False

async def is_dual_member(context, user_id):
    """Both channel and quiz group required (v31 Dual Force Join)."""
    return await is_channel_member(context, user_id) and await is_group_member(context, user_id)

async def is_premium(uid):
    uid_str = str(uid)
    if uid_str not in premium_members:
        return False
    data = premium_members[uid_str]
    if data.get("status") != "active":
        return False
    # Auto-expire check (v31)
    exp = data.get("expires_at")
    if exp:
        try:
            exp_dt = datetime.datetime.fromisoformat(exp)
            if datetime.datetime.now(IST_TZ) > exp_dt:
                data["status"] = "expired"
                global needs_save
                needs_save = True
                return False
        except Exception:
            pass
    return True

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
            "soft_bans": {}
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
    return users_data[uid_str]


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
        # Always allow these even when guest access is OFF
        if text.startswith(("/start", "/invite", "/profile", "/privacy", "/deletedata", "/clear", "/guestaccess")):
            return
        st = creation.get(uid)
        if st and st.get("mode") == "wait_payment_screenshot":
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
                    f"Contact Admin: @{ADMIN_USERNAME}",
                    parse_mode="Markdown",
                )
            except Exception:
                pass
            raise ApplicationHandlerStop()

        
        # Dual Force Join (v31) – channel + quiz group
        if system_data.get("feat_channel_force", True) or system_data.get("feat_group_force", True):
            if not await is_dual_member(context, uid):
                # Allow membership verification callbacks
                if update.callback_query and (update.callback_query.data or "").startswith(("verify_join", "check_membership", "join_")):
                    return
                kb = InlineKeyboardMarkup([
                    [InlineKeyboardButton("📢 Join Channel", url=CHANNEL_LINK)],
                    [InlineKeyboardButton("🧠 Join Quiz Group", url=GROUP_LINK)],
                    [InlineKeyboardButton("✅ I have joined both – Verify", callback_data="verify_join")],
                ])
                msg = (
                    "🔒 *Dual Membership Required*\n\n"
                    "Join both:\n"
                    f"• Channel: {CHANNEL_USERNAME}\n"
                    f"• Quiz Group: {GROUP_USERNAME}\n\n"
                    "Then press *Verify*."
                )
                try:
                    if update.callback_query:
                        await update.callback_query.answer()
                        await update.callback_query.edit_message_text(msg, reply_markup=kb, parse_mode="Markdown")
                    elif update.message:
                        await update.message.reply_text(msg, reply_markup=kb, parse_mode="Markdown")
                except Exception:
                    pass
                raise ApplicationHandlerStop()

# Premium required path (when guest access is ON but premium_required)
        if update.callback_query:
            await update.callback_query.answer()
            await context.bot.send_message(
                update.effective_chat.id,
                "⚠️ Please join *Prime Membership* or contact Admin for full access.\n\nAdmin: @" + ADMIN_USERNAME,
                parse_mode="Markdown"
            )
            raise ApplicationHandlerStop()
        if update.message:
            await update.message.reply_text(
                "⚠️ Full features require *Prime Membership*.\nSend /start to see options or contact Admin @" + ADMIN_USERNAME,
                parse_mode="Markdown"
            )
            raise ApplicationHandlerStop()


def admin_only(func):
    """Restrict to ADMIN_ID + private chat only."""
    async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not update.effective_user or update.effective_user.id != ADMIN_ID:
            if update.effective_message:
                await update.effective_message.reply_text("❌ Admin only.")
            return
        if update.effective_chat and update.effective_chat.type != "private":
            await update.effective_message.reply_text("❌ This command works only in private chat.")
            return
        return await func(update, context)
    return wrapper


def get_prime_display_name(uid, fallback_name=""):
    """Return 'Name · Horticulture master prime ⭐' for active Prime members."""
    uid_str = str(uid)
    name = fallback_name or users_data.get(uid_str, {}).get("name", "User")
    if uid_str in premium_members and premium_members[uid_str].get("status") == "active":
        return f"{name} · {PRIME_IDENTITY}"
    return name

def track_msg(uid, msg_id):
    if uid not in bot_message_tracker:
        bot_message_tracker[uid] = deque(maxlen=100)
    bot_message_tracker[uid].append(msg_id)

# =========================================================
# ⚙️ UTILITIES
# =========================================================

TIMER_REGEX = re.compile(r"(?im)^(?:timer|time|duration)\s*[:\-]\s*(\d+)")
EXP_REGEX = re.compile(r"(?im)^(?:explanation|exp|solution)\s*[:\-]?\s*(.*)", re.DOTALL)
ANS_REGEX = re.compile(r"(?i)(?:\b|^\s*)(?:correct\s*answer|answer|ans|correct\s*option)\s*[:\-]?\s*[\(]?([a-e1-5])[\)]?(?:\s|$)")
TAG_REGEX = re.compile(r"(?im)^(?:tag|exam|year)\s*[:\-]\s*(.+)$")

# =========================================================
# 🏷 QUESTION TAGGING SYSTEM (v31 Full)
# =========================================================

def format_question_tag(tag):
    """Format tag for display: ✨ 🏷 ❰ ICAR 2020 ❱ ✨"""
    if not tag:
        return ""
    return f"✨ 🏷 ❰ {tag.strip()} ❱ ✨"

async def tag_question_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Interactive tagging entry point."""
    uid = update.effective_user.id
    if uid != ADMIN_ID and not await is_premium(uid):
        await update.effective_message.reply_text("❌ Tagging is available for Admin / Prime.")
        return
    creation[uid] = {"mode": "tag_select_quiz"}
    # Show user's quizzes
    user_quizzes = [(qid, q) for qid, q in quizzes.items() if str(q.get("owner")) == str(uid) or uid == ADMIN_ID]
    if not user_quizzes:
        await update.effective_message.reply_text("No quizzes found.")
        return
    buttons = [[InlineKeyboardButton(f"{q.get('title', qid)[:30]}", callback_data=f"tag_quiz|{qid}")] 
               for qid, q in user_quizzes[:20]]
    buttons.append([InlineKeyboardButton("🔙 Cancel", callback_data="main_menu")])
    await update.effective_message.reply_text("🏷 *Select quiz to tag questions:*", 
                                              parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(buttons))

async def handle_tagging_callback(query, data, uid, context):
    """Handle all tag_* callbacks."""
    global needs_save
    if data.startswith("tag_quiz|"):
        quiz_id = data.split("|", 1)[1]
        quiz = quizzes.get(quiz_id)
        if not quiz:
            await query.answer("Quiz not found", show_alert=True)
            return True
        buttons = [
            [InlineKeyboardButton("🏷 Tag Last Question", callback_data=f"tag_last|{quiz_id}")],
            [InlineKeyboardButton("🏷 Tag All Questions", callback_data=f"tag_all|{quiz_id}")],
            [InlineKeyboardButton("✏️ Edit Single Tag", callback_data=f"tag_edit|{quiz_id}")],
            [InlineKeyboardButton("📦 Bulk Tag Range", callback_data=f"tag_bulk|{quiz_id}")],
            [InlineKeyboardButton("🗑 Remove All Tags", callback_data=f"tag_clear|{quiz_id}")],
            [InlineKeyboardButton("🔙 Back", callback_data="main_menu")],
        ]
        await query.edit_message_text(
            f"🏷 *Tagging: {quiz.get('title', quiz_id)}*\n\nTotal questions: {len(quiz.get('questions', []))}",
            parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(buttons))
        return True

    if data.startswith("tag_last|"):
        quiz_id = data.split("|", 1)[1]
        creation[uid] = {"mode": "wait_tag_last", "qid": quiz_id}
        await query.edit_message_text("🏷 Send tag for **last question** (e.g. `ICAR 2020` or `ICAR JRF 2021`):",
                                      parse_mode="Markdown",
                                      reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Cancel", callback_data=f"tag_quiz|{quiz_id}")]]))
        return True

    if data.startswith("tag_all|"):
        quiz_id = data.split("|", 1)[1]
        creation[uid] = {"mode": "wait_tag_all", "qid": quiz_id}
        await query.edit_message_text("🏷 Send tag to apply to **ALL questions** (e.g. `ICAR 2020`):",
                                      parse_mode="Markdown",
                                      reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Cancel", callback_data=f"tag_quiz|{quiz_id}")]]))
        return True

    if data.startswith("tag_edit|"):
        quiz_id = data.split("|", 1)[1]
        creation[uid] = {"mode": "wait_tag_edit_num", "qid": quiz_id}
        await query.edit_message_text("✏️ Send question number to edit tag:",
                                      parse_mode="Markdown",
                                      reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Cancel", callback_data=f"tag_quiz|{quiz_id}")]]))
        return True

    if data.startswith("tag_bulk|"):
        quiz_id = data.split("|", 1)[1]
        creation[uid] = {"mode": "wait_tag_bulk", "qid": quiz_id}
        await query.edit_message_text(
            "📦 *Bulk Tag*\n\nSend in format:\n`1-10 ICAR 2020`\nor\n`5,7,9 NET 2022`",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Cancel", callback_data=f"tag_quiz|{quiz_id}")]]))
        return True

    if data.startswith("tag_clear|"):
        quiz_id = data.split("|", 1)[1]
        quiz = quizzes.get(quiz_id)
        if quiz:
            for q in quiz.get("questions", []):
                q["tag"] = None
            needs_save = True
            await query.answer("✅ All tags removed", show_alert=True)
            query.data = f"tag_quiz|{quiz_id}"
            return await handle_tagging_callback(query, query.data, uid, context)
        return True
    return False

def apply_tag_to_range(quiz, range_str, tag):
    """Apply tag to question range like 1-10 or 5,7,9"""
    questions = quiz.get("questions", [])
    indices = set()
    for part in range_str.replace(" ", "").split(","):
        if "-" in part:
            a, b = part.split("-", 1)
            try:
                start, end = int(a), int(b)
                indices.update(range(start-1, end))
            except:
                pass
        else:
            try:
                indices.add(int(part)-1)
            except:
                pass
    count = 0
    for i in indices:
        if 0 <= i < len(questions):
            questions[i]["tag"] = tag
            count += 1
    return count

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

def main_menu(uid=None, is_prem=False):
    """Full menu – buttons always visible on /start."""
    buttons = [
        [InlineKeyboardButton("📅 Daily Challenge", callback_data="daily_challenge"),
         InlineKeyboardButton("🎯 Practice Mode", callback_data="practice_mode")],
        [InlineKeyboardButton("♻️ Fix My Mistakes", callback_data="revision_pack"),
         InlineKeyboardButton("📉 Weak Topics", callback_data="weak_topics")],
        [InlineKeyboardButton("➕ Create Quiz", callback_data="newquiz"),
         InlineKeyboardButton("📚 My Quizzes", callback_data="myquizzes")],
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
        [InlineKeyboardButton("👤 Profile /stats", callback_data="show_profile")]
    ]
    if uid == ADMIN_ID:
        buttons.append([InlineKeyboardButton("🛠 Admin Control", callback_data="admin_control")])
        buttons.append([InlineKeyboardButton("🤖 AI Quiz (Gemini)", callback_data="ai_quiz_start"),
                        InlineKeyboardButton("📥 Pending Quizzes", callback_data="admin_pending_quizzes")])
        buttons.append([InlineKeyboardButton("📊 Group Health", callback_data="admin_group_health")])
    return InlineKeyboardMarkup(buttons)

def public_menu():
    """Guest menu – free features only."""
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📅 Daily Challenge (try)", callback_data="daily_challenge")],
        [InlineKeyboardButton("🏆 Global Rank", callback_data="show_rank")],
        [InlineKeyboardButton("🎁 Invite Friends", callback_data="show_invite")],
        [InlineKeyboardButton("⭐ Buy Prime 100★ / Packages", callback_data="stars_packages")],
        [InlineKeyboardButton("📢 Channel", url=CHANNEL_LINK),
         InlineKeyboardButton("💬 Group", url=GROUP_LINK)],
        [InlineKeyboardButton("👤 Admin @" + ADMIN_USERNAME, url=f"https://t.me/{ADMIN_USERNAME}")],
        [InlineKeyboardButton("🔒 Full menu needs Prime", callback_data="private_locked")],
        [InlineKeyboardButton("🏠 Main (if Prime)", callback_data="mainmenu")]
    ])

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
    return re.sub(r"\r\n?", "\n", text or "").strip()

def parse_question(block):
    block = normalize(block)
    if not block:
        return None
    custom_timer = None
    timer_match = TIMER_REGEX.search(block)
    if timer_match:
        custom_timer = int(timer_match.group(1))
        block = block[:timer_match.start()] + block[timer_match.end():]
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
        block = re.sub(r"(?i)(?:\b|^\s*)(?:correct\s*answer|answer|ans|correct\s*option)\s*[:\-]?\s*[\(]?[a-e1-5][\)]?(?:\s|$)", "", block).strip()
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
    if len(options) > 10:
        options = options[:10]
    if not question or len(options) < 2:
        return None
    if answer_idx == -1 or answer_idx >= len(options):
        answer_idx = 0
    result = {"question": question, "options": options, "correct": answer_idx, "explanation": explanation}
    if custom_timer:
        result["timer"] = custom_timer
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

    # Strategy 1: Q1. / Question 1 / Que. 1
    parts1 = re.split(r"(?im)^\s*(?:q|question|que)\.?\s*\d+\s*[\.\:\-\)]\s*", text)
    candidates.append(_parse_parts(parts1))

    # Strategy 2: numbered lines 1) 1. 1:
    parts2 = re.split(r"(?im)^\s*\d{1,3}\s*[\.\:\-\)]\s+", "\n" + text)
    candidates.append(_parse_parts(parts2))

    # Strategy 3: blank-line separated blocks
    parts3 = re.split(r"\n\s*\n+", text)
    if len(parts3) > 1:
        candidates.append(_parse_parts(parts3))

    # Strategy 4: "Answer:" count driven – split before each new option block start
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

    # Strategy 5: whole text as one (only if small)
    if len(text) < 2500:
        one = parse_question(text)
        if one:
            candidates.append([one])

    # Pick strategy that extracted the MOST valid questions
    best = []
    for cand in candidates:
        if len(cand) > len(best):
            best = cand

    # Deduplicate consecutive identical questions
    deduped = []
    seen = set()
    for q in best:
        key = (q["question"][:80].lower(), tuple(o[:40].lower() for o in q["options"][:4]))
        if key in seen:
            continue
        seen.add(key)
        deduped.append(q)

    return deduped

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
    if user.get("last_quiz_title"):
        text += (
            f"🕒 *LAST QUIZ DETAILS*\n"
            f"📚 *Topic:* {user.get('last_quiz_title')}\n"
            f"🏆 *Score:* {user.get('last_quiz_score', 0):g}\n"
            f"✅ *Correct:* {user.get('last_quiz_correct', 0)} | ❌ *Wrong:* {user.get('last_quiz_wrong', 0)}\n\n"
        )
    if next_tier > 0:
        text += f"🎯 *Need {next_tier:g} more XP to reach {next_name}!*"
    else:
        text += f"🌟 *You have reached the highest possible rank!*"

    try:
        msg = await update.effective_message.reply_text(text, parse_mode="Markdown")
        track_msg(update.effective_user.id, msg.message_id)
    except Exception as e:
        logger.error(f"Failed to send profile: {e}")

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
        "• Referral information (if any)\n\n"
        "We do **not** sell data. Group messages are never stored permanently.\n\n"
        "Commands:\n"
        "• /deletedata – Request permanent deletion of your data\n"
        "• /privacy – Show this message again\n\n"
        "For any concern contact Admin: @" + ADMIN_USERNAME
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
        "🌱 *Horticulture Master Prime* v30.0\n\n"
        "✅ Referral / Invite System\n✅ AI Quiz Creator (Admin)\n✅ MS Word Reports\n✅ Auto-Scheduler\n✅ Privacy Controls\n\n"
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
    if system_data.get("feat_channel_force", True) and uid != ADMIN_ID:
        is_member = await is_channel_member(context, uid)
        if not is_member:
            markup = InlineKeyboardMarkup([
                [InlineKeyboardButton("📢 Join Official Channel", url=CHANNEL_LINK)],
                [InlineKeyboardButton("✅ I Have Joined – Verify", callback_data="verify_channel")]
            ])
            await context.bot.send_message(
                update.effective_chat.id,
                "🌿 *Welcome to Horticulture Master Prime!*\n\n"
                "To continue, please join our official channel first.\n\n"
                "After joining, tap the button below to verify.",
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

    # Premium required flow
    if system_data.get("premium_required", True) and not (await is_premium(uid) or uid == ADMIN_ID or uid in approved_users):
        msg = (
            "⭐ *HORTICULTURE MASTER PRIME MEMBERSHIP*\n\n"
            "To unlock full features (Create Quiz, Live Quiz tools, Revision Mode, MS Word reports, AI tools etc.) "
            "you need to join *Prime Membership*.\n\n"
            "1️⃣ Make the payment using the QR below (or ask Admin for payment details).\n"
            "2️⃣ After payment, *send the payment screenshot* here.\n"
            "3️⃣ Admin will verify and activate your ⭐ *Prime Membership*.\n\n"
            "Once activated you will receive a confirmation message.\n\n"
            f"Contact Admin: @{ADMIN_USERNAME}"
        )
        await context.bot.send_message(update.effective_chat.id, msg, parse_mode="Markdown")
        if system_data.get("qr_file_id"):
            try:
                await context.bot.send_photo(
                    update.effective_chat.id,
                    photo=system_data["qr_file_id"],
                    caption="📲 *Scan & Pay – Then send the payment screenshot here.*",
                    parse_mode="Markdown"
                )
            except Exception:
                pass
        else:
            await context.bot.send_message(
                update.effective_chat.id,
                f"⚠️ Payment QR is not set yet. Please contact Admin @{ADMIN_USERNAME} for payment details.",
                parse_mode="Markdown"
            )
        name = clean_markdown_name(user.full_name or "Friend")
        await context.bot.send_message(
            update.effective_chat.id,
            f"👋 *Hello {name}!*\n\n"
            f"👇 *Free buttons for you* (tap any):\n"
            f"You get *1 free live quiz* in groups after joining the channel.\n"
            f"Full tools need *Horticulture Master Prime* ⭐",
            parse_mode="Markdown",
            reply_markup=public_menu()
        )
        creation[uid] = {"mode": "wait_payment_screenshot", "start_time": time.time()}
        return

    # Full access menu – personalized
    u = users_data.get(str(uid), {})
    name = clean_markdown_name(user.full_name or "Friend")
    coins = u.get("coins", 0)
    welcome = (
        f"🌱 *Welcome, {name}!*\n"
        f"*Horticulture Master Prime* v30.0\n\n"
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
                f"🟢 *Good News!*\n\nAdmin @{ADMIN_USERNAME} has activated your *⭐ Horticulture Master Prime Membership*.\n\nYou can now use all advanced features. Send /start to begin.",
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
    saved_groups[str(chat.id)] = {"title": chat.title or str(chat.id), "type": chat.type, "registered_by": user.id}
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

async def rank_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    if await is_banned(update.effective_user.id):
        return
    user = users_data.get(uid, {"xp": 0, "played": 0, "streak": 0, "coins": 0})
    lb = sorted(users_data.values(), key=lambda x: x.get("xp", 0), reverse=True)
    text = (
        f"🌍 *--- Horticulture Master Prime Leaderboard ---*\n\n"
        f"✨ Your XP: *{user.get('xp', 0):g}*\n"
        f"🪙 Coins: *{user.get('coins', 0)}*\n"
        f"📝 Played: *{user.get('played', 0)}*\n"
        f"🔥 Streak: *{user.get('streak', 0)}*\n\n"
        f"🏆 *TOP 10 PLAYERS*\n\n"
    )
    for i, p in enumerate(lb[:10], 1):
        medal = "🥇" if i == 1 else "🥈" if i == 2 else "🥉" if i == 3 else "🏅"
        p_title = get_user_rank_title(p.get('xp', 0))
        text += f"{medal} *{clean_markdown_name(p.get('name'))}*\n ↳ {p_title} | XP: `{p.get('xp', 0):g}` | 🔥 `{p.get('streak', 0)}`\n\n"
    target = update.callback_query.message if update.callback_query else update.effective_message
    if update.callback_query:
        await target.edit_text(text, parse_mode="Markdown")
    else:
        msg = await target.reply_text(text, parse_mode="Markdown")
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

def sync_parse_pdf(byte_array):
    if not HAS_PDF:
        return ""
    reader = PyPDF2.PdfReader(BytesIO(byte_array))
    file_text = ""
    for page in reader.pages:
        extracted = page.extract_text()
        if extracted:
            file_text += extracted + "\n"
    return file_text

def sync_parse_docx(byte_array):
    if not HAS_DOCX:
        return ""
    file_text = ""
    try:
        from docx.document import Document as _Document
        from docx.oxml.text.paragraph import CT_P
        from docx.oxml.table import CT_Tbl
        from docx.table import Table
        from docx.text.paragraph import Paragraph
        doc_file = docx.Document(BytesIO(byte_array))
        for child in doc_file.element.body:
            if isinstance(child, CT_P):
                file_text += Paragraph(child, doc_file).text + "\n"
            elif isinstance(child, CT_Tbl):
                table = Table(child, doc_file)
                for row in table.rows:
                    file_text += " | ".join([cell.text.replace("\n", " ").strip() for cell in row.cells]) + "\n"
                file_text += "\n"
    except Exception as e:
        logger.error(f"Advanced DOCX Parsing Error: {e}")
        doc_file = docx.Document(BytesIO(byte_array))
        file_text = "\n".join([para.text for para in doc_file.paragraphs])
    return file_text

async def finalize_quiz(uid, context, target_message):
    st = creation.get(uid)
    if not st:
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
    global needs_save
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

async def message_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global needs_save, system_data
    if not update.effective_user:
        return
    uid = update.effective_user.id
    if await is_banned(uid):
        return
    message = update.effective_message
    track_msg(uid, message.message_id)
    st = creation.get(uid)
    if not st:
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
        except Exception:
            await message.reply_text("❌ Invalid format. Send: USER_ID [mobile]")
        return

    # Admin Gemini key
    if st.get("mode") == "wait_gemini_key" and uid == ADMIN_ID:
        key = (message.text or "").strip()
        if len(key) < 10:
            await message.reply_text("❌ Invalid key. Please send a valid Gemini API key.")
            return
        system_data["gemini_api_key"] = key
        keys = system_data.get("gemini_api_keys") or []
        if key not in keys:
            keys.insert(0, key)
        system_data["gemini_api_keys"] = keys[:10]
        needs_save = True
        st["mode"] = "done"
        await message.reply_text(
            f"✅ Gemini API key saved (*{len(keys)}* key(s) in pool).\nYou can rotate if one fails.",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🤖 API Keys panel", callback_data="admin_gemini_keys")],
                [InlineKeyboardButton("🔙 Admin", callback_data="admin_control")]
            ])
        )
        return

    # Admin AI quiz generation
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
        count = min(50, max(1, int(message.text)))
        st["mode"] = "done"
        await message.reply_text(f"🤖 Generating {count} questions on *{st['ai_topic']}*... Please wait.", parse_mode="Markdown")
        await generate_ai_quiz(uid, st["ai_topic"], count, context, message.chat_id)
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

    # payment screenshot
    if st.get("mode") == "wait_payment_screenshot":
        if message.photo:
            try:
                caption = (
                    f"💳 *PAYMENT SCREENSHOT RECEIVED*\n\n"
                    f"👤 Name: {clean_markdown_name(update.effective_user.full_name)}\n"
                    f"🆔 ID: `{uid}`\n"
                    f"💬 Username: @{update.effective_user.username or 'No Username'}\n\n"
                    f"Please verify and use /approve {uid}"
                )
                await context.bot.send_photo(
                    ADMIN_ID,
                    photo=message.photo[-1].file_id,
                    caption=caption,
                    parse_mode="Markdown"
                )
                await message.reply_text(
                    "✅ *Screenshot received!*\n\nAdmin will verify your payment shortly.\nYou will get a confirmation message once activated. ⭐",
                    parse_mode="Markdown"
                )
            except Exception as e:
                logger.error(f"Screenshot forward error: {e}")
                await message.reply_text("❌ Failed to send screenshot to admin. Please try again later.")
            return
        else:
            await message.reply_text(
                "📸 Please send the *payment screenshot* (photo) so Admin can verify and activate your Prime Membership. ⭐",
                parse_mode="Markdown"
            )
            return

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
                    file_text = await asyncio.to_thread(sync_parse_docx, byte_array)
                elif filename.endswith('.pdf'):
                    if not HAS_PDF:
                        m = await message.reply_text("❌ PDF support missing. Run: pip install PyPDF2")
                        track_msg(uid, m.message_id)
                        return
                    file_text = await asyncio.to_thread(sync_parse_pdf, byte_array)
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
                if not qs:
                    tip = (
                        "❌ *No valid questions found.*\n\n"
                        "Format example:\n"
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
        if not text:
            return
        st["end_message"] = "" if text.lower() == "skip" else text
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
        if not text:
            return
        quiz = quizzes.get(st.get("qid"))
        if quiz:
            quiz["end_message"] = text if text.lower() != "skip" else ""
            needs_save = True
        st["mode"] = "done"
        m = await message.reply_text("✅ End Message updated!", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back", callback_data=f"editquiz|{st['qid']}")]]))
        track_msg(uid, m.message_id)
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
            f"✅ Editing *Question {idx + 1}*.\n\n📝 Send the completely new question text with options, answer, and explanation.",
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
        if not qs:
            m = await message.reply_text("❌ *Invalid format.* Make sure Answer and Options are clear.", parse_mode="Markdown")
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
            opts = [str(o).strip()[:100] for o in (original.get("options") or []) if str(o).strip()]
            if len(opts) < 2:
                continue
            if len(opts) > 10:
                opts = opts[:10]
            correct = int(original.get("correct", 0))
            if correct < 0 or correct >= len(opts):
                correct = 0
            q = {
                "question": str(original.get("question", "Question")).strip() or "Question",
                "options": opts,
                "correct": correct,
                "explanation": str(original.get("explanation") or "Correct Answer!")[:200],
            }
            if original.get("photo"):
                q["photo"] = original["photo"]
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

        qtext = str(q.get("question", "Question")).strip()
        # Telegram poll question max ~300 chars
        poll_question = f"Q{idx + 1}/{len(questions)}: {qtext}"
        needs_separate = (
            q.get("photo") or
            len(poll_question) > 280 or
            "\n" in qtext or
            len(qtext) > 180
        )
        if needs_separate:
            body = f"📝 *Q{idx + 1}/{len(questions)}*\n\n{qtext}"
            if q.get("photo"):
                try:
                    m1 = await context.bot.send_photo(
                        session["chat_id"], q["photo"],
                        caption=body[:1024], parse_mode="Markdown"
                    )
                    session.setdefault("sent_msgs", []).append(m1.message_id)
                except Exception:
                    try:
                        m1 = await context.bot.send_photo(
                            session["chat_id"], q["photo"],
                            caption=f"Q{idx + 1}/{len(questions)}\n\n{qtext}"[:1024]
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
                            session["chat_id"], f"Q{idx + 1}/{len(questions)}\n\n{qtext}"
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
        await asyncio.sleep(seconds + 0.5)
        session = group_sessions.get(sid)
        if not session or not session.get("running"):
            return
        await asyncio.sleep(3)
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
    # Everyone in group can play after joining channel (admin can turn channel force off)
    if system_data.get("feat_channel_force", True):
        if not await is_channel_member(context, uid):
            try:
                await context.bot.send_message(
                    uid,
                    f"⚠️ *To play Live Quiz, join our official channel first.*\n\n"
                    f"📢 {CHANNEL_LINK}\n\n"
                    f"After joining, answer again. Name appears in report only if you are a channel member.\n\n"
                    f"*Horticulture Master Prime* ⭐",
                    parse_mode="Markdown",
                    disable_web_page_preview=True
                )
            except Exception:
                pass
            return
    # Guest: 1 free live quiz then Prime (admin toggle feat_guest_one_free)
    if system_data.get("feat_guest_one_free", True):
        if uid != ADMIN_ID and not await is_premium(uid) and uid not in approved_users:
            u = ensure_user(uid, answer.user.full_name)
            if u.get("guest_live_played", 0) >= 1:
                try:
                    await context.bot.send_message(
                        uid,
                        f"⭐ *Free trial used!*\n\n"
                        f"You already played *1 free live quiz* as guest.\n"
                        f"Join *Horticulture Master Prime* ⭐ to keep playing.\n\n"
                        f"• *{STARS_PRIME_COST} Telegram Stars* → Buy Prime\n"
                        f"• Or contact Admin @{ADMIN_USERNAME}\n\n"
                        f"Send /start for options.",
                        parse_mode="Markdown"
                    )
                except Exception:
                    pass
                return
    info = active_polls.get(answer.poll_id)
    if not info:
        return
    sid = info["sid"]
    session = group_sessions.get(sid)
    if not session:
        return
    idx = info.get("index", session["index"])
    if idx >= len(session["questions"]):
        return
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
        "fast_count": 0, "answered": 0, "time_taken": 0.0
    })
    player["name"] = answer.user.full_name
    player["answered"] += 1
    time_spent = time.time() - session.get("question_start", time.time())
    player["time_taken"] += time_spent
    uid_str = str(uid)
    ensure_user(uid, answer.user.full_name)
    users_data[uid_str]["name"] = answer.user.full_name
    topic_stats = users_data[uid_str].setdefault("topic_stats", {})
    if quiz_subject not in topic_stats:
        topic_stats[quiz_subject] = {"correct": 0, "wrong": 0}
    selected = answer.option_ids[0] if answer.option_ids else -1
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

async def finish_group(sid, context):
    """End quiz + reward referrals + rich leaderboard + MS Word."""
    global needs_save, system_data
    session = group_sessions.pop(sid, None)
    if not session or not session.get("running"):
        return
    session["running"] = False
    needs_save = True
    await force_remove_session_db(sid)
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

        for uid, p in players.items():
            uid_str = str(uid)
            u_data = ensure_user(int(uid), p["name"])
            if u_data.get("last_month") != current_month:
                u_data["monthly_xp"] = 0
                u_data["monthly_played"] = 0
                u_data["last_month"] = current_month
            last_play = u_data.get("last_play_date", "")
            if last_play != today_ist:
                if len(valid_days) > 1:
                    prev_valid_day = valid_days[-2]
                else:
                    prev_valid_day = ""
                if last_play == prev_valid_day and prev_valid_day != "":
                    u_data["streak"] = u_data.get("streak", 0) + 1
                else:
                    u_data["streak"] = 1
                u_data["last_play_date"] = today_ist
            u_data["xp"] += p["score"]
            u_data["played"] += 1
            u_data["monthly_xp"] += p["score"]
            u_data["monthly_played"] += 1
            u_data["correct_answers"] = u_data.get("correct_answers", 0) + p["correct"]
            u_data["wrong_answers"] = u_data.get("wrong_answers", 0) + p["wrong"]
            u_data["fast_answers"] = u_data.get("fast_answers", 0) + p.get("fast_count", 0)
            u_data["last_quiz_title"] = quiz.get("title", "Unknown Quiz")
            u_data["last_quiz_score"] = p["score"]
            u_data["last_quiz_correct"] = p["correct"]
            u_data["last_quiz_wrong"] = p["wrong"]

            # Guest free live count (1 free then Prime)
            try:
                uid_int = int(uid)
            except Exception:
                uid_int = 0
            if system_data.get("feat_guest_one_free", True):
                if uid_int != ADMIN_ID and not (str(uid) in premium_members and premium_members[str(uid)].get("status") == "active"):
                    if uid_int not in approved_users:
                        prev = u_data.get("guest_live_played", 0)
                        u_data["guest_live_played"] = prev + 1
                        if prev == 0:
                            try:
                                await context.bot.send_message(
                                    uid_int,
                                    f"✅ *Free live quiz completed!*\n\n"
                                    f"Next live quizzes need *Horticulture Master Prime* ⭐\n"
                                    f"Pay *{STARS_PRIME_COST} Stars* or contact @{ADMIN_USERNAME}\n"
                                    f"Send /start",
                                    parse_mode="Markdown"
                                )
                            except Exception:
                                pass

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

        ranking = [{
            "uid": uid, "name": p["name"], "score": p["score"],
            "correct": p.get("correct", 0), "wrong": p.get("wrong", 0),
            "fast": p.get("fast_count", 0), "time": p.get("time_taken", 0.0)
        } for uid, p in players.items()]
        ranking.sort(key=lambda x: (-x["score"], x["time"]))

        # ---- DETAILED CHAT LEADERBOARD (with options) ----
        mode = system_data.get("default_leaderboard_mode", "top10")
        show_count = 10 if mode == "top10" else (20 if mode == "top20" else len(ranking))
        show_count = min(show_count, len(ranking))

        lines = [
            "🏁 *QUIZ FINISHED!*",
            "",
            f"✨🌿 *Horticulture Master Prime* ⭐✨",
            f"📚 *{escape_markdown(quiz.get('subject', 'Uncategorized'))}* - *{escape_markdown(quiz.get('topic', 'General'))}*",
            f"❓ Questions: *{len(session['questions'])}*",
            f"⏱ Timer: *{quiz.get('timer', 30)}s* | Marking: *+{quiz.get('mark_correct', 4):g} / {quiz.get('mark_wrong', -1):g}*",
            f"👥 Participants: *{len(ranking)}*",
            "",
            f"🏆 *LEADERBOARD (Top {show_count})*",
            ""
        ]
        for rank, p in enumerate(ranking[:show_count], 1):
            medal = "🥇" if rank == 1 else "🥈" if rank == 2 else "🥉" if rank == 3 else f"{rank}."
            star = ""
            try:
                pud = users_data.get(str(p["uid"]), {})
                if pud.get("stars_prime") or (str(p["uid"]) in premium_members and premium_members[str(p["uid"])].get("status") == "active"):
                    star = " ⭐"
            except Exception:
                pass
            lines.append(
                f"{medal} {clean_markdown_name(p['name'])}{star} — *{p['score']:g} pts*\n"
                f"   ✅{p['correct']} ❌{p['wrong']} ⚡{p['fast']} ⏱{format_time(p['time'])}"
            )
        lines.append("")
        lines.append("📄 Full detailed report (with all participants, marking, times) is in the MS Word file below.")
        lines.append("")
        lines.append("✨ *Horticulture Master Prime* ⭐")
        lines.append("_Conducted by Horticulture Master Team_")

        await send_with_retry(context, session["chat_id"], text="\n".join(lines), parse_mode="Markdown")

        # buttons for more views
        if len(ranking) > 10:
            kb = InlineKeyboardMarkup([
                [
                    InlineKeyboardButton("Top 10", callback_data=f"lbview|{sid}|10"),
                    InlineKeyboardButton("Top 20", callback_data=f"lbview|{sid}|20"),
                    InlineKeyboardButton("All", callback_data=f"lbview|{sid}|all")
                ]
            ])
            # store ranking temporarily is hard; just inform
            await context.bot.send_message(
                session["chat_id"],
                "Want different ranking view? (Admin can change default in Admin Control)",
                reply_markup=kb
            )

    except Exception as e:
        logger.error(f"Error during finish_group calculations: {e}")

    # MS Word report
    if system_data.get("feat_ms_word_reports", True):
        try:
            await create_word_report(session, quiz, ranking, context)
        except Exception as e:
            logger.error(f"Failed to call create_word_report: {e}")

    try:
        end_msg = quiz.get("end_message", "")
        if end_msg:
            await send_with_retry(context, session["chat_id"], text=end_msg, parse_mode="Markdown")
        auto_del_val = quiz.get("auto_delete", 0)
        delay_secs = int(auto_del_val) if isinstance(auto_del_val, (int, float, str)) and str(auto_del_val).isdigit() else 0
        if delay_secs > 0:
            asyncio.create_task(delayed_delete_task(session["chat_id"], session.get("sent_msgs", []), delay_secs, context))
    except Exception as e:
        logger.error(f"Error during final cleanup: {e}")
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

def sync_create_word_report(quiz, session_questions, ranking):
    try:
        from docx import Document
        from docx.shared import Inches, Pt, RGBColor
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        from docx.enum.table import WD_TABLE_ALIGNMENT
    except ImportError:
        return None
    try:
        doc = Document()
        try:
            section = doc.sections[0]
            header = section.header
            header_para = header.paragraphs[0]
            header_para.text = "© Horticulture Master Prime\t\t"
            header_para.style.font.color.rgb = RGBColor(0, 100, 0)
            header_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        except Exception:
            pass

        logo_file = next((f for f in ["1786547079689.png", "1000103378.jpg", "1000103378.png", "logo.jpg", "logo.png"] if os.path.exists(f)), None)
        stamp_file = next((f for f in ["1000103482_2.jpg", "IMG_20260813_141208.jpg", "1000103482.jpg", "IMG_20260812_202720.jpg", "1000103374.jpg", "seal.jpg", "seal.png"] if os.path.exists(f)), None)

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
        run_title = p_title.add_run("Horticulture Master Prime ⭐\n")
        run_title.font.size = Pt(28)
        run_title.font.bold = True
        run_title.font.color.rgb = RGBColor(0, 100, 0)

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

        meta_table = doc.add_table(rows=6, cols=4)
        meta_table.alignment = WD_TABLE_ALIGNMENT.CENTER
        current_date = datetime.datetime.now(IST_TZ).strftime("%d %b %Y")
        current_time = datetime.datetime.now(IST_TZ).strftime("%I:%M %p")
        m_data = [
            ("Category", quiz.get("subject", "Uncategorized"), "Topic", quiz.get("topic", "General")),
            ("Total Questions", str(len(session_questions)), "Quiz Mode", "Live Quiz"),
            ("Timer / Q", f"{quiz.get('timer', 30)} Seconds", "Date", current_date),
            ("Time", current_time, "Marking Correct", f"+{quiz.get('mark_correct', 4):g}"),
            ("Marking Wrong", f"{quiz.get('mark_wrong', -1):g}", "Speed Bonus", f"≤ {SPEED_BONUS_TIME}s"),
            ("Participants", str(len(ranking)), "", "")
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

        doc.add_paragraph()
        footer_table = doc.add_table(rows=1, cols=3)
        footer_table.alignment = WD_TABLE_ALIGNMENT.CENTER
        cell_sum = footer_table.rows[0].cells[0]
        set_cell_background(cell_sum, "F0F5F1")
        p_sum = cell_sum.paragraphs[0]
        p_sum.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_sum.add_run("SUMMARY").bold = True
        highest_score = max([p["score"] for p in ranking]) if ranking else 0
        avg_score = sum([p["score"] for p in ranking]) / len(ranking) if ranking else 0
        sum_p = cell_sum.add_paragraph(f"\nTotal Participants: {len(ranking)}\nTotal Questions: {total_questions}\nHighest Score: {highest_score}\nAverage Score: {avg_score:.2f}")
        for r in sum_p.runs:
            r.font.color.rgb = RGBColor(0, 0, 0)

        cell_sig = footer_table.rows[0].cells[1]
        cell_sig.vertical_alignment = 1
        p_seal = cell_sig.add_paragraph()
        p_seal.alignment = WD_ALIGN_PARAGRAPH.CENTER
        if stamp_file:
            try:
                r_stamp = p_seal.add_run()
                r_stamp.add_picture(stamp_file, width=Inches(1.5))
                p_seal.add_run("\n")
            except Exception:
                pass
        run_cond = p_seal.add_run("Conducted by\n")
        run_cond.font.size = Pt(12)
        run_team = p_seal.add_run("Horticulture Master Team")
        run_team.font.size = Pt(11)
        run_team.font.bold = True
        run_team.font.color.rgb = RGBColor(0, 100, 0)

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
        p2 = doc.add_paragraph()
        p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
        if logo_file:
            try:
                r_logo2 = p2.add_run()
                r_logo2.add_picture(logo_file, width=Inches(2.0))
                p2.add_run("\n")
            except Exception:
                pass
        r2 = p2.add_run("JOIN OUR OFFICIAL PLATFORMS\n\n")
        r2.font.size = Pt(18)
        r2.font.bold = True
        r2.font.color.rgb = RGBColor(0, 100, 0)

        def add_link_section(title, desc, url):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            r = p.add_run(f"{title}\n")
            r.font.bold = True
            r.font.size = Pt(13)
            r_desc = p.add_run(f"{desc}\n")
            add_hyperlink(p, url, url)
            p.add_run("\n")

        add_link_section("🌐 Google Sites:", "Visit our study materials", GOOGLE_SITES)
        add_link_section("📢 Telegram Channel:", "Join Horticulture Master Channel", CHANNEL_LINK)
        add_link_section("💬 Telegram Group:", "Join Quiz Group", GROUP_LINK)
        add_link_section("🟢 WhatsApp Group:", "Join WhatsApp Community", WHATSAPP_LINK)
        add_link_section("👤 Contact Admin:", f"@{ADMIN_USERNAME}", f"https://t.me/{ADMIN_USERNAME}")

        output = BytesIO()
        doc.save(output)
        output.seek(0)
        return output
    except Exception as e:
        logger.error(f"Sync Docx Gen error: {e}")
        return None

async def create_word_report(session, quiz, ranking, context):
    output = await asyncio.to_thread(sync_create_word_report, quiz, session["questions"], ranking)
    if not output:
        try:
            await context.bot.send_message(session["chat_id"], "⚠️ MS Word report could not be generated (python-docx missing?).")
        except Exception:
            pass
        return
    topic_clean = re.sub(r'\W+', '_', quiz.get("topic", "Report"))[:20]
    filename = f"HM_Prime_{topic_clean}.docx"
    output.name = filename
    await send_with_retry(
        context,
        session["chat_id"],
        document=output,
        filename=filename,
        caption=(
            f"📄 *Horticulture Master Prime — Full Report*\n\n"
            f"👥 Participants: {len(ranking)}\n"
            f"🏆 Complete Leaderboard + Marking + Time included\n\n"
            f"Conducted by *Horticulture Master Team*"
        ),
        parse_mode="Markdown",
        read_timeout=600, write_timeout=600, connect_timeout=120
    )

def watermark_pil_image(img_bytes):
    try:
        img = Image.open(BytesIO(img_bytes)).convert("RGBA")
        txt = Image.new('RGBA', img.size, (255, 255, 255, 0))
        draw = ImageDraw.Draw(txt)
        w, h = img.size
        text = "© Horticulture Master Prime ⭐"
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
        try:
            section = doc.sections[0]
            header = section.header
            header_para = header.paragraphs[0]
            header_para.text = "© Horticulture Master Prime\t\t"
            header_para.style.font.color.rgb = RGBColor(0, 100, 0)
            header_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        except Exception:
            pass
        logo_file = next((f for f in ["1786547079689.png", "1000103378.jpg", "1000103378.png", "logo.jpg", "logo.png"] if os.path.exists(f)), None)
        if logo_file:
            p_logo = doc.add_paragraph()
            p_logo.alignment = WD_ALIGN_PARAGRAPH.CENTER
            r_logo = p_logo.add_run()
            r_logo.add_picture(logo_file, width=Inches(2.0))
        p_title = doc.add_paragraph()
        p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run_title = p_title.add_run("Horticulture Master Prime ⭐\n")
        run_title.font.size = Pt(24)
        run_title.font.bold = True
        run_title.font.color.rgb = RGBColor(0, 100, 0)
        doc.add_paragraph(f"Category: {quiz.get('subject', 'General')}")
        doc.add_paragraph(f"Topic: {quiz.get('topic', 'Quiz')}")
        doc.add_paragraph(f"Total Questions: {len(quiz['questions'])}\n")
        for idx, q in enumerate(quiz['questions']):
            p_q = doc.add_paragraph()
            r_q = p_q.add_run(f"Q{idx + 1}. {q['question']}")
            r_q.font.bold = True
            if q.get('photo') and q['photo'] in downloaded_photos:
                try:
                    img_bytes = downloaded_photos[q['photo']]
                    wm_img_bytes = watermark_pil_image(img_bytes)
                    doc.add_picture(BytesIO(wm_img_bytes), width=Inches(3.5))
                except Exception as e:
                    logger.error(f"Failed to embed photo: {e}")
            for opt_idx, opt in enumerate(q['options']):
                p_opt = doc.add_paragraph(f"   {chr(65 + opt_idx)}) {opt}")
                if opt_idx == q['correct']:
                    p_opt.runs[0].font.bold = True
                    p_opt.runs[0].font.color.rgb = RGBColor(0, 128, 0)
            exp = q.get('explanation', '')
            if exp and exp != "No explanation provided.":
                p_exp = doc.add_paragraph()
                r_exp = p_exp.add_run(f"Explanation: {exp}")
                r_exp.font.italic = True
                r_exp.font.color.rgb = RGBColor(100, 100, 100)
            doc.add_paragraph()
        output = BytesIO()
        doc.save(output)
        output.seek(0)
        return output
    except Exception as e:
        logger.error(f"Sync Docx Gen error: {e}")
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

# =========================================================
# AI QUIZ CREATOR (Gemini – Admin only)
# =========================================================

async def generate_ai_quiz(uid, topic, count, context, chat_id):
    """Generate quiz with Gemini + light progress animation."""
    global needs_save
    if not HAS_GEMINI:
        await context.bot.send_message(chat_id, "❌ `google-generativeai` library not installed on server.\nRun: `pip install google-generativeai`")
        return
    key = system_data.get("gemini_api_key")
    if not key:
        await context.bot.send_message(chat_id, "❌ Gemini API key not set. Go to Admin Control → Set Gemini Key.")
        return

    # Light animation frames
    anim = await context.bot.send_message(chat_id, "🤖 *Connecting to Gemini AI...*", parse_mode="Markdown")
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
        genai.configure(api_key=key)
        # Prefer faster flash model; fall back gracefully
        model_name = "gemini-1.5-flash"
        try:
            model = genai.GenerativeModel(model_name)
        except Exception:
            model = genai.GenerativeModel("gemini-pro")

        prompt = (
            f"Generate exactly {count} high-quality multiple-choice questions for Indian agriculture / horticulture competitive exams "
            f"(ICAR, state agriculture exams) on the topic: '{topic}'.\n\n"
            "For EACH question use this EXACT format:\n"
            "Q1. <question text>\n"
            "A) option1\n"
            "B) option2\n"
            "C) option3\n"
            "D) option4\n"
            "Correct Answer: A\n"
            "Explanation: <short explanation>\n\n"
            "Do not add any other text. Make questions realistic and useful for students."
        )

        try:
            await context.bot.edit_message_text(
                chat_id=chat_id, message_id=anim.message_id,
                text="⚡ *Generating questions with AI...*\nPlease wait a few seconds.",
                parse_mode="Markdown"
            )
        except Exception:
            pass

        response = await asyncio.to_thread(model.generate_content, prompt)
        text = (response.text or "").strip()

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

        quiz_id = f"ai_{uid}_{int(time.time() * 1000)}"
        quizzes[quiz_id] = {
            "quiz_id": quiz_id,
            "subject": f"AI Generated – {topic[:40]}",
            "topic": topic[:60],
            "title": f"AI – {topic[:40]}",
            "questions": qs[:count],
            "timer": 30,
            "mark_correct": 4,
            "mark_wrong": -1,
            "shuffle": "none",
            "mode": "live",
            "auto_delete": 0,
            "schedule_time": "Off",
            "end_message": "",
            "owner": uid,
            "created": time.time(),
            "leaderboard": [],
            "ai_generated": True
        }
        needs_save = True

        try:
            await context.bot.edit_message_text(
                chat_id=chat_id, message_id=anim.message_id,
                text=(
                    f"✅ *AI Quiz Created Successfully!*\n\n"
                    f"📚 Topic: *{escape_markdown(topic)}*\n"
                    f"❓ Questions: *{len(qs[:count])}*\n\n"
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
                f"✅ *AI Quiz Created!*\n\n📚 Topic: {topic}\n❓ Questions: {len(qs[:count])}",
                parse_mode="Markdown",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("⚙️ Edit This Quiz", callback_data=f"editquiz|{quiz_id}")],
                    [InlineKeyboardButton("📚 My Quizzes", callback_data="myquizzes")]
                ])
            )
    except Exception as e:
        logger.error(f"Gemini error: {e}")
        # try next backup key once
        keys = system_data.get("gemini_api_keys") or []
        rotated = False
        if len(keys) > 1:
            keys = keys[1:] + keys[:1]
            system_data["gemini_api_keys"] = keys
            system_data["gemini_api_key"] = keys[0]
            needs_save = True
            rotated = True
        try:
            msg = f"❌ *AI generation failed*\n\n`{str(e)[:180]}`\n\n"
            if rotated:
                msg += "🔄 Rotated to next backup key — try AI Quiz again.\n"
            msg += "Admin can paste a new key in chat (Admin → Gemini API Keys)."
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
    for idx, q in enumerate(questions):
        if not session["running"]:
            break
        poll_question = f"Q{idx + 1}/{len(questions)}: {q['question']}"
        needs_separate_msg = q.get("photo") or len(poll_question) > 250 or '\n' in q['question'] or len(q['question']) > 200
        if needs_separate_msg:
            if q.get("photo"):
                try:
                    m1 = await context.bot.send_photo(chat_id, q["photo"], caption=f"📝 *Q{idx + 1}/{len(questions)}*\n\n{escape_markdown(q['question'])[:1000]}", parse_mode="Markdown")
                    session["sent_msgs"].append(m1.message_id)
                except Exception:
                    pass
            else:
                m1 = await context.bot.send_message(chat_id, f"📝 *Q{idx + 1}/{len(questions)}*\n\n{escape_markdown(q['question'])}", parse_mode="Markdown")
                session["sent_msgs"].append(m1.message_id)
            poll_question = f"Q{idx + 1}/{len(questions)}: Select correct option."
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
            needs_save = True
        except Exception:
            pass
        await asyncio.sleep(2)
    await asyncio.sleep(5)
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
    mine.reverse()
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

async def callback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global needs_save, system_data
    query = update.callback_query
    await query.answer()
    uid = query.from_user.id
    if await is_banned(uid):
        return
    data = query.data or ""

    if data == "mainmenu":
        is_prem = await is_premium(uid) or uid == ADMIN_ID
        await query.edit_message_text(
            "🌱 *Horticulture Master Prime* v30.0\n\n👇 Select an option:",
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
            # list user quizzes
            mine = [(qid, q) for qid, q in quizzes.items() if str(q.get("owner")) == str(uid) or uid == ADMIN_ID]
            if not mine:
                await query.edit_message_text("🎯 No quizzes yet. Create one first.", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙", callback_data="mainmenu")]]))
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
        # send first 3 questions as text practice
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
            f"Tap below to pay *100★* (1 month). For other packs contact @{ADMIN_USERNAME}.",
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
        if uid != ADMIN_ID:
            return
        keys = system_data.get("gemini_api_keys") or []
        cur = system_data.get("gemini_api_key") or ""
        text = (
            f"🤖 *Gemini API Keys*\n\n"
            f"Active: `{(cur[:12]+'…') if cur else 'None'}`\n"
            f"Backup keys stored: *{len(keys)}*\n\n"
            f"Send a new key anytime — it becomes active.\n"
            f"If one fails, use *Rotate Key*."
        )
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("➕ Add / Replace Key", callback_data="admin_set_gemini")],
            [InlineKeyboardButton("🔄 Rotate to next backup", callback_data="admin_rotate_gemini")],
            [InlineKeyboardButton("📦 Install guide (pip)", callback_data="admin_pip_guide")],
            [InlineKeyboardButton("🔙 Admin", callback_data="admin_control")]
        ]))
        return

    if data == "admin_rotate_gemini":
        if uid != ADMIN_ID:
            return
        keys = list(system_data.get("gemini_api_keys") or [])
        cur = system_data.get("gemini_api_key")
        if cur and cur not in keys:
            keys.append(cur)
        if len(keys) < 2:
            await query.answer("Add at least 2 keys first.", show_alert=True)
            return
        # rotate
        keys = keys[1:] + keys[:1]
        system_data["gemini_api_keys"] = keys
        system_data["gemini_api_key"] = keys[0]
        needs_save = True
        await query.answer("Rotated to next key.", show_alert=True)
        query.data = "admin_gemini_keys"
        await callback_handler(update, context)
        return

    if data == "admin_pip_guide":
        if uid != ADMIN_ID:
            return
        await query.edit_message_text(
            "📦 *Server install commands*\n\n"
            "```\n"
            "pip install google-generativeai\n"
            "pip install python-telegram-bot==21.6\n"
            "pip install python-docx PyPDF2 pytesseract pillow\n"
            "```\n"
            "On PythonAnywhere: open *Bash* console, run the lines, then restart the bot.\n"
            "Gemini key: paste in chat via Admin → Gemini API Keys.",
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
                f"If invoice fails, contact Admin @{ADMIN_USERNAME} and pay via QR / other method.\n"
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
            "🌱 *Horticulture Master Prime* v30.0\n\n👇 Select an option:",
            parse_mode="Markdown", reply_markup=main_menu(uid)
        )
        track_msg(uid, msg.message_id)
        return

    if data == "verify_channel":
        if await is_channel_member(context, uid):
            await query.edit_message_text("✅ Channel membership verified! Sending menu...")
            # re-trigger start logic without deep link
            context.args = []
            await start(update, context)
        else:
            await query.answer("You still haven't joined the channel. Please join and try again.", show_alert=True)
        return

    if data == "show_invite":
        await invite_cmd(update, context)
        return

    # ==================== ADMIN CONTROL ====================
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
            f"🤖 Gemini Key: *{'Set' if system_data.get('gemini_api_key') else 'Not set'}*\n\n"
            f"Select an option:"
        )
        buttons = [
            [InlineKeyboardButton("➕ Add Premium", callback_data="admin_add_prem"),
             InlineKeyboardButton("➖ Remove Premium", callback_data="admin_rem_prem")],
            [InlineKeyboardButton("📋 Premium List", callback_data="admin_list_prem")],
            [InlineKeyboardButton("📷 Set / Update Payment QR", callback_data="admin_set_qr")],
            [InlineKeyboardButton(f"🔄 Toggle Premium ({prem_status})", callback_data="admin_toggle_prem")],
            [InlineKeyboardButton("⚙️ Feature Toggles", callback_data="admin_features")],
            [InlineKeyboardButton("🤖 Gemini API Keys / Install", callback_data="admin_gemini_keys")],
            [InlineKeyboardButton("➕ Paste new Gemini Key", callback_data="admin_set_gemini")],
            [InlineKeyboardButton("📝 Set Group Welcome", callback_data="admin_set_gwelcome")],
            [InlineKeyboardButton("📝 Set Channel Welcome", callback_data="admin_set_cwelcome")],
            [InlineKeyboardButton("🏆 Default Leaderboard Mode", callback_data="admin_lb_mode")],
            [InlineKeyboardButton("📊 Full Stats", callback_data="admin_full_stats")],
            [InlineKeyboardButton("📢 Active Groups / Channels", callback_data="admin_active_groups")],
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
            ("feat_guest_one_free", "Guest 1 free live → Prime"),
            ("feat_extend_time", "Extend time (coins)"),
            ("feat_speed_bonus", "Speed bonus"),
            ("feat_ms_word_reports", "MS Word reports"),
            ("feat_auto_scheduler", "Auto scheduler"),
            ("feat_broadcast", "Broadcast to groups"),
            ("feat_share_groups", "Share quiz → Groups"),
            ("feat_share_channel", "Forward → Channel"),
            ("feat_create_quiz", "Create quiz"),
            ("feat_ai_quiz", "AI Quiz (Gemini)"),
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
        creation[uid] = {"mode": "wait_gemini_key"}
        await query.edit_message_text(
            "🤖 *Set Gemini API Key*\n\nSend your Google AI Studio / Gemini API key now.\nIt will be stored only on the server and used only by you.",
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
        await query.edit_message_text("🏆 *Default Leaderboard Mode after quiz ends:*", parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(buttons))
        return

    if data.startswith("set_lb|"):
        if uid != ADMIN_ID:
            return
        mode = data.split("|")[1]
        system_data["default_leaderboard_mode"] = mode
        needs_save = True
        await query.edit_message_text(f"✅ Default leaderboard set to *{mode}*.", parse_mode="Markdown",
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

    if data == "admin_active_groups":
        if uid != ADMIN_ID:
            return
        text = "📢 *ACTIVE REGISTERED GROUPS / CHANNELS*\n\n"
        if not saved_groups:
            text += "None yet. Users can /register in groups."
        else:
            for i, (gid, info) in enumerate(saved_groups.items(), 1):
                text += f"{i}. {escape_markdown(info.get('title', gid))}\n   🆔 `{gid}`\n"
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

    # AI Quiz start
    if data == "ai_quiz_start":
        if uid != ADMIN_ID:
            return
        if not system_data.get("feat_ai_quiz", True):
            await query.answer("AI Quiz feature is disabled.", show_alert=True)
            return
        creation[uid] = {"mode": "wait_ai_topic"}
        await query.edit_message_text(
            "🤖 *AI Quiz Creator (Gemini)*\n\nSend the topic (e.g. Vegetable Breeding, Fruit Science, Plant Pathology):",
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
        # Show questions preview + options to continue
        qlist = ""
        for i, q in enumerate(st["questions"][:15], 1):
            qlist += f"{i}. {q['question'][:60]}{'...' if len(q['question'])>60 else ''}\n"
        if len(st["questions"]) > 15:
            qlist += f"... +{len(st['questions'])-15} more\n"
        await query.edit_message_text(
            f"✅ *{len(st['questions'])} Questions Ready*\n\n{qlist}\n"
            f"You can still *Add More* or continue.\n\n"
            f"📊 Select *Difficulty Level* for this quiz:",
            parse_mode="Markdown",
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
                f"Once @{ADMIN_USERNAME} approves it, you can run it in groups.",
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
            f"🔐 Status: *{appr_txt}*\n"
        )
        if quiz.get("ai_generated"):
            text += "\n🤖 *AI Generated Quiz*"
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(buttons))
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
            [InlineKeyboardButton("✏️ Category", callback_data=f"eq_menu_sub|{quiz_id}"), InlineKeyboardButton("✏️ Topic", callback_data=f"eq_menu_top|{quiz_id}")],
            [InlineKeyboardButton("⏱️ Timer", callback_data=f"eq_menu_timer|{quiz_id}"), InlineKeyboardButton("📊 Marking", callback_data=f"eq_menu_mark|{quiz_id}")],
            [InlineKeyboardButton("🔀 Shuffle", callback_data=f"eq_menu_shuf|{quiz_id}"), InlineKeyboardButton("🔄 Mode", callback_data=f"eq_menu_mode|{quiz_id}")],
            [InlineKeyboardButton("🕤 Schedule", callback_data=f"eq_menu_sch|{quiz_id}"), InlineKeyboardButton("🗑️ Auto-Delete", callback_data=f"eq_menu_autodel|{quiz_id}")],
            [InlineKeyboardButton("🏁 End Message", callback_data=f"eq_menu_end|{quiz_id}")],
            [InlineKeyboardButton("📄 MS Word Report", callback_data=f"eq_dl_word|{quiz_id}")],
            [InlineKeyboardButton("🔙 Back to Quiz", callback_data=f"quizview|{quiz_id}")]
        ]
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
            f"🗑️ Auto-Delete: {auto_del_str}",
            parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(buttons)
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

    if data.startswith("eq_dl_word|"):
        quiz_id = data.split("|", 1)[1]
        quiz = quizzes.get(quiz_id)
        if quiz:
            asyncio.create_task(generate_word_doc(quiz, context, query.message.chat_id))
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
            "⚡ *Send questions (or upload file).* They will be added to this quiz.",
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
    """When bot is added / removed from a group or channel."""
    result: ChatMemberUpdated = update.my_chat_member
    if not result:
        return
    chat = result.chat
    old = result.old_chat_member
    new = result.new_chat_member
    # Bot was added
    if new.status in (ChatMember.MEMBER, ChatMember.ADMINISTRATOR) and old.status in (ChatMember.LEFT, ChatMember.BANNED):
        try:
            await context.bot.send_message(
                ADMIN_ID,
                f"🔔 *BOT ADDED TO {'CHANNEL' if chat.type == 'channel' else 'GROUP'}*\n\n"
                f"📢 Title: {escape_markdown(chat.title or 'Unknown')}\n"
                f"🆔 Chat ID: `{chat.id}`\n"
                f"👤 Type: {chat.type}\n"
                f"👤 Added by: {result.from_user.full_name} (`{result.from_user.id}`)",
                parse_mode="Markdown"
            )
        except Exception:
            pass
        # Optional welcome
        if system_data.get("feat_group_welcome", True) and chat.type in ("group", "supergroup"):
            try:
                await context.bot.send_message(chat.id, system_data.get("group_welcome_text", "Welcome!"))
            except Exception:
                pass
        if chat.type == "channel" and system_data.get("channel_welcome_text"):
            try:
                await context.bot.send_message(chat.id, system_data["channel_welcome_text"])
            except Exception:
                pass
    # Bot was removed
    elif new.status in (ChatMember.LEFT, ChatMember.BANNED) and old.status in (ChatMember.MEMBER, ChatMember.ADMINISTRATOR):
        try:
            await context.bot.send_message(
                ADMIN_ID,
                f"⚠️ *BOT REMOVED FROM {'CHANNEL' if chat.type == 'channel' else 'GROUP'}*\n\n"
                f"📢 {escape_markdown(chat.title or 'Unknown')}\n🆔 `{chat.id}`",
                parse_mode="Markdown"
            )
        except Exception:
            pass

# =========================================================
# SCHEDULER
# =========================================================

async def schedule_checker(app: Application):
    while True:
        await asyncio.sleep(20)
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

# =========================================================
# 🏆 ACHIEVEMENT SYSTEM + WEEKLY CHAMPIONSHIP (v31)
# =========================================================

ACHIEVEMENTS = {
    "first_quiz": {"title": "🌱 First Steps", "desc": "Complete your first quiz", "xp": 20},
    "perfect_10": {"title": "🎯 Sharpshooter", "desc": "10 correct answers in a row", "xp": 50},
    "quiz_master_50": {"title": "📚 Quiz Master", "desc": "Play 50 quizzes", "xp": 100},
    "accuracy_90": {"title": "🧠 Brainiac", "desc": "90%+ accuracy in a 20+ question quiz", "xp": 80},
    "referral_5": {"title": "🤝 Connector", "desc": "Refer 5 friends", "xp": 60},
    "streak_7": {"title": "🔥 Week Warrior", "desc": "7-day play streak", "xp": 70},
    "prime_member": {"title": "⭐ Prime Elite", "desc": "Become Horticulture master prime", "xp": 30},
}

def check_and_award_achievements(uid):
    global needs_save
    u = users_data.get(str(uid), {})
    if "achievements" not in u:
        u["achievements"] = []
    awarded = []
    owned = set(u["achievements"])
    def award(key):
        if key not in owned and key in ACHIEVEMENTS:
            u["achievements"].append(key)
            u["xp"] = u.get("xp", 0) + ACHIEVEMENTS[key]["xp"]
            awarded.append(key)
    if u.get("played", 0) >= 1: award("first_quiz")
    if u.get("played", 0) >= 50: award("quiz_master_50")
    if u.get("referrals_count", 0) >= 5: award("referral_5")
    if u.get("streak", 0) >= 7: award("streak_7")
    if str(uid) in premium_members and premium_members[str(uid)].get("status") == "active":
        award("prime_member")
    if awarded:
        needs_save = True
    return awarded

def get_weekly_champions(limit=10):
    ranking = []
    for uid_str, u in users_data.items():
        ranking.append({
            "uid": uid_str,
            "name": u.get("name", "User"),
            "xp": u.get("monthly_xp", 0) or u.get("xp", 0),
            "played": u.get("monthly_played", 0) or u.get("played", 0),
            "is_prime": uid_str in premium_members and premium_members[uid_str].get("status") == "active",
        })
    ranking.sort(key=lambda x: (-x["xp"], -x["played"]))
    return ranking[:limit]

# =========================================================
# 📝 ICAR EXAM SIMULATOR (up to 120 Qs)
# =========================================================

async def start_icar_simulator(update, context):
    uid = update.effective_user.id
    ensure_user(uid)
    all_qs = []
    for quiz in quizzes.values():
        for q in quiz.get("questions", []):
            if q.get("options") and len(q["options"]) >= 2:
                all_qs.append(q)
    if len(all_qs) < 20:
        msg = "❌ Not enough questions in bank (need at least 20)."
        if update.callback_query:
            await update.callback_query.edit_message_text(msg)
        else:
            await update.effective_message.reply_text(msg)
        return
    selected = random.sample(all_qs, min(120, len(all_qs)))
    creation[uid] = {
        "mode": "icar_exam",
        "questions": selected,
        "index": 0,
        "answers": {},
        "start_time": time.time(),
        "mark_correct": 4,
        "mark_wrong": -1,
        "total": len(selected),
    }
    text = (f"📝 *ICAR Exam Simulator*\n\nQuestions: *{len(selected)}*\n"
            f"Marking: +4 / -1\n\nReady?")
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("🚀 Start Exam", callback_data="icar_begin")],
        [InlineKeyboardButton("🔙 Cancel", callback_data="main_menu")],
    ])
    if update.callback_query:
        await update.callback_query.edit_message_text(text, parse_mode="Markdown", reply_markup=kb)
    else:
        await update.effective_message.reply_text(text, parse_mode="Markdown", reply_markup=kb)

async def icar_finish(uid, context, chat_id):
    st = creation.get(uid)
    if not st: return
    correct = wrong = skipped = 0
    score = 0.0
    mc, mw = st.get("mark_correct", 4), st.get("mark_wrong", -1)
    for i, q in enumerate(st["questions"]):
        ans = st["answers"].get(i)
        if ans is None:
            skipped += 1
            continue
        right = (q.get("answer") or "a").lower()
        if ans.lower() == right or ans.lower() in "abcd" and "abcd".find(ans.lower()) == "abcd".find(right):
            correct += 1
            score += mc
        else:
            wrong += 1
            score += mw
    accuracy = round(100 * correct / max(1, correct + wrong), 1)
    time_taken = int(time.time() - st.get("start_time", time.time()))
    u = ensure_user(uid)
    u["played"] = u.get("played", 0) + 1
    u["correct_answers"] = u.get("correct_answers", 0) + correct
    u["wrong_answers"] = u.get("wrong_answers", 0) + wrong
    u["xp"] = u.get("xp", 0) + max(0, int(score))
    global needs_save
    needs_save = True
    check_and_award_achievements(uid)
    is_p = await is_premium(uid)
    text = (f"🏁 *ICAR Exam Result*\n\n✅ Correct: `{correct}`\n❌ Wrong: `{wrong}`\n"
            f"⏭ Skipped: `{skipped}`\n📊 Score: `{score:g}`\n🎯 Accuracy: `{accuracy}%`\n"
            f"⏱ Time: `{time_taken//60}m {time_taken%60}s`\n")
    if is_p:
        text += f"\n⭐ {PRIME_IDENTITY}"
    await context.bot.send_message(chat_id, text, parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Main Menu", callback_data="main_menu")]]))
    creation.pop(uid, None)

# =========================================================
# 📊 FULL EXCEL PROFILE EXPORT (3 Sheets)
# =========================================================

async def export_full_profile_xlsx(uid, context, chat_id):
    if not HAS_OPENPYXL:
        await context.bot.send_message(chat_id, "❌ openpyxl not installed on server.")
        return
    u = users_data.get(str(uid), {})
    is_prem = str(uid) in premium_members and premium_members[str(uid)].get("status") == "active"
    wb = Workbook()
    gold = PatternFill("solid", fgColor=PRIME_COLOR_GOLD if is_prem else "4472C4")
    header_font = Font(bold=True, color="FFFFFF")
    dark_font = Font(bold=True, color=PRIME_COLOR_DARK) if is_prem else Font(bold=True)

    # Sheet 1 – Overall Summary
    ws1 = wb.active
    ws1.title = "Overall Summary"
    ws1["A1"] = "Horticulture Master – Full Profile Analysis"
    ws1["A1"].font = Font(bold=True, size=14, color=PRIME_COLOR_DARK if is_prem else "000000")
    ws1["A2"] = PRIME_IDENTITY if is_prem else "Standard Member"
    rows = [
        ("Name", u.get("name")), ("User ID", uid),
        ("Coins", u.get("coins", 0)), ("XP", u.get("xp", 0)),
        ("Quizzes Played", u.get("played", 0)),
        ("Correct Answers", u.get("correct_answers", 0)),
        ("Wrong Answers", u.get("wrong_answers", 0)),
        ("Accuracy %", round(100*u.get("correct_answers",0)/max(1,u.get("correct_answers",0)+u.get("wrong_answers",0)),1)),
        ("Current Streak", u.get("streak", 0)),
        ("Referrals", u.get("referrals_count", 0)),
        ("College", u.get("college") or "—"),
        ("Achievements", len(u.get("achievements", []))),
    ]
    for i, (k, v) in enumerate(rows, 4):
        ws1[f"A{i}"] = k
        ws1[f"B{i}"] = v
        if is_prem:
            ws1[f"A{i}"].font = dark_font

    # Sheet 2 – Quiz History (placeholder structure)
    ws2 = wb.create_sheet("Quiz History")
    ws2["A1"] = "Quiz"
    ws2["B1"] = "Score"
    ws2["C1"] = "Accuracy"
    ws2["D1"] = "Date"
    for col in "ABCD":
        ws2[f"{col}1"].fill = gold
        ws2[f"{col}1"].font = header_font
    ws2["A2"] = "History will populate as you play more quizzes."

    # Sheet 3 – Topic Analysis
    ws3 = wb.create_sheet("Topic Analysis")
    ws3["A1"] = "Topic"
    ws3["B1"] = "Correct"
    ws3["C1"] = "Wrong"
    ws3["D1"] = "Accuracy %"
    for col in "ABCD":
        ws3[f"{col}1"].fill = gold
        ws3[f"{col}1"].font = header_font
    topic_stats = u.get("topic_stats", {})
    row = 2
    for topic, stats in topic_stats.items():
        c = stats.get("correct", 0)
        w = stats.get("wrong", 0)
        ws3[f"A{row}"] = topic
        ws3[f"B{row}"] = c
        ws3[f"C{row}"] = w
        ws3[f"D{row}"] = round(100*c/max(1,c+w),1)
        row += 1
    if row == 2:
        ws3["A2"] = "Play quizzes to build topic analysis."

    bio = BytesIO()
    wb.save(bio)
    bio.seek(0)
    caption = f"📊 Full analysis — {'⭐ '+PRIME_IDENTITY if is_prem else 'Standard'}"
    await context.bot.send_document(chat_id=chat_id, document=bio,
        filename=f"profile_{uid}_{datetime.datetime.now().strftime('%Y%m%d')}.xlsx", caption=caption)


# MAIN
# =========================================================


async def precheckout_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.pre_checkout_query
    try:
        import json as _json
        data = _json.loads(query.invoice_payload or "{}")
        stars = data.get("stars")
        if stars not in STARS_PACKAGES and not str(query.invoice_payload or "").startswith("prime_"):
            await query.answer(ok=False, error_message="Invalid package")
            return
        await query.answer(ok=True)
    except Exception:
        # legacy prime_ payload still accepted
        await query.answer(ok=True)

async def successful_payment_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle Telegram Stars payment for Prime (v31 multi-package + history)."""
    global needs_save
    payment = update.message.successful_payment
    uid = update.effective_user.id
    uid_str = str(uid)
    payload = payment.invoice_payload or ""
    charge_id = payment.telegram_payment_charge_id

    # Duplicate prevention
    try:
        conn = sqlite3.connect(DB_FILE, timeout=20.0)
        c = conn.cursor()
        c.execute("SELECT id FROM payments WHERE telegram_payment_charge_id = ?", (charge_id,))
        if c.fetchone():
            conn.close()
            await update.message.reply_text("⚠️ This payment was already processed.")
            return
        conn.close()
    except Exception as e:
        logger.error(f"Payment dup-check error: {e}")

    # Resolve package
    days = 30
    stars = payment.total_amount
    try:
        import json as _json
        data = _json.loads(payload)
        stars = data.get("stars", stars)
        days = STARS_PACKAGES.get(stars, {}).get("days", 30)
    except Exception:
        if payload.startswith("prime_"):
            days = 30
        elif stars in STARS_PACKAGES:
            days = STARS_PACKAGES[stars]["days"]

    now = datetime.datetime.now(IST_TZ)
    # Extend from current expiry if still active
    current_exp = None
    if uid_str in premium_members and premium_members[uid_str].get("status") == "active":
        try:
            current_exp = datetime.datetime.fromisoformat(premium_members[uid_str].get("expires_at", ""))
        except Exception:
            pass
    start_from = current_exp if (current_exp and current_exp > now) else now
    expires = start_from + datetime.timedelta(days=days)

    ensure_user(uid, update.effective_user.full_name, update.effective_user.username)
    premium_members[uid_str] = {
        "name": update.effective_user.full_name,
        "date": now.strftime("%d-%m-%Y"),
        "mobile": "Stars",
        "uid": uid,
        "status": "active",
        "via": "stars",
        "stars_paid": stars,
        "started_at": now.isoformat(),
        "expires_at": expires.isoformat(),
        "plan_days": days,
        "last_payment_id": charge_id,
    }
    if uid not in approved_users:
        approved_users.append(uid)
    u = users_data[uid_str]
    u["stars_prime"] = True
    u["is_premium"] = True
    needs_save = True

    # Record payment history
    try:
        conn = sqlite3.connect(DB_FILE, timeout=20.0)
        c = conn.cursor()
        c.execute(
            "INSERT INTO payments (uid, full_name, username, stars_amount, plan_days, telegram_payment_charge_id, paid_at, expires_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (uid_str, update.effective_user.full_name, update.effective_user.username or "",
             stars, days, charge_id, now.isoformat(), expires.isoformat())
        )
        conn.commit()
        conn.close()
    except Exception as e:
        logger.error(f"Payment history insert error: {e}")

    await update.message.reply_text(
        f"🟢 *Payment successful!*\n\n"
        f"You paid *{stars} Stars*.\n"
        f"⭐ You are now *{PRIME_IDENTITY}*\n"
        f"Plan: {days} days\n"
        f"Expires: {expires.strftime('%d %b %Y %H:%M IST')}\n\n"
        f"Send /start to open full menu.",
        parse_mode="Markdown"
    )
    try:
        await context.bot.send_message(
            ADMIN_ID,
            f"⭐ *Stars payment received*\n"
            f"👤 {clean_markdown_name(update.effective_user.full_name)} (`{uid}`)\n"
            f"💰 {stars} Stars → {days} days\n"
            f"Charge: `{charge_id}`",
            parse_mode="Markdown"
        )
    except Exception:
        pass


def main():
    """Render-safe startup: bind PORT first, then run Telegram polling."""
    # 1) Health server FIRST so Render detects an open port
    class HealthHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()
            self.wfile.write(b"Horticulture Master Prime Bot is running")

        def do_HEAD(self):
            self.send_response(200)
            self.end_headers()

        def log_message(self, format, *args):
            return

    port = int(os.getenv("PORT", "10000"))
    try:
        health_server = HTTPServer(("0.0.0.0", port), HealthHandler)
        Thread(target=health_server.serve_forever, daemon=True).start()
        logger.info("Health server listening on 0.0.0.0:%s", port)
    except Exception as e:
        logger.error("Health server failed to bind port %s: %s", port, e)

    # 2) Token check
    token = (BOT_TOKEN or "").strip()
    if not token:
        raise RuntimeError("BOT_TOKEN is empty. Set BOT_TOKEN in Render Environment Variables.")

    # 3) Event loop for Python 3.10+ / 3.12 (fixes: no current event loop)
    try:
        loop = asyncio.get_event_loop()
        if loop.is_closed():
            raise RuntimeError("closed")
    except Exception:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

    async def post_init(application):
        global bot_username
        await load_all_data()
        me = await application.bot.get_me()
        bot_username = me.username
        logger.info("Bot username: @%s", bot_username)
        # Clear any leftover webhook so polling works alone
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
        .post_init(post_init)
        .build()
    )

    app.add_handler(TypeHandler(Update, access_middleware), group=-1)
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("guestaccess", guestaccess_cmd))
    app.add_handler(CommandHandler("invite", invite_cmd))
    app.add_handler(CommandHandler("profile", profile_cmd))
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
    app.add_handler(MessageHandler(filters.ALL & ~filters.COMMAND, message_handler))
    app.add_handler(ChatMemberHandler(my_chat_member_handler, ChatMemberHandler.MY_CHAT_MEMBER))
    from telegram.ext import PreCheckoutQueryHandler
    app.add_handler(PreCheckoutQueryHandler(precheckout_handler))
    app.add_error_handler(error_handler)

    logger.info("🌿 Horticulture Master Prime Bot v31.0 starting polling…")
    app.run_polling(
        allowed_updates=Update.ALL_TYPES,
        timeout=60,
        drop_pending_updates=True,
        close_loop=False,
    )


if __name__ == "__main__":
    main()

