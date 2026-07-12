import discord
from discord.ext import commands
from database.db import db
from config import COLOR_INFO, COLOR_SUCCESS
from utils.helpers import is_admin, create_error_embed
from utils.embeds import user_profile_embed

class User(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
    
    @commands.command(name='profile', aliases=['الملف'])
    async def profile(self, ctx, member: discord.Member = None):
        """عرض الملف الشخصي"""
        target = member or ctx.author
        
        user = await db.get_user(target.id)
        
        if not user:
            # Create user if doesn't exist
            await db.add_or_update_user(target.id, target.name)
            user = await db.get_user(target.id)
        
        embed = user_profile_embed(user)
        embed.set_thumbnail(url=target.display_avatar.url)
        await ctx.send(embed=embed)
    
    @commands.command(name='my-stats', aliases=['إحصائياتي'])
    async def my_stats(self, ctx):
        """عرض إحصائياتي"""
        user = await db.get_user(ctx.author.id)
        
        if not user:
            embed = create_error_embed('خطأ', 'لم تقم بأي مشتريات بعد')
            await ctx.send(embed=embed)
            return
        
        embed = discord.Embed(
            title='📊 إحصائياتي',
            color=COLOR_INFO
        )
        
        embed.add_field(name='💰 إجمالي المشتريات', value=f'{user["total_spent"]:.2f} ج.م', inline=True)
        embed.add_field(name='📦 عدد الطلبات', value=str(user["total_orders"]), inline=True)
        embed.add_field(name='📅 تاريخ الانضمام', value=user["created_at"], inline=True)
        
        # Calculate rank
        top_buyers = await db.get_top_buyers(100)
        rank = 'غير مصنف'
        for i, buyer in enumerate(top_buyers, 1):
            if buyer["user_id"] == ctx.author.id:
                rank = f'#{i}'
                break
        
        embed.add_field(name='🏆 الترتيب', value=rank, inline=True)
        
        await ctx.send(embed=embed)
    
    @commands.command(name='leaderboard', aliases=['المتصدرة'])
    async def leaderboard(self, ctx):
        """عرض لوحة المتصدرين"""
        users = await db.get_top_buyers(10)
        
        if not users:
            embed = create_error_embed('لوحة المتصدرين', 'لا يوجد مشترين بعد')
            await ctx.send(embed=embed)
            return
        
        embed = discord.Embed(
            title='🏆 لوحة المتصدرين',
            color=COLOR_SUCCESS
        )
        
        medals = ['🥇', '🥈', '🥉']
        
        for i, user in enumerate(users):
            medal = medals[i] if i < 3 else f'#{i+1}'
            embed.add_field(
                name=f'{medal} {user["username"]}',
                value=f'💰 {user["total_spent"]:.2f} ج.م | 📦 {user["total_orders"]} طلب',
                inline=False
            )
        
        await ctx.send(embed=embed)
    
    @commands.command(name='help-shop', aliases=['مساعدة_المتجر'])
    async def help_shop(self, ctx):
        """عرض مساعدة المتجر"""
        embed = discord.Embed(
            title='📖 مساعدة المتجر',
            description='مرحباً بك في متجرنا! إليك الأوامر المتاحة:',
            color=COLOR_INFO
        )
        
        embed.add_field(
            name='🛒 أوامر المتجر',
            value='`!shop` - عرض جميع المنتجات\n'
                  '`!shop <تصنيف>` - عرض منتجات بتصنيف\n'
                  '`!buy <رقم>` - شراء منتج\n'
                  '`!order <رقم>` - عرض طلب\n'
                  '`!myorders` - عرض طلباتي',
            inline=False
        )
        
        embed.add_field(
            name='👤 أوامر المستخدم',
            value='`!profile` - ملفي الشخصي\n'
                  '`!my-stats` - إحصائياتي\n'
                  '`!leaderboard` - لوحة المتصدرين',
            inline=False
        )
        
        embed.add_field(
            name='💳 طريقة الدفع',
            value='1. اختر المنتج بـ `!buy <رقم>`\n'
                  '2. ستحصل على رقم الطلب\n'
                  '3. تواصل مع الأدمن لتأكيد الدفع\n'
                  '4. انتظر التسليم',
            inline=False
        )
        
        embed.set_footer(text='للتواصل مع الأدمن: افتح تيكت')
        await ctx.send(embed=embed)

async def setup(bot):
    await bot.add_cog(User(bot))
