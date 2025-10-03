from aiogram import types, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.utils.keyboard import InlineKeyboardBuilder
from database import db
from config import ADMIN_ID
from services import product_service
from keyboards import (
    get_admin_menu,
    get_admin_products_menu,
    get_admin_stats_menu,
    get_admin_reminders_menu,
    get_back_button
)

class AdminStates(StatesGroup):
    managing_products = State()
    adding_product = State()
    editing_product = State()
    selecting_product_to_edit = State()
    editing_product_field = State()
    deleting_product = State()
    managing_reminders = State()
    editing_reminders = State()


# === ОСНОВНЫЕ АДМИН-КОМАНДЫ ===

async def cmd_admin(message: types.Message, state: FSMContext):
    """Админ-панель"""
    if message.from_user.id != ADMIN_ID:
        await message.answer("⛔ У вас нет доступа к этой команде.")
        return

    admin_text = "🛠️ Панель администратора"
    await message.answer(admin_text, reply_markup=get_admin_menu())
    await state.clear()


async def admin_back(callback_query: types.CallbackQuery, state: FSMContext):
    """Возврат в главное админ-меню"""
    if callback_query.from_user.id != ADMIN_ID:
        await callback_query.answer("⛔ Нет доступа")
        return

    admin_text = "🛠️ Панель администратора"
    await callback_query.message.edit_text(admin_text, reply_markup=get_admin_menu())
    await state.clear()
    await callback_query.answer()


# === УПРАВЛЕНИЕ ПРОДУКТАМИ ===

async def admin_products(callback_query: types.CallbackQuery, state: FSMContext):
    """Управление продуктами"""
    if callback_query.from_user.id != ADMIN_ID:
        await callback_query.answer("⛔ Нет доступа")
        return

    products = await product_service.get_all_products()
    products_count = len(products)

    admin_text = f"📦 Управление продуктами\n\nВсего активных продуктов: {products_count}\n\n"

    if products:
        admin_text += "📋 Список продуктов:\n"
        for i, product in enumerate(products, 1):
            admin_text += f"{i}. {product['name']} - {product['price']} руб. (ID: {product['product_id']})\n"
    else:
        admin_text += "📭 Продукты отсутствуют"

    await callback_query.message.edit_text(admin_text, reply_markup=get_admin_products_menu())
    await state.set_state(AdminStates.managing_products)
    await callback_query.answer()


async def add_product_start(callback_query: types.CallbackQuery, state: FSMContext):
    """Начало добавления продукта"""
    if callback_query.from_user.id != ADMIN_ID:
        await callback_query.answer("⛔ Нет доступа")
        return

    instruction_text = (
        "➕ Добавление нового продукта\n\n"
        "Пришлите данные продукта в формате (каждая строка - отдельное поле):\n\n"
        "1. ID продукта (английские буквы и цифры)\n"
        "2. Название продукта\n"
        "3. Цена (только цифры)\n"
        "4. Текст на кнопке\n"
        "5. Длительность подписки в днях\n"
        "6+. Описание продукта\n\n"
        "Пример:\n"
        "test_course\n"
        "Мой курс - 5000₽\n"
        "5000\n"
        "Купить курс 5000р\n"
        "30\n"
        "Описание моего курса\n"
        "Вторая строка описания"
    )

    await callback_query.message.edit_text(instruction_text, reply_markup=get_back_button("admin_products"))
    await state.set_state(AdminStates.adding_product)
    await callback_query.answer()


