import discord
from discord.ext import commands
from discord import ui
from database.db import db
from config import CATEGORIES, COLOR_INFO, COLOR_ERROR, COLOR_SUCCESS, COLOR_WARNING
from utils.helpers import create_error_embed, create_success_embed
from utils.embeds import product_embed


class AddProductModal(ui.Modal, title='➕ إضافة منتج جديد'):
    name = ui.TextInput(label='اسم المنتج', placeholder='مثال: Roblox Username', required=True, max_length=100)
    description = ui.TextInput(label='الوصف', placeholder='وصف المنتج...', required=True, style=discord.TextStyle.paragraph, max_length=500)
    price = ui.TextInput(label='السعر (ج.م)', placeholder='50', required=True, max_length=10)
    stock = ui.TextInput(label='المخزون (اترك 0 لمحدود)', placeholder='0', required=False, default='0', max_length=10)
    category = ui.TextInput(label='التصنيف', placeholder='roblox / games / accounts / services', required=True, max_length=20)

    async def on_submit(self, interaction: discord.Interaction):
        try:
            price = float(self.price.value.strip())
            stock = int(self.stock.value.strip()) if self.stock.value.strip() else 0

            cat_key = self.category.value.strip().lower()
            if cat_key not in CATEGORIES:
                valid = ', '.join(CATEGORIES.keys())
                embed = create_error_embed('خطأ', f'التصنيف غير صحيح.\nالتصنيفات المتاحة: **{valid}**')
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return

            product_id = await db.add_product(
                name=self.name.value.strip(),
                description=self.description.value.strip(),
                category=cat_key,
                price=price,
                stock=stock
            )

            cat_name = CATEGORIES.get(cat_key, cat_key)
            embed = discord.Embed(
                title='✅ تمت إضافة المنتج',
                color=COLOR_SUCCESS
            )
            embed.add_field(name='🎮 الاسم', value=self.name.value.strip(), inline=True)
            embed.add_field(name='🏷️ التصنيف', value=cat_name, inline=True)
            embed.add_field(name='💰 السعر', value=f'{price:.2f} ج.م', inline=True)
            embed.add_field(name='📦 المخزون', value=str(stock) if stock > 0 else 'غير محدود', inline=True)
            embed.add_field(name='🆔 رقم المنتج', value=str(product_id), inline=True)
            await interaction.response.send_message(embed=embed, ephemeral=True)

        except ValueError:
            embed = create_error_embed('خطأ', 'السعر أو المخزون يجب أن يكونا أرقاماً صحيحة')
            await interaction.response.send_message(embed=embed, ephemeral=True)
        except Exception as e:
            embed = create_error_embed('خطأ', f'حدث خطأ: {str(e)}')
            await interaction.response.send_message(embed=embed, ephemeral=True)


class EditProductModal(ui.Modal, title='✏️ تعديل المنتج'):
    name = ui.TextInput(label='الاسم الجديد', required=True, max_length=100)
    description = ui.TextInput(label='الوصف الجديد', required=True, style=discord.TextStyle.paragraph, max_length=500)
    price = ui.TextInput(label='السعر الجديد', required=True, max_length=10)
    stock = ui.TextInput(label='المخزون الجديد', required=True, max_length=10)
    category = ui.TextInput(label='التصنيف', placeholder='roblox / games / accounts / services', required=True, max_length=20)

    def __init__(self, product_id, product):
        super().__init__()
        self.product_id = product_id
        self.name.default_value = product['name']
        self.description.default_value = product['description'] or ''
        self.price.default_value = str(product['price'])
        self.stock.default_value = str(product['stock'])
        self.category.default_value = product['category']

    async def on_submit(self, interaction: discord.Interaction):
        try:
            price = float(self.price.value.strip())
            stock = int(self.stock.value.strip())
            cat_key = self.category.value.strip().lower()

            if cat_key not in CATEGORIES:
                valid = ', '.join(CATEGORIES.keys())
                embed = create_error_embed('خطأ', f'التصنيف غير صحيح.\nالتصنيفات: **{valid}**')
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return

            await db.update_product(
                self.product_id,
                name=self.name.value.strip(),
                description=self.description.value.strip(),
                price=price,
                stock=stock,
                category=cat_key
            )

            embed = create_success_embed('تم التحديث', f'تم تحديث المنتج **{self.name.value}** بنجاح!')
            await interaction.response.send_message(embed=embed, ephemeral=True)

        except ValueError:
            embed = create_error_embed('خطأ', 'السعر أو المخزون يجب أن يكونا أرقاماً')
            await interaction.response.send_message(embed=embed, ephemeral=True)


