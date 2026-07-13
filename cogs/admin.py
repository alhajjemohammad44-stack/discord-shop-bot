import discord
from discord.ext import commands
from discord import ui
from database.db import db
from config import CATEGORIES, COLOR_INFO, COLOR_ERROR, COLOR_SUCCESS, COLOR_WARNING
from utils.helpers import create_error_embed, create_success_embed
from utils.embeds import product_embed

# ═══════════════════════════════════════════
# النوافذ المنبثقة (Modals)
# ═══════════════════════════════════════════

class AddProductModal(ui.Modal, title='➕ إضافة منتج جديد'):
    name = ui.TextInput(label='اسم المنتج', placeholder='مثال: Roblox Username', required=True)
    description = ui.TextInput(label='الوصف', placeholder='وصف المنتج...', required=True, style=discord.TextStyle.paragraph)
    price = ui.TextInput(label='السعر', placeholder='50', required=True)
    stock = ui.TextInput(label='المخزون (0 = غير محدود)', placeholder='10', required=False, default='0')
    
    async def on_submit(self, interaction: discord.Interaction):
        try:
            price = float(self.price.value)
            stock = int(self.stock.value) if self.stock.value else 0
            
            view = CategorySelectView(
                name=self.name.value,
                description=self.description.value,
                price=price,
                stock=stock
            )
            
            embed = discord.Embed(
                title='🏷️ اختر التصنيف',
                description=f'**{self.name.value}** - {price:.2f} ج.م',
                color=COLOR_INFO
            )
            
            await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
            
        except ValueError:
            embed = create_error_embed('خطأ', 'السعر يجب أن يكون رقماً')
            await interaction.response.send_message(embed=embed, ephemeral=True)


