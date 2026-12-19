import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramBadRequest
from aiogram.methods import DeleteWebhook
from database.engine import async_engine, Base, AsyncSessionLocal
from database import models  # noqa: F401
from handlers.backend.user import router as user_router
from handlers.admin.panel import router as admin_router
from handlers.admin.new_furniture_handler import router as new_furniture_router
from settings.config import ConfigBot

async def ensure_admins():
    # Admin accounts are created/updated on /start or /admin_panel.
    # This function is intentionally kept for future seed logic.
    return

async def main():
    if not ConfigBot.TOKEN:
        raise RuntimeError("Не задан BOT_TOKEN. Создайте .env на основе .env.example.")
    logging.basicConfig(level=logging.INFO,
                        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s")
    # Tables are created automatically for a convenient first run.
    # Alembic migrations are also provided and can be used instead.
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    bot = Bot(token=ConfigBot.TOKEN,
              default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher()
    dp.include_router(new_furniture_router)
    dp.include_router(admin_router)
    dp.include_router(user_router)
    try:
        await bot(DeleteWebhook(drop_pending_updates=True))
        await dp.start_polling(bot)
    except TelegramBadRequest:
        logging.exception("Telegram API rejected a request")
    except KeyboardInterrupt:
        logging.info("Bot stopped by keyboard interrupt")
    except Exception:
        logging.exception("Unexpected bot error")
        raise
    finally:
        await bot.session.close()
        await async_engine.dispose()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