async def add_product_process(message: types.Message, state: FSMContext):
    """Обработка данных нового продукта - упрощенный формат"""
    if message.from_user.id != ADMIN_ID:
        return

    try:
        text = message.text.strip()
        lines = [line.strip() for line in text.split('\n') if line.strip()]

        # Проверяем минимальное количество строк
        if len(lines) < 5:
            await message.answer(
                "❌ Недостаточно данных. Нужно минимум 5 строк:\n\n"
                "1. ID продукта (только английские буквы и цифры)\n"
                "2. Название продукта\n"
                "3. Цена (только цифры)\n"
                "4. Текст на кнопке\n"
                "5. Длительность подписки в днях (только цифры)\n"
                "6+. Описание продукта (можно несколько строк)\n\n"
                "Пример:\n"
                "test_product\n"
                "Тестовый курс - 5000₽\n"
                "5000\n"
                "Купить курс 5000р\n"
                "30\n"
                "Описание моего курса\n"
                "Вторая строка описания"
            )
            return

        # Парсим данные
        product_data = {
            'product_id': lines[0],
            'name': lines[1],
            'price': int(lines[2]),
            'button_text': lines[3],
            'duration_days': int(lines[4]),
            'description': '\n'.join(lines[5:]) if len(lines) > 5 else "Описание отсутствует"
        }

        # Проверяем ID продукта
        if not product_data['product_id'].replace('_', '').isalnum():
            await message.answer("❌ ID продукта должен содержать только английские буквы, цифры и _")
            return

        # Проверяем, что цена и длительность - положительные числа
        if product_data['price'] <= 0:
            await message.answer("❌ Цена должна быть больше 0")
            return

        if product_data['duration_days'] <= 0:
            await message.answer("❌ Длительность должна быть больше 0 дней")
            return

        # Добавляем продукт
        success = await product_service.create_product(product_data)

        if success:
            # Удаляем старое сообщение с инструкцией
            try:
                await message.delete()
            except:
                pass

            success_text = (
                f"✅ Продукт успешно добавлен!\n\n"
                f"📝 Название: {product_data['name']}\n"
                f"💵 Цена: {product_data['price']} руб.\n"
                f"⏱️ Длительность: {product_data['duration_days']} дней\n"
                f"🆔 ID: {product_data['product_id']}"
            )

            await message.answer(success_text)

            # Возвращаем в меню управления продуктами
            products = await product_service.get_all_products()
            admin_text = f"📦 Управление продуктами\n\nВсего активных продуктов: {len(products)}"

            if products:
                admin_text += "\n\n📋 Список продуктов:\n"
                for i, product in enumerate(products, 1):
                    admin_text += f"{i}. {product['name']} - {product['price']} руб.\n"

            await message.answer(admin_text, reply_markup=get_admin_products_menu())
        else:
            await message.answer("❌ Ошибка при добавлении продукта в базу данных")

        await state.clear()

    except ValueError as e:
        await message.answer(
            "❌ Ошибка в числах. Проверьте:\n"
            "- Цена должна быть числом (например: 5000)\n"
            "- Длительность должна быть числом (например: 30)\n\n"
            f"Ошибка: {e}"
        )
    except Exception as e:
        await message.answer(f"❌ Неизвестная ошибка: {e}")


async def list_products(callback_query: types.CallbackQuery):
    """Показать детальный список продуктов"""
    if callback_query.from_user.id != ADMIN_ID:
        await callback_query.answer("⛔ Нет доступа")
        return

    try:
        products = await product_service.get_all_products()

        if not products:
            # Если список пустой, отправляем новое сообщение
            await callback_query.message.edit_text(
                "📭 Продукты отсутствуют",
                reply_markup=get_admin_products_menu()
            )
            return

        products_text = "📦 Детальный список продуктов:\n\n"

        for product in products:
            products_text += f"🆔 ID: {product['product_id']}\n"
            products_text += f"📝 Название: {product['name']}\n"
            products_text += f"💵 Цена: {product['price']} руб.\n"
            products_text += f"⏱️ Длительность: {product['duration_days']} дней\n"
            products_text += f"📅 Создан: {product['created_at'].strftime('%d.%m.%Y')}\n"
            products_text += "─" * 30 + "\n"

        # Проверяем, изменился ли текст
        current_text = callback_query.message.text or ""
        if products_text.strip() != current_text.strip():
            await callback_query.message.edit_text(products_text, reply_markup=get_admin_products_menu())
        else:
            # Если текст не изменился, просто отвечаем без редактирования
            await callback_query.answer("✅ Список актуален")

    except Exception as e:
        # Если ошибка "message not modified", просто отвечаем
        if "message is not modified" in str(e):
            await callback_query.answer("✅ Список актуален")
        else:
            await callback_query.answer(f"❌ Ошибка: {e}")


