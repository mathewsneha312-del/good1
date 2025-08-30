"""
Logging utilities for Discord moderation bot
- Safe against None content and missing avatars
- Centralized channel fetch with graceful fallback
- Embed colors fall back to sane defaults if a key is missing in COLORS
- Uses display_avatar (works even if user has no custom avatar)
- Avoids accidental pings via AllowedMentions.none()
"""

import io
from datetime import datetime, timezone

import discord

from config import MODERATION_LOG_CHANNEL_ID, COLORS


# ---- helpers -----------------------------------------------------------------

DEFAULT_COLORS = {
    "warning": 0xFAA61A,     # amber-ish
    "error": 0xED4245,       # red
    "success": 0x57F287,     # green
    "moderation": 0x2B2D31,  # neutral dark
    "info": 0x5865F2,        # blurple
}


def _color(key: str) -> int:
    """Fetch a color from COLORS with sensible defaults."""
    try:
        return int(COLORS.get(key, DEFAULT_COLORS[key]))
    except Exception:
        # absolute fallback to a neutral color if COLORS is malformed
        return DEFAULT_COLORS.get(key, DEFAULT_COLORS["moderation"])


def _thumb_url(userish: discord.abc.User) -> str:
    """Return a safe avatar URL that always exists (display_avatar handles fallbacks)."""
    try:
        return userish.display_avatar.url
    except Exception:
        return ""  # empty string is OK; embed will simply have no thumbnail


def _display_name(userish: discord.abc.User) -> str:
    """Member.display_name if available, else User.name."""
    return getattr(userish, "display_name", getattr(userish, "name", "Unknown"))


async def _get_log_channel(bot: discord.Client) -> discord.abc.Messageable | None:
    """Centralized channel lookup with fetch fallback and a clear warning."""
    ch = bot.get_channel(MODERATION_LOG_CHANNEL_ID)
    if ch is not None:
        return ch
    try:
        ch = await bot.fetch_channel(MODERATION_LOG_CHANNEL_ID)
        return ch
    except Exception:
        print(f"⚠️ Moderation log channel not found (ID: {MODERATION_LOG_CHANNEL_ID})")
        return None


ALLOWED_NONE = discord.AllowedMentions.none()


def _truncate(text: str | None, limit: int) -> str:
    """Truncate text safely, handling None."""
    if not text:
        return ""
    if len(text) <= limit:
        return text
    return text[:limit] + "..."


# ---- moderation action -------------------------------------------------------

async def log_moderation_action(bot, guild, action_type, moderator, target, reason=None, duration=None):
    """
    Log moderation actions to the designated channel

    Args:
        bot: The Discord bot instance
        guild: The guild where the action occurred
        action_type: Type of moderation action (kick, ban, timeout, etc.)
        moderator: The user who performed the action
        target: The user who was moderated
        reason: Optional reason for the action
        duration: Optional duration for temporary actions
    """
    try:
        log_channel = await _get_log_channel(bot)
        if not log_channel:
            return

        action_colors = {
            "kick": _color("warning"),
            "ban": _color("error"),
            "timeout": _color("warning"),
            "untimeout": _color("success"),
            "unban": _color("success"),
        }

        action_emojis = {
            "kick": "🦶",
            "ban": "🔨",
            "timeout": "⏱️",
            "untimeout": "✅",
            "unban": "🔓",
        }

        embed = discord.Embed(
            title=f"{action_emojis.get(action_type, '🔨')} Moderation Action: {action_type.title()}",
            color=action_colors.get(action_type, _color("moderation")),
            timestamp=datetime.now(timezone.utc),
        )

        embed.add_field(
            name="👤 Target",
            value=f"{getattr(target, 'mention', _display_name(target))} ({_display_name(target)})\nID: {getattr(target, 'id', 'Unknown')}",
            inline=True,
        )

        embed.add_field(
            name="👮 Moderator",
            value=f"{getattr(moderator, 'mention', _display_name(moderator))} ({_display_name(moderator)})\nID: {getattr(moderator, 'id', 'Unknown')}",
            inline=True,
        )

        embed.add_field(
            name="🏠 Server",
            value=f"{getattr(guild, 'name', 'Unknown')}\nID: {getattr(guild, 'id', 'Unknown')}",
            inline=True,
        )

        if reason:
            embed.add_field(
                name="📝 Reason",
                value=_truncate(reason, 1024),
                inline=False,
            )

        if duration:
            embed.add_field(
                name="⏱️ Duration",
                value=str(duration),
                inline=True,
            )

        embed.set_thumbnail(url=_thumb_url(target))

        await log_channel.send(embed=embed, allowed_mentions=ALLOWED_NONE)
        print(f"✅ Logged {action_type} action for {_display_name(target)}")

    except Exception as e:
        print(f"❌ Failed to log moderation action: {e!r}")


