from aiogram import Bot, Dispatcher
import asyncio
import config
from handlers import start, customer, driver, payments, common

bot = Bot(token=config.TOKEN)
dp = Dispatcher()

# Barcha handlerlarni ro‘yxatdan o‘tkazamiz
start.register_handlers(dp)
customer.register_handlers(dp)
driver.register_handlers(dp)
payments.register_handlers(dp)
common.register_handlers(dp)

async def main():
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())

