# database/models.py
import asyncpg
import logging
from typing import List, Dict, Optional
from datetime import datetime, timedelta
from config import DATABASE_URL

logger = logging.getLogger(__name__)


class Database:
    def __init__(self):
        self.pool: Optional[asyncpg.Pool] = None

    async def init_pool(self):
        """Инициализация пула соединений"""
        try:
            self.pool = await asyncpg.create_pool(DATABASE_URL, min_size=1, max_size=10)
            logger.info("✅ PostgreSQL pool initialized")
        except Exception as e:
            logger.error(f"❌ Database connection error: {e}")
            raise

    # === USER METHODS ===

    async def add_user(self, user_id: int, username: str, first_name: str, last_name: str):
        """Добавление/обновление пользователя"""
        try:
            async with self.pool.acquire() as conn:
                await conn.execute('''
                    INSERT INTO users (user_id, username, first_name, last_name)
                    VALUES ($1, $2, $3, $4)
                    ON CONFLICT (user_id) DO UPDATE SET
                    username = EXCLUDED.username,
                    first_name = EXCLUDED.first_name,
                    last_name = EXCLUDED.last_name,
                    updated_at = CURRENT_TIMESTAMP
                ''', user_id, username, first_name, last_name)
        except Exception as e:
            logger.error(f"❌ Error adding user: {e}")

    async def get_user(self, user_id: int) -> Optional[Dict]:
        """Получение пользователя"""
        try:
            async with self.pool.acquire() as conn:
                row = await conn.fetchrow('SELECT * FROM users WHERE user_id = $1', user_id)
                return dict(row) if row else None
        except Exception as e:
            logger.error(f"❌ Error getting user: {e}")
            return None

    async def get_all_users(self) -> List[Dict]:
        """Получение всех пользователей"""
        try:
            async with self.pool.acquire() as conn:
                rows = await conn.fetch('SELECT * FROM users ORDER BY created_at DESC')
                return [dict(row) for row in rows]
        except Exception as e:
            logger.error(f"❌ Error getting all users: {e}")
            return []

    async def get_users_count(self) -> int:
        """Получение количества пользователей"""
        try:
            async with self.pool.acquire() as conn:
                return await conn.fetchval('SELECT COUNT(*) FROM users')
        except Exception as e:
            logger.error(f"❌ Error getting users count: {e}")
            return 0

    # === EXTENDED USER METHODS ===

    async def update_user_info(self, user_id: int, email: str = None, phone: str = None):
        """Обновление информации о пользователе"""
        try:
            async with self.pool.acquire() as conn:
                query = '''
                    UPDATE users SET 
                    email = COALESCE($2, email),
                    phone = COALESCE($3, phone),
                    updated_at = CURRENT_TIMESTAMP
                    WHERE user_id = $1
                '''
                await conn.execute(query, user_id, email, phone)
        except Exception as e:
            logger.error(f"❌ Error updating user info: {e}")

    async def update_user_activity(self, user_id: int):
        """Обновление времени последней активности"""
        try:
            async with self.pool.acquire() as conn:
                await conn.execute(
                    'UPDATE users SET last_activity = CURRENT_TIMESTAMP WHERE user_id = $1',
                    user_id
                )
        except Exception as e:
            logger.error(f"❌ Error updating user activity: {e}")

    async def update_user_bot_status(self, user_id: int, status: str):
        """Обновление статуса пользователя в боте"""
        try:
            async with self.pool.acquire() as conn:
                await conn.execute(
                    'UPDATE users SET bot_status = $1 WHERE user_id = $2',
                    status, user_id
                )
        except Exception as e:
            logger.error(f"❌ Error updating user bot status: {e}")

    async def get_user_stats(self, user_id: int) -> Dict:
        """Получение статистики пользователя"""
        try:
            async with self.pool.acquire() as conn:
                # Основная информация о пользователе
                user_info = await conn.fetchrow('''
                    SELECT first_name, last_name, email, phone, bot_status, 
                           total_payments, total_spent, last_activity
                    FROM users WHERE user_id = $1
                ''', user_id)

                # Активные подписки
                active_subs = await conn.fetchval('''
                    SELECT COUNT(*) FROM subscriptions 
                    WHERE user_id = $1 AND status = 'active'
                ''', user_id)

                # История платежей
                payment_history = await conn.fetch('''
                    SELECT amount, status, created_at 
                    FROM payments 
                    WHERE user_id = $1 
                    ORDER BY created_at DESC 
                    LIMIT 10
                ''', user_id)

                return {
                    'user_info': dict(user_info) if user_info else {},
                    'active_subscriptions': active_subs,
                    'payment_history': [dict(row) for row in payment_history]
                }
        except Exception as e:
            logger.error(f"❌ Error getting user stats: {e}")
            return {}

    # === PRODUCT METHODS ===

    async def get_all_products(self) -> List[Dict]:
        """Получение всех активных продуктов"""
        try:
            async with self.pool.acquire() as conn:
                rows = await conn.fetch('SELECT * FROM products WHERE is_active = TRUE ORDER BY id')
                return [dict(row) for row in rows]
        except Exception as e:
            logger.error(f"❌ Error getting products: {e}")
            return []

    async def get_product(self, product_id: str) -> Optional[Dict]:
        """Получение продукта по ID"""
        try:
            async with self.pool.acquire() as conn:
                row = await conn.fetchrow(
                    'SELECT * FROM products WHERE product_id = $1 AND is_active = TRUE',
                    product_id
                )
                return dict(row) if row else None
        except Exception as e:
            logger.error(f"❌ Error getting product: {e}")
            return None

    async def add_product(self, product_data: Dict):
        """Добавление продукта"""
        try:
            async with self.pool.acquire() as conn:
                await conn.execute('''
                    INSERT INTO products (product_id, name, price, description, button_text, duration_days, is_active)
                    VALUES ($1, $2, $3, $4, $5, $6, TRUE)
                    ON CONFLICT (product_id) DO UPDATE SET
                    name = EXCLUDED.name,
                    price = EXCLUDED.price,
                    description = EXCLUDED.description,
                    button_text = EXCLUDED.button_text,
                    duration_days = EXCLUDED.duration_days,
                    is_active = TRUE,
                    updated_at = CURRENT_TIMESTAMP
                ''', product_data['product_id'], product_data['name'], product_data['price'],
                                   product_data['description'], product_data['button_text'],
                                   product_data.get('duration_days', 30))
        except Exception as e:
            logger.error(f"❌ Error adding product: {e}")
            raise

    async def update_product(self, product_id: str, update_data: Dict):
        """Обновление продукта"""
        try:
            async with self.pool.acquire() as conn:
                query = '''
                    UPDATE products SET 
                    name = COALESCE($2, name),
                    price = COALESCE($3, price),
                    description = COALESCE($4, description),
                    button_text = COALESCE($5, button_text),
                    duration_days = COALESCE($6, duration_days),
                    updated_at = CURRENT_TIMESTAMP
                    WHERE product_id = $1
                '''
                await conn.execute(
                    query, product_id,
                    update_data.get('name'),
                    update_data.get('price'),
                    update_data.get('description'),
                    update_data.get('button_text'),
                    update_data.get('duration_days')
                )
        except Exception as e:
            logger.error(f"❌ Error updating product: {e}")
            raise

    async def delete_product(self, product_id: str):
        """Удаление продукта (soft delete)"""
        try:
            async with self.pool.acquire() as conn:
                await conn.execute('UPDATE products SET is_active = FALSE WHERE product_id = $1', product_id)
        except Exception as e:
            logger.error(f"❌ Error deleting product: {e}")
            raise

    async def get_products_count(self) -> int:
        """Получение количества активных продуктов"""
        try:
            async with self.pool.acquire() as conn:
                return await conn.fetchval('SELECT COUNT(*) FROM products WHERE is_active = TRUE')
        except Exception as e:
            logger.error(f"❌ Error getting products count: {e}")
            return 0

    # === EXTENDED SUBSCRIPTION METHODS ===

    async def create_subscription_with_status(self, user_id: int, product_id: str,
                                              email: str = None, status: str = 'new'):
        """Создание подписки со статусом"""
        try:
            async with self.pool.acquire() as conn:
                product = await self.get_product(product_id)
                if not product:
                    raise ValueError(f"Product {product_id} not found")

                duration_days = product.get('duration_days', 30)
                expiry_date = datetime.now() + timedelta(days=duration_days)

                await conn.execute('''
                    INSERT INTO subscriptions 
                    (user_id, product_id, expiry_date, email, payment_status, status)
                    VALUES ($1, $2, $3, $4, $5, $6)
                ''', user_id, product_id, expiry_date, email, status, status)
        except Exception as e:
            logger.error(f"❌ Error creating subscription with status: {e}")
            raise

    async def add_subscription(self, user_id: int, product_id: str, payment_id: str = None):
        """Добавление подписки (старый метод для обратной совместимости)"""
        try:
            async with self.pool.acquire() as conn:
                product = await self.get_product(product_id)
                if not product:
                    raise ValueError(f"Product {product_id} not found")

                duration_days = product.get('duration_days', 30)
                expiry_date = datetime.now() + timedelta(days=duration_days)

                await conn.execute('''
                    INSERT INTO subscriptions (user_id, product_id, expiry_date, payment_id, status, payment_status)
                    VALUES ($1, $2, $3, $4, 'active', 'paid')
                ''', user_id, product_id, expiry_date, payment_id)
        except Exception as e:
            logger.error(f"❌ Error adding subscription: {e}")
            raise

    async def update_subscription_status(self, subscription_id: int, status: str,
                                         payment_status: str = None, unsubscribe_reason: str = None):
        """Обновление статуса подписки"""
        try:
            async with self.pool.acquire() as conn:
                query = '''
                    UPDATE subscriptions SET 
                    status = $2,
                    payment_status = COALESCE($3, payment_status),
                    unsubscribe_reason = COALESCE($4, unsubscribe_reason),
                    unsubscribe_date = CASE WHEN $2 = 'unsubscribed' THEN CURRENT_TIMESTAMP ELSE unsubscribe_date END,
                    updated_at = CURRENT_TIMESTAMP
                    WHERE id = $1
                '''
                await conn.execute(query, subscription_id, status, payment_status, unsubscribe_reason)
        except Exception as e:
            logger.error(f"❌ Error updating subscription status: {e}")
            raise

    async def get_user_subscriptions(self, user_id: int) -> List[Dict]:
        """Получение подписок пользователя"""
        try:
            async with self.pool.acquire() as conn:
                rows = await conn.fetch('''
                    SELECT s.*, p.name as product_name, p.price 
                    FROM subscriptions s
                    JOIN products p ON s.product_id = p.product_id
                    WHERE s.user_id = $1 AND s.status = 'active'
                    ORDER BY s.purchase_date DESC
                ''', user_id)
                return [dict(row) for row in rows]
        except Exception as e:
            logger.error(f"❌ Error getting user subscriptions: {e}")
            return []

    async def get_subscriptions_by_status(self, status: str) -> List[Dict]:
        """Получение подписок по статусу"""
        try:
            async with self.pool.acquire() as conn:
                rows = await conn.fetch('''
                    SELECT s.*, u.first_name, u.last_name, u.email as user_email, 
                           u.username, p.name as product_name, p.price
                    FROM subscriptions s
                    JOIN users u ON s.user_id = u.user_id
                    JOIN products p ON s.product_id = p.product_id
                    WHERE s.status = $1
                    ORDER BY s.created_at DESC
                ''', status)
                return [dict(row) for row in rows]
        except Exception as e:
            logger.error(f"❌ Error getting subscriptions by status: {e}")
            return []

    async def get_user_subscriptions_detailed(self, user_id: int) -> List[Dict]:
        """Получение детальной информации о подписках пользователя"""
        try:
            async with self.pool.acquire() as conn:
                rows = await conn.fetch('''
                    SELECT s.*, p.name as product_name, p.price, p.description,
                           p.duration_days, u.email as user_email
                    FROM subscriptions s
                    JOIN products p ON s.product_id = p.product_id
                    JOIN users u ON s.user_id = u.user_id
                    WHERE s.user_id = $1
                    ORDER BY s.created_at DESC
                ''', user_id)
                return [dict(row) for row in rows]
        except Exception as e:
            logger.error(f"❌ Error getting user subscriptions detailed: {e}")
            return []

    async def get_all_subscriptions(self) -> List[Dict]:
        """Получение всех подписок"""
        try:
            async with self.pool.acquire() as conn:
                rows = await conn.fetch('''
                    SELECT s.*, u.first_name, u.username, p.name as product_name, p.price
                    FROM subscriptions s
                    JOIN users u ON s.user_id = u.user_id
                    JOIN products p ON s.product_id = p.product_id
                    ORDER BY s.purchase_date DESC
                ''')
                return [dict(row) for row in rows]
        except Exception as e:
            logger.error(f"❌ Error getting all subscriptions: {e}")
            return []

    async def get_active_subscriptions_count(self) -> int:
        """Получение количества активных подписок"""
        try:
            async with self.pool.acquire() as conn:
                return await conn.fetchval('SELECT COUNT(*) FROM subscriptions WHERE status = $1', 'active')
        except Exception as e:
            logger.error(f"❌ Error getting active subscriptions count: {e}")
            return 0

    # === PAYMENT METHODS ===

    async def create_payment(self, user_id: int, product_id: str, amount: int,
                             payment_method: str = None, external_id: str = None) -> int:
        """Создание записи о платеже"""
        try:
            async with self.pool.acquire() as conn:
                payment_id = await conn.fetchval('''
                    INSERT INTO payments 
                    (user_id, product_id, amount, payment_method, external_payment_id, status)
                    VALUES ($1, $2, $3, $4, $5, 'pending')
                    RETURNING id
                ''', user_id, product_id, amount, payment_method, external_id)
                return payment_id
        except Exception as e:
            logger.error(f"❌ Error creating payment: {e}")
            raise

    async def update_payment_status(self, payment_id: int, status: str, external_id: str = None):
        """Обновление статуса платежа"""
        try:
            async with self.pool.acquire() as conn:
                await conn.execute('''
                    UPDATE payments 
                    SET status = $1, external_payment_id = COALESCE($2, external_payment_id),
                    updated_at = CURRENT_TIMESTAMP
                    WHERE id = $3
                ''', status, external_id, payment_id)

                # Если платеж успешный, обновляем статистику пользователя
                if status == 'success':
                    await conn.execute('''
                        UPDATE users 
                        SET total_payments = total_payments + 1,
                        total_spent = total_spent + (SELECT amount FROM payments WHERE id = $1)
                        WHERE user_id = (SELECT user_id FROM payments WHERE id = $1)
                    ''', payment_id)
        except Exception as e:
            logger.error(f"❌ Error updating payment status: {e}")
            raise

    async def get_payment_history(self, user_id: int) -> List[Dict]:
        """Получение истории платежей пользователя"""
        try:
            async with self.pool.acquire() as conn:
                rows = await conn.fetch('''
                    SELECT p.*, pr.name as product_name
                    FROM payments p
                    JOIN products pr ON p.product_id = pr.product_id
                    WHERE p.user_id = $1
                    ORDER BY p.created_at DESC
                ''', user_id)
                return [dict(row) for row in rows]
        except Exception as e:
            logger.error(f"❌ Error getting payment history: {e}")
            return []

    # === STATISTICS METHODS ===

    async def get_statistics(self) -> Dict:
        """Получение базовой статистики"""
        try:
            async with self.pool.acquire() as conn:
                # Общее количество пользователей
                total_users = await conn.fetchval('SELECT COUNT(*) FROM users')

                # Количество активных подписок
                active_subs = await conn.fetchval('SELECT COUNT(*) FROM subscriptions WHERE status = $1', 'active')

                # Общий доход
                total_revenue = await conn.fetchval('''
                    SELECT COALESCE(SUM(p.price), 0) 
                    FROM subscriptions s
                    JOIN products p ON s.product_id = p.product_id
                    WHERE s.status = $1
                ''', 'active')

                # Популярные продукты
                popular_products = await conn.fetch('''
                    SELECT p.name, COUNT(s.id) as sales_count
                    FROM subscriptions s
                    JOIN products p ON s.product_id = p.product_id
                    GROUP BY p.name
                    ORDER BY sales_count DESC
                    LIMIT 5
                ''')

                return {
                    'total_users': total_users,
                    'active_subscriptions': active_subs,
                    'total_revenue': total_revenue,
                    'popular_products': [dict(row) for row in popular_products]
                }
        except Exception as e:
            logger.error(f"❌ Error getting statistics: {e}")
            return {}

    async def get_advanced_statistics(self) -> Dict:
        """Получение расширенной статистики"""
        try:
            async with self.pool.acquire() as conn:
                # Статистика по статусам подписок
                subscription_stats = await conn.fetch('''
                    SELECT status, COUNT(*) as count
                    FROM subscriptions 
                    GROUP BY status
                ''')

                # Статистика по статусам платежей
                payment_stats = await conn.fetch('''
                    SELECT status, COUNT(*) as count, COALESCE(SUM(amount), 0) as total_amount
                    FROM payments 
                    GROUP BY status
                ''')

                # Статистика по пользователям
                user_stats = await conn.fetch('''
                    SELECT 
                        COUNT(*) as total_users,
                        COUNT(CASE WHEN bot_status = 'active' THEN 1 END) as active_users,
                        COUNT(CASE WHEN bot_status = 'inactive' THEN 1 END) as inactive_users,
                        COUNT(CASE WHEN last_activity >= CURRENT_DATE - INTERVAL '7 days' THEN 1 END) as recent_users
                    FROM users
                ''')

                # Топ пользователей по тратам
                top_spenders = await conn.fetch('''
                    SELECT first_name, last_name, username, total_spent
                    FROM users 
                    WHERE total_spent > 0
                    ORDER BY total_spent DESC 
                    LIMIT 10
                ''')

                return {
                    'subscription_stats': [dict(row) for row in subscription_stats],
                    'payment_stats': [dict(row) for row in payment_stats],
                    'user_stats': dict(user_stats[0]) if user_stats else {},
                    'top_spenders': [dict(row) for row in top_spenders]
                }
        except Exception as e:
            logger.error(f"❌ Error getting advanced statistics: {e}")
            return {}

    # === REMINDER METHODS ===

    async def get_reminder_settings(self) -> Optional[Dict]:
        """Получение настроек напоминаний"""
        try:
            async with self.pool.acquire() as conn:
                row = await conn.fetchrow('SELECT * FROM reminder_settings WHERE is_active = TRUE LIMIT 1')
                return dict(row) if row else None
        except Exception as e:
            logger.error(f"❌ Error getting reminder settings: {e}")
            return None

    async def update_reminder_settings(self, days_before: int, reminder_text: str):
        """Обновление настроек напоминаний"""
        try:
            async with self.pool.acquire() as conn:
                await conn.execute('''
                    UPDATE reminder_settings 
                    SET days_before = $1, reminder_text = $2
                    WHERE is_active = TRUE
                ''', days_before, reminder_text)
        except Exception as e:
            logger.error(f"❌ Error updating reminder settings: {e}")
            raise

    async def get_expiring_subscriptions(self, days_before: int = 3) -> List[Dict]:
        """Получение подписок, которые скоро истекают"""
        try:
            async with self.pool.acquire() as conn:
                expiry_threshold = datetime.now() + timedelta(days=days_before)
                rows = await conn.fetch('''
                    SELECT s.*, u.user_id, u.first_name, u.username, p.name as product_name
                    FROM subscriptions s
                    JOIN users u ON s.user_id = u.user_id
                    JOIN products p ON s.product_id = p.product_id
                    WHERE s.expiry_date <= $1 
                    AND s.status = 'active'
                    AND s.reminder_sent = FALSE
                    ORDER BY s.expiry_date ASC
                ''', expiry_threshold)
                return [dict(row) for row in rows]
        except Exception as e:
            logger.error(f"❌ Error getting expiring subscriptions: {e}")
            return []

    async def mark_reminder_sent(self, subscription_id: int):
        """Отметка, что напоминание отправлено"""
        try:
            async with self.pool.acquire() as conn:
                await conn.execute('UPDATE subscriptions SET reminder_sent = TRUE WHERE id = $1', subscription_id)
        except Exception as e:
            logger.error(f"❌ Error marking reminder sent: {e}")

    async def get_subscriptions_expiring_soon(self) -> List[Dict]:
        """Получение подписок, истекающих в ближайшие 7 дней"""
        try:
            async with self.pool.acquire() as conn:
                expiry_threshold = datetime.now() + timedelta(days=7)
                rows = await conn.fetch('''
                    SELECT 
                        s.*,
                        u.first_name,
                        u.username,
                        p.name as product_name,
                        (s.expiry_date::date - CURRENT_DATE) as days_until_expiry
                    FROM subscriptions s
                    JOIN users u ON s.user_id = u.user_id
                    JOIN products p ON s.product_id = p.product_id
                    WHERE s.expiry_date <= $1 
                    AND s.status = 'active'
                    ORDER BY s.expiry_date ASC
                ''', expiry_threshold)
                return [dict(row) for row in rows]
        except Exception as e:
            logger.error(f"❌ Error getting subscriptions expiring soon: {e}")
            return []

    # === UTILITY METHODS ===

    async def check_database_connection(self) -> bool:
        """Проверка подключения к базе данных"""
        try:
            async with self.pool.acquire() as conn:
                await conn.fetchval('SELECT 1')
                return True
        except Exception as e:
            logger.error(f"❌ Database connection check failed: {e}")
            return False

    async def get_database_size(self) -> str:
        """Получение размера базы данных"""
        try:
            async with self.pool.acquire() as conn:
                size = await conn.fetchval('''
                    SELECT pg_size_pretty(pg_database_size(current_database()))
                ''')
                return size
        except Exception as e:
            logger.error(f"❌ Error getting database size: {e}")
            return "Unknown"

    async def cleanup_old_data(self, days: int = 30):
        """Очистка старых данных"""
        try:
            async with self.pool.acquire() as conn:
                # Архивируем старые неактивные подписки
                deleted_count = await conn.fetchval('''
                    DELETE FROM subscriptions 
                    WHERE status != 'active' 
                    AND updated_at < CURRENT_DATE - INTERVAL '$1 days'
                ''', days)
                logger.info(f"🧹 Cleaned up {deleted_count} old subscriptions")
        except Exception as e:
            logger.error(f"❌ Error cleaning up old data: {e}")