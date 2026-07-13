import discord
from discord.ext import commands
from database.db import db
from config import COLOR_TICKET, COLOR_INFO, COLOR_SUCCESS, COLOR_ERROR
from utils.helpers import is_admin, is_admin_dynamic, generate_order_id, create_error_embed, create_success_embed
from utils.helpers import format_price, get_category_emoji, BOT_OWNER_ID
from utils.settings import settings


class OpenTicketButton(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label='فتح تكت', style=discord.ButtonStyle.green, emoji='🎫', custom_id='open_ticket_btn')
    async def open_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        user_id = interaction.user.id

        open_tickets = await db.get_user_tickets(user_id, status='open')
        claimed_tickets = await db.get_user_tickets(user_id, status='claimed')

        if open_tickets or claimed_tickets:
            embed = create_error_embed(' TICKET مفتوح', 'لديك تكت مفتوح بالفعل!')
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        ticket_id = f'TKT-{interaction.user.id % 100000:05d}'
        guild = interaction.guild
        ticket_category_id = await settings.get_ticket_category(guild.id)
        ticket_support_role_id = await settings.get_ticket_support_role(guild.id)
        category = guild.get_channel(ticket_category_id) if ticket_category_id else None

        overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            interaction.user: discord.PermissionOverwrite(view_channel=True, send_messages=True, attach_files=True, embed_links=True),
            guild.me: discord.PermissionOverwrite(view_channel=True, send_messages=True, manage_channels=True, manage_messages=True)
        }

        if ticket_support_role_id:
            support_role = guild.get_role(ticket_support_role_id)
            if support_role:
                overwrites[support_role] = discord.PermissionOverwrite(view_channel=True, send_messages=True, attach_files=True, embed_links=True)

        channel_name = f'ticket-{interaction.user.name}'
        channel = await guild.create_text_channel(name=channel_name, category=category, overwrites=overwrites, topic=f'Ticket for {interaction.user.name} ({interaction.user.id})')
        await db.create_ticket(ticket_id, channel.id, user_id)

        embed = discord.Embed(title=f'🎫 تcket #{ticket_id}', description=f'مرحباً {interaction.user.mention}!\n\nاختر من الأزرار أدناه.', color=COLOR_TICKET)
        embed.add_field(name='📋 تعليمات', value='• اضغط **📦 المنتجات** لعرض المنتجات\n• اضغط **✅ استلام** (للإدارة)\n• اضغط **🔒 إغلاق** (للإدارة)', inline=False)
        embed.set_footer(text=f'تم الإنشاء بواسطة {interaction.user.name}')

        await channel.send(embed=embed, view=TicketControlView(ticket_id, interaction.user.id))

        log_channel_id = await settings.get_ticket_log_channel(guild.id)
        log_channel = guild.get_channel(log_channel_id) if log_channel_id else None
        if log_channel:
            log_embed = discord.Embed(title='🎫 تcket جديد', description=f'تم فتح تcket بواسطة {interaction.user.mention}', color=COLOR_TICKET)
            log_embed.add_field(name='رقم التكت', value=ticket_id, inline=True)
            log_embed.add_field(name='الروم', value=channel.mention, inline=True)
            await log_channel.send(embed=log_embed)

        embed = create_success_embed('تم فتح التكت', f'{channel.mention}')
        await interaction.response.send_message(embed=embed, ephemeral=True)


