from aiogram import types, F
from keyboards import order_keyboard

def register_handlers(dp):

    @dp.message(F.text == "❌ Bekor qilish")
    async def cancel_flow(message: types.Message):
        await message.answer("❌ Bekor qilindi.", reply_markup=order_keyboard())

