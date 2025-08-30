"""
Configuration file for Discord moderation/economy bot
"""

import os

# Channel IDs - hardcoded for private server
MODERATION_LOG_CHANNEL_ID = 1356209346232451214
HARDCODED_AUTOROLE_ID = 1211306582076297226

# Admin Role ID - hardcoded for private server
ADMIN_ROLE_ID = 1211306443760869446

# Bot settings
COMMAND_PREFIX = os.getenv("COMMAND_PREFIX", "!")
MAX_REASON_LENGTH = 512
MAX_INVENTORY_SLOTS = 100  # Maximum items a user can hold in their inventory, use None for unlimited

# Embed colors
COLORS = {
    "success": 0x00ff00,
    "error": 0xff0000,
    "warning": 0xffff00,
    "info": 0x0099ff,
    "moderation": 0xff6600,
    "purple": 0x800080
}

# Bot owner ID
BOT_OWNER_ID = 959083770886111254

# Invite rewards channel
INVITE_REWARDS_CHANNEL_ID = int(os.getenv("INVITE_REWARDS_CHANNEL_ID", "1409169533037576272"))

# Economy logs channel
ECONOMY_LOG_CHANNEL_ID = int(os.getenv("ECONOMY_LOG_CHANNEL_ID", "1409170635313123358"))

# Chat rewards settings
CHAT_REWARDS_ENABLED = True
DAILY_MESSAGE_REWARDS = {
    15: 50,
    50: 150,
    100: 300,
    200: 600
}

# Invite reward milestones
INVITE_REWARDS = {
    5: 500,
    10: 1000,
    20: 2500,
    50: 6000,
    100: 15000,
    200: 35000,
    500: 100000
}

# Anti-spam settings
MIN_MESSAGE_LENGTH = 5
MAX_REPEATED_MESSAGES = 3
MESSAGE_SIMILARITY_THRESHOLD = 0.8

# Promotional message
PROMOTIONAL_MESSAGE = ""

# Fun command responses
EIGHTBALL_RESPONSES = [
    "Yes", "No", "Maybe", "Ask again later", "Definitely", "I don't think so",
    "Absolutely", "Not a chance", "It's possible", "Try again", "Without a doubt",
    "My sources say no", "Outlook not so good", "Very doubtful", "Signs point to yes",
    "Reply hazy, try again", "Better not tell you now", "Cannot predict now",
    "Don't count on it", "My reply is no"
]

INSULT_RESPONSES = [
    "You're about as useful as a screen door on a submarine!",
    "I'd agree with you but then we'd both be wrong.",
    "You're not stupid; you just have bad luck thinking.",
    "I'm not saying you're dumb, but you'd struggle to pour water out of a boot with instructions on the heel.",
    "You're the reason they put instructions on shampoo bottles.",
    "If ignorance is bliss, you must be the happiest person alive!"
]

COMPLIMENT_RESPONSES = [
    "You're absolutely amazing! ✨",
    "You light up every room you enter! 🌟",
    "You have the best laugh! 😄",
    "You're incredibly thoughtful! 💭",
    "You make everyone around you better! 🚀",
    "You're one of a kind! 🦄"
]

# Economy and Banking Settings
CURRENCY_NAME = "Roux"
BANK_NAME = "Basement Bank"

# Cooldowns (in seconds)
DAILY_COOLDOWN = 86400  # 24 hours
WORK_COOLDOWN = 3600    # 1 hour
BEG_COOLDOWN = 300      # 5 minutes

# Rewards
DAILY_REWARD = 500
WORK_MIN = 50
WORK_MAX = 200
BEG_MIN = 1
BEG_MAX = 50

# Gambling
GAMBLE_MIN = 10
GAMBLE_MAX = 1000

# Loan System
MAX_LOAN = 5000
LOAN_INTEREST = 0.05
LOAN_COOLDOWN = 86400

# **New Banking system configuration**
DAILY_INTEREST_RATE = 0.05       # 5% daily interest
BANK_UPGRADE_COST = 50000        # Base cost for bank upgrade
BANK_UPGRADE_MULTIPLIER = 2      # Cost multiplier per level

# **Stock market configuration**
STOCK_MIN_INVEST = 1000          # Minimum stock investment
STOCK_MAX_INVEST = 100000        # Maximum stock investment
STOCK_MIN_GAIN = 0.5             # Minimum multiplier (50% loss)
STOCK_MAX_GAIN = 1.0         # Maximum multiplier (100% gain)

# **Crypto configuration**
CRYPTO_MIN_INVEST = 500          # Minimum crypto investment
CRYPTO_MAX_INVEST = 50000        # Maximum crypto investment
CRYPTO_WIN_CHANCE = 0.3         # 40% chance to profit

# **Insurance configuration**
INSURANCE_COST = 10000           # Cost of insurance
INSURANCE_DURATION = 24          # Duration in hours

# Shop items
SHOP_ITEMS = {
    "Laptop": 1000,
    "Gaming Chair": 750,
    "Car": 5000,
    "Motorcycle": 3000,
    "House": 20000,
    "Mansion": 50000,
    "Private Jet": 100000,
    "Smartphone": 800,
    "Tablet": 1200,
    "Headphones": 400,
    "Smartwatch": 600,
    "Bicycle": 250,
    "Scooter": 350,
    "Camera": 900,
    "TV": 1500,
    "Fridge": 1200,
    "Microwave": 300,
    "Desk": 200,
    "Bookshelf": 150,
    "Painting": 500,
    "Pet Dog": 2000,
    "Pet Cat": 1800
}