# ---- role changes (old) ------------------------------------------------------

async def log_role_change_old(bot, guild, action_type, moderator, target, role, reason=None):
    """
    Log role changes to the designated channel (legacy signature)
    """
    try:
        log_channel = await _get_log_channel(bot)
        if not log_channel:
            return

        color = _color("success") if "Added" in str(action_type) else _color("warning")
        emoji = "➕" if "Added" in str(action_type) else "➖"

        embed = discord.Embed(
            title=f"{emoji} {action_type}",
            color=color,
            timestamp=datetime.now(timezone.utc),
        )

        embed.add_field(
            name="👤 Target",
            value=f"{getattr(target, 'mention', _display_name(target))} ({_display_name(target)})\nID: {getattr(target, 'id', 'Unknown')}",
            inline=True,
        )

        embed.add_field(
            name="👮 Moderator",
            value=f"{getattr(moderator, 'mention', _display_name(moderator))} ({_display_name(moderator)})\nID: {getattr(moderator, 'id', 'Unknown')}",
            inline=True,
        )

        embed.add_field(
            name="🎭 Role",
            value=f"{getattr(role, 'mention', getattr(role, 'name', 'Unknown'))} ({getattr(role, 'name', 'Unknown')})\nID: {getattr(role, 'id', 'Unknown')}",
            inline=True,
        )

        if reason:
            embed.add_field(
                name="📝 Reason",
                value=_truncate(reason, 1024),
                inline=False,
            )

        embed.set_thumbnail(url=_thumb_url(target))

        await log_channel.send(embed=embed, allowed_mentions=ALLOWED_NONE)
        print(f"✅ Logged role change for {_display_name(target)}")

    except Exception as e:
        print(f"❌ Failed to log role change (old): {e!r}")


# ---- message delete ----------------------------------------------------------

async def log_message_delete(bot, message, deletion_reason=None):
    """
    Log deleted messages to the designated channel
    """
    try:
        log_channel = await _get_log_channel(bot)
        if not log_channel:
            return

        embed = discord.Embed(
            title="🗑️ Message Deleted",
            color=_color("error"),
            timestamp=datetime.now(timezone.utc),
        )

        author = getattr(message, "author", None)
        channel = getattr(message, "channel", None)

        embed.add_field(
            name="👤 Author",
            value=f"{getattr(author, 'mention', _display_name(author))} ({_display_name(author)})\nID: {getattr(author, 'id', 'Unknown')}",
            inline=True,
        )

        # Channel might be a DM; guard mention/name
        ch_name = getattr(channel, "name", "Direct Message")
        ch_id = getattr(channel, "id", "Unknown")
        ch_mention = getattr(channel, "mention", f"#{ch_name}")
        embed.add_field(
            name="📍 Channel",
            value=f"{ch_mention} ({ch_name})\nID: {ch_id}",
            inline=True,
        )

        created_at = getattr(message, "created_at", None)
        if isinstance(created_at, datetime):
            embed.add_field(
                name="🕐 Created",
                value=f"<t:{int(created_at.replace(tzinfo=timezone.utc).timestamp())}:F>",
                inline=True,
            )

        # Handle message content safely
        if getattr(message, "content", None):
            content = _truncate(message.content, 1020)
        else:
            content = "*No text content*"

        embed.add_field(
            name="💬 Content",
            value=f"```{content}```" if content != "*No text content*" else content,
            inline=False,
        )

        # Add deletion reason if provided
        if deletion_reason:
            embed.add_field(
                name="🚫 Deletion Reason",
                value=_truncate(deletion_reason, 1024),
                inline=False,
            )

        # Handle attachments
        files_to_send: list[discord.File] = []
        if getattr(message, "attachments", None):
            attachment_info = []

            for attachment in message.attachments:
                try:
                    size = getattr(attachment, "size", 0)
                    filename = getattr(attachment, "filename", "unknown")
                    attachment_info.append(f"• {filename} ({size} bytes)")

                    # Try to preserve small attachments
                    if size and size < 8 * 1024 * 1024:  # 8MB limit
                        file_data = await attachment.read()
                        discord_file = discord.File(
                            fp=io.BytesIO(file_data),
                            filename=f"deleted_{filename}",
                        )
                        files_to_send.append(discord_file)
                except Exception as ex:
                    print(f"⚠️ Failed to preserve attachment {getattr(attachment, 'filename', 'unknown')}: {ex!r}")

            if attachment_info:
                embed.add_field(
                    name="📎 Attachments",
                    value=_truncate("\n".join(attachment_info), 1024),
                    inline=False,
                )

        embed.set_thumbnail(url=_thumb_url(author))

        # Send with preserved files if any
        if files_to_send:
            await log_channel.send(embed=embed, files=files_to_send, allowed_mentions=ALLOWED_NONE)
        else:
            await log_channel.send(embed=embed, allowed_mentions=ALLOWED_NONE)

        print(f"✅ Logged message deletion from {_display_name(author)}")

    except Exception as e:
        print(f"❌ Failed to log message deletion: {e!r}")


