import discord
from discord.ext import commands
import asyncio
import os
from config import DISCORD_TOKEN, PREFIX
from database.db import db

# Bot setup
intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(
    command_prefix=PREFIX,
    intents=intents,
    help_command=None
)

# Cogs to load
INITIAL_COGS = [
    'cogs.shop',
    'cogs.admin',
    'cogs.finance',
    'cogs.user',
    'cogs.tickets',
    'cogs.setup'
]

@bot.event
async def on_ready():
    print(f'{'='*50}')
    print(f'Bot Name: {bot.user.name}')
    print(f'Bot ID: {bot.user.id}')
    print(f'Prefix: {PREFIX}')
    print(f'Servers: {len(bot.guilds)}')
    print(f'{'='*50}')
    
    # Set activity
    await bot.change_presence(
        activity=discord.Activity(
            type=discord.ActivityType.playing,
            name=f'{PREFIX}help | المتجر'
        )
    )
    
    # Sync slash commands
    try:
        synced = await bot.tree.sync()
        print(f'Synced {len(synced)} commands')
    except Exception as e:
        print(f'Failed to sync commands: {e}')

@bot.event
async def on_message(message):
    # Ignore bot's own messages
    if message.author.bot:
        return
    
    # Process commands
    await bot.process_commands(message)

@bot.event
async def on_command_error(ctx, error):
    # Ignore errors from bot's own messages
    if ctx.author.bot:
        return
    
    if isinstance(error, commands.CommandNotFound):
        return
    elif isinstance(error, commands.MissingRequiredArgument):
        embed = discord.Embed(
            title='❌ خطأ',
            description=f'المargument المطلوب: `{error.param.name}`',
            color=0xe74c3c
        )
        await ctx.send(embed=embed)
    elif isinstance(error, commands.MissingPermissions):
        embed = discord.Embed(
            title='❌ خطأ',
            description='ليس لديك صلاحية لاستخدام هذا الأمر',
            color=0xe74c3c
        )
        await ctx.send(embed=embed)
    elif isinstance(error, commands.CommandOnCooldown):
        embed = discord.Embed(
            title='❌ خطأ',
            description=f'الأمر فيCooldown. حاول بعد {error.retry_after:.1f} ثانية',
            color=0xe74c3c
        )
        await ctx.send(embed=embed)
    else:
        print(f'Error: {error}')

@bot.command(name='ping')
async def ping(ctx):
    """Check bot latency"""
    embed = discord.Embed(
        title='🏓 Pong!',
        description=f'Latency: {round(bot.latency * 1000)}ms',
        color=0x2ecc71
    )
    await ctx.send(embed=embed)

@bot.command(name='reload')
@commands.has_permissions(administrator=True)
async def reload(ctx):
    """Reload all cogs"""
    try:
        for cog in INITIAL_COGS:
            await bot.reload_extension(cog)
        embed = discord.Embed(
            title='✅ Success',
            description='Reloaded all cogs successfully',
            color=0x2ecc71
        )
        await ctx.send(embed=embed)
    except Exception as e:
        embed = discord.Embed(
            title='❌ Error',
            description=f'Error reloading cogs: {str(e)}',
            color=0xe74c3c
        )
        await ctx.send(embed=embed)

