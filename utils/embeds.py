import discord
from config import (
    COLOR_SUCCESS, COLOR_ERROR, COLOR_INFO, COLOR_SHOP,
    CATEGORIES, ORDER_STATUS, CURRENCY
)
from utils.helpers import format_price, get_category_emoji, get_status_emoji, format_date

def product_embed(product):
    """Create product embed"""
    embed = discord.Embed(
        title=f'{get_category_emoji(product["category"])} {product["name"]}',
        description=product["description"] or 'لا يوجد وصف',
        color=COLOR_SHOP
    )
    
    embed.add_field(name='💰 السعر', value=format_price(product["price"]), inline=True)
    embed.add_field(name='📦 المخزون', value=str(product["stock"]) if product["stock"] > 0 else 'غير محدود', inline=True)
    embed.add_field(name='🏷️ التصنيف', value=CATEGORIES.get(product["category"], product["category"]), inline=True)
    embed.add_field(name='🆔 رقم المنتج', value=str(product["id"]), inline=True)
    
    embed.set_footer(text='اكتب !buy <رقم المنتج> للشراء')
    return embed

def shop_list_embed(products, category=None):
    """Create shop list embed"""
    if not products:
        embed = discord.Embed(
            title='🛒 المتجر',
            description='لا يوجد منتجات حالياً',
            color=COLOR_INFO
        )
        return embed
    
    title = '🛒 المتجر'
    if category:
        title += f' - {CATEGORIES.get(category, category)}'
    
    embed = discord.Embed(
        title=title,
        color=COLOR_SHOP
    )
    
    for product in products:
        stock_text = f'{product["stock"]} متاح' if product["stock"] > 0 else 'غير محدود'
        embed.add_field(
            name=f'{get_category_emoji(product["category"])} {product["name"]} (ID: {product["id"]})',
            value=f'💰 {format_price(product["price"])}\n📦 {stock_text}',
            inline=True
        )
    
    embed.set_footer(text='اكتب !buy <رقم المنتج> للشراء | !shop <تصنيف> لفلتر المنتجات')
    return embed

def order_embed(order, show_user=False):
    """Create order embed"""
    embed = discord.Embed(
        title=f'📋 الطلب {order["order_id"]}',
        color=COLOR_INFO
    )
    
    embed.add_field(name='🎮 المنتج', value=order["product_name"], inline=True)
    embed.add_field(name='📊 الكمية', value=str(order["quantity"]), inline=True)
    embed.add_field(name='💰 المبلغ', value=format_price(order["total_price"]), inline=True)
    embed.add_field(name='📦 الحالة', value=get_status_emoji(order["status"]), inline=True)
    
    if order["payment_method"]:
        embed.add_field(name='💳 طريقة الدفع', value=order["payment_method"], inline=True)
    
    if order["admin_notes"]:
        embed.add_field(name='📝 ملاحظات', value=order["admin_notes"], inline=False)
    
    if show_user:
        embed.add_field(name='👤 المشتري', value=f'<@{order["user_id"]}>', inline=True)
    
    embed.add_field(
        name='📅 تاريخ الإنشاء',
        value=format_date(order["created_at"]),
        inline=True
    )
    
    return embed

def finance_summary_embed(summary, period='الشهر'):
    """Create finance summary embed"""
    total = summary["total_orders"] or 0
    completed = summary["completed"] or 0
    pending = summary["pending"] or 0
    cancelled = summary["cancelled"] or 0
    revenue = summary["revenue"] or 0
    
    embed = discord.Embed(
        title=f'📊 التقرير المالي - {period}',
        color=COLOR_SUCCESS
    )
    
    embed.add_field(name='📦 الطلبات', value=f'{total} طلب', inline=True)
    embed.add_field(name='✅ المكتملة', value=f'{completed} طلب', inline=True)
    embed.add_field(name='⏳ قيد الانتظار', value=f'{pending} طلب', inline=True)
    embed.add_field(name='❌ ملغاة', value=f'{cancelled} طلب', inline=True)
    embed.add_field(name='💰 الإيرادات', value=format_price(revenue), inline=True)
    
    return embed

def user_profile_embed(user):
    """Create user profile embed"""
    embed = discord.Embed(
        title=f'👤 الملف الشخصي',
        color=COLOR_INFO
    )
    
    embed.add_field(name='📛 الاسم', value=user["username"], inline=True)
    embed.add_field(name='💰 إجمالي المشتريات', value=format_price(user["total_spent"]), inline=True)
    embed.add_field(name='📦 عدد الطلبات', value=str(user["total_orders"]), inline=True)
    embed.add_field(name='📅 تاريخ الانضمام', value=format_date(user["created_at"]), inline=True)
    
    return embed

def top_buyers_embed(users):
    """Create top buyers embed"""
    embed = discord.Embed(
        title='🏆 أفضل المشترين',
        color=COLOR_SHOP
    )
    
    if not users:
        embed.description = 'لا يوجد مشترين بعد'
        return embed
    
    for i, user in enumerate(users[:10], 1):
        medal = '🥇' if i == 1 else '🥈' if i == 2 else '🥉' if i == 3 else f'{i}.'
        embed.add_field(
            name=f'{medal} {user["username"]}',
            value=f'💰 {format_price(user["total_spent"])} | 📦 {user["total_orders"]} طلب',
            inline=False
        )
    
    return embed

def top_products_embed(products):
    """Create top products embed"""
    embed = discord.Embed(
        title='🏆 أكثر المنتجات مبيعاً',
        color=COLOR_SHOP
    )
    
    if not products:
        embed.description = 'لا يوجد مبيعات بعد'
        return embed
    
    for i, product in enumerate(products[:10], 1):
        medal = '🥇' if i == 1 else '🥈' if i == 2 else '🥉' if i == 3 else f'{i}.'
        embed.add_field(
            name=f'{medal} {product["name"]}',
            value=f'📦 {product["sales"]} مبيعات | 💰 {format_price(product["revenue"])}',
            inline=False
        )
    
    return embed
