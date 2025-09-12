from aiogram import types, F
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, FSInputFile
from aiogram.filters import Command
from datetime import datetime
import os

from config import (
    bot, dp, PAYMENTS_CHAT_ID, ADMIN_IDS, SUBSCRIPTION_PRICE,
    DRIVERS_CHAT_ID, TZ
)
from database import user_profiles, subscriptions, trial_members, driver_onboarding
from keyboards import SUPPORTS_COPY_TEXT, CopyTextButton

# ================== CHEK LOGIKA: caption & yuborish helperlari ==================
def _make_payment_kb(driver_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ Tasdiqlash", callback_data=f"payok_{driver_id}"),
            InlineKeyboardButton(text="❌ Rad etish", callback_data=f"payno_{driver_id}")
        ]
    ])

async def _build_check_caption(uid: int, data: dict) -> str:
    name      = data.get("name", "—")
    car_make  = data.get("car_make", "—")
    car_plate = data.get("car_plate", "—")
    phone     = data.get("phone", "—")
    cap = (
        "🧾 <b>Yangi obuna to‘lovi (haydovchi)</b>\n"
        f"👤 <b>F.I.Sh:</b> {name}\n"
        f"🚗 <b>Avtomobil:</b> {car_make}\n"
        f"🔢 <b>Raqam:</b> {car_plate}\n"
        f"📞 <b>Telefon:</b> {phone}\n"
        f"🔗 <b>Profil:</b> <a href=\"tg://user?id={uid}\">{uid}</a>\n\n"
        f"💳 <b>Miqdor:</b> {SUBSCRIPTION_PRICE:,} so‘m\n"
        "⚠️ <i>Ogohlantirish: soxtalashtirilgan chek yuborgan shaxsga nisbatan "
        "jinoyiy javobgarlik qo‘llanilishi mumkin.</i>"
    ).replace(",", " ")
    return cap

async def _send_check_to_payments(uid: int, caption: str, file_id: str, as_photo: bool) -> bool:
    kb = _make_payment_kb(uid)
    try:
        if as_photo:
            await bot.send_photo(chat_id=PAYMENTS_CHAT_ID, photo=file_id, caption=caption,
                                 parse_mode="HTML", reply_markup=kb)
        else:
            await bot.send_document(chat_id=PAYMENTS_CHAT_ID, document=file_id, caption=caption,
                                    parse_mode="HTML", reply_markup=kb)
        return True
    except Exception:
        return False


# FOTO sifatida chek yuborilganda
@dp.message(F.photo)
async def receive_check_photo(message: types.Message):
    uid = message.from_user.id
    if uid not in driver_onboarding or driver_onboarding[uid].get("stage") != "wait_check":
        return
    data = driver_onboarding.get(uid, {})
    file_id = message.photo[-1].file_id
    caption = await _build_check_caption(uid, data)
    ok = await _send_check_to_payments(uid, caption, file_id, as_photo=True)
    if ok:
        await message.answer("✅ Chek yuborildi. Admin tasdiqlashini kuting.", parse_mode="HTML")
        driver_onboarding.pop(uid, None)


# DOCUMENT sifatida chek yuborilganda
@dp.message(F.document)
async def receive_check_document(message: types.Message):
    uid = message.from_user.id
    if uid not in driver_onboarding or driver_onboarding[uid].get("stage") != "wait_check":
        return
    doc = message.document
    file_id = doc.file_id
    data = driver_onboarding.get(uid, {})
    caption = await _build_check_caption(uid, data)
    ok = await _send_check_to_payments(uid, caption, file_id, as_photo=False)
    if ok:
        await message.answer("✅ Chek yuborildi. Admin tasdiqlashini kuting.", parse_mode="HTML")
        driver_onboarding.pop(uid, None)


# ================== ADMIN CALLBACK: Tasdiqlash / Rad etish ==================
async def _send_driver_invite_and_mark(callback: types.CallbackQuery, driver_id: int):
    try:
        invite = await bot.create_chat_invite_link(
            chat_id=DRIVERS_CHAT_ID,
            name=f"driver-{driver_id}",
            member_limit=1
        )
        invite_link = invite.invite_link
    except Exception as e:
        await callback.answer(f"❌ Silka yaratilmedi: {e}", show_alert=True)
        return

    ikb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="👥 Haydovchilar guruhiga qo‘shilish", url=invite_link)]
    ])
    try:
        dm = await bot.send_message(
            chat_id=driver_id,
            text="✅ To‘lov tasdiqlandi. Guruhga qo‘shilish tugmasini bosing.",
            parse_mode="HTML", reply_markup=ikb
        )
        subscriptions[driver_id] = {"active": True}
        trial_members.pop(driver_id, None)
    except Exception:
        await callback.answer("❌ Haydovchiga DM yuborilmadi.", show_alert=True)
        return

    # Cheklar guruhidagi xabarni yangilash
    try:
        orig_cap = callback.message.caption or ""
        admin_name = callback.from_user.username or callback.from_user.full_name
        new_cap = f"{orig_cap}\n\n✅ <b>Tasdiqlandi</b> — {admin_name} • {datetime.now(TZ).strftime('%Y-%m-%d %H:%M')}"
        await bot.edit_message_caption(
            chat_id=callback.message.chat.id,
            message_id=callback.message.message_id,
            caption=new_cap,
            parse_mode="HTML",
            reply_markup=None
        )
    except Exception:
        pass
    await callback.answer("✅ Tasdiqlandi va silka yuborildi.")


@dp.callback_query(F.data.startswith("payok_"))
async def cb_payment_ok(callback: types.CallbackQuery):
    if callback.from_user.id not in ADMIN_IDS:
        await callback.answer("Faqat admin tasdiqlashi mumkin.", show_alert=True)
        return
    driver_id = int(callback.data.split("_")[1])
    await _send_driver_invite_and_mark(callback, driver_id)


@dp.callback_query(F.data.startswith("payno_"))
async def cb_payment_no(callback: types.CallbackQuery):
    if callback.from_user.id not in ADMIN_IDS:
        await callback.answer("Faqat admin rad etishi mumkin.", show_alert=True)
        return
    driver_id = int(callback.data.split("_")[1])
    try:
        await bot.send_message(driver_id, "❌ To‘lovingiz rad etildi. Qayta urinib ko‘ring.", parse_mode="HTML")
    except Exception:
        pass
    try:
        orig_cap = callback.message.caption or ""
        admin_name = callback.from_user.username or callback.from_user.full_name
        new_cap = f"{orig_cap}\n\n❌ <b>Rad etildi</b> — {admin_name} • {datetime.now(TZ).strftime('%Y-%m-%d %H:%M')}"
        await bot.edit_message_caption(
            chat_id=callback.message.chat.id,
            message_id=callback.message.message_id,
            caption=new_cap,
            parse_mode="HTML",
            reply_markup=None
        )
    except Exception:
        pass
    await callback.answer("❌ Rad etildi.")
