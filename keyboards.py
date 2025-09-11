from aiogram.types import ReplyKeyboardMarkup, KeyboardButton

CANCEL = "❌ Bekor qilish"
BACK   = "◀️ Ortga"
HOZIR  = "🕒 Hozir"
BOSHQA = "⌨️ Boshqa vaqt"

def order_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🚖 Buyurtma berish")],
            [KeyboardButton(text="👨‍✈️ Haydovchi bo‘lish")],
            [KeyboardButton(text="📞 Biz bilan bog‘lanish")],
        ],
        resize_keyboard=True
    )

def vehicle_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Labo"), KeyboardButton(text="Damas")],
            [KeyboardButton(text="Porter"), KeyboardButton(text="Isuzu")],
            [KeyboardButton(text="Vito"), KeyboardButton(text="Sprinter")],
            [KeyboardButton(text=BACK), KeyboardButton(text=CANCEL)]
        ],
        resize_keyboard=True
    )

def pickup_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📍 Lokatsiyani yuborish", request_location=True)],
            [KeyboardButton(text=BACK), KeyboardButton(text=CANCEL)]
        ],
        resize_keyboard=True
    )

def when_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=HOZIR), KeyboardButton(text=BOSHQA)],
            [KeyboardButton(text=BACK), KeyboardButton(text=CANCEL)]
        ],
        resize_keyboard=True
    )

