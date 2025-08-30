"""
Admin economy commands cog for Discord moderation bot
These commands are hidden from help and only accessible to admins
"""

import discord
from discord import app_commands
from discord.ext import commands
from config import COLORS, CURRENCY_NAME, ADMIN_ROLE_ID
from utils.economy import get_user_data, update_user_data, load_economy_data, save_economy_data
from utils.permissions import require_admin_role

class AdminEconomyCog(commands.Cog):
    """Hidden admin economy commands"""

    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="adminpay", description="[ADMIN] Give money to a user")
    @app_commands.describe(user="User to give money to", amount=f"Amount of {CURRENCY_NAME} to give")
    @require_admin_role
    async def admin_pay(self, interaction: discord.Interaction, user: discord.Member, amount: int):
        """Give money to a user (admin only)"""
        if amount <= 0:
            embed = discord.Embed(
                title="❌ Invalid Amount",
                description="Amount must be greater than 0!",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        user_data = get_user_data(user.id)
        user_data["wallet"] += amount
        update_user_data(user.id, user_data)

        embed = discord.Embed(
            title="💰 Admin Payment",
            description=f"Successfully gave {amount:,} {CURRENCY_NAME} to {user.mention}!",
            color=COLORS["success"]
        )
        embed.add_field(name=f"{user.display_name}'s New Balance", value=f"{user_data['wallet']:,} {CURRENCY_NAME}", inline=True)
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="admintake", description="[ADMIN] Take money from a user")
    @app_commands.describe(user="User to take money from", amount=f"Amount of {CURRENCY_NAME} to take")
    @require_admin_role
    async def admin_take(self, interaction: discord.Interaction, user: discord.Member, amount: int):
        """Take money from a user (admin only)"""
        if amount <= 0:
            embed = discord.Embed(
                title="❌ Invalid Amount",
                description="Amount must be greater than 0!",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        user_data = get_user_data(user.id)

        # Take from wallet first, then bank
        wallet_taken = min(amount, user_data["wallet"])
        remaining_to_take = amount - wallet_taken
        bank_taken = min(remaining_to_take, user_data["bank"])
        total_taken = wallet_taken + bank_taken

        user_data["wallet"] -= wallet_taken
        user_data["bank"] -= bank_taken
        update_user_data(user.id, user_data)

        embed = discord.Embed(
            title="💸 Admin Deduction",
            description=f"Successfully took {total_taken:,} {CURRENCY_NAME} from {user.mention}!",
            color=COLORS["warning"]
        )

        if total_taken < amount:
            embed.add_field(
                name="⚠️ Note",
                value=f"User only had {total_taken:,} {CURRENCY_NAME} total. Could not take full amount.",
                inline=False
            )

        embed.add_field(name="💰 Wallet", value=f"{user_data['wallet']:,} {CURRENCY_NAME}", inline=True)
        embed.add_field(name="🏦 Bank", value=f"{user_data['bank']:,} {CURRENCY_NAME}", inline=True)
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="adminreset", description="[ADMIN] Reset a user's economy data")
    @app_commands.describe(user="User to reset")
    @require_admin_role
    async def admin_reset(self, interaction: discord.Interaction, user: discord.Member):
        """Reset a user's economy data (admin only)"""
        # Reset user data
        fresh_data = {
            "wallet": 0,
            "bank": 0,
            "loan": 0,
            "inventory": {},
            "last_daily": None,
            "last_work": None,
            "last_beg": None,
            "last_loan": None
        }

        update_user_data(user.id, fresh_data)

        embed = discord.Embed(
            title="🔄 Economy Reset",
            description=f"Successfully reset all economy data for {user.mention}!",
            color=COLORS["info"]
        )
        embed.add_field(
            name="Reset Data",
            value="• Wallet: 0\n• Bank: 0\n• Loans: Cleared\n• Inventory: Cleared\n• Cooldowns: Reset",
            inline=False
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="adminstats", description="[ADMIN] View economy statistics")
    @require_admin_role
    async def admin_stats(self, interaction: discord.Interaction):
        """View economy statistics (admin only)"""
        data = load_economy_data()

        if not data:
            embed = discord.Embed(
                title="📊 Economy Statistics",
                description="No economy data found!",
                color=COLORS["info"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        total_users = len(data)
        total_wallet_money = sum(user_data.get("wallet", 0) for user_data in data.values())
        total_bank_money = sum(user_data.get("bank", 0) for user_data in data.values())
        total_loans = sum(user_data.get("loan", 0) for user_data in data.values())
        total_money = total_wallet_money + total_bank_money

        # Count users with loans
        users_with_loans = sum(1 for user_data in data.values() if user_data.get("loan", 0) > 0)

        embed = discord.Embed(
            title="📊 Economy Statistics",
            description="Current economy system statistics",
            color=COLORS["purple"]
        )

        embed.add_field(name="👥 Total Users", value=f"{total_users:,}", inline=True)
        embed.add_field(name="💰 Total Wallet Money", value=f"{total_wallet_money:,} {CURRENCY_NAME}", inline=True)
        embed.add_field(name="🏦 Total Bank Money", value=f"{total_bank_money:,} {CURRENCY_NAME}", inline=True)
        embed.add_field(name="💎 Total Money in System", value=f"{total_money:,} {CURRENCY_NAME}", inline=True)
        embed.add_field(name="💸 Total Outstanding Loans", value=f"{total_loans:,} {CURRENCY_NAME}", inline=True)
        embed.add_field(name="📈 Users with Loans", value=f"{users_with_loans:,}", inline=True)

        await interaction.response.send_message(embed=embed, ephemeral=True)

# Traditional Commands with ! prefix (Hidden admin commands)
    @commands.command(name="adminpay", hidden=True)
    @commands.has_permissions(administrator=True)
    async def admin_pay_traditional(self, ctx, user: discord.Member, amount: int):
        """Give money to a user (admin only)"""
        if amount <= 0:
            embed = discord.Embed(
                title="❌ Invalid Amount",
                description="Amount must be greater than 0!",
                color=COLORS["error"]
            )
            await ctx.send(embed=embed)
            return

        user_data = get_user_data(user.id)
        user_data["wallet"] += amount
        update_user_data(user.id, user_data)

        embed = discord.Embed(
            title="💰 Admin Payment",
            description=f"Successfully gave {amount:,} {CURRENCY_NAME} to {user.mention}!",
            color=COLORS["success"]
        )
        embed.add_field(name=f"{user.display_name}'s New Balance", value=f"{user_data['wallet']:,} {CURRENCY_NAME}", inline=True)
        await ctx.send(embed=embed)

    @commands.command(name="admintake", hidden=True)
    @commands.has_permissions(administrator=True)
    async def admin_take_traditional(self, ctx, user: discord.Member, amount: int):
        """Take money from a user (admin only)"""
        if amount <= 0:
            embed = discord.Embed(
                title="❌ Invalid Amount",
                description="Amount must be greater than 0!",
                color=COLORS["error"]
            )
            await ctx.send(embed=embed)
            return

        user_data = get_user_data(user.id)

        # Take from wallet first, then bank
        wallet_taken = min(amount, user_data["wallet"])
        remaining_to_take = amount - wallet_taken
        bank_taken = min(remaining_to_take, user_data["bank"])
        total_taken = wallet_taken + bank_taken

        user_data["wallet"] -= wallet_taken
        user_data["bank"] -= bank_taken
        update_user_data(user.id, user_data)

        embed = discord.Embed(
            title="💸 Admin Deduction",
            description=f"Successfully took {total_taken:,} {CURRENCY_NAME} from {user.mention}!",
            color=COLORS["warning"]
        )

        if total_taken < amount:
            embed.add_field(
                name="⚠️ Note",
                value=f"User only had {total_taken:,} {CURRENCY_NAME} total. Could not take full amount.",
                inline=False
            )

        embed.add_field(name="💰 Wallet", value=f"{user_data['wallet']:,} {CURRENCY_NAME}", inline=True)
        embed.add_field(name="🏦 Bank", value=f"{user_data['bank']:,} {CURRENCY_NAME}", inline=True)
        await ctx.send(embed=embed)

    @commands.command(name="adminreset", hidden=True)
    @commands.has_permissions(administrator=True)
    async def admin_reset_traditional(self, ctx, user: discord.Member):
        """Reset a user's economy data (admin only)"""
        # Reset user data
        fresh_data = {
            "wallet": 0,
            "bank": 0,
            "loan": 0,
            "inventory": {},
            "last_daily": None,
            "last_work": None,
            "last_beg": None,
            "last_loan": None
        }

        update_user_data(user.id, fresh_data)

        embed = discord.Embed(
            title="🔄 Economy Reset",
            description=f"Successfully reset all economy data for {user.mention}!",
            color=COLORS["info"]
        )
        embed.add_field(
            name="Reset Data",
            value="• Wallet: 0\n• Bank: 0\n• Loans: Cleared\n• Inventory: Cleared\n• Cooldowns: Reset",
            inline=False
        )
        await ctx.send(embed=embed)

    @commands.command(name="adminstats", hidden=True)
    @commands.has_permissions(administrator=True)
    async def admin_stats_traditional(self, ctx):
        """View economy statistics (admin only)"""
        data = load_economy_data()

        if not data:
            embed = discord.Embed(
                title="📊 Economy Statistics",
                description="No economy data found!",
                color=COLORS["info"]
            )
            await ctx.send(embed=embed)
            return

        total_users = len(data)
        total_wallet_money = sum(user_data.get("wallet", 0) for user_data in data.values())
        total_bank_money = sum(user_data.get("bank", 0) for user_data in data.values())
        total_loans = sum(user_data.get("loan", 0) for user_data in data.values())
        total_money = total_wallet_money + total_bank_money

        # Count users with loans
        users_with_loans = sum(1 for user_data in data.values() if user_data.get("loan", 0) > 0)

        embed = discord.Embed(
            title="📊 Economy Statistics",
            description="Current economy system statistics",
            color=COLORS["purple"]
        )

        embed.add_field(name="👥 Total Users", value=f"{total_users:,}", inline=True)
        embed.add_field(name="💰 Total Wallet Money", value=f"{total_wallet_money:,} {CURRENCY_NAME}", inline=True)
        embed.add_field(name="🏦 Total Bank Money", value=f"{total_bank_money:,} {CURRENCY_NAME}", inline=True)
        embed.add_field(name="💎 Total Money in System", value=f"{total_money:,} {CURRENCY_NAME}", inline=True)
        embed.add_field(name="💸 Total Outstanding Loans", value=f"{total_loans:,} {CURRENCY_NAME}", inline=True)
        embed.add_field(name="📈 Users with Loans", value=f"{users_with_loans:,}", inline=True)

        await ctx.send(embed=embed)

async def setup(bot):
    """Load the Admin Economy cog"""
    await bot.add_cog(AdminEconomyCog(bot))