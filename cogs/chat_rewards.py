"""
Chat rewards system for Discord bot
"""

import discord
from discord.ext import commands
from discord import app_commands
from datetime import datetime, timezone
from config import COLORS, CURRENCY_NAME, CHAT_REWARDS_ENABLED, DAILY_MESSAGE_REWARDS, ECONOMY_LOG_CHANNEL_ID
from utils.economy import get_user_data, update_user_data, update_message_tracking, check_chat_rewards, get_messages_leaderboard, reset_weekly_messages
from utils.permissions import is_admin_or_owner

class ChatRewardsCog(commands.Cog):
    """Chat rewards system"""

    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_message(self, message):
        """Track messages for chat rewards"""
        if not CHAT_REWARDS_ENABLED:
            return

        if message.author.bot or not message.guild:
            return

        # Update message tracking
        user_data = update_message_tracking(message.author.id, message.content)

        # Check for available chat rewards
        available_rewards = check_chat_rewards(user_data)

        if available_rewards:
            total_reward = sum(reward for _, reward in available_rewards)
            user_data["wallet"] = user_data.get("wallet", 0) + total_reward

            # Mark rewards as claimed
            for milestone, _ in available_rewards:
                claimed_rewards = user_data.get("claimed_chat_rewards", [])
                claimed_rewards.append(milestone)
                user_data["claimed_chat_rewards"] = claimed_rewards

            update_user_data(message.author.id, user_data)

            # Send reward notification
            await self.send_chat_reward_notification(message.author, available_rewards, total_reward)

    async def send_chat_reward_notification(self, user, rewards, total_reward):
        """Send chat reward notification"""
        try:
            log_channel = self.bot.get_channel(ECONOMY_LOG_CHANNEL_ID)
            if not log_channel:
                log_channel = await self.bot.fetch_channel(ECONOMY_LOG_CHANNEL_ID)

            if log_channel:
                embed = discord.Embed(
                    title="💬 Chat Reward Earned!",
                    color=COLORS["success"],
                    timestamp=datetime.now(timezone.utc)
                )

                embed.add_field(
                    name="👤 User",
                    value=f"{user.mention} ({user.display_name})",
                    inline=False
                )

                milestones_text = "\n".join([f"• {milestone} messages → {reward:,} {CURRENCY_NAME}" for milestone, reward in rewards])
                embed.add_field(
                    name="🏆 Milestones Reached",
                    value=milestones_text,
                    inline=False
                )

                embed.add_field(
                    name="💰 Total Reward",
                    value=f"{total_reward:,} {CURRENCY_NAME}",
                    inline=False
                )

                await log_channel.send(embed=embed)

        except Exception as e:
            print(f"❌ Failed to send chat reward notification: {e}")

    @app_commands.command(name="messagestats", description="Check your daily message statistics")
    async def message_stats(self, interaction: discord.Interaction, user: discord.Member = None):
        """Check message statistics"""
        target_user = user or interaction.user
        user_data = get_user_data(target_user.id)

        daily_messages = user_data.get("daily_messages", 0)
        total_messages = user_data.get("total_messages", 0)
        weekly_messages = user_data.get("weekly_messages", 0)
        claimed_rewards = user_data.get("claimed_chat_rewards", [])

        embed = discord.Embed(
            title=f"💬 {target_user.display_name}'s Message Stats",
            color=COLORS["info"]
        )

        embed.add_field(
            name="📅 Today",
            value=f"{daily_messages} messages",
            inline=True
        )

        embed.add_field(
            name="📊 This Week",
            value=f"{weekly_messages} messages",
            inline=True
        )

        embed.add_field(
            name="📈 Total",
            value=f"{total_messages} messages",
            inline=True
        )

        # Show next reward
        next_reward = None
        for milestone in sorted(DAILY_MESSAGE_REWARDS.keys()):
            if milestone > daily_messages:
                next_reward = milestone
                break

        if next_reward:
            needed = next_reward - daily_messages
            embed.add_field(
                name="🎯 Next Reward",
                value=f"{needed} more messages needed for {DAILY_MESSAGE_REWARDS[next_reward]:,} {CURRENCY_NAME}",
                inline=False
            )
        else:
            embed.add_field(
                name="🏆 All Rewards Claimed",
                value="You've reached all daily message milestones!",
                inline=False
            )

        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="allmessagesleaderboard", description="[ADMIN] View weekly messages leaderboard")
    async def messages_leaderboard_slash(self, interaction: discord.Interaction):
        """Show weekly messages leaderboard (admin only)"""
        if not is_admin_or_owner(interaction.user.id, interaction.user.roles):
            embed = discord.Embed(
                title="❌ Access Denied",
                description="You need administrator permissions to use this command.",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        leaderboard = get_messages_leaderboard(5)

        embed = discord.Embed(
            title="📊 Weekly Messages Leaderboard",
            description="Top 5 users by messages this week",
            color=COLORS["purple"]
        )

        if not leaderboard:
            embed.description = "No message data available yet."
        else:
            medals = ["🥇", "🥈", "🥉", "4️⃣", "5️⃣"]

            for i, (user_id, message_count) in enumerate(leaderboard):
                try:
                    user = self.bot.get_user(user_id) or await self.bot.fetch_user(user_id)
                    username = user.display_name if hasattr(user, 'display_name') else user.name
                except:
                    username = f"User {user_id}"

                medal = medals[i] if i < len(medals) else f"{i+1}."
                embed.add_field(
                    name=f"{medal} {username}",
                    value=f"{message_count:,} messages",
                    inline=False
                )

        await interaction.response.send_message(embed=embed)

async def setup(bot):
    """Load the ChatRewards cog"""
    await bot.add_cog(ChatRewardsCog(bot))
"""
Chat rewards cog for Discord moderation bot
"""

import discord
from discord.ext import commands
from datetime import datetime
from config import COLORS, CURRENCY_NAME, CHAT_REWARDS_ENABLED, DAILY_MESSAGE_REWARDS
from utils.economy import get_user_data, update_user_data

class ChatRewardsCog(commands.Cog):
    """Chat rewards system"""

    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_message(self, message):
        """Track messages and give rewards"""
        if not CHAT_REWARDS_ENABLED:
            return
        
        if message.author.bot or not message.guild:
            return
        
        user_data = get_user_data(message.author.id)
        
        # Update message counts
        user_data["daily_messages"] = user_data.get("daily_messages", 0) + 1
        user_data["total_messages"] = user_data.get("total_messages", 0) + 1
        user_data["last_message_date"] = datetime.now().isoformat()
        
        # Add to recent messages (keep last 10)
        recent = user_data.get("recent_messages", [])
        recent.append(message.content[:100])  # Limit length
        user_data["recent_messages"] = recent[-10:]
        
        # Check for daily message rewards
        daily_count = user_data["daily_messages"]
        claimed_rewards = user_data.get("claimed_chat_rewards", [])
        
        for milestone, reward in DAILY_MESSAGE_REWARDS.items():
            if daily_count >= milestone and milestone not in claimed_rewards:
                user_data["wallet"] = user_data.get("wallet", 0) + reward
                user_data["claimed_chat_rewards"] = claimed_rewards + [milestone]
                
                try:
                    embed = discord.Embed(
                        title="🎉 Chat Reward!",
                        description=f"You've sent {milestone} messages today!\nReward: {reward} {CURRENCY_NAME}",
                        color=COLORS["success"]
                    )
                    await message.channel.send(embed=embed, delete_after=10)
                except:
                    pass
                
                break
        
        update_user_data(message.author.id, user_data)

    @commands.command(name="messages")
    async def message_stats(self, ctx):
        """Check your message statistics"""
        user_data = get_user_data(ctx.author.id)
        
        embed = discord.Embed(
            title="📊 Message Statistics",
            color=COLORS["info"]
        )
        
        embed.add_field(
            name="Today",
            value=f"{user_data.get('daily_messages', 0)} messages",
            inline=True
        )
        
        embed.add_field(
            name="Total",
            value=f"{user_data.get('total_messages', 0)} messages",
            inline=True
        )
        
        # Show progress to next reward
        daily_count = user_data.get("daily_messages", 0)
        claimed = user_data.get("claimed_chat_rewards", [])
        
        next_milestone = None
        for milestone in sorted(DAILY_MESSAGE_REWARDS.keys()):
            if milestone not in claimed and daily_count < milestone:
                next_milestone = milestone
                break
        
        if next_milestone:
            remaining = next_milestone - daily_count
            reward = DAILY_MESSAGE_REWARDS[next_milestone]
            embed.add_field(
                name="Next Reward",
                value=f"{remaining} more messages for {reward} {CURRENCY_NAME}",
                inline=False
            )
        else:
            embed.add_field(
                name="Status",
                value="All daily rewards claimed! 🎉",
                inline=False
            )
        
        await ctx.send(embed=embed)

async def setup(bot):
    """Load the Chat Rewards cog"""
    await bot.add_cog(ChatRewardsCog(bot))
