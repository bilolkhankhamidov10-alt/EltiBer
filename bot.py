import asyncio

from config import bot, dp
from common import trial_watcher

# Barcha handlerlarni yuklab olish
import start
import customer
import driver
import payments

async def main():
    print("🚀 Bot ishga tushmoqda...")
    await bot.delete_webhook(drop_pending_updates=True)

    # Trial monitoring fon rejimida
    asyncio.create_task(trial_watcher())

    await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())

if __name__ == "__main__":
    asyncio.run(main())
