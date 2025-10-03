import asyncio
from typing import List, Dict
from database import db
from config import bot


class ReminderService:
    def __init__(self):
        self.is_running = False

    async def start_reminder_loop(self):
        """Запуск цикла напоминаний"""
        if self.is_running:
            return

        self.is_running = True
        print("🔔 Reminder service started")

        while self.is_running:
            try:
                await self.check_expiring_subscriptions()
                await asyncio.sleep(3600)  # Проверка каждый час
            except Exception as e:
                print(f"❌ Reminder service error: {e}")
                await asyncio.sleep(60)

    async def stop_reminder_loop(self):
        """Остановка цикла напоминаний"""
        self.is_running = False
        print("🔔 Reminder service stopped")

    async def check_expiring_subscriptions(self):
        """Проверка истекающих подписок"""
        try:
            settings = await db.get_reminder_settings()
            if not settings or not settings.get('is_active'):
                return

            days_before = settings.get('days_before', 3)
            expiring_subs = await db.get_expiring_subscriptions(days_before)

            for subscription in expiring_subs:
                await self.send_reminder(subscription, settings)
                await db.mark_reminder_sent(subscription['id'])

        except Exception as e:
            print(f"❌ Error checking expiring subscriptions: {e}")

    async def send_reminder(self, subscription: Dict, settings: Dict):
        """Отправка напоминания пользователю"""
        try:
            user_id = subscription['user_id']
            product_name = subscription['product_name']
            expiry_date = subscription['expiry_date']
            days_left = (expiry_date.date() - datetime.now().date()).days

            reminder_text = settings.get('reminder_text',
                                         'Напоминаем, что ваша подписка заканчивается через {days} дней')
            reminder_text = reminder_text.replace('{days}', str(days_left))

            message = (
                f"🔔 {reminder_text}\n\n"
                f"📦 Продукт: {product_name}\n"
                f"📅 Дата окончания: {expiry_date.strftime('%d.%m.%Y')}\n\n"
                f"Не забудьте продлить подписку!"
            )

            await bot.send_message(user_id, message)
            print(f"✅ Reminder sent to user {user_id} for product {product_name}")

        except Exception as e:
            print(f"❌ Error sending reminder: {e}")


reminder_service = ReminderService()