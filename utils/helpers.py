import discord
import random
import string
from datetime import datetime
from config import CURRENCY, CATEGORIES, ORDER_STATUS, COLOR_INFO, COLOR_SUCCESS, COLOR_ERROR, COLOR_WARNING

def generate_order_id():
    """Generate unique order ID"""
    random_part = ''.join(random.choices(string.digits, k=5))
    return f'ORD-{random_part}'

def is_admin(user_id):
    """Check if user is admin (from .env config)"""
    from config import ADMIN_IDS
    return user_id in ADMIN_IDS

async def is_admin_dynamic(guild_id: int, user_id: int, user_roles: list = None) -> bool:
    """Check if user is admin (from database settings)"""
    from utils.settings import settings
    
    # Check if owner
    if await settings.is_owner(guild_id, user_id):
        return True
    
    # Check admin roles from database
    if user_roles is None:
        user_roles = []
    
    admin_roles_str = await settings.get(guild_id, 'admin_roles', '')
    if admin_roles_str:
        admin_role_ids = [int(r.strip()) for r in admin_roles_str.split(',') if r.strip()]
        if any(role_id in admin_role_ids for role_id in user_roles):
            return True
    
    # Fallback to .env config
    return is_admin(user_id)

def generate_ticket_id():
    """Generate unique ticket ID"""
    random_part = ''.join(random.choices(string.digits, k=5))
    return f'TKT-{random_part}'

def format_price(price, currency=None):
    """Format price with currency"""
    if currency is None:
        currency = CURRENCY
    return f'{price:,.2f} {currency}'

def get_category_emoji(category):
    """Get emoji for category"""
    return CATEGORIES.get(category, '📦')

def get_status_emoji(status):
    """Get emoji for order status"""
    return ORDER_STATUS.get(status, '❓ Unknown')

def format_date(date_str):
    """Format date string"""
    if isinstance(date_str, str):
        try:
            dt = datetime.strptime(date_str, '%Y-%m-%d %H:%M:%S')
            return dt.strftime('%Y/%m/%d %H:%M')
        except:
            return date_str
    return str(date_str)

def create_error_embed(title, description):
    """Create error embed"""
    embed = discord.Embed(
        title=f'❌ {title}',
        description=description,
        color=COLOR_ERROR
    )
    return embed

def create_success_embed(title, description):
    """Create success embed"""
    embed = discord.Embed(
        title=f'✅ {title}',
        description=description,
        color=COLOR_SUCCESS
    )
    return embed

def create_info_embed(title, description):
    """Create info embed"""
    embed = discord.Embed(
        title=f'ℹ️ {title}',
        description=description,
        color=COLOR_INFO
    )
    return embed

def create_warning_embed(title, description):
    """Create warning embed"""
    embed = discord.Embed(
        title=f'⚠️ {title}',
        description=description,
        color=COLOR_WARNING
    )
    return embed
