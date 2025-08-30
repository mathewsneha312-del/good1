import discord
from discord import app_commands
from discord.ext import commands
from config import COLORS, CURRENCY_NAME


class HelpView(discord.ui.View):
    """Interactive help menu with dropdown"""
    def __init__(self):
        super().__init__(timeout=300)
        self.add_item(HelpSelect())


class HelpSelect(discord.ui.Select):
    """Dropdown to select command categories"""
    def __init__(self):
        options = [
            discord.SelectOption(label="💰 Basic Economy", description="Balance, daily, work, beg, give, etc."),
            discord.SelectOption(label="🏦 Banking & Finance", description="Deposit, withdraw, loan, stocks, crypto."),
            discord.SelectOption(label="🎰 Gambling", description="Slots, roulette, blackjack, coinflip, lottery."),
            discord.SelectOption(label="🔫 Crime System", description="Rob, crime, jail, bail, blackmarket."),
            discord.SelectOption(label="🎮 Minigames", description="Fishing, hunting, mining, dungeon, race."),
            discord.SelectOption(label="🏪 Shop", description="Shop, buy, inventory, sell, use."),
            discord.SelectOption(label="💳 Debt System", description="Debt, repay, bankruptcy, debtors."),
            discord.SelectOption(label="👥 Social Economy", description="Profile, rank, trade, gift, friends, clan."),
            discord.SelectOption(label="📊 Statistics", description="Message stats, invites."),
            discord.SelectOption(label="🛡️ Moderation", description="Kick, ban, timeout, purge, roles."),
            discord.SelectOption(label="⚙️ Admin Economy", description="Admin economy tools."),
            discord.SelectOption(label="🔧 Utility", description="Ping, eightball, insult, compliment, botinfo."),
        ]
        super().__init__(placeholder="Choose a command category...", options=options, min_values=1, max_values=1)

    async def callback(self, interaction: discord.Interaction):
        category = self.values[0]

        embed = discord.Embed(
            title=f"{category} Commands",
            color=COLORS["info"]
        )

        commands_map = {
            "💰 Basic Economy": [
                "`/balance [user]` – Check balance",
                "`/daily` – Claim daily 500 Roux",
                "`/work` – Work to earn 100-500 Roux",
                "`/beg` – Beg for 10-100 Roux",
                "`/give <user> <amount>` – Give Roux",
                "`/gamble <amount>` – 45% win chance",
                "`/leaderboard` – View richest users",
                "`/cooldowns` – Check cooldowns",
            ],
            "🏦 Banking & Finance": [
                "`/deposit <amount>` – Deposit into bank",
                "`/withdraw <amount>` – Withdraw from bank",
                "`/loan <amount>` – Take a loan with interest",
                "`/bankrepay <amount>` – Repay loan",
                "`/interest` – Earn daily interest",
                "`/bankupgrade` – Upgrade bank storage",
                "`/stocks <amount>` – Invest in stocks",
                "`/crypto <amount>` – Crypto gamble",
                "`/insurance` – Buy protection",
            ],
            "🎰 Gambling": [
                "`/slots <amount>` – Play slots",
                "`/roulette <amount> <bet>` – Roulette game",
                "`/blackjack <amount>` – Blackjack",
                "`/coinflip <amount> <choice>` – Heads/Tails",
                "`/dice <amount> [target]` – Dice game",
                "`/lottery [tickets]` – Buy tickets (10 Roux)",
            ],
            "🔫 Crime System": [
                "`/rob <target>` – Rob another user",
                "`/crime` – Commit a crime",
                "`/jail` – See jailed users",
                "`/bail <target> <amount>` – Pay bail",
                "`/court` – Escape jail early",
                "`/wanted` – Wanted list",
                "`/blackmarket` – Illegal items",
                "`/safebet` – Reduce robbery risk",
            ],
            "🎮 Minigames": [
                "`/fishing` – Fish for items/money",
                "`/hunting` – Hunt animals",
                "`/mining` – Mine for resources",
                "`/farming` – Grow crops",
                "`/dungeon [difficulty]` – Dungeon loot",
                "`/treasure` – Dig for treasure",
                "`/race <bet>` – Racing events",
                "`/casino` – Mini-games in casino",
            ],
            "🏪 Shop": [
                "`/shop` – Browse shop",
                "`/buy <item> [amount]` – Buy item",
                "`/inventory` – Check inventory",
                "`/sell <item> [amount]` – Sell items",
                "`/use <item>` – Use an item",
            ],
            "💳 Debt System": [
                "`/debt` – Check debt",
                "`/debtpay <amount>` – Repay debt",
                "`/bankruptcy` – Declare bankruptcy",
                "`/debtors` – Debt leaderboard",
            ],
            "👥 Social Economy": [
                "`/profile [user]` – View profile",
                "`/rank` – Economy rank",
                "`/achievements` – View achievements",
                "`/trade <user> <offer> <request>` – Trade items",
                "`/gift <user> [amount] [item]` – Gift money/items",
                "`/friends <action> [user]` – Manage friends",
                "`/clan <action> [name]` – Manage clans",
            ],
            "📊 Statistics": [
                "`/messagestats [user]` – Message stats",
                "`/invites [user]` – Invite count",
            ],
            "🛡️ Moderation": [
                "`/kick <member> [reason]` – Kick member",
                "`/ban <member> [reason]` – Ban member",
                "`/timeout <member> <duration>` – Timeout",
                "`/untimeout <member>` – Remove timeout",
                "`/addrole <member> <role>` – Add role",
                "`/removerole <member> <role>` – Remove role",
                "`/unban <user_id>` – Unban user",
                "`/purge <amount>` – Delete messages",
            ],
            "⚙️ Admin Economy": [
                "`/adminpay <user> <amount>` – Give money",
                "`/admintake <user> <amount>` – Take money",
                "`/adminreset <user>` – Reset economy",
                "`/adminstats` – Economy stats",
                "`/allmessagesleaderboard` – Messages leaderboard",
            ],
            "🔧 Utility": [
                "`/ping` – Bot latency",
                "`/secret` – Hidden fun",
                "`/eightball <question>` – Magic 8-ball",
                "`/insult [target]` – Funny insult",
                "`/compliment [target]` – Compliment",
                "`/botinfo` – Bot info",
                "`/help` – This menu",
            ],
        }

        embed.description = "\n".join(commands_map.get(category, []))
        await interaction.response.edit_message(embed=embed, view=self.view)


class HelpCog(commands.Cog):
    """Help command system"""

    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="help", description="Show all available commands")
    async def help_slash(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="📖 Bot Help Menu",
            description="Use the dropdown below to browse commands by category.",
            color=COLORS["info"]
        )
        embed.set_footer(text=f"Currency: {CURRENCY_NAME}")
        await interaction.response.send_message(embed=embed, view=HelpView(), ephemeral=True)


async def setup(bot):
    await bot.add_cog(HelpCog(bot))
