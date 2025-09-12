import os
from aiogram import Bot, Dispatcher
from zoneinfo import ZoneInfo

# ================== TOKEN & CHAT ID ==================
TOKEN = os.getenv("BOT_TOKEN", "8305786670:AAGRSdnNoDdG6o5wPKXrv-JD2RmfqJ2hHXE")

DRIVERS_CHAT_ID  = int(os.getenv("DRIVERS_CHAT_ID", -1002978372872))
RATINGS_CHAT_ID  = int(os.getenv("RATINGS_CHAT_ID", -4861064259))
PAYMENTS_CHAT_ID = int(os.getenv("PAYMENTS_CHAT_ID", -4925556700))

ADMIN_IDS = [6948926876]

# ================== TO‘LOV ==================
CARD_NUMBER = os.getenv("CARD_NUMBER", "5614682216212664")
CARD_HOLDER = os.getenv("CARD_HOLDER", "BILOL HAMIDOV")
SUBSCRIPTION_PRICE = int(os.getenv("SUBSCRIPTION_PRICE", "99000"))

# ================== TIMEZONE ==================
TZ = ZoneInfo("Asia/Tashkent")

# ================== BOT OBYEKTLARI ==================
bot = Bot(token=TOKEN, parse_mode="HTML")
dp = Dispatcher()
