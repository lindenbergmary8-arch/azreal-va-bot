# Admin role management and authorization
import json
import os
from typing import Dict, List

ADMINS_FILE = "data/admins.json"

def load_admins() -> Dict:
    """Load admin configuration from admins.json."""
    try:
        if not os.path.exists(ADMINS_FILE):
            raise FileNotFoundError(f"Admin configuration file not found: {ADMINS_FILE}")
        
        with open(ADMINS_FILE, 'r') as f:
            admins_data = json.load(f)
        
        # Validate structure
        if "super_admins" not in admins_data or "admins" not in admins_data:
            raise ValueError("Invalid admins.json structure. Must contain 'super_admins' and 'admins' keys.")
        
        return admins_data
    except FileNotFoundError as e:
        print(f"ERROR: {e}")
        print("Please create data/admins.json with the following structure:")
        print('{"super_admins": [YOUR_TELEGRAM_ID], "admins": []}')
        raise
    except json.JSONDecodeError as e:
        print(f"ERROR: Invalid JSON in {ADMINS_FILE}: {e}")
        raise
    except Exception as e:
        print(f"ERROR loading admin configuration: {e}")
        raise

def save_admins(admins_data: Dict) -> None:
    """Save admin configuration to admins.json."""
    try:
        with open(ADMINS_FILE, 'w') as f:
            json.dump(admins_data, f, indent=2)
    except Exception as e:
        print(f"ERROR saving admin configuration: {e}")
        raise


def is_admin(user_id: int) -> bool:
    """Check if user has admin or super admin privileges."""
    try:
        admins_data = load_admins()
        return user_id in admins_data["super_admins"] or user_id in admins_data["admins"]
    except Exception:
        return False

def is_super_admin(user_id: int) -> bool:
    """Check if user has super admin privileges."""
    try:
        admins_data = load_admins()
        return user_id in admins_data["super_admins"]
    except Exception:
        return False

def add_admin(user_id: int, role: str) -> bool:
    """
    Add new admin with specified role (admin or super_admin).
    Returns True if successful, False otherwise.
    """
    try:
        if role not in ["admin", "super_admin"]:
            print(f"ERROR: Invalid role '{role}'. Must be 'admin' or 'super_admin'.")
            return False
        
        admins_data = load_admins()
        
        # Check if already exists
        if user_id in admins_data["super_admins"] or user_id in admins_data["admins"]:
            print(f"User {user_id} is already an admin.")
            return False
        
        # Add to appropriate list
        if role == "super_admin":
            admins_data["super_admins"].append(user_id)
        else:
            admins_data["admins"].append(user_id)
        
        save_admins(admins_data)
        return True
    except Exception as e:
        print(f"ERROR adding admin: {e}")
        return False

def remove_admin(user_id: int) -> bool:
    """
    Remove admin privileges from user.
    Returns True if successful, False otherwise.
    """
    try:
        admins_data = load_admins()
        removed = False
        
        if user_id in admins_data["super_admins"]:
            admins_data["super_admins"].remove(user_id)
            removed = True
        
        if user_id in admins_data["admins"]:
            admins_data["admins"].remove(user_id)
            removed = True
        
        if removed:
            save_admins(admins_data)
            return True
        else:
            print(f"User {user_id} is not an admin.")
            return False
    except Exception as e:
        print(f"ERROR removing admin: {e}")
        return False

def get_all_admins() -> Dict:
    """Get dictionary of all admins and super admins."""
    try:
        return load_admins()
    except Exception:
        return {"super_admins": [], "admins": []}
