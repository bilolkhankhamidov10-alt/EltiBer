import os
from zoneinfo import ZoneInfo
from dotenv import load_dotenv

load_dotenv()
TOKEN = os.getenv("BOT_TOKEN")

DRIVERS_CHAT_ID = -4972798906
RATINGS_CHAT_ID = -4861064259
PAYMENTS_CHAT_ID = -4925556700

ADMIN_IDS = [6948926876]
CARD_NUMBER = "5614 6822 1621 2664"
CARD_HOLDER = "Hamidov Bilol"
SUBSCRIPTION_PRICE = 99_000

TZ = ZoneInfo("Asia/Tashkent")
