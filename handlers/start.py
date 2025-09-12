import os
from aiogram import Router, F, types
from aiogram.filters import CommandStart, Command
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, FSInputFile, InlineKeyboardMarkup, InlineKeyboardButton
from keyboards import order_keyboard, contact_keyboard
from database import save_users_to_disk
from common import user_profiles
from config import CONTACT_IMAGE_PATH, CONTACT_IMAGE_URL, CONTACT_TG, CONTACT_BTN, RATINGS_CHAT_ID

router = Router(name="start")

@router.message(CommandStart())
async def start_command(message: types.Message):
    uid = message.from_user.id
    profile = user_profiles.get(uid)
    if not profile or not profile.get("phone"):
        kb = ReplyKeyboardMarkup(
            keyboard=[[KeyboardButton(text="📞 Telefon raqamingizni yuboring", request_contact=True)]],
            resize_keyboard=True
        )
        await message.answer(
            f"Salom, {message.from_user.full_name}! 👋\n"
            "Iltimos, bir marta telefon raqamingizni yuboring:",
            reply_markup=kb
        )
    else:
        await message.answer("Quyidagi menyudan tanlang 👇", reply_markup=order_keyboard())

@router.message(F.contact)
async def contact_received(message: types.Message):
    uid = message.from_user.id
    raw_phone = message.contact.phone_number or ""
    phone = raw_phone if raw_phone.startswith("+") else f"+{raw_phone}"
    user_profiles[uid] = {"name": message.from_user.full_name, "phone": phone}
    await save_users_to_disk(user_profiles)
    await message.answer("✅ Telefon raqamingiz saqlandi.", reply_markup=types.ReplyKeyboardRemove())
    await message.answer("Endi quyidagi menyudan tanlang 👇", reply_markup=order_keyboard())

@router.message(F.text == CONTACT_BTN)
async def contact_us(message: types.Message):
    caption = (
        "<b>📞 Biz bilan bog'lanish</b>\n\n"
        "• Telefon: <a href=\"https://t.me/EltiBer_admin\">+998503307707</a>\n"
        "• Telegram: @EltiBer_admin"
    )
    ikb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✉️ Telegramga yozish", url=f"https://t.me/{CONTACT_TG}")]
    ])
    sent = False
    if CONTACT_IMAGE_PATH and os.path.exists(CONTACT_IMAGE_PATH):
        try:
            await message.answer_photo(photo=FSInputFile(CONTACT_IMAGE_PATH), caption=caption, parse_mode="HTML", reply_markup=ikb)
            sent = True
        except Exception:
            sent = False
    if not sent and CONTACT_IMAGE_URL:
        try:
            await message.answer_photo(photo=CONTACT_IMAGE_URL, caption=caption, parse_mode="HTML", reply_markup=ikb)
            sent = True
        except Exception:
            sent = False
    if not sent:
        await message.answer(caption, parse_mode="HTML", reply_markup=ikb)

# Small admin diagnostics
@router.message(Command("test_ratings"))
async def test_ratings(message: types.Message):
    try:
        await message.bot.send_message(RATINGS_CHAT_ID, "✅ Ratings log sinov xabari.")
        await message.reply("✅ Ratings kanaliga xabar yuborildi.")
    except Exception as e:
        await message.reply(f"❌ Xatolik: {e}")
