import getpass
from database.db import Database
from instagrapi import Client
from core.utils import generate_device_info

def main():
    print("=== Add Instagram Account ===")
    username = input("Username: ")
    password = getpass.getpass("Password: ")
    proxy = input("Proxy (url or empty): ")
    
    print("Testing login...")
    cl = Client()
    if proxy:
        cl.set_proxy(proxy)
        
    try:
        cl.login(username, password)
        print("Login successful!")
        
        db = Database()
        device = generate_device_info()
        
        if db.add_account(username, password, proxy if proxy else None, None, device):
            print(f"Account {username} saved to database.")
        else:
            print("Failed to save to database.")
            
    except Exception as e:
        print(f"Login failed: {e}")
        print("Account NOT saved.")

if __name__ == "__main__":
    main()
