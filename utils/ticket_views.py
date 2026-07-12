import discord
from discord.ext import commands
from database.db import db
from config import (
    COLOR_TICKET, COLOR_INFO, COLOR_SUCCESS, COLOR_ERROR
)
from utils.helpers import is_admin, is_admin_dynamic, generate_order_id, create_error_embed, create_success_embed
from utils.helpers import format_price, get_category_emoji
from utils.settings import settings

class OpenTicketButton(discord.ui.View):
    """زر فتح التكت في روم الـ Support"""
    def __init__(self):
        super().__init__(timeout=None)
    
    @discord.ui.button(label='فتح تكت', style=discord.ButtonStyle.green, emoji='🎫', custom_id='open_ticket')
    async def open_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        user_id = interaction.user.id
        
        # Check if user already has an open ticket
        open_tickets = await db.get_user_tickets(user_id, status='open')
        claimed_tickets = await db.get_user_tickets(user_id, status='claimed')
        
        if open_tickets or claimed_tickets:
            embed = create_error_embed(
                ' TICKET مفتوح',
                'لديك تكت مفتوح بالفعل! يرجى إغلاقه أولاً أو الانتظار حتى يستلمه الأدمن.'
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        # Create ticket
        ticket_id = f'TKT-{interaction.user.id % 100000:05d}'
        
        # Get settings from database
        guild = interaction.guild
        ticket_category_id = await settings.get_ticket_category(guild.id)
        ticket_support_role_id = await settings.get_ticket_support_role(guild.id)
        
        category = guild.get_channel(ticket_category_id) if ticket_category_id else None
        
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            interaction.user: discord.PermissionOverwrite(
                view_channel=True,
                send_messages=True,
                attach_files=True,
                embed_links=True
            ),
            guild.me: discord.PermissionOverwrite(
                view_channel=True,
                send_messages=True,
                manage_channels=True,
                manage_messages=True
            )
        }
        
        # Add support role if configured
        if ticket_support_role_id:
            support_role = guild.get_role(ticket_support_role_id)
            if support_role:
                overwrites[support_role] = discord.PermissionOverwrite(
                    view_channel=True,
                    send_messages=True,
                    attach_files=True,
                    embed_links=True
                )
        
        # Create channel
        channel_name = f'ticket-{interaction.user.name}'
        channel = await guild.create_text_channel(
            name=channel_name,
            category=category,
            overwrites=overwrites,
            topic=f'Ticket for {interaction.user.name} ({interaction.user.id})'
        )
        
        # Save to database
        await db.create_ticket(ticket_id, channel.id, user_id)
        
        # Send welcome embed with buttons
        embed = discord.Embed(
            title=f'🎫 تcket #{ticket_id}',
            description=f'مرحباً {interaction.user.mention}!\n\n'
                       'اذا كنت تحتاج مساعدة أو تريد شراء منتج، اختر من القائمة أدناه.',
            color=COLOR_TICKET
        )
        
        embed.add_field(
            name='📋 تعليمات',
            value='• اضغط **📦 المنتجات** لعرض المنتجات المتاحة\n'
                  '• اضغط **✅ استلام** لاستلام التكت (للإدارة فقط)\n'
                  '• اضغط **🔒 إغلاق** لإغلاق التكت (للإدارة فقط)',
            inline=False
        )
        
        embed.set_footer(text=f'تم الإنشاء بواسطة {interaction.user.name}')
        
        await channel.send(
            embed=embed,
            view=TicketControlView(ticket_id, interaction.user.id)
        )
        
        # Log
        log_channel_id = await settings.get_ticket_log_channel(guild.id)
        log_channel = guild.get_channel(log_channel_id) if log_channel_id else None
        if log_channel:
            log_embed = discord.Embed(
                title='🎫 تcket جديد',
                description=f'تم فتح تcket جديد بواسطة {interaction.user.mention}',
                color=COLOR_TICKET
            )
            log_embed.add_field(name='رقم التكت', value=ticket_id, inline=True)
            log_embed.add_field(name='الروم', value=channel.mention, inline=True)
            await log_channel.send(embed=log_embed)
        
        # Response
        embed = create_success_embed(
            'تم فتح التكت',
            f'تم إنشاء التكت بنجاح! {channel.mention}'
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)