# === РЕДАКТИРОВАНИЕ ПРОДУКТОВ ===

async def edit_product_start(callback_query: types.CallbackQuery, state: FSMContext):
    """Начало редактирования продукта - выбор продукта"""
    if callback_query.from_user.id != ADMIN_ID:
        await callback_query.answer("⛔ Нет доступа")
        return

    products = await product_service.get_all_products()

    if not products:
        await callback_query.message.edit_text(
            "📭 Нет продуктов для редактирования",
            reply_markup=get_admin_products_menu()
        )
        return

    builder = InlineKeyboardBuilder()

    for product in products:
        builder.add(types.InlineKeyboardButton(
            text=f"✏️ {product['name']}",
            callback_data=f"edit_select_{product['product_id']}"
        ))

    builder.add(types.InlineKeyboardButton(text="🔙 Назад", callback_data="admin_products"))
    builder.adjust(1)

    await callback_query.message.edit_text(
        "✏️ Выберите продукт для редактирования:",
        reply_markup=builder.as_markup()
    )
    await state.set_state(AdminStates.selecting_product_to_edit)
    await callback_query.answer()


async def edit_product_select(callback_query: types.CallbackQuery, state: FSMContext):
    """Выбор поля для редактирования"""
    if callback_query.from_user.id != ADMIN_ID:
        await callback_query.answer("⛔ Нет доступа")
        return

    product_id = callback_query.data.replace('edit_select_', '')
    product = await product_service.get_product(product_id)

    if not product:
        await callback_query.answer("❌ Продукт не найден")
        return

    # Сохраняем данные продукта в состоянии
    await state.update_data(
        editing_product_id=product_id,
        editing_product_name=product['name']
    )

    product_info = (
        f"✏️ Редактирование продукта:\n\n"
        f"📝 {product['name']}\n"
        f"💵 {product['price']} руб.\n"
        f"⏱️ {product['duration_days']} дней\n"
        f"🆔 {product['product_id']}\n\n"
        f"Выберите что хотите изменить:"
    )

    builder = InlineKeyboardBuilder()
    builder.add(
        types.InlineKeyboardButton(text="📝 Название", callback_data="edit_field_name"),
        types.InlineKeyboardButton(text="💵 Цена", callback_data="edit_field_price"),
        types.InlineKeyboardButton(text="⏱️ Длительность", callback_data="edit_field_duration"),
        types.InlineKeyboardButton(text="🆔 ID продукта", callback_data="edit_field_product_id"),
        types.InlineKeyboardButton(text="📋 Текст кнопки", callback_data="edit_field_button_text"),
        types.InlineKeyboardButton(text="📄 Описание", callback_data="edit_field_description"),
        types.InlineKeyboardButton(text="🔙 Назад к списку", callback_data="edit_product_list")
    )
    builder.adjust(1)

    await callback_query.message.edit_text(product_info, reply_markup=builder.as_markup())
    await state.set_state(AdminStates.editing_product)
    await callback_query.answer()


