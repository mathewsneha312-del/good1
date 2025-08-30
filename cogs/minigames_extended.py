"""
Extended minigames for Discord bot
"""

import discord
from discord import app_commands
from discord.ext import commands
import random
import asyncio
from datetime import datetime, timedelta

from config import COLORS, CURRENCY_NAME
from utils.economy import get_user_data, update_user_data, check_cooldown, get_cooldown_remaining

class MinigamesExtendedCog(commands.Cog):
    """Extended minigames including race, casino, and dungeons"""

    def __init__(self, bot):
        self.bot = bot
        self.active_races = {}

    @app_commands.command(name="carrace", description="Participate in racing events")
    @app_commands.describe(bet="Amount to bet on the race")
    async def race(self, interaction: discord.Interaction, bet: int = 100):
        """Participate in racing events"""
        user_data = get_user_data(interaction.user.id)

        if bet < 50:
            embed = discord.Embed(
                title="❌ Minimum Bet",
                description="Minimum bet is 50 Roux!",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        if bet > 5000:
            embed = discord.Embed(
                title="❌ Maximum Bet",
                description="Maximum bet is 5,000 Roux!",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        if user_data.get("wallet", 0) < bet:
            embed = discord.Embed(
                title="❌ Insufficient Funds",
                description=f"You need {bet:,} {CURRENCY_NAME} to participate!",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        await interaction.response.defer()

        # Racing simulation
        cars = ["🏎️ Speed Demon", "🚗 Lightning Bolt", "🏁 Road Runner", "🚙 Thunder Strike", "🏃 Your Car"]
        positions = random.sample(cars, len(cars))

        your_position = positions.index("🏃 Your Car") + 1

        embed = discord.Embed(
            title="🏁 Race Results",
            description="The race is finished!",
            color=COLORS["info"]
        )

        race_results = ""
        for i, car in enumerate(positions, 1):
            medal = "🥇" if i == 1 else "🥈" if i == 2 else "🥉" if i == 3 else f"{i}."
            race_results += f"{medal} {car}\n"

        embed.add_field(name="🏁 Final Positions", value=race_results, inline=False)

        # Calculate winnings based on position
        if your_position == 1:
            winnings = bet * 3
            user_data["wallet"] = user_data.get("wallet", 0) + winnings
            embed.add_field(name="🎉 You Won!", value=f"1st Place! +{winnings:,} {CURRENCY_NAME}", inline=True)
            embed.color = COLORS["success"]
        elif your_position == 2:
            winnings = bet
            user_data["wallet"] = user_data.get("wallet", 0) + winnings
            embed.add_field(name="🥈 Second Place!", value=f"+{winnings:,} {CURRENCY_NAME}", inline=True)
            embed.color = COLORS["success"]
        elif your_position == 3:
            winnings = bet // 2
            user_data["wallet"] = user_data.get("wallet", 0) + winnings
            embed.add_field(name="🥉 Third Place!", value=f"+{winnings:,} {CURRENCY_NAME}", inline=True)
            embed.color = COLORS["warning"]
        else:
            user_data["wallet"] = user_data.get("wallet", 0) - bet
            embed.add_field(name="💸 You Lost", value=f"-{bet:,} {CURRENCY_NAME}", inline=True)
            embed.color = COLORS["error"]

        update_user_data(interaction.user.id, user_data)
        embed.add_field(name="💰 New Balance", value=f"{user_data['wallet']:,} {CURRENCY_NAME}", inline=True)

        await asyncio.sleep(3)  # Simulate race time
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="casino", description="Visit casino for mini-games")
    async def casino(self, interaction: discord.Interaction):
        """Visit casino for mini-games"""
        embed = discord.Embed(
            title="🎰 Welcome to the Casino",
            description="Choose your game of choice!",
            color=COLORS["purple"]
        )

        embed.add_field(
            name="🎰 Slot Machine",
            value="Try your luck on the slots!\nUse `/slots <amount>`",
            inline=True
        )

        embed.add_field(
            name="🃏 Blackjack",
            value="Play against the dealer!\nUse `/blackjack <amount>`",
            inline=True
        )

        embed.add_field(
            name="🎲 Dice Game",
            value="Roll the dice for prizes!\nUse `/dice <amount>`",
            inline=True
        )

        embed.add_field(
            name="🎯 Roulette",
            value="Spin the wheel of fortune!\nUse `/roulette <amount> <bet>`",
            inline=True
        )

        embed.add_field(
            name="🪙 Coin Flip",
            value="Heads or tails?\nUse `/coinflip <amount> <choice>`",
            inline=True
        )

        embed.add_field(
            name="🐎 Horse Racing",
            value="Bet on the fastest horse!\nUse `/horsebet <amount>`",
            inline=True
        )

        embed.set_footer(text="Good luck! The house always wins... or does it?")
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="dungeon", description="Enter dungeons for loot")
    @app_commands.describe(difficulty="Choose difficulty: easy, medium, hard, nightmare")
    async def dungeon(self, interaction: discord.Interaction, difficulty: str = "easy"):
        """Enter dungeons for loot"""
        user_data = get_user_data(interaction.user.id)

        # Check cooldown (1 hour)
        if not check_cooldown(user_data.get("last_dungeon"), 3600):
            remaining = get_cooldown_remaining(user_data.get("last_dungeon"), 3600)
            embed = discord.Embed(
                title="⏳ Dungeon Cooldown",
                description=f"You're too tired to enter another dungeon!\nTry again in {remaining}",
                color=COLORS["warning"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        difficulty = difficulty.lower()
        if difficulty not in ["easy", "medium", "hard", "nightmare"]:
            embed = discord.Embed(
                title="❌ Invalid Difficulty",
                description="Choose from: easy, medium, hard, nightmare",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        # Entry costs and requirements
        costs = {"easy": 0, "medium": 500, "hard": 1000, "nightmare": 2500}
        success_rates = {"easy": 0.8, "medium": 0.6, "hard": 0.4, "nightmare": 0.2}
        rewards = {"easy": (100, 500), "medium": (500, 1500), "hard": (1000, 3000), "nightmare": (2500, 7500)}

        entry_cost = costs[difficulty]
        if user_data.get("wallet", 0) < entry_cost:
            embed = discord.Embed(
                title="❌ Insufficient Funds",
                description=f"You need {entry_cost:,} {CURRENCY_NAME} to enter the {difficulty} dungeon!",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        await interaction.response.defer()

        # Deduct entry cost
        if entry_cost > 0:
            user_data["wallet"] = user_data.get("wallet", 0) - entry_cost

        user_data["last_dungeon"] = datetime.now().isoformat()

        # Dungeon exploration simulation
        await asyncio.sleep(2)

        embed = discord.Embed(
            title=f"🏰 {difficulty.title()} Dungeon",
            description="You venture into the dark dungeon...",
            color=COLORS["info"]
        )

        # Success check
        if random.random() < success_rates[difficulty]:
            # Success!
            min_reward, max_reward = rewards[difficulty]
            treasure = random.randint(min_reward, max_reward)

            # Chance for rare items
            rare_items = ["Ancient Sword", "Magic Potion", "Dragon Scale", "Mystic Gem", "Golden Idol"]
            if random.random() < 0.1:  # 10% chance for rare item
                item = random.choice(rare_items)
                user_data.setdefault("inventory", {})[item] = user_data.get("inventory", {}).get(item, 0) + 1

                embed.add_field(
                    name="🎁 Rare Item Found!",
                    value=f"You discovered a {item}!",
                    inline=False
                )

            user_data["wallet"] = user_data.get("wallet", 0) + treasure
            embed.add_field(
                name="✅ Success!",
                value=f"You cleared the dungeon and found {treasure:,} {CURRENCY_NAME}!",
                inline=False
            )
            embed.color = COLORS["success"]

        else:
            # Failure
            embed.add_field(
                name="💀 Defeated!",
                value="You were defeated by the dungeon monsters and lost your entry fee!",
                inline=False
            )
            embed.color = COLORS["error"]

        update_user_data(interaction.user.id, user_data)
        embed.add_field(
            name="💰 Wallet Balance",
            value=f"{user_data['wallet']:,} {CURRENCY_NAME}",
            inline=True
        )

        await interaction.followup.send(embed=embed)

async def setup(bot):
    """Load the MinigamesExtended cog"""
    await bot.add_cog(MinigamesExtendedCog(bot))