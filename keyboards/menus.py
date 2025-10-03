from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
from services import product_service


# === ПОЛЬЗОВАТЕЛЬСКИЕ МЕНЮ ===

def get_main_menu():
    """Главное меню"""
    builder = InlineKeyboardBuilder()
    builder.add(
        InlineKeyboardButton(text="🛒 Перейти к покупке", callback_data="show_products"),
        InlineKeyboardButton(text="📋 Мои подписки", callback_data="my_subscriptions"),
        InlineKeyboardButton(text="🆘 Поддержка", callback_data="support")
    )
    builder.adjust(1)
    return builder.as_markup()


async def get_products_menu():
    """Меню продуктов"""
    builder = InlineKeyboardBuilder()
    products = await product_service.get_all_products()

    if not products:
        builder.add(InlineKeyboardButton(text="📭 Продукты временно отсутствуют", callback_data="no_products"))
    else:
        for product in products:
            builder.add(InlineKeyboardButton(
                text=product['name'],
                callback_data=f"product_{product['product_id']}"
            ))

    builder.add(InlineKeyboardButton(text="◀️ Назад", callback_data="back_to_main"))
    builder.adjust(1)
    return builder.as_markup()


async def get_payment_keyboard(product_id: str):
    """Клавиатура оплаты"""
    builder = InlineKeyboardBuilder()
    product = await product_service.get_product(product_id)

    if product:
        builder.add(InlineKeyboardButton(
            text=f"💳 {product['button_text']}",
            callback_data=f"pay_{product_id}"
        ))

    builder.add(InlineKeyboardButton(text="◀️ Назад к продуктам", callback_data="back_to_products"))
    builder.adjust(1)
    return builder.as_markup()


def get_back_button(callback_data: str):
    """Кнопка назад"""
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(text="◀️ Назад", callback_data=callback_data))
    return builder.as_markup()


# === АДМИН МЕНЮ ===

def get_admin_menu():
    """Главное админ-меню"""
    builder = InlineKeyboardBuilder()
    builder.add(
        InlineKeyboardButton(text="📦 Управление продуктами", callback_data="admin_products"),
        InlineKeyboardButton(text="📊 Статистика", callback_data="admin_stats"),
        InlineKeyboardButton(text="⏰ Настройки напоминаний", callback_data="admin_reminders"),
        InlineKeyboardButton(text="🔙 В главное меню", callback_data="back_to_main")
    )
    builder.adjust(1)
    return builder.as_markup()


def get_admin_products_menu():
    """Меню управления продуктами"""
    builder = InlineKeyboardBuilder()
    builder.add(
        InlineKeyboardButton(text="➕ Добавить продукт", callback_data="add_product"),
        InlineKeyboardButton(text="✏️ Редактировать продукт", callback_data="edit_product_list"),
        InlineKeyboardButton(text="📋 Список продуктов", callback_data="list_products"),
        InlineKeyboardButton(text="🗑️ Удалить продукт", callback_data="delete_product_list"),
        InlineKeyboardButton(text="🔙 Назад", callback_data="admin_back")
    )
    builder.adjust(1)
    return builder.as_markup()


def get_admin_stats_menu(stats: dict):
    """Меню статистики"""
    builder = InlineKeyboardBuilder()
    builder.add(
        InlineKeyboardButton(text="🔄 Обновить", callback_data="admin_stats"),
        InlineKeyboardButton(text="🔙 Назад", callback_data="admin_back")
    )
    builder.adjust(1)
    return builder.as_markup()


def get_admin_reminders_menu(settings: dict):
    """Меню настроек напоминаний"""
    builder = InlineKeyboardBuilder()
    builder.add(
        InlineKeyboardButton(text="✏️ Изменить настройки", callback_data="edit_reminders"),
        InlineKeyboardButton(text="🔄 Обновить", callback_data="admin_reminders"),
        InlineKeyboardButton(text="🔙 Назад", callback_data="admin_back")
    )
    builder.adjust(1)
    return builder.as_markup()