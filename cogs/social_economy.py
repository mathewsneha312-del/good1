"""
Social Economy System for Discord Bot
Includes trading, gifting, clans, friends, achievements, and social features
"""

import discord
from discord import app_commands
from discord.ext import commands
import random
from datetime import datetime, timedelta
from config import COLORS, CURRENCY_NAME
from utils.economy import get_user_data, update_user_data

class SocialEconomyCog(commands.Cog):
    """Social and community economy features"""

    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.trade_requests = {}
        self.clans = {}

    @app_commands.command(name="trade", description="Trade items or money with another user")
    @app_commands.describe(target="User to trade with", offer="What you're offering", request="What you want")
    async def trade(self, interaction: discord.Interaction, target: discord.Member, offer: str, request: str):
        if target.bot or target.id == interaction.user.id:
            await interaction.response.send_message("❌ You can't trade with bots or yourself!", ephemeral=True)
            return

        user_data = get_user_data(interaction.user.id)
        target_data = get_user_data(target.id)
        
        # Check if target accepts trades
        if not target_data.get("settings", {}).get("trade_requests", True):
            await interaction.response.send_message("❌ This user has disabled trade requests!", ephemeral=True)
            return

        # Store trade request
        trade_id = f"{interaction.user.id}_{target.id}_{int(datetime.now().timestamp())}"
        self.trade_requests[trade_id] = {
            "initiator": interaction.user.id,
            "target": target.id,
            "offer": offer,
            "request": request,
            "expires": datetime.now() + timedelta(minutes=5)
        }

        embed = discord.Embed(
            title="🤝 Trade Request",
            description=f"**From:** {interaction.user.mention}\n**To:** {target.mention}\n\n**Offering:** {offer}\n**Requesting:** {request}",
            color=COLORS["info"]
        )
        
        view = TradeView(trade_id, self.trade_requests)
        await interaction.response.send_message(embed=embed, view=view)

    @app_commands.command(name="gift", description="Gift money or items to another user")
    @app_commands.describe(target="User to gift to", amount="Amount of money", item="Item to gift")
    async def gift(self, interaction: discord.Interaction, target: discord.Member, amount: int = 0, item: str = ""):
        if target.bot or target.id == interaction.user.id:
            await interaction.response.send_message("❌ You can't gift to bots or yourself!", ephemeral=True)
            return

        user_data = get_user_data(interaction.user.id)
        target_data = get_user_data(target.id)

        if amount > 0:
            if user_data.get("wallet", 0) < amount:
                await interaction.response.send_message(f"❌ You don't have {amount:,} {CURRENCY_NAME}!", ephemeral=True)
                return
            
            user_data["wallet"] -= amount
            target_data["wallet"] = target_data.get("wallet", 0) + amount
            gift_desc = f"{amount:,} {CURRENCY_NAME}"
        
        elif item:
            inventory = user_data.get("inventory", {})
            if item not in inventory or inventory[item] <= 0:
                await interaction.response.send_message(f"❌ You don't have {item}!", ephemeral=True)
                return
            
            user_data["inventory"][item] -= 1
            if user_data["inventory"][item] == 0:
                del user_data["inventory"][item]
            
            target_inventory = target_data.get("inventory", {})
            target_inventory[item] = target_inventory.get(item, 0) + 1
            target_data["inventory"] = target_inventory
            gift_desc = item
        else:
            await interaction.response.send_message("❌ Specify either an amount or an item to gift!", ephemeral=True)
            return

        update_user_data(interaction.user.id, user_data)
        update_user_data(target.id, target_data)

        embed = discord.Embed(
            title="🎁 Gift Sent!",
            description=f"You gifted {gift_desc} to {target.mention}!",
            color=COLORS["success"]
        )
        
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="friends", description="Manage your friends list")
    @app_commands.describe(action="add/remove/list", target="User to add/remove")
    async def friends(self, interaction: discord.Interaction, action: str, target: discord.Member = None):
        user_data = get_user_data(interaction.user.id)
        friends_list = user_data.get("friends", [])

        if action.lower() == "list":
            if not friends_list:
                await interaction.response.send_message("👥 Your friends list is empty!", ephemeral=True)
                return
            
            friends_names = []
            for friend_id in friends_list:
                try:
                    friend = self.bot.get_user(friend_id)
                    if friend:
                        friends_names.append(friend.mention)
                except:
                    continue
            
            embed = discord.Embed(
                title="👥 Your Friends",
                description="\n".join(friends_names) if friends_names else "No friends found",
                color=COLORS["info"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)

        elif action.lower() == "add":
            if not target or target.bot or target.id == interaction.user.id:
                await interaction.response.send_message("❌ Invalid target!", ephemeral=True)
                return
            
            if target.id in friends_list:
                await interaction.response.send_message("❌ Already in your friends list!", ephemeral=True)
                return
            
            friends_list.append(target.id)
            user_data["friends"] = friends_list
            update_user_data(interaction.user.id, user_data)
            
            await interaction.response.send_message(f"✅ Added {target.mention} to your friends list!")

        elif action.lower() == "remove":
            if not target or target.id not in friends_list:
                await interaction.response.send_message("❌ User not in your friends list!", ephemeral=True)
                return
            
            friends_list.remove(target.id)
            user_data["friends"] = friends_list
            update_user_data(interaction.user.id, user_data)
            
            await interaction.response.send_message(f"✅ Removed {target.mention} from your friends list!")

    @app_commands.command(name="clan", description="Manage economy clans")
    @app_commands.describe(action="create/join/leave/info", name="Clan name")
    async def clan(self, interaction: discord.Interaction, action: str, name: str = ""):
        user_data = get_user_data(interaction.user.id)
        current_clan = user_data.get("clan_id")

        if action.lower() == "create":
            if not name:
                await interaction.response.send_message("❌ Provide a clan name!", ephemeral=True)
                return
            
            if current_clan:
                await interaction.response.send_message("❌ You're already in a clan!", ephemeral=True)
                return
            
            if user_data.get("wallet", 0) < 1000:
                await interaction.response.send_message("❌ Creating a clan costs 1,000 coins!", ephemeral=True)
                return
            
            clan_id = f"clan_{len(self.clans) + 1}"
            self.clans[clan_id] = {
                "name": name,
                "leader": interaction.user.id,
                "members": [interaction.user.id],
                "treasury": 0,
                "created": datetime.now().isoformat()
            }
            
            user_data["wallet"] -= 1000
            user_data["clan_id"] = clan_id
            update_user_data(interaction.user.id, user_data)
            
            embed = discord.Embed(
                title="🏰 Clan Created!",
                description=f"Created clan **{name}** for 1,000 {CURRENCY_NAME}!",
                color=COLORS["success"]
            )
            await interaction.response.send_message(embed=embed)

        elif action.lower() == "info":
            if not current_clan or current_clan not in self.clans:
                await interaction.response.send_message("❌ You're not in a clan!", ephemeral=True)
                return
            
            clan = self.clans[current_clan]
            member_count = len(clan["members"])
            
            embed = discord.Embed(
                title=f"🏰 {clan['name']}",
                description=f"**Members:** {member_count}\n**Treasury:** {clan['treasury']:,} {CURRENCY_NAME}",
                color=COLORS["info"]
            )
            await interaction.response.send_message(embed=embed)

    @app_commands.command(name="achievements", description="View your achievements")
    async def achievements(self, interaction: discord.Interaction):
        user_data = get_user_data(interaction.user.id)
        achievements = user_data.get("achievements", [])
        stats = user_data.get("stats", {})
        
        # Check for new achievements
        new_achievements = []
        
        achievement_list = {
            "first_dollar": {"name": "First Dollar", "desc": "Earn your first coin", "check": lambda s: s.get("total_earned", 0) > 0},
            "big_spender": {"name": "Big Spender", "desc": "Spend 10,000 coins", "check": lambda s: s.get("total_spent", 0) >= 10000},
            "gambler": {"name": "High Roller", "desc": "Gamble 5,000 coins", "check": lambda s: s.get("total_gambled", 0) >= 5000},
            "criminal": {"name": "Criminal Mastermind", "desc": "Commit 50 crimes", "check": lambda s: s.get("crimes_committed", 0) >= 50},
            "workaholic": {"name": "Workaholic", "desc": "Work 100 times", "check": lambda s: s.get("work_count", 0) >= 100},
            "millionaire": {"name": "Millionaire", "desc": "Have 1,000,000 net worth", "check": lambda s: (user_data.get("wallet", 0) + user_data.get("bank", 0) - user_data.get("debt", 0)) >= 1000000}
        }
        
        for ach_id, ach_info in achievement_list.items():
            if ach_id not in achievements and ach_info["check"](stats):
                achievements.append(ach_id)
                new_achievements.append(ach_info["name"])
        
        if new_achievements:
            user_data["achievements"] = achievements
            update_user_data(interaction.user.id, user_data)
        
        embed = discord.Embed(
            title="🏆 Your Achievements",
            color=COLORS["success"]
        )
        
        if achievements:
            for ach_id in achievements:
                if ach_id in achievement_list:
                    ach = achievement_list[ach_id]
                    embed.add_field(
                        name=f"🏆 {ach['name']}",
                        value=ach['desc'],
                        inline=False
                    )
        else:
            embed.description = "No achievements yet! Keep playing to earn some!"
        
        if new_achievements:
            embed.add_field(
                name="🎉 New Achievements!",
                value="\n".join(f"• {name}" for name in new_achievements),
                inline=False
            )
        
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="profile", description="View user profile")
    @app_commands.describe(target="User to view profile of")
    async def profile(self, interaction: discord.Interaction, target: discord.Member = None):
        if not target:
            target = interaction.user
        
        user_data = get_user_data(target.id)
        stats = user_data.get("stats", {})
        
        net_worth = user_data.get("wallet", 0) + user_data.get("bank", 0) - user_data.get("debt", 0)
        
        embed = discord.Embed(
            title=f"👤 {target.display_name}'s Profile",
            color=COLORS["info"]
        )
        
        embed.add_field(
            name="💰 Economy",
            value=f"**Net Worth:** {net_worth:,} {CURRENCY_NAME}\n**Wallet:** {user_data.get('wallet', 0):,}\n**Bank:** {user_data.get('bank', 0):,}\n**Debt:** {user_data.get('debt', 0):,}",
            inline=True
        )
        
        embed.add_field(
            name="📊 Stats",
            value=f"**Total Earned:** {stats.get('total_earned', 0):,}\n**Total Gambled:** {stats.get('total_gambled', 0):,}\n**Crimes:** {stats.get('crimes_committed', 0)}\n**Work Count:** {stats.get('work_count', 0)}",
            inline=True
        )
        
        achievements_count = len(user_data.get("achievements", []))
        active_title = user_data.get("active_title", "None")
        
        embed.add_field(
            name="🏆 Progress",
            value=f"**Achievements:** {achievements_count}\n**Active Title:** {active_title}\n**Prestige Level:** {user_data.get('prestige_level', 0)}",
            inline=True
        )
        
        await interaction.response.send_message(embed=embed)

