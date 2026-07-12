import discord
from discord.ext import commands
from discord import app_commands
from database.db import db
from config import CATEGORIES, COLOR_INFO, COLOR_ERROR, COLOR_SUCCESS
from utils.helpers import is_admin, generate_order_id, create_error_embed, create_success_embed
from utils.embeds import product_embed, shop_list_embed, order_embed

class Shop(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
    
    @commands.command(name='shop', aliases=['متجر'])
    async def shop(self, ctx, category=None):
        """عرض المنتجات في المتجر"""
        try:
            products = await db.get_products(category=category)
            
            if not products:
                embed = create_error_embed('المتجر', 'لا يوجد منتجات حالياً')
                await ctx.send(embed=embed)
                return
            
            embed = shop_list_embed(products, category)
            await ctx.send(embed=embed)
            
        except Exception as e:
            embed = create_error_embed('خطأ', f'حدث خطأ: {str(e)}')
            await ctx.send(embed=embed)
    
    @commands.command(name='buy', aliases=['شراء'])
    async def buy(self, ctx, product_id: int):
        """شراء منتج"""
        try:
            # Get product
            product = await db.get_product(product_id)
            
            if not product:
                embed = create_error_embed('خطأ', 'المنتج غير موجود')
                await ctx.send(embed=embed)
                return
            
            if not product["is_active"]:
                embed = create_error_embed('خطأ', 'المنتج غير متاح حالياً')
                await ctx.send(embed=embed)
                return
            
            if product["stock"] > 0:
                embed = create_error_embed('خطأ', 'المنتج نفد من المخزون')
                await ctx.send(embed=embed)
                return
            
            # Create order
            order_id = generate_order_id()
            await db.create_order(
                order_id=order_id,
                user_id=ctx.author.id,
                product_id=product_id,
                quantity=1,
                total_price=product["price"]
            )
            
            # Update user
            await db.add_or_update_user(ctx.author.id, ctx.author.name)
            
            # Create success embed
            embed = discord.Embed(
                title='✅ تم إنشاء الطلب بنجاح!',
                color=COLOR_SUCCESS
            )
            
            embed.add_field(name='📋 رقم الطلب', value=order_id, inline=True)
            embed.add_field(name='🎮 المنتج', value=product["name"], inline=True)
            embed.add_field(name='💰 المبلغ', value=f'{product["price"]:.2f} ج.م', inline=True)
            embed.add_field(
                name='📱 طريقة الدفع',
                value='تواصل مع الأدمن لتأكيد الدفع',
                inline=False
            )
            
            await ctx.send(embed=embed)
            
            # Log to channel
            log_channel = self.bot.get_channel(ctx.channel.id)
            if log_channel:
                log_embed = discord.Embed(
                    title='🛒 طلب جديد',
                    description=f'طلب جديد من {ctx.author.mention}',
                    color=COLOR_INFO
                )
                log_embed.add_field(name='رقم الطلب', value=order_id, inline=True)
                log_embed.add_field(name='المنتج', value=product["name"], inline=True)
                log_embed.add_field(name='المبلغ', value=f'{product["price"]:.2f} ج.م', inline=True)
                await log_channel.send(embed=log_embed)
            
        except Exception as e:
            embed = create_error_embed('خطأ', f'حدث خطأ أثناء إنشاء الطلب: {str(e)}')
            await ctx.send(embed=embed)
    
    @commands.command(name='order', aliases=['طلب'])
    async def order(self, ctx, order_id: str):
        """عرض تفاصيل طلب"""
        try:
            order = await db.get_order(order_id)
            
            if not order:
                embed = create_error_embed('خطأ', 'الطلب غير موجود')
                await ctx.send(embed=embed)
                return
            
            # Check if user owns the order or is admin
            if order["user_id"] != ctx.author.id and not is_admin(ctx.author.id):
                embed = create_error_embed('خطأ', 'لا تملك صلاحية لعرض هذا الطلب')
                await ctx.send(embed=embed)
                return
            
            embed = order_embed(order, show_user=is_admin(ctx.author.id))
            await ctx.send(embed=embed)
            
        except Exception as e:
            embed = create_error_embed('خطأ', f'حدث خطأ: {str(e)}')
            await ctx.send(embed=embed)
    
    @commands.command(name='myorders', aliases=['طلباتي'])
    async def my_orders(self, ctx):
        """عرض طلباتي"""
        try:
            orders = await db.get_user_orders(ctx.author.id)
            
            if not orders:
                embed = create_error_embed('طلباتي', 'لا توجد طلبات بعد')
                await ctx.send(embed=embed)
                return
            
            embed = discord.Embed(
                title='📦 طلباتي',
                color=COLOR_INFO
            )
            
            for order in orders[:10]:  # Show last 10 orders
                status_emoji = '⏳' if order["status"] == "pending" else '✅' if order["status"] == "delivered" else '❌'
                embed.add_field(
                    name=f'{status_emoji} {order["order_id"]}',
                    value=f'{order["product_name"]} - {order["total_price"]:.2f} ج.م',
                    inline=True
                )
            
            await ctx.send(embed=embed)
            
        except Exception as e:
            embed = create_error_embed('خطأ', f'حدث خطأ: {str(e)}')
            await ctx.send(embed=embed)

async def setup(bot):
    await bot.add_cog(Shop(bot))
