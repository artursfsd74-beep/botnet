import asyncio
from aiogram import Bot, Dispatcher
from config import TOKEN
from handlers import router
import db

dp = Dispatcher()

async def main():
    db.init()
    bot = Bot(TOKEN)
    dp.include_router(router)
    await dp.start_polling(bot)

asyncio.run(main())
