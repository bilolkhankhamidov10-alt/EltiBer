from aiogram import types, F
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
import config

subscriptions = {}   # {driver_id: {"active": True}}

def register_handlers(dp):

    @dp.message(F.text.startswith("💳"))
    async def payment_info(message: types.Message):
        price_txt = f"{config.SUBSCRIPTION_PRICE:,}".replace(",", " ")
        pay_text = (
            f"💳 Obuna narxi: <b>{price_txt} so‘m</b>\n"
            f"🧾 Karta: <code>{config.CARD_NUMBER}</code>\n"
            f"👤 Egasi: {config.CARD_HOLDER}\n\n"
            "To‘lovni amalga oshirgach, chekni yuboring."
        )

        ikb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="📤 Chekni yuborish", callback_data="send_check")]
        ])
        await message.answer(pay_text, parse_mode="HTML", reply_markup=ikb)

    @dp.callback_query(F.data == "send_check")
    async def ask_check(callback: types.CallbackQuery):
        uid = callback.from_user.id
        await callback.message.answer("📸 Chek rasmini yuboring (rasm yoki fayl sifatida).")
        await callback.answer()

    @dp.message(F.photo | F.document)
    async def receive_check(message: types.Message):
        uid = message.from_user.id
        cap = f"🧾 Yangi to‘lov\n👤 ID: {uid}\nIsmi: {message.from_user.full_name}"
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="✅ Tasdiqlash", callback_data=f"payok_{uid}")],
            [InlineKeyboardButton(text="❌ Rad etish", callback_data=f"payno_{uid}")]
        ])

        if message.photo:
            file_id = message.photo[-1].file_id
            await message.bot.send_photo(config.PAYMENTS_CHAT_ID, file_id, caption=cap, reply_markup=kb)
        else:
            file_id = message.document.file_id
            await message.bot.send_document(config.PAYMENTS_CHAT_ID, file_id, caption=cap, reply_markup=kb)

        await message.answer("✅ Chek yuborildi. Admin tasdiqlashini kuting.")

    @dp.callback_query(F.data.startswith("payok_"))
    async def confirm_payment(callback: types.CallbackQuery):
        if callback.from_user.id not in config.ADMIN_IDS:
            return await callback.answer("Faqat admin tasdiqlashi mumkin.", show_alert=True)

        driver_id = int(callback.data.split("_")[1])
        subscriptions[driver_id] = {"active": True}

        await callback.message.edit_caption(callback.message.caption + "\n\n✅ Tasdiqlandi")
        await callback.answer("Tasdiqlandi.")

        await callback.bot.send_message(driver_id, "✅ To‘lovingiz tasdiqlandi. Endi guruhdan foydalanishingiz mumkin.")

    @dp.callback_query(F.data.startswith("payno_"))
    async def reject_payment(callback: types.CallbackQuery):
        if callback.from_user.id not in config.ADMIN_IDS:
            return await callback.answer("Faqat admin rad etishi mumkin.", show_alert=True)

        driver_id = int(callback.data.split("_")[1])
        await callback.message.edit_caption(callback.message.caption + "\n\n❌ Rad etildi")
        await callback.answer("Rad etildi.")

        await callback.bot.send_message(driver_id, "❌ To‘lovingiz rad etildi. Qaytadan to‘g‘ri chek yuboring.")
