import asyncio
from aiogram import Bot, Dispatcher
import config

# Handlers
from handlers import start, customer, driver, payments, common

# Bot va Dispatcher yaratamiz
bot = Bot(token=config.TOKEN)
dp = Dispatcher()

# Handlerlarni ro‘yxatdan o‘tkazamiz
start.register_handlers(dp)
customer.register_handlers(dp)
driver.register_handlers(dp)
payments.register_handlers(dp)
common.register_handlers(dp)

# Asosiy polling funksiyasi
async def main():
    print("🚀 Bot ishga tushmoqda...")
    await bot.delete_webhook(drop_pending_updates=True)  # eski xabarlarni tashlab yuboradi
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