async def edit_product_field_start(callback_query: types.CallbackQuery, state: FSMContext):
    """Начало редактирования конкретного поля"""
    if callback_query.from_user.id != ADMIN_ID:
        await callback_query.answer("⛔ Нет доступа")
        return

    field = callback_query.data.replace('edit_field_', '')
    state_data = await state.get_data()
    product_id = state_data.get('editing_product_id')

    if not product_id:
        await callback_query.answer("❌ Ошибка: продукт не выбран")
        return

    product = await product_service.get_product(product_id)
    if not product:
        await callback_query.answer("❌ Продукт не найден")
        return

    field_names = {
        'name': 'название',
        'price': 'цену',
        'duration': 'длительность',
        'product_id': 'ID продукта',
        'button_text': 'текст кнопки',
        'description': 'описание'
    }

    field_current_values = {
        'name': f"Текущее название: {product['name']}",
        'price': f"Текущая цена: {product['price']} руб.",
        'duration': f"Текущая длительность: {product['duration_days']} дней",
        'product_id': f"Текущий ID: {product['product_id']}",
        'button_text': f"Текущий текст кнопки: {product['button_text']}",
        'description': f"Текущее описание:\n{product['description'][:100]}..." if len(
            product['description']) > 100 else f"Текущее описание:\n{product['description']}"
    }

    instruction_text = (
        f"✏️ Редактирование {field_names[field]}\n\n"
        f"{field_current_values[field]}\n\n"
    )

    if field == 'name':
        instruction_text += "Введите новое название продукта:"
    elif field == 'price':
        instruction_text += "Введите новую цену (только цифры):"
    elif field == 'duration':
        instruction_text += "Введите новую длительность в днях (только цифры):"
    elif field == 'product_id':
        instruction_text += "Введите новый ID продукта (английские буквы и цифры):"
    elif field == 'button_text':
        instruction_text += "Введите новый текст для кнопки:"
    elif field == 'description':
        instruction_text += "Введите новое описание продукта:"

    await state.update_data(editing_field=field)

    builder = InlineKeyboardBuilder()
    builder.add(types.InlineKeyboardButton(text="🔙 Отмена", callback_data=f"edit_select_{product_id}"))

    await callback_query.message.edit_text(instruction_text, reply_markup=builder.as_markup())
    await state.set_state(AdminStates.editing_product_field)
    await callback_query.answer()