class EditProductModal(ui.Modal, title='✏️ تعديل المنتج'):
    name = ui.TextInput(label='الاسم الجديد', required=True)
    description = ui.TextInput(label='الوصف الجديد', required=True, style=discord.TextStyle.paragraph)
    price = ui.TextInput(label='السعر الجديد', required=True)
    
    def __init__(self, product_id, current_name, current_desc, current_price):
        super().__init__()
        self.product_id = product_id
        self.name.default_value = current_name
        self.description.default_value = current_desc
        self.price.default_value = str(current_price)
    
    async def on_submit(self, interaction: discord.Interaction):
        try:
            price = float(self.price.value)
            
            await db.update_product(
                self.product_id,
                name=self.name.value,
                description=self.description.value,
                price=price
            )
            
            embed = create_success_embed(
                'تم التحديث',
                f'تم تحديث المنتج **{self.name.value}** بنجاح!'
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            
        except ValueError:
            embed = create_error_embed('خطأ', 'السعر يجب أن يكون رقماً')
            await interaction.response.send_message(embed=embed, ephemeral=True)


class PaymentModal(ui.Modal, title='💳 معلومات الدفع'):
    payment_info = ui.TextInput(
        label='معلومات الدفع',
        placeholder='رقم الحساب البنكي أو معلومات التحويل...',
        style=discord.TextStyle.paragraph,
        required=True
    )
    
    async def on_submit(self, interaction: discord.Interaction):
        from database.db import db
        await db.set_setting(interaction.guild_id, 'payment_info', self.payment_info.value)
        
        embed = create_success_embed('تم الحفظ', 'تم حفظ معلومات الدفع بنجاح!')
        await interaction.response.send_message(embed=embed, ephemeral=True)


# ═══════════════════════════════════════════
# الأزرار (Views)
# ═══════════════════════════════════════════

class CategorySelectView(ui.View):
    def __init__(self, name, description, price, stock):
        super().__init__(timeout=60)
        self.product_name = name
        self.product_description = description
        self.product_price = price
        self.product_stock = stock
        
        select = ui.Select(
            placeholder='اختر التصنيف...',
            options=[
                ui.SelectOption(label='روبلكس', value='roblox', emoji='🎮'),
                ui.SelectOption(label='ألعاب', value='games', emoji='🎯'),
                ui.SelectOption(label='حسابات', value='accounts', emoji='👤'),
                ui.SelectOption(label='خدمات', value='services', emoji='⚙️'),
            ]
        )
        select.callback = self.select_callback
        self.add_item(select)
    
    async def select_callback(self, interaction: discord.Interaction):
        category = self.children[0].values[0]
        
        product_id = await db.add_product(
            name=self.product_name,
            description=self.product_description,
            category=category,
            price=self.product_price,
            stock=self.product_stock
        )
        
        category_name = CATEGORIES.get(category, category)
        embed = create_success_embed(
            'تمت الإضافة',
            f'**{self.product_name}**\n'
            f'🏷️ التصنيف: {category_name}\n'
            f'💰 السعر: {self.product_price:.2f} ج.م\n'
            f'📦 المخزون: {self.product_stock}\n'
            f'🆔 رقم المنتج: {product_id}'
        )
        await interaction.response.edit_message(embed=embed, view=None)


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


class ProductsListView(ui.View):
    def __init__(self, products, page=0):
        super().__init__(timeout=120)
        self.products = products
        self.page = page
        self.per_page = 5
        self.max_pages = (len(products) - 1) // self.per_page + 1 if products else 0
        
        # Update button states
        self.children[0].disabled = (page == 0)
        self.children[1].disabled = (page >= self.max_pages - 1)
    
    def get_embed(self):
        start = self.page * self.per_page
        end = start + self.per_page
        current_products = self.products[start:end]
        
        embed = discord.Embed(
            title=f'📦 المنتجات ({self.page + 1}/{self.max_pages})',
            color=COLOR_INFO
        )
        
        for p in current_products:
            stock = p['stock'] if p['stock'] > 0 else 'غير محدود'
            status = '🟢' if p['is_active'] else '🔴'
            embed.add_field(
                name=f'{status} {p["name"]} (ID: {p["id"]})',
                value=f'💰 {p["price"]:.2f} ج.م | 📦 {stock} | 🏷️ {CATEGORIES.get(p["category"], p["category"])}',
                inline=False
            )
        
        return embed
    
    @ui.button(label='◀️ السابق', style=discord.ButtonStyle.secondary)
    async def prev_page(self, interaction: discord.Interaction, button: ui.Button):
        self.page -= 1
        await interaction.response.edit_message(embed=self.get_embed(), view=self)
    
    @ui.button(label='التالي ▶️', style=discord.ButtonStyle.secondary)
    async def next_page(self, interaction: discord.Interaction, button: ui.Button):
        self.page += 1
        await interaction.response.edit_message(embed=self.get_embed(), view=self)
    
    @ui.button(label='🗑️ حذف', style=discord.ButtonStyle.danger)
    async def delete_product(self, interaction: discord.Interaction, button: ui.Button):
        start = self.page * self.per_page
        products_page = self.products[start:start + self.per_page]
        
        select = ui.Select(
            placeholder='اختر منتج للحذف...',
            options=[ui.SelectOption(label=p['name'][:25], value=str(p['id'])) for p in products_page]
        )
        
        async def select_callback(interaction: discord.Interaction):
            product_id = int(select.values[0])
            product = await db.get_product(product_id)
            
            confirm_view = DeleteConfirmView(product_id, product['name'])
            embed = discord.Embed(
                title='⚠️ تأكيد الحذف',
                description=f'هل أنت متأكد من حذف **{product["name"]}**؟',
                color=COLOR_WARNING
            )
            await interaction.response.send_message(embed=embed, view=confirm_view, ephemeral=True)
        
        select.callback = select_callback
        
        view = ui.View()
        view.add_item(select)
        await interaction.response.send_message(view=view, ephemeral=True)
    
    @ui.button(label='✏️ تعديل', style=discord.ButtonStyle.primary)
    async def edit_product(self, interaction: discord.Interaction, button: ui.Button):
        start = self.page * self.per_page
        products_page = self.products[start:start + self.per_page]
        
        select = ui.Select(
            placeholder='اختر منتج للتعديل...',
            options=[ui.SelectOption(label=p['name'][:25], value=str(p['id'])) for p in products_page]
        )
        
        async def select_callback(interaction: discord.Interaction):
            product_id = int(select.values[0])
            product = await db.get_product(product_id)
            
            modal = EditProductModal(
                product_id=product_id,
                current_name=product['name'],
                current_desc=product['description'] or '',
                current_price=product['price']
            )
            await interaction.response.send_modal(modal)
        
        select.callback = select_callback
        
        view = ui.View()
        view.add_item(select)
        await interaction.response.send_message(view=view, ephemeral=True)
    
    @ui.button(label='👁️ عرض', style=discord.ButtonStyle.success)
    async def view_product(self, interaction: discord.Interaction, button: ui.Button):
        start = self.page * self.per_page
        products_page = self.products[start:start + self.per_page]
        
        select = ui.Select(
            placeholder='اختر منتج لعرضه...',
            options=[ui.SelectOption(label=p['name'][:25], value=str(p['id'])) for p in products_page]
        )
        
        async def select_callback(interaction: discord.Interaction):
            product_id = int(select.values[0])
            product = await db.get_product(product_id)
            embed = product_embed(product)
            await interaction.response.send_message(embed=embed, ephemeral=True)
        
        select.callback = select_callback
        
        view = ui.View()
        view.add_item(select)
        await interaction.response.send_message(view=view, ephemeral=True)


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
    
    @ui.button(label='📦 المنتجات', style=discord.ButtonStyle.blurple, emoji='📦', row=0)
    async def list_products(self, interaction: discord.Interaction, button: ui.Button):
        products = await db.get_products(active_only=False)
        
        if not products:
            embed = create_error_embed('المنتجات', 'لا يوجد منتجات')
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        view = ProductsListView(products)
        await interaction.response.send_message(embed=view.get_embed(), view=view, ephemeral=True)
    
    @ui.button(label='📋 الطلبات', style=discord.ButtonStyle.blurple, emoji='📋', row=1)
    async def list_orders(self, interaction: discord.Interaction, button: ui.Button):
        orders = await db.get_all_orders()
        
        if not orders:
            embed = create_error_embed('الطلبات', 'لا توجد طلبات')
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        embed = discord.Embed(title='📦 جميع الطلبات', color=COLOR_INFO)
        
        for order in orders[:25]:
            status_emoji = '⏳' if order["status"] == "pending" else '✅' if order["status"] == "delivered" else '❌'
            embed.add_field(
                name=f'{status_emoji} {order["order_id"]}',
                value=f'{order["product_name"]} - {order["total_price"]:.2f} ج.م\n'
                      f'المشتري: <@{order["user_id"]}>',
                inline=True
            )
        
        await interaction.response.send_message(embed=embed, ephemeral=True)
    
    @ui.button(label='📊 المالية', style=discord.ButtonStyle.primary, emoji='📊', row=1)
    async def finance(self, interaction: discord.Interaction, button: ui.Button):
        summary = await db.get_finance_summary(30)
        
        total = summary["total_orders"] or 0
        completed = summary["completed"] or 0
        pending = summary["pending"] or 0
        cancelled = summary["cancelled"] or 0
        revenue = summary["revenue"] or 0
        
        embed = discord.Embed(title='📊 التقرير المالي - الشهر', color=COLOR_SUCCESS)
        embed.add_field(name='📦 الطلبات', value=f'{total} طلب', inline=True)
        embed.add_field(name='✅ المكتملة', value=f'{completed} طلب', inline=True)
        embed.add_field(name='⏳ قيد الانتظار', value=f'{pending} طلب', inline=True)
        embed.add_field(name='❌ ملغاة', value=f'{cancelled} طلب', inline=True)
        embed.add_field(name='💰 الإيرادات', value=f'{revenue:.2f} ج.م', inline=True)
        
        await interaction.response.send_message(embed=embed, ephemeral=True)
    
    @ui.button(label='💳 الدفع', style=discord.ButtonStyle.grey, emoji='💳', row=2)
    async def payment(self, interaction: discord.Interaction, button: ui.Button):
        modal = PaymentModal()
        await interaction.response.send_modal(modal)
    
    @ui.button(label='🔍 بحث عن طلب', style=discord.ButtonStyle.grey, emoji='🔍', row=2)
    async def search_order(self, interaction: discord.Interaction, button: ui.Button):
        modal = SearchOrderModal()
        await interaction.response.send_modal(modal)


class SearchOrderModal(ui.Modal, title='🔍 بحث عن طلب'):
    order_id = ui.TextInput(label='رقم الطلب', placeholder='ORD-12345', required=True)
    
    async def on_submit(self, interaction: discord.Interaction):
        order = await db.get_order(self.order_id.value)
        
        if not order:
            embed = create_error_embed('خطأ', 'الطلب غير موجود')
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        status_emoji = '⏳' if order["status"] == "pending" else '✅' if order["status"] == "delivered" else '❌'
        
        embed = discord.Embed(
            title=f'📋 الطلب {order["order_id"]}',
            color=COLOR_INFO
        )
        embed.add_field(name='🎮 المنتج', value=order["product_name"], inline=True)
        embed.add_field(name='💰 المبلغ', value=f'{order["total_price"]:.2f} ج.م', inline=True)
        embed.add_field(name='📦 الحالة', value=status_emoji, inline=True)
        embed.add_field(name='👤 المشتري', value=f'<@{order["user_id"]}>', inline=True)
        embed.add_field(name='📅 التاريخ', value=order["created_at"], inline=True)
        
        # Action buttons
        view = OrderActionView(order["order_id"], order["status"])
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)


