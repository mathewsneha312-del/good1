"""
Comprehensive Gambling System for Discord Economy Bot
Includes slots, roulette, blackjack, dice, horse racing, lottery, and more
"""

import discord
from discord import app_commands
from discord.ext import commands
import random
import asyncio
from datetime import datetime, timedelta
from config import COLORS, CURRENCY_NAME
from utils.economy import get_user_data, update_user_data

class GamblingCog(commands.Cog):
    """Advanced gambling commands with multiple games"""

    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.jackpot_pool = 0
        self.lottery_pool = 0
        self.lottery_tickets = {}

    @app_commands.command(name="slots", description="Play slot machine")
    @app_commands.describe(amount="Amount to bet")
    async def slots(self, interaction: discord.Interaction, amount: int):
        user_data = get_user_data(interaction.user.id)

        if amount < 10 or amount > 5000:
            await interaction.response.send_message("❌ Bet amount must be between 10 and 5,000!", ephemeral=True)
            return

        if user_data.get("wallet", 0) < amount:
            await interaction.response.send_message(f"❌ You need {amount:,} {CURRENCY_NAME}!", ephemeral=True)
            return

        symbols = ["🍎", "🍊", "🍋", "🍇", "🍒", "💎", "⭐", "🎰"]
        weights = [20, 18, 16, 14, 12, 8, 6, 6]  # Diamond and star are rarer

        result = random.choices(symbols, weights=weights, k=3)

        user_data["wallet"] -= amount
        winnings = 0

        # Calculate winnings
        if result[0] == result[1] == result[2]:  # Three of a kind
            if result[0] == "💎":
                winnings = amount * 50  # Jackpot!
            elif result[0] == "⭐":
                winnings = amount * 25
            elif result[0] == "🎰":
                winnings = amount * 20
            else:
                winnings = amount * 10
        elif result[0] == result[1] or result[1] == result[2] or result[0] == result[2]:  # Two of a kind
            winnings = amount * 2
        elif "💎" in result:  # Any diamond
            winnings = amount

        user_data["wallet"] += winnings
        user_data["stats"]["total_gambled"] = user_data.get("stats", {}).get("total_gambled", 0) + amount

        if winnings > amount:
            user_data["stats"]["total_won"] = user_data.get("stats", {}).get("total_won", 0) + (winnings - amount)
        else:
            user_data["stats"]["total_lost"] = user_data.get("stats", {}).get("total_lost", 0) + (amount - winnings)

        update_user_data(interaction.user.id, user_data)

        embed = discord.Embed(
            title="🎰 Slot Machine",
            description=f"{''.join(result)}\n\n**Bet:** {amount:,} {CURRENCY_NAME}\n**Won:** {winnings:,} {CURRENCY_NAME}",
            color=COLORS["success"] if winnings > amount else COLORS["error"]
        )

        if winnings >= amount * 20:
            embed.add_field(name="🎉 JACKPOT!", value="Incredible win!", inline=False)

        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="roulette", description="Play roulette")
    @app_commands.describe(amount="Amount to bet", bet_type="red/black/odd/even/number")
    async def roulette(self, interaction: discord.Interaction, amount: int, bet_type: str):
        user_data = get_user_data(interaction.user.id)

        if amount < 10 or amount > 2000:
            await interaction.response.send_message("❌ Bet amount must be between 10 and 2,000!", ephemeral=True)
            return

        if user_data.get("wallet", 0) < amount:
            await interaction.response.send_message(f"❌ You need {amount:,} {CURRENCY_NAME}!", ephemeral=True)
            return

        number = random.randint(0, 36)
        red_numbers = {1, 3, 5, 7, 9, 12, 14, 16, 18, 19, 21, 23, 25, 27, 30, 32, 34, 36}

        user_data["wallet"] -= amount
        winnings = 0

        bet_type = bet_type.lower()

        if bet_type == "red" and number in red_numbers:
            winnings = amount * 2
        elif bet_type == "black" and number not in red_numbers and number != 0:
            winnings = amount * 2
        elif bet_type == "odd" and number % 2 == 1:
            winnings = amount * 2
        elif bet_type == "even" and number % 2 == 0 and number != 0:
            winnings = amount * 2
        elif bet_type.isdigit() and int(bet_type) == number:
            winnings = amount * 35  # Direct number hit

        user_data["wallet"] += winnings
        update_user_data(interaction.user.id, user_data)

        color_str = "🔴" if number in red_numbers else "⚫" if number != 0 else "🟢"

        embed = discord.Embed(
            title="🎲 Roulette",
            description=f"**Number:** {number} {color_str}\n**Your bet:** {bet_type}\n**Bet amount:** {amount:,} {CURRENCY_NAME}\n**Won:** {winnings:,} {CURRENCY_NAME}",
            color=COLORS["success"] if winnings > 0 else COLORS["error"]
        )

        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="blackjack", description="Play blackjack")
    @app_commands.describe(amount="Amount to bet")
    async def blackjack(self, interaction: discord.Interaction, amount: int):
        user_data = get_user_data(interaction.user.id)

        if amount < 10 or amount > 1000:
            await interaction.response.send_message("❌ Bet amount must be between 10 and 1,000!", ephemeral=True)
            return

        if user_data.get("wallet", 0) < amount:
            await interaction.response.send_message(f"❌ You need {amount:,} {CURRENCY_NAME}!", ephemeral=True)
            return

        # Create deck
        suits = ["♠️", "♥️", "♦️", "♣️"]
        ranks = ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"]
        deck = [(rank, suit) for suit in suits for rank in ranks]
        random.shuffle(deck)

        def card_value(card):
            rank = card[0]
            if rank in ["J", "Q", "K"]:
                return 10
            elif rank == "A":
                return 11
            else:
                return int(rank)

        def hand_value(hand):
            value = sum(card_value(card) for card in hand)
            aces = sum(1 for card in hand if card[0] == "A")
            while value > 21 and aces > 0:
                value -= 10
                aces -= 1
            return value

        def format_hand(hand):
            return " ".join(f"{card[0]}{card[1]}" for card in hand)

        # Deal initial cards
        player_hand = [deck.pop(), deck.pop()]
        dealer_hand = [deck.pop(), deck.pop()]

        player_value = hand_value(player_hand)
        dealer_value = hand_value(dealer_hand)

        embed = discord.Embed(
            title="🃏 Blackjack",
            description=f"**Your hand:** {format_hand(player_hand)} (Value: {player_value})\n**Dealer:** {dealer_hand[0][0]}{dealer_hand[0][1]} ❓",
            color=COLORS["info"]
        )

        # Check for natural blackjack
        if player_value == 21:
            if dealer_value == 21:
                # Push
                embed.description += f"\n\n**Dealer hand:** {format_hand(dealer_hand)} (Value: {dealer_value})\n**Result:** Push! Bet returned."
                embed.color = COLORS["warning"]
            else:
                # Player blackjack wins
                winnings = int(amount * 2.5)
                user_data["wallet"] += winnings - amount
                embed.description += f"\n\n🎉 **BLACKJACK!** You win {winnings:,} {CURRENCY_NAME}!"
                embed.color = COLORS["success"]

            update_user_data(interaction.user.id, user_data)
            await interaction.response.send_message(embed=embed)
            return

        # Player can hit or stand
        view = BlackjackView(deck, player_hand, dealer_hand, amount, user_data, interaction.user.id)
        await interaction.response.send_message(embed=embed, view=view)

    @app_commands.command(name="coinflip", description="Flip a coin")
    @app_commands.describe(amount="Amount to bet", choice="heads or tails")
    async def coinflip(self, interaction: discord.Interaction, amount: int, choice: str):
        user_data = get_user_data(interaction.user.id)

        if amount < 10 or amount > 2000:
            await interaction.response.send_message("❌ Bet amount must be between 10 and 2,000!", ephemeral=True)
            return

        if user_data.get("wallet", 0) < amount:
            await interaction.response.send_message(f"❌ You need {amount:,} {CURRENCY_NAME}!", ephemeral=True)
            return

        choice = choice.lower()
        if choice not in ["heads", "tails", "h", "t"]:
            await interaction.response.send_message("❌ Choose 'heads' or 'tails'!", ephemeral=True)
            return

        if choice in ["h", "heads"]:
            choice = "heads"
        else:
            choice = "tails"

        result = random.choice(["heads", "tails"])
        won = choice == result

        user_data["wallet"] -= amount
        if won:
            user_data["wallet"] += amount * 2
            winnings = amount
        else:
            winnings = 0

        update_user_data(interaction.user.id, user_data)

        coin_emoji = "🪙" if result == "heads" else "🪙"

        embed = discord.Embed(
            title="🪙 Coinflip",
            description=f"**Result:** {result.title()} {coin_emoji}\n**Your choice:** {choice.title()}\n**Bet:** {amount:,} {CURRENCY_NAME}\n**{'Won' if won else 'Lost'}:** {amount:,} {CURRENCY_NAME}",
            color=COLORS["success"] if won else COLORS["error"]
        )

        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="dice", description="Roll dice")
    @app_commands.describe(amount="Amount to bet", target="Target number (2-12)")
    async def dice(self, interaction: discord.Interaction, amount: int, target: int = None):
        user_data = get_user_data(interaction.user.id)

        if amount < 10 or amount > 1000:
            await interaction.response.send_message("❌ Bet amount must be between 10 and 1,000!", ephemeral=True)
            return

        if user_data.get("wallet", 0) < amount:
            await interaction.response.send_message(f"❌ You need {amount:,} {CURRENCY_NAME}!", ephemeral=True)
            return

        dice1 = random.randint(1, 6)
        dice2 = random.randint(1, 6)
        total = dice1 + dice2

        user_data["wallet"] -= amount
        winnings = 0

        if target:
            if target < 2 or target > 12:
                await interaction.response.send_message("❌ Target must be between 2 and 12!", ephemeral=True)
                return

            if total == target:
                # Payout based on probability
                payouts = {2: 30, 3: 15, 4: 10, 5: 8, 6: 6, 7: 5, 8: 6, 9: 8, 10: 10, 11: 15, 12: 30}
                winnings = amount * payouts[target]
        else:
            # Higher number wins
            if total >= 8:
                winnings = amount * 2

        user_data["wallet"] += winnings
        update_user_data(interaction.user.id, user_data)

        dice_emojis = ["⚀", "⚁", "⚂", "⚃", "⚄", "⚅"]

        embed = discord.Embed(
            title="🎲 Dice Roll",
            description=f"**Dice:** {dice_emojis[dice1-1]} {dice_emojis[dice2-1]}\n**Total:** {total}\n**Bet:** {amount:,} {CURRENCY_NAME}\n**Won:** {winnings:,} {CURRENCY_NAME}",
            color=COLORS["success"] if winnings > 0 else COLORS["error"]
        )

        if target:
            embed.add_field(name="Target", value=str(target), inline=True)
            embed.add_field(name="Hit?", value="✅ Yes!" if total == target else "❌ No", inline=True)

        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="lottery", description="Buy lottery tickets")
    @app_commands.describe(tickets="Number of tickets to buy (10 coins each)")
    async def lottery(self, interaction: discord.Interaction, tickets: int = 1):
        user_data = get_user_data(interaction.user.id)

        if tickets < 1 or tickets > 100:
            await interaction.response.send_message("❌ You can buy 1-100 tickets at a time!", ephemeral=True)
            return

        cost = tickets * 10
        if user_data.get("wallet", 0) < cost:
            await interaction.response.send_message(f"❌ You need {cost:,} {CURRENCY_NAME}!", ephemeral=True)
            return

        user_data["wallet"] -= cost
        update_user_data(interaction.user.id, user_data)

        # Add to lottery pool and user tickets
        self.lottery_pool += cost
        user_id = str(interaction.user.id)
        self.lottery_tickets[user_id] = self.lottery_tickets.get(user_id, 0) + tickets

        embed = discord.Embed(
            title="🎫 Lottery Tickets",
            description=f"Bought {tickets} tickets for {cost:,} {CURRENCY_NAME}!\n\n**Your tickets:** {self.lottery_tickets[user_id]}\n**Prize pool:** {self.lottery_pool:,} {CURRENCY_NAME}",
            color=COLORS["success"]
        )

        await interaction.response.send_message(embed=embed)