async def edit_product_field_process(message: types.Message, state: FSMContext):
    """Обработка нового значения поля"""
    if message.from_user.id != ADMIN_ID:
        return

    try:
        state_data = await state.get_data()
        product_id = state_data.get('editing_product_id')
        field = state_data.get('editing_field')

        if not product_id or not field:
            await message.answer("❌ Ошибка: данные не найдены")
            await state.clear()
            return

        product = await product_service.get_product(product_id)
        if not product:
            await message.answer("❌ Продукт не найден")
            await state.clear()
            return

        new_value = message.text.strip()
        update_data = {}

        # Валидация и преобразование данных
        if field == 'price':
            try:
                new_value = int(new_value)
                if new_value <= 0:
                    await message.answer("❌ Цена должна быть больше 0")
                    return
                update_data['price'] = new_value
            except ValueError:
                await message.answer("❌ Цена должна быть числом")
                return

        elif field == 'duration':
            try:
                new_value = int(new_value)
                if new_value <= 0:
                    await message.answer("❌ Длительность должна быть больше 0 дней")
                    return
                update_data['duration_days'] = new_value
            except ValueError:
                await message.answer("❌ Длительность должна быть числом")
                return

        elif field == 'product_id':
            if not new_value.replace('_', '').isalnum():
                await message.answer("❌ ID продукта должен содержать только английские буквы, цифры и _")
                return
            update_data['product_id'] = new_value

        elif field == 'name':
            update_data['name'] = new_value

        elif field == 'button_text':
            update_data['button_text'] = new_value

        elif field == 'description':
            update_data['description'] = new_value

        # Обновляем продукт
        success = await product_service.update_product(product_id, update_data)

        if success:
            # Удаляем сообщение с вводом
            try:
                await message.delete()
            except:
                pass

            field_names = {
                'name': 'Название',
                'price': 'Цена',
                'duration': 'Длительность',
                'product_id': 'ID продукта',
                'button_text': 'Текст кнопки',
                'description': 'Описание'
            }

            success_text = f"✅ {field_names[field]} успешно обновлено!\n\n"

            # Если изменился ID, показываем новый ID
            if field == 'product_id':
                product_id = new_value  # Обновляем ID для возврата к редактированию
                success_text += f"🆔 Новый ID: {new_value}\n\n"

            success_text += f"📝 Продукт: {product['name']}\n💵 Цена: {product['price']} руб."

            await message.answer(success_text)

            # Возвращаем к редактированию этого продукта
            updated_product = await product_service.get_product(product_id)
            if updated_product:
                product_info = (
                    f"✏️ Редактирование продукта:\n\n"
                    f"📝 {updated_product['name']}\n"
                    f"💵 {updated_product['price']} руб.\n"
                    f"⏱️ {updated_product['duration_days']} дней\n"
                    f"🆔 {updated_product['product_id']}\n\n"
                    f"Выберите что хотите изменить:"
                )

                builder = InlineKeyboardBuilder()
                builder.add(
                    types.InlineKeyboardButton(text="📝 Название", callback_data="edit_field_name"),
                    types.InlineKeyboardButton(text="💵 Цена", callback_data="edit_field_price"),
                    types.InlineKeyboardButton(text="⏱️ Длительность", callback_data="edit_field_duration"),
                    types.InlineKeyboardButton(text="🆔 ID продукта", callback_data="edit_field_product_id"),
                    types.InlineKeyboardButton(text="📋 Текст кнопки", callback_data="edit_field_button_text"),
                    types.InlineKeyboardButton(text="📄 Описание", callback_data="edit_field_description"),
                    types.InlineKeyboardButton(text="🔙 Назад к списку", callback_data="edit_product_list")
                )
                builder.adjust(1)

                await message.answer(product_info, reply_markup=builder.as_markup())
                await state.set_state(AdminStates.editing_product)
            else:
                await message.answer("❌ Ошибка при загрузке обновленного продукта")
                await state.clear()

        else:
            await message.answer("❌ Ошибка при обновлении продукта")
            await state.clear()

    except Exception as e:
        await message.answer(f"❌ Ошибка при обновлении: {e}")
        await state.clear()


# === УДАЛЕНИЕ ПРОДУКТОВ ===

async def delete_product_list(callback_query: types.CallbackQuery, state: FSMContext):
    """Выбор продукта для удаления"""
    if callback_query.from_user.id != ADMIN_ID:
        await callback_query.answer("⛔ Нет доступа")
        return

    products = await product_service.get_all_products()

    if not products:
        await callback_query.message.edit_text(
            "📭 Нет продуктов для удаления",
            reply_markup=get_admin_products_menu()
        )
        return

    builder = InlineKeyboardBuilder()

    for product in products:
        builder.add(types.InlineKeyboardButton(
            text=f"🗑️ {product['name']}",
            callback_data=f"delete_{product['product_id']}"
        ))

    builder.add(types.InlineKeyboardButton(text="🔙 Назад", callback_data="admin_products"))
    builder.adjust(1)

    await callback_query.message.edit_text(
        "🗑️ Выберите продукт для удаления:",
        reply_markup=builder.as_markup()
    )
    await callback_query.answer()


async def delete_product_confirm(callback_query: types.CallbackQuery):
    """Подтверждение удаления продукта"""
    if callback_query.from_user.id != ADMIN_ID:
        await callback_query.answer("⛔ Нет доступа")
        return

    product_id = callback_query.data.replace('delete_', '')
    product = await product_service.get_product(product_id)

    if not product:
        await callback_query.answer("❌ Продукт не найден")
        return

    builder = InlineKeyboardBuilder()
    builder.add(
        types.InlineKeyboardButton(
            text="✅ Да, удалить",
            callback_data=f"confirm_delete_{product_id}"
        ),
        types.InlineKeyboardButton(
            text="❌ Отмена",
            callback_data="admin_products"
        )
    )
    builder.adjust(1)

    await callback_query.message.edit_text(
        f"🗑️ Вы уверены, что хотите удалить продукт?\n\n"
        f"📝 {product['name']}\n"
        f"💵 {product['price']} руб.",
        reply_markup=builder.as_markup()
    )
    await callback_query.answer()


