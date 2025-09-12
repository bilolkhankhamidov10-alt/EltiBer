import os
from dotenv import load_dotenv
from zoneinfo import ZoneInfo

load_dotenv()

# === Core ===
TOKEN = os.getenv("BOT_TOKEN", "")
TZ = ZoneInfo("Asia/Tashkent")

# === Admins & Chats ===
def _parse_int_list(s: str):
    if not s:
        return []
    out = []
    for part in s.replace(" ", "").split(","):
        try:
            out.append(int(part))
        except Exception:
            pass
    return out

ADMIN_IDS = _parse_int_list(os.getenv("ADMIN_IDS", ""))

DRIVERS_CHAT_ID  = int(os.getenv("DRIVERS_CHAT_ID", "0"))
RATINGS_CHAT_ID  = int(os.getenv("RATINGS_CHAT_ID", "0"))
PAYMENTS_CHAT_ID = int(os.getenv("PAYMENTS_CHAT_ID", "0"))

# === Payment ===
CARD_NUMBER = os.getenv("CARD_NUMBER", "")
CARD_HOLDER = os.getenv("CARD_HOLDER", "")
try:
    SUBSCRIPTION_PRICE = int(os.getenv("SUBSCRIPTION_PRICE", "99000"))
except Exception:
    SUBSCRIPTION_PRICE = 99000

# === Trial ===
FREE_TRIAL_ENABLED = os.getenv("FREE_TRIAL_ENABLED", "true").lower() == "true"
try:
    FREE_TRIAL_DAYS = int(os.getenv("FREE_TRIAL_DAYS", "7"))
except Exception:
    FREE_TRIAL_DAYS = 7

# === Contact / Assets ===
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
DATA_DIR   = os.path.join(BASE_DIR, "data")

CONTACT_IMAGE_PATH = os.getenv("CONTACT_IMAGE_PATH", os.path.join(ASSETS_DIR, "EltiBer.png"))
ESLATMA_IMAGE_PATH = os.getenv("ESLATMA_IMAGE_PATH", os.path.join(ASSETS_DIR, "ESLATMA.png"))
CONTACT_IMAGE_URL  = os.getenv("CONTACT_IMAGE_URL", "")
CONTACT_PHONE = os.getenv("CONTACT_PHONE", "")
CONTACT_TG    = os.getenv("CONTACT_TG", "")

# === UI labels ===
CANCEL = "❌ Bekor qilish"
BACK   = "◀️ Ortga"
HOZIR  = "🕒 Hozir"
BOSHQA = "⌨️ Boshqa vaqt"

DRIVER_BTN  = "👨‍✈️ Haydovchi bo'lish"
CONTACT_BTN = "📞 Biz bilan bog'lanish"

LOCAL_SCOPE     = "🏙️ Qo'qon ichida"
INTERCITY_SCOPE = "🛣️ Qo'qondan viloyatga"

REGIONS = [
    "Andijon", "Buxoro", "Farg'ona", "Jizzax", "Namangan", "Navoiy",
    "Qashqadaryo", "Qoraqalpog'iston", "Samarqand", "Sirdaryo",
    "Surxondaryo", "Toshkent viloyati", "Toshkent shahri"
]
