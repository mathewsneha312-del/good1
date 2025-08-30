
"""
Economy utility functions for the Discord bot
"""

import json
import os
from datetime import datetime, timedelta
from typing import Dict, Any, List, Tuple, Optional

ECONOMY_DATA_FILE = "economy_data.json"

def load_economy_data() -> Dict[str, Any]:
    """Load economy data from file"""
    if os.path.exists(ECONOMY_DATA_FILE):
        try:
            with open(ECONOMY_DATA_FILE, 'r') as f:
                return json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            return {}
    return {}

def save_economy_data(data: Dict[str, Any]) -> None:
    """Save economy data to file"""
    try:
        with open(ECONOMY_DATA_FILE, 'w') as f:
            json.dump(data, f, indent=2)
    except Exception as e:
        print(f"Error saving economy data: {e}")

def get_user_data(user_id: int) -> Dict[str, Any]:
    """Get user data with default values"""
    data = load_economy_data()
    user_str = str(user_id)

    if user_str not in data:
        data[user_str] = {
            "wallet": 0,
            "bank": 0,
            "loan": 0,
            "debt": 0,
            "inventory": {},
            "last_daily": None,
            "last_work": None,
            "last_beg": None,
            "last_loan": None,
            "last_interest": None,
            "invites": 0,
            "daily_messages": 0,
            "total_messages": 0,
            "weekly_messages": 0,
            "last_message_date": None,
            "last_weekly_reset": None,
            "recent_messages": [],
            "claimed_chat_rewards": [],
            "stats": {
                "total_gambled": 0,
                "total_won": 0,
                "total_lost": 0,
                "crimes_committed": 0,
                "successful_crimes": 0,
                "times_jailed": 0,
                "times_robbed": 0
            }
        }
        save_economy_data(data)

    return data[user_str]

def update_user_data(user_id: int, user_data: Dict[str, Any]) -> None:
    """Update user data in the economy system"""
    data = load_economy_data()
    user_str = str(user_id)
    data[user_str] = user_data
    save_economy_data(data)

def check_cooldown(last_time_str: Optional[str], cooldown_seconds: int) -> bool:
    """Check if cooldown has passed"""
    if not last_time_str:
        return True

    try:
        last_time = datetime.fromisoformat(last_time_str)
        return (datetime.now() - last_time).total_seconds() >= cooldown_seconds
    except (ValueError, TypeError):
        return True

def get_cooldown_remaining(last_time_str: Optional[str], cooldown_seconds: int) -> str:
    """Get remaining cooldown time as formatted string"""
    if not last_time_str:
        return "Ready!"

    try:
        last_time = datetime.fromisoformat(last_time_str)
        elapsed = (datetime.now() - last_time).total_seconds()
        remaining = max(0, cooldown_seconds - elapsed)

        if remaining <= 0:
            return "Ready!"

        return format_time(remaining)
    except (ValueError, TypeError):
        return "Ready!"

def format_time(seconds) -> str:
    """Format seconds into human readable time"""
    try:
        seconds = float(seconds)
    except (ValueError, TypeError):
        return "Ready!"
        
    if seconds <= 0:
        return "Ready!"

    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)

    if hours > 0:
        return f"{hours}h {minutes}m {secs}s"
    elif minutes > 0:
        return f"{minutes}m {secs}s"
    else:
        return f"{secs}s"

def get_leaderboard(limit: int = 10) -> List[Tuple[int, int]]:
    """Get economy leaderboard by total money"""
    data = load_economy_data()
    leaderboard = []

    for user_id, user_data in data.items():
        wallet = user_data.get("wallet", 0)
        bank = user_data.get("bank", 0)
        total = wallet + bank

        if total > 0:
            leaderboard.append((int(user_id), total))

    leaderboard.sort(key=lambda x: x[1], reverse=True)
    return leaderboard[:limit]

def can_afford(user_data: Dict[str, Any], amount: int, allow_debt: bool = False) -> bool:
    """Check if user can afford an amount"""
    wallet = user_data.get("wallet", 0)

    if wallet >= amount:
        return True

    if allow_debt:
        # Allow going into debt up to a certain limit
        current_debt = user_data.get("debt", 0)
        max_debt = 10000  # Maximum debt allowed
        needed_debt = amount - wallet

        return (current_debt + needed_debt) <= max_debt

    return False

def deduct_money(user_data: Dict[str, Any], amount: int, allow_debt: bool = False) -> bool:
    """Deduct money from user, potentially going into debt"""
    wallet = user_data.get("wallet", 0)

    if wallet >= amount:
        user_data["wallet"] = wallet - amount
        return True

    if allow_debt:
        shortage = amount - wallet
        user_data["wallet"] = 0
        user_data["debt"] = user_data.get("debt", 0) + shortage
        user_data["debt_level"] = get_debt_level(user_data["debt"])
        return True

    return False

def get_debt_level(debt: float) -> str:
    """Determine debt level based on amount"""
    if debt <= 0:
        return "none"
    elif debt < 500:
        return "low"
    elif debt < 2000:
        return "medium"
    elif debt < 5000:
        return "high"
    else:
        return "critical"