async def delete_product_final(callback_query: types.CallbackQuery):
    """Финальное удаление продукта"""
    if callback_query.from_user.id != ADMIN_ID:
        await callback_query.answer("⛔ Нет доступа")
        return

    product_id = callback_query.data.replace('confirm_delete_', '')
    product = await product_service.get_product(product_id)

    if not product:
        await callback_query.answer("❌ Продукт не найден")
        return

    success = await product_service.delete_product(product_id)

    if success:
        await callback_query.message.edit_text(
            f"✅ Продукт '{product['name']}' успешно удален!",
            reply_markup=get_admin_products_menu()
        )
    else:
        await callback_query.message.edit_text(
            "❌ Ошибка при удалении продукта",
            reply_markup=get_admin_products_menu()
        )

    await callback_query.answer()


# === СТАТИСТИКА ===

async def admin_stats(callback_query: types.CallbackQuery):
    """Статистика"""
    if callback_query.from_user.id != ADMIN_ID:
        await callback_query.answer("⛔ Нет доступа")
        return

    stats = await db.get_statistics()

    stats_text = "📊 Статистика бота\n\n"
    stats_text += f"👥 Всего пользователей: {stats.get('total_users', 0)}\n"
    stats_text += f"📦 Активных подписок: {stats.get('active_subscriptions', 0)}\n"
    stats_text += f"💰 Общий доход: {stats.get('total_revenue', 0)} руб.\n\n"

    popular_products = stats.get('popular_products', [])
    if popular_products:
        stats_text += "🔥 Популярные продукты:\n"
        for i, product in enumerate(popular_products, 1):
            stats_text += f"{i}. {product['name']} - {product['sales_count']} продаж\n"
    else:
        stats_text += "📭 Пока нет данных о продажах"

    await callback_query.message.edit_text(
        stats_text,
        reply_markup=get_admin_stats_menu(stats)
    )
    await callback_query.answer()


# === НАСТРОЙКИ НАПОМИНАНИЙ ===

async def admin_reminders(callback_query: types.CallbackQuery):
    """Настройки напоминаний"""
    if callback_query.from_user.id != ADMIN_ID:
        await callback_query.answer("⛔ Нет доступа")
        return

    settings = await db.get_reminder_settings()

    if not settings:
        settings_text = "⏰ Настройки напоминаний\n\n❌ Настройки не найдены"
    else:
        settings_text = (
            "⏰ Настройки напоминаний\n\n"
            f"📅 Напоминать за: {settings['days_before']} дней\n"
            f"📝 Текст: {settings['reminder_text']}\n"
            f"🔔 Статус: {'Включено' if settings['is_active'] else 'Выключено'}"
        )

    await callback_query.message.edit_text(
        settings_text,
        reply_markup=get_admin_reminders_menu(settings)
    )
    await callback_query.answer()


async def edit_reminders_start(callback_query: types.CallbackQuery, state: FSMContext):
    """Начало редактирования напоминаний"""
    if callback_query.from_user.id != ADMIN_ID:
        await callback_query.answer("⛔ Нет доступа")
        return

    instruction_text = (
        "✏️ Редактирование настроек напоминаний\n\n"
        "Пришлите новые настройки в формате (2 строки):\n\n"
        "1. Количество дней до напоминания\n"
        "2. Текст напоминания\n\n"
        "Пример:\n"
        "3\n"
        "Напоминаем, что подписка заканчивается через {days} дней\n\n"
        "❗ Используйте {days} в тексте - оно заменится на количество дней"
    )

    await callback_query.message.edit_text(instruction_text, reply_markup=get_back_button("admin_reminders"))
    await state.set_state(AdminStates.editing_reminders)
    await callback_query.answer()


