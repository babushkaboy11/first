import random
import time

def human_type_delay(text: str, min_delay=0.1, max_delay=0.3):
    """
    Simulates human typing delay for a given text.
    Actually returns the total delay time (simulated), 
    or can be used to sleep per char if needed in a loop.
    Here we just calculate a realistic delay to sleep before sending.
    """
    total_delay = 0
    for char in text:
        delay = random.uniform(min_delay, max_delay)
        total_delay += delay
    return total_delay

import requests

try:
    from instagrapi import Client
except ImportError:
    pass

def generate_device_info():
    """
    Generates a unique device configuration for Android emulation.
    This helps in avoiding detection by looking like different physical devices.
    """
    # instagrapi has built-in device generation, but we can customize it or just use it.
    # For now, we will use a simple wrapper around client's device settings
    
    android_versions = [28, 29, 30, 31, 32, 33]
    models = [
        'Samsung Galaxy S22', 'Google Pixel 6', 'OnePlus 9', 
        'Xiaomi Mi 11', 'Samsung Galaxy S21', 'Google Pixel 7'
    ]
    
    # Random selection (Mock implementation for concept)
    # In real instagrapi usage, we set device settings on the client
    return {
        "app_version": "269.0.0.18.75",
        "android_version": random.choice(android_versions),
        "android_release": "13.0",
        "dpi": "420dpi",
        "resolution": "1080x2400",
        "manufacturer": "Samsung",
        "device": random.choice(models),
        "model": random.choice(models),
        "cpu": "samsungexynos",
        "version_code": "314159265"
    }

def get_proxy_region(proxy_url):
    """
    Checks the region of the proxy using ip-api.com
    Returns: "Country - Region" or "Error"
    """
    if not proxy_url:
        return None
        
    try:
        # Convert socks5://user:pass@host:port to dict for requests
        # requests support: proxies={'http': 'socks5://...', 'https': 'socks5://...'}
        # provided 'requests[socks]' is installed
        
        proxies = {
            'http': proxy_url,
            'https': proxy_url
        }
        
        # Simple timeout to not block too long
        print(f"DEBUG: Requesting ip-api.com with proxy {proxy_url}...")
        response = requests.get("http://ip-api.com/json", proxies=proxies, timeout=10)
        print(f"DEBUG: Response status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            if data.get('status') == 'success':
                return f"{data.get('countryCode')} - {data.get('regionName')}"
            else:
                return f"Error: {data.get('message', 'Unknown')}"
        return f"Error: Status {response.status_code}"
    except Exception as e:
        print(f"DEBUG: Proxy Check Error: {e}")
        return f"Dead: {str(e)[:20]}"

def get_proxy_dict(proxy_string: str):
    """
    Converts 'user:pass@ip:port' or 'ip:port' to dictionary format for requests
    """
    if not proxy_string:
        return None
    
    if "http" not in proxy_string:
        proxy_string = f"http://{proxy_string}"
        
    return {
        "http": proxy_string,
        "https": proxy_string
    }