# Alias for backward compatibility
log_message_deletion = log_message_delete


# ---- message edit ------------------------------------------------------------

async def log_message_edit(bot, before, after):
    """
    Log edited messages to the designated channel
    """
    try:
        log_channel = await _get_log_channel(bot)
        if not log_channel:
            return

        # Don't log if content is the same (e.g., embed updates)
        if getattr(before, "content", None) == getattr(after, "content", None):
            return

        embed = discord.Embed(
            title="✏️ Message Edited",
            color=_color("warning"),
            timestamp=datetime.now(timezone.utc),
        )

        author = getattr(after, "author", None)
        channel = getattr(after, "channel", None)

        embed.add_field(
            name="👤 Author",
            value=f"{getattr(author, 'mention', _display_name(author))} ({_display_name(author)})\nID: {getattr(author, 'id', 'Unknown')}",
            inline=True,
        )

        ch_name = getattr(channel, "name", "Direct Message")
        ch_id = getattr(channel, "id", "Unknown")
        ch_mention = getattr(channel, "mention", f"#{ch_name}")
        embed.add_field(
            name="📍 Channel",
            value=f"{ch_mention} ({ch_name})\nID: {ch_id}",
            inline=True,
        )

        jump_url = getattr(after, "jump_url", None)
        if jump_url:
            embed.add_field(
                name="🔗 Jump to Message",
                value=f"[Click here]({jump_url})",
                inline=True,
            )

        # Handle before content (guard for None)
        if getattr(before, "content", None):
            before_content = _truncate(before.content, 500)
        else:
            before_content = "*No content*"

        embed.add_field(
            name="📝 Before",
            value=f"```{before_content}```" if before_content != "*No content*" else before_content,
            inline=False,
        )

        # Handle after content (guard for None)
        if getattr(after, "content", None):
            after_content = _truncate(after.content, 500)
        else:
            after_content = "*No content*"

        embed.add_field(
            name="📝 After",
            value=f"```{after_content}```" if after_content != "*No content*" else after_content,
            inline=False,
        )

        embed.set_thumbnail(url=_thumb_url(author))

        await log_channel.send(embed=embed, allowed_mentions=ALLOWED_NONE)
        print(f"✅ Logged message edit from {_display_name(author)}")

    except Exception as e:
        print(f"❌ Failed to log message edit: {e!r}")


# ---- member join -------------------------------------------------------------

