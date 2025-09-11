from aiogram import types, F
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from keyboards import order_keyboard, vehicle_keyboard, pickup_keyboard, when_keyboard, HOZIR, BOSHQA
from datetime import datetime
import config

drafts = {}
orders = {}

def register_handlers(dp):

    @dp.message(F.text == "🚖 Buyurtma berish")
    async def new_order(message: types.Message):
        uid = message.from_user.id
        drafts[uid] = {"stage": "vehicle"}
        await message.answer("🚚 Qanday mashina kerak?", reply_markup=vehicle_keyboard())

    @dp.message()
    async def collect_order(message: types.Message):
        uid = message.from_user.id
        if uid not in drafts: return
        d = drafts[uid]
        txt = message.text

        if d["stage"] == "vehicle":
            d["vehicle"] = txt
            d["stage"] = "from"
            await message.answer("📍 Yuk qayerdan olinadi?", reply_markup=pickup_keyboard())
            return

        if d["stage"] == "from":
            d["from"] = txt
            d["stage"] = "to"
            await message.answer("📦 Yuk qayerga yetkaziladi?")
            return

        if d["stage"] == "to":
            d["to"] = txt
            d["stage"] = "when"
            await message.answer("🕒 Qaysi vaqtda kerak?", reply_markup=when_keyboard())
            return

        if d["stage"] == "when":
            if txt == HOZIR:
                d["when"] = datetime.now(config.TZ).strftime("%H:%M")
            elif txt == BOSHQA:
                await message.answer("⏰ Vaqtni `HH:MM` formatda kiriting.")
                return
            else:
                try:
                    datetime.strptime(txt, "%H:%M")
                    d["when"] = txt
                except:
                    await message.answer("❗️ Vaqt noto‘g‘ri. `HH:MM` yozing.")
                    return
            await confirm_order(message, d)

async def confirm_order(message: types.Message, d: dict):
    uid = message.from_user.id
    text = (
        f"📝 Buyurtmangiz:\n"
        f"🚚 Mashina: {d['vehicle']}\n"
        f"➡️ {d['from']} → {d['to']}\n"
        f"🕒 Vaqt: {d['when']}\n\n"
        "Tasdiqlaysizmi?"
    )
    ikb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Tasdiqlash", callback_data=f"confirm_{uid}")],
        [InlineKeyboardButton(text="❌ Bekor qilish", callback_data=f"cancelcust_{uid}")]
    ])
    await message.answer(text, reply_markup=ikb)
    d["stage"] = "confirm"

