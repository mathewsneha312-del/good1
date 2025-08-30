
"""
Enhanced error handling for Discord bot commands
"""

import discord
from discord.ext import commands
import difflib
from config import COLORS

# All available prefix commands
PREFIX_COMMANDS = [
    "balance", "bal", "daily", "work", "job", "beg", "plead", "give", "gamble",
    "leaderboard", "lb", "cooldowns", "cd", "deposit", "dep", "withdraw", "wd",
    "loan", "repay", "interest", "bankupgrade", "help", "ping", "userinfo",
    "serverinfo", "ban", "kick", "mute", "unmute", "clear", "purge"
]

# Command aliases
COMMAND_ALIASES = {
    "bal": "balance",
    "d": "daily", 
    "job": "work",
    "plead": "beg",
    "lb": "leaderboard",
    "cd": "cooldowns",
    "dep": "deposit",
    "wd": "withdraw"
}

# Add plural forms
PLURAL_COMMANDS = [cmd + "s" for cmd in PREFIX_COMMANDS if not cmd.endswith("s")]
ALL_COMMANDS = PREFIX_COMMANDS + PLURAL_COMMANDS + list(COMMAND_ALIASES.keys())

def get_command_suggestions(cmd_name: str, max_suggestions: int = 3):
    """Get command suggestions based on similarity"""
    suggestions = difflib.get_close_matches(
        cmd_name.lower(), 
        ALL_COMMANDS, 
        n=max_suggestions, 
        cutoff=0.6
    )
    return suggestions

class ErrorHandlerCog(commands.Cog):
    """Enhanced command error handler with better suggestions"""

    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_command_error(self, ctx, error):
        # Only handle CommandNotFound errors
        if not isinstance(error, commands.CommandNotFound):
            return
        if hasattr(error, 'handled'):
            return

        message_content = ctx.message.content.strip()
        prefix = ctx.prefix

        if not message_content.startswith(prefix):
            return

        # Extract mistyped command
        parts = message_content[len(prefix):].split()
        if not parts:
            return
            
        cmd_name = parts[0]
        args = parts[1:]

        # Get suggestions
        suggestions = get_command_suggestions(cmd_name, 3)

        if suggestions:
            # Create suggestion text
            suggestions_text = ", ".join(f"`{prefix}{s}`" for s in suggestions)
            description = f"**Command not found:** `{prefix}{cmd_name}`\n\n"
            description += f"**Did you mean:** {suggestions_text}?"

            # Add example with args if provided
            if args and suggestions:
                args_str = " ".join(args)
                description += f"\n\n**Try:** `{prefix}{suggestions[0]} {args_str}`"

            embed = discord.Embed(
                title="❓ Command Not Found",
                description=description,
                color=COLORS["warning"]
            )
            embed.set_footer(text="Type !help to see all available commands")
            
            try:
                await ctx.send(embed=embed, delete_after=10)
            except Exception:
                pass

        # Mark error as handled
        error.handled = True

async def setup(bot):
    """Load the ErrorHandler cog"""
    await bot.add_cog(ErrorHandlerCog(bot))
