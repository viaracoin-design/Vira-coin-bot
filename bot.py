import os
import sqlite3
from datetime import datetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    ContextTypes, MessageHandler, filters
)

TOKEN = os.getenv("BOT_TOKEN", "PUT_YOUR_BOT_TOKEN_HERE")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))
DB = "vira_coin.db"

def db():
    con = sqlite3.connect(DB)
    con.execute("""CREATE TABLE IF NOT EXISTS rates (
        key TEXT PRIMARY KEY,
        title TEXT NOT NULL,
        buy INTEGER DEFAULT 0,
        sell INTEGER DEFAULT 0,
        updated TEXT
    )""")
    defaults = [
        ("gold_melted", "🥇 طلای آب‌شده"),
        ("gold18", "🟡 طلای ۱۸ عیار"),
        ("coin_emami", "🪙 سکه امامی"),
        ("dollar", "💵 دلار"),
    ]
    for key, title in defaults:
        con.execute("INSERT OR IGNORE INTO rates(key,title,updated) VALUES(?,?,?)",
                    (key, title, "-"))
    con.commit()
    return con

def main_menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🥇 طلای آب‌شده", callback_data="rate:gold_melted")],
        [InlineKeyboardButton("🟡 طلای ۱۸ عیار", callback_data="rate:gold18")],
        [InlineKeyboardButton("🪙 سکه امامی", callback_data="rate:coin_emami")],
        [InlineKeyboardButton("💵 دلار", callback_data="rate:dollar")],
        [InlineKeyboardButton("📊 همه نرخ‌ها", callback_data="all")],
        [InlineKeyboardButton("🔄 بروزرسانی", callback_data="home")],
    ])

def format_price(x):
    return f"{x:,}" if x else "ثبت نشده"

def rate_text(key):
    con = db()
    row = con.execute("SELECT title,buy,sell,updated FROM rates WHERE key=?", (key,)).fetchone()
    con.close()
    if not row:
        return "نرخ پیدا نشد."
    title,buy,sell,updated = row
    return (
        f"<b>{title}</b>\n\n"
        f"🟢 خرید: {format_price(buy)}\n"
        f"🔴 فروش: {format_price(sell)}\n\n"
        f"🕐 آخرین بروزرسانی: {updated}\n"
        f"©️ ویرا کوین"
    )

def all_rates():
    con = db()
    rows = con.execute("SELECT title,buy,sell,updated FROM rates ORDER BY rowid").fetchall()
    con.close()
    out = "<b>🪙 نرخ‌های ویرا کوین</b>\n\n"
    for title,buy,sell,updated in rows:
        out += f"{title}\n🟢 {format_price(buy)} | 🔴 {format_price(sell)}\n"
    return out + "\n🕐 آخرین بروزرسانی هر مورد در پنل ثبت می‌شود."

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🪙 <b>ویرا کوین</b>\n\nبه ربات نرخ‌دهی ویرا کوین خوش آمدید.",
        parse_mode="HTML", reply_markup=main_menu()
    )

async def button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    if q.data == "home":
        await q.edit_message_text(
            "🪙 <b>ویرا کوین</b>\n\nیک گزینه را انتخاب کنید:",
            parse_mode="HTML", reply_markup=main_menu()
        )
    elif q.data == "all":
        await q.edit_message_text(all_rates(), parse_mode="HTML", reply_markup=main_menu())
    elif q.data.startswith("rate:"):
        key = q.data.split(":",1)[1]
        await q.edit_message_text(rate_text(key), parse_mode="HTML", reply_markup=main_menu())

async def admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        await update.message.reply_text("⛔ دسترسی ندارید.")
        return
    await update.message.reply_text(
        "👨‍💼 پنل مدیریت\n\n"
        "برای تغییر نرخ از دستور زیر استفاده کنید:\n"
        "/set gold_melted BUY SELL\n"
        "/set gold18 BUY SELL\n"
        "/set coin_emami BUY SELL\n"
        "/set dollar BUY SELL\n\n"
        "مثال:\n/set dollar 950000 960000"
    )

async def set_rate(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        await update.message.reply_text("⛔ دسترسی ندارید.")
        return
    if len(context.args) != 3:
        await update.message.reply_text("فرمت: /set KEY BUY SELL")
        return
    key = context.args[0]
    try:
        buy, sell = int(context.args[1]), int(context.args[2])
    except ValueError:
        await update.message.reply_text("خرید و فروش باید عدد باشند.")
        return
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    con = db()
    cur = con.execute(
        "UPDATE rates SET buy=?,sell=?,updated=? WHERE key=?",
        (buy, sell, now, key)
    )
    con.commit()
    con.close()
    if cur.rowcount == 0:
        await update.message.reply_text("کلید نرخ نامعتبر است.")
    else:
        await update.message.reply_text(f"✅ نرخ {key} بروزرسانی شد.")

def main():
    if TOKEN == "PUT_YOUR_BOT_TOKEN_HERE":
        raise RuntimeError("BOT_TOKEN را در متغیر محیطی قرار دهید.")
    db().close()
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("admin", admin))
    app.add_handler(CommandHandler("set", set_rate))
    app.add_handler(CallbackQueryHandler(button))
    print("Vira Coin bot is running...")
    app.run_polling()

if __name__ == "__main__":
    main()
