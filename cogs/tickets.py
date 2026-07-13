import discord
import asyncio
from discord.ext import commands
from database.db import db
from config import COLOR_TICKET, COLOR_INFO, COLOR_SUCCESS, COLOR_ERROR, TICKET_STATUS
from utils.helpers import is_admin, is_admin_dynamic, generate_order_id, create_error_embed, create_success_embed
from utils.helpers import format_price, get_category_emoji, BOT_OWNER_ID
from utils.settings import settings


# ═══════════════════════════════════════════
# زر فتح التكت (Persistent)
# ═══════════════════════════════════════════

class OpenTicketButton(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label='فتح تكت', style=discord.ButtonStyle.green, emoji='🎫', custom_id='ticket_open_btn')
    async def open_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        user_id = interaction.user.id
        open_tickets = await db.get_user_tickets(user_id, status='open')
        claimed_tickets = await db.get_user_tickets(user_id, status='claimed')

        if open_tickets or claimed_tickets:
            await interaction.response.send_message(embed=create_error_embed(' TICKET مفتوح', 'لديك تكت مفتوح بالفعل!'), ephemeral=True)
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

        channel = await guild.create_text_channel(name=f'ticket-{interaction.user.name}', category=category, overwrites=overwrites, topic=f'Ticket: {interaction.user.id}')
        await db.create_ticket(ticket_id, channel.id, user_id)

        embed = discord.Embed(title=f'🎫 #{ticket_id}', description=f'مرحباً {interaction.user.mention}!', color=COLOR_TICKET)
        embed.add_field(name='📋 تعليمات', value='• اضغط **📦 المنتجات** لعرض المنتجات\n• اضغط **✅ استلام** (للإدارة)\n• اضغط **🔒 إغلاق** (للإدارة)', inline=False)
        embed.set_footer(text=f'تم الإنشاء بواسطة {interaction.user.name}')

        await channel.send(embed=embed, view=TicketButtons(ticket_id))

        log_channel_id = await settings.get_ticket_log_channel(guild.id)
        log_channel = guild.get_channel(log_channel_id) if log_channel_id else None
        if log_channel:
            log_embed = discord.Embed(title='🎫 تcket جديد', description=f'{interaction.user.mention} فتح تcket #{ticket_id}', color=COLOR_TICKET)
            log_embed.add_field(name='الروم', value=channel.mention, inline=True)
            await log_channel.send(embed=log_embed)

        await interaction.response.send_message(embed=create_success_embed('تم الفتح', f'{channel.mention}'), ephemeral=True)


# ═══════════════════════════════════════════
# أزرار التكت (Persistent)
# ═══════════════════════════════════════════