async def log_member_join(bot, member):
    """
    Log when a member joins the server
    """
    try:
        log_channel = await _get_log_channel(bot)
        if not log_channel:
            return

        embed = discord.Embed(
            title="📥 Member Joined",
            color=_color("success"),
            timestamp=datetime.now(timezone.utc),
        )

        embed.set_thumbnail(url=_thumb_url(member))

        embed.add_field(
            name="👤 User",
            value=f"{getattr(member, 'mention', _display_name(member))} ({_display_name(member)})\nID: {getattr(member, 'id', 'Unknown')}",
            inline=True,
        )

        created_at = getattr(member, "created_at", None)
        if isinstance(created_at, datetime):
            ts = int(created_at.replace(tzinfo=timezone.utc).timestamp())
            embed.add_field(
                name="📅 Account Created",
                value=f"<t:{ts}:F>\n<t:{ts}:R>",
                inline=True,
            )

        embed.add_field(
            name="📊 Member Count",
            value=f"Total: {getattr(member.guild, 'member_count', 'Unknown')}",
            inline=True,
        )

        # Account age warning
        if isinstance(created_at, datetime):
            account_age = datetime.now(timezone.utc) - created_at.replace(tzinfo=timezone.utc)
            if account_age.days < 7:
                embed.add_field(
                    name="⚠️ New Account",
                    value=f"Account is only {account_age.days} days old",
                    inline=False,
                )


        await log_channel.send(embed=embed, allowed_mentions=ALLOWED_NONE)
        print(f"✅ Logged member join: {_display_name(member)}")

    except Exception as e:
        print(f"❌ Failed to log member join: {e!r}")


# ---- member leave ------------------------------------------------------------

async def log_member_leave(bot, member):
    """
    Log when a member leaves the server
    """
    try:
        log_channel = await _get_log_channel(bot)
        if not log_channel:
            return

        embed = discord.Embed(
            title="📤 Member Left",
            color=_color("error"),
            timestamp=datetime.now(timezone.utc),
        )

        embed.set_thumbnail(url=_thumb_url(member))

        embed.add_field(
            name="👤 User",
            value=f"{getattr(member, 'mention', _display_name(member))} ({_display_name(member)})\nID: {getattr(member, 'id', 'Unknown')}",
            inline=True,
        )

        # Fix for the datetime error - check if joined_at exists and is timezone-aware
        joined_at = getattr(member, "joined_at", None)
        if isinstance(joined_at, datetime):
            if joined_at.tzinfo is None:
                joined_at_aware = joined_at.replace(tzinfo=timezone.utc)
            else:
                joined_at_aware = joined_at
            ts = int(joined_at_aware.timestamp())
            embed.add_field(
                name="📅 Joined Server",
                value=f"<t:{ts}:F>\n<t:{ts}:R>",
                inline=True,
            )
        else:
            embed.add_field(
                name="📅 Joined Server",
                value="Unknown",
                inline=True,
            )

        embed.add_field(
            name="📊 Member Count",
            value=f"Total: {getattr(member.guild, 'member_count', 'Unknown')}",
            inline=True,
        )

        # Show roles if any (excluding @everyone)
        roles = getattr(member, "roles", [])
        if isinstance(roles, list) and len(roles) > 1:  # Exclude @everyone
            # Highest to lowest
            regular_roles = sorted(roles[1:], key=lambda x: getattr(x, "position", 0), reverse=True)
            roles_text = ", ".join([getattr(r, "mention", getattr(r, "name", "Unknown")) for r in regular_roles[:10]])
            if len(regular_roles) > 10:
                roles_text += f" and {len(regular_roles) - 10} more..."
            embed.add_field(
                name="🎭 Roles",
                value=roles_text,
                inline=False,
            )

        await log_channel.send(embed=embed, allowed_mentions=ALLOWED_NONE)

        print(f"✅ Logged member leave: {_display_name(member)}")

    except Exception as e:
        print(f"❌ Failed to log member leave: {e!r}")


# ---- bulk delete -------------------------------------------------------------