class BlackjackView(discord.ui.View):
    def __init__(self, deck, player_hand, dealer_hand, amount, user_data, user_id):
        super().__init__(timeout=60)
        self.deck = deck
        self.player_hand = player_hand
        self.dealer_hand = dealer_hand
        self.amount = amount
        self.user_data = user_data
        self.user_id = user_id
        self.finished = False

    def hand_value(self, hand):
        value = sum(self.card_value(card) for card in hand)
        aces = sum(1 for card in hand if card[0] == "A")
        while value > 21 and aces > 0:
            value -= 10
            aces -= 1
        return value

    def card_value(self, card):
        rank = card[0]
        if rank in ["J", "Q", "K"]:
            return 10
        elif rank == "A":
            return 11
        else:
            return int(rank)

    def format_hand(self, hand):
        return " ".join(f"{card[0]}{card[1]}" for card in hand)

    @discord.ui.button(label="Hit", style=discord.ButtonStyle.primary, emoji="🃏")
    async def hit(self, interaction: discord.Interaction, button: discord.ui.Button):
        if self.finished:
            return

        self.player_hand.append(self.deck.pop())
        player_value = self.hand_value(self.player_hand)

        if player_value > 21:
            # Bust
            self.user_data["wallet"] -= self.amount
            update_user_data(self.user_id, self.user_data)

            embed = discord.Embed(
                title="🃏 Blackjack - BUST!",
                description=f"**Your hand:** {self.format_hand(self.player_hand)} (Value: {player_value})\n\n💥 **BUST!** You lose {self.amount:,} {CURRENCY_NAME}!",
                color=COLORS["error"]
            )
            self.finished = True
            self.clear_items()
        else:
            embed = discord.Embed(
                title="🃏 Blackjack",
                description=f"**Your hand:** {self.format_hand(self.player_hand)} (Value: {player_value})\n**Dealer:** {self.dealer_hand[0][0]}{self.dealer_hand[0][1]} ❓",
                color=COLORS["info"]
            )

        await interaction.response.edit_message(embed=embed, view=self)

    @discord.ui.button(label="Stand", style=discord.ButtonStyle.secondary, emoji="✋")
    async def stand(self, interaction: discord.Interaction, button: discord.ui.Button):
        if self.finished:
            return

        # Dealer plays
        dealer_value = self.hand_value(self.dealer_hand)
        while dealer_value < 17:
            self.dealer_hand.append(self.deck.pop())
            dealer_value = self.hand_value(self.dealer_hand)

        player_value = self.hand_value(self.player_hand)

        # Determine winner
        if dealer_value > 21:
            # Dealer bust, player wins
            winnings = self.amount * 2
            result = f"🎉 **Dealer BUST!** You win {winnings:,} {CURRENCY_NAME}!"
            color = COLORS["success"]
        elif player_value > dealer_value:
            winnings = self.amount * 2
            result = f"🎉 **You win!** {winnings:,} {CURRENCY_NAME}!"
            color = COLORS["success"]
        elif player_value < dealer_value:
            winnings = 0
            result = f"💔 **Dealer wins!** You lose {self.amount:,} {CURRENCY_NAME}!"
            color = COLORS["error"]
        else:
            winnings = self.amount
            result = f"🤝 **Push!** Bet returned."
            color = COLORS["warning"]

        self.user_data["wallet"] += winnings - self.amount
        update_user_data(self.user_id, self.user_data)

        embed = discord.Embed(
            title="🃏 Blackjack - Final",
            description=f"**Your hand:** {self.format_hand(self.player_hand)} (Value: {player_value})\n**Dealer hand:** {self.format_hand(self.dealer_hand)} (Value: {dealer_value})\n\n{result}",
            color=color
        )

        self.finished = True
        self.clear_items()
        await interaction.response.edit_message(embed=embed, view=self)

    # =====PREFIX COMMANDS=====
    @commands.command(name="slots", aliases=["slot"])
    async def slots_prefix(self, ctx, amount: int):
        """Play slot machine (prefix command)"""
        if amount < 10 or amount > 5000:
            await ctx.send("❌ Bet must be between 10 and 5,000!")
            return

        user_data = get_user_data(ctx.author.id)

        if user_data.get("wallet", 0) < amount:
            await ctx.send("❌ You don't have enough money!")
            return

        symbols = ["🍎", "🍊", "🍋", "🍇", "🍒", "💎", "⭐", "🎰"]
        weights = [20, 18, 16, 14, 12, 8, 6, 6]
        result = random.choices(symbols, weights=weights, k=3)

        user_data["wallet"] -= amount
        winnings = 0

        # Calculate winnings
        if result[0] == result[1] == result[2]:
            if result[0] == "💎":
                winnings = amount * 50
            elif result[0] == "⭐":
                winnings = amount * 25
            elif result[0] == "🎰":
                winnings = amount * 20
            else:
                winnings = amount * 10
        elif result[0] == result[1] or result[1] == result[2] or result[0] == result[2]:
            winnings = amount * 2
        elif "💎" in result:
            winnings = amount

        user_data["wallet"] += winnings
        update_user_data(ctx.author.id, user_data)

        result_str = "".join(result)
        embed = discord.Embed(
            title="🎰 Slot Machine",
            description=f"{result_str}\n\n**Bet:** {amount:,} {CURRENCY_NAME}\n**Won:** {winnings:,} {CURRENCY_NAME}",
            color=COLORS["success"] if winnings > amount else COLORS["error"]
        )

        if winnings >= amount * 20:
            embed.add_field(name="🎉 JACKPOT!", value="Incredible win!", inline=False)

        await ctx.send(embed=embed)

    @commands.command(name="coinflip", aliases=["cf"])
    async def coinflip_prefix(self, ctx, amount: int, choice: str):
        """Coinflip gambling (prefix command)"""
        if amount < 10 or amount > 5000:
            await ctx.send("❌ Bet must be between 10 and 5,000!")
            return

        if choice.lower() not in ["heads", "tails", "h", "t"]:
            await ctx.send("❌ Choose 'heads' or 'tails'!")
            return

        user_data = get_user_data(ctx.author.id)

        if user_data.get("wallet", 0) < amount:
            await ctx.send("❌ You don't have enough money!")
            return

        result = random.choice(["heads", "tails"])
        choice = "heads" if choice.lower() in ["heads", "h"] else "tails"
        won = choice == result

        embed = discord.Embed(
            title="🪙 Coinflip",
            color=COLORS["success"] if won else COLORS["error"]
        )

        embed.add_field(name="Your Choice", value=choice.title(), inline=True)
        embed.add_field(name="Result", value=result.title(), inline=True)

        if won:
            winnings = amount * 2
            user_data["wallet"] = user_data.get("wallet", 0) + winnings
            embed.add_field(name="🎉 You Won!", value=f"{winnings:,} {CURRENCY_NAME}", inline=False)
        else:
            deduct_money(user_data, amount, allow_debt=True)
            embed.add_field(name="💸 You Lost", value=f"{amount:,} {CURRENCY_NAME}", inline=False)

        update_user_data(ctx.author.id, user_data)
        await ctx.send(embed=embed)

    @commands.command(name="dice")
    async def dice_prefix(self, ctx, amount: int, guess: int):
        """Dice gambling (prefix command)"""
        if amount < 10 or amount > 2000:
            await ctx.send("❌ Bet must be between 10 and 2,000!")
            return

        if guess < 1 or guess > 6:
            await ctx.send("❌ Guess must be between 1 and 6!")
            return

        user_data = get_user_data(ctx.author.id)

        if user_data.get("wallet", 0) < amount:
            await ctx.send("❌ You don't have enough money!")
            return

        result = random.randint(1, 6)
        won = guess == result

        embed = discord.Embed(
            title="🎲 Dice Roll",
            color=COLORS["success"] if won else COLORS["error"]
        )

        embed.add_field(name="Your Guess", value=str(guess), inline=True)
        embed.add_field(name="Result", value=str(result), inline=True)

        if won:
            winnings = amount * 6
            user_data["wallet"] = user_data.get("wallet", 0) + winnings
            embed.add_field(name="🎉 You Won!", value=f"{winnings:,} {CURRENCY_NAME}", inline=False)
        else:
            deduct_money(user_data, amount, allow_debt=True)
            embed.add_field(name="💸 You Lost", value=f"{amount:,} {CURRENCY_NAME}", inline=False)

        update_user_data(ctx.author.id, user_data)
        await ctx.send(embed=embed)

    @commands.command(name="roulette")
    async def roulette_prefix(self, ctx, amount: int, bet_type: str):
        """Play roulette (prefix command)"""
        user_data = get_user_data(ctx.author.id)

        if amount < 10 or amount > 2000:
            await ctx.send("❌ Bet amount must be between 10 and 2,000!")
            return

        if user_data.get("wallet", 0) < amount:
            await ctx.send(f"❌ You need {amount:,} {CURRENCY_NAME}!")
            return

        number = random.randint(0, 36)
        red_numbers = {1, 3, 5, 7, 9, 12, 14, 16, 18, 19, 21, 23, 25, 27, 30, 32, 34, 36}

        user_data["wallet"] -= amount
        winnings = 0

        bet_type = bet_type.lower()

        if bet_type == "red" and number in red_numbers:
            winnings = amount * 2
        elif bet_type == "black" and number not in red_numbers and number != 0:
            winnings = amount * 2
        elif bet_type == "odd" and number % 2 == 1:
            winnings = amount * 2
        elif bet_type == "even" and number % 2 == 0 and number != 0:
            winnings = amount * 2
        elif bet_type.isdigit() and int(bet_type) == number:
            winnings = amount * 35

        user_data["wallet"] += winnings
        update_user_data(ctx.author.id, user_data)

        color_str = "🔴" if number in red_numbers else "⚫" if number != 0 else "🟢"

        embed = discord.Embed(
            title="🎲 Roulette",
            description=f"**Number:** {number} {color_str}\n**Your bet:** {bet_type}\n**Bet amount:** {amount:,} {CURRENCY_NAME}\n**Won:** {winnings:,} {CURRENCY_NAME}",
            color=COLORS["success"] if winnings > 0 else COLORS["error"]
        )

        await ctx.send(embed=embed)

    @commands.command(name="blackjack", aliases=["bj"])
    async def blackjack_prefix(self, ctx, amount: int):
        """Play blackjack (prefix command)"""
        user_data = get_user_data(ctx.author.id)

        if amount < 10 or amount > 1000:
            await ctx.send("❌ Bet amount must be between 10 and 1,000!")
            return

        if user_data.get("wallet", 0) < amount:
            await ctx.send(f"❌ You need {amount:,} {CURRENCY_NAME}!")
            return

        # Simple blackjack simulation for prefix command
        player_score = random.randint(16, 21)
        dealer_score = random.randint(16, 21)
        
        user_data["wallet"] -= amount
        
        if player_score == 21 and dealer_score != 21:
            # Blackjack
            winnings = int(amount * 2.5)
            result = f"🎉 **BLACKJACK!** You win {winnings:,} {CURRENCY_NAME}!"
            color = COLORS["success"]
        elif player_score > dealer_score or dealer_score > 21:
            # Player wins
            winnings = amount * 2
            result = f"🎉 **You win!** {winnings:,} {CURRENCY_NAME}!"
            color = COLORS["success"]
        elif player_score == dealer_score:
            # Push
            winnings = amount
            result = f"🤝 **Push!** Bet returned."
            color = COLORS["warning"]
        else:
            # Dealer wins
            winnings = 0
            result = f"💔 **Dealer wins!** You lose {amount:,} {CURRENCY_NAME}!"
            color = COLORS["error"]

        user_data["wallet"] += winnings
        update_user_data(ctx.author.id, user_data)

        embed = discord.Embed(
            title="🃏 Blackjack",
            description=f"**Your score:** {player_score}\n**Dealer score:** {dealer_score}\n\n{result}",
            color=color
        )

        await ctx.send(embed=embed)

    @commands.command(name="lottery")
    async def lottery_prefix(self, ctx, tickets: int = 1):
        """Buy lottery tickets (prefix command)"""
        user_data = get_user_data(ctx.author.id)

        if tickets < 1 or tickets > 100:
            await ctx.send("❌ You can buy 1-100 tickets at a time!")
            return

        cost = tickets * 10
        if user_data.get("wallet", 0) < cost:
            await ctx.send(f"❌ You need {cost:,} {CURRENCY_NAME}!")
            return

        user_data["wallet"] -= cost
        update_user_data(ctx.author.id, user_data)

        self.lottery_pool += cost
        user_id = str(ctx.author.id)
        self.lottery_tickets[user_id] = self.lottery_tickets.get(user_id, 0) + tickets

        embed = discord.Embed(
            title="🎫 Lottery Tickets",
            description=f"Bought {tickets} tickets for {cost:,} {CURRENCY_NAME}!\n\n**Your tickets:** {self.lottery_tickets[user_id]}\n**Prize pool:** {self.lottery_pool:,} {CURRENCY_NAME}",
            color=COLORS["success"]
        )

        await ctx.send(embed=embed)

async def setup(bot: commands.Bot):
    await bot.add_cog(GamblingCog(bot))