class TicketButtons(discord.ui.View):
    def __init__(self, ticket_id: str):
        super().__init__(timeout=None)
        self.ticket_id = ticket_id

    @discord.ui.button(label='المنتجات', style=discord.ButtonStyle.blurple, emoji='📦', custom_id='ticket_products_btn')
    async def show_products(self, interaction: discord.Interaction, button: discord.ui.Button):
        products = await db.get_products()
        if not products:
            await interaction.response.send_message(embed=create_error_embed('المنتجات', 'لا يوجد منتجات'), ephemeral=True)
            return

        embed = discord.Embed(title='🛒 المنتجات المتاحة', description='اختر منتج بالضغط على الزر:', color=COLOR_INFO)

        view = discord.ui.View(timeout=120)
        for p in products[:5]:
            btn = discord.ui.Button(label=p['name'][:25], style=discord.ButtonStyle.primary, emoji=get_category_emoji(p['category']), custom_id=f'buy_{p["id"]}')

            async def callback(interaction: discord.Interaction, product=p):
                product_id = product['id']
                product_data = await db.get_product(product_id)
                if not product_data:
                    await interaction.response.send_message(embed=create_error_embed('خطأ', 'المنتج غير موجود'), ephemeral=True)
                    return

                order_id = generate_order_id()
                await db.create_order(order_id=order_id, user_id=interaction.user.id, product_id=product_id, quantity=1, total_price=product_data['price'])
                await db.add_or_update_user(interaction.user.id, interaction.user.name)

                currency = await settings.get_currency(interaction.guild.id)
                embed = discord.Embed(title='✅ تم اختيار المنتج', color=COLOR_SUCCESS)
                embed.add_field(name='🎮 المنتج', value=product_data['name'], inline=True)
                embed.add_field(name='💰 السعر', value=format_price(product_data['price'], currency), inline=True)
                embed.add_field(name='📋 رقم الطلب', value=order_id, inline=True)
                embed.add_field(name='📱 الدفع', value='تواصل مع الأدمن لتأكيد الدفع', inline=False)
                await interaction.response.send_message(embed=embed)

                await interaction.channel.send(embed=discord.Embed(description=f'{interaction.user.mention} اختار **{product_data["name"]}** ({format_price(product_data["price"], currency)})', color=COLOR_TICKET))

            btn.callback = callback
            view.add_item(btn)

        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

    @discord.ui.button(label='استلام', style=discord.ButtonStyle.green, emoji='✅', custom_id='ticket_claim_btn')
    async def claim_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != BOT_OWNER_ID and interaction.user.id != interaction.guild.owner_id:
            user_roles = [role.id for role in interaction.user.roles]
            if not await is_admin_dynamic(interaction.guild.id, interaction.user.id, user_roles):
                await interaction.response.send_message(embed=create_error_embed('خطأ', 'ليس لديك صلاحية'), ephemeral=True)
                return

        ticket = await db.get_ticket(self.ticket_id)
        if not ticket or ticket['status'] != 'open':
            await interaction.response.send_message(embed=create_error_embed('خطأ', 'التكت غير متاح'), ephemeral=True)
            return

        await db.claim_ticket(self.ticket_id, interaction.user.id)
        await interaction.response.send_message(embed=discord.Embed(description=f'✅ تم الاستلام بواسطة {interaction.user.mention}', color=COLOR_TICKET))

    @discord.ui.button(label='إغلاق', style=discord.ButtonStyle.red, emoji='🔒', custom_id='ticket_close_btn')
    async def close_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != BOT_OWNER_ID and interaction.user.id != interaction.guild.owner_id:
            user_roles = [role.id for role in interaction.user.roles]
            if not await is_admin_dynamic(interaction.guild.id, interaction.user.id, user_roles):
                await interaction.response.send_message(embed=create_error_embed('خطأ', 'ليس لديك صلاحية'), ephemeral=True)
                return

        await db.close_ticket(self.ticket_id)
        await interaction.response.send_message(embed=create_success_embed('تم الإغلاق', 'سيتم حذف الروم...'))
        await asyncio.sleep(2)
        await interaction.channel.delete(reason=f'Ticket {self.ticket_id} closed')


# ═══════════════════════════════════════════
# Cog الرئيسي
# ═══════════════════════════════════════════

