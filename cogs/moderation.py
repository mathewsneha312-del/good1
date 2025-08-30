"""
Moderation commands cog for the Discord moderation bot
"""

import discord
from discord import app_commands
from discord.ext import commands
from datetime import datetime, timedelta
from config import COLORS, HARDCODED_AUTOROLE_ID, MAX_REASON_LENGTH
from utils.logging import log_moderation_action, log_role_change, log_member_join, log_member_leave
from utils.permissions import has_permissions, is_bot_higher_role, is_user_higher_role, require_admin_role


class ModerationCog(commands.Cog):
    """Moderation commands and event handlers"""

    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_member_join(self, member):
        """Handle member join events"""
        await log_member_join(self.bot, member)

        # Give auto-role if configured
        if HARDCODED_AUTOROLE_ID:
            role = member.guild.get_role(HARDCODED_AUTOROLE_ID)
            if role:
                try:
                    await member.add_roles(role, reason="Auto-role on join")
                    print(f"➕ Gave {member.name} the role {role.name}")
                except Exception as e:
                    print(f"⚠️ Failed to give auto-role: {e}")

    @commands.Cog.listener()
    async def on_member_remove(self, member):
        """Handle member leave events"""
        await log_member_leave(self.bot, member)

    # ----------------------------
    # Moderation Slash Commands
    # ----------------------------

    @app_commands.command(name="kick", description="Kick a member from the server.")
    @app_commands.describe(member="The member to kick", reason="Reason for the kick")
    @require_admin_role
    @has_permissions(kick_members=True)
    async def kick(self, interaction: discord.Interaction, member: discord.Member, reason: str = "No reason provided"):
        """Kick a member from the server"""
        if len(reason) > MAX_REASON_LENGTH:
            embed = discord.Embed(
                title="❌ Reason Too Long",
                description=f"Reason must be {MAX_REASON_LENGTH} characters or less.",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        if not is_user_higher_role(interaction.user, member):
            embed = discord.Embed(
                title="❌ Cannot Kick Member",
                description="You cannot kick someone with a higher or equal role.",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        if not is_bot_higher_role(interaction.guild.me, member):
            embed = discord.Embed(
                title="❌ Cannot Kick Member",
                description="I cannot kick someone with a higher or equal role than me.",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        if member.id == interaction.guild.owner_id:
            embed = discord.Embed(
                title="❌ Cannot Kick Owner",
                description="Cannot kick the server owner.",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        try:
            try:
                dm_embed = discord.Embed(
                    title="🚫 You have been kicked",
                    description=f"You were kicked from **{interaction.guild.name}**\n**Reason:** {reason}",
                    color=COLORS["error"]
                )
                await member.send(embed=dm_embed)
            except:
                pass

            await member.kick(reason=reason)
            await log_moderation_action(self.bot, interaction.guild, "kick", interaction.user, member, reason)

            embed = discord.Embed(
                title="✅ Member Kicked",
                description=f"**{member.mention}** has been kicked from the server.\n**Reason:** {reason}",
                color=COLORS["success"]
            )
            # Promotional message removed
            await interaction.response.send_message(embed=embed)

        except discord.Forbidden:
            await interaction.response.send_message(
                embed=discord.Embed(
                    title="❌ Permission Error",
                    description="I don't have permission to kick this member.",
                    color=COLORS["error"]
                ),
                ephemeral=True
            )
        except Exception as e:
            await interaction.response.send_message(
                embed=discord.Embed(
                    title="❌ Error",
                    description=f"An error occurred: {str(e)}",
                    color=COLORS["error"]
                ),
                ephemeral=True
            )

    @app_commands.command(name="ban", description="Ban a member from the server.")
    @app_commands.describe(
        member="The member to ban",
        reason="Reason for the ban",
        delete_messages="Delete messages from the past X days (0-7)"
    )
    @require_admin_role
    @has_permissions(ban_members=True)
    async def ban(
        self,
        interaction: discord.Interaction,
        member: discord.Member,
        reason: str = "No reason provided",
        delete_messages: int = 0
    ):
        """Ban a member from the server"""
        if delete_messages < 0 or delete_messages > 7:
            await interaction.response.send_message(
                embed=discord.Embed(
                    title="❌ Invalid Input",
                    description="Delete messages days must be between 0 and 7.",
                    color=COLORS["error"]
                ),
                ephemeral=True
            )
            return

        if len(reason) > MAX_REASON_LENGTH:
            await interaction.response.send_message(
                embed=discord.Embed(
                    title="❌ Reason Too Long",
                    description=f"Reason must be {MAX_REASON_LENGTH} characters or less.",
                    color=COLORS["error"]
                ),
                ephemeral=True
            )
            return

        if not is_user_higher_role(interaction.user, member):
            await interaction.response.send_message(
                embed=discord.Embed(
                    title="❌ Cannot Ban Member",
                    description="You cannot ban someone with a higher or equal role.",
                    color=COLORS["error"]
                ),
                ephemeral=True
            )
            return

        if not is_bot_higher_role(interaction.guild.me, member):
            await interaction.response.send_message(
                embed=discord.Embed(
                    title="❌ Cannot Ban Member",
                    description="I cannot ban someone with a higher or equal role than me.",
                    color=COLORS["error"]
                ),
                ephemeral=True
            )
            return

        if member.id == interaction.guild.owner_id:
            await interaction.response.send_message(
                embed=discord.Embed(
                    title="❌ Cannot Ban Owner",
                    description="Cannot ban the server owner.",
                    color=COLORS["error"]
                ),
                ephemeral=True
            )
            return

        try:
            try:
                dm_embed = discord.Embed(
                    title="🔨 You have been banned",
                    description=f"You were banned from **{interaction.guild.name}**\n**Reason:** {reason}",
                    color=COLORS["error"]
                )
                await member.send(embed=dm_embed)
            except:
                pass

            await member.ban(reason=reason, delete_message_days=delete_messages)
            await log_moderation_action(self.bot, interaction.guild, "ban", interaction.user, member, reason)

            embed = discord.Embed(
                title="✅ Member Banned",
                description=f"**{member.mention}** has been banned.\n**Reason:** {reason}",
                color=COLORS["success"]
            )
            if delete_messages > 0:
                embed.add_field(
                    name="🗑️ Messages Deleted",
                    value=f"Messages from the past {delete_messages} day(s) have been deleted.",
                    inline=False
                )
            # Promotional message removed
            await interaction.response.send_message(embed=embed)

        except discord.Forbidden:
            await interaction.response.send_message(
                embed=discord.Embed(
                    title="❌ Permission Error",
                    description="I don't have permission to ban this member.",
                    color=COLORS["error"]
                ),
                ephemeral=True
            )
        except Exception as e:
            await interaction.response.send_message(
                embed=discord.Embed(
                    title="❌ Error",
                    description=f"An error occurred: {str(e)}",
                    color=COLORS["error"]
                ),
                ephemeral=True
            )

    @app_commands.command(name="timeout", description="Timeout a member.")
    @app_commands.describe(
        member="The member to timeout",
        duration="Duration in minutes (max 40320 = 28 days)",
        reason="Reason for the timeout"
    )
    @require_admin_role
    @has_permissions(moderate_members=True)
    async def timeout(self, interaction: discord.Interaction, member: discord.Member, duration: int, reason: str = "No reason provided"):
        """Timeout a member"""
        if duration <= 0 or duration > 40320:
            await interaction.response.send_message(
                embed=discord.Embed(
                    title="❌ Invalid Duration",
                    description="Duration must be between 1 and 40320 minutes (28 days).",
                    color=COLORS["error"]
                ),
                ephemeral=True
            )
            return

        if len(reason) > MAX_REASON_LENGTH:
            await interaction.response.send_message(
                embed=discord.Embed(
                    title="❌ Reason Too Long",
                    description=f"Reason must be {MAX_REASON_LENGTH} characters or less.",
                    color=COLORS["error"]
                ),
                ephemeral=True
            )
            return

        if not is_user_higher_role(interaction.user, member):
            await interaction.response.send_message(
                embed=discord.Embed(
                    title="❌ Cannot Timeout Member",
                    description="You cannot timeout someone with a higher or equal role.",
                    color=COLORS["error"]
                ),
                ephemeral=True
            )
            return

        if not is_bot_higher_role(interaction.guild.me, member):
            await interaction.response.send_message(
                embed=discord.Embed(
                    title="❌ Cannot Timeout Member",
                    description="I cannot timeout someone with a higher or equal role than me.",
                    color=COLORS["error"]
                ),
                ephemeral=True
            )
            return

        try:
            timeout_until = datetime.utcnow() + timedelta(minutes=duration)
            await member.timeout(timeout_until, reason=reason)
            await log_moderation_action(self.bot, interaction.guild, "timeout", interaction.user, member, reason, f"{duration} minutes")

            embed = discord.Embed(
                title="⏱️ Member Timed Out",
                description=f"**{member.mention}** has been timed out for {duration} minutes.\n**Reason:** {reason}",
                color=COLORS["warning"]
            )
            embed.add_field(
                name="⏰ Timeout Expires",
                value=f"<t:{int(timeout_until.timestamp())}:F>",
                inline=False
            )
            # Promotional message removed
            await interaction.response.send_message(embed=embed)

        except discord.Forbidden:
            await interaction.response.send_message(
                embed=discord.Embed(
                    title="❌ Permission Error",
                    description="I don't have permission to timeout this member.",
                    color=COLORS["error"]
                ),
                ephemeral=True
            )
        except Exception as e:
            await interaction.response.send_message(
                embed=discord.Embed(
                    title="❌ Error",
                    description=f"An error occurred: {str(e)}",
                    color=COLORS["error"]
                ),
                ephemeral=True
            )

    @app_commands.command(name="untimeout", description="Remove timeout from a member.")
    @app_commands.describe(member="The member to remove timeout from", reason="Reason for removing the timeout")
    @require_admin_role
    @has_permissions(moderate_members=True)
    async def untimeout(self, interaction: discord.Interaction, member: discord.Member, reason: str = "No reason provided"):
        """Remove timeout from a member"""
        if not member.is_timed_out():
            await interaction.response.send_message(
                embed=discord.Embed(
                    title="❌ Member Not Timed Out",
                    description="This member is not currently timed out.",
                    color=COLORS["error"]
                ),
                ephemeral=True
            )
            return

        try:
            await member.timeout(None, reason=reason)
            await log_moderation_action(self.bot, interaction.guild, "untimeout", interaction.user, member, reason)

            embed = discord.Embed(
                title="✅ Timeout Removed",
                description=f"Timeout has been removed from **{member.mention}**.\n**Reason:** {reason}",
                color=COLORS["success"]
            )
            # Promotional message removed
            await interaction.response.send_message(embed=embed)

        except discord.Forbidden:
            await interaction.response.send_message(
                embed=discord.Embed(
                    title="❌ Permission Error",
                    description="I don't have permission to remove timeout from this member.",
                    color=COLORS["error"]
                ),
                ephemeral=True
            )
        except Exception as e:
            await interaction.response.send_message(
                embed=discord.Embed(
                    title="❌ Error",
                    description=f"An error occurred: {str(e)}",
                    color=COLORS["error"]
                ),
                ephemeral=True
            )

    @app_commands.command(name="addrole", description="Add a role to a member.")
    @app_commands.describe(member="The member to add the role to", role="The role to add", reason="Reason for adding the role")
    @require_admin_role
    @has_permissions(manage_roles=True)
    async def addrole(self, interaction: discord.Interaction, member: discord.Member, role: discord.Role, reason: str = "No reason provided"):
        """Add a role to a member"""
        if role in member.roles:
            await interaction.response.send_message(
                embed=discord.Embed(
                    title="❌ Role Already Assigned",
                    description=f"{member.mention} already has the {role.mention} role.",
                    color=COLORS["error"]
                ),
                ephemeral=True
            )
            return

        if role >= interaction.guild.me.top_role:
            await interaction.response.send_message(
                embed=discord.Embed(
                    title="❌ Cannot Assign Role",
                    description="I cannot assign a role higher than or equal to my highest role.",
                    color=COLORS["error"]
                ),
                ephemeral=True
            )
            return

        try:
            await member.add_roles(role, reason=reason)
            await log_role_change(self.bot, interaction.guild, "Role Added", interaction.user, member, role, reason)

            embed = discord.Embed(
                title="✅ Role Added",
                description=f"Added {role.mention} to {member.mention}.\n**Reason:** {reason}",
                color=COLORS["success"]
            )
            # Promotional message removed
            await interaction.response.send_message(embed=embed)

        except discord.Forbidden:
            await interaction.response.send_message(
                embed=discord.Embed(
                    title="❌ Permission Error",
                    description="I don't have permission to add this role.",
                    color=COLORS["error"]
                ),
                ephemeral=True
            )
        except Exception as e:
            await interaction.response.send_message(
                embed=discord.Embed(
                    title="❌ Error",
                    description=f"An error occurred: {str(e)}",
                    color=COLORS["error"]
                ),
                ephemeral=True
            )

    @app_commands.command(name="removerole", description="Remove a role from a member.")
    @app_commands.describe(member="The member to remove the role from", role="The role to remove", reason="Reason for removing the role")
    @require_admin_role
    @has_permissions(manage_roles=True)
    async def removerole(self, interaction: discord.Interaction, member: discord.Member, role: discord.Role, reason: str = "No reason provided"):
        """Remove a role from a member"""
        if role not in member.roles:
            await interaction.response.send_message(
                embed=discord.Embed(
                    title="❌ Role Not Assigned",
                    description=f"{member.mention} doesn't have the {role.mention} role.",
                    color=COLORS["error"]
                ),
                ephemeral=True
            )
            return

        if role >= interaction.guild.me.top_role:
            await interaction.response.send_message(
                embed=discord.Embed(
                    title="❌ Cannot Remove Role",
                    description="I cannot remove a role higher than or equal to my highest role.",
                    color=COLORS["error"]
                ),
                ephemeral=True
            )
            return

        try:
            await member.remove_roles(role, reason=reason)
            await log_role_change(self.bot, interaction.guild, "Role Removed", interaction.user, member, role, reason)

            embed = discord.Embed(
                title="✅ Role Removed",
                description=f"Removed {role.mention} from {member.mention}.\n**Reason:** {reason}",
                color=COLORS["success"]
            )
            # Promotional message removed
            await interaction.response.send_message(embed=embed)

        except discord.Forbidden:
            await interaction.response.send_message(
                embed=discord.Embed(
                    title="❌ Permission Error",
                    description="I don't have permission to remove this role.",
                    color=COLORS["error"]
                ),
                ephemeral=True
            )
        except Exception as e:
            await interaction.response.send_message(
                embed=discord.Embed(
                    title="❌ Error",
                    description=f"An error occurred: {str(e)}",
                    color=COLORS["error"]
                ),
                ephemeral=True
            )

    @app_commands.command(name="unban", description="Unban a user from the server.")
    @app_commands.describe(user_id="The ID of the user to unban", reason="Reason for the unban")
    @require_admin_role
    @has_permissions(ban_members=True)
    async def unban(self, interaction: discord.Interaction, user_id: str, reason: str = "No reason provided"):
        """Unban a user from the server"""
        try:
            user_id_int = int(user_id)
        except ValueError:
            await interaction.response.send_message(
                embed=discord.Embed(
                    title="❌ Invalid User ID",
                    description="Please provide a valid user ID (numbers only).",
                    color=COLORS["error"]
                ),
                ephemeral=True
            )
            return

        if len(reason) > MAX_REASON_LENGTH:
            await interaction.response.send_message(
                embed=discord.Embed(
                    title="❌ Reason Too Long",
                    description=f"Reason must be {MAX_REASON_LENGTH} characters or less.",
                    color=COLORS["error"]
                ),
                ephemeral=True
            )
            return

        try:
            user = await self.bot.fetch_user(user_id_int)
            await interaction.guild.unban(user, reason=reason)
            await log_moderation_action(self.bot, interaction.guild, "unban", interaction.user, user, reason)

            embed = discord.Embed(
                title="✅ User Unbanned",
                description=f"**{user.name}#{user.discriminator}** has been unbanned.\n**Reason:** {reason}",
                color=COLORS["success"]
            )
            await interaction.response.send_message(embed=embed)

        except discord.NotFound:
            await interaction.response.send_message(
                embed=discord.Embed(
                    title="❌ User Not Found",
                    description="User not found or not banned.",
                    color=COLORS["error"]
                ),
                ephemeral=True
            )
        except discord.Forbidden:
            await interaction.response.send_message(
                embed=discord.Embed(
                    title="❌ Permission Error",
                    description="I don't have permission to unban users.",
                    color=COLORS["error"]
                ),
                ephemeral=True
            )
        except Exception as e:
            await interaction.response.send_message(
                embed=discord.Embed(
                    title="❌ Error",
                    description=f"An error occurred: {str(e)}",
                    color=COLORS["error"]
                ),
                ephemeral=True
            )

    @app_commands.command(name="purge", description="Delete multiple messages at once.")
    @app_commands.describe(amount="Number of messages to delete (1-100)")
    @require_admin_role
    @has_permissions(manage_messages=True)
    async def purge(self, interaction: discord.Interaction, amount: int):
        """Delete multiple messages at once"""
        if amount < 1 or amount > 100:
            await interaction.response.send_message(
                embed=discord.Embed(
                    title="❌ Invalid Amount",
                    description="Amount must be between 1 and 100.",
                    color=COLORS["error"]
                ),
                ephemeral=True
            )
            return

        try:
            await interaction.response.defer(ephemeral=True)
            deleted = await interaction.followup.channel.purge(limit=amount)
        
            embed = discord.Embed(
                title="✅ Messages Purged",
                description=f"Successfully deleted {len(deleted)} message(s).",
                color=COLORS["success"]
            )
            await interaction.followup.send(embed=embed, ephemeral=True)

        except discord.Forbidden:
            await interaction.followup.send(
                embed=discord.Embed(
                    title="❌ Permission Error",
                    description="I don't have permission to delete messages in this channel.",
                    color=COLORS["error"]
                ),
                ephemeral=True
            )
        except Exception as e:
            await interaction.followup.send(
                embed=discord.Embed(
                    title="❌ Error",
                    description=f"An error occurred: {str(e)}",
                    color=COLORS["error"]
                ),
                ephemeral=True
            )


async def setup(bot):
    """Load the cog"""
    await bot.add_cog(ModerationCog(bot))