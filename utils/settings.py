from database.db import db

class Settings:
    """مدير الإعدادات - يقرأ من قاعدة البيانات مع fallback للـ .env"""
    
    def __init__(self):
        self._cache = {}
    
    async def get(self, guild_id: int, key: str, default=None):
        """الحصول على إعداد من قاعدة البيانات"""
        cache_key = f'{guild_id}_{key}'
        if cache_key in self._cache:
            return self._cache[cache_key]
        
        value = await db.get_setting(guild_id, key, default)
        if value is not None:
            self._cache[cache_key] = value
        return value
    
    async def set(self, guild_id: int, key: str, value):
        """تعيين إعداد في قاعدة البيانات"""
        await db.set_setting(guild_id, key, value)
        cache_key = f'{guild_id}_{key}'
        self._cache[cache_key] = value
    
    async def delete(self, guild_id: int, key: str):
        """حذف إعداد"""
        await db.delete_setting(guild_id, key)
        cache_key = f'{guild_id}_{key}'
        self._cache.pop(cache_key, None)
    
    async def get_all(self, guild_id: int):
        """الحصول على جميع الإعدادات"""
        return await db.get_all_settings(guild_id)
    
    def clear_cache(self, guild_id: int = None):
        """مسح الكاش"""
        if guild_id:
            self._cache = {k: v for k, v in self._cache.items() if not k.startswith(str(guild_id))}
        else:
            self._cache.clear()
    
    # Convenience methods for common settings
    async def get_owner(self, guild_id: int) -> int:
        """الحصول على معرف مالك البوت"""
        value = await self.get(guild_id, 'bot_owner')
        return int(value) if value else None
    
    async def is_owner(self, guild_id: int, user_id: int) -> bool:
        """التحقق إذا كان المستخدم مالك البوت"""
        owner_id = await self.get_owner(guild_id)
        return user_id == owner_id
    
    async def is_admin(self, guild_id: int, user_id: int, user_roles: list) -> bool:
        """التحقق إذا كان المستخدم إداري"""
        # Check if owner
        if await self.is_owner(guild_id, user_id):
            return True
        
        # Check admin roles
        admin_roles_str = await self.get(guild_id, 'admin_roles', '')
        if not admin_roles_str:
            return False
        
        admin_role_ids = [int(r.strip()) for r in admin_roles_str.split(',') if r.strip()]
        return any(role_id in admin_role_ids for role_id in user_roles)
    
    async def get_currency(self, guild_id: int) -> str:
        """الحصول على العملة"""
        return await self.get(guild_id, 'currency', 'ج.م')
    
    async def get_payment_info(self, guild_id: int) -> str:
        """الحصول على معلومات الدفع"""
        return await self.get(guild_id, 'payment_info', '')
    
    async def get_ticket_category(self, guild_id: int) -> int:
        """الحصول على كاتغوري التكتات"""
        value = await self.get(guild_id, 'ticket_category')
        return int(value) if value else None
    
    async def get_ticket_support_role(self, guild_id: int) -> int:
        """الحصول على رتبة الدعم"""
        value = await self.get(guild_id, 'ticket_support_role')
        return int(value) if value else None
    
    async def get_ticket_log_channel(self, guild_id: int) -> int:
        """الحصول على روم لوق التكتات"""
        value = await self.get(guild_id, 'ticket_log_channel')
        return int(value) if value else None
    
    async def get_ticket_panel_channel(self, guild_id: int) -> int:
        """الحصول على روم الـ panel"""
        value = await self.get(guild_id, 'ticket_panel_channel')
        return int(value) if value else None
    
    async def get_shop_channel(self, guild_id: int) -> int:
        """الحصول على روم المتجر"""
        value = await self.get(guild_id, 'shop_channel')
        return int(value) if value else None
    
    async def get_orders_channel(self, guild_id: int) -> int:
        """الحصول على روم الطلبات"""
        value = await self.get(guild_id, 'orders_channel')
        return int(value) if value else None
    
    async def get_log_channel(self, guild_id: int) -> int:
        """الحصول على روم اللوق"""
        value = await self.get(guild_id, 'log_channel')
        return int(value) if value else None

# Global settings instance
settings = Settings()