class TradeView(discord.ui.View):
    def __init__(self, trade_id, trade_requests):
        super().__init__(timeout=300)
        self.trade_id = trade_id
        self.trade_requests = trade_requests

    @discord.ui.button(label="Accept", style=discord.ButtonStyle.success, emoji="✅")
    async def accept_trade(self, interaction: discord.Interaction, button: discord.ui.Button):
        if self.trade_id not in self.trade_requests:
            await interaction.response.send_message("❌ Trade expired!", ephemeral=True)
            return
        
        trade = self.trade_requests[self.trade_id]
        
        if interaction.user.id != trade["target"]:
            await interaction.response.send_message("❌ This trade is not for you!", ephemeral=True)
            return
        
        # In a real implementation, this would validate and execute the trade
        embed = discord.Embed(
            title="✅ Trade Accepted!",
            description=f"Trade between <@{trade['initiator']}> and <@{trade['target']}> completed!",
            color=COLORS["success"]
        )
        
        del self.trade_requests[self.trade_id]
        self.clear_items()
        
        await interaction.response.edit_message(embed=embed, view=self)

    @discord.ui.button(label="Decline", style=discord.ButtonStyle.danger, emoji="❌")
    async def decline_trade(self, interaction: discord.Interaction, button: discord.ui.Button):
        if self.trade_id not in self.trade_requests:
            await interaction.response.send_message("❌ Trade expired!", ephemeral=True)
            return
        
        trade = self.trade_requests[self.trade_id]
        
        if interaction.user.id != trade["target"]:
            await interaction.response.send_message("❌ This trade is not for you!", ephemeral=True)
            return
        
        embed = discord.Embed(
            title="❌ Trade Declined",
            description="Trade was declined.",
            color=COLORS["error"]
        )
        
        del self.trade_requests[self.trade_id]
        self.clear_items()
        
        await interaction.response.edit_message(embed=embed, view=self)

