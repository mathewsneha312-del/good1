"""
Debt system cog for Discord moderation bot
"""

import discord
from discord import app_commands
from discord.ext import commands
from datetime import datetime, timedelta
import random  # Import random for bankruptcy

from config import COLORS, CURRENCY_NAME
from utils.economy import (
    get_user_data, update_user_data, get_leaderboard,
    get_debt_level, process_debt, load_economy_data # Added load_economy_data here
)

class DebtSystemCog(commands.Cog):
    """Debt management system"""

    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="debt", description="Check your current debt status")
    async def debt_status(self, interaction: discord.Interaction):
        """Check debt status"""
        user_data = get_user_data(interaction.user.id)
        user_data = process_debt(user_data)  # Update debt with interest

        debt = user_data.get("debt", 0)
        debt_level = get_debt_level(debt)

        if debt <= 0:
            embed = discord.Embed(
                title="✅ Debt Free!",
                description="You have no outstanding debt!",
                color=COLORS["success"]
            )
        else:
            embed = discord.Embed(
                title="💳 Debt Status",
                description=f"Your current debt: {debt:,} {CURRENCY_NAME}",
                color=COLORS["error"] if debt_level in ["high", "critical"] else COLORS["warning"]
            )

            # Debt level effects
            level_effects = {
                "low": "• Minor effects on some commands",
                "medium": "• Reduced earnings from work and crimes\n• Some commands may be restricted",
                "high": "• Cannot purchase items\n• Severely reduced earnings\n• Limited access to gambling",
                "critical": "• Most commands blocked\n• Massive interest accumulation\n• Risk of account seizure"
            }

            embed.add_field(
                name=f"📊 Debt Level: {debt_level.title()}",
                value=level_effects.get(debt_level, "Unknown effects"),
                inline=False
            )

            # Interest info
            interest_rate = user_data.get("debt_interest_rate", 0.05)
            embed.add_field(
                name="📈 Daily Interest",
                value=f"{interest_rate * 100}% per day",
                inline=True
            )

            overdue_days = user_data.get("overdue_days", 0)
            if overdue_days > 0:
                embed.add_field(
                    name="⏰ Overdue Days",
                    value=f"{overdue_days} days",
                    inline=True
                )

        update_user_data(interaction.user.id, user_data)
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="debtpay", description="Repay your debt")
    @app_commands.describe(amount="Amount to repay (use 'all' for full amount)")
    async def debt_repay(self, interaction: discord.Interaction, amount: str):
        """Repay debt"""
        user_data = get_user_data(interaction.user.id)
        debt = user_data.get("debt", 0)

        if debt <= 0:
            embed = discord.Embed(
                title="✅ No Debt",
                description="You don't have any debt to repay!",
                color=COLORS["success"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        # Handle "all" keyword
        if amount.lower() == "all":
            amount_val = min(user_data.get("wallet", 0), debt)
        else:
            try:
                amount_val = int(amount)
            except ValueError:
                embed = discord.Embed(
                    title="❌ Invalid Amount",
                    description="Please enter a valid number or 'all'!",
                    color=COLORS["error"]
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return

        if amount_val <= 0:
            embed = discord.Embed(
                title="❌ Invalid Amount",
                description="Repayment amount must be greater than 0!",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        if user_data.get("wallet", 0) < amount_val:
            embed = discord.Embed(
                title="❌ Insufficient Funds",
                description=f"You only have {user_data.get('wallet', 0):,} {CURRENCY_NAME}!",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        # Don't allow overpayment
        repay_amount = min(amount_val, debt)

        # Process repayment
        user_data["wallet"] = user_data.get("wallet", 0) - repay_amount
        user_data["debt"] = debt - repay_amount

        # Reset overdue days if debt is paid off
        if user_data["debt"] <= 0:
            user_data["overdue_days"] = 0
            user_data["debt_level"] = "none"

        update_user_data(interaction.user.id, user_data)

        if user_data["debt"] <= 0:
            embed = discord.Embed(
                title="🎉 Debt Fully Repaid!",
                description=f"You successfully repaid {repay_amount:,} {CURRENCY_NAME}!\nYou are now debt-free!",
                color=COLORS["success"]
            )
        else:
            embed = discord.Embed(
                title="💰 Debt Payment",
                description=f"You repaid {repay_amount:,} {CURRENCY_NAME}!",
                color=COLORS["info"]
            )
            embed.add_field(
                name="💳 Remaining Debt",
                value=f"{user_data['debt']:,} {CURRENCY_NAME}",
                inline=True
            )

        embed.add_field(
            name="💰 New Wallet Balance",
            value=f"{user_data['wallet']:,} {CURRENCY_NAME}",
            inline=True
        )

        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="bankruptcy", description="Declare bankruptcy (debt over 5,000)")
    async def bankruptcy(self, interaction: discord.Interaction):
        """Declare bankruptcy"""
        user_data = get_user_data(interaction.user.id)
        debt = user_data.get("debt", 0)

        if debt < 5000:
            embed = discord.Embed(
                title="❌ Bankruptcy Unavailable",
                description=f"You can only declare bankruptcy with debt over 5,000 {CURRENCY_NAME}!\nCurrent debt: {debt:,} {CURRENCY_NAME}",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        # Check if already declared bankruptcy recently
        last_bankruptcy = user_data.get("last_bankruptcy")
        if last_bankruptcy:
            try:
                last_date = datetime.fromisoformat(last_bankruptcy)
                if (datetime.now() - last_date).days < 30:
                    days_left = 30 - (datetime.now() - last_date).days
                    embed = discord.Embed(
                        title="❌ Bankruptcy Cooldown",
                        description=f"You can only declare bankruptcy once every 30 days!\nDays remaining: {days_left}",
                        color=COLORS["warning"]
                    )
                    await interaction.response.send_message(embed=embed, ephemeral=True)
                    return
            except (ValueError, TypeError):
                pass

        # Bankruptcy consequences
        total_money = user_data.get("wallet", 0) + user_data.get("bank", 0)

        # Clear all money and debt, but keep some items
        user_data["wallet"] = 0
        user_data["bank"] = 0
        user_data["debt"] = 0
        user_data["overdue_days"] = 0
        user_data["debt_level"] = "none"
        user_data["last_bankruptcy"] = datetime.now().isoformat()

        # Lose some inventory items
        inventory = user_data.get("inventory", {})
        items_lost = []
        for item, quantity in list(inventory.items()):
            if random.random() < 0.5:  # 50% chance to lose each item type
                lost_amount = max(1, quantity // 2)  # Lose half
                inventory[item] = max(0, quantity - lost_amount)
                if inventory[item] == 0:
                    del inventory[item]
                items_lost.append(f"{lost_amount}x {item}")

        user_data["inventory"] = inventory
        update_user_data(interaction.user.id, user_data)

        embed = discord.Embed(
            title="⚖️ Bankruptcy Declared",
            description="Your bankruptcy has been processed!",
            color=COLORS["warning"]
        )

        embed.add_field(
            name="💰 Money Lost",
            value=f"{total_money:,} {CURRENCY_NAME}",
            inline=True
        )

        embed.add_field(
            name="💳 Debt Cleared",
            value=f"{debt:,} {CURRENCY_NAME}",
            inline=True
        )

        if items_lost:
            embed.add_field(
                name="📦 Items Lost",
                value="\n".join(items_lost[:5]) + ("..." if len(items_lost) > 5 else ""),
                inline=False
            )

        embed.add_field(
            name="🔄 Fresh Start",
            value="You can now rebuild your financial life!",
            inline=False
        )

        embed.set_footer(text="You cannot declare bankruptcy again for 30 days")
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="debtors", description="View server debt leaderboard")
    async def debtors(self, interaction: discord.Interaction):
        """View debt leaderboard"""
        await interaction.response.defer()

        # from utils.economy import load_economy_data # Moved import to the top
        data = load_economy_data()

        debt_list = []
        for user_id, user_data in data.items():
            debt = user_data.get("debt", 0)
            if debt > 0:
                debt_list.append((int(user_id), debt))

        debt_list.sort(key=lambda x: x[1], reverse=True)
        debt_list = debt_list[:10]  # Top 10

        if not debt_list:
            embed = discord.Embed(
                title="📊 Debt Leaderboard",
                description="No one has any debt! Everyone is financially responsible! 🎉",
                color=COLORS["success"]
            )
            await interaction.followup.send(embed=embed)
            return

        embed = discord.Embed(
            title="📊 Biggest Debtors",
            description="Users with the most debt:",
            color=COLORS["error"]
        )

        for i, (user_id, debt) in enumerate(debt_list):
            try:
                user = self.bot.get_user(user_id) or await self.bot.fetch_user(user_id)
                username = user.display_name if hasattr(user, 'display_name') else user.name
            except Exception:
                username = f"User {user_id}"

            position = f"{i+1}."
            embed.add_field(
                name=f"{position} {username}",
                value=f"💳 {debt:,} {CURRENCY_NAME}",
                inline=False
            )

        await interaction.followup.send(embed=embed)

async def setup(bot):
    """Load the DebtSystem cog"""
    await bot.add_cog(DebtSystemCog(bot))