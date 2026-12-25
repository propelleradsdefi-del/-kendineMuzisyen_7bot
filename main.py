import os
import sqlite3
import logging
from datetime import datetime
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
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")  # optional, no ID needed
PORT = int(os.environ.get("PORT", 8080))
RAILWAY_DOMAIN = os.environ.get("RAILWAY_PUBLIC_DOMAIN", "")

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

DB_PATH = "official248bot.db"


# ========== DATABASE ==========
def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            first_name TEXT,
            registered_at TEXT
        )
        """
    )
    c.execute(
        """
        CREATE TABLE IF NOT EXISTS requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            username TEXT,
            first_name TEXT,
            content TEXT,
            created_at TEXT,
            status TEXT DEFAULT 'pending'
        )
        """
    )
    conn.commit()
    conn.close()


def register_user(user):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT user_id FROM users WHERE user_id = ?", (user.id,))
    exists = c.fetchone()
    if not exists:
        c.execute(
            "INSERT INTO users (user_id, username, first_name, registered_at) VALUES (?, ?, ?, ?)",
            (user.id, user.username or "", user.first_name or "", datetime.now().isoformat()),
        )
    conn.commit()
    conn.close()
    return not exists


def save_request(user, content):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute(
        "INSERT INTO requests (user_id, username, first_name, content, created_at) VALUES (?, ?, ?, ?, ?)",
        (user.id, user.username or "", user.first_name or "", content, datetime.now().isoformat()),
    )
    conn.commit()
    conn.close()


def get_pending_requests(limit=20):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute(
        "SELECT id, user_id, username, first_name, content, created_at FROM requests WHERE status='pending' ORDER BY id DESC LIMIT ?",
        (limit,),
    )
    rows = c.fetchall()
    conn.close()
    return rows


def mark_request_done(req_id):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("UPDATE requests SET status='done' WHERE id=?", (req_id,))
    conn.commit()
    conn.close()


def count_users():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM users")
    n = c.fetchone()[0]
    conn.close()
    return n


# ========== KEYBOARDS ==========
def main_menu_keyboard():
    keyboard = [
        [InlineKeyboardButton("📋 Services", callback_data="services")],
        [InlineKeyboardButton("🎫 Submit a Request", callback_data="submit_request")],
        [InlineKeyboardButton("💬 Customer Support", callback_data="support")],
        [InlineKeyboardButton("📢 Announcements", callback_data="announcements")],
        [InlineKeyboardButton("❓ FAQ", callback_data="faq")],
        [InlineKeyboardButton("ℹ️ About Us", callback_data="about")],
        [InlineKeyboardButton("👤 Contact Administrator", callback_data="contact_admin")],
    ]
    return InlineKeyboardMarkup(keyboard)


def back_keyboard():
    return InlineKeyboardMarkup(
        [[InlineKeyboardButton("🔙 Back to Main Menu", callback_data="main_menu")]]
    )


# ========== 1. WELCOME + 4. REGISTRATION ==========
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    is_new = register_user(user)

    if is_new:
        text = (
            f"👋 Welcome {user.first_name} to Official248Bot!\n\n"
            "✅ You have been registered automatically.\n"
            "This bot provides digital services, customer support, announcements and more.\n\n"
            "Please choose an option below to get started:"
        )
    else:
        text = (
            f"👋 Welcome back, {user.first_name}!\n\n"
            "Please choose an option below:"
        )

    await update.message.reply_text(text, reply_markup=main_menu_keyboard())


# ========== MENU CALLBACKS ==========
async def menu_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data

    if data == "main_menu":
        await query.edit_message_text(
            "🏠 Main Menu\nPlease select a function:", reply_markup=main_menu_keyboard()
        )

    # 2. DIGITAL SERVICES + 8. SERVICE INFO
    elif data == "services":
        text = (
            "📋 *Digital Services*\n\n"
            "1️⃣ Account registration assistance\n"
            "2️⃣ Digital content consultation\n"
            "3️⃣ Technical support requests\n"
            "4️⃣ Custom service inquiries\n\n"
            "To use a service, tap *Submit a Request* and describe what you need."
        )
        await query.edit_message_text(
            text, parse_mode="Markdown", reply_markup=back_keyboard()
        )

    # 3. CUSTOMER SUPPORT
    elif data == "support":
        text = (
            "💬 *Customer Support*\n\n"
            "We offer the following support channels:\n"
            "• Use *Submit a Request* to send your issue\n"
            "• Use *Contact Administrator* for direct contact\n"
            "• Check *FAQ* for quick answers\n\n"
            "Support hours: 9:00 - 22:00 (UTC+8) daily"
        )
        await query.edit_message_text(
            text, parse_mode="Markdown", reply_markup=back_keyboard()
        )

    # 5. ANNOUNCEMENTS
    elif data == "announcements":
        text = (
            "📢 *Announcements & Updates*\n\n"
            "🔹 Current version: v1.0\n"
            "🔹 Latest update: Bot is live with registration, service requests and support.\n\n"
            "Future announcements will be posted here."
        )
        await query.edit_message_text(
            text, parse_mode="Markdown", reply_markup=back_keyboard()
        )

    # 6. FAQ
    elif data == "faq":
        text = (
            "❓ *Frequently Asked Questions*\n\n"
            "*Q: How do I register?*\n"
            "A: Send /start and you are registered automatically.\n\n"
            "*Q: How do I submit a request?*\n"
            "A: Tap *Submit a Request* and send your message.\n\n"
            "*Q: How long until I get a reply?*\n"
            "A: Usually within 24 hours.\n\n"
            "*Q: Is the bot free?*\n"
            "A: Basic services are free. Contact the administrator for custom work."
        )
        await query.edit_message_text(
            text, parse_mode="Markdown", reply_markup=back_keyboard()
        )

    # 10. ABOUT US
    elif data == "about":
        text = (
            "ℹ️ *About Us*\n\n"
            "Official248Bot provides convenient digital services and reliable customer support.\n\n"
            "• Mission: Fast response, genuine service\n"
            "• Team: Official248 Team\n"
            "• Contact: Use *Contact Administrator*\n\n"
            "Thank you for trusting and using our bot!"
        )
        await query.edit_message_text(
            text, parse_mode="Markdown", reply_markup=back_keyboard()
        )

    # 7. CONTACT ADMINISTRATOR
    elif data == "contact_admin":
        text = (
            "👤 *Contact Administrator*\n\n"
            "Please use *Submit a Request* to leave a message for the administrator.\n"
            "Your message is stored securely and will be reviewed as soon as possible.\n\n"
            "You can also send /admin_info for contact details."
        )
        await query.edit_message_text(
            text, parse_mode="Markdown", reply_markup=back_keyboard()
        )

    # 9. MANAGE USER REQUESTS — enter submit state
    elif data == "submit_request":
        context.user_data["awaiting_request"] = True
        await query.edit_message_text(
            "🎫 *Submit a Request*\n\n"
            "Please send your question or request as a text message.\n"
            "It will be recorded and reviewed by the administrator.\n\n"
            "Send /cancel to cancel.",
            parse_mode="Markdown",
            reply_markup=back_keyboard(),
        )


# ========== HANDLE USER TEXT ==========
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user

    if context.user_data.get("awaiting_request"):
        content = update.message.text
        if content == "/cancel":
            context.user_data["awaiting_request"] = False
            await update.message.reply_text(
                "❌ Submission cancelled.", reply_markup=main_menu_keyboard()
            )
            return

        save_request(user, content)
        context.user_data["awaiting_request"] = False

        await update.message.reply_text(
            "✅ Your request has been submitted!\n"
            "The administrator will review it as soon as possible.\n\n"
            "Choose an option below to continue:",
            reply_markup=main_menu_keyboard(),
        )
        return

    await update.message.reply_text(
        "Please use the menu below, or send /start to begin again.",
        reply_markup=main_menu_keyboard(),
    )


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["awaiting_request"] = False
    await update.message.reply_text(
        "❌ Cancelled.", reply_markup=main_menu_keyboard()
    )


# ========== OPTIONAL ADMIN COMMANDS (password-gated, no ID needed) ==========
async def admin_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not ADMIN_PASSWORD:
        await update.message.reply_text("Admin panel is disabled.")
        return
    if len(context.args) < 1 or context.args[0] != ADMIN_PASSWORD:
        await update.message.reply_text("Usage: /admin <password>")
        return

    rows = get_pending_requests()
    total_users = count_users()
    if not rows:
        await update.message.reply_text(
            f"📊 Users: {total_users}\nNo pending requests."
        )
        return

    lines = [f"📊 Users: {total_users}\nPending requests:\n"]
    for r in rows:
        req_id, uid, uname, fname, content, created = r
        lines.append(
            f"#{req_id} | {fname} (@{uname or 'none'}) | ID {uid}\n"
            f"   {content}\n   {created}\n"
        )
    text = "\n".join(lines)
    # Telegram message limit is 4096 chars
    if len(text) > 4000:
        text = text[:4000] + "\n... (truncated)"
    await update.message.reply_text(text)


async def admin_done(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not ADMIN_PASSWORD:
        await update.message.reply_text("Admin panel is disabled.")
        return
    if len(context.args) < 2 or context.args[0] != ADMIN_PASSWORD:
        await update.message.reply_text("Usage: /done <password> <request_id>")
        return
    try:
        req_id = int(context.args[1])
    except ValueError:
        await update.message.reply_text("Request ID must be a number.")
        return
    mark_request_done(req_id)
    await update.message.reply_text(f"✅ Request #{req_id} marked as done.")


async def admin_info(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👤 *Administrator Contact*\n\n"
        "Please submit your inquiry via the bot menu (*Submit a Request*).\n"
        "The administrator will respond as soon as possible.",
        parse_mode="Markdown",
    )


# ========== STARTUP ==========
def main():
    init_db()

    if not BOT_TOKEN:
        logger.error("Missing BOT_TOKEN environment variable")
        raise SystemExit(1)

    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("cancel", cancel))
    app.add_handler(CommandHandler("admin", admin_cmd))
    app.add_handler(CommandHandler("done", admin_done))
    app.add_handler(CommandHandler("admin_info", admin_info))
    app.add_handler(CallbackQueryHandler(menu_callback))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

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
        logger.info("RAILWAY_PUBLIC_DOMAIN not found, using polling mode (local test)")
        app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