class TicketControlView(discord.ui.View):
    """أزرار التحكم في التكت"""
    def __init__(self, ticket_id: str, user_id: int):
        super().__init__(timeout=None)
        self.ticket_id = ticket_id
        self.user_id = user_id
    
    @discord.ui.button(label='المنتجات', style=discord.ButtonStyle.blurple, emoji='📦', custom_id='ticket_products')
    async def show_products(self, interaction: discord.Interaction, button: discord.ui.Button):
        products = await db.get_products()
        
        if not products:
            embed = create_error_embed('المنتجات', 'لا يوجد منتجات متاحة حالياً')
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        embed = discord.Embed(
            title='🛒 المنتجات المتاحة',
            description='اختر المنتج الذي تريد شراءه:',
            color=COLOR_INFO
        )
        
        view = ProductsView(self.ticket_id, self.user_id, products)
        
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
    
    @discord.ui.button(label='استلام', style=discord.ButtonStyle.green, emoji='✅', custom_id='claim_ticket')
    async def claim_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        # Check admin permissions from database
        user_roles = [role.id for role in interaction.user.roles]
        if not await is_admin_dynamic(interaction.guild.id, interaction.user.id, user_roles):
            embed = create_error_embed('خطأ', 'ليس لديك صلاحية لاستلام التكت')
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        ticket = await db.get_ticket(self.ticket_id)
        
        if not ticket:
            embed = create_error_embed('خطأ', 'التكت غير موجود')
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        if ticket['status'] != 'open':
            embed = create_error_embed('خطأ', 'التكت غير متاح للاستلام')
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        # Claim ticket
        await db.claim_ticket(self.ticket_id, interaction.user.id)
        
        # Update embed
        embed = discord.Embed(
            title=f'🎫 تcket #{self.ticket_id}',
            description=f'تم استلام التكت بواسطة {interaction.user.mention}',
            color=COLOR_TICKET
        )
        
        await interaction.response.send_message(embed=embed)
        
        # Log
        log_channel_id = await settings.get_ticket_log_channel(interaction.guild.id)
        log_channel = interaction.guild.get_channel(log_channel_id) if log_channel_id else None
        if log_channel:
            log_embed = discord.Embed(
                title='✅ تم استلام التكت',
                description=f'تم استلام التكت #{self.ticket_id} بواسطة {interaction.user.mention}',
                color=COLOR_SUCCESS
            )
            await log_channel.send(embed=log_embed)
    
    @discord.ui.button(label='إغلاق', style=discord.ButtonStyle.red, emoji='🔒', custom_id='close_ticket')
    async def close_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        # Check admin permissions from database
        user_roles = [role.id for role in interaction.user.roles]
        if not await is_admin_dynamic(interaction.guild.id, interaction.user.id, user_roles):
            embed = create_error_embed('خطأ', 'ليس لديك صلاحية لإغلاق التكت')
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        ticket = await db.get_ticket(self.ticket_id)
        
        if not ticket:
            embed = create_error_embed('خطأ', 'التكت غير موجود')
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        # Close ticket
        await db.close_ticket(self.ticket_id)
        
        # Log
        log_channel_id = await settings.get_ticket_log_channel(interaction.guild.id)
        log_channel = interaction.guild.get_channel(log_channel_id) if log_channel_id else None
        if log_channel:
            log_embed = discord.Embed(
                title='🔒 تم إغلاق التكت',
                description=f'تم إغلاق التكت #{self.ticket_id} بواسطة {interaction.user.mention}',
                color=COLOR_ERROR
            )
            await log_channel.send(embed=log_embed)
        
        # Response
        embed = create_success_embed('تم الإغلاق', 'سيتم حذف التكت خلال ثوانٍ...')
        await interaction.response.send_message(embed=embed)
        
        # Delete channel after delay
        await interaction.channel.delete(reason=f'Ticket {self.ticket_id} closed by {interaction.user}')


class ProductsView(discord.ui.View):
    """عرض المنتجات داخل التكت"""
    def __init__(self, ticket_id: str, user_id: int, products):
        super().__init__(timeout=60)
        self.ticket_id = ticket_id
        self.user_id = user_id
        
        # Add product buttons (max 5 per view)
        for product in products[:5]:
            button = ProductButton(
                label=product['name'][:25],
                style=discord.ButtonStyle.primary,
                emoji=get_category_emoji(product['category']),
                product_id=product['id'],
                product_name=product['name'],
                product_price=product['price'],
                ticket_id=ticket_id
            )
            self.add_item(button)


class ProductButton(discord.ui.Button):
    """زر اختيار منتج"""
    def __init__(self, product_id: int, product_name: str, product_price: float, ticket_id: str, **kwargs):
        super().__init__(**kwargs)
        self.product_id = product_id
        self.product_name = product_name
        self.product_price = product_price
        self.ticket_id = ticket_id
    
    async def callback(self, interaction: discord.Interaction):
        # Update ticket with selected product
        await db.update_ticket_product(self.ticket_id, self.product_id)
        
        # Create order
        order_id = generate_order_id()
        await db.create_order(
            order_id=order_id,
            user_id=interaction.user.id,
            product_id=self.product_id,
            quantity=1,
            total_price=self.product_price
        )
        
        # Update user
        await db.add_or_update_user(interaction.user.id, interaction.user.name)
        
        # Get currency from settings
        currency = await settings.get_currency(interaction.guild.id)
        
        # Success embed
        embed = discord.Embed(
            title='✅ تم اختيار المنتج',
            description=f'تم إنشاء طلب جديد بنجاح!',
            color=COLOR_SUCCESS
        )
        
        embed.add_field(name='🎮 المنتج', value=self.product_name, inline=True)
        embed.add_field(name='💰 السعر', value=format_price(self.product_price, currency), inline=True)
        embed.add_field(name='📋 رقم الطلب', value=order_id, inline=True)
        embed.add_field(
            name='📱 طريقة الدفع',
            value='تواصل مع الأدمن لتأكيد الدفع',
            inline=False
        )
        
        await interaction.response.send_message(embed=embed)
        
        # Notify in ticket channel
        ticket_embed = discord.Embed(
            description=f'{interaction.user.mention} اختار المنتج: **{self.product_name}** ({format_price(self.product_price, currency)})',
            color=COLOR_TICKET
        )
        await interaction.channel.send(embed=ticket_embed)
