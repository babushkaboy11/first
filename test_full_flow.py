import time
import logging
import threading
from database.db import Database
from core.engine import BotManager

# Setup logging to console
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

def test_full_flow():
    print("=== STARTING FULL FLOW TEST ===")
    
    # 1. Setup DB
    db = Database("test_ig_parser.db")
    # Clean previous test data
    conn = db.get_connection()
    conn.execute("DELETE FROM leads")
    conn.execute("DELETE FROM accounts")
    conn.commit()
    conn.close()
    
    # 2. Add Mock Account
    print("Adding mock account...")
    db.add_account("test_bot_1", "password123", None, "UserAgent1", None)
    
    # 3. Initialize Manager
    manager = BotManager(db)
    manager.load_accounts()
    
    if not manager.bots:
        print("ERROR: No bots loaded!")
        return

    # Enable simulation mode via DB setting
    db.set_setting("simulation_mode", "true")

    # 4. Start Multiple Tasks
    targets = ["target_1", "target_2", "target_3"]
    print(f"Starting tasks for: {targets}")
    
    for t in targets:
        res = manager.start_parsing(t, mode="followers")
        print(f"Task start request for {t}: {res}")

    # 5. Monitor Loop
    print("\n=== MONITORING STATUS ===")
    for i in range(40): # Monitor for 40 seconds
        statuses = []
        for t in targets:
            status = manager.tasks_status.get(t, {}).get('status', 'Not Found')
            
            # Find bot status if running
            bot_status = ""
            for bot in manager.bots:
                if bot.current_target == t:
                    bot_status = f"[{bot.status}]"
            
            statuses.append(f"{t}: {status} {bot_status}")
            
        print(f"Time {i}s: | " + " | ".join(statuses))
        
        # Check DB count
        leads_count = db.get_connection().execute("SELECT COUNT(*) FROM leads").fetchone()[0]
        print(f"   Leads collected: {leads_count}")
        
        # Check if all completed
        if all(manager.tasks_status.get(t, {}).get('status') == 'Completed' for t in targets):
            print("All tasks completed!")
            break
            
        time.sleep(1)

    # 6. Final Report
    print("\n=== FINAL REPORT ===")
    print("Task Statuses:", manager.tasks_status)
    leads = db.get_connection().execute("SELECT username, source_target FROM leads").fetchall()
    print(f"Total Leads: {len(leads)}")
    for l in leads:
        print(f" - {l[0]} (from {l[1]})")

    manager.stop_all()
    print("Test Finished.")

if __name__ == "__main__":
    test_full_flow()
