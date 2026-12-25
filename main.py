import os
import sqlite3
import asyncio
import logging
from datetime import datetime, timedelta
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    filters,
    ContextTypes,
)

# ========== CONFIG ==========
BOT_TOKEN = os.environ.get("BOT_TOKEN")
PORT = int(os.environ.get("PORT", 8080))
RAILWAY_DOMAIN = os.environ.get("RAILWAY_PUBLIC_DOMAIN", "")

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

DB_PATH = "assistant_bot.db"


# ========== DATABASE ==========
def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS users (
        user_id INTEGER PRIMARY KEY,
        username TEXT,
        first_name TEXT,
        registered_at TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS tasks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        content TEXT,
        done INTEGER DEFAULT 0,
        created_at TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS reminders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        content TEXT,
        remind_at TEXT,
        fired INTEGER DEFAULT 0,
        created_at TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS goals (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        content TEXT,
        progress INTEGER DEFAULT 0,
        created_at TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS appointments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        content TEXT,
        appt_at TEXT,
        created_at TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS notes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        content TEXT,
        created_at TEXT)""")
    conn.commit()
    conn.close()


def register_user(user):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT user_id FROM users WHERE user_id=?", (user.id,))
    if not c.fetchone():
        c.execute(
            "INSERT INTO users (user_id, username, first_name, registered_at) VALUES (?,?,?,?)",
            (user.id, user.username or "", user.first_name or "", datetime.now().isoformat()),
        )
    conn.commit()
    conn.close()


def db_exec(query, params=()):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute(query, params)
    conn.commit()
    conn.close()


def db_fetch(query, params=()):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute(query, params)
    rows = c.fetchall()
    conn.close()
    return rows


def parse_time(text):
    text = text.strip()
    now = datetime.now()
    try:
        if len(text) <= 5 and ":" in text:
            h, m = text.split(":")
            dt = now.replace(hour=int(h), minute=int(m), second=0, microsecond=0)
            if dt <= now:
                dt += timedelta(days=1)
            return dt
        return datetime.strptime(text, "%Y-%m-%d %H:%M")
    except Exception:
        return None


# ========== KEYBOARDS ==========
def main_menu():
    kb = [
        [InlineKeyboardButton("📝 Tasks", callback_data="menu_tasks")],
        [InlineKeyboardButton("⏰ Reminders", callback_data="menu_reminders")],
        [InlineKeyboardButton("🎯 Goals", callback_data="menu_goals")],
        [InlineKeyboardButton("📅 Appointments", callback_data="menu_appointments")],
        [InlineKeyboardButton("🗒 Notes", callback_data="menu_notes")],
        [InlineKeyboardButton("📊 Productivity", callback_data="menu_productivity")],
        [InlineKeyboardButton("❓ Help", callback_data="menu_help")],
    ]
    return InlineKeyboardMarkup(kb)


def back_kb():
    return InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Main Menu", callback_data="main_menu")]])


# ========== START ==========
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    register_user(user)
    await update.message.reply_text(
        f"👋 Welcome {user.first_name} to your Personal Assistant Bot!\n\n"
        "I can help you:\n"
        "• Manage daily tasks\n"
        "• Set reminders\n"
        "• Track goals\n"
        "• Schedule appointments\n"
        "• Save notes\n"
        "• Organise daily activities\n"
        "• Monitor productivity\n\n"
        "Choose an option below:",
        reply_markup=main_menu(),
    )


# ========== MENU ==========
async def menu_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    d = q.data

    if d == "main_menu":
        await q.edit_message_text("🏠 Main Menu\nChoose an option:", reply_markup=main_menu())

    elif d == "menu_tasks":
        await q.edit_message_text(
            "📝 *Tasks*\n\n/addtask — add a task\n/listtasks — view tasks\n/donetask <id> — mark done\n/deltask <id> — delete task",
            parse_mode="Markdown", reply_markup=back_kb())

    elif d == "menu_reminders":
        await q.edit_message_text(
            "⏰ *Reminders*\n\n/addreminder — set a reminder\n/listreminders — view reminders\n/delreminder <id> — delete reminder\n\n"
            "Time format: HH:MM or YYYY-MM-DD HH:MM",
            parse_mode="Markdown", reply_markup=back_kb())

    elif d == "menu_goals":
        await q.edit_message_text(
            "🎯 *Goals*\n\n/addgoal — add a goal\n/listgoals — view goals\n/progress <id> <percent> — update progress\n/delgoal <id> — delete goal",
            parse_mode="Markdown", reply_markup=back_kb())

    elif d == "menu_appointments":
        await q.edit_message_text(
            "📅 *Appointments*\n\n/addappt — add an appointment\n/listappts — view appointments\n/delappt <id> — delete appointment",
            parse_mode="Markdown", reply_markup=back_kb())

    elif d == "menu_notes":
        await q.edit_message_text(
            "🗒 *Notes*\n\n/addnote — add a note\n/listnotes — view notes\n/delnote <id> — delete note",
            parse_mode="Markdown", reply_markup=back_kb())

    elif d == "menu_productivity":
        await q.edit_message_text(
            "📊 *Productivity*\n\nUse /stats to see counts of tasks, done tasks, reminders, goals, appointments and notes.",
            parse_mode="Markdown", reply_markup=back_kb())

    elif d == "menu_help":
        await q.edit_message_text(
            "❓ *Help*\n\nUse /start to open the menu.\n"
            "Reminder time: HH:MM or YYYY-MM-DD HH:MM.\n"
            "Send /cancel to cancel any input.",
            parse_mode="Markdown", reply_markup=back_kb())


# ========== TASKS ==========
async def addtask(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Usage: /addtask <text>")
        return
    text = " ".join(context.args)
    db_exec("INSERT INTO tasks (user_id, content, created_at) VALUES (?,?,?)",
            (update.effective_user.id, text, datetime.now().isoformat()))
    await update.message.reply_text(f"✅ Task added: {text}", reply_markup=main_menu())


async def listtasks(update: Update, context: ContextTypes.DEFAULT_TYPE):
    rows = db_fetch("SELECT id, content, done FROM tasks WHERE user_id=? ORDER BY id DESC LIMIT 20",
                    (update.effective_user.id,))
    if not rows:
        await update.message.reply_text("No tasks yet.", reply_markup=main_menu())
        return
    lines = ["📝 *Your Tasks*\n"]
    for i, content, done in rows:
        lines.append(f"{'✅' if done else '⬜'} #{i} — {content}")
    await update.message.reply_text("\n".join(lines), parse_mode="Markdown", reply_markup=main_menu())


async def donetask(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Usage: /donetask <id>")
        return
    try:
        tid = int(context.args[0])
    except ValueError:
        await update.message.reply_text("ID must be a number.")
        return
    db_exec("UPDATE tasks SET done=1 WHERE id=? AND user_id=?", (tid, update.effective_user.id))
    await update.message.reply_text(f"✅ Task #{tid} marked done.")


async def deltask(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Usage: /deltask <id>")
        return
    try:
        tid = int(context.args[0])
    except ValueError:
        await update.message.reply_text("ID must be a number.")
        return
    db_exec("DELETE FROM tasks WHERE id=? AND user_id=?", (tid, update.effective_user.id))
    await update.message.reply_text(f"🗑 Task #{tid} deleted.")


# ========== REMINDERS ==========
async def addreminder(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # usage: /addreminder <HH:MM or YYYY-MM-DD HH:MM> | <text>
    if "|" not in update.message.text:
        await update.message.reply_text(
            "Usage: /addreminder <time> | <text>\nExample: /addreminder 14:30 | Call mom")
        return
    raw = update.message.text.split(" ", 1)[1] if " " in update.message.text else ""
    parts = raw.split("|", 1)
    if len(parts) < 2:
        await update.message.reply_text("Usage: /addreminder <time> | <text>")
        return
    time_str = parts[0].strip()
    text = parts[1].strip()
    dt = parse_time(time_str)
    if not dt:
        await update.message.reply_text("Invalid time. Use HH:MM or YYYY-MM-DD HH:MM.")
        return
    db_exec("INSERT INTO reminders (user_id, content, remind_at, created_at) VALUES (?,?,?,?)",
            (update.effective_user.id, text, dt.isoformat(), datetime.now().isoformat()))
    await update.message.reply_text(
        f"✅ Reminder set for {dt.strftime('%Y-%m-%d %H:%M')}: {text}",
        reply_markup=main_menu())


async def listreminders(update: Update, context: ContextTypes.DEFAULT_TYPE):
    rows = db_fetch("SELECT id, content, remind_at, fired FROM reminders WHERE user_id=? ORDER BY id DESC LIMIT 20",
                    (update.effective_user.id,))
    if not rows:
        await update.message.reply_text("No reminders yet.", reply_markup=main_menu())
        return
    lines = ["⏰ *Your Reminders*\n"]
    for rid, content, at, fired in rows:
        try:
            at_str = datetime.fromisoformat(at).strftime("%Y-%m-%d %H:%M")
        except Exception:
            at_str = at
        lines.append(f"{'✅' if fired else '🕒'} #{rid} — {content} @ {at_str}")
    await update.message.reply_text("\n".join(lines), parse_mode="Markdown", reply_markup=main_menu())


async def delreminder(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Usage: /delreminder <id>")
        return
    try:
        rid = int(context.args[0])
    except ValueError:
        await update.message.reply_text("ID must be a number.")
        return
    db_exec("DELETE FROM reminders WHERE id=? AND user_id=?", (rid, update.effective_user.id))
    await update.message.reply_text(f"🗑 Reminder #{rid} deleted.")


# ========== GOALS ==========
async def addgoal(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Usage: /addgoal <text>")
        return
    text = " ".join(context.args)
    db_exec("INSERT INTO goals (user_id, content, created_at) VALUES (?,?,?)",
            (update.effective_user.id, text, datetime.now().isoformat()))
    await update.message.reply_text(f"✅ Goal added: {text}", reply_markup=main_menu())


async def listgoals(update: Update, context: ContextTypes.DEFAULT_TYPE):
    rows = db_fetch("SELECT id, content, progress FROM goals WHERE user_id=? ORDER BY id DESC LIMIT 20",
                    (update.effective_user.id,))
    if not rows:
        await update.message.reply_text("No goals yet.", reply_markup=main_menu())
        return
    lines = ["🎯 *Your Goals*\n"]
    for gid, content, prog in rows:
        bar = "█" * (prog // 10) + "░" * (10 - prog // 10)
        lines.append(f"#{gid} — {content}\n   {bar} {prog}%")
    await update.message.reply_text("\n".join(lines), parse_mode="Markdown", reply_markup=main_menu())


async def progress(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if len(context.args) < 2:
        await update.message.reply_text("Usage: /progress <id> <percent>")
        return
    try:
        gid = int(context.args[0])
        pct = max(0, min(100, int(context.args[1])))
    except ValueError:
        await update.message.reply_text("ID and percent must be numbers.")
        return
    db_exec("UPDATE goals SET progress=? WHERE id=? AND user_id=?", (pct, gid, update.effective_user.id))
    await update.message.reply_text(f"✅ Goal #{gid} progress set to {pct}%.")


async def delgoal(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Usage: /delgoal <id>")
        return
    try:
        gid = int(context.args[0])
    except ValueError:
        await update.message.reply_text("ID must be a number.")
        return
    db_exec("DELETE FROM goals WHERE id=? AND user_id=?", (gid, update.effective_user.id))
    await update.message.reply_text(f"🗑 Goal #{gid} deleted.")


# ========== APPOINTMENTS ==========
async def addappt(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if "|" not in update.message.text:
        await update.message.reply_text(
            "Usage: /addappt <time> | <text>\nExample: /addappt 2026-01-15 10:00 | Dentist")
        return
    raw = update.message.text.split(" ", 1)[1] if " " in update.message.text else ""
    parts = raw.split("|", 1)
    if len(parts) < 2:
        await update.message.reply_text("Usage: /addappt <time> | <text>")
        return
    dt = parse_time(parts[0].strip())
    if not dt:
        await update.message.reply_text("Invalid time. Use HH:MM or YYYY-MM-DD HH:MM.")
        return
    text = parts[1].strip()
    db_exec("INSERT INTO appointments (user_id, content, appt_at, created_at) VALUES (?,?,?,?)",
            (update.effective_user.id, text, dt.isoformat(), datetime.now().isoformat()))
    await update.message.reply_text(
        f"✅ Appointment saved for {dt.strftime('%Y-%m-%d %H:%M')}: {text}",
        reply_markup=main_menu())


async def listappts(update: Update, context: ContextTypes.DEFAULT_TYPE):
    rows = db_fetch("SELECT id, content, appt_at FROM appointments WHERE user_id=? ORDER BY appt_at ASC LIMIT 20",
                    (update.effective_user.id,))
    if not rows:
        await update.message.reply_text("No appointments yet.", reply_markup=main_menu())
        return
    lines = ["📅 *Your Appointments*\n"]
    for aid, content, at in rows:
        try:
            at_str = datetime.fromisoformat(at).strftime("%Y-%m-%d %H:%M")
        except Exception:
            at_str = at
        lines.append(f"#{aid} — {content} @ {at_str}")
    await update.message.reply_text("\n".join(lines), parse_mode="Markdown", reply_markup=main_menu())


async def delappt(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Usage: /delappt <id>")
        return
    try:
        aid = int(context.args[0])
    except ValueError:
        await update.message.reply_text("ID must be a number.")
        return
    db_exec("DELETE FROM appointments WHERE id=? AND user_id=?", (aid, update.effective_user.id))
    await update.message.reply_text(f"🗑 Appointment #{aid} deleted.")


# ========== NOTES ==========
async def addnote(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Usage: /addnote <text>")
        return
    text = " ".join(context.args)
    db_exec("INSERT INTO notes (user_id, content, created_at) VALUES (?,?,?)",
            (update.effective_user.id, text, datetime.now().isoformat()))
    await update.message.reply_text(f"✅ Note saved: {text}", reply_markup=main_menu())


async def listnotes(update: Update, context: ContextTypes.DEFAULT_TYPE):
    rows = db_fetch("SELECT id, content FROM notes WHERE user_id=? ORDER BY id DESC LIMIT 20",
                    (update.effective_user.id,))
    if not rows:
        await update.message.reply_text("No notes yet.", reply_markup=main_menu())
        return
    lines = ["🗒 *Your Notes*\n"]
    for nid, content in rows:
        lines.append(f"#{nid} — {content}")
    await update.message.reply_text("\n".join(lines), parse_mode="Markdown", reply_markup=main_menu())


async def delnote(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Usage: /delnote <id>")
        return
    try:
        nid = int(context.args[0])
    except ValueError:
        await update.message.reply_text("ID must be a number.")
        return
    db_exec("DELETE FROM notes WHERE id=? AND user_id=?", (nid, update.effective_user.id))
    await update.message.reply_text(f"🗑 Note #{nid} deleted.")


# ========== STATS ==========
async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    total_tasks = db_fetch("SELECT COUNT(*) FROM tasks WHERE user_id=?", (uid,))[0][0]
    done_tasks = db_fetch("SELECT COUNT(*) FROM tasks WHERE user_id=? AND done=1", (uid,))[0][0]
    total_rem = db_fetch("SELECT COUNT(*) FROM reminders WHERE user_id=?", (uid,))[0][0]
    total_goals = db_fetch("SELECT COUNT(*) FROM goals WHERE user_id=?", (uid,))[0][0]
    total_appts = db_fetch("SELECT COUNT(*) FROM appointments WHERE user_id=?", (uid,))[0][0]
    total_notes = db_fetch("SELECT COUNT(*) FROM notes WHERE user_id=?", (uid,))[0][0]
    pct = int((done_tasks / total_tasks) * 100) if total_tasks else 0
    await update.message.reply_text(
        "📊 *Your Productivity*\n\n"
        f"Tasks: {done_tasks}/{total_tasks} done ({pct}%)\n"
        f"Reminders: {total_rem}\nGoals: {total_goals}\n"
        f"Appointments: {total_appts}\nNotes: {total_notes}",
        parse_mode="Markdown", reply_markup=main_menu())


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("❌ Cancelled.", reply_markup=main_menu())


async def fallback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Please use the menu or a command. Send /start to open the menu.",
        reply_markup=main_menu())


# ========== BACKGROUND REMINDER LOOP ==========
async def reminder_loop(app: Application):
    """Checks every 30s for due reminders and sends them."""
    while True:
        try:
            now = datetime.now().isoformat()
            due = db_fetch(
                "SELECT id, user_id, content FROM reminders WHERE fired=0 AND remind_at<=?",
                (now,))
            for rid, uid, content in due:
                try:
                    await app.bot.send_message(
                        chat_id=uid,
                        text=f"⏰ *Reminder:* {content}",
                        parse_mode="Markdown")
                except Exception as e:
                    logger.warning(f"Failed to send reminder {rid}: {e}")
                db_exec("UPDATE reminders SET fired=1 WHERE id=?", (rid,))
        except Exception as e:
            logger.warning(f"Reminder loop error: {e}")
        await asyncio.sleep(30)


async def post_init(app: Application):
    asyncio.create_task(reminder_loop(app))


# ========== MAIN ==========
def main():
    init_db()
    if not BOT_TOKEN:
        logger.error("Missing BOT_TOKEN environment variable")
        raise SystemExit(1)

    app = (
        Application.builder()
        .token(BOT_TOKEN)
        .post_init(post_init)
        .build()
    )

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("cancel", cancel))
    app.add_handler(CommandHandler("addtask", addtask))
    app.add_handler(CommandHandler("listtasks", listtasks))
    app.add_handler(CommandHandler("donetask", donetask))
    app.add_handler(CommandHandler("deltask", deltask))
    app.add_handler(CommandHandler("addreminder", addreminder))
    app.add_handler(CommandHandler("listreminders", listreminders))
    app.add_handler(CommandHandler("delreminder", delreminder))
    app.add_handler(CommandHandler("addgoal", addgoal))
    app.add_handler(CommandHandler("listgoals", listgoals))
    app.add_handler(CommandHandler("progress", progress))
    app.add_handler(CommandHandler("delgoal", delgoal))
    app.add_handler(CommandHandler("addappt", addappt))
    app.add_handler(CommandHandler("listappts", listappts))
    app.add_handler(CommandHandler("delappt", delappt))
    app.add_handler(CommandHandler("addnote", addnote))
    app.add_handler(CommandHandler("listnotes", listnotes))
    app.add_handler(CommandHandler("delnote", delnote))
    app.add_handler(CommandHandler("stats", stats))
    app.add_handler(CallbackQueryHandler(menu_callback))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, fallback))

    if RAILWAY_DOMAIN:
        webhook_url = f"https://{RAILWAY_DOMAIN}/webhook"
        logger.info(f"Starting Webhook mode: {webhook_url}")
        app.run_webhook(
            listen="0.0.0.0",
            port=PORT,
            url_path="/webhook",
            webhook_url=webhook_url,
            allowed_updates=Update.ALL_TYPES,
        )
    else:
        logger.info("Starting polling mode (local test)")
        app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
