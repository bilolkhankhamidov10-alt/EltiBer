import asyncio
from aiogram import Bot, Dispatcher

from config import TOKEN, TZ
from payments import dp   # payments ichida dp ishlatilgan
from start import dp      # start.py ham registratsiya qiladi
from customer import dp
from driver import dp
from database import user_profiles
from common import trial_watcher

bot = Bot(token=TOKEN)
dp = Dispatcher()

async def main():
    print("🚀 Bot ishga tushmoqda...")
    await bot.delete_webhook(drop_pending_updates=True)

    # Trial monitoring fon rejimida
    asyncio.create_task(trial_watcher())

    await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())

if __name__ == "__main__":
    asyncio.run(main())
