import discord
from discord import app_commands
from discord.ext import commands
import random
from datetime import datetime, timedelta

# === CONFIG ===
CURRENCY_NAME = "💰"

class Crime(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.jail = {}  # {user_id: release_time}
        self.safe_users = {}  # {user_id: expire_time}
        self.wanted = {}  # {user_id: bounty}

    # === UTILS ===
    def is_in_jail(self, user_id: int):
        if user_id in self.jail and datetime.now() < self.jail[user_id]:
            return True
        return False

    def has_safebet(self, user_id: int):
        return user_id in self.safe_users and datetime.now() < self.safe_users[user_id]

    # === ROB COMMAND ===
    async def _rob(self, ctx, target: discord.Member):
        if target.bot or target.id == ctx.author.id:
            return await ctx.send("❌ You can't rob bots or yourself!")

        if self.is_in_jail(ctx.author.id):
            return await ctx.send("🚔 You're in jail and cannot commit crimes!")

        if self.has_safebet(target.id):
            return await ctx.send("🛡️ That user is under protection!")

        success = random.choice([True, False])
        if success:
            stolen = random.randint(100, 1000)
            await ctx.send(f"💸 {ctx.author.mention} robbed {target.mention} and stole {stolen}{CURRENCY_NAME}!")
            self.wanted[ctx.author.id] = random.randint(500, 2000)
        else:
            jail_time = datetime.now() + timedelta(minutes=5)
            self.jail[ctx.author.id] = jail_time
            await ctx.send(f"🚔 {ctx.author.mention} got caught and is jailed for 5 minutes!")

    @commands.command(name="rob")
    async def rob_prefix(self, ctx, target: discord.Member):
        await self._rob(ctx, target)

    @app_commands.command(name="rob", description="Attempt to rob another user")
    async def rob_slash(self, interaction: discord.Interaction, target: discord.Member):
        await self._rob(interaction, target)

    # === SAFEBET ===
    async def _safebet(self, ctx):
        cost = 500
        duration = timedelta(hours=2)

        if self.has_safebet(ctx.author.id):
            return await ctx.send("🛡️ You already have an active safebet!")

        self.safe_users[ctx.author.id] = datetime.now() + duration
        await ctx.send(f"🛡️ {ctx.author.mention} is now protected from robberies for 2 hours (cost {cost}{CURRENCY_NAME})!")

    @commands.command(name="safebet")
    async def safebet_prefix(self, ctx):
        await self._safebet(ctx)

    @app_commands.command(name="safebet", description="Buy protection from robberies for 2h")
    async def safebet_slash(self, interaction: discord.Interaction):
        await self._safebet(interaction)

    # === WANTED LIST ===
    async def _wanted(self, ctx):
        if not self.wanted:
            return await ctx.send("📜 No one is wanted right now!")

        msg = "\n".join([f"<@{uid}> : {bounty}{CURRENCY_NAME}" for uid, bounty in self.wanted.items()])
        await ctx.send(f"📜 **Wanted List**\n{msg}")

    @commands.command(name="wanted")
    async def wanted_prefix(self, ctx):
        await self._wanted(ctx)

    @app_commands.command(name="wanted", description="View wanted criminals")
    async def wanted_slash(self, interaction: discord.Interaction):
        await self._wanted(interaction)


async def setup(bot: commands.Bot):
    await bot.add_cog(Crime(bot))

    # Sync slash commands automatically
    try:
        synced = await bot.tree.sync()
        print(f"✅ Synced {len(synced)} slash commands")
    except Exception as e:
        print(f"❌ Failed to sync slash commands: {e}")