async def log_bulk_delete(bot, messages):
    """
    Log bulk message deletions
    """
    try:
        log_channel = await _get_log_channel(bot)
        if not log_channel:
            return

        if not messages:
            return

        # Get the channel from the first message
        channel = getattr(messages[0], "channel", None)

        embed = discord.Embed(
            title="🗑️ Bulk Message Deletion",
            color=_color("error"),
            timestamp=datetime.now(timezone.utc),
        )

        ch_name = getattr(channel, "name", "Unknown")
        ch_id = getattr(channel, "id", "Unknown")
        ch_mention = getattr(channel, "mention", f"#{ch_name}")
        embed.add_field(
            name="📍 Channel",
            value=f"{ch_mention} ({ch_name})\nID: {ch_id}",
            inline=True,
        )

        embed.add_field(
            name="📊 Count",
            value=f"{len(messages)} messages deleted",
            inline=True,
        )

        # Count unique human authors
        author_ids = {getattr(msg.author, "id", None) for msg in messages if getattr(msg, "author", None) and not getattr(msg.author, "bot", False)}
        embed.add_field(
            name="👥 Authors",
            value=f"{len([i for i in author_ids if i is not None])} unique users",
            inline=True,
        )

        # Show recent messages (up to 10)
        recent_messages = []
        for msg in sorted(messages, key=lambda x: getattr(x, "created_at", datetime.now(timezone.utc)), reverse=True)[:10]:
            content = getattr(msg, "content", None)
            if content:
                snippet = _truncate(content, 100)
                author_name = _display_name(getattr(msg, "author", None))
                recent_messages.append(f"**{author_name}**: {snippet}")

        if recent_messages:
            embed.add_field(
                name="💬 Recent Messages",
                value=_truncate("\n".join(recent_messages), 1024),
                inline=False,
            )

        await log_channel.send(embed=embed, allowed_mentions=ALLOWED_NONE)
        print(f"✅ Logged bulk deletion of {len(messages)} messages")

    except Exception as e:
        print(f"❌ Failed to log bulk deletion: {e!r}")


# ---- voice state -------------------------------------------------------------

async def log_voice_state_update(bot, member, before, after):
    """
    Log when a member joins or leaves a voice channel

    Args:
        bot: The Discord bot instance
        member: The member whose voice state changed
        before: VoiceState before the change
        after: VoiceState after the change
    """
    try:
        log_channel = await _get_log_channel(bot)
        if not log_channel:
            return

        # Member joined a voice channel
        if not getattr(before, "channel", None) and getattr(after, "channel", None):
            embed = discord.Embed(
                title="🎤 Joined Voice Channel",
                color=_color("success"),
                timestamp=datetime.now(timezone.utc),
            )

            embed.add_field(
                name="👤 Member",
                value=f"{getattr(member, 'mention', _display_name(member))} ({_display_name(member)})\nID: {getattr(member, 'id', 'Unknown')}",
                inline=True,
            )

            embed.add_field(
                name="🎧 Voice Channel",
                value=f"{getattr(after.channel, 'mention', getattr(after.channel, 'name', 'Unknown'))} ({getattr(after.channel, 'name', 'Unknown')})",
                inline=True,
            )

            embed.set_thumbnail(url=_thumb_url(member))

            await log_channel.send(embed=embed, allowed_mentions=ALLOWED_NONE)
            print(f"✅ Logged voice channel join: {_display_name(member)} in {getattr(after.channel, 'name', 'Unknown')}")

        # Member left a voice channel
        elif getattr(before, "channel", None) and not getattr(after, "channel", None):
            embed = discord.Embed(
                title="🎤 Left Voice Channel",
                color=_color("warning"),
                timestamp=datetime.now(timezone.utc),
            )

            embed.add_field(
                name="👤 Member",
                value=f"{getattr(member, 'mention', _display_name(member))} ({_display_name(member)})\nID: {getattr(member, 'id', 'Unknown')}",
                inline=True,
            )

            embed.add_field(
                name="🎧 Voice Channel",
                value=f"{getattr(before.channel, 'mention', getattr(before.channel, 'name', 'Unknown'))} ({getattr(before.channel, 'name', 'Unknown')})",
                inline=True,
            )

            # Include self-mute/self-deaf status if available
            if hasattr(before, "self_mute") and hasattr(before, "self_deaf"):
                embed.add_field(
                    name="⏱️ Status",
                    value=f"Muted: {'Yes' if before.self_mute else 'No'}\nDeafened: {'Yes' if before.self_deaf else 'No'}",
                    inline=True,
                )

            embed.set_thumbnail(url=_thumb_url(member))

            await log_channel.send(embed=embed, allowed_mentions=ALLOWED_NONE)
            print(f"✅ Logged voice channel leave: {_display_name(member)} from {getattr(before.channel, 'name', 'Unknown')}")

        # Member moved between voice channels
        elif getattr(before, "channel", None) and getattr(after, "channel", None) and before.channel != after.channel:
            embed = discord.Embed(
                title="🎤 Moved Voice Channels",
                color=_color("info"),
                timestamp=datetime.now(timezone.utc),
            )

            embed.add_field(
                name="👤 Member",
                value=f"{getattr(member, 'mention', _display_name(member))} ({_display_name(member)})\nID: {getattr(member, 'id', 'Unknown')}",
                inline=True,
            )

            embed.add_field(
                name="🔀 From",
                value=f"{getattr(before.channel, 'mention', getattr(before.channel, 'name', 'Unknown'))} ({getattr(before.channel, 'name', 'Unknown')})",
                inline=True,
            )

            embed.add_field(
                name="🔀 To",
                value=f"{getattr(after.channel, 'mention', getattr(after.channel, 'name', 'Unknown'))} ({getattr(after.channel, 'name', 'Unknown')})",
                inline=True,
            )

            embed.set_thumbnail(url=_thumb_url(member))

            await log_channel.send(embed=embed, allowed_mentions=ALLOWED_NONE)
            print(
                f"✅ Logged voice channel move: {_display_name(member)} from {getattr(before.channel, 'name', 'Unknown')} to {getattr(after.channel, 'name', 'Unknown')}"
            )

    except Exception as e:
        print(f"❌ Failed to log voice state update: {e!r}")


