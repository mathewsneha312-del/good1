"""
Minigames and Activities System for Discord Economy Bot
Includes fishing, hunting, farming, mining, dungeons, and more
"""

import discord
from discord import app_commands
from discord.ext import commands
import random
from datetime import datetime, timedelta
from config import COLORS, CURRENCY_NAME
from utils.economy import get_user_data, update_user_data

# Helper functions for cooldowns
def check_cooldown(last_action_time, cooldown_seconds):
    if not last_action_time:
        return True
    last_time = datetime.fromisoformat(last_action_time)
    return (datetime.now() - last_time).total_seconds() >= cooldown_seconds

def get_cooldown_remaining(last_action_time, cooldown_seconds):
    if not last_action_time:
        return "0 minutes"
    last_time = datetime.fromisoformat(last_action_time)
    elapsed = (datetime.now() - last_time).total_seconds()
    remaining = cooldown_seconds - elapsed
    if remaining <= 0:
        return "0 minutes"
    minutes = int(remaining // 60)
    seconds = int(remaining % 60)
    return f"{minutes}m {seconds}s"


class MinigamesCog(commands.Cog):
    """Minigames and activity commands"""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="fishing", description="Go fishing for money and items")
    async def fishing(self, interaction: discord.Interaction):
        user_data = get_user_data(interaction.user.id)

        # Check cooldown
        if not check_cooldown(user_data.get("last_fishing"), 900): # 15 minutes
            remaining = get_cooldown_remaining(user_data.get("last_fishing"), 900)
            await interaction.response.send_message(f"🎣 Fishing cooldown: {remaining} remaining!", ephemeral=True)
            return

        catches = [
            {"name": "Old Boot", "value": 5, "rarity": 30},
            {"name": "Small Fish", "value": 25, "rarity": 25},
            {"name": "Medium Fish", "value": 50, "rarity": 20},
            {"name": "Large Fish", "value": 100, "rarity": 15},
            {"name": "Rare Fish", "value": 200, "rarity": 8},
            {"name": "Treasure Chest", "value": 500, "rarity": 2}
        ]

        # Select catch based on rarity
        total_rarity = sum(catch["rarity"] for catch in catches)
        rand = random.randint(1, total_rarity)
        current = 0

        for catch in catches:
            current += catch["rarity"]
            if rand <= current:
                selected_catch = catch
                break

        user_data["wallet"] = user_data.get("wallet", 0) + selected_catch["value"]
        user_data["last_fishing"] = datetime.now().isoformat()

        # Add to inventory if special item
        if selected_catch["name"] == "Treasure Chest":
            inventory = user_data.get("inventory", {})
            inventory["Treasure Chest"] = inventory.get("Treasure Chest", 0) + 1
            user_data["inventory"] = inventory

        update_user_data(interaction.user.id, user_data)

        embed = discord.Embed(
            title="🎣 Fishing Results",
            description=f"You caught a **{selected_catch['name']}**!\n\n💰 Earned: {selected_catch['value']:,} {CURRENCY_NAME}",
            color=COLORS["success"] if selected_catch["value"] > 50 else COLORS["info"]
        )

        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="hunting", description="Hunt animals for rewards")
    async def hunting(self, interaction: discord.Interaction):
        user_data = get_user_data(interaction.user.id)

        # Check cooldown
        if not check_cooldown(user_data.get("last_hunting"), 1200):  # 20 minutes
            remaining = get_cooldown_remaining(user_data.get("last_hunting"), 1200)
            await interaction.response.send_message(f"🏹 Hunting cooldown: {remaining} remaining!", ephemeral=True)
            return

        animals = [
            {"name": "Rabbit", "reward": 30, "success": 0.8},
            {"name": "Deer", "reward": 80, "success": 0.6},
            {"name": "Wild Boar", "reward": 150, "success": 0.4},
            {"name": "Bear", "reward": 300, "success": 0.2},
            {"name": "Dragon", "reward": 1000, "success": 0.05}
        ]

        animal = random.choice(animals)
        success = random.random() < animal["success"]

        user_data["last_hunting"] = datetime.now().isoformat()

        if success:
            user_data["wallet"] = user_data.get("wallet", 0) + animal["reward"]

            embed = discord.Embed(
                title="🏹 Successful Hunt!",
                description=f"You successfully hunted a **{animal['name']}**!\n\n💰 Earned: {animal['reward']:,} {CURRENCY_NAME}",
                color=COLORS["success"]
            )
        else:
            embed = discord.Embed(
                title="🏹 Hunt Failed",
                description=f"The **{animal['name']}** escaped! Better luck next time.",
                color=COLORS["error"]
            )

        update_user_data(interaction.user.id, user_data)
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="mining", description="Mine for valuable resources")
    async def mining(self, interaction: discord.Interaction):
        user_data = get_user_data(interaction.user.id)

        # Check cooldown
        if not check_cooldown(user_data.get("last_mining"), 1800):  # 30 minutes
            remaining = get_cooldown_remaining(user_data.get("last_mining"), 1800)
            await interaction.response.send_message(f"⛏️ Mining cooldown: {remaining} remaining!", ephemeral=True)
            return

        resources = [
            {"name": "Coal", "value": 20, "weight": 40},
            {"name": "Iron", "value": 50, "weight": 30},
            {"name": "Gold", "value": 100, "weight": 20},
            {"name": "Diamond", "value": 300, "weight": 8},
            {"name": "Emerald", "value": 500, "weight": 2}
        ]

        # Mine 3-5 resources
        num_resources = random.randint(3, 5)
        total_value = 0
        found_resources = {}

        for _ in range(num_resources):
            resource = random.choices(resources, weights=[r["weight"] for r in resources])[0]
            found_resources[resource["name"]] = found_resources.get(resource["name"], 0) + 1
            total_value += resource["value"]

        user_data["wallet"] = user_data.get("wallet", 0) + total_value
        user_data["last_mining"] = datetime.now().isoformat()

        # Add resources to inventory
        inventory = user_data.get("inventory", {})
        for resource, count in found_resources.items():
            inventory[resource] = inventory.get(resource, 0) + count
        user_data["inventory"] = inventory

        update_user_data(interaction.user.id, user_data)

        resources_text = "\n".join([f"• {count}x {resource}" for resource, count in found_resources.items()])

        embed = discord.Embed(
            title="⛏️ Mining Results",
            description=f"**Resources Found:**\n{resources_text}\n\n💰 Total Value: {total_value:,} {CURRENCY_NAME}",
            color=COLORS["success"]
        )

        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="farming", description="Grow crops for money")
    async def farming(self, interaction: discord.Interaction):
        user_data = get_user_data(interaction.user.id)

        # Check if user has crops growing
        farm_data = user_data.get("farm", {})
        planted_time = farm_data.get("planted_time")

        if planted_time:
            plant_time = datetime.fromisoformat(planted_time)
            grow_time = timedelta(hours=2)  # 2 hours to grow

            if datetime.now() >= plant_time + grow_time:
                # Harvest ready
                crop_type = farm_data.get("crop_type", "Wheat")
                crop_values = {"Wheat": 50, "Corn": 80, "Tomatoes": 120, "Strawberries": 200}
                harvest_value = crop_values.get(crop_type, 50) * random.randint(3, 8)

                user_data["wallet"] = user_data.get("wallet", 0) + harvest_value
                user_data["farm"] = {}  # Clear farm

                embed = discord.Embed(
                    title="🌾 Harvest Ready!",
                    description=f"Your **{crop_type}** are ready!\n\n💰 Harvested: {harvest_value:,} {CURRENCY_NAME}",
                    color=COLORS["success"]
                )
            else:
                remaining_seconds = (plant_time + grow_time - datetime.now()).total_seconds()
                hours = int(remaining_seconds // 3600)
                minutes = int((remaining_seconds % 3600) // 60)

                embed = discord.Embed(
                    title="🌱 Crops Growing",
                    description=f"Your **{farm_data.get('crop_type', 'crops')}** are still growing!\n\nTime remaining: {hours}h {minutes}m",
                    color=COLORS["info"]
                )
        else:
            # Plant new crops
            crops = ["Wheat", "Corn", "Tomatoes", "Strawberries"]
            crop_costs = {"Wheat": 25, "Corn": 40, "Tomatoes": 60, "Strawberries": 100}

            view = FarmingView(crops, crop_costs, user_data, interaction.user.id)

            embed = discord.Embed(
                title="🌾 Choose Crops to Plant",
                description="Select what you want to plant:",
                color=COLORS["info"]
            )

            for crop in crops:
                embed.add_field(
                    name=f"🌱 {crop}",
                    value=f"Cost: {crop_costs[crop]} {CURRENCY_NAME}\nGrow time: 2 hours",
                    inline=True
                )

        update_user_data(interaction.user.id, user_data)

        if planted_time and datetime.now() < datetime.fromisoformat(planted_time) + timedelta(hours=2):
            await interaction.response.send_message(embed=embed)
        else:
            await interaction.response.send_message(embed=embed, view=view if not planted_time else None)

   

    @app_commands.command(name="treasure", description="Dig for buried treasure")
    async def treasure(self, interaction: discord.Interaction):
        user_data = get_user_data(interaction.user.id)

        # Check cooldown
        if not check_cooldown(user_data.get("last_treasure"), 600):  # 10 minutes
            remaining = get_cooldown_remaining(user_data.get("last_treasure"), 600)
            await interaction.response.send_message(f"🏴‍☠️ Treasure hunting cooldown: {remaining} remaining!", ephemeral=True)
            return

        # Random treasure hunt
        outcomes = [
            {"desc": "Found nothing but dirt", "reward": 0, "chance": 40},
            {"desc": "Found some old coins", "reward": 25, "chance": 30},
            {"desc": "Discovered a small treasure", "reward": 100, "chance": 20},
            {"desc": "Unearthed a valuable artifact", "reward": 300, "chance": 8},
            {"desc": "JACKPOT! Found pirate treasure!", "reward": 1000, "chance": 2}
        ]

        rand = random.randint(1, 100)
        current = 0

        for outcome in outcomes:
            current += outcome["chance"]
            if rand <= current:
                selected = outcome
                break

        user_data["wallet"] = user_data.get("wallet", 0) + selected["reward"]
        user_data["last_treasure"] = datetime.now().isoformat()
        update_user_data(interaction.user.id, user_data)

        embed = discord.Embed(
            title="🏴‍☠️ Treasure Hunt",
            description=f"{selected['desc']}\n\n💰 Found: {selected['reward']:,} {CURRENCY_NAME}",
            color=COLORS["success"] if selected["reward"] > 0 else COLORS["info"]
        )

        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="race", description="Participate in racing events")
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

        import asyncio
        await asyncio.sleep(3)  # Simulate race time
        await interaction.followup.send(embed=embed)

    

    @discord.ui.button(label="Wheat", style=discord.ButtonStyle.secondary, emoji="🌾")
    async def plant_wheat(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.plant_crop(interaction, "Wheat")

    @discord.ui.button(label="Corn", style=discord.ButtonStyle.secondary, emoji="🌽")
    async def plant_corn(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.plant_crop(interaction, "Corn")

    @discord.ui.button(label="Tomatoes", style=discord.ButtonStyle.secondary, emoji="🍅")
    async def plant_tomatoes(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.plant_crop(interaction, "Tomatoes")

    @discord.ui.button(label="Strawberries", style=discord.ButtonStyle.secondary, emoji="🍓")
    async def plant_strawberries(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.plant_crop(interaction, "Strawberries")

    async def plant_crop(self, interaction: discord.Interaction, crop_type: str):
        cost = self.crop_costs[crop_type]

        if self.user_data.get("wallet", 0) < cost:
            await interaction.response.send_message(f"❌ You need {cost:,} {CURRENCY_NAME} to plant {crop_type}!", ephemeral=True)
            return

        self.user_data["wallet"] -= cost
        self.user_data["farm"] = {
            "crop_type": crop_type,
            "planted_time": datetime.now().isoformat()
        }

        from utils.economy import update_user_data
        update_user_data(self.user_id, self.user_data)

        embed = discord.Embed(
            title="🌱 Crops Planted!",
            description=f"Planted **{crop_type}** for {cost:,} {CURRENCY_NAME}!\n\nCome back in 2 hours to harvest!",
            color=COLORS["success"]
        )

        self.clear_items()
        await interaction.response.edit_message(embed=embed, view=self)

class DungeonView(discord.ui.View):
    def __init__(self, user_data, user_id):
        super().__init__(timeout=60)
        self.user_data = user_data
        self.user_id = user_id

    @discord.ui.button(label="Left Path", style=discord.ButtonStyle.danger, emoji="⬅️")
    async def left_path(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.explore_dungeon(interaction, "left")

    @discord.ui.button(label="Right Path", style=discord.ButtonStyle.primary, emoji="➡️")
    async def right_path(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.explore_dungeon(interaction, "right")

    async def explore_dungeon(self, interaction: discord.Interaction, path: str):
        # Set cooldown
        self.user_data["last_dungeon"] = datetime.now().isoformat()

        # Different outcomes based on path
        if path == "left":
            # Riskier path - higher rewards but higher chance of failure
            success = random.random() < 0.4  # 40% success rate
            if success:
                reward = random.randint(300, 800)
                self.user_data["wallet"] = self.user_data.get("wallet", 0) + reward

                # Chance for rare item
                if random.random() < 0.3:
                    rare_items = ["Ancient Artifact", "Magic Sword", "Dragon Scale"]
                    item = random.choice(rare_items)
                    inventory = self.user_data.get("inventory", {})
                    inventory[item] = inventory.get(item, 0) + 1
                    self.user_data["inventory"] = inventory
                    item_text = f"\n\n✨ Found a rare {item}!"
                else:
                    item_text = ""

                embed = discord.Embed(
                    title="🏰 Dungeon Success!",
                    description=f"You braved the dangerous left path and found treasure!{item_text}\n\n💰 Reward: {reward:,} {CURRENCY_NAME}",
                    color=COLORS["success"]
                )
            else:
                penalty = random.randint(100, 300)
                self.user_data["wallet"] = max(0, self.user_data.get("wallet", 0) - penalty)

                embed = discord.Embed(
                    title="🏰 Dungeon Failure!",
                    description=f"The left path was too dangerous! You encountered monsters and lost {penalty:,} {CURRENCY_NAME} escaping.",
                    color=COLORS["error"]
                )
        else:
            # Safer path - lower rewards but higher success rate
            success = random.random() < 0.8  # 80% success rate
            if success:
                reward = random.randint(100, 400)
                self.user_data["wallet"] = self.user_data.get("wallet", 0) + reward

                embed = discord.Embed(
                    title="🏰 Dungeon Success!",
                    description=f"The right path was safe and rewarding!\n\n💰 Reward: {reward:,} {CURRENCY_NAME}",
                    color=COLORS["success"]
                )
            else:
                penalty = random.randint(50, 150)
                self.user_data["wallet"] = max(0, self.user_data.get("wallet", 0) - penalty)

                embed = discord.Embed(
                    title="🏰 Dungeon Failure!",
                    description=f"Even the right path had some dangers! You lost {penalty:,} {CURRENCY_NAME} to a trap.",
                    color=COLORS["error"]
                )

        update_user_data(self.user_id, self.user_data)
        self.clear_items()
        await interaction.response.edit_message(embed=embed, view=self)

class RaceView(discord.ui.View):
    def __init__(self, user_data, user_id):
        super().__init__(timeout=60)
        self.user_data = user_data
        self.user_id = user_id

    @discord.ui.button(label="Aggressive", style=discord.ButtonStyle.danger, emoji="🔥")
    async def aggressive(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.race_strategy(interaction, "aggressive")

    @discord.ui.button(label="Balanced", style=discord.ButtonStyle.primary, emoji="⚖️")
    async def balanced(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.race_strategy(interaction, "balanced")

    @discord.ui.button(label="Conservative", style=discord.ButtonStyle.success, emoji="🛡️")
    async def conservative(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.race_strategy(interaction, "conservative")

    async def race_strategy(self, interaction: discord.Interaction, strategy: str):
        # Set cooldown
        self.user_data["last_race"] = datetime.now().isoformat()

        # Race outcome based on strategy
        strategies = {
            "aggressive": {"win_chance": 0.3, "win_multiplier": 3.0, "crash_chance": 0.4},
            "balanced": {"win_chance": 0.6, "win_multiplier": 1.5, "crash_chance": 0.1},
            "conservative": {"win_chance": 0.8, "win_multiplier": 1.0, "crash_chance": 0.05}
        }

        strat = strategies[strategy]
        entry_fee = 100
        self.user_data["wallet"] = self.user_data.get("wallet", 0) - entry_fee

        # Check for crash
        if random.random() < strat["crash_chance"]:
            # Crashed during race
            damage_cost = random.randint(50, 200)
            self.user_data["wallet"] = max(0, self.user_data.get("wallet", 0) - damage_cost)

            embed = discord.Embed(
                title="🏎️ Race Crash!",
                description=f"Your {strategy} strategy caused a crash! You paid {damage_cost:,} {CURRENCY_NAME} for repairs.",
                color=COLORS["error"]
            )
        else:
            # Race completed
            if random.random() < strat["win_chance"]:
                # Won the race
                prize = int(entry_fee * strat["win_multiplier"])
                self.user_data["wallet"] = self.user_data.get("wallet", 0) + prize

                positions = ["1st", "2nd", "3rd"]
                position = random.choice(positions)

                embed = discord.Embed(
                    title="🏎️ Race Victory!",
                    description=f"Your {strategy} strategy paid off! You finished {position} place!\n\n💰 Prize: {prize:,} {CURRENCY_NAME}",
                    color=COLORS["success"]
                )
            else:
                # Lost the race
                positions = ["4th", "5th", "6th", "7th", "8th"]
                position = random.choice(positions)

                embed = discord.Embed(
                    title="🏎️ Race Completed",
                    description=f"Your {strategy} strategy wasn't enough today. You finished {position} place.",
                    color=COLORS["warning"]
                )

        update_user_data(self.user_id, self.user_data)
        self.clear_items()
        await interaction.response.edit_message(embed=embed, view=self)

class CasinoView(discord.ui.View):
    def __init__(self, user_data, user_id):
        super().__init__(timeout=60)
        self.user_data = user_data
        self.user_id = user_id

    @discord.ui.button(label="Slot Machine", style=discord.ButtonStyle.primary, emoji="🎰")
    async def slots(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.play_slots(interaction)

    @discord.ui.button(label="Blackjack", style=discord.ButtonStyle.success, emoji="🃏")
    async def blackjack(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.play_blackjack(interaction)

    @discord.ui.button(label="Roulette", style=discord.ButtonStyle.danger, emoji="🎲")
    async def roulette(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.play_roulette(interaction)

    async def play_slots(self, interaction: discord.Interaction):
        # Set cooldown
        self.user_data["last_casino"] = datetime.now().isoformat()

        # Slot machine logic
        bet = 50
        if self.user_data.get("wallet", 0) < bet:
            await interaction.response.send_message("❌ You don't have enough money to play slots!", ephemeral=True)
            return

        self.user_data["wallet"] -= bet

        # Generate slot result
        symbols = ["🍒", "🍋", "🍊", "🍇", "🍉", "7️⃣", "💎"]
        result = [random.choice(symbols) for _ in range(3)]

        # Check for win
        if result[0] == result[1] == result[2]:
            # Jackpot!
            win_amount = bet * 10
            self.user_data["wallet"] += win_amount
            win_text = f"JACKPOT! 🎉 You won {win_amount:,} {CURRENCY_NAME}!"
            color = COLORS["success"]
        elif result[0] == result[1] or result[1] == result[2] or result[0] == result[2]:
            # Small win
            win_amount = bet * 2
            self.user_data["wallet"] += win_amount
            win_text = f"Small win! You won {win_amount:,} {CURRENCY_NAME}!"
            color = COLORS["warning"]
        else:
            # Loss
            win_text = "No win this time. Try again!"
            color = COLORS["error"]

        embed = discord.Embed(
            title="🎰 Slot Machine",
            description=f"**{result[0]} {result[1]} {result[2]}**\n\n{win_text}",
            color=color
        )

        update_user_data(self.user_id, self.user_data)
        self.clear_items()
        await interaction.response.edit_message(embed=embed, view=self)

    async def play_blackjack(self, interaction: discord.Interaction):
        # For simplicity, we'll simulate a blackjack game
        self.user_data["last_casino"] = datetime.now().isoformat()

        bet = 100
        if self.user_data.get("wallet", 0) < bet:
            await interaction.response.send_message("❌ You don't have enough money to play blackjack!", ephemeral=True)
            return

        self.user_data["wallet"] -= bet

        # Simulate blackjack outcome
        outcomes = [
            {"result": "win", "multiplier": 2.0, "chance": 0.4},
            {"result": "push", "multiplier": 1.0, "chance": 0.1},
            {"result": "loss", "multiplier": 0.0, "chance": 0.5}
        ]

        outcome = random.choices(outcomes, weights=[o["chance"] for o in outcomes])[0]
        win_amount = int(bet * outcome["multiplier"])
        self.user_data["wallet"] += win_amount

        if outcome["result"] == "win":
            result_text = f"You won {win_amount:,} {CURRENCY_NAME}!"
            color = COLORS["success"]
        elif outcome["result"] == "push":
            result_text = "It's a push! You get your bet back."
            color = COLORS["warning"]
        else:
            result_text = "You lost the hand."
            color = COLORS["error"]

        embed = discord.Embed(
            title="🃏 Blackjack",
            description=f"**Dealer shows: 10❤️\nYour hand: 20 (A♦️ + 9♠️)**\n\n{result_text}",
            color=color
        )

        update_user_data(self.user_id, self.user_data)
        self.clear_items()
        await interaction.response.edit_message(embed=embed, view=self)

    async def play_roulette(self, interaction: discord.Interaction):
        # For simplicity, we'll simulate a roulette spin
        self.user_data["last_casino"] = datetime.now().isoformat()

        bet = 75
        if self.user_data.get("wallet", 0) < bet:
            await interaction.response.send_message("❌ You don't have enough money to play roulette!", ephemeral=True)
            return

        self.user_data["wallet"] -= bet

        # Simulate roulette
        number = random.randint(0, 36)
        is_red = number in [1, 3, 5, 7, 9, 12, 14, 16, 18, 19, 21, 23, 25, 27, 30, 32, 34, 36]

        # Let's assume player bet on red
        if is_red and number != 0:
            win_amount = bet * 2
            self.user_data["wallet"] += win_amount
            result_text = f"Red wins! You won {win_amount:,} {CURRENCY_NAME}!"
            color = COLORS["success"]
        else:
            result_text = f"The ball lands on {number} ({'red' if is_red else 'black' if number != 0 else 'green'}). You lost."
            color = COLORS["error"]

        embed = discord.Embed(
            title="🎲 Roulette",
            description=f"**The ball lands on... {number}!**\n\n{result_text}",
            color=color
        )

        update_user_data(self.user_id, self.user_data)
        self.clear_items()
        await interaction.response.edit_message(embed=embed, view=self)

async def setup(bot: commands.Bot):
    """Load the Minigames cog"""
    await bot.add_cog(MinigamesCog(bot))