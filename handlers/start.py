from aiogram import types
from aiogram.filters import CommandStart
from keyboards import order_keyboard
import database

user_profiles = database.load_users()

def register_handlers(dp):
    @dp.message(CommandStart())
    async def start_cmd(message: types.Message):
        uid = message.from_user.id
        if uid not in user_profiles:
            user_profiles[uid] = {"name": message.from_user.full_name, "phone": None}
            await database.save_users(user_profiles)
        await message.answer("Salom 👋\nQuyidagi menyudan tanlang:", reply_markup=order_keyboard())

