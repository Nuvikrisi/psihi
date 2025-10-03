import asyncio
import logging
from aiogram import Bot, Dispatcher
from config import bot, dp
from database import db
from handlers.start import setup_start_handlers
from handlers.products import setup_product_handlers
from handlers.admin import setup_admin_handlers

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def main():
    """Основная функция бота"""
    try:
        # Инициализация БД
        await db.init_pool()
        logger.info("✅ Database connected successfully")

        # Регистрация обработчиков
        await setup_start_handlers(dp)
        await setup_product_handlers(dp)
        await setup_admin_handlers(dp)

        # Запуск бота
        logger.info("🚀 Starting bot...")
        await dp.start_polling(bot)

    except Exception as e:
        logger.error(f"❌ Bot crashed: {e}")


if __name__ == "__main__":
    asyncio.run(main())