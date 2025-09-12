from aiogram.types import ReplyKeyboardMarkup, KeyboardButton

# --- Asosiy tugmalar ---
CANCEL = "❌ Bekor qilish"
BACK   = "◀️ Ortga"
HOZIR  = "🕒 Hozir"
BOSHQA = "⌨️ Boshqa vaqt"

# --- Buyurtma turi tugmalari ---
LOCAL_SCOPE     = "🏙 Qo‘qon ichida"
INTERCITY_SCOPE = "🛣 Qo‘qondan viloyatga"

def scope_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=LOCAL_SCOPE)],
            [KeyboardButton(text=INTERCITY_SCOPE)],
            [KeyboardButton(text=CANCEL)]
        ],
        resize_keyboard=True
    )

# --- Mashina tanlash ---
def vehicle_keyboard():
    vehicles = ["Labo", "Damas", "Porter", "Isuzu", "Sprinter", "Vito"]
    # Har qatorda 3 tadan chiqaramiz
    rows = [vehicles[i:i+3] for i in range(0, len(vehicles), 3)]
    keyboard = [[KeyboardButton(text=v) for v in row] for row in rows]
    keyboard.append([KeyboardButton(text=BACK), KeyboardButton(text=CANCEL)])
    return ReplyKeyboardMarkup(keyboard=keyboard, resize_keyboard=True)

# --- Telefon raqam ulashish ---
def contact_keyboard(text="📲 Telefon raqamni yuborish"):
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=text, request_contact=True)]],
        resize_keyboard=True
    )

# --- Lokatsiya yuborish ---
def pickup_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📍 Lokatsiyani yuborish", request_location=True)],
            [KeyboardButton(text=BACK), KeyboardButton(text=CANCEL)]
        ],
        resize_keyboard=True
    )

# --- Asosiy menyu ---
def order_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🚖 Buyurtma berish")],
            [KeyboardButton(text="👨‍✈️ Haydovchi bo‘lish")],
            [KeyboardButton(text="📞 Biz bilan bog‘lanish")]
        ],
        resize_keyboard=True
    )

# --- Vaqt tugmalari ---
def when_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=HOZIR), KeyboardButton(text=BOSHQA)],
            [KeyboardButton(text=BACK), KeyboardButton(text=CANCEL)]
        ],
        resize_keyboard=True
    )

# --- Viloyatlar ro‘yxati (intercity uchun) ---
REGIONS = [
    "Andijon", "Namangan", "Farg‘ona", "Qoraqalpog‘iston", "Samarqand",
    "Buxoro", "Jizzax", "Sirdaryo", "Surxondaryo", "Qashqadaryo",
    "Navoiy", "Xorazm", "Toshkent vil", "Toshkent sh"
]

def region_keyboard():
    # Har qatorda 3 tadan chiqaramiz
    rows = [REGIONS[i:i+3] for i in range(0, len(REGIONS), 3)]
    keyboard = [[KeyboardButton(text=r) for r in row] for row in rows]
    keyboard.append([KeyboardButton(text=BACK), KeyboardButton(text=CANCEL)])
    return ReplyKeyboardMarkup(keyboard=keyboard, resize_keyboard=True)