def process_debt(user_data: Dict[str, Any]) -> Dict[str, Any]:
    """Process debt interest and penalties"""
    debt = user_data.get("debt", 0)
    if debt <= 0:
        return user_data

    last_update = user_data.get("last_debt_update")
    current_time = datetime.now()

    if last_update:
        try:
            last_datetime = datetime.fromisoformat(last_update)
            days_passed = (current_time - last_datetime).days

            if days_passed > 0:
                # Apply daily interest
                interest_rate = user_data.get("debt_interest_rate", 0.05)
                new_debt = debt * (1 + interest_rate) ** days_passed
                user_data["debt"] = round(new_debt, 2)

                # Update overdue days
                user_data["overdue_days"] = user_data.get("overdue_days", 0) + days_passed

                # Update debt level
                user_data["debt_level"] = get_debt_level(user_data["debt"])
        except:
            pass

    user_data["last_debt_update"] = current_time.isoformat()
    return user_data

def backup_economy_data() -> bool:
    """Create backup of economy data"""
    try:
        import shutil
        if os.path.exists(ECONOMY_DATA_FILE):
            backup_name = f"{ECONOMY_DATA_FILE}.backup.{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            shutil.copy2(ECONOMY_DATA_FILE, backup_name)
            return True
    except Exception as e:
        print(f"Backup failed: {e}")
    return False

def update_message_tracking(user_id: int, message_content: str = None) -> Dict[str, Any]:
    """Update message tracking for chat rewards"""
    user_data = get_user_data(user_id)
    current_date = datetime.now().date()
    
    # Initialize tracking if not exists
    if "last_message_date" not in user_data or user_data["last_message_date"] is None:
        user_data["last_message_date"] = current_date.isoformat()
        user_data["daily_messages"] = 0
        user_data["recent_messages"] = []
    
    last_date = datetime.fromisoformat(user_data["last_message_date"]).date()
    
    # Reset daily count if new day
    if current_date > last_date:
        user_data["daily_messages"] = 0
        user_data["last_message_date"] = current_date.isoformat()
        user_data["claimed_chat_rewards"] = []  # Reset daily rewards
    
    # Increment counters
    user_data["daily_messages"] = user_data.get("daily_messages", 0) + 1
    user_data["total_messages"] = user_data.get("total_messages", 0) + 1
    user_data["weekly_messages"] = user_data.get("weekly_messages", 0) + 1
    
    # Update recent messages (keep last 10)
    recent = user_data.get("recent_messages", [])
    if message_content:
        recent.append(message_content[:50])  # Store first 50 chars
    user_data["recent_messages"] = recent[-10:]
    
    # Weekly reset check
    last_weekly = user_data.get("last_weekly_reset")
    if last_weekly:
        try:
            last_weekly_date = datetime.fromisoformat(last_weekly).date()
            if (current_date - last_weekly_date).days >= 7:
                user_data["weekly_messages"] = 1
                user_data["last_weekly_reset"] = current_date.isoformat()
        except (ValueError, TypeError):
            user_data["last_weekly_reset"] = current_date.isoformat()
    else:
        user_data["last_weekly_reset"] = current_date.isoformat()
    
    update_user_data(user_id, user_data)
    return user_data

def check_chat_rewards(user_data: Dict[str, Any]) -> List[Tuple[int, int]]:
    """Check for available chat rewards"""
    from config import DAILY_MESSAGE_REWARDS
    
    daily_messages = user_data.get("daily_messages", 0)
    claimed_rewards = user_data.get("claimed_chat_rewards", [])
    available_rewards = []
    
    for milestone, reward in DAILY_MESSAGE_REWARDS.items():
        if daily_messages >= milestone and milestone not in claimed_rewards:
            available_rewards.append((milestone, reward))
    
    return available_rewards

def get_messages_leaderboard(limit: int = 10) -> List[Tuple[int, int]]:
    """Get messages leaderboard"""
    data = load_economy_data()
    leaderboard = []
    
    for user_id, user_data in data.items():
        weekly_messages = user_data.get("weekly_messages", 0)
        if weekly_messages > 0:
            leaderboard.append((int(user_id), weekly_messages))
    
    leaderboard.sort(key=lambda x: x[1], reverse=True)
    return leaderboard[:limit]

def reset_weekly_messages():
    """Reset weekly message counts for all users"""
    data = load_economy_data()
    for user_data in data.values():
        user_data["weekly_messages"] = 0
        user_data["last_weekly_reset"] = datetime.now().date().isoformat()
    save_economy_data(data)

def add_item_to_inventory(user_id: int, item_name: str, quantity: int = 1) -> Dict[str, Any]:
    """
    Add an item to a user's inventory.
    Creates the item entry if it doesn't exist.
    Returns the updated user data.
    """
    user_data = get_user_data(user_id)
    inventory = user_data.get("inventory", {})

    # Add or update the item quantity
    inventory[item_name] = inventory.get(item_name, 0) + quantity
    user_data["inventory"] = inventory

    update_user_data(user_id, user_data)
    return user_data
