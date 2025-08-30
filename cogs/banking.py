
"""
Banking commands cog for Discord moderation bot
"""

import discord
import random
import asyncio
from discord import app_commands
from discord.ext import commands
from datetime import datetime, timedelta
from config import (
    COLORS, CURRENCY_NAME, BANK_NAME,
    MAX_LOAN, LOAN_INTEREST, LOAN_COOLDOWN,
    DAILY_INTEREST_RATE, BANK_UPGRADE_COST, BANK_UPGRADE_MULTIPLIER,
    STOCK_MIN_INVEST, STOCK_MAX_INVEST, STOCK_MIN_GAIN, STOCK_MAX_GAIN,
    CRYPTO_MIN_INVEST, CRYPTO_MAX_INVEST, CRYPTO_WIN_CHANCE,
    INSURANCE_COST, INSURANCE_DURATION
)
from utils.economy import (
    get_user_data, update_user_data, check_cooldown,
    get_cooldown_remaining, format_time, add_item_to_inventory
)

class BankingCog(commands.Cog):
    """Banking system commands"""

    def __init__(self, bot):
        self.bot = bot
        self.insurance_users = {}  # Track users with active insurance

    async def cog_load(self):
        """Load insurance data on cog load"""
        self.insurance_users = {}

    # Slash Commands
    @app_commands.command(name="deposit", description=f"Deposit {CURRENCY_NAME} into the bank")
    @app_commands.describe(amount=f"Amount of {CURRENCY_NAME} to deposit (use 'all' for everything)")
    async def deposit(self, interaction: discord.Interaction, amount: str):
        """Deposit money into bank"""
        user_data = get_user_data(interaction.user.id)

        # Handle "all" or "max" keyword
        if amount.lower() in ["all", "max"]:
            amount_val = user_data.get("wallet", 0)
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
                description="Amount must be greater than 0!",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        if user_data.get("wallet", 0) < amount_val:
            embed = discord.Embed(
                title="❌ Insufficient Funds",
                description=f"You only have {user_data.get('wallet', 0):,} {CURRENCY_NAME} in your wallet!",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        user_data["wallet"] = user_data.get("wallet", 0) - amount_val
        user_data["bank"] = user_data.get("bank", 0) + amount_val
        update_user_data(interaction.user.id, user_data)

        embed = discord.Embed(
            title=f"🏦 {BANK_NAME}",
            description=f"Successfully deposited {amount_val:,} {CURRENCY_NAME}!",
            color=COLORS["success"]
        )
        embed.add_field(name="💰 Wallet", value=f"{user_data['wallet']:,} {CURRENCY_NAME}", inline=True)
        embed.add_field(name="🏦 Bank", value=f"{user_data['bank']:,} {CURRENCY_NAME}", inline=True)
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="withdraw", description=f"Withdraw {CURRENCY_NAME} from the bank")
    @app_commands.describe(amount=f"Amount of {CURRENCY_NAME} to withdraw (use 'all' for everything)")
    async def withdraw(self, interaction: discord.Interaction, amount: str):
        """Withdraw money from bank"""
        user_data = get_user_data(interaction.user.id)

        # Handle "all" or "max" keyword
        if amount.lower() in ["all", "max"]:
            amount_val = user_data.get("bank", 0)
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
                description="Amount must be greater than 0!",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        if user_data.get("bank", 0) < amount_val:
            embed = discord.Embed(
                title="❌ Insufficient Bank Funds",
                description=f"You only have {user_data.get('bank', 0):,} {CURRENCY_NAME} in your bank account!",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        user_data["bank"] = user_data.get("bank", 0) - amount_val
        user_data["wallet"] = user_data.get("wallet", 0) + amount_val
        update_user_data(interaction.user.id, user_data)

        embed = discord.Embed(
            title=f"🏦 {BANK_NAME}",
            description=f"Successfully withdrew {amount_val:,} {CURRENCY_NAME}!",
            color=COLORS["success"]
        )
        embed.add_field(name="💰 Wallet", value=f"{user_data['wallet']:,} {CURRENCY_NAME}", inline=True)
        embed.add_field(name="🏦 Bank", value=f"{user_data['bank']:,} {CURRENCY_NAME}", inline=True)
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="loan", description=f"Take a loan from the bank")
    @app_commands.describe(amount=f"Amount of {CURRENCY_NAME} to borrow")
    async def loan(self, interaction: discord.Interaction, amount: int):
        """Take a loan from the bank"""
        user_data = get_user_data(interaction.user.id)

        if amount <= 0:
            embed = discord.Embed(
                title="❌ Invalid Amount",
                description="Loan amount must be greater than 0!",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        if amount > MAX_LOAN:
            embed = discord.Embed(
                title="❌ Loan Limit Exceeded",
                description=f"Maximum loan amount is {MAX_LOAN:,} {CURRENCY_NAME}!",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        if user_data.get("loan", 0) > 0:
            embed = discord.Embed(
                title="❌ Existing Loan",
                description=f"You already have an outstanding loan of {user_data['loan']:,} {CURRENCY_NAME}!\nPlease repay it before taking another loan.",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        if not check_cooldown(user_data.get("last_loan"), LOAN_COOLDOWN):
            remaining = get_cooldown_remaining(user_data.get("last_loan"), LOAN_COOLDOWN)
            embed = discord.Embed(
                title="⏳ Loan Cooldown",
                description=f"You can take another loan in {remaining}",
                color=COLORS["warning"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        # Calculate loan with interest
        loan_with_interest = int(amount * (1 + LOAN_INTEREST))

        user_data["wallet"] = user_data.get("wallet", 0) + amount
        user_data["loan"] = loan_with_interest
        user_data["last_loan"] = datetime.now().isoformat()
        update_user_data(interaction.user.id, user_data)

        embed = discord.Embed(
            title=f"🏦 {BANK_NAME} - Loan Approved",
            description=f"Loan of {amount:,} {CURRENCY_NAME} approved!",
            color=COLORS["warning"]
        )
        embed.add_field(name="💰 Amount Received", value=f"{amount:,} {CURRENCY_NAME}", inline=True)
        embed.add_field(name="💸 Amount to Repay", value=f"{loan_with_interest:,} {CURRENCY_NAME}", inline=True)
        embed.add_field(name="📊 Interest Rate", value=f"{int(LOAN_INTEREST * 100)}%", inline=True)
        embed.add_field(name="💰 New Wallet Balance", value=f"{user_data['wallet']:,} {CURRENCY_NAME}", inline=False)
        embed.set_footer(text="Use /repay to pay back your loan")
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="bankrepay", description="Repay your bank loan")
    @app_commands.describe(amount=f"Amount of {CURRENCY_NAME} to repay (use 'all' for full amount)")
    async def bankrepay(self, interaction: discord.Interaction, amount: str):
        """Repay bank loan"""
        user_data = get_user_data(interaction.user.id)

        if user_data.get("loan", 0) <= 0:
            embed = discord.Embed(
                title="❌ No Outstanding Loan",
                description="You don't have any bank loans to repay!",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        # Handle "all" or "max" keyword
        if amount.lower() in ["all", "max"]:
            amount_val = min(user_data.get("wallet", 0), user_data.get("loan", 0))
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
                description=f"You only have {user_data.get('wallet', 0):,} {CURRENCY_NAME} in your wallet!",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        # Calculate repayment
        repay_amount = min(amount_val, user_data.get("loan", 0))

        user_data["wallet"] = user_data.get("wallet", 0) - repay_amount
        user_data["loan"] = user_data.get("loan", 0) - repay_amount
        update_user_data(interaction.user.id, user_data)

        if user_data["loan"] <= 0:
            embed = discord.Embed(
                title=f"🎉 {BANK_NAME} - Loan Fully Repaid!",
                description=f"Congratulations! You've fully repaid your loan with {repay_amount:,} {CURRENCY_NAME}!",
                color=COLORS["success"]
            )
        else:
            embed = discord.Embed(
                title=f"🏦 {BANK_NAME} - Partial Payment",
                description=f"You repaid {repay_amount:,} {CURRENCY_NAME} towards your loan!",
                color=COLORS["info"]
            )
            embed.add_field(name="💸 Remaining Debt", value=f"{user_data['loan']:,} {CURRENCY_NAME}", inline=True)

        embed.add_field(name="💰 New Wallet Balance", value=f"{user_data['wallet']:,} {CURRENCY_NAME}", inline=True)
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="interest", description="Earn daily interest on your bank deposits")
    async def interest(self, interaction: discord.Interaction):
        """Claim daily interest on bank balance"""
        user_data = get_user_data(interaction.user.id)

        # Check if user has already claimed interest today
        last_interest = user_data.get("last_interest")
        if last_interest:
            try:
                last_date = datetime.fromisoformat(last_interest).date()
                if datetime.now().date() == last_date:
                    embed = discord.Embed(
                        title="⏳ Interest Already Claimed",
                        description="You've already claimed your daily interest today!",
                        color=COLORS["warning"]
                    )
                    next_claim = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1)
                    remaining_time = (next_claim - datetime.now()).total_seconds()
                    embed.set_footer(text=f"Next interest available in {format_time(remaining_time)}")
                    await interaction.response.send_message(embed=embed, ephemeral=True)
                    return
            except (ValueError, TypeError):
                pass

        if user_data.get("bank", 0) <= 0:
            embed = discord.Embed(
                title="❌ No Bank Balance",
                description="You need to have money in your bank to earn interest!",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        # Calculate interest
        interest_earned = int(user_data.get("bank", 0) * DAILY_INTEREST_RATE)
        user_data["bank"] = user_data.get("bank", 0) + interest_earned
        user_data["last_interest"] = datetime.now().isoformat()
        update_user_data(interaction.user.id, user_data)

        embed = discord.Embed(
            title="📈 Daily Interest Claimed",
            description=f"You earned {interest_earned:,} {CURRENCY_NAME} in interest!",
            color=COLORS["success"]
        )
        embed.add_field(name="🏦 New Bank Balance", value=f"{user_data['bank']:,} {CURRENCY_NAME}", inline=True)
        embed.add_field(name="📊 Interest Rate", value=f"{DAILY_INTEREST_RATE * 100}%", inline=True)
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="bankupgrade", description="Upgrade your bank storage capacity")
    async def bankupgrade(self, interaction: discord.Interaction):
        """Upgrade bank capacity"""
        user_data = get_user_data(interaction.user.id)
        current_level = user_data.get("bank_level", 1)
        upgrade_cost = BANK_UPGRADE_COST * (BANK_UPGRADE_MULTIPLIER ** (current_level - 1))

        if user_data.get("wallet", 0) < upgrade_cost:
            embed = discord.Embed(
                title="❌ Insufficient Funds",
                description=f"You need {upgrade_cost:,} {CURRENCY_NAME} to upgrade your bank!",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        user_data["wallet"] = user_data.get("wallet", 0) - upgrade_cost
        user_data["bank_level"] = current_level + 1
        user_data["bank_max"] = int(user_data.get("bank_max", 100000) * BANK_UPGRADE_MULTIPLIER)
        update_user_data(interaction.user.id, user_data)

        embed = discord.Embed(
            title="⬆️ Bank Upgraded",
            description=f"Your bank has been upgraded to level {user_data['bank_level']}!",
            color=COLORS["success"]
        )
        embed.add_field(name="💰 Cost", value=f"{upgrade_cost:,} {CURRENCY_NAME}", inline=True)
        embed.add_field(name="🏦 New Capacity", value=f"{user_data['bank_max']:,} {CURRENCY_NAME}", inline=True)
        embed.add_field(name="💵 Wallet Balance", value=f"{user_data['wallet']:,} {CURRENCY_NAME}", inline=True)
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="stocks", description="Invest in random stocks")
    @app_commands.describe(amount=f"Amount of {CURRENCY_NAME} to invest")
    async def stocks(self, interaction: discord.Interaction, amount: int):
        """Invest in stocks"""
        user_data = get_user_data(interaction.user.id)

        if amount < STOCK_MIN_INVEST:
            embed = discord.Embed(
                title="❌ Minimum Investment",
                description=f"You need to invest at least {STOCK_MIN_INVEST:,} {CURRENCY_NAME}!",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        if amount > STOCK_MAX_INVEST:
            embed = discord.Embed(
                title="❌ Maximum Investment",
                description=f"You can only invest up to {STOCK_MAX_INVEST:,} {CURRENCY_NAME} at once!",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        if user_data.get("wallet", 0) < amount:
            embed = discord.Embed(
                title="❌ Insufficient Funds",
                description=f"You only have {user_data.get('wallet', 0):,} {CURRENCY_NAME} in your wallet!",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        await interaction.response.defer()
        await asyncio.sleep(2)

        # Random gain/loss between STOCK_MIN_GAIN and STOCK_MAX_GAIN
        multiplier = random.uniform(STOCK_MIN_GAIN, STOCK_MAX_GAIN)
        result = int(amount * multiplier)
        profit = result - amount

        user_data["wallet"] = user_data.get("wallet", 0) - amount + result
        update_user_data(interaction.user.id, user_data)

        if profit > 0:
            embed = discord.Embed(
                title="📈 Stock Investment Successful",
                description=f"Your investment of {amount:,} {CURRENCY_NAME} earned you {profit:,} {CURRENCY_NAME}!",
                color=COLORS["success"]
            )
        else:
            embed = discord.Embed(
                title="📉 Stock Investment Loss",
                description=f"Your investment of {amount:,} {CURRENCY_NAME} lost you {abs(profit):,} {CURRENCY_NAME}!",
                color=COLORS["error"]
            )

        embed.add_field(name="💰 Return", value=f"{result:,} {CURRENCY_NAME}", inline=True)
        embed.add_field(name="📊 Multiplier", value=f"{multiplier:.2f}x", inline=True)
        embed.add_field(name="💵 New Wallet", value=f"{user_data['wallet']:,} {CURRENCY_NAME}", inline=True)
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="crypto", description="Gamble with cryptocurrency")
    @app_commands.describe(amount=f"Amount of {CURRENCY_NAME} to invest")
    async def crypto(self, interaction: discord.Interaction, amount: int):
        """Invest in cryptocurrency"""
        user_data = get_user_data(interaction.user.id)

        if amount < CRYPTO_MIN_INVEST:
            embed = discord.Embed(
                title="❌ Minimum Investment",
                description=f"You need to invest at least {CRYPTO_MIN_INVEST:,} {CURRENCY_NAME}!",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        if amount > CRYPTO_MAX_INVEST:
            embed = discord.Embed(
                title="❌ Maximum Investment",
                description=f"You can only invest up to {CRYPTO_MAX_INVEST:,} {CURRENCY_NAME} at once!",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        if user_data.get("wallet", 0) < amount:
            embed = discord.Embed(
                title="❌ Insufficient Funds",
                description=f"You only have {user_data.get('wallet', 0):,} {CURRENCY_NAME} in your wallet!",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        await interaction.response.defer()
        await asyncio.sleep(3)

        if random.random() < CRYPTO_WIN_CHANCE:
            multiplier = random.uniform(1.5, 10.0)
            result = int(amount * multiplier)
            profit = result - amount

            user_data["wallet"] = user_data.get("wallet", 0) - amount + result
            update_user_data(interaction.user.id, user_data)

            embed = discord.Embed(
                title="₿ Crypto Investment Mooned! 🚀",
                description=f"Your investment of {amount:,} {CURRENCY_NAME} mooned to {result:,} {CURRENCY_NAME}!",
                color=COLORS["success"]
            )
            embed.add_field(name="💰 Profit", value=f"+{profit:,} {CURRENCY_NAME}", inline=True)
        else:
            user_data["wallet"] = user_data.get("wallet", 0) - amount
            update_user_data(interaction.user.id, user_data)

            embed = discord.Embed(
                title="₿ Crypto Investment Crashed! 💥",
                description=f"Your investment of {amount:,} {CURRENCY_NAME} was lost in a rug pull!",
                color=COLORS["error"]
            )
            embed.add_field(name="💰 Loss", value=f"-{amount:,} {CURRENCY_NAME}", inline=True)

        embed.add_field(name="💵 New Wallet", value=f"{user_data['wallet']:,} {CURRENCY_NAME}", inline=True)
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="insurance", description="Buy protection against financial losses")
    async def insurance(self, interaction: discord.Interaction):
        """Purchase insurance against losses"""
        user_data = get_user_data(interaction.user.id)

        if user_data.get("wallet", 0) < INSURANCE_COST:
            embed = discord.Embed(
                title="❌ Insufficient Funds",
                description=f"You need {INSURANCE_COST:,} {CURRENCY_NAME} to purchase insurance!",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        user_id = str(interaction.user.id)
        if user_id in self.insurance_users:
            expires = self.insurance_users[user_id]
            if expires > datetime.now():
                remaining_time = (expires - datetime.now()).total_seconds()
                embed = discord.Embed(
                    title="❌ Already Insured",
                    description=f"You already have insurance active for {format_time(remaining_time)}!",
                    color=COLORS["error"]
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return

        user_data["wallet"] = user_data.get("wallet", 0) - INSURANCE_COST
        update_user_data(interaction.user.id, user_data)

        expiration = datetime.now() + timedelta(hours=INSURANCE_DURATION)
        self.insurance_users[user_id] = expiration

        embed = discord.Embed(
            title="🛡️ Insurance Purchased",
            description=f"You've purchased financial protection for {INSURANCE_DURATION} hours!",
            color=COLORS["success"]
        )
        embed.add_field(name="💰 Cost", value=f"{INSURANCE_COST:,} {CURRENCY_NAME}", inline=True)
        embed.add_field(name="🛡️ Protection", value="Covers up to 50% of financial losses", inline=True)
        embed.add_field(name="⏰ Expires", value=f"<t:{int(expiration.timestamp())}:R>", inline=True)
        embed.add_field(name="💵 New Wallet", value=f"{user_data['wallet']:,} {CURRENCY_NAME}", inline=True)
        await interaction.response.send_message(embed=embed)

    # Traditional Commands
    @commands.command(name="deposit", aliases=["dep"])
    async def deposit_traditional(self, ctx, amount: str = "all"):
        """Deposit money to bank"""
        user_data = get_user_data(ctx.author.id)

        if amount.lower() in ["all", "max"]:
            amount_val = user_data.get("wallet", 0)
        else:
            try:
                amount_val = int(amount)
            except ValueError:
                await ctx.send("❌ Please enter a valid number or 'all'!")
                return

        if amount_val <= 0:
            await ctx.send("❌ Amount must be greater than 0!")
            return

        if user_data.get("wallet", 0) < amount_val:
            await ctx.send(f"❌ You only have {user_data.get('wallet', 0):,} {CURRENCY_NAME} in your wallet!")
            return

        user_data["wallet"] = user_data.get("wallet", 0) - amount_val
        user_data["bank"] = user_data.get("bank", 0) + amount_val
        update_user_data(ctx.author.id, user_data)

        embed = discord.Embed(
            title=f"🏦 {BANK_NAME}",
            description=f"Successfully deposited {amount_val:,} {CURRENCY_NAME}!",
            color=COLORS["success"]
        )
        embed.add_field(name="💰 Wallet", value=f"{user_data['wallet']:,} {CURRENCY_NAME}", inline=True)
        embed.add_field(name="🏦 Bank", value=f"{user_data['bank']:,} {CURRENCY_NAME}", inline=True)
        await ctx.send(embed=embed)

    @commands.command(name="withdraw", aliases=["wd"])
    async def withdraw_traditional(self, ctx, amount: str = "all"):
        """Withdraw money from bank"""
        user_data = get_user_data(ctx.author.id)

        if amount.lower() in ["all", "max"]:
            amount_val = user_data.get("bank", 0)
        else:
            try:
                amount_val = int(amount)
            except ValueError:
                await ctx.send("❌ Please enter a valid number or 'all'!")
                return

        if amount_val <= 0:
            await ctx.send("❌ Amount must be greater than 0!")
            return

        if user_data.get("bank", 0) < amount_val:
            await ctx.send(f"❌ You only have {user_data.get('bank', 0):,} {CURRENCY_NAME} in your bank account!")
            return

        user_data["bank"] = user_data.get("bank", 0) - amount_val
        user_data["wallet"] = user_data.get("wallet", 0) + amount_val
        update_user_data(ctx.author.id, user_data)

        embed = discord.Embed(
            title=f"🏦 {BANK_NAME}",
            description=f"Successfully withdrew {amount_val:,} {CURRENCY_NAME}!",
            color=COLORS["success"]
        )
        embed.add_field(name="💰 Wallet", value=f"{user_data['wallet']:,} {CURRENCY_NAME}", inline=True)
        embed.add_field(name="🏦 Bank", value=f"{user_data['bank']:,} {CURRENCY_NAME}", inline=True)
        await ctx.send(embed=embed)

async def setup(bot):
    """Load the Banking cog"""
    await bot.add_cog(BankingCog(bot))
