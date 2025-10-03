from aiogram import types, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from database import db
from keyboards import get_main_menu


async def cmd_start(message: types.Message, state: FSMContext):
    """Обработчик команды /start"""
    try:
        user = message.from_user
        await db.add_user(user.id, user.username, user.first_name, user.last_name)

        welcome_text = (
            "👋 Добро пожаловать в бот психологических курсов!\n\n"
            "Здесь вы можете приобрести подписки на различные вебинары и курсы, "
            "которые помогут вам в личностном развитии и улучшении качества жизни."
        )

        await message.answer(welcome_text, reply_markup=get_main_menu())
        await state.clear()

    except Exception as e:
        print(f"❌ Error in cmd_start: {e}")
        await message.answer("⚠️ Произошла ошибка. Попробуйте позже.")


async def setup_start_handlers(dp):
    """Регистрация обработчиков старта"""
    dp.message.register(cmd_start, Command("start"))