class DeleteConfirmView(ui.View):
    def __init__(self, product_id, product_name):
        super().__init__(timeout=30)
        self.product_id = product_id
        self.product_name = product_name

    @ui.button(label='نعم، حذف', style=discord.ButtonStyle.danger, emoji='🗑️')
    async def confirm_delete(self, interaction: discord.Interaction, button: ui.Button):
        await db.delete_product(self.product_id)
        embed = create_success_embed('تم الحذف', f'تم حذف المنتج **{self.product_name}** بنجاح!')
        await interaction.response.edit_message(embed=embed, view=None)

    @ui.button(label='إلغاء', style=discord.ButtonStyle.grey, emoji='❌')
    async def cancel_delete(self, interaction: discord.Interaction, button: ui.Button):
        embed = discord.Embed(description='تم إلغاء الحذف', color=COLOR_INFO)
        await interaction.response.edit_message(embed=embed, view=None)


class OrderActionView(ui.View):
    def __init__(self, order_id, status):
        super().__init__(timeout=60)
        self.order_id = order_id
        self.children[0].disabled = (status != 'pending')
        self.children[1].disabled = (status != 'paid')
        self.children[2].disabled = (status in ['delivered', 'cancelled'])

    @ui.button(label='✅ تأكيد الدفع', style=discord.ButtonStyle.green)
    async def confirm_payment(self, interaction: discord.Interaction, button: ui.Button):
        await db.update_order_status(self.order_id, "paid")
        embed = create_success_embed('تم التأكيد', f'تم تأكيد الدفع للطلب **{self.order_id}**')
        await interaction.response.edit_message(embed=embed, view=None)
        order = await db.get_order(self.order_id)
        try:
            user = await interaction.client.fetch_user(order["user_id"])
            await user.send(f'✅ تم تأكيد الدفع للطلب **{self.order_id}**')
        except:
            pass

    @ui.button(label='📦 تم التسليم', style=discord.ButtonStyle.primary)
    async def deliver(self, interaction: discord.Interaction, button: ui.Button):
        order = await db.get_order(self.order_id)
        await db.update_order_status(self.order_id, "delivered")
        await db.add_transaction(self.order_id, "income", order["total_price"], f'مبيعات - {order["product_name"]}')
        await db.update_user_stats(order["user_id"], order["total_price"])
        embed = create_success_embed('تم التسليم', f'تم تسليم الطلب **{self.order_id}** بنجاح!')
        await interaction.response.edit_message(embed=embed, view=None)
        try:
            user = await interaction.client.fetch_user(order["user_id"])
            await user.send(f'✅ تم تسليم الطلب **{self.order_id}** بنجاح!')
        except:
            pass

    @ui.button(label='❌ إلغاء', style=discord.ButtonStyle.danger)
    async def cancel(self, interaction: discord.Interaction, button: ui.Button):
        await db.update_order_status(self.order_id, "cancelled")
        embed = create_success_embed('تم الإلغاء', f'تم إلغاء الطلب **{self.order_id}**')
        await interaction.response.edit_message(embed=embed, view=None)
        order = await db.get_order(self.order_id)
        try:
            user = await interaction.client.fetch_user(order["user_id"])
            await user.send(f'❌ تم إلغاء الطلب **{self.order_id}**')
        except:
            pass


