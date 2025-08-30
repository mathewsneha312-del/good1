
"""
Advanced economy commands including debt system, gambling, and more
"""

import discord
from discord import app_commands
from discord.ext import commands
import random
from datetime import datetime
from config import COLORS, CURRENCY_NAME
from utils.economy import (
    get_user_data, update_user_data, can_afford, deduct_money
)

class AdvancedEconomyCog(commands.Cog):
    """Advanced economy features including debt system"""

    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="share", description=f"Share {CURRENCY_NAME} with another user")
    @app_commands.describe(user="User to share money with", amount=f"Amount of {CURRENCY_NAME} to share")
    async def share_money(self, interaction: discord.Interaction, user: discord.Member, amount: int):
        """Share money with another user"""
        if amount <= 0:
            embed = discord.Embed(
                title="❌ Invalid Amount",
                description="Amount must be greater than 0!",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        if user.id == interaction.user.id:
            embed = discord.Embed(
                title="❌ Invalid Target",
                description="You cannot share money with yourself!",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        sender_data = get_user_data(interaction.user.id)
        
        if not can_afford(sender_data, amount):
            embed = discord.Embed(
                title="❌ Insufficient Funds",
                description=f"You don't have enough {CURRENCY_NAME}!",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        # Deduct from sender
        deduct_money(sender_data, amount)
        update_user_data(interaction.user.id, sender_data)

        # Add to receiver
        receiver_data = get_user_data(user.id)
        receiver_data["wallet"] = receiver_data.get("wallet", 0) + amount
        update_user_data(user.id, receiver_data)

        embed = discord.Embed(
            title="💖 Money Shared",
            description=f"{interaction.user.mention} shared {amount:,} {CURRENCY_NAME} with {user.mention}!",
            color=COLORS["success"]
        )
        await interaction.response.send_message(embed=embed)



    @commands.command(name="share")
    async def share_traditional(self, ctx, user: discord.Member, amount: int):
        """Share money (traditional command)"""
        if amount <= 0:
            await ctx.send("❌ Amount must be greater than 0!")
            return

        if user.id == ctx.author.id:
            await ctx.send("❌ You cannot share money with yourself!")
            return

        sender_data = get_user_data(ctx.author.id)
        
        if not can_afford(sender_data, amount):
            await ctx.send(f"❌ You don't have enough {CURRENCY_NAME}!")
            return

        deduct_money(sender_data, amount)
        update_user_data(ctx.author.id, sender_data)

        receiver_data = get_user_data(user.id)
        receiver_data["wallet"] = receiver_data.get("wallet", 0) + amount
        update_user_data(user.id, receiver_data)

        await ctx.send(f"💖 {ctx.author.mention} shared {amount:,} {CURRENCY_NAME} with {user.mention}!")

async def setup(bot):
    """Load the AdvancedEconomy cog"""
    await bot.add_cog(AdvancedEconomyCog(bot))