@bot.command(name='help', aliases=['مساعدة', 'اوامر'])
async def help_command(ctx, category=None):
    """عرض جميع الأوامر"""
    
    # Ignore bot's own messages
    if ctx.author.bot:
        return
    
    if category == 'admin' or category == 'ادارة':
        embed = discord.Embed(title='🛡️ أوامر الإدارة', color=0xe74c3c)
        embed.add_field(name='📦 المنتجات', value=(
            '`!add-product` - إضافة منتج\n'
            '`!edit-product <رقم>` - تعديل منتج\n'
            '`!delete-product <رقم>` - حذف منتج\n'
            '`!view-product <رقم>` - عرض منتج'
        ), inline=False)
        embed.add_field(name='📋 الطلبات', value=(
            '`!orders` - جميع الطلبات\n'
            '`!confirm <رقم>` - تأكيد الدفع\n'
            '`!deliver <رقم>` - تأكيد التسليم\n'
            '`!cancel <رقم>` - إلغاء طلب'
        ), inline=False)
        embed.add_field(name='📊 المالية', value=(
            '`!finance` - التقرير المالي\n'
            '`!daily-report` - تقرير يومي\n'
            '`!stats` - إحصائيات\n'
            '`!top-buyers` - أفضل المشترين\n'
            '`!top-products` - أفضل المنتجات'
        ), inline=False)
    
    elif category == 'ticket' or category == 'تكت':
        embed = discord.Embed(title='🎫 أوامر التكتات', color=0x1abc9c)
        embed.add_field(name='📋 الأوامر', value=(
            '`!ticket-panel` - إرسال زر فتح التكتات\n'
            '`!tickets` - جميع التكتات\n'
            '`!ticket <رقم>` - تفاصيل تكت\n'
            '`!close [رقم]` - إغلاق تكت\n'
            '`!add <عضو>` - إضافة شخص\n'
            '`!remove <عضو>` - حذف شخص\n'
            '`!rename <اسم>` - إعادة تسمية'
        ), inline=False)
        embed.add_field(name='🔘 الأزرار داخل التكت', value=(
            '`📦 المنتجات` - عرض المنتجات\n'
            '`✅ استلام` - استلام التكت (إدارة)\n'
            '`🔒 إغلاق` - إغلاق التكت (إدارة)'
        ), inline=False)
    
    elif category == 'shop' or category == 'متجر':
        embed = discord.Embed(title='🛒 أوامر المتجر', color=0x9b59b6)
        embed.add_field(name='📋 الأوامر', value=(
            '`!shop` - عرض جميع المنتجات\n'
            '`!shop <تصنيف>` - فلتر بالتصنيف\n'
            '`!buy <رقم>` - شراء منتج\n'
            '`!order <رقم>` - تفاصيل طلب\n'
            '`!myorders` - طلباتي\n'
            '`!profile` - ملفي الشخصي\n'
            '`!leaderboard` - لوحة المتصدرين'
        ), inline=False)
    
    elif category == 'setup' or category == 'إعدادات':
        embed = discord.Embed(title='⚙️ أوامر الإعدادات', color=0x3498db)
        embed.add_field(name='📋 الأوامر', value=(
            '`!setup` - فتح لوحة الإعدادات\n'
            '`!settings` - عرض الإعدادات\n'
            '`!set <مفتاح> <قيمة>` - تعيين إعداد'
        ), inline=False)
    
    else:
        embed = discord.Embed(
            title='📖 جميع الأوامر',
            description=f'استخدم `{PREFIX}help <قسم>` للتفاصيل',
            color=0x3498db
        )
        embed.add_field(
            name='🛒 المتجر',
            value=f'`{PREFIX}help shop`',
            inline=True
        )
        embed.add_field(
            name='🛡️ الإدارة',
            value=f'`{PREFIX}help admin`',
            inline=True
        )
        embed.add_field(
            name='🎫 التكتات',
            value=f'`{PREFIX}help ticket`',
            inline=True
        )
        embed.add_field(
            name='⚙️ الإعدادات',
            value=f'`{PREFIX}help setup`',
            inline=True
        )
        embed.add_field(
            name='📋 أوامر سريعة',
            value=(
                f'`{PREFIX}shop` - المتجر\n'
                f'`{PREFIX}buy <رقم>` - شراء\n'
                f'`{PREFIX}profile` - ملفي\n'
                f'`{PREFIX}myorders` - طلباتي'
            ),
            inline=False
        )
        embed.set_footer(text=f'البريفكس: {PREFIX}')
    
    await ctx.send(embed=embed)

async def main():
    # Connect to database
    await db.connect()
    print('Database connected')
    
    # Load cogs
    async with bot:
        for cog in INITIAL_COGS:
            await bot.load_extension(cog)
            print(f'Loaded {cog}')
        
        # Start bot
        await bot.start(DISCORD_TOKEN)

if __name__ == '__main__':
    asyncio.run(main())
