import os
import logging
from datetime import datetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes
import yfinance as yf
import pandas as pd
import numpy as np
from ta.momentum import RSIIndicator
from ta.trend import EMAIndicator

TOKEN = os.getenv("TELEGRAM_TOKEN")
ALLOWED_USERS = [int(x.strip()) for x in os.getenv("ALLOWED_USERS", "").split(",") if x.strip()]

if not TOKEN:
    raise ValueError("TELEGRAM_TOKEN not set!")

logging.basicConfig(level=logging.INFO)

class GoldScalper:
    def __init__(self):
        self.symbol = "XAUUSD=X"
        self.signal_count = 0
        
    def get_signal(self):
        try:
            df = yf.download(self.symbol, period="1d", interval="5m")
            if len(df) < 20:
                return None, None
            df['rsi'] = RSIIndicator(df['Close'], window=14).rsi()
            df['ema9'] = EMAIndicator(df['Close'], 9).ema_indicator()
            df['ema21'] = EMAIndicator(df['Close'], 21).ema_indicator()
            last = df.iloc[-1]
            prev = df.iloc[-2]
            price = last['Close']
            if last['rsi'] < 35 and last['ema9'] > last['ema21'] and prev['ema9'] <= prev['ema21']:
                self.signal_count += 1
                return "BUY 🟢", price
            elif last['rsi'] > 65 and last['ema9'] < last['ema21'] and prev['ema9'] >= prev['ema21']:
                self.signal_count += 1
                return "SELL 🔴", price
            return None, price
        except Exception as e:
            logging.error(f"Signal error: {e}")
            return None, None

scalper = GoldScalper()

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if ALLOWED_USERS and user_id not in ALLOWED_USERS:
        await update.message.reply_text("⛔ Unauthorized")
        return
    keyboard = [
        [InlineKeyboardButton("📊 Get Signal", callback_data="signal")],
        [InlineKeyboardButton("💰 Live Price", callback_data="price")],
        [InlineKeyboardButton("📈 Stats", callback_data="stats")]
    ]
    await update.message.reply_text(
        f"🤖 *XAUUSD Scalping Bot*\nWelcome {update.effective_user.first_name}!\n\n⚡ 5-Minute Scalping Signals\n📊 Real-time Analysis\n\nSelect an option:",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    chat_id = update.effective_chat.id
    if query.data == "signal":
        await query.edit_message_text("🔄 Fetching signal...")
        signal, price = scalper.get_signal()
        if signal:
            await context.bot.send_message(chat_id,
                f"📊 *XAUUSD M5 SIGNAL*\n\n🚨 *{signal}*\n\n💰 Price: ${price:.2f}\n🕐 Time: {datetime.now().strftime('%H:%M:%S')}\n\n📈 *Entry Details:*\n• RSI: {'Oversold' if 'BUY' in signal else 'Overbought'}\n• EMA: Crossover confirmed\n\n⚠️ *Risk:*\n• SL: ${price - 5:.2f}\n• TP: ${price + 10:.2f}\n\n*Trade carefully!* 🔥",
                parse_mode='Markdown')
        else:
            await context.bot.send_message(chat_id, "⏸️ *No clear signal*\nMarket ranging. Wait for next candle.", parse_mode='Markdown')
    elif query.data == "price":
        try:
            df = yf.download("XAUUSD=X", period="1d", interval="1m")
            price = df['Close'].iloc[-1]
            change = price - df['Close'].iloc[-2]
            await context.bot.send_message(chat_id,
                f"💰 *XAUUSD Live*\n\nPrice: ${price:.2f}\nChange: {change:+.2f}\nTime: {datetime.now().strftime('%H:%M:%S')}",
                parse_mode='Markdown')
        except:
            await context.bot.send_message(chat_id, "❌ Price fetch error")
    elif query.data == "stats":
        await context.bot.send_message(chat_id,
            f"📊 *Bot Stats*\n\nSignals Today: {scalper.signal_count}\nStatus: ✅ Active",
            parse_mode='Markdown')

async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    logging.error(f"Error: {context.error}")

def main():
    print("🚀 Starting XAUUSD Scalping Bot...")
    print(f"👥 Authorized: {ALLOWED_USERS}")
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(button_handler))
    app.add_error_handler(error_handler)
    print("✅ Bot is running!")
    app.run_polling()

if __name__ == "__main__":
    main()