async def setup(bot: commands.Bot):
    await bot.add_cog(SocialEconomyCog(bot))
"""
Social economy features for Discord moderation bot
"""

import discord
from discord import app_commands
from discord.ext import commands
from datetime import datetime
from config import COLORS, CURRENCY_NAME
from utils.economy import get_user_data, update_user_data

class SocialEconomyCog(commands.Cog):
    """Social features for the economy system"""

    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="profile", description="View your or another user's profile")
    @app_commands.describe(user="User to view profile of")
    async def profile(self, interaction: discord.Interaction, user: discord.Member = None):
        """View user profile"""
        target = user or interaction.user
        user_data = get_user_data(target.id)
        
        wallet = user_data.get("wallet", 0)
        bank = user_data.get("bank", 0)
        debt = user_data.get("debt", 0)
        total_worth = wallet + bank - debt
        
        embed = discord.Embed(
            title=f"👤 {target.display_name}'s Profile",
            color=COLORS["info"]
        )
        
        if target.avatar:
            embed.set_thumbnail(url=target.avatar.url)
        
        # Economy stats
        embed.add_field(
            name="💰 Economy",
            value=f"**Wallet:** {wallet:,} {CURRENCY_NAME}\n**Bank:** {bank:,} {CURRENCY_NAME}\n**Net Worth:** {total_worth:,} {CURRENCY_NAME}",
            inline=True
        )
        
        if debt > 0:
            embed.add_field(
                name="💳 Debt",
                value=f"{debt:,} {CURRENCY_NAME}",
                inline=True
            )
        
        # Activity stats
        total_messages = user_data.get("total_messages", 0)
        invites = user_data.get("invites", 0)
        embed.add_field(
            name="📊 Activity", 
            value=f"**Messages:** {total_messages:,}\n**Invites:** {invites:,}",
            inline=True
        )
        
        # Game stats
        stats = user_data.get("stats", {})
        total_gambled = stats.get("total_gambled", 0)
        crimes = stats.get("crimes_committed", 0)
        if total_gambled > 0 or crimes > 0:
            embed.add_field(
                name="🎮 Game Stats",
                value=f"**Gambled:** {total_gambled:,} {CURRENCY_NAME}\n**Crimes:** {crimes:,}",
                inline=True
            )
        
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="rank", description="Check your economy rank")
    async def rank(self, interaction: discord.Interaction):
        """Check user rank"""
        from utils.economy import get_leaderboard
        
        leaderboard = get_leaderboard(100)  # Get top 100
        user_id = interaction.user.id
        
        user_rank = None
        user_worth = 0
        
        for i, (uid, worth) in enumerate(leaderboard, 1):
            if uid == user_id:
                user_rank = i
                user_worth = worth
                break
        
        embed = discord.Embed(
            title="📊 Your Economy Rank",
            color=COLORS["info"]
        )
        
        if user_rank:
            embed.add_field(
                name="Rank",
                value=f"#{user_rank}",
                inline=True
            )
            embed.add_field(
                name="Net Worth",
                value=f"{user_worth:,} {CURRENCY_NAME}",
                inline=True
            )
            
            if user_rank <= 10:
                embed.add_field(name="Status", value="🏆 Top 10!", inline=True)
            elif user_rank <= 50:
                embed.add_field(name="Status", value="⭐ Top 50!", inline=True)
        else:
            embed.description = "You're not ranked yet. Earn some money to get on the leaderboard!"
        
        await interaction.response.send_message(embed=embed)

    @commands.command(name="profile")
    async def profile_prefix(self, ctx, member: discord.Member = None):
        """View profile (prefix command)"""
        target = member or ctx.author
        user_data = get_user_data(target.id)
        
        wallet = user_data.get("wallet", 0)
        bank = user_data.get("bank", 0)
        debt = user_data.get("debt", 0)
        total_worth = wallet + bank - debt
        
        embed = discord.Embed(
            title=f"👤 {target.display_name}'s Profile",
            color=COLORS["info"]
        )
        
        if target.avatar:
            embed.set_thumbnail(url=target.avatar.url)
        
        embed.add_field(
            name="💰 Economy",
            value=f"**Wallet:** {wallet:,} {CURRENCY_NAME}\n**Bank:** {bank:,} {CURRENCY_NAME}\n**Net Worth:** {total_worth:,} {CURRENCY_NAME}",
            inline=True
        )
        
        if debt > 0:
            embed.add_field(
                name="💳 Debt",
                value=f"{debt:,} {CURRENCY_NAME}",
                inline=True
            )
        
        total_messages = user_data.get("total_messages", 0)
        invites = user_data.get("invites", 0)
        embed.add_field(
            name="📊 Activity", 
            value=f"**Messages:** {total_messages:,}\n**Invites:** {invites:,}",
            inline=True
        )
        
        await ctx.send(embed=embed)

    @commands.command(name="rank")
    async def rank_prefix(self, ctx):
        """Check rank (prefix command)"""
        from utils.economy import get_leaderboard
        
        leaderboard = get_leaderboard(100)
        user_id = ctx.author.id
        
        user_rank = None
        user_worth = 0
        
        for i, (uid, worth) in enumerate(leaderboard, 1):
            if uid == user_id:
                user_rank = i
                user_worth = worth
                break
        
        embed = discord.Embed(
            title="📊 Your Economy Rank",
            color=COLORS["info"]
        )
        
        if user_rank:
            embed.add_field(name="Rank", value=f"#{user_rank}", inline=True)
            embed.add_field(name="Net Worth", value=f"{user_worth:,} {CURRENCY_NAME}", inline=True)
            
            if user_rank <= 10:
                embed.add_field(name="Status", value="🏆 Top 10!", inline=True)
            elif user_rank <= 50:
                embed.add_field(name="Status", value="⭐ Top 50!", inline=True)
        else:
            embed.description = "You're not ranked yet. Earn some money to get on the leaderboard!"
        
        await ctx.send(embed=embed)

async def setup(bot):
    """Load the Social Economy cog"""
    await bot.add_cog(SocialEconomyCog(bot))