# ---- role changes (current) --------------------------------------------------

async def log_role_change(bot, action_type, moderator, target, role, reason=None):
    """
    Log role changes to the designated channel

    Args:
        bot: The Discord bot instance
        action_type: "Role Added" or "Role Removed"
        moderator: The user who performed the action (or None if automated)
        target: The user whose role was changed
        role: The role that was added/removed
        reason: Optional reason for the action
    """
    try:
        log_channel = await _get_log_channel(bot)
        if not log_channel:
            return

        action_type_str = str(action_type)
        color = _color("success") if "Added" in action_type_str else _color("warning")
        emoji = "➕" if "Added" in action_type_str else "➖"

        embed = discord.Embed(
            title=f"{emoji} {action_type}",
            color=color,
            timestamp=datetime.now(timezone.utc),
        )

        embed.add_field(
            name="👤 Target User",
            value=f"{getattr(target, 'mention', _display_name(target))} ({_display_name(target)})\nID: {getattr(target, 'id', 'Unknown')}",
            inline=True,
        )

        # Handle cases where moderator might be None (automated actions)
        if moderator:
            embed.add_field(
                name="👮 Performed By",
                value=f"{getattr(moderator, 'mention', _display_name(moderator))} ({_display_name(moderator)})\nID: {getattr(moderator, 'id', 'Unknown')}",
                inline=True,
            )
        else:
            embed.add_field(
                name="👮 Performed By",
                value="🤖 Automated System",
                inline=True,
            )

        embed.add_field(
            name="🎭 Role",
            value=f"{getattr(role, 'mention', getattr(role, 'name', 'Unknown'))} ({getattr(role, 'name', 'Unknown')})\nID: {getattr(role, 'id', 'Unknown')}",
            inline=True,
        )

        guild = getattr(target, "guild", None)
        embed.add_field(
            name="🏠 Server",
            value=f"{getattr(guild, 'name', 'Unknown')}\nID: {getattr(guild, 'id', 'Unknown')}",
            inline=True,
        )

        if reason:
            embed.add_field(
                name="📝 Reason",
                value=_truncate(reason, 1024),
                inline=False,
            )

        embed.set_thumbnail(url=_thumb_url(target))

        await log_channel.send(embed=embed, allowed_mentions=ALLOWED_NONE)
        print(f"✅ Logged role {action_type_str.lower()} for {_display_name(target)}: {getattr(role, 'name', 'Unknown')}")

    except Exception as e:
        print(f"❌ Failed to log role change: {e!r}")