"""
Economy commands cog for Discord moderation bot
"""

import discord
from discord import app_commands
from discord.ext import commands
import random
from datetime import datetime

from config import (
    COLORS, CURRENCY_NAME,
    DAILY_COOLDOWN, WORK_COOLDOWN, BEG_COOLDOWN,
    DAILY_REWARD, WORK_MIN, WORK_MAX,
    BEG_MIN, BEG_MAX,
    GAMBLE_MIN, GAMBLE_MAX
)

from utils.economy import (
    get_user_data, update_user_data,
    check_cooldown, get_cooldown_remaining,
    format_time, get_leaderboard
)


class EconomyCog(commands.Cog):
    """Economy system commands"""

    def __init__(self, bot):
        self.bot = bot

    def check_jail_status(self, user_id: int) -> bool:
        """Check if user is jailed"""
        crime_cog = self.bot.get_cog('CrimeSystemCog')
        if crime_cog:
            return crime_cog.check_jail_status(user_id)
        return False

    # ---------------- SLASH COMMANDS ---------------- #

    @app_commands.command(
        name="balance",
        description=f"Check your {CURRENCY_NAME} balance"
    )
    @app_commands.describe(user="User to check balance of (optional)")
    async def balance(self, interaction: discord.Interaction, user: discord.Member = None):
        """Check user balance"""
        await interaction.response.defer(thinking=True)
        
        target_user = user or interaction.user
        user_data = get_user_data(target_user.id)

        wallet = user_data.get("wallet", 0)
        bank = user_data.get("bank", 0)
        total = wallet + bank

        embed = discord.Embed(
            title=f"💰 {target_user.display_name}'s Balance",
            color=COLORS["success"]
        )
        embed.add_field(name="👛 Wallet", value=f"{wallet:,} {CURRENCY_NAME}", inline=True)
        embed.add_field(name="🏦 Bank", value=f"{bank:,} {CURRENCY_NAME}", inline=True)
        embed.add_field(name="💎 Total", value=f"{total:,} {CURRENCY_NAME}", inline=True)

        if user_data.get("loan", 0) > 0:
            embed.add_field(
                name="💸 Loan Debt",
                value=f"{user_data['loan']:,} {CURRENCY_NAME}",
                inline=False
            )

        await interaction.followup.send(embed=embed)

    @app_commands.command(
        name="daily",
        description=f"Claim your daily {CURRENCY_NAME}"
    )
    async def daily(self, interaction: discord.Interaction):
        """Claim daily reward"""
        user_data = get_user_data(interaction.user.id)

        if not check_cooldown(user_data.get("last_daily"), DAILY_COOLDOWN):
            remaining = get_cooldown_remaining(user_data.get("last_daily"), DAILY_COOLDOWN)
            embed = discord.Embed(
                title="⏳ Daily Cooldown",
                description=f"You can claim your daily reward in {format_time(remaining)}",
                color=COLORS["warning"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        await interaction.response.defer(thinking=True)
        
        user_data["wallet"] = user_data.get("wallet", 0) + DAILY_REWARD
        user_data["last_daily"] = datetime.now().isoformat()
        update_user_data(interaction.user.id, user_data)

        embed = discord.Embed(
            title="🎉 Daily Reward Claimed!",
            description=f"You received {DAILY_REWARD:,} {CURRENCY_NAME}!",
            color=COLORS["success"]
        )
        embed.add_field(
            name="💰 New Balance",
            value=f"{user_data['wallet']:,} {CURRENCY_NAME}",
            inline=False
        )
        await interaction.followup.send(embed=embed)

    @app_commands.command(
        name="work",
        description=f"Work to earn {CURRENCY_NAME}"
    )
    async def work(self, interaction: discord.Interaction):
        """Work for money"""
        if self.check_jail_status(interaction.user.id):
            await interaction.response.send_message(
                "❌ You can't work while in jail!", ephemeral=True
            )
            return

        user_data = get_user_data(interaction.user.id)

        if not check_cooldown(user_data.get("last_work"), WORK_COOLDOWN):
            remaining = get_cooldown_remaining(user_data.get("last_work"), WORK_COOLDOWN)
            embed = discord.Embed(
                title="⏳ Work Cooldown",
                description=f"You need to rest! Try again in {format_time(remaining)}",
                color=COLORS["warning"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        await interaction.response.defer(thinking=True)
        
        earnings = random.randint(WORK_MIN, WORK_MAX)
        user_data["wallet"] = user_data.get("wallet", 0) + earnings
        user_data["last_work"] = datetime.now().isoformat()
        update_user_data(interaction.user.id, user_data)

        work_messages = [
            f"You worked as a programmer and earned {earnings:,} {CURRENCY_NAME}! 💻",
            f"You delivered food and earned {earnings:,} {CURRENCY_NAME}! 🚗",
            f"You worked at a cafe and earned {earnings:,} {CURRENCY_NAME}! ☕",
            f"You did freelance work and earned {earnings:,} {CURRENCY_NAME}! 📝",
            f"You worked construction and earned {earnings:,} {CURRENCY_NAME}! 🔨"
        ]

        embed = discord.Embed(
            title="💼 Work Complete!",
            description=random.choice(work_messages),
            color=COLORS["success"]
        )
        embed.add_field(
            name="💰 Wallet Balance",
            value=f"{user_data['wallet']:,} {CURRENCY_NAME}",
            inline=False
        )
        await interaction.followup.send(embed=embed)

    @app_commands.command(
        name="beg",
        description=f"Beg for {CURRENCY_NAME}"
    )
    async def beg(self, interaction: discord.Interaction):
        """Beg for money"""
        user_data = get_user_data(interaction.user.id)

        if not check_cooldown(user_data.get("last_beg"), BEG_COOLDOWN):
            remaining = get_cooldown_remaining(user_data.get("last_beg"), BEG_COOLDOWN)
            embed = discord.Embed(
                title="⏳ Beg Cooldown",
                description=f"People are tired of you! Try again in {format_time(remaining)}",
                color=COLORS["warning"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        await interaction.response.defer(thinking=True)
        
        # 70% chance of getting money
        if random.random() < 0.7:
            earnings = random.randint(BEG_MIN, BEG_MAX)
            user_data["wallet"] = user_data.get("wallet", 0) + earnings
            user_data["last_beg"] = datetime.now().isoformat()
            update_user_data(interaction.user.id, user_data)

            beg_messages = [
                f"A kind stranger gave you {earnings:,} {CURRENCY_NAME}! 😊",
                f"Someone dropped {earnings:,} {CURRENCY_NAME} and you picked it up! 🤑",
                f"You found {earnings:,} {CURRENCY_NAME} in a fountain! 💰",
                f"A generous person donated {earnings:,} {CURRENCY_NAME}! 🙏"
            ]
            embed = discord.Embed(
                title="🤲 Begging Success!",
                description=random.choice(beg_messages),
                color=COLORS["success"]
            )
            embed.add_field(
                name="💰 Wallet Balance",
                value=f"{user_data['wallet']:,} {CURRENCY_NAME}",
                inline=False
            )
        else:
            user_data["last_beg"] = datetime.now().isoformat()
            update_user_data(interaction.user.id, user_data)

            fail_messages = [
                "People ignored you... 😔",
                "Security chased you away! 🏃‍♂️",
                "Someone called you a scammer! 😤",
                "You got nothing this time... 😞"
            ]
            embed = discord.Embed(
                title="🤲 Begging Failed",
                description=random.choice(fail_messages),
                color=COLORS["error"]
            )

        await interaction.followup.send(embed=embed)

    @app_commands.command(
        name="give",
        description=f"Give {CURRENCY_NAME} to another user"
    )
    @app_commands.describe(user="User to give money to", amount="Amount to give")
    async def give(self, interaction: discord.Interaction, user: discord.Member, amount: int):
        """Give money to another user"""
        if user.id == interaction.user.id:
            embed = discord.Embed(
                title="❌ Invalid Transaction",
                description="You cannot give money to yourself!",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        if user.bot:
            embed = discord.Embed(
                title="❌ Invalid Transaction",
                description="You cannot give money to bots!",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        if amount <= 0:
            embed = discord.Embed(
                title="❌ Invalid Amount",
                description="Amount must be greater than 0!",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        giver_data = get_user_data(interaction.user.id)
        if giver_data.get("wallet", 0) < amount:
            embed = discord.Embed(
                title="❌ Insufficient Funds",
                description=f"You only have {giver_data.get('wallet', 0):,} {CURRENCY_NAME} in your wallet!",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        await interaction.response.defer(thinking=True)
        
        receiver_data = get_user_data(user.id)
        giver_data["wallet"] = giver_data.get("wallet", 0) - amount
        receiver_data["wallet"] = receiver_data.get("wallet", 0) + amount

        update_user_data(interaction.user.id, giver_data)
        update_user_data(user.id, receiver_data)

        embed = discord.Embed(
            title="💸 Money Transfer Complete!",
            description=f"{interaction.user.mention} gave {amount:,} {CURRENCY_NAME} to {user.mention}!",
            color=COLORS["success"]
        )
        embed.add_field(
            name="Your New Balance",
            value=f"{giver_data['wallet']:,} {CURRENCY_NAME}",
            inline=True
        )
        embed.add_field(
            name=f"{user.display_name}'s New Balance",
            value=f"{receiver_data['wallet']:,} {CURRENCY_NAME}",
            inline=True
        )
        await interaction.followup.send(embed=embed)

    @app_commands.command(
        name="gamble",
        description=f"Gamble your {CURRENCY_NAME}"
    )
    @app_commands.describe(amount=f"Amount of {CURRENCY_NAME} to gamble")
    async def gamble(self, interaction: discord.Interaction, amount: int):
        """Gamble money"""
        user_data = get_user_data(interaction.user.id)

        if amount < GAMBLE_MIN:
            embed = discord.Embed(
                title="❌ Minimum Bet",
                description=f"Minimum bet is {GAMBLE_MIN:,} {CURRENCY_NAME}!",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        if amount > GAMBLE_MAX:
            embed = discord.Embed(
                title="❌ Maximum Bet",
                description=f"Maximum bet is {GAMBLE_MAX:,} {CURRENCY_NAME}!",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        if user_data.get("wallet", 0) < amount:
            embed = discord.Embed(
                title="❌ Insufficient Funds",
                description=f"You only have {user_data.get('wallet', 0):,} {CURRENCY_NAME}!",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        await interaction.response.defer(thinking=True)
        
        # 45% chance to win
        if random.random() < 0.45:
            winnings = amount
            user_data["wallet"] = user_data.get("wallet", 0) + winnings
            embed = discord.Embed(
                title="🎉 You Won!",
                description=f"You won {winnings:,} {CURRENCY_NAME}!",
                color=COLORS["success"]
            )
        else:
            user_data["wallet"] = user_data.get("wallet", 0) - amount
            embed = discord.Embed(
                title="💸 You Lost!",
                description=f"You lost {amount:,} {CURRENCY_NAME}!",
                color=COLORS["error"]
            )

        update_user_data(interaction.user.id, user_data)
        embed.add_field(
            name="💰 New Balance",
            value=f"{user_data['wallet']:,} {CURRENCY_NAME}",
            inline=False
        )
        await interaction.followup.send(embed=embed)

    @app_commands.command(
        name="leaderboard",
        description="View the richest users"
    )
    async def leaderboard(self, interaction: discord.Interaction):
        """Display economy leaderboard"""
        await interaction.response.defer(thinking=True)
        lb = get_leaderboard(10)

        if not lb:
            embed = discord.Embed(
                title="📊 Economy Leaderboard",
                description="No users found in the economy system yet!",
                color=COLORS["info"]
            )
            await interaction.followup.send(embed=embed)
            return

        embed = discord.Embed(
            title="📊 Economy Leaderboard",
            description=f"Top richest users by total {CURRENCY_NAME}",
            color=COLORS["purple"]
        )

        medals = ["🥇", "🥈", "🥉"]
        for i, (user_id, total_money) in enumerate(lb):
            try:
                user = self.bot.get_user(user_id) or await self.bot.fetch_user(user_id)
                username = user.display_name if hasattr(user, 'display_name') else user.name
            except Exception:
                username = f"User {user_id}"

            medal = medals[i] if i < 3 else f"{i+1}."
            embed.add_field(
                name=f"{medal} {username}",
                value=f"{total_money:,} {CURRENCY_NAME}",
                inline=False
            )

        await interaction.followup.send(embed=embed)

    @app_commands.command(
        name="cooldowns",
        description="Check your command cooldowns"
    )
    async def cooldowns(self, interaction: discord.Interaction):
        """Check cooldowns"""
        await interaction.response.defer(thinking=True)
        user_data = get_user_data(interaction.user.id)

        embed = discord.Embed(
            title="⏰ Your Cooldowns",
            color=COLORS["info"]
        )

        # Daily cooldown
        daily_remaining = get_cooldown_remaining(user_data.get("last_daily"), DAILY_COOLDOWN)
        daily_status = "✅ Ready!" if daily_remaining == 0 else f"⏳ {format_time(daily_remaining)}"
        embed.add_field(name="🎁 Daily Reward", value=daily_status, inline=False)

        # Work cooldown
        work_remaining = get_cooldown_remaining(user_data.get("last_work"), WORK_COOLDOWN)
        work_status = "✅ Ready!" if work_remaining == 0 else f"⏳ {format_time(work_remaining)}"
        embed.add_field(name="💼 Work", value=work_status, inline=False)

        # Beg cooldown
        beg_remaining = get_cooldown_remaining(user_data.get("last_beg"), BEG_COOLDOWN)
        beg_status = "✅ Ready!" if beg_remaining == 0 else f"⏳ {format_time(beg_remaining)}"
        embed.add_field(name="🤲 Beg", value=beg_status, inline=False)

        await interaction.followup.send(embed=embed)

    # ---------------- PREFIX COMMANDS ---------------- #

    @commands.command(name="balance", aliases=["bal"])
    async def balance_prefix(self, ctx, user: discord.Member = None):
        """Check user balance (prefix command)"""
        target_user = user or ctx.author
        user_data = get_user_data(target_user.id)

        wallet = user_data.get("wallet", 0)
        bank = user_data.get("bank", 0)
        total = wallet + bank

        embed = discord.Embed(
            title=f"💰 {target_user.display_name}'s Balance",
            color=COLORS["success"]
        )
        embed.add_field(name="👛 Wallet", value=f"{wallet:,} {CURRENCY_NAME}", inline=True)
        embed.add_field(name="🏦 Bank", value=f"{bank:,} {CURRENCY_NAME}", inline=True)
        embed.add_field(name="💎 Total", value=f"{total:,} {CURRENCY_NAME}", inline=True)

        if user_data.get("loan", 0) > 0:
            embed.add_field(
                name="💸 Loan Debt",
                value=f"{user_data['loan']:,} {CURRENCY_NAME}",
                inline=False
            )

        await ctx.send(embed=embed)

    @commands.command(name="daily", aliases=["d"])
    async def daily_prefix(self, ctx):
        """Claim daily reward (prefix command)"""
        user_data = get_user_data(ctx.author.id)

        if not check_cooldown(user_data.get("last_daily"), DAILY_COOLDOWN):
            remaining = get_cooldown_remaining(user_data.get("last_daily"), DAILY_COOLDOWN)
            embed = discord.Embed(
                title="⏳ Daily Cooldown",
                description=f"You can claim your daily reward in {format_time(remaining)}",
                color=COLORS["warning"]
            )
            await ctx.send(embed=embed)
            return

        user_data["wallet"] = user_data.get("wallet", 0) + DAILY_REWARD
        user_data["last_daily"] = datetime.now().isoformat()
        update_user_data(ctx.author.id, user_data)

        embed = discord.Embed(
            title="🎉 Daily Reward Claimed!",
            description=f"You received {DAILY_REWARD:,} {CURRENCY_NAME}!",
            color=COLORS["success"]
        )
        embed.add_field(
            name="💰 New Balance",
            value=f"{user_data['wallet']:,} {CURRENCY_NAME}",
            inline=False
        )
        await ctx.send(embed=embed)

    @commands.command(name="work", aliases=["job"])
    async def work_prefix(self, ctx):
        """Work for money (prefix command)"""
        if self.check_jail_status(ctx.author.id):
            await ctx.send("❌ You can't work while in jail!")
            return

        user_data = get_user_data(ctx.author.id)

        if not check_cooldown(user_data.get("last_work"), WORK_COOLDOWN):
            remaining = get_cooldown_remaining(user_data.get("last_work"), WORK_COOLDOWN)
            embed = discord.Embed(
                title="⏳ Work Cooldown",
                description=f"You need to rest! Try again in {format_time(remaining)}",
                color=COLORS["warning"]
            )
            await ctx.send(embed=embed)
            return

        earnings = random.randint(WORK_MIN, WORK_MAX)
        user_data["wallet"] = user_data.get("wallet", 0) + earnings
        user_data["last_work"] = datetime.now().isoformat()
        update_user_data(ctx.author.id, user_data)

        work_messages = [
            f"You worked as a programmer and earned {earnings:,} {CURRENCY_NAME}! 💻",
            f"You delivered food and earned {earnings:,} {CURRENCY_NAME}! 🚗",
            f"You worked at a cafe and earned {earnings:,} {CURRENCY_NAME}! ☕",
            f"You did freelance work and earned {earnings:,} {CURRENCY_NAME}! 📝",
            f"You worked construction and earned {earnings:,} {CURRENCY_NAME}! 🔨"
        ]

        embed = discord.Embed(
            title="💼 Work Complete!",
            description=random.choice(work_messages),
            color=COLORS["success"]
        )
        embed.add_field(
            name="💰 Wallet Balance",
            value=f"{user_data['wallet']:,} {CURRENCY_NAME}",
            inline=False
        )
        await ctx.send(embed=embed)

    @commands.command(name="beg", aliases=["plead"])
    async def beg_prefix(self, ctx):
        """Beg for money (prefix command)"""
        user_data = get_user_data(ctx.author.id)

        if not check_cooldown(user_data.get("last_beg"), BEG_COOLDOWN):
            remaining = get_cooldown_remaining(user_data.get("last_beg"), BEG_COOLDOWN)
            embed = discord.Embed(
                title="⏳ Beg Cooldown",
                description=f"People are tired of you! Try again in {format_time(remaining)}",
                color=COLORS["warning"]
            )
            await ctx.send(embed=embed)
            return

        # 70% chance of getting money
        if random.random() < 0.7:
            earnings = random.randint(BEG_MIN, BEG_MAX)
            user_data["wallet"] = user_data.get("wallet", 0) + earnings
            user_data["last_beg"] = datetime.now().isoformat()
            update_user_data(ctx.author.id, user_data)

            beg_messages = [
                f"A kind stranger gave you {earnings:,} {CURRENCY_NAME}! 😊",
                f"Someone dropped {earnings:,} {CURRENCY_NAME} and you picked it up! 🤑",
                f"You found {earnings:,} {CURRENCY_NAME} in a fountain! 💰",
                f"A generous person donated {earnings:,} {CURRENCY_NAME}! 🙏"
            ]
            embed = discord.Embed(
                title="🤲 Begging Success!",
                description=random.choice(beg_messages),
                color=COLORS["success"]
            )
            embed.add_field(
                name="💰 Wallet Balance",
                value=f"{user_data['wallet']:,} {CURRENCY_NAME}",
                inline=False
            )
        else:
            user_data["last_beg"] = datetime.now().isoformat()
            update_user_data(ctx.author.id, user_data)

            fail_messages = [
                "People ignored you... 😔",
                "Security chased you away! 🏃‍♂️",
                "Someone called you a scammer! 😤",
                "You got nothing this time... 😞"
            ]
            embed = discord.Embed(
                title="🤲 Begging Failed",
                description=random.choice(fail_messages),
                color=COLORS["error"]
            )

        await ctx.send(embed=embed)

    @commands.command(name="give")
    async def give_prefix(self, ctx, user: discord.Member, amount: int):
        """Give money to another user (prefix command)"""
        if user.id == ctx.author.id:
            await ctx.send("❌ You cannot give money to yourself!")
            return

        if user.bot:
            await ctx.send("❌ You cannot give money to bots!")
            return

        if amount <= 0:
            await ctx.send("❌ Amount must be greater than 0!")
            return

        giver_data = get_user_data(ctx.author.id)
        if giver_data.get("wallet", 0) < amount:
            await ctx.send(f"❌ You only have {giver_data.get('wallet', 0):,} {CURRENCY_NAME} in your wallet!")
            return

        receiver_data = get_user_data(user.id)
        giver_data["wallet"] = giver_data.get("wallet", 0) - amount
        receiver_data["wallet"] = receiver_data.get("wallet", 0) + amount

        update_user_data(ctx.author.id, giver_data)
        update_user_data(user.id, receiver_data)

        embed = discord.Embed(
            title="💸 Money Transfer Complete!",
            description=f"{ctx.author.mention} gave {amount:,} {CURRENCY_NAME} to {user.mention}!",
            color=COLORS["success"]
        )
        embed.add_field(
            name="Your New Balance",
            value=f"{giver_data['wallet']:,} {CURRENCY_NAME}",
            inline=True
        )
        embed.add_field(
            name=f"{user.display_name}'s New Balance",
            value=f"{receiver_data['wallet']:,} {CURRENCY_NAME}",
            inline=True
        )
        await ctx.send(embed=embed)

    @commands.command(name="gamble")
    async def gamble_prefix(self, ctx, amount: int):
        """Gamble money (prefix command)"""
        user_data = get_user_data(ctx.author.id)

        if amount < GAMBLE_MIN:
            await ctx.send(f"❌ Minimum bet is {GAMBLE_MIN:,} {CURRENCY_NAME}!")
            return

        if amount > GAMBLE_MAX:
            await ctx.send(f"❌ Maximum bet is {GAMBLE_MAX:,} {CURRENCY_NAME}!")
            return

        if user_data.get("wallet", 0) < amount:
            await ctx.send(f"❌ You only have {user_data.get('wallet', 0):,} {CURRENCY_NAME}!")
            return

        # 45% chance to win
        if random.random() < 0.45:
            winnings = amount
            user_data["wallet"] = user_data.get("wallet", 0) + winnings
            embed = discord.Embed(
                title="🎉 You Won!",
                description=f"You won {winnings:,} {CURRENCY_NAME}!",
                color=COLORS["success"]
            )
        else:
            user_data["wallet"] = user_data.get("wallet", 0) - amount
            embed = discord.Embed(
                title="💸 You Lost!",
                description=f"You lost {amount:,} {CURRENCY_NAME}!",
                color=COLORS["error"]
            )

        update_user_data(ctx.author.id, user_data)
        embed.add_field(
            name="💰 New Balance",
            value=f"{user_data['wallet']:,} {CURRENCY_NAME}",
            inline=False
        )
        await ctx.send(embed=embed)

    @commands.command(name="leaderboard", aliases=["lb"])
    async def leaderboard_prefix(self, ctx):
        """Display economy leaderboard (prefix command)"""
        lb = get_leaderboard(10)

        if not lb:
            embed = discord.Embed(
                title="📊 Economy Leaderboard",
                description="No users found in the economy system yet!",
                color=COLORS["info"]
            )
            await ctx.send(embed=embed)
            return

        embed = discord.Embed(
            title="📊 Economy Leaderboard",
            description=f"Top richest users by total {CURRENCY_NAME}",
            color=COLORS["purple"]
        )

        medals = ["🥇", "🥈", "🥉"]
        for i, (user_id, total_money) in enumerate(lb):
            try:
                user = self.bot.get_user(user_id) or await self.bot.fetch_user(user_id)
                username = user.display_name if hasattr(user, 'display_name') else user.name
            except Exception:
                username = f"User {user_id}"

            medal = medals[i] if i < 3 else f"{i+1}."
            embed.add_field(
                name=f"{medal} {username}",
                value=f"{total_money:,} {CURRENCY_NAME}",
                inline=False
            )

        await ctx.send(embed=embed)

    @commands.command(name="cooldowns", aliases=["cd"])
    async def cooldowns_prefix(self, ctx):
        """Check cooldowns (prefix command)"""
        user_data = get_user_data(ctx.author.id)

        embed = discord.Embed(
            title="⏰ Your Cooldowns",
            color=COLORS["info"]
        )

        # Daily cooldown
        daily_remaining = get_cooldown_remaining(user_data.get("last_daily"), DAILY_COOLDOWN)
        daily_status = "✅ Ready!" if daily_remaining == 0 else f"⏳ {format_time(daily_remaining)}"
        embed.add_field(name="🎁 Daily Reward", value=daily_status, inline=False)

        # Work cooldown
        work_remaining = get_cooldown_remaining(user_data.get("last_work"), WORK_COOLDOWN)
        work_status = "✅ Ready!" if work_remaining == 0 else f"⏳ {format_time(work_remaining)}"
        embed.add_field(name="💼 Work", value=work_status, inline=False)

        # Beg cooldown
        beg_remaining = get_cooldown_remaining(user_data.get("last_beg"), BEG_COOLDOWN)
        beg_status = "✅ Ready!" if beg_remaining == 0 else f"⏳ {format_time(beg_remaining)}"
        embed.add_field(name="🤲 Beg", value=beg_status, inline=False)

        await ctx.send(embed=embed)


async def setup(bot):
    """Load the Economy cog"""
    await bot.add_cog(EconomyCog(bot))