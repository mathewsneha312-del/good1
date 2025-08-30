"""
Permission utilities for Discord bot
"""

import discord
from discord.ext import commands
from functools import wraps
from config import ADMIN_ROLE_ID, BOT_OWNER_ID, COLORS

def is_admin():
    """Check if user has admin permissions (for prefix commands)"""
    async def predicate(ctx):
        if ctx.author.id == BOT_OWNER_ID:
            return True

        if hasattr(ctx.author, 'roles'):
            admin_role = discord.utils.get(ctx.author.roles, id=ADMIN_ROLE_ID)
            if admin_role:
                return True

        return ctx.author.guild_permissions.administrator

    return commands.check(predicate)

def is_admin_or_owner():
    """Check if user is admin or bot owner (for both context and interaction)"""
    async def predicate(ctx):
        # Handle both Context and Interaction objects
        if hasattr(ctx, 'author'):
            user = ctx.author
            guild = ctx.guild
        elif hasattr(ctx, 'user'):
            user = ctx.user
            guild = ctx.guild
        else:
            return False

        if user.id == BOT_OWNER_ID:
            return True

        if hasattr(user, 'roles') and guild:
            admin_role = discord.utils.get(user.roles, id=ADMIN_ROLE_ID)
            if admin_role:
                return True

        return user.guild_permissions.administrator if guild else False

    return commands.check(predicate)

def require_admin_role(func):
    """Decorator for slash commands requiring admin role"""
    @wraps(func)
    async def wrapper(self, interaction: discord.Interaction, *args, **kwargs):
        # Check if user is bot owner
        if interaction.user.id == BOT_OWNER_ID:
            return await func(self, interaction, *args, **kwargs)

        # Check if user has admin role
        if hasattr(interaction.user, 'roles'):
            admin_role = discord.utils.get(interaction.user.roles, id=ADMIN_ROLE_ID)
            if admin_role:
                return await func(self, interaction, *args, **kwargs)

        # Check if user has administrator permission
        if interaction.user.guild_permissions.administrator:
            return await func(self, interaction, *args, **kwargs)

        # User doesn't have permission
        embed = discord.Embed(
            title="❌ Permission Denied",
            description="You need administrator permissions to use this command.",
            color=COLORS["error"]
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)
        return None

    return wrapper

def has_permissions(**perms):
    """Decorator for slash commands requiring specific permissions"""
    def decorator(func):
        @wraps(func)
        async def wrapper(self, interaction: discord.Interaction, *args, **kwargs):
            # Check if user is bot owner
            if interaction.user.id == BOT_OWNER_ID:
                return await func(self, interaction, *args, **kwargs)

            # Check permissions
            user_perms = interaction.user.guild_permissions
            missing_perms = []

            for perm, required in perms.items():
                if required and not getattr(user_perms, perm, False):
                    missing_perms.append(perm)

            if missing_perms:
                pretty_missing = ", ".join(missing_perms).replace("_", " ").title()
                embed = discord.Embed(
                    title="❌ Permission Denied",
                    description=f"You are missing the following permission(s): **{pretty_missing}**",
                    color=COLORS["error"]
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return None

            return await func(self, interaction, *args, **kwargs)
        return wrapper
    return decorator

def require_permissions(*perms):
    """Decorator for commands requiring specific permissions (alternative)"""
    def decorator(func):
        @wraps(func)
        async def wrapper(self, interaction: discord.Interaction, *args, **kwargs):
            # Check if user is bot owner
            if interaction.user.id == BOT_OWNER_ID:
                return await func(self, interaction, *args, **kwargs)

            # Check permissions
            user_perms = interaction.user.guild_permissions
            missing_perms = []

            for perm in perms:
                if not getattr(user_perms, perm, False):
                    missing_perms.append(perm)

            if missing_perms:
                pretty_missing = ", ".join(missing_perms).replace("_", " ").title()
                embed = discord.Embed(
                    title="❌ Permission Denied",
                    description=f"You are missing the following permission(s): **{pretty_missing}**",
                    color=COLORS["error"]
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return None

            return await func(self, interaction, *args, **kwargs)
        return wrapper
    return decorator

async def check_permissions(interaction: discord.Interaction, *perms) -> bool:
    """Check if user has specific permissions"""
    if interaction.user.id == BOT_OWNER_ID:
        return True

    user_perms = interaction.user.guild_permissions
    return all(getattr(user_perms, perm, False) for perm in perms)

async def has_admin_role(member: discord.Member) -> bool:
    """Check if member has admin role"""
    if member.id == BOT_OWNER_ID:
        return True

    if hasattr(member, 'roles'):
        admin_role = discord.utils.get(member.roles, id=ADMIN_ROLE_ID)
        if admin_role:
            return True

    return member.guild_permissions.administrator

async def has_permissions_member(member: discord.Member, *perms) -> bool:
    """Check if member has specific permissions"""
    if member.id == BOT_OWNER_ID:
        return True

    user_perms = member.guild_permissions
    return all(getattr(user_perms, perm, False) for perm in perms)

def is_bot_higher_role(bot_member: discord.Member, target: discord.Member) -> bool:
    """Check if bot's highest role is higher than target's highest role"""
    if not bot_member.top_role or not target.top_role:
        return False
    return bot_member.top_role > target.top_role

def is_user_higher_role(user: discord.Member, target: discord.Member) -> bool:
    """Check if user's highest role is higher than target's highest role"""
    if user.id == target.guild.owner_id:
        return True
    if not user.top_role or not target.top_role:
        return False
    return user.top_role > target.top_role