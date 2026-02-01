import requests
import json
from database.db import Database
from core.utils import generate_device_info

class AssetsManager:
    def __init__(self, db: Database):
        self.db = db

    def fetch_user_agents(self, limit=5):
        # For now, just generate random ones from a base list if fetching from web is complex
        base_uas = [
            "Instagram 269.0.0.18.75 Android (26/8.0.0; 480dpi; 1080x1920; samsung; SM-G960F; hero2lte; samsungexynos9810; en_US; 437637823)",
            "Instagram 270.0.0.13.84 Android (29/10; 420dpi; 1080x2260; samsung; SM-G991B; o1s; samsungexynos2100; en_US; 445673823)",
            "Instagram 250.0.0.21.96 Android (28/9.0; 420dpi; 1080x2260; samsung; SM-G970F; beyond1; samsungexynos9820; en_US; 345673823)",
            "Instagram 280.0.0.10.100 Android (31/12; 480dpi; 1080x2400; samsung; SM-S901B; r0s; samsungexynos2200; en_US; 545673823)"
        ]
        
        added_count = 0
        import random
        for _ in range(limit):
            ua = random.choice(base_uas)
            # Add some randomness to make them unique-ish
            ua = ua.replace("en_US", f"en_{random.choice(['US', 'GB', 'CA', 'AU'])}")
            if self.db.add_user_agent(ua):
                added_count += 1
        return added_count

    def generate_fingerprints(self, count=5):
        """Generates N new random device fingerprints."""
        for _ in range(count):
            dev_info = generate_device_info()
            # Create a readable name
            name = f"{dev_info.get('manufacturer', 'Unknown')} {dev_info.get('model', 'Device')}"
            self.db.add_fingerprint(name, json.dumps(dev_info))
        return count
