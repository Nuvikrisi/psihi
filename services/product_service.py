from typing import List, Dict, Optional
from database import db


class ProductService:
    def __init__(self):
        self.cache = {}

    async def get_all_products(self) -> List[Dict]:
        """Получение всех активных продуктов"""
        print("🔄 Getting all products from database...")  # DEBUG
        products = await db.get_all_products()
        print(f"✅ Found {len(products)} products")  # DEBUG
        for product in products:
            print(f"   - {product['name']} (ID: {product['product_id']}, Active: {product.get('is_active', True)})")
        return products

    async def get_product(self, product_id: str) -> Optional[Dict]:
        """Получение продукта по ID"""
        if product_id in self.cache:
            return self.cache[product_id]

        product = await db.get_product(product_id)
        if product:
            self.cache[product_id] = product
        return product

    async def create_product(self, product_data: Dict) -> bool:
        """Создание нового продукта"""
        try:
            print(f"🔄 Creating product: {product_data}")  # DEBUG

            required_fields = ['product_id', 'name', 'price', 'description', 'button_text']
            for field in required_fields:
                if field not in product_data:
                    raise ValueError(f"Missing required field: {field}")

            await db.add_product(product_data)
            self.cache.clear()
            print("✅ Product created successfully")  # DEBUG
            return True
        except Exception as e:
            print(f"❌ Error creating product: {e}")  # DEBUG
            return False

    async def update_product(self, product_id: str, update_data: Dict) -> bool:
        """Обновление продукта"""
        try:
            product = await self.get_product(product_id)
            if not product:
                return False

            await db.update_product(product_id, update_data)
            self.cache.clear()
            return True
        except Exception as e:
            print(f"Error updating product: {e}")
            return False

    async def delete_product(self, product_id: str) -> bool:
        """Удаление продукта"""
        try:
            await db.delete_product(product_id)
            if product_id in self.cache:
                del self.cache[product_id]
            return True
        except Exception as e:
            print(f"Error deleting product: {e}")
            return False

    async def get_products_count(self) -> int:
        """Получение количества активных продуктов"""
        products = await self.get_all_products()
        return len(products)


product_service = ProductService()