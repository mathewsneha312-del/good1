"""
Invite rewards system for Discord bot
"""

import discord
from discord.ext import commands
from discord import app_commands
from datetime import datetime, timezone
from config import COLORS, CURRENCY_NAME, INVITE_REWARDS, INVITE_REWARDS_CHANNEL_ID
from utils.economy import get_user_data, update_user_data

class InvitesCog(commands.Cog):
    """Invite rewards system"""

    def __init__(self, bot):
        self.bot = bot
        self.invite_cache = {}

    async def cache_invites(self, guild):
        """Cache current invites for the guild"""
        try:
            invites = await guild.invites()
            self.invite_cache[guild.id] = {invite.code: invite.uses for invite in invites}
        except discord.Forbidden:
            print(f"⚠️ No permission to view invites in {guild.name}")

    @commands.Cog.listener()
    async def on_ready(self):
        """Cache invites when bot is ready"""
        for guild in self.bot.guilds:
            await self.cache_invites(guild)

    @commands.Cog.listener()
    async def on_guild_join(self, guild):
        """Cache invites when joining a new guild"""
        await self.cache_invites(guild)

    @commands.Cog.listener()
    async def on_invite_create(self, invite):
        """Update cache when invite is created"""
        if invite.guild.id not in self.invite_cache:
            self.invite_cache[invite.guild.id] = {}
        self.invite_cache[invite.guild.id][invite.code] = invite.uses

    @commands.Cog.listener()
    async def on_invite_delete(self, invite):
        """Update cache when invite is deleted"""
        if invite.guild.id in self.invite_cache:
            self.invite_cache[invite.guild.id].pop(invite.code, None)

    @commands.Cog.listener()
    async def on_member_join(self, member):
        """Handle member join for invite tracking"""
        if member.bot:
            return

        guild = member.guild

        try:
            # Get current invites
            current_invites = await guild.invites()
            current_invite_dict = {invite.code: invite.uses for invite in current_invites}

            # Compare with cached invites
            if guild.id in self.invite_cache:
                cached_invites = self.invite_cache[guild.id]

                # Find which invite was used
                used_invite = None
                inviter = None

                for code, uses in current_invite_dict.items():
                    cached_uses = cached_invites.get(code, 0)
                    if uses > cached_uses:
                        # This invite was used
                        for invite in current_invites:
                            if invite.code == code:
                                used_invite = invite
                                inviter = invite.inviter
                                break
                        break

                if inviter and not inviter.bot:
                    await self.process_invite_reward(inviter, member)

            # Update cache
            self.invite_cache[guild.id] = current_invite_dict

        except discord.Forbidden:
            print(f"⚠️ No permission to track invites in {guild.name}")
        except Exception as e:
            print(f"❌ Error tracking invite: {e}")

    async def process_invite_reward(self, inviter, invited_member):
        """Process invite reward for the inviter"""
        user_data = get_user_data(inviter.id)

        # Update invite count
        user_data["invites"] = user_data.get("invites", 0) + 1
        invited_users = user_data.get("invited_users", [])
        invited_users.append(invited_member.id)
        user_data["invited_users"] = invited_users

        current_invites = user_data["invites"]

        # Check for milestone rewards
        reward_amount = 0
        milestone_reached = None

        for milestone, reward in INVITE_REWARDS.items():
            if current_invites >= milestone and milestone not in user_data.get("claimed_invite_rewards", []):
                reward_amount += reward
                milestone_reached = milestone

                # Mark as claimed
                claimed_rewards = user_data.get("claimed_invite_rewards", [])
                claimed_rewards.append(milestone)
                user_data["claimed_invite_rewards"] = claimed_rewards

        if reward_amount > 0:
            user_data["wallet"] = user_data.get("wallet", 0) + reward_amount
            update_user_data(inviter.id, user_data)

            # Send reward log
            await self.send_invite_reward_log(inviter, invited_member, reward_amount, milestone_reached)

    async def send_invite_reward_log(self, inviter, invited_member, reward_amount, milestone):
        """Send invite reward log to designated channel"""
        try:
            log_channel = self.bot.get_channel(INVITE_REWARDS_CHANNEL_ID)
            if not log_channel:
                log_channel = await self.bot.fetch_channel(INVITE_REWARDS_CHANNEL_ID)

            if log_channel:
                embed = discord.Embed(
                    title="🎉 Invite Reward",
                    color=COLORS["success"],
                    timestamp=datetime.now(timezone.utc)
                )

                embed.add_field(
                    name="👤 User",
                    value=f"{inviter.mention} ({inviter.display_name})",
                    inline=False
                )

                embed.add_field(
                    name="👥 Invited User",
                    value=f"{invited_member.mention} ({invited_member.display_name})",
                    inline=False
                )

                embed.add_field(
                    name="💰 Reward",
                    value=f"{reward_amount:,} {CURRENCY_NAME}",
                    inline=False
                )

                if milestone:
                    embed.add_field(
                        name="🏆 Milestone Reached",
                        value=f"{milestone} invites",
                        inline=False
                    )

                await log_channel.send(embed=embed)
                print(f"✅ Logged invite reward for {inviter.display_name}")

        except Exception as e:
            print(f"❌ Failed to send invite reward log: {e}")

    @app_commands.command(name="invites", description="Check your invite count and rewards")
    async def check_invites(self, interaction: discord.Interaction, user: discord.Member = None):
        """Check invite count and available rewards"""
        target_user = user or interaction.user
        user_data = get_user_data(target_user.id)

        current_invites = user_data.get("invites", 0)
        claimed_rewards = user_data.get("claimed_invite_rewards", [])

        embed = discord.Embed(
            title=f"📧 {target_user.display_name}'s Invites",
            color=COLORS["info"]
        )

        embed.add_field(
            name="📊 Total Invites",
            value=str(current_invites),
            inline=True
        )

        # Show next milestone
        next_milestone = None
        for milestone in sorted(INVITE_REWARDS.keys()):
            if milestone > current_invites:
                next_milestone = milestone
                break

        if next_milestone:
            needed = next_milestone - current_invites
            embed.add_field(
                name="🎯 Next Milestone",
                value=f"{next_milestone} invites ({needed} more needed)\nReward: {INVITE_REWARDS[next_milestone]:,} {CURRENCY_NAME}",
                inline=True
            )

        # Show claimed rewards
        total_claimed = sum(INVITE_REWARDS[milestone] for milestone in claimed_rewards)
        embed.add_field(
            name="💰 Total Earned",
            value=f"{total_claimed:,} {CURRENCY_NAME}",
            inline=True
        )

        await interaction.response.send_message(embed=embed)

    @commands.command(name="invites")
    async def check_invites_traditional(self, ctx, user: discord.Member = None):
        """Check invite count and available rewards"""
        target_user = user or ctx.author
        user_data = get_user_data(target_user.id)

        current_invites = user_data.get("invites", 0)
        claimed_rewards = user_data.get("claimed_invite_rewards", [])

        embed = discord.Embed(
            title=f"📧 {target_user.display_name}'s Invites",
            color=COLORS["info"]
        )

        embed.add_field(
            name="📊 Total Invites",
            value=str(current_invites),
            inline=True
        )

        # Show next milestone
        next_milestone = None
        for milestone in sorted(INVITE_REWARDS.keys()):
            if milestone > current_invites:
                next_milestone = milestone
                break

        if next_milestone:
            needed = next_milestone - current_invites
            embed.add_field(
                name="🎯 Next Milestone",
                value=f"{next_milestone} invites ({needed} more needed)\nReward: {INVITE_REWARDS[next_milestone]:,} {CURRENCY_NAME}",
                inline=True
            )

        # Show claimed rewards
        total_claimed = sum(INVITE_REWARDS[milestone] for milestone in claimed_rewards)
        embed.add_field(
            name="💰 Total Earned",
            value=f"{total_claimed:,} {CURRENCY_NAME}",
            inline=True
        )

        await ctx.send(embed=embed)

    


async def setup(bot):
    """Load the Invites cog"""
    await bot.add_cog(InvitesCog(bot))