class Tickets(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.bot.add_view(OpenTicketButton())
        self.bot.add_view(TicketButtons(ticket_id='persistent_0'))

    @commands.command(name='ticket-panel', aliases=['لوحة_التكتات'])
    @commands.has_permissions(administrator=True)
    async def ticket_panel(self, ctx):
        embed = discord.Embed(title='🎫 مرحباً بك في الدعم الفني', description='اضغط الزر أدناه لفتح تكت جديد.', color=COLOR_TICKET)
        embed.add_field(name='📋 كيف يعمل؟', value='1. اضغط **فتح تكت**\n2. يُنشأ روم خاص بك\n3. اختر المنتج أو تواصل مع الإدارة', inline=False)
        embed.set_footer(text='جميع التكتات سرية ومرئية لك والإدارة فقط')
        await ctx.send(embed=embed, view=OpenTicketButton())

    @commands.command(name='tickets', aliases=['التكتات'])
    @commands.has_permissions(administrator=True)
    async def list_tickets(self, ctx, status=None):
        tickets = await db.get_all_tickets(status=status)
        if not tickets:
            await ctx.send(embed=create_error_embed('التكتات', 'لا توجد تكتات'))
            return
        embed = discord.Embed(title='🎫 جميع التكتات', color=COLOR_TICKET)
        for ticket in tickets[:25]:
            emoji = TICKET_STATUS.get(ticket['status'], '❓')
            user = self.bot.get_user(ticket['user_id'])
            embed.add_field(name=f'{emoji} {ticket["ticket_id"]}', value=f'👤 {user.name if user else ticket["user_id"]}', inline=True)
        await ctx.send(embed=embed)

    @commands.command(name='ticket', aliases=['تكت'])
    @commands.has_permissions(administrator=True)
    async def view_ticket(self, ctx, ticket_id: str):
        ticket = await db.get_ticket(ticket_id)
        if not ticket:
            await ctx.send(embed=create_error_embed('خطأ', 'التكت غير موجود'))
            return
        embed = discord.Embed(title=f'🎫 #{ticket["ticket_id"]}', color=COLOR_TICKET)
        user = self.bot.get_user(ticket['user_id'])
        embed.add_field(name='👤 الزبون', value=user.mention if user else str(ticket['user_id']), inline=True)
        embed.add_field(name='📦 الحالة', value=TICKET_STATUS.get(ticket['status'], '❓'), inline=True)
        embed.add_field(name='📅 الإنشاء', value=ticket['created_at'], inline=True)
        if ticket['claimed_by']:
            claimed = self.bot.get_user(ticket['claimed_by'])
            embed.add_field(name='✅ الاستلام', value=claimed.mention if claimed else str(ticket['claimed_by']), inline=True)
        await ctx.send(embed=embed)

    @commands.command(name='close', aliases=['إغلاق'])
    @commands.has_permissions(administrator=True)
    async def close_ticket(self, ctx, ticket_id: str = None):
        if not ticket_id:
            ticket = await db.get_ticket_by_channel(ctx.channel.id)
            if ticket:
                ticket_id = ticket['ticket_id']
            else:
                await ctx.send(embed=create_error_embed('خطأ', 'لم يتم العثور على تكت'))
                return

        ticket = await db.get_ticket(ticket_id)
        if not ticket:
            await ctx.send(embed=create_error_embed('خطأ', 'التكت غير موجود'))
            return

        await db.close_ticket(ticket_id)
        await ctx.send(embed=create_success_embed('تم الإغلاق', 'سيتم حذف الروم...'))
        await asyncio.sleep(3)
        await ctx.channel.delete(reason=f'Ticket {ticket_id} closed')

    @commands.command(name='add', aliases=['اضافة_شخص'])
    @commands.has_permissions(administrator=True)
    async def add_to_ticket(self, ctx, member: discord.Member):
        ticket = await db.get_ticket_by_channel(ctx.channel.id)
        if not ticket:
            await ctx.send(embed=create_error_embed('خطأ', 'هذا الروم ليس تكتاً'))
            return
        await ctx.channel.set_permissions(member, view_channel=True, send_messages=True)
        await ctx.send(embed=create_success_embed('تمت الإضافة', f'تم إضافة {member.mention}'))

    @commands.command(name='remove', aliases=['حذف_شخص'])
    @commands.has_permissions(administrator=True)
    async def remove_from_ticket(self, ctx, member: discord.Member):
        ticket = await db.get_ticket_by_channel(ctx.channel.id)
        if not ticket:
            await ctx.send(embed=create_error_embed('خطأ', 'هذا الروم ليس تكتاً'))
            return
        await ctx.channel.set_permissions(member, overwrite=None)
        await ctx.send(embed=create_success_embed('تم الحذف', f'تم حذف {member.mention}'))


async def setup(bot):
    await bot.add_cog(Tickets(bot))
