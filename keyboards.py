from aiogram.types import (
    ReplyKeyboardMarkup, KeyboardButton,
    InlineKeyboardMarkup, InlineKeyboardButton
)
from config import (
    CANCEL, BACK, HOZIR, BOSHQA, DRIVER_BTN, CONTACT_BTN,
    LOCAL_SCOPE, INTERCITY_SCOPE, REGIONS
)

def rows_from_list(items, per_row=3):
    return [list(map(lambda t: KeyboardButton(text=t), items[i:i+per_row])) for i in range(0, len(items), per_row)]

def keyboard_with_back_cancel(options, per_row=3, show_back=True):
    rows = rows_from_list(options or [], per_row=per_row)
    tail = []
    if show_back:
        tail.append(KeyboardButton(text=BACK))
    tail.append(KeyboardButton(text=CANCEL))
    rows.append(tail)
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True)

def vehicle_keyboard():
    vehicles = ["Labo", "Damas", "Porter", "Isuzu", "Sprintor", "Vito"]
    return keyboard_with_back_cancel(vehicles, per_row=3, show_back=False)

def contact_keyboard(text="📲 Telefon raqamni yuborish"):
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=text, request_contact=True)]],
        resize_keyboard=True
    )

def share_phone_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📲 Telefon raqamini ulashish", request_contact=True)],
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

def order_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🚖 Buyurtma berish")],
            [KeyboardButton(text=DRIVER_BTN)],
            [KeyboardButton(text=CONTACT_BTN)],
        ],
        resize_keyboard=True
    )

def when_keyboard():
    return keyboard_with_back_cancel([HOZIR, BOSHQA], per_row=2, show_back=True)

def scope_keyboard():
    return keyboard_with_back_cancel([LOCAL_SCOPE, INTERCITY_SCOPE], per_row=1, show_back=False)

def region_keyboard():
    return keyboard_with_back_cancel(REGIONS, per_row=3, show_back=True)