async def edit_reminders_process(message: types.Message, state: FSMContext):
    """Обработка новых настроек напоминаний - упрощенный формат"""
    if message.from_user.id != ADMIN_ID:
        return

    try:
        text = message.text.strip()
        lines = [line.strip() for line in text.split('\n') if line.strip()]

        # Проверяем количество строк
        if len(lines) < 2:
            await message.answer(
                "❌ Нужно 2 строки:\n\n"
                "1. Количество дней до напоминания\n"
                "2. Текст напоминания\n\n"
                "Пример:\n"
                "3\n"
                "Напоминаем, что подписка заканчивается через {days} дней"
            )
            return

        # Парсим данные
        try:
            days_before = int(lines[0])
        except ValueError:
            await message.answer("❌ Первая строка должна быть числом (количество дней)")
            return

        reminder_text = lines[1]

        # Проверяем, что текст содержит {days}
        if '{days}' not in reminder_text:
            await message.answer("❌ Текст должен содержать {days} для подстановки количества дней")
            return

        # Проверяем, что дни - положительное число
        if days_before <= 0:
            await message.answer("❌ Количество дней должно быть больше 0")
            return

        await db.update_reminder_settings(days_before, reminder_text)

        # Удаляем старое сообщение
        try:
            await message.delete()
        except:
            pass

        # Отправляем подтверждение
        success_text = (
            f"✅ Настройки напоминаний обновлены!\n\n"
            f"📅 Напоминать за: {days_before} дней\n"
            f"📝 Текст: {reminder_text}"
        )

        await message.answer(success_text)

        # Возвращаем в меню напоминаний
        settings = await db.get_reminder_settings()
        if settings:
            settings_text = (
                "⏰ Настройки напоминаний\n\n"
                f"📅 Напоминать за: {settings['days_before']} дней\n"
                f"📝 Текст: {settings['reminder_text']}\n"
                f"🔔 Статус: {'Включено' if settings['is_active'] else 'Выключено'}"
            )
        else:
            settings_text = "⏰ Настройки напоминаний\n\n❌ Настройки не найдены"

        await message.answer(settings_text, reply_markup=get_admin_reminders_menu(settings or {}))

        await state.clear()

    except Exception as e:
        await message.answer(f"❌ Ошибка при обновлении настроек: {e}")


async def setup_admin_handlers(dp):
    """Регистрация обработчиков админ-панели"""
    # Основные команды
    dp.message.register(cmd_admin, Command("admin"))
    dp.callback_query.register(admin_back, F.data == "admin_back")

    # Управление продуктами
    dp.callback_query.register(admin_products, F.data == "admin_products")
    dp.callback_query.register(add_product_start, F.data == "add_product")
    dp.message.register(add_product_process, AdminStates.adding_product)
    dp.callback_query.register(list_products, F.data == "list_products")

    # Редактирование продуктов
    dp.callback_query.register(edit_product_start, F.data == "edit_product_list")
    dp.callback_query.register(edit_product_select, F.data.startswith('edit_select_'))
    dp.callback_query.register(edit_product_field_start, F.data.startswith('edit_field_'))
    dp.message.register(edit_product_field_process, AdminStates.editing_product_field)

    # Удаление продуктов
    dp.callback_query.register(delete_product_list, F.data == "delete_product_list")
    dp.callback_query.register(delete_product_confirm, F.data.startswith('delete_'))
    dp.callback_query.register(delete_product_final, F.data.startswith('confirm_delete_'))

    # Статистика
    dp.callback_query.register(admin_stats, F.data == "admin_stats")

    # Напоминания
    dp.callback_query.register(admin_reminders, F.data == "admin_reminders")
    dp.callback_query.register(edit_reminders_start, F.data == "edit_reminders")
    dp.message.register(edit_reminders_process, AdminStates.editing_reminders)