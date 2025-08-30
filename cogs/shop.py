import discord
from discord import app_commands
from discord.ext import commands
from config import COLORS, CURRENCY_NAME, MAX_INVENTORY_SLOTS
from utils.economy import get_user_data, update_user_data

SHOP_ITEMS = {
    "Laptop": 1000, "Gaming Chair": 750, "Car": 5000, "Motorcycle": 3000,
    "House": 20000, "Mansion": 50000, "Private Jet": 100000, "Smartphone": 1200,
    "Watch": 400, "Bicycle": 800, "Tablet": 1500, "Headphones": 300,
    "Camera": 2500, "Drone": 3500, "Boat": 10000, "TV": 2000,
    "VR Headset": 1800, "Backpack": 250, "Sneakers": 500, "Guitar": 1500,
    "Piano": 10000, "Diamond Ring": 7000
}

ITEM_EFFECTS = {
    "Laptop": "💻 Boosted work productivity! Earn 10% more next work reward.",
    "Gaming Chair": "🪑 Comfortable! Reduces fatigue when working. +50 coins bonus next work.",
    "Car": "🚗 Travel faster! You can now commute without waiting.",
    "Motorcycle": "🏍️ Speedy ride! Saves you time on tasks.",
    "House": "🏠 Cozy home! Unlocks daily bonus +100 coins.",
    "Mansion": "🏰 Luxury living! Unlocks daily bonus +500 coins.",
    "Private Jet": "✈️ Fly anywhere! Gives you instant access to rare events.",
    "Smartphone": "📱 Stay connected! +10 daily messages counted.",
    "Watch": "⌚ Stylish watch! Gives extra luck in gamble +5%.",
    "Bicycle": "🚲 Eco ride! +20 coins bonus on next work.",
    "Tablet": "📱 Portable tablet! +5 daily messages counted.",
    "Headphones": "🎧 Clear sound! +10% chance to double beg reward next time.",
    "Camera": "📸 Capture moments! +50 coins from next chat reward.",
    "Drone": "🛸 Aerial view! +100 coins bonus next work.",
    "Boat": "⛵ Sail smoothly! Unlocks water missions (if implemented).",
    "TV": "📺 Entertainment! +20 daily messages counted.",
    "VR Headset": "🕶️ Immersive world! +1 random inventory item (toy).",
    "Backpack": "🎒 Carry more! +5 max inventory slots temporarily.",
    "Sneakers": "👟 Speed boost! +50 coins bonus on next beg/work.",
    "Guitar": "🎸 Music skill! +100 coins bonus next chat reward.",
    "Piano": "🎹 Masterpiece! +200 coins bonus next chat reward.",
    "Diamond Ring": "💍 Shine bright! Gain respect, no functional effect."
}

