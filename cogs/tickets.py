import discord
import asyncio
from discord.ext import commands
from database.db import db
from config import (
    COLOR_TICKET, COLOR_INFO, COLOR_SUCCESS, COLOR_ERROR, TICKET_STATUS
)
from utils.helpers import is_admin, is_admin_dynamic, create_error_embed, create_success_embed
from utils.ticket_views import OpenTicketButton
from utils.settings import settings

class Tickets(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # Register persistent view
        self.bot.add_view(OpenTicketButton())
    
    @commands.command(name='ticket-panel', aliases=['لوحة_التكتات'])
    @commands.has_permissions(administrator=True)
    async def ticket_panel(self, ctx):
        """إرسال لوحة فتح التكتات"""
        embed = discord.Embed(
            title='🎫 مرحباً بك في الدعم الفني',
            description='اذا كنت تحتاج مساعدة أو تريد شراء منتج، اضغط الزر أدناه لفتح تكت جديد.',
            color=COLOR_TICKET
        )
        
        embed.add_field(
            name='📋 كيف يعمل التكت؟',
            value='1. اضغط **فتح تكت**\n'
                  '2. سيُنشأ روم خاص بك\n'
                  '3. اختر المنتج أو تواصل مع الإدارة\n'
                  '4. سيتم إغلاق التكت بعد الحل',
            inline=False
        )
        
        embed.set_footer(text='جميع التكتات سرية ومرئية لك والإدارة فقط')
        
        await ctx.send(embed=embed, view=OpenTicketButton())
    
    @commands.command(name='tickets', aliases=['التكتات'])
    @commands.has_permissions(administrator=True)
    async def list_tickets(self, ctx, status=None):
        """عرض جميع التكتات"""
        tickets = await db.get_all_tickets(status=status)
        
        if not tickets:
            embed = create_error_embed('التكتات', 'لا توجد تكتات')
            await ctx.send(embed=embed)
            return
        
        embed = discord.Embed(
            title='🎫 جميع التكتات',
            color=COLOR_TICKET
        )
        
        for ticket in tickets[:25]:
            status_emoji = TICKET_STATUS.get(ticket['status'], '❓')
            user = self.bot.get_user(ticket['user_id'])
            user_name = user.name if user else str(ticket['user_id'])
            
            embed.add_field(
                name=f'{status_emoji} {ticket["ticket_id"]}',
                value=f'👤 {user_name}\n'
                      f'📅 {ticket["created_at"]}',
                inline=True
            )
        
        await ctx.send(embed=embed)
    
    @commands.command(name='ticket', aliases=['تكت'])
    @commands.has_permissions(administrator=True)
    async def view_ticket(self, ctx, ticket_id: str):
        """عرض تفاصيل تكت"""
        ticket = await db.get_ticket(ticket_id)
        
        if not ticket:
            embed = create_error_embed('خطأ', 'التكت غير موجود')
            await ctx.send(embed=embed)
            return
        
        embed = discord.Embed(
            title=f'🎫 تcket #{ticket["ticket_id"]}',
            color=COLOR_TICKET
        )
        
        user = self.bot.get_user(ticket['user_id'])
        user_name = user.mention if user else str(ticket['user_id'])
        
        status_emoji = TICKET_STATUS.get(ticket['status'], '❓')
        
        embed.add_field(name='👤 الزبون', value=user_name, inline=True)
        embed.add_field(name='📦 الحالة', value=status_emoji, inline=True)
        embed.add_field(name='📅 الإنشاء', value=ticket['created_at'], inline=True)
        
        if ticket['claimed_by']:
            claimed_user = self.bot.get_user(ticket['claimed_by'])
            claimed_name = claimed_user.mention if claimed_user else str(ticket['claimed_by'])
            embed.add_field(name='✅ تم الاستلام بواسطة', value=claimed_name, inline=True)
        
        if ticket['product_id']:
            product = await db.get_product(ticket['product_id'])
            if product:
                embed.add_field(name='🎮 المنتج المختار', value=product['name'], inline=True)
        
        channel = self.bot.get_channel(ticket['channel_id'])
        if channel:
            embed.add_field(name='🔗 الروم', value=channel.mention, inline=True)
        
        await ctx.send(embed=embed)
    
    @commands.command(name='close', aliases=['إغلاق'])
    @commands.has_permissions(administrator=True)
    async def close_ticket(self, ctx, ticket_id: str = None):
        """إغلاق تكت"""
        # If no ticket_id, try to close current channel's ticket
        if not ticket_id:
            ticket = await db.get_ticket_by_channel(ctx.channel.id)
            if ticket:
                ticket_id = ticket['ticket_id']
            else:
                embed = create_error_embed('خطأ', 'لم يتم العثور على تكت في هذا الروم')
                await ctx.send(embed=embed)
                return
        
        ticket = await db.get_ticket(ticket_id)
        
        if not ticket:
            embed = create_error_embed('خطأ', 'التكت غير موجود')
            await ctx.send(embed=embed)
            return
        
        if ticket['status'] == 'closed':
            embed = create_error_embed('خطأ', 'التكت مغلق بالفعل')
            await ctx.send(embed=embed)
            return
        
        # Close ticket
        await db.close_ticket(ticket_id)
        
        # Log
        log_channel_id = await settings.get_ticket_log_channel(ctx.guild.id)
        log_channel = self.bot.get_channel(log_channel_id) if log_channel_id else None
        if log_channel:
            log_embed = discord.Embed(
                title='🔒 تم إغلاق التكت',
                description=f'تم إغلاق التكت #{ticket_id} بواسطة {ctx.author.mention}',
                color=COLOR_ERROR
            )
            await log_channel.send(embed=log_embed)
        
        # Response
        embed = create_success_embed('تم الإغلاق', 'سيتم حذف التكت خلال ثوانٍ...')
        await ctx.send(embed=embed)
        
        # Delete channel after delay
        await asyncio.sleep(3)
        await ctx.channel.delete(reason=f'Ticket {ticket_id} closed by {ctx.author}')
    
    @commands.command(name='add', aliases=['اضافة_شخص'])
    @commands.has_permissions(administrator=True)
    async def add_to_ticket(self, ctx, member: discord.Member):
        """إضافة شخص للتكت"""
        ticket = await db.get_ticket_by_channel(ctx.channel.id)
        
        if not ticket:
            embed = create_error_embed('خطأ', 'هذا الروم ليس تكتاً')
            await ctx.send(embed=embed)
            return
        
        # Add permissions
        await ctx.channel.set_permissions(member, 
            view_channel=True,
            send_messages=True,
            attach_files=True,
            embed_links=True
        )
        
        embed = create_success_embed(
            'تمت الإضافة',
            f'تم إضافة {member.mention} للتكت بنجاح'
        )
        await ctx.send(embed=embed)
    
    @commands.command(name='remove', aliases=['حذف_شخص'])
    @commands.has_permissions(administrator=True)
    async def remove_from_ticket(self, ctx, member: discord.Member):
        """حذف شخص من التكت"""
        ticket = await db.get_ticket_by_channel(ctx.channel.id)
        
        if not ticket:
            embed = create_error_embed('خطأ', 'هذا الروم ليس تكتاً')
            await ctx.send(embed=embed)
            return
        
        # Remove permissions
        await ctx.channel.set_permissions(member, overwrite=None)
        
        embed = create_success_embed(
            'تم الحذف',
            f'تم حذف {member.mention} من التكت بنجاح'
        )
        await ctx.send(embed=embed)
    
    @commands.command(name='rename', aliases=['إعادة_تسمية'])
    @commands.has_permissions(administrator=True)
    async def rename_ticket(self, ctx, *, name: str):
        """إعادة تسمية التكت"""
        ticket = await db.get_ticket_by_channel(ctx.channel.id)
        
        if not ticket:
            embed = create_error_embed('خطأ', 'هذا الروم ليس تكتاً')
            await ctx.send(embed=embed)
            return
        
        await ctx.channel.edit(name=name)
        
        embed = create_success_embed(
            'تمت إعادة التسمية',
            f'تم تغيير اسم التكت إلى **{name}**'
        )
        await ctx.send(embed=embed)

async def setup(bot):
    await bot.add_cog(Tickets(bot))
