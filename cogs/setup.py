import discord
from discord.ext import commands
from database.db import db
from config import COLOR_INFO, COLOR_SUCCESS, COLOR_ERROR, COLOR_WARNING

class SetupView(discord.ui.View):
    """لوحة الإعدادات الرئيسية"""
    def __init__(self):
        super().__init__(timeout=300)

    @discord.ui.button(label='روم المتجر', style=discord.ButtonStyle.blurple, emoji='🛒', row=0)
    async def shop_channel(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not await self.check_owner(interaction):
            return
        options = [discord.SelectOption(label=c.name, value=str(c.id), description=f'ID: {c.id}')
                   for c in interaction.guild.text_channels[:25]]
        view = ChannelSelectView('shop_channel', 'روم المتجر', options)
        await interaction.response.send_message(view=view, ephemeral=True)

    @discord.ui.button(label='روم الطلبات', style=discord.ButtonStyle.blurple, emoji='📋', row=0)
    async def orders_channel(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not await self.check_owner(interaction):
            return
        options = [discord.SelectOption(label=c.name, value=str(c.id), description=f'ID: {c.id}')
                   for c in interaction.guild.text_channels[:25]]
        view = ChannelSelectView('orders_channel', 'روم الطلبات', options)
        await interaction.response.send_message(view=view, ephemeral=True)

    @discord.ui.button(label='روم اللوق', style=discord.ButtonStyle.blurple, emoji='📝', row=0)
    async def log_channel(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not await self.check_owner(interaction):
            return
        options = [discord.SelectOption(label=c.name, value=str(c.id), description=f'ID: {c.id}')
                   for c in interaction.guild.text_channels[:25]]
        view = ChannelSelectView('log_channel', 'روم اللوق', options)
        await interaction.response.send_message(view=view, ephemeral=True)

    @discord.ui.button(label='كاتغوري التكتات', style=discord.ButtonStyle.green, emoji='📂', row=1)
    async def ticket_category(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not await self.check_owner(interaction):
            return
        categories = [c for c in interaction.guild.channels if c.type == discord.ChannelType.category]
        options = [discord.SelectOption(label=c.name, value=str(c.id), description=f'ID: {c.id}')
                   for c in categories[:25]]
        view = ChannelSelectView('ticket_category', 'كاتغوري التكتات', options)
        await interaction.response.send_message(view=view, ephemeral=True)

    @discord.ui.button(label='روم الـ Panel', style=discord.ButtonStyle.green, emoji='📢', row=1)
    async def ticket_panel(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not await self.check_owner(interaction):
            return
        options = [discord.SelectOption(label=c.name, value=str(c.id), description=f'ID: {c.id}')
                   for c in interaction.guild.text_channels[:25]]
        view = ChannelSelectView('ticket_panel_channel', 'روم الـ Panel', options)
        await interaction.response.send_message(view=view, ephemeral=True)

    @discord.ui.button(label='روم لوق التكتات', style=discord.ButtonStyle.green, emoji='🎫', row=1)
    async def ticket_log(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not await self.check_owner(interaction):
            return
        options = [discord.SelectOption(label=c.name, value=str(c.id), description=f'ID: {c.id}')
                   for c in interaction.guild.text_channels[:25]]
        view = ChannelSelectView('ticket_log_channel', 'روم لوق التكتات', options)
        await interaction.response.send_message(view=view, ephemeral=True)

    @discord.ui.button(label='رتبة الدعم', style=discord.ButtonStyle.primary, emoji='👥', row=2)
    async def support_role(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not await self.check_owner(interaction):
            return
        options = [discord.SelectOption(label=r.name, value=str(r.id), description=f'ID: {r.id}')
                   for r in interaction.guild.roles if not r.is_default() and not r.managed][:25]
        view = RoleSelectView('ticket_support_role', 'رتبة الدعم', options)
        await interaction.response.send_message(view=view, ephemeral=True)

    @discord.ui.button(label='رتبة الإدارة', style=discord.ButtonStyle.primary, emoji='🛡️', row=2)
    async def admin_role(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not await self.check_owner(interaction):
            return
        options = [discord.SelectOption(label=r.name, value=str(r.id), description=f'ID: {r.id}')
                   for r in interaction.guild.roles if not r.is_default() and not r.managed][:25]
        view = RoleSelectView('admin_roles', 'رتبة الإدارة', options)
        await interaction.response.send_message(view=view, ephemeral=True)

    @discord.ui.button(label='إعادة تعيين', style=discord.ButtonStyle.red, emoji='🔄', row=2)
    async def reset_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not await self.check_owner(interaction):
            return
        confirm_view = ConfirmResetView()
        embed = discord.Embed(title='⚠️ تأكيد إعادة التعيين', description='هل أنت متأكد من حذف جميع الإعدادات؟', color=COLOR_WARNING)
        await interaction.response.send_message(embed=embed, view=confirm_view, ephemeral=True)

    async def check_owner(self, interaction):
        settings = await db.get_all_settings(interaction.guild_id)
        owner_id = settings.get('bot_owner')
        if owner_id and int(owner_id) == interaction.user.id:
            return True
        admin_roles = settings.get('admin_roles', '').split(',')
        admin_roles = [int(r.strip()) for r in admin_roles if r.strip()]
        if any(role.id in admin_roles for role in interaction.user.roles):
            return True
        if interaction.user.id == interaction.guild.owner_id:
            return True
        embed = discord.Embed(title='❌ غير مصرح', description='يجب أن تكون **مالك البوت** أو **مالك السيرفر** أو تمتلك **رتبة الإدارة**.', color=COLOR_ERROR)
        await interaction.response.send_message(embed=embed, ephemeral=True)
        return False


class ChannelSelectView(discord.ui.View):
    def __init__(self, key, name, options):
        super().__init__(timeout=60)
        self.key = key
        self.name = name
        select = discord.ui.Select(placeholder=f'اختر {name}...', options=options)
        select.callback = self.select_callback
        self.add_item(select)

    async def select_callback(self, interaction: discord.Interaction):
        value = self.children[0].values[0]
        await db.set_setting(interaction.guild_id, self.key, int(value))
        channel = interaction.guild.get_channel(int(value))
        embed = discord.Embed(title='✅ تم التعيين', description=f'**{self.name}**: {channel.mention if channel else value}', color=COLOR_SUCCESS)
        await interaction.response.edit_message(embed=embed, view=None)


class RoleSelectView(discord.ui.View):
    def __init__(self, key, name, options):
        super().__init__(timeout=60)
        self.key = key
        self.name = name
        select = discord.ui.Select(placeholder=f'اختر {name}...', options=options)
        select.callback = self.select_callback
        self.add_item(select)

    async def select_callback(self, interaction: discord.Interaction):
        value = self.children[0].values[0]
        role = interaction.guild.get_role(int(value))

        if self.key == 'admin_roles':
            current = await db.get_setting(interaction.guild_id, 'admin_roles', '')
            if current:
                role_ids = [r.strip() for r in current.split(',') if r.strip()]
                if str(value) in role_ids:
                    embed = discord.Embed(title='⚠️ تنبيه', description=f'الرتبة **{role.name}** مضافة بالفعل.', color=COLOR_WARNING)
                    await interaction.response.edit_message(embed=embed, view=None)
                    return
                role_ids.append(str(value))
                new_value = ','.join(role_ids)
            else:
                new_value = str(value)
            await db.set_setting(interaction.guild_id, 'admin_roles', new_value)
            embed = discord.Embed(title='✅ تم الإضافة', description=f'**{self.name}**: {role.mention}\n\nالأدوار الحالية: {", ".join([f"<@&{r.strip()}>" for r in new_value.split(",") if r.strip()])}', color=COLOR_SUCCESS)
        else:
            await db.set_setting(interaction.guild_id, self.key, int(value))
            embed = discord.Embed(title='✅ تم التعيين', description=f'**{self.name}**: {role.mention}', color=COLOR_SUCCESS)

        await interaction.response.edit_message(embed=embed, view=None)


class ConfirmResetView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=30)

    @discord.ui.button(label='نعم، إعادة تعيين', style=discord.ButtonStyle.danger, row=0)
    async def confirm(self, interaction: discord.Interaction, button: discord.ui.Button):
        settings = await db.get_all_settings(interaction.guild_id)
        for key in settings:
            await db.delete_setting(interaction.guild_id, key)
        embed = discord.Embed(title='✅ تم إعادة التعيين', description='تم حذف جميع الإعدادات بنجاح.', color=COLOR_SUCCESS)
        await interaction.response.edit_message(embed=embed, view=None)

    @discord.ui.button(label='إلغاء', style=discord.ButtonStyle.grey, row=0)
    async def cancel(self, interaction: discord.Interaction, button: discord.ui.Button):
        embed = discord.Embed(title='✅ تم الإلغاء', description='لم يتم حذف أي إعدادات.', color=COLOR_INFO)
        await interaction.response.edit_message(embed=embed, view=None)


class Setup(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.command(name='setup', aliases=['الإعدادات'])
    @commands.has_permissions(administrator=True)
    async def setup_command(self, ctx):
        embed = discord.Embed(title='⚙️ لوحة الإعدادات', description='اختر الإعداد الذي تريد تعديله:', color=COLOR_INFO)
        embed.add_field(name='🛒 رومات المتجر', value='`روم المتجر` `روم الطلبات` `روم اللوق`', inline=False)
        embed.add_field(name='🎫 إعدادات التكتات', value='`كاتغوري التكتات` `روم الـ Panel` `روم لوق التكتات`', inline=False)
        embed.add_field(name='🛡️ الرتب', value='`رتبة الدعم` `رتبة الإدارة`', inline=False)
        embed.set_footer(text='فقط مالك البوت أو مالك السيرفر يمكنه استخدام هذه الأداة')
        await ctx.send(embed=embed, view=SetupView())

    @commands.command(name='settings', aliases=['الإعدادات_الحالية'])
    @commands.has_permissions(administrator=True)
    async def view_settings(self, ctx):
        settings = await db.get_all_settings(ctx.guild.id)
        embed = discord.Embed(title='📋 الإعدادات الحالية', color=COLOR_INFO)
        if not settings:
            embed.description = 'لم يتم تعيين أي إعدادات بعد.\nاستخدم `!setup` للبدء.'
            await ctx.send(embed=embed)
            return
        channels_text = ''
        for key, name in [('shop_channel', '🛒 المتجر'), ('orders_channel', '📋 الطلبات'), ('log_channel', '📝 اللوق'), ('ticket_panel_channel', '📢 الـ Panel'), ('ticket_log_channel', '🎫 لوق التكتات')]:
            value = settings.get(key)
            if value:
                channels_text += f'{name}: <#{value}>\n'
        if channels_text:
            embed.add_field(name='📂 الرومات', value=channels_text, inline=False)
        category_id = settings.get('ticket_category')
        if category_id:
            embed.add_field(name='📁 الكاتغوري', value=f'الكاتغوري: <#{category_id}>', inline=False)
        roles_text = ''
        support_role = settings.get('ticket_support_role')
        if support_role:
            roles_text += f'👥 رتبة الدعم: <@&{support_role}>\n'
        admin_roles = settings.get('admin_roles')
        if admin_roles:
            roles = admin_roles.split(',')
            roles_text += f'🛡️ الأدوار: {", ".join([f"<@&{r.strip()}>" for r in roles if r.strip()])}\n'
        if roles_text:
            embed.add_field(name='🎭 الرتب', value=roles_text, inline=False)
        other_text = ''
        if settings.get('bot_owner'):
            other_text += f'👑 المالك: <@{settings["bot_owner"]}>\n'
        if settings.get('currency'):
            other_text += f'💰 العملة: {settings["currency"]}\n'
        if settings.get('payment_info'):
            other_text += f'💳 الدفع: {settings["payment_info"][:30]}...\n'
        if other_text:
            embed.add_field(name='⚙️ أخرى', value=other_text, inline=False)
        await ctx.send(embed=embed)

    @commands.command(name='set')
    @commands.has_permissions(administrator=True)
    async def quick_set(self, ctx, key: str, *, value: str):
        allowed_keys = ['bot_owner', 'currency', 'payment_info']
        if key not in allowed_keys:
            embed = discord.Embed(title='❌ خطأ', description=f'المفتاح غير صحيح.\nالمفاتيح المسموحة: {", ".join(allowed_keys)}\n\nللرومات والرتب استخدم `!setup`', color=COLOR_ERROR)
            await ctx.send(embed=embed)
            return
        if key == 'bot_owner':
            try:
                value = int(value)
            except ValueError:
                embed = discord.Embed(title='❌ خطأ', description='المعرف يجب أن يكون رقماً.', color=COLOR_ERROR)
                await ctx.send(embed=embed)
                return
        await db.set_setting(ctx.guild.id, key, value)
        embed = discord.Embed(title='✅ تم التعيين', description=f'**{key}**: {value}', color=COLOR_SUCCESS)
        await ctx.send(embed=embed)


async def setup(bot):
    await bot.add_cog(Setup(bot))
