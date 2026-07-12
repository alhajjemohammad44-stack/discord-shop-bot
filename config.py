import os
from dotenv import load_dotenv

load_dotenv()

# Discord Bot Token
DISCORD_TOKEN = os.getenv('DISCORD_TOKEN', '')

# Admin User IDs
ADMIN_IDS = [int(x) for x in os.getenv('ADMIN_IDS', '').split(',') if x.strip()]

# Channel IDs
SHOP_CHANNEL_ID = int(os.getenv('SHOP_CHANNEL_ID', '0'))
ORDERS_CHANNEL_ID = int(os.getenv('ORDERS_CHANNEL_ID', '0'))
LOG_CHANNEL_ID = int(os.getenv('LOG_CHANNEL_ID', '0'))

# Ticket System
TICKET_CATEGORY_ID = int(os.getenv('TICKET_CATEGORY_ID', '0'))
TICKET_SUPPORT_ROLE = int(os.getenv('TICKET_SUPPORT_ROLE', '0'))
TICKET_LOG_CHANNEL = int(os.getenv('TICKET_LOG_CHANNEL', '0'))
TICKET_PANEL_CHANNEL = int(os.getenv('TICKET_PANEL_CHANNEL', '0'))

# Payment Info
PAYMENT_INFO = os.getenv('PAYMENT_INFO', '')

# Database Path
DATABASE_PATH = os.getenv('DATABASE_PATH', 'shop.db')

# Currency Symbol
CURRENCY = os.getenv('CURRENCY', 'ج.م')

# Bot Prefix
PREFIX = os.getenv('PREFIX', '!')

# Embed Colors
COLOR_SUCCESS = 0x2ecc71  # Green
COLOR_ERROR = 0xe74c3c    # Red
COLOR_WARNING = 0xf39c12  # Orange
COLOR_INFO = 0x3498db     # Blue
COLOR_SHOP = 0x9b59b6     # Purple
COLOR_TICKET = 0x1abc9c   # Teal

# Product Categories
CATEGORIES = {
    'roblox': '🎮 روبلكس',
    'games': '🎯 ألعاب',
    'accounts': '👤 حسابات',
    'services': '⚙️ خدمات'
}

# Order Status
ORDER_STATUS = {
    'pending': '⏳ بانتظار الدفع',
    'paid': '💰 تم الدفع',
    'delivered': '✅ تم التسليم',
    'cancelled': '❌ ملغي'
}

# Ticket Status
TICKET_STATUS = {
    'open': '🟢 مفتوح',
    'claimed': '🟡 تم الاستلام',
    'closed': '🔴 مغلق'
}
