
"""
Storage utility functions for the Discord bot
"""

import json
import os
import gzip
from datetime import datetime
from typing import Dict, Any, List, Optional

class Storage:
    def __init__(self, data_file: str = "economy_data.json"):
        self.data_file = data_file
        self.backup_file = f"{data_file}.gz"
    
    def load_data(self) -> Dict[str, Any]:
        """Load data from file"""
        if os.path.exists(self.data_file):
            try:
                with open(self.data_file, 'r') as f:
                    return json.load(f)
            except (json.JSONDecodeError, FileNotFoundError):
                # Try loading from backup
                return self._load_backup()
        return {}
    
    def save_data(self, data: Dict[str, Any]) -> None:
        """Save data to file with backup"""
        try:
            # Create backup first
            if os.path.exists(self.data_file):
                self._create_backup()
            
            # Save new data
            with open(self.data_file, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            print(f"Error saving data: {e}")
    
    def get_user_data(self, user_id: int) -> Dict[str, Any]:
        """Get user data with defaults"""
        data = self.load_data()
        user_str = str(user_id)
        
        if user_str not in data:
            data[user_str] = self.get_default_user_data()
            self.save_data(data)
        
        return data[user_str]
    
    def update_user_data(self, user_id: int, user_data: Dict[str, Any]) -> None:
        """Update user data"""
        data = self.load_data()
        data[str(user_id)] = user_data
        self.save_data(data)
    
    def get_default_user_data(self) -> Dict[str, Any]:
        """Get default user data structure"""
        return {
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
    
    def get_leaderboard(self, sort_by: str = "net_worth", limit: int = 10) -> List[Dict[str, Any]]:
        """Get leaderboard data"""
        data = self.load_data()
        leaderboard = []
        
        for user_id, user_data in data.items():
            value = 0
            if sort_by == "net_worth":
                value = user_data.get("wallet", 0) + user_data.get("bank", 0)
            elif sort_by == "debt":
                value = user_data.get("debt", 0)
            elif sort_by == "messages":
                value = user_data.get("total_messages", 0)
            
            if value > 0:
                leaderboard.append({
                    "user_id": user_id,
                    "value": value,
                    "data": user_data
                })
        
        leaderboard.sort(key=lambda x: x["value"], reverse=True)
        return leaderboard[:limit]
    
    def backup_data(self) -> bool:
        """Create backup of data"""
        return self._create_backup()
    
    def _create_backup(self) -> bool:
        """Create compressed backup"""
        try:
            if os.path.exists(self.data_file):
                with open(self.data_file, 'rb') as f_in:
                    with gzip.open(self.backup_file, 'wb') as f_out:
                        f_out.writelines(f_in)
                return True
        except Exception as e:
            print(f"Backup failed: {e}")
        return False
    
    def _load_backup(self) -> Dict[str, Any]:
        """Load from backup if main file fails"""
        try:
            if os.path.exists(self.backup_file):
                with gzip.open(self.backup_file, 'rt') as f:
                    return json.load(f)
        except Exception as e:
            print(f"Backup load failed: {e}")
        return {}

# Global storage instance
storage = Storage()
