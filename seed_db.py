from database.db import Database
from core.proxy_manager import ProxyManager
import json

def seed_data():
    db = Database()
    pm = ProxyManager(db)
    
    print("Parsing proxies...")
    proxies = pm.parse_and_save_proxies()
    print(f"Found {len(proxies)} proxies.")
    
    # Save all proxies to DB
    for p in proxies:
        db.add_proxy(p)
    print("Proxies saved to database.")
    
    # Check if dummy account exists
    accounts = db.get_active_accounts()
    if not accounts:
        print("Creating dummy account...")
        proxy = proxies[0] if proxies else None
        
        # Simple dummy device settings
        device_settings = {
            "app_version": "269.0.0.18.75",
            "android_version": 26,
            "android_release": "8.0.0",
            "dpi": "480dpi",
            "resolution": "1080x1920",
            "manufacturer": "Samsung",
            "device": "SM-G960F",
            "model": "Galaxy S9",
            "cpu": "exynos9810",
            "version_code": "314572800"
        }
        
        db.add_account(
            username="test_user_demo", 
            password="demo_password_123", 
            proxy=proxy, 
            user_agent="Instagram 269.0.0.18.75 Android (26/8.0.0; 480dpi; 1080x1920; Samsung; SM-G960F; starlte; exynos9810; en_US; 314572800)",
            device_settings=device_settings
        )
        print("Dummy account created: test_user_demo")
    else:
        print("Accounts already exist.")

if __name__ == "__main__":
    seed_data()
