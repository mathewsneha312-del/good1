"""
URL whitelist filtering system for Discord moderation bot
"""

import discord
from discord import app_commands
from discord.ext import commands
import json
import re
from typing import Set
from urllib.parse import urlparse
from config import COLORS
from utils.permissions import require_admin_role
from utils.logging import log_message_deletion

WHITELIST_FILE = "whitelist.json"


def load_whitelist() -> Set[str]:
    """Load whitelist from JSON file"""
    try:
        with open(WHITELIST_FILE, 'r') as f:
            data = json.load(f)
            return set(data.get('domains', []))
    except FileNotFoundError:
        # Create default whitelist
        default_whitelist = {
            'domains': [
                'discord.com',
                'discord.gg',
                'discordapp.com',
                'youtube.com',
                'youtu.be',
                'github.com',
                'stackoverflow.com',
                'google.com',
                'wikipedia.org'
            ]
        }
        save_whitelist(set(default_whitelist['domains']))
        return set(default_whitelist['domains'])
    except Exception as e:
        print(f"Error loading whitelist: {e}")
        return set()


def save_whitelist(whitelist: Set[str]) -> bool:
    """Save whitelist to JSON file"""
    try:
        with open(WHITELIST_FILE, 'w') as f:
            json.dump({'domains': list(whitelist)}, f, indent=2)
        return True
    except Exception as e:
        print(f"Error saving whitelist: {e}")
        return False


def extract_domains(text: str) -> Set[str]:
    """Extract domains from text"""
    url_pattern = r'https?://(?:[-\w.])+(?:\.[a-zA-Z]{2,})+(?:/[^\s]*)?'
    urls = re.findall(url_pattern, text)

    domains = set()
    for url in urls:
        try:
            parsed = urlparse(url)
            domain = parsed.netloc.lower()
            if domain.startswith('www.'):
                domain = domain[4:]
            domains.add(domain)
        except Exception:
            continue

    return domains


def is_allowed(domain: str, whitelist: Set[str]) -> bool:
    """Check if domain is allowed"""
    domain = domain.lower()

    if domain in whitelist:
        return True

    for allowed in whitelist:
        if domain.endswith('.' + allowed):
            return True

    return False


class WhitelistCog(commands.Cog):
    """URL whitelist filtering system"""

    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.whitelist: Set[str] = load_whitelist()
        print(f"✅ Loaded {len(self.whitelist)} domains in whitelist")

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        """Check messages for non-whitelisted domains"""
        if not message.guild or message.author.bot or not message.content:
            return

        if message.author.guild_permissions.administrator:
            return

        domains = extract_domains(message.content)
        if not domains:
            return

        disallowed = [d for d in domains if not is_allowed(d, self.whitelist)]
        if not disallowed:
            return

        try:
            await log_message_deletion(self.bot, message, f"Non-whitelisted domains: {', '.join(disallowed)}")
            await message.delete()

            embed = discord.Embed(
                title="🚫 Message Deleted",
                description=f"Your message contained disallowed domains: `{', '.join(disallowed)}`",
                color=COLORS["error"]
            )
            embed.add_field(
                name="📋 Note",
                value="Only whitelisted domains are allowed in this server.",
                inline=False
            )

            try:
                await message.channel.send(f"{message.author.mention}", embed=embed, delete_after=10)
            except Exception:
                pass

            print(f"🚫 Deleted message from {message.author.name} containing: {', '.join(disallowed)}")

        except (discord.Forbidden, discord.HTTPException, discord.NotFound):
            print(f"⚠️ Could not delete message from {message.author.name} containing: {', '.join(disallowed)}")

    @app_commands.command(name="whitelist_show", description="Show current whitelisted domains.")
    @require_admin_role
    async def show_whitelist(self, interaction: discord.Interaction):
        """Show current whitelist"""
        if not self.whitelist:
            embed = discord.Embed(
                title="📋 Domain Whitelist",
                description="No domains are currently whitelisted.",
                color=COLORS["warning"]
            )
        else:
            domains_list = sorted(list(self.whitelist))
            chunk_size = 20
            chunks = [domains_list[i:i+chunk_size] for i in range(0, len(domains_list), chunk_size)]

            embed = discord.Embed(
                title="📋 Domain Whitelist",
                description=f"**Total: {len(self.whitelist)} domains**",
                color=COLORS["info"]
            )

            for i, chunk in enumerate(chunks[:5]):
                chunk_text = "\n".join(f"• {domain}" for domain in chunk)
                embed.add_field(
                    name=f"Domains {i*chunk_size + 1}-{min((i+1)*chunk_size, len(domains_list))}",
                    value=chunk_text,
                    inline=True
                )

            if len(chunks) > 5:
                embed.add_field(
                    name="...",
                    value=f"And {len(domains_list) - 100} more domains",
                    inline=False
                )

        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="whitelist_add", description="Add a domain to the whitelist.")
    @app_commands.describe(domain="Domain to add to whitelist (e.g., example.com)")
    @require_admin_role
    async def add_whitelist(self, interaction: discord.Interaction, domain: str):
        """Add domain to whitelist"""
        domain = domain.lower().strip()

        if domain.startswith(('http://', 'https://')):
            domain = urlparse(domain).netloc

        if domain.startswith('www.'):
            domain = domain[4:]

        if not re.match(r'^[a-zA-Z0-9]([a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?(\.[a-zA-Z0-9]([a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?)*$', domain):
            embed = discord.Embed(
                title="❌ Invalid Domain",
                description="Please provide a valid domain name (e.g., example.com)",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        if domain in self.whitelist:
            embed = discord.Embed(
                title="⚠️ Domain Already Whitelisted",
                description=f"`{domain}` is already in the whitelist.",
                color=COLORS["warning"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        self.whitelist.add(domain)
        if save_whitelist(self.whitelist):
            embed = discord.Embed(
                title="✅ Domain Added",
                description=f"Successfully added `{domain}` to the whitelist.",
                color=COLORS["success"]
            )
            await interaction.response.send_message(embed=embed)
            print(f"✅ Added {domain} to whitelist")
        else:
            embed = discord.Embed(
                title="❌ Save Error",
                description="Failed to save whitelist to file.",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="whitelist_remove", description="Remove a domain from the whitelist.")
    @app_commands.describe(domain="Domain to remove from whitelist")
    @require_admin_role
    async def remove_whitelist(self, interaction: discord.Interaction, domain: str):
        """Remove domain from whitelist"""
        domain = domain.lower().strip()

        if domain.startswith(('http://', 'https://')):
            domain = urlparse(domain).netloc

        if domain.startswith('www.'):
            domain = domain[4:]

        if domain not in self.whitelist:
            embed = discord.Embed(
                title="❌ Domain Not Found",
                description=f"`{domain}` is not in the whitelist.",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        self.whitelist.remove(domain)
        if save_whitelist(self.whitelist):
            embed = discord.Embed(
                title="✅ Domain Removed",
                description=f"Successfully removed `{domain}` from the whitelist.",
                color=COLORS["success"]
            )
            await interaction.response.send_message(embed=embed)
            print(f"✅ Removed {domain} from whitelist")
        else:
            embed = discord.Embed(
                title="❌ Save Error",
                description="Failed to save whitelist to file.",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)


async def setup(bot):
    """Load the cog"""
    await bot.add_cog(WhitelistCog(bot))