class SearchOrderModal(ui.Modal, title='🔍 بحث عن طلب'):
    order_id = ui.TextInput(label='رقم الطلب', placeholder='ORD-12345', required=True)

    async def on_submit(self, interaction: discord.Interaction):
        order = await db.get_order(self.order_id.value.strip())
        if not order:
            embed = create_error_embed('خطأ', 'الطلب غير موجود')
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        status_map = {'pending': '⏳ بانتظار الدفع', 'paid': '💰 مدفوع', 'delivered': '✅ تم التسليم', 'cancelled': '❌ ملغي'}
        status_text = status_map.get(order["status"], order["status"])

        embed = discord.Embed(title=f'📋 الطلب {order["order_id"]}', color=COLOR_INFO)
        embed.add_field(name='🎮 المنتج', value=order["product_name"], inline=True)
        embed.add_field(name='💰 المبلغ', value=f'{order["total_price"]:.2f} ج.م', inline=True)
        embed.add_field(name='📦 الحالة', value=status_text, inline=True)
        embed.add_field(name='👤 المشتري', value=f'<@{order["user_id"]}>', inline=True)
        embed.add_field(name='📅 التاريخ', value=order["created_at"], inline=True)

        view = OrderActionView(order["order_id"], order["status"])
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)


# ═══════════════════════════════════════════
# لوحة الإدارة الرئيسية
# ═══════════════════════════════════════════

class AdminPanelView(ui.View):
    def __init__(self):
        super().__init__(timeout=300)

    @ui.button(label='➕ إضافة منتج', style=discord.ButtonStyle.green, emoji='➕', row=0)
    async def add_product(self, interaction: discord.Interaction, button: ui.Button):
        modal = AddProductModal()
        await interaction.response.send_modal(modal)

    @ui.button(label='📦 عرض المنتجات', style=discord.ButtonStyle.blurple, emoji='📦', row=0)
    async def list_products(self, interaction: discord.Interaction, button: ui.Button):
        products = await db.get_products(active_only=False)
        if not products:
            embed = create_error_embed('المنتجات', 'لا يوجد منتجات')
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        embed = discord.Embed(title='📦 جميع المنتجات', color=COLOR_INFO)
        for p in products[:25]:
            status = '🟢' if p['is_active'] else '🔴'
            stock = str(p['stock']) if p['stock'] > 0 else 'غير محدود'
            embed.add_field(
                name=f'{status} {p["name"]} (#{p["id"]})',
                value=f'💰 {p["price"]:.2f} ج.م | 📦 {stock} | 🏷️ {CATEGORIES.get(p["category"], p["category"])}',
                inline=False
            )
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @ui.button(label='✏️ تعديل منتج', style=discord.ButtonStyle.primary, emoji='✏️', row=1)
    async def edit_product_button(self, interaction: discord.Interaction, button: ui.Button):
        products = await db.get_products(active_only=False)
        if not products:
            embed = create_error_embed('المنتجات', 'لا يوجد منتجات للتعديل')
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        options = [ui.SelectOption(label=p['name'][:25], value=str(p['id']), description=f'#{p["id"]} - {p["price"]:.2f} ج.م') for p in products[:25]]
        select = ui.Select(placeholder='اختر منتج للتعديل...', options=options)

        async def callback(interaction: discord.Interaction):
            pid = int(select.values[0])
            product = await db.get_product(pid)
            if product:
                modal = EditProductModal(pid, product)
                await interaction.response.send_modal(modal)

        select.callback = callback
        view = ui.View()
        view.add_item(select)
        await interaction.response.send_message(view=view, ephemeral=True)

    @ui.button(label='🗑️ حذف منتج', style=discord.ButtonStyle.danger, emoji='🗑️', row=1)
    async def delete_product_button(self, interaction: discord.Interaction, button: ui.Button):
        products = await db.get_products(active_only=False)
        if not products:
            embed = create_error_embed('المنتجات', 'لا يوجد منتجات للحذف')
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        options = [ui.SelectOption(label=p['name'][:25], value=str(p['id']), description=f'#{p["id"]} - {p["price"]:.2f} ج.م') for p in products[:25]]
        select = ui.Select(placeholder='اختر منتج للحذف...', options=options)

        async def callback(interaction: discord.Interaction):
            pid = int(select.values[0])
            product = await db.get_product(pid)
            if product:
                view = DeleteConfirmView(pid, product['name'])
                embed = discord.Embed(title='⚠️ تأكيد الحذف', description=f'هل أنت متأكد من حذف **{product["name"]}**؟', color=COLOR_WARNING)
                await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

        select.callback = callback
        view = ui.View()
        view.add_item(select)
        await interaction.response.send_message(view=view, ephemeral=True)

    @ui.button(label='📋 الطلبات', style=discord.ButtonStyle.blurple, emoji='📋', row=2)
    async def list_orders(self, interaction: discord.Interaction, button: ui.Button):
        orders = await db.get_all_orders()
        if not orders:
            embed = create_error_embed('الطلبات', 'لا توجد طلبات')
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        embed = discord.Embed(title='📦 جميع الطلبات', color=COLOR_INFO)
        status_emoji = {'pending': '⏳', 'paid': '💰', 'delivered': '✅', 'cancelled': '❌'}
        for order in orders[:25]:
            emoji = status_emoji.get(order["status"], '❓')
            embed.add_field(
                name=f'{emoji} {order["order_id"]}',
                value=f'{order["product_name"]} - {order["total_price"]:.2f} ج.م\nالمشتري: <@{order["user_id"]}>',
                inline=True
            )
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @ui.button(label='🔍 بحث طلب', style=discord.ButtonStyle.grey, emoji='🔍', row=2)
    async def search_order(self, interaction: discord.Interaction, button: ui.Button):
        modal = SearchOrderModal()
        await interaction.response.send_modal(modal)

    @ui.button(label='📊 المالية', style=discord.ButtonStyle.primary, emoji='📊', row=3)
    async def finance(self, interaction: discord.Interaction, button: ui.Button):
        summary = await db.get_finance_summary(30)
        embed = discord.Embed(title='📊 التقرير المالي - آخر 30 يوم', color=COLOR_SUCCESS)
        embed.add_field(name='📦 الطلبات', value=f'{summary["total_orders"] or 0}', inline=True)
        embed.add_field(name='✅ المكتملة', value=f'{summary["completed"] or 0}', inline=True)
        embed.add_field(name='⏳ قيد الانتظار', value=f'{summary["pending"] or 0}', inline=True)
        embed.add_field(name='❌ ملغاة', value=f'{summary["cancelled"] or 0}', inline=True)
        embed.add_field(name='💰 الإيرادات', value=f'{summary["revenue"] or 0:.2f} ج.م', inline=True)
        await interaction.response.send_message(embed=embed, ephemeral=True)


class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.command(name='admin', aliases=['الادارة', 'ادارة', 'أدارة'])
    @commands.has_permissions(administrator=True)
    async def admin_panel(self, ctx):
        """فتح لوحة الإدارة"""
        embed = discord.Embed(
            title='🛡️ لوحة الإدارة',
            description='**اختر الإجراء من الأزرار أدناه:**',
            color=COLOR_INFO
        )
        embed.add_field(name='➕ إضافة منتج', value='نافذة منبثقة لإضافة منتج جديد', inline=True)
        embed.add_field(name='📦 عرض المنتجات', value='عرض جميع المنتجات', inline=True)
        embed.add_field(name='✏️ تعديل منتج', value='اختيار منتج وتعديله', inline=True)
        embed.add_field(name='🗑️ حذف منتج', value='اختيار منتج وحذفه', inline=True)
        embed.add_field(name='📋 الطلبات', value='عرض جميع الطلبات', inline=True)
        embed.add_field(name='🔍 بحث طلب', value='البحث برقم الطلب', inline=True)
        embed.add_field(name='📊 المالية', value='التقرير المالي الشهري', inline=True)
        await ctx.send(embed=embed, view=AdminPanelView())


async def setup(bot):
    await bot.add_cog(Admin(bot))