class TicketControlView(discord.ui.View):
    def __init__(self, ticket_id: str, user_id: int):
        super().__init__(timeout=None)
        self.ticket_id = ticket_id
        self.user_id = user_id

    @discord.ui.button(label='المنتجات', style=discord.ButtonStyle.blurple, emoji='📦', custom_id='tc_products')
    async def show_products(self, interaction: discord.Interaction, button: discord.ui.Button):
        products = await db.get_products()
        if not products:
            embed = create_error_embed('المنتجات', 'لا يوجد منتجات')
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        embed = discord.Embed(title='🛒 المنتجات المتاحة', description='اختر منتج بالضغط على الزر:', color=COLOR_INFO)
        view = ProductsView(self.ticket_id, self.user_id, products)
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

    @discord.ui.button(label='استلام', style=discord.ButtonStyle.green, emoji='✅', custom_id='tc_claim')
    async def claim_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        # Bot owner or guild owner always allowed
        if interaction.user.id != BOT_OWNER_ID and interaction.user.id != interaction.guild.owner_id:
            user_roles = [role.id for role in interaction.user.roles]
            if not await is_admin_dynamic(interaction.guild.id, interaction.user.id, user_roles):
                embed = create_error_embed('خطأ', 'ليس لديك صلاحية')
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return

        ticket = await db.get_ticket(self.ticket_id)
        if not ticket or ticket['status'] != 'open':
            embed = create_error_embed('خطأ', 'التكت غير متاح')
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        await db.claim_ticket(self.ticket_id, interaction.user.id)
        embed = discord.Embed(title=f'🎫 #{self.ticket_id}', description=f'تم الاستلام بواسطة {interaction.user.mention}', color=COLOR_TICKET)
        await interaction.response.send_message(embed=embed)

        log_channel_id = await settings.get_ticket_log_channel(interaction.guild.id)
        log_channel = interaction.guild.get_channel(log_channel_id) if log_channel_id else None
        if log_channel:
            log_embed = discord.Embed(title='✅ استلام تكت', description=f'{interaction.user.mention} استلم التكت #{self.ticket_id}', color=COLOR_SUCCESS)
            await log_channel.send(embed=log_embed)

    @discord.ui.button(label='إغلاق', style=discord.ButtonStyle.red, emoji='🔒', custom_id='tc_close')
    async def close_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        # Bot owner or guild owner always allowed
        if interaction.user.id != BOT_OWNER_ID and interaction.user.id != interaction.guild.owner_id:
            user_roles = [role.id for role in interaction.user.roles]
            if not await is_admin_dynamic(interaction.guild.id, interaction.user.id, user_roles):
                embed = create_error_embed('خطأ', 'ليس لديك صلاحية')
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return

        ticket = await db.get_ticket(self.ticket_id)
        if not ticket:
            embed = create_error_embed('خطأ', 'التكت غير موجود')
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        await db.close_ticket(self.ticket_id)

        log_channel_id = await settings.get_ticket_log_channel(interaction.guild.id)
        log_channel = interaction.guild.get_channel(log_channel_id) if log_channel_id else None
        if log_channel:
            log_embed = discord.Embed(title='🔒 إغلاق تكت', description=f'{interaction.user.mention} أغلق التكت #{self.ticket_id}', color=COLOR_ERROR)
            await log_channel.send(embed=log_embed)

        embed = create_success_embed('تم الإغلاق', 'سيتم حذف الروم...')
        await interaction.response.send_message(embed=embed)
        await interaction.channel.delete(reason=f'Ticket {self.ticket_id} closed')


class ProductsView(discord.ui.View):
    def __init__(self, ticket_id: str, user_id: int, products):
        super().__init__(timeout=120)
        self.ticket_id = ticket_id
        self.user_id = user_id

        for product in products[:5]:
            btn = discord.ui.Button(label=product['name'][:25], style=discord.ButtonStyle.primary, emoji=get_category_emoji(product['category']))
            btn.callback = self._make_callback(product['id'], product['name'], product['price'])
            self.add_item(btn)

    def _make_callback(self, pid, pname, pprice):
        async def callback(interaction: discord.Interaction):
            await db.update_ticket_product(self.ticket_id, pid)
            order_id = generate_order_id()
            await db.create_order(order_id=order_id, user_id=interaction.user.id, product_id=pid, quantity=1, total_price=pprice)
            await db.add_or_update_user(interaction.user.id, interaction.user.name)

            currency = await settings.get_currency(interaction.guild.id)
            embed = discord.Embed(title='✅ تم اختيار المنتج', color=COLOR_SUCCESS)
            embed.add_field(name='🎮 المنتج', value=pname, inline=True)
            embed.add_field(name='💰 السعر', value=format_price(pprice, currency), inline=True)
            embed.add_field(name='📋 رقم الطلب', value=order_id, inline=True)
            embed.add_field(name='📱 الدفع', value='تواصل مع الأدمن لتأكيد الدفع', inline=False)
            await interaction.response.send_message(embed=embed)

            ticket_embed = discord.Embed(description=f'{interaction.user.mention} اختار **{pname}** ({format_price(pprice, currency)})', color=COLOR_TICKET)
            await interaction.channel.send(embed=ticket_embed)
        return callback
