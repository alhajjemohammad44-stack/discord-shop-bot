import discord
import random
import string
from datetime import datetime
from config import CURRENCY, CATEGORIES, ORDER_STATUS, COLOR_INFO, COLOR_SUCCESS, COLOR_ERROR, COLOR_WARNING

BOT_OWNER_ID = 1279063386524483596

def generate_order_id():
    random_part = ''.join(random.choices(string.digits, k=5))
    return f'ORD-{random_part}'

def is_admin(user_id):
    from config import ADMIN_IDS
    return user_id in ADMIN_IDS or user_id == BOT_OWNER_ID

async def is_admin_dynamic(guild_id: int, user_id: int, user_roles: list = None) -> bool:
    # Bot owner always has access
    if user_id == BOT_OWNER_ID:
        return True

    from utils.settings import settings

    if await settings.is_owner(guild_id, user_id):
        return True

    if user_roles is None:
        user_roles = []

    admin_roles_str = await settings.get(guild_id, 'admin_roles', '')
    if admin_roles_str:
        admin_role_ids = [int(r.strip()) for r in admin_roles_str.split(',') if r.strip()]
        if any(role_id in admin_role_ids for role_id in user_roles):
            return True

    return is_admin(user_id)

def generate_ticket_id():
    random_part = ''.join(random.choices(string.digits, k=5))
    return f'TKT-{random_part}'

def format_price(price, currency=None):
    if currency is None:
        currency = CURRENCY
    return f'{price:,.2f} {currency}'

def get_category_emoji(category):
    return CATEGORIES.get(category, '📦')

def get_status_emoji(status):
    return ORDER_STATUS.get(status, '❓ Unknown')

def format_date(date_str):
    if isinstance(date_str, str):
        try:
            dt = datetime.strptime(date_str, '%Y-%m-%d %H:%M:%S')
            return dt.strftime('%Y/%m/%d %H:%M')
        except:
            return date_str
    return str(date_str)

def create_error_embed(title, description):
    return discord.Embed(title=f'❌ {title}', description=description, color=COLOR_ERROR)

def create_success_embed(title, description):
    return discord.Embed(title=f'✅ {title}', description=description, color=COLOR_SUCCESS)

def create_info_embed(title, description):
    return discord.Embed(title=f'ℹ️ {title}', description=description, color=COLOR_INFO)

def create_warning_embed(title, description):
    return discord.Embed(title=f'⚠️ {title}', description=description, color=COLOR_WARNING)
