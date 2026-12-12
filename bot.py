import os, re, asyncio, threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from telegram import Update, InlineKeyboardButton as B, InlineKeyboardMarkup as M
from telegram.ext import (Application, CommandHandler,
    CallbackQueryHandler, MessageHandler, ContextTypes, filters)

TOPICS = {
 "osint": "🔎 OSINT\nСбор информации из открытых источников.\n\n"
   "• Google Dorks\n• web.archive.org\n• Shodan, Censys\n"
   "• Проверка фактов: InVID, TinEye\n\nВсегда проверяй источник дважды.",
 "geoint": "🌍 GEOINT\nГеолокация по снимкам и видео.\n\n"
   "• Ориентиры: здания, дороги, тени, флора\n"
   "• Sentinel Hub, Google Earth, OpenStreetMap\n"
   "• Overpass Turbo для поиска объектов\n\n"
   "Пришли координаты, и я дам ссылки на карты.",
 "humint": "🧠 HUMINT\nИнформация от людей.\n\n"
   "• Интервью и опросы\n• Оценка надёжности источника\n"
   "• Этика и согласие обязательны",
 "tools": "🧰 Инструменты\n• Bellingcat Toolkit\n• OSINT Framework (osintframework.com)\n"
   "• Maltego CE\n• SunCalc.org (тени и время)",
 "ethics": "⚖️ Этика\nДелай только законный сбор открытых данных. "
   "Не используй для слежки, травли и доксинга.",
}

def menu():
    return M([
      [B("🔎 OSINT", callback_data="osint"), B("🌍 GEOINT", callback_data="geoint")],
      [B("🧠 HUMINT", callback_data="humint"), B("🧰 Инструменты", callback_data="tools")],
      [B("⚖️ Этика", callback_data="ethics")],
    ])

async def start(u: Update, c: ContextTypes.DEFAULT_TYPE):
    await u.message.reply_text("Выбери тему:", reply_markup=menu())

async def button(u: Update, c: ContextTypes.DEFAULT_TYPE):
    q = u.callback_query
    await q.answer()
    back = M([[B("⬅️ Меню", callback_data="menu")]])
    if q.data == "menu":
        await q.edit_message_text("Выбери тему:", reply_markup=menu())
    else:
        await q.edit_message_text(TOPICS[q.data], reply_markup=back,
                                  disable_web_page_preview=True)

COORD = re.compile(r"(-?\d{1,2}\.\d+)[,\s]+(-?\d{1,3}\.\d+)")

async def coords(u: Update, c: ContextTypes.DEFAULT_TYPE):
    m = COORD.search(u.message.text)
    if not m:
        return
    lat, lon = m.groups()
    await u.message.reply_text(
      f"📍 {lat}, {lon}\n"
      f"Google: https://maps.google.com/?q={lat},{lon}\n"
      f"OSM: https://www.openstreetmap.org/?mlat={lat}&mlon={lon}&zoom=16\n"
      f"Тени/солнце: https://www.suncalc.org/#/{lat},{lon},16/",
      disable_web_page_preview=True)

class Ping(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"ok")
    do_HEAD = do_GET
    def log_message(self, *a):
        pass

def run_server():
    port = int(os.environ.get("PORT", 10000))
    HTTPServer(("0.0.0.0", port), Ping).serve_forever()

def main():
    threading.Thread(target=run_server, daemon=True).start()
    asyncio.set_event_loop(asyncio.new_event_loop())
    app = Application.builder().token(os.environ["BOT_TOKEN"]).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(button))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, coords))
    app.run_polling()

if __name__ == "__main__":
    main()