class ShopCog(commands.Cog):
    """Shop system commands with item effects"""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="shop", description="Browse the shop")
    async def shop(self, interaction: discord.Interaction):
        pages = []
        items_per_page = 5
        items_list = list(SHOP_ITEMS.items())
        for i in range(0, len(items_list), items_per_page):
            embed = discord.Embed(
                title="🏪 Shop",
                description="Browse the items:",
                color=COLORS.get("purple", discord.Color.purple())
            )
            for item, price in items_list[i:i + items_per_page]:
                embed.add_field(
                    name=f"🛍️ {item}",
                    value=f"{price:,} {CURRENCY_NAME}\n{ITEM_EFFECTS[item]}",
                    inline=False
                )
            pages.append(embed)

        await interaction.response.send_message(embed=pages[0], ephemeral=True, view=ShopPaginator(pages))

    @app_commands.command(name="buy", description="Buy an item from the shop")
    @app_commands.describe(item="Name of the item", amount="Quantity to buy")
    async def buy(self, interaction: discord.Interaction, item: str, amount: int = 1):
        if amount < 1:
            amount = 1

        user_data = get_user_data(interaction.user.id)
        shop_lower = {k.lower(): k for k in SHOP_ITEMS}
        item_name = shop_lower.get(item.lower())

        if not item_name:
            await interaction.response.send_message(f"❌ Item '{item}' not found!", ephemeral=True)
            return

        item_price = SHOP_ITEMS[item_name]
        total_price = item_price * amount

        if sum(user_data.get("inventory", {}).values()) + amount > MAX_INVENTORY_SLOTS:
            await interaction.response.send_message(f"❌ Inventory full! Max {MAX_INVENTORY_SLOTS}.", ephemeral=True)
            return

        if user_data.get("wallet", 0) < total_price:
            await interaction.response.send_message(f"❌ Need {total_price:,} {CURRENCY_NAME}, you have {user_data['wallet']:,}.", ephemeral=True)
            return

        user_data["wallet"] -= total_price
        user_data["inventory"][item_name] = user_data["inventory"].get(item_name, 0) + amount

        update_user_data(interaction.user.id, user_data)
        await interaction.response.send_message(f"🛍️ Bought {amount}x {item_name} for {total_price:,} {CURRENCY_NAME}!")

    @app_commands.command(name="inventory", description="Check your inventory")
    async def inventory(self, interaction: discord.Interaction):
        user_data = get_user_data(interaction.user.id)
        inv = user_data.get("inventory", {})

        if not inv:
            await interaction.response.send_message(f"📦 Your inventory is empty.", ephemeral=True)
            return

        desc = "\n".join([f"{item}: {qty}" for item, qty in inv.items()])
        await interaction.response.send_message(f"📦 Your Inventory:\n{desc}", ephemeral=True)

    @app_commands.command(name="sell", description="Sell an item")
    @app_commands.describe(item="Name of the item", amount="Quantity to sell")
    async def sell(self, interaction: discord.Interaction, item: str, amount: int = 1):
        user_data = get_user_data(interaction.user.id)
        inventory_lower = {k.lower(): k for k in user_data["inventory"]}
        key = inventory_lower.get(item.lower())

        if not key or user_data["inventory"].get(key, 0) < amount:
            await interaction.response.send_message(f"❌ You don't have {amount}x {item}.", ephemeral=True)
            return

        price = SHOP_ITEMS.get(key, 0)
        total_sell = (price // 2) * amount
        user_data["wallet"] += total_sell
        user_data["inventory"][key] -= amount

        if user_data["inventory"][key] == 0:
            del user_data["inventory"][key]

        update_user_data(interaction.user.id, user_data)
        await interaction.response.send_message(f"💰 Sold {amount}x {key} for {total_sell:,} {CURRENCY_NAME}!")

    @app_commands.command(name="use", description="Use an item from your inventory")
    async def use_item(self, interaction: discord.Interaction, item: str):
        """Use an item from inventory"""
        user_data = get_user_data(interaction.user.id)
        inventory = user_data.get("inventory", {})
        
        # Find the item (case insensitive)
        inventory_lower = {k.lower(): k for k in inventory.keys()}
        item_key = inventory_lower.get(item.lower())
        
        if not item_key or inventory.get(item_key, 0) <= 0:
            await interaction.response.send_message(f"❌ You don't have {item} in your inventory!", ephemeral=True)
            return
        
        # Use the item and apply its effect
        embed = discord.Embed(
            title=f"🔧 Used {item_key}!",
            color=COLORS["success"]
        )
        
        effect_applied = False
        
        if item_key == "Laptop":
            user_data["next_work_bonus"] = user_data.get("next_work_bonus", 0) + 0.1  # 10% bonus
            embed.description = "💻 Your laptop boosts work productivity! +10% earnings on next work command."
            effect_applied = True
            
        elif item_key == "Gaming Chair":
            user_data["next_work_bonus_flat"] = user_data.get("next_work_bonus_flat", 0) + 50
            embed.description = "🪑 Comfortable gaming chair! +50 coins bonus on next work."
            effect_applied = True
            
        elif item_key == "Smartphone":
            user_data["daily_messages"] = user_data.get("daily_messages", 0) + 10
            embed.description = "📱 Your smartphone keeps you connected! +10 message count for today."
            effect_applied = True
            
        elif item_key == "Watch":
            user_data["next_gamble_bonus"] = True
            embed.description = "⌚ Stylish watch gives you luck! +5% win chance on next gamble."
            effect_applied = True
            
        elif item_key == "Headphones":
            user_data["next_beg_double"] = True
            embed.description = "🎧 Crystal clear sound! Next beg has 10% chance to double reward."
            effect_applied = True
            
        elif item_key == "VR Headset":
            # Give a random toy item
            toys = ["Toy Car", "Action Figure", "Board Game"]
            toy = random.choice(toys)
            user_data["inventory"][toy] = user_data["inventory"].get(toy, 0) + 1
            embed.description = f"🕶️ VR experience was amazing! You found a {toy} in the virtual world!"
            effect_applied = True
            
        elif item_key == "House":
            user_data["daily_bonus"] = user_data.get("daily_bonus", 0) + 100
            embed.description = "🏠 Cozy house provides comfort! +100 daily bonus unlocked."
            effect_applied = True
            
        elif item_key == "Mansion":
            user_data["daily_bonus"] = user_data.get("daily_bonus", 0) + 500
            embed.description = "🏰 Luxury mansion! +500 daily bonus unlocked."
            effect_applied = True
            
        else:
            # For items without special effects, just show flavor text
            effect_description = ITEM_EFFECTS.get(item_key, "You used the item!")
            embed.description = effect_description
        
        if effect_applied:
            # Only consume the item if it had a real effect
            inventory[item_key] -= 1
            if inventory[item_key] <= 0:
                del inventory[item_key]
            update_user_data(interaction.user.id, user_data)
        else:
            embed.add_field(name="ℹ️ Note", value="This item is decorative and wasn't consumed.", inline=False)
        
        await interaction.response.send_message(embed=embed)

# ---------------- Interactive paginator ----------------
class ShopPaginator(discord.ui.View):
    def __init__(self, pages):
        super().__init__(timeout=None)
        self.pages = pages
        self.current = 0

    @discord.ui.button(label="⬅️", style=discord.ButtonStyle.grey)
    async def prev(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.current = (self.current - 1) % len(self.pages)
        await interaction.response.edit_message(embed=self.pages[self.current])

    @discord.ui.button(label="➡️", style=discord.ButtonStyle.grey)
    async def next(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.current = (self.current + 1) % len(self.pages)
        await interaction.response.edit_message(embed=self.pages[self.current])

async def setup(bot: commands.Bot):
    await bot.add_cog(ShopCog(bot))