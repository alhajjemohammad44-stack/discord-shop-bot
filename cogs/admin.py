import discord
import asyncio
from discord.ext import commands
from database.db import db
from config import CATEGORIES, COLOR_INFO, COLOR_ERROR, COLOR_SUCCESS
from utils.helpers import is_admin, create_error_embed, create_success_embed
from utils.embeds import order_embed, product_embed

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
    
    @commands.command(name='add-product', aliases=['اضافة'])
    @commands.has_permissions(administrator=True)
    async def add_product(self, ctx):
        """إضافة منتج جديد"""
        embed = discord.Embed(
            title='➕ إضافة منتج جديد',
            description='أرسل معلومات المنتج بالشكل التالي:\n'
                       '`اسم المنتج | الوصف | التصنيف | السعر | المخزون`\n\n'
                       f'**التصنيفات المتاحة:**\n'
                       '\n'.join([f'• {v}' for v in CATEGORIES.values()]),
            color=COLOR_INFO
        )
        await ctx.send(embed=embed)
        
        def check(m):
            return m.author == ctx.author and m.channel == ctx.channel
        
        try:
            msg = await self.bot.wait_for('message', check=check, timeout=60)
            parts = msg.content.split('|')
            
            if len(parts) < 4:
                embed = create_error_embed('خطأ', 'الصيغة غير صحيحة. تأكد من استخدام | كفاصل')
                await ctx.send(embed=embed)
                return
            
            name = parts[0].strip()
            description = parts[1].strip()
            category = parts[2].strip()
            price = float(parts[3].strip())
            stock = int(parts[4].strip()) if len(parts) > 4 else 0
            
            # Validate category
            category_key = None
            for key, value in CATEGORIES.items():
                if value == category or key == category:
                    category_key = key
                    break
            
            if not category_key:
                embed = create_error_embed('خطأ', f'التصنيف غير صحيح. التصنيفات المتاحة: {", ".join(CATEGORIES.keys())}')
                await ctx.send(embed=embed)
                return
            
            # Add product
            product_id = await db.add_product(
                name=name,
                description=description,
                category=category_key,
                price=price,
                stock=stock
            )
            
            embed = create_success_embed(
                'تمت الإضافة',
                f'تم إضافة المنتج بنجاح!\n'
                f'**الاسم:** {name}\n'
                f'**رقم المنتج:** {product_id}\n'
                f'**السعر:** {price:.2f} ج.م'
            )
            await ctx.send(embed=embed)
            
        except asyncio.TimeoutError:
            embed = create_error_embed('خطأ', 'انتهت المهلة الزمنية')
            await ctx.send(embed=embed)
        except ValueError as e:
            embed = create_error_embed('خطأ', 'السعر أو الكمية يجب أن يكونا أرقاماً')
            await ctx.send(embed=embed)
        except Exception as e:
            embed = create_error_embed('خطأ', f'حدث خطأ: {str(e)}')
            await ctx.send(embed=embed)
    
    @commands.command(name='edit-product', aliases=['تعديل'])
    @commands.has_permissions(administrator=True)
    async def edit_product(self, ctx, product_id: int):
        """تعديل منتج"""
        product = await db.get_product(product_id)
        
        if not product:
            embed = create_error_embed('خطأ', 'المنتج غير موجود')
            await ctx.send(embed=embed)
            return
        
        embed = discord.Embed(
            title=f'✏️ تعديل المنتج: {product["name"]}',
            description='أرسل التعديلات بالشكل التالي:\n'
                       '`الحقل | القيمة الجديدة`\n\n'
                       '**الحقول المتاحة:**\n'
                       '• name - الاسم\n'
                       '• description - الوصف\n'
                       '• category - التصنيف\n'
                       '• price - السعر\n'
                       '• stock - المخزون\n'
                       '• is_active - التوفر (0/1)',
            color=COLOR_INFO
        )
        await ctx.send(embed=embed)
        
        def check(m):
            return m.author == ctx.author and m.channel == ctx.channel
        
        try:
            msg = await self.bot.wait_for('message', check=check, timeout=60)
            parts = msg.content.split('|')
            
            if len(parts) != 2:
                embed = create_error_embed('خطأ', 'الصيغة غير صحيحة')
                await ctx.send(embed=embed)
                return
            
            field = parts[0].strip()
            value = parts[1].strip()
            
            # Convert value based on field
            if field in ['price', 'stock', 'is_active']:
                value = float(value)
                if field == 'stock':
                    value = int(value)
                if field == 'is_active':
                    value = int(value)
            
            # Update product
            success = await db.update_product(product_id, **{field: value})
            
            if success:
                embed = create_success_embed('تم التحديث', f'تم تحديث {field} بنجاح!')
                await ctx.send(embed=embed)
            else:
                embed = create_error_embed('خطأ', 'الحقل غير صحيح')
                await ctx.send(embed=embed)
            
        except asyncio.TimeoutError:
            embed = create_error_embed('خطأ', 'انتهت المهلة الزمنية')
            await ctx.send(embed=embed)
        except ValueError:
            embed = create_error_embed('خطأ', 'القيمة غير صحيحة')
            await ctx.send(embed=embed)
        except Exception as e:
            embed = create_error_embed('خطأ', f'حدث خطأ: {str(e)}')
            await ctx.send(embed=embed)
    
    @commands.command(name='delete-product', aliases=['حذف'])
    @commands.has_permissions(administrator=True)
    async def delete_product(self, ctx, product_id: int):
        """حذف منتج"""
        product = await db.get_product(product_id)
        
        if not product:
            embed = create_error_embed('خطأ', 'المنتج غير موجود')
            await ctx.send(embed=embed)
            return
        
        # Confirm deletion
        embed = discord.Embed(
            title='⚠️ تأكيد الحذف',
            description=f'هل أنت متأكد من حذف المنتج **{product["name"]}**؟\n'
                       'اكتب "نعم" للتأكيد',
            color=COLOR_ERROR
        )
        await ctx.send(embed=embed)
        
        def check(m):
            return m.author == ctx.author and m.channel == ctx.channel and m.content.lower() in ['نعم', 'yes', 'confirm']
        
        try:
            await self.bot.wait_for('message', check=check, timeout=30)
            
            await db.delete_product(product_id)
            
            embed = create_success_embed('تم الحذف', f'تم حذف المنتج **{product["name"]}** بنجاح!')
            await ctx.send(embed=embed)
            
        except asyncio.TimeoutError:
            embed = create_error_embed('خطأ', 'تم إلغاء الحذف')
            await ctx.send(embed=embed)
        except Exception as e:
            embed = create_error_embed('خطأ', f'حدث خطأ: {str(e)}')
            await ctx.send(embed=embed)
    
    @commands.command(name='orders', aliases=['الطلبات'])
    @commands.has_permissions(administrator=True)
    async def list_orders(self, ctx, status=None):
        """عرض جميع الطلبات"""
        orders = await db.get_all_orders(status=status)
        
        if not orders:
            embed = create_error_embed('الطلبات', 'لا توجد طلبات')
            await ctx.send(embed=embed)
            return
        
        embed = discord.Embed(
            title='📦 جميع الطلبات',
            color=COLOR_INFO
        )
        
        for order in orders[:25]:  # Discord limit
            status_emoji = '⏳' if order["status"] == "pending" else '✅' if order["status"] == "delivered" else '❌'
            embed.add_field(
                name=f'{status_emoji} {order["order_id"]}',
                value=f'{order["product_name"]} - {order["total_price"]:.2f} ج.م\n'
                      f'المشتري: <@{order["user_id"]}>',
                inline=True
            )
        
        await ctx.send(embed=embed)
    
    @commands.command(name='confirm', aliases=['تأكيد'])
    @commands.has_permissions(administrator=True)
    async def confirm_order(self, ctx, order_id: str):
        """تأكيد استلام الدفع"""
        order = await db.get_order(order_id)
        
        if not order:
            embed = create_error_embed('خطأ', 'الطلب غير موجود')
            await ctx.send(embed=embed)
            return
        
        if order["status"] != "pending":
            embed = create_error_embed('خطأ', 'الطلب ليس في حالة بانتظار الدفع')
            await ctx.send(embed=embed)
            return
        
        await db.update_order_status(order_id, "paid")
        
        embed = create_success_embed(
            'تم تأكيد الدفع',
            f'تم تأكيد الدفع للطلب **{order_id}** بنجاح!\n'
            f'المنتج: {order["product_name"]}\n'
            f'المبلغ: {order["total_price"]:.2f} ج.م'
        )
        await ctx.send(embed=embed)
        
        # Notify user
        try:
            user = await self.bot.fetch_user(order["user_id"])
            await user.send(f'✅ تم تأكيد الدفع للطلب **{order_id}**. يرجى انتظار التسليم.')
        except:
            pass
    
    @commands.command(name='deliver', aliases=['تسليم'])
    @commands.has_permissions(administrator=True)
    async def deliver_order(self, ctx, order_id: str):
        """تأكيد تسليم الطلب"""
        order = await db.get_order(order_id)
        
        if not order:
            embed = create_error_embed('خطأ', 'الطلب غير موجود')
            await ctx.send(embed=embed)
            return
        
        if order["status"] != "paid":
            embed = create_error_embed('خطأ', 'الطلب ليس في حالة مدفوع')
            await ctx.send(embed=embed)
            return
        
        await db.update_order_status(order_id, "delivered")
        await db.add_transaction(order_id, "income", order["total_price"], f'مبيعات - {order["product_name"]}')
        await db.update_user_stats(order["user_id"], order["total_price"])
        
        embed = create_success_embed(
            'تم التسليم',
            f'تم تسليم الطلب **{order_id}** بنجاح!\n'
            f'المنتج: {order["product_name"]}\n'
            f'المشتري: <@{order["user_id"]}>'
        )
        await ctx.send(embed=embed)
        
        # Notify user
        try:
            user = await self.bot.fetch_user(order["user_id"])
            await user.send(f'✅ تم تسليم الطلب **{order_id}** بنجاح! شكراً لك.')
        except:
            pass
    
    @commands.command(name='cancel', aliases=['إلغاء'])
    @commands.has_permissions(administrator=True)
    async def cancel_order(self, ctx, order_id: str):
        """إلغاء طلب"""
        order = await db.get_order(order_id)
        
        if not order:
            embed = create_error_embed('خطأ', 'الطلب غير موجود')
            await ctx.send(embed=embed)
            return
        
        if order["status"] in ["delivered", "cancelled"]:
            embed = create_error_embed('خطأ', 'لا يمكن إلغاء هذا الطلب')
            await ctx.send(embed=embed)
            return
        
        await db.update_order_status(order_id, "cancelled")
        
        embed = create_success_embed(
            'تم الإلغاء',
            f'تم إلغاء الطلب **{order_id}** بنجاح!'
        )
        await ctx.send(embed=embed)
        
        # Notify user
        try:
            user = await self.bot.fetch_user(order["user_id"])
            await user.send(f'❌ تم إلغاء الطلب **{order_id}**.')
        except:
            pass
    
    @commands.command(name='view-product', aliases=['عرض'])
    @commands.has_permissions(administrator=True)
    async def view_product(self, ctx, product_id: int):
        """عرض تفاصيل منتج"""
        product = await db.get_product(product_id)
        
        if not product:
            embed = create_error_embed('خطأ', 'المنتج غير موجود')
            await ctx.send(embed=embed)
            return
        
        embed = product_embed(product)
        await ctx.send(embed=embed)

async def setup(bot):
    await bot.add_cog(Admin(bot))
