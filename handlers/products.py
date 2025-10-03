from aiogram import types, F
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from database import db
from config import bot, ADMIN_ID
from services import product_service
from keyboards import get_main_menu, get_products_menu, get_payment_keyboard, get_back_button


class UserStates(StatesGroup):
    viewing_products = State()
    viewing_product_info = State()


async def show_products(callback_query: types.CallbackQuery, state: FSMContext):
    """Показать меню продуктов"""
    try:
        products_text = "📚 Выберите продукт для приобретения:"
        await callback_query.message.edit_text(
            products_text,
            reply_markup=await get_products_menu()
        )
        await state.set_state(UserStates.viewing_products)
        await callback_query.answer()
    except Exception as e:
        print(f"❌ Error in show_products: {e}")
        await callback_query.answer("⚠️ Ошибка загрузки продуктов")


async def back_to_main_menu(callback_query: types.CallbackQuery, state: FSMContext):
    """Возврат в главное меню"""
    welcome_text = (
        "👋 Добро пожаловать в бот психологических курсов!\n\n"
        "Здесь вы можете приобрести подписки на различные вебинары и курсы, "
        "которые помогут вам в личностном развитии и улучшении качества жизни."
    )
    await callback_query.message.edit_text(welcome_text, reply_markup=get_main_menu())
    await state.clear()
    await callback_query.answer()


async def show_product_info(callback_query: types.CallbackQuery, state: FSMContext):
    """Показать информацию о продукте"""
    try:
        product_id = callback_query.data.replace('product_', '')
        product = await product_service.get_product(product_id)

        if not product:
            await callback_query.message.edit_text(
                "❌ Продукт не найден",
                reply_markup=get_back_button("back_to_products")
            )
            return

        await callback_query.message.edit_text(
            product['description'],
            reply_markup=await get_payment_keyboard(product_id)
        )
        await state.set_state(UserStates.viewing_product_info)
        await callback_query.answer()
    except Exception as e:
        print(f"❌ Error in show_product_info: {e}")
        await callback_query.answer("⚠️ Ошибка загрузки информации о продукте")


async def process_payment(callback_query: types.CallbackQuery, state: FSMContext):
    """Обработка нажатия на кнопку оплаты"""
    try:
        product_id = callback_query.data.replace('pay_', '')
        product = await product_service.get_product(product_id)

        if not product:
            await callback_query.message.edit_text(
                "❌ Продукт не найден",
                reply_markup=get_back_button("back_to_products")
            )
            return

        # Создаем подписку со статусом "new"
        await db.create_subscription_with_status(
            user_id=callback_query.from_user.id,
            product_id=product_id,
            status='new'
        )

        payment_text = (
            f"🔄 Оформление покупки: {product['name']}\n"
            f"💵 Сумма: {product['price']} руб.\n\n"
            "В настоящее время система оплаты находится в разработке. "
            "Для завершения покупки свяжитесь с поддержкой."
        )

        await callback_query.message.edit_text(payment_text, reply_markup=get_back_button("back_to_products"))

        # Уведомление админу
        admin_notification = (
            f"🛒 Новая заявка на покупку!\n"
            f"👤 Пользователь: @{callback_query.from_user.username or 'No username'}\n"
            f"📦 Продукт: {product['name']}\n"
            f"💵 Сумма: {product['price']} руб.\n"
            f"📊 Статус: Новая заявка"
        )
        await bot.send_message(ADMIN_ID, admin_notification)

        await callback_query.answer()
    except Exception as e:
        print(f"❌ Error in process_payment: {e}")
        await callback_query.answer("⚠️ Ошибка при оформлении покупки")


async def show_my_subscriptions(callback_query: types.CallbackQuery):
    """Показать подписки пользователя"""
    try:
        user_id = callback_query.from_user.id
        subscriptions = await db.get_user_subscriptions(user_id)

        if not subscriptions:
            subscription_text = "У вас пока нет активных подписок."
        else:
            subscription_text = "📋 Ваши активные подписки:\n\n"
            for sub in subscriptions:
                subscription_text += f"• {sub['product_name']}\n"
                subscription_text += f"  💵 Цена: {sub['price']} руб.\n"
                subscription_text += f"  📅 Дата покупки: {sub['purchase_date'].strftime('%d.%m.%Y')}\n"
                if sub['expiry_date']:
                    subscription_text += f"  ⏰ Истекает: {sub['expiry_date'].strftime('%d.%m.%Y')}\n"
                subscription_text += f"  📊 Статус: {sub['status']}\n\n"

        await callback_query.message.edit_text(
            subscription_text,
            reply_markup=get_back_button("back_to_main")
        )
        await callback_query.answer()
    except Exception as e:
        print(f"❌ Error in show_my_subscriptions: {e}")
        await callback_query.answer("⚠️ Ошибка загрузки подписок")


async def show_support(callback_query: types.CallbackQuery):
    """Показать информацию о поддержке"""
    support_text = (
        "🆘 Поддержка. Проблемы с оплатой\n\n"
        "Если у вас возникли проблемы с оплатой или другие вопросы:\n\n"
        "📞 Свяжитесь с нашим менеджером: @manager_username\n"
        "✉️ Email: support@example.com\n\n"
        "Мы поможем решить вашу проблему!"
    )
    await callback_query.message.edit_text(support_text, reply_markup=get_back_button("back_to_main"))
    await callback_query.answer()


async def back_to_products_from_info(callback_query: types.CallbackQuery, state: FSMContext):
    """Возврат к продуктам из информации о товаре"""
    products_text = "📚 Выберите продукт для приобретения:"
    await callback_query.message.edit_text(products_text, reply_markup=await get_products_menu())
    await state.set_state(UserStates.viewing_products)
    await callback_query.answer()


async def no_products_handler(callback_query: types.CallbackQuery):
    """Обработчик когда нет продуктов"""
    await callback_query.answer("📭 Продукты временно отсутствуют")


async def setup_product_handlers(dp):
    """Регистрация обработчиков продуктов"""
    dp.callback_query.register(show_products, F.data == "show_products")
    dp.callback_query.register(back_to_main_menu, F.data == "back_to_main")
    dp.callback_query.register(show_product_info, F.data.startswith('product_'))
    dp.callback_query.register(process_payment, F.data.startswith('pay_'))
    dp.callback_query.register(show_my_subscriptions, F.data == "my_subscriptions")
    dp.callback_query.register(show_support, F.data == "support")
    dp.callback_query.register(back_to_products_from_info, F.data == "back_to_products")
    dp.callback_query.register(no_products_handler, F.data == "no_products")