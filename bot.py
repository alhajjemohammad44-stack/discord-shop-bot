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
async def on_command_error(ctx, error):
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
