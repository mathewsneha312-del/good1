"""
Extended crime system commands for Discord bot
"""

import discord
from discord import app_commands
from discord.ext import commands
import random
from datetime import datetime, timedelta
from config import COLORS, CURRENCY_NAME
from utils.economy import get_user_data, update_user_data

class CrimeExtendedCog(commands.Cog):
    """Extended crime system with court, wanted list, blackmarket, and safebet"""

    def __init__(self, bot):
        self.bot = bot
        self.wanted_list = {}  # Track wanted users
        self.safe_users = {}   # Track users with safebet protection

    @app_commands.command(name="appeal", description="Appeal to escape jail early")
    async def appeal_slash(self, interaction: discord.Interaction):
        """Try to escape jail early via appeal (slash command)"""
        user_id = interaction.user.id

        if not self.is_jailed(user_id):
            embed = discord.Embed(
                title="❌ Not in Jail",
                description="You are not in jail!",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        await interaction.response.defer(thinking=True)

        # 30% chance to escape jail
        if random.random() < 0.3:
            self.remove_from_jail(user_id)

            embed = discord.Embed(
                title="⚖️ Appeal Success!",
                description="The judge was merciful and released you early!",
                color=COLORS["success"]
            )
        else:
            embed = discord.Embed(
                title="⚖️ Appeal Failed",
                description="The judge denied your appeal. Stay in jail!",
                color=COLORS["error"]
            )

        await interaction.followup.send(embed=embed)

    @app_commands.command(name="wantedlist", description="Check the wanted list")
    async def wantedlist(self, interaction: discord.Interaction):
        """Check the wanted list"""
        await interaction.response.defer()

        if not self.wanted_list:
            embed = discord.Embed(
                title="🕵️ Wanted List",
                description="No one is currently wanted!",
                color=COLORS["info"]
            )
            await interaction.followup.send(embed=embed)
            return

        embed = discord.Embed(
            title="🕵️ Most Wanted",
            description="Current wanted criminals:",
            color=COLORS["error"]
        )

        for user_id, bounty in sorted(self.wanted_list.items(), key=lambda x: x[1], reverse=True)[:10]:
            try:
                user = self.bot.get_user(int(user_id)) or await self.bot.fetch_user(int(user_id))
                username = user.display_name if hasattr(user, 'display_name') else user.name
            except Exception:
                username = f"User {user_id}"

            embed.add_field(
                name=f"🎯 {username}",
                value=f"Bounty: {bounty:,} {CURRENCY_NAME}",
                inline=True
            )

        await interaction.followup.send(embed=embed)

    @app_commands.command(name="blackmarket", description="Access illegal items market")
    async def blackmarket(self, interaction: discord.Interaction):
        """Access illegal items market"""
        user_data = get_user_data(interaction.user.id)

        # Check if user has committed enough crimes
        crimes_committed = user_data.get("stats", {}).get("crimes_committed", 0)
        if crimes_committed < 5:
            embed = discord.Embed(
                title="🕴️ Access Denied",
                description=f"You need to commit at least 5 crimes to access the black market!\nCrimes committed: {crimes_committed}/5",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        await interaction.response.defer()

        # Black market items with higher prices and special effects
        black_market_items = {
            "Lockpicks": {"price": 2000, "description": "Increase crime success rate by 10%"},
            "Fake ID": {"price": 5000, "description": "Reduce jail time by 50%"},
            "Hacking Device": {"price": 10000, "description": "Allows digital heists"},
            "Getaway Car": {"price": 25000, "description": "Escape from failed crimes 25% of the time"},
            "Bribe Money": {"price": 15000, "description": "Pay off law enforcement"},
            "Insider Info": {"price": 8000, "description": "Know which heists will succeed"}
        }

        embed = discord.Embed(
            title="🕴️ Black Market",
            description="*Whispers* What are you looking for?",
            color=COLORS["purple"]
        )

        for item, info in black_market_items.items():
            embed.add_field(
                name=f"💀 {item}",
                value=f"Price: {info['price']:,} {CURRENCY_NAME}\n{info['description']}",
                inline=False
            )

        embed.set_footer(text="Use '/buy <item>' to purchase (if implemented)")
        await interaction.followup.send(embed=embed)

   
    @commands.command(name="appeal", description="Appeal to escape jail early via prefix command")
    async def appeal_prefix(self, ctx):
        """Try to escape jail early via appeal (prefix command)"""
        user_id = ctx.author.id

        if not self.is_jailed(user_id):
            embed = discord.Embed(
                title="❌ Not in Jail",
                description="You are not in jail!",
                color=COLORS["error"]
            )
            await ctx.send(embed=embed)
            return

        # 30% chance to escape jail
        if random.random() < 0.3:
            self.remove_from_jail(user_id)
            embed = discord.Embed(
                title="⚖️ Appeal Success!",
                description="The judge was merciful and released you early!",
                color=COLORS["success"]
            )
        else:
            embed = discord.Embed(
                title="⚖️ Appeal Failed",
                description="The judge denied your appeal. Stay in jail!",
                color=COLORS["error"]
            )

        await ctx.send(embed=embed)

async def setup(bot):
    """Load the CrimeExtended cog"""
    await bot.add_cog(CrimeExtendedCog(bot))