class OrderActionView(ui.View):
    def __init__(self, order_id, status):
        super().__init__(timeout=60)
        self.order_id = order_id
        
        # Disable buttons based on status
        self.children[0].disabled = (status != 'pending')  # confirm
        self.children[1].disabled = (status != 'paid')      # deliver
        self.children[2].disabled = (status in ['delivered', 'cancelled'])  # cancel
    
    @ui.button(label='✅ تأكيد الدفع', style=discord.ButtonStyle.green)
    async def confirm_payment(self, interaction: discord.Interaction, button: ui.Button):
        await db.update_order_status(self.order_id, "paid")
        embed = create_success_embed('تم التأكيد', f'تم تأكيد الدفع للطلب **{self.order_id}**')
        await interaction.response.edit_message(embed=embed, view=None)
        
        order = await db.get_order(self.order_id)
        try:
            user = await interaction.client.fetch_user(order["user_id"])
            await user.send(f'✅ تم تأكيد الدفع للطلب **{self.order_id}**. يرجى انتظار التسليم.')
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
            await user.send(f'❌ تم إلغاء الطلب **{self.order_id}**.')
        except:
            pass


# ═══════════════════════════════════════════
# Cog الرئيسي
# ═══════════════════════════════════════════

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
    
    @commands.command(name='admin', aliases=['الادارة', 'ادارة'])
    @commands.has_permissions(administrator=True)
    async def admin_panel(self, ctx):
        """فتح لوحة الإدارة"""
        embed = discord.Embed(
            title='🛡️ لوحة الإدارة',
            description='اختر الإجراء المطلوب:',
            color=COLOR_INFO
        )
        embed.add_field(
            name='📦 المنتجات',
            value='إضافة، تعديل، حذف، عرض المنتجات',
            inline=False
        )
        embed.add_field(
            name='📋 الطلبات',
            value='عرض الطلبات، تأكيد الدفع، التسليم، الإلغاء',
            inline=False
        )
        embed.add_field(
            name='📊 المالية',
            value='التقارير المالية والإحصائيات',
            inline=False
        )
        embed.set_footer(text='جميع الأزرار متاحة في اللوحة')
        
        await ctx.send(embed=embed, view=AdminPanelView())
    
    @commands.command(name='orders', aliases=['الطلبات'])
    @commands.has_permissions(administrator=True)
    async def list_orders(self, ctx, status=None):
        """عرض جميع الطلبات"""
        orders = await db.get_all_orders(status=status)
        
        if not orders:
            embed = create_error_embed('الطلبات', 'لا توجد طلبات')
            await ctx.send(embed=embed)
            return
        
        embed = discord.Embed(title='📦 جميع الطلبات', color=COLOR_INFO)
        
        for order in orders[:25]:
            status_emoji = '⏳' if order["status"] == "pending" else '✅' if order["status"] == "delivered" else '❌'
            embed.add_field(
                name=f'{status_emoji} {order["order_id"]}',
                value=f'{order["product_name"]} - {order["total_price"]:.2f} ج.م\n'
                      f'المشتري: <@{order["user_id"]}>',
                inline=True
            )
        
        await ctx.send(embed=embed)

async def setup(bot):
    await bot.add_cog(Admin(bot))
