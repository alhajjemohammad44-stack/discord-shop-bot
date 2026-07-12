import discord
from discord.ext import commands
from database.db import db
from config import COLOR_SUCCESS, COLOR_INFO
from utils.helpers import is_admin, create_error_embed
from utils.embeds import finance_summary_embed, top_buyers_embed, top_products_embed

class Finance(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
    
    @commands.command(name='finance', aliases=['المالية'])
    @commands.has_permissions(administrator=True)
    async def finance(self, ctx, period='month'):
        """عرض التقرير المالي"""
        days = {
            'day': 1,
            'week': 7,
            'month': 30,
            'year': 365
        }.get(period, 30)
        
        period_name = {
            'day': 'اليوم',
            'week': 'الأسبوع',
            'month': 'الشهر',
            'year': 'السنة'
        }.get(period, 'الشهر')
        
        summary = await db.get_finance_summary(days)
        embed = finance_summary_embed(summary, period_name)
        await ctx.send(embed=embed)
    
    @commands.command(name='top-buyers', aliases=['أفضل_المشترين'])
    @commands.has_permissions(administrator=True)
    async def top_buyers(self, ctx):
        """عرض أفضل المشترين"""
        users = await db.get_top_buyers(10)
        embed = top_buyers_embed(users)
        await ctx.send(embed=embed)
    
    @commands.command(name='top-products', aliases=['أفضل_المنتجات'])
    @commands.has_permissions(administrator=True)
    async def top_products(self, ctx):
        """عرض أكثر المنتجات مبيعاً"""
        products = await db.get_top_products(10)
        embed = top_products_embed(products)
        await ctx.send(embed=embed)
    
    @commands.command(name='stats', aliases=['إحصائيات'])
    @commands.has_permissions(administrator=True)
    async def stats(self, ctx):
        """عرض إحصائيات سريعة"""
        summary = await db.get_finance_summary(30)
        
        embed = discord.Embed(
            title='📊 إحصائيات المتجر',
            color=COLOR_SUCCESS
        )
        
        total_orders = summary["total_orders"] or 0
        completed = summary["completed"] or 0
        revenue = summary["revenue"] or 0
        
        success_rate = (completed / total_orders * 100) if total_orders > 0 else 0
        avg_order = (revenue / completed) if completed > 0 else 0
        
        embed.add_field(name='📦 إجمالي الطلبات', value=str(total_orders), inline=True)
        embed.add_field(name='✅ الطلبات المكتملة', value=str(completed), inline=True)
        embed.add_field(name='📈 نسبة الإتمام', value=f'{success_rate:.1f}%', inline=True)
        embed.add_field(name='💰 إجمالي الإيرادات', value=f'{revenue:.2f} ج.م', inline=True)
        embed.add_field(name='📊 متوسط سعر الطلب', value=f'{avg_order:.2f} ج.م', inline=True)
        
        await ctx.send(embed=embed)
    
    @commands.command(name='daily-report', aliases=['تقرير_يومي'])
    @commands.has_permissions(administrator=True)
    async def daily_report(self, ctx):
        """تقرير يومي"""
        summary = await db.get_finance_summary(1)
        embed = finance_summary_embed(summary, 'اليوم')
        await ctx.send(embed=embed)

async def setup(bot):
    await bot.add_cog(Finance(bot))
