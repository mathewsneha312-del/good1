"""
Basic commands cog for the Discord moderation bot
"""

import discord
from discord import app_commands
from discord.ext import commands
import random
from config import COLORS, EIGHTBALL_RESPONSES, INSULT_RESPONSES, COMPLIMENT_RESPONSES


class BasicCommands(commands.Cog):
    """Basic utility and fun commands"""

    def __init__(self, bot):
        self.bot = bot

    # ==============================
    # Slash Commands
    # ==============================
    @app_commands.command(name="ping", description="Check if bot is alive.")
    async def ping(self, interaction: discord.Interaction):
        latency = round(self.bot.latency * 1000)
        embed = discord.Embed(
            title="🏓 Pong!",
            description=f"Bot latency: {latency}ms",
            color=COLORS["success"]
        )
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="secret", description="Got bored....")
    async def secret(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="Ya I had nothing to do hehehe",
            description="Look behind you 👀",
            color=COLORS["success"]
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="eightball", description="Ask the magic 8-ball a question.")
    @app_commands.describe(question="The question you want to ask")
    async def eightball(self, interaction: discord.Interaction, question: str):
        if len(question.strip()) == 0:
            embed = discord.Embed(
                title="❌ Invalid Question",
                description="Please provide a valid question!",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        answer = random.choice(EIGHTBALL_RESPONSES)
        embed = discord.Embed(
            title="🎱 Magic 8-Ball",
            description=f"**Question:** {question}\n**Answer:** {answer}",
            color=COLORS["purple"]
        )
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="insult", description="Get a random insult.")
    @app_commands.describe(target="Optional user to insult")
    async def insult(self, interaction: discord.Interaction, target: discord.Member = None):
        insult = random.choice(INSULT_RESPONSES)

        if target:
            if target.id == interaction.user.id:
                embed = discord.Embed(
                    title="🤔 Self-Insult",
                    description="Why would you want to insult yourself? Here's a compliment instead!",
                    color=COLORS["info"]
                )
                embed.add_field(
                    name="💝 Compliment",
                    value=random.choice(COMPLIMENT_RESPONSES),
                    inline=False
                )
            elif target.id == self.bot.user.id:
                embed = discord.Embed(
                    title="🤖 Bot Defense",
                    description="Hey! I'm just trying to help here! 😢",
                    color=COLORS["warning"]
                )
            else:
                embed = discord.Embed(
                    title="💥 Insult Delivered",
                    description=f"{target.mention}, {insult}",
                    color=COLORS["error"]
                )
        else:
            embed = discord.Embed(
                title="💥 Random Insult",
                description=insult,
                color=COLORS["error"]
            )

        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="compliment", description="Get a random compliment.")
    @app_commands.describe(target="Optional user to compliment")
    async def compliment(self, interaction: discord.Interaction, target: discord.Member = None):
        compliment = random.choice(COMPLIMENT_RESPONSES)

        if target:
            embed = discord.Embed(
                title="💝 Compliment Delivered",
                description=f"{target.mention}, {compliment}",
                color=COLORS["success"]
            )
        else:
            embed = discord.Embed(
                title="💝 Random Compliment",
                description=compliment,
                color=COLORS["success"]
            )

        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="botinfo", description="Get information about the bot.")
    async def botinfo(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="🤖 Bot Information",
            color=COLORS["info"]
        )

        embed.add_field(
            name="📊 Statistics",
            value=f"Servers: {len(self.bot.guilds)}\nUsers: {sum(g.member_count for g in self.bot.guilds)}\nLatency: {round(self.bot.latency * 1000)}ms",
            inline=True
        )

        embed.add_field(
            name="⚙️ Version",
            value=f"Discord.py: {discord.__version__}\nPython: 3.8+",
            inline=True
        )

        embed.add_field(
            name="🔧 Features",
            value="• Moderation Commands\n• URL Whitelist Filter\n• Comprehensive Logging\n• Role Management",
            inline=False
        )

        if self.bot.user.avatar:
            embed.set_thumbnail(url=self.bot.user.avatar.url)
        else:
            embed.set_thumbnail(url=self.bot.user.default_avatar.url)

        await interaction.response.send_message(embed=embed)

    # ==============================
    # Prefix Commands
    # ==============================
    @commands.command(name="ping")
    async def ping_prefix(self, ctx):
        latency = round(self.bot.latency * 1000)
        embed = discord.Embed(
            title="🏓 Pong!",
            description=f"Bot latency: {latency}ms",
            color=COLORS["success"]
        )
        await ctx.send(embed=embed)

    @commands.command(name="secret")
    async def secret_prefix(self, ctx):
        embed = discord.Embed(
            title="Ya I had nothing to do hehehe",
            description="Look behind you 👀",
            color=COLORS["success"]
        )
        await ctx.send(embed=embed)

    @commands.command(name="eightball", aliases=["8ball"])
    async def eightball_prefix(self, ctx, *, question: str):
        if len(question.strip()) == 0:
            await ctx.send("❌ Please provide a valid question!")
            return
        answer = random.choice(EIGHTBALL_RESPONSES)
        embed = discord.Embed(
            title="🎱 Magic 8-Ball",
            description=f"**Question:** {question}\n**Answer:** {answer}",
            color=COLORS["purple"]
        )
        await ctx.send(embed=embed)

    @commands.command(name="insult")
    async def insult_prefix(self, ctx, target: discord.Member = None):
        insult = random.choice(INSULT_RESPONSES)

        if target:
            if target.id == ctx.author.id:
                embed = discord.Embed(
                    title="🤔 Self-Insult",
                    description="Why insult yourself? Here's a compliment instead!",
                    color=COLORS["info"]
                )
                embed.add_field(
                    name="💝 Compliment",
                    value=random.choice(COMPLIMENT_RESPONSES),
                    inline=False
                )
            elif target.id == self.bot.user.id:
                embed = discord.Embed(
                    title="🤖 Bot Defense",
                    description="Hey! I'm just trying to help here! 😢",
                    color=COLORS["warning"]
                )
            else:
                embed = discord.Embed(
                    title="💥 Insult Delivered",
                    description=f"{target.mention}, {insult}",
                    color=COLORS["error"]
                )
        else:
            embed = discord.Embed(
                title="💥 Random Insult",
                description=insult,
                color=COLORS["error"]
            )
        await ctx.send(embed=embed)

    @commands.command(name="compliment")
    async def compliment_prefix(self, ctx, target: discord.Member = None):
        compliment = random.choice(COMPLIMENT_RESPONSES)
        if target:
            embed = discord.Embed(
                title="💝 Compliment Delivered",
                description=f"{target.mention}, {compliment}",
                color=COLORS["success"]
            )
        else:
            embed = discord.Embed(
                title="💝 Random Compliment",
                description=compliment,
                color=COLORS["success"]
            )
        await ctx.send(embed=embed)

    @commands.command(name="botinfo")
    async def botinfo_prefix(self, ctx):
        embed = discord.Embed(
            title="🤖 Bot Information",
            color=COLORS["info"]
        )

        embed.add_field(
            name="📊 Statistics",
            value=f"Servers: {len(self.bot.guilds)}\nUsers: {sum(g.member_count for g in self.bot.guilds)}\nLatency: {round(self.bot.latency * 1000)}ms",
            inline=True
        )

        embed.add_field(
            name="⚙️ Version",
            value=f"Discord.py: {discord.__version__}\nPython: 3.8+",
            inline=True
        )

        embed.add_field(
            name="🔧 Features",
            value="• Moderation Commands\n• URL Whitelist Filter\n• Comprehensive Logging\n• Role Management",
            inline=False
        )

        if self.bot.user.avatar:
            embed.set_thumbnail(url=self.bot.user.avatar.url)
        else:
            embed.set_thumbnail(url=self.bot.user.default_avatar.url)

        await ctx.send(embed=embed)


async def setup(bot):
    """Load the cog"""
    await bot.add_cog(BasicCommands(bot))
