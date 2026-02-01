import sqlite3
import json
import os
import sys
from datetime import datetime
from threading import Lock
from typing import List, Dict, Optional, Any

def get_base_path():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

class Database:
    def __init__(self, db_name: str = "ig_parser.db"):
        self.db_path = os.path.join(get_base_path(), db_name)
        print(f"DEBUG: Connecting to database at {self.db_path}")
        self.lock = Lock()
        self.init_db()

    def get_connection(self):
        return sqlite3.connect(self.db_path, check_same_thread=False)

    def init_db(self):
        """Initialize database tables"""
        with self.lock:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # Accounts table
            cursor.execute('''
            CREATE TABLE IF NOT EXISTS accounts (
                username TEXT PRIMARY KEY,
                password TEXT NOT NULL,
                proxy TEXT,
                user_agent TEXT,
                device_settings TEXT,
                status TEXT DEFAULT 'active',
                last_used TIMESTAMP,
                error_log TEXT
            )
            ''')

            # Targets table (Sources to scrape from)
            cursor.execute('''
            CREATE TABLE IF NOT EXISTS targets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL,
                source_type TEXT DEFAULT 'followers', -- followers, following, hashtag, location
                status TEXT DEFAULT 'pending', -- pending, processing, completed, paused
                cursor TEXT, -- Pagination cursor
                total_parsed INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            ''')

            # Leads table (Collected data)
            cursor.execute('''
            CREATE TABLE IF NOT EXISTS leads (
                user_id TEXT PRIMARY KEY,
                username TEXT NOT NULL,
                full_name TEXT,
                email TEXT,
                phone TEXT,
                category TEXT,
                biography TEXT,
                follower_count INTEGER,
                is_private BOOLEAN,
                source_target TEXT,
                collected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                account_created_at TEXT, -- New column
                account_status TEXT DEFAULT 'Active', -- New column
                notes TEXT -- New column
            )
            ''')
            
            # Migration for existing table
            try:
                cursor.execute("ALTER TABLE leads ADD COLUMN account_created_at TEXT")
            except: pass
            try:
                cursor.execute("ALTER TABLE leads ADD COLUMN account_status TEXT DEFAULT 'Active'")
            except: pass
            try:
                cursor.execute("ALTER TABLE leads ADD COLUMN notes TEXT")
            except: pass
            
            # Settings table
            cursor.execute('''
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT
            )
            ''')
            
            # Proxies table
            cursor.execute('''
            CREATE TABLE IF NOT EXISTS proxies (
                url TEXT PRIMARY KEY,
                status TEXT DEFAULT 'active', -- active, banned, slow
                region TEXT,
                last_used TIMESTAMP,
                error_count INTEGER DEFAULT 0
            )
            ''')
            
            # User Agents table
            cursor.execute('''
            CREATE TABLE IF NOT EXISTS user_agents (
                ua_string TEXT PRIMARY KEY,
                platform TEXT, -- android, ios
                added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            ''')

            # Fingerprints table (Device profiles)
            cursor.execute('''
            CREATE TABLE IF NOT EXISTS fingerprints (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                device_name TEXT,
                device_info_json TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            ''')

            # App Settings (Persistence)
            cursor.execute('''
            CREATE TABLE IF NOT EXISTS app_settings (
                key TEXT PRIMARY KEY,
                value TEXT
            )
            ''')

            conn.commit()
            conn.close()

    # --- Asset Methods ---
    def add_user_agent(self, ua_string: str, platform: str = "android"):
        with self.lock:
            conn = self.get_connection()
            try:
                conn.execute("INSERT OR IGNORE INTO user_agents (ua_string, platform) VALUES (?, ?)", (ua_string, platform))
                conn.commit()
            finally:
                conn.close()

    def get_user_agents(self, limit=100):
        with self.lock:
            conn = self.get_connection()
            rows = conn.execute("SELECT * FROM user_agents LIMIT ?", (limit,)).fetchall()
            conn.close()
            return rows

    def delete_user_agent(self, ua_string: str):
        with self.lock:
            conn = self.get_connection()
            conn.execute("DELETE FROM user_agents WHERE ua_string = ?", (ua_string,))
            conn.commit()
            conn.close()

    def add_fingerprint(self, device_name: str, info_json: str):
        with self.lock:
            conn = self.get_connection()
            try:
                conn.execute("INSERT INTO fingerprints (device_name, device_info_json) VALUES (?, ?)", (device_name, info_json))
                conn.commit()
            finally:
                conn.close()

    def get_fingerprints(self, limit=100):
        with self.lock:
            conn = self.get_connection()
            rows = conn.execute("SELECT * FROM fingerprints LIMIT ?", (limit,)).fetchall()
            conn.close()
            return rows

    def delete_fingerprint(self, fp_id: int):
        with self.lock:
            conn = self.get_connection()
            conn.execute("DELETE FROM fingerprints WHERE id = ?", (fp_id,))
            conn.commit()
            conn.close()

    # --- Proxy Methods ---
    def add_proxy(self, url: str):
        with self.lock:
            conn = self.get_connection()
            try:
                conn.execute("INSERT OR IGNORE INTO proxies (url) VALUES (?)", (url,))
                conn.commit()
                return True
            except Exception as e:
                print(f"DB Proxy Error: {e}")
                return False
            finally:
                conn.close()

    def update_proxy_region(self, url: str, region: str):
        with self.lock:
            conn = self.get_connection()
            conn.execute("UPDATE proxies SET region = ? WHERE url = ?", (region, url))
            conn.commit()
            conn.close()

    def delete_proxy(self, url: str):
        with self.lock:
            conn = self.get_connection()
            conn.execute("DELETE FROM proxies WHERE url = ?", (url,))
            conn.commit()
            conn.close()

    def get_available_proxy(self):
        with self.lock:
            conn = self.get_connection()
            cursor = conn.execute("SELECT url FROM proxies WHERE status='active' ORDER BY last_used ASC LIMIT 1")
            row = cursor.fetchone()
            conn.close()
            return row[0] if row else None

    def get_all_proxies(self, limit=100):
        with self.lock:
            conn = self.get_connection()
            rows = conn.execute("SELECT url FROM proxies ORDER BY last_used ASC LIMIT ?", (limit,)).fetchall()
            conn.close()
            return [row[0] for row in rows]

    # --- Settings Methods ---
    def set_setting(self, key: str, value: str):
        with self.lock:
            conn = self.get_connection()
            conn.execute("INSERT OR REPLACE INTO app_settings (key, value) VALUES (?, ?)", (key, value))
            conn.commit()
            conn.close()

    def get_setting(self, key: str, default: str = "") -> str:
        with self.lock:
            conn = self.get_connection()
            row = conn.execute("SELECT value FROM app_settings WHERE key = ?", (key,)).fetchone()
            conn.close()
            return row[0] if row else default

    # --- Account Methods ---
    def add_account(self, username, password, proxy=None, user_agent=None, device_info=None):
        with self.lock:
            conn = self.get_connection()
            # Default device info if none provided
            if not device_info:
                device_info = '{"model": "Pixel 6"}'
                
            conn.execute('''
                INSERT OR IGNORE INTO accounts (username, password, proxy, user_agent, device_settings, status)
                VALUES (?, ?, ?, ?, ?, 'active')
            ''', (username, password, proxy, user_agent, device_info))
            conn.commit()
            conn.close()

    def delete_account(self, username: str):
        with self.lock:
            conn = self.get_connection()
            conn.execute("DELETE FROM accounts WHERE username = ?", (username,))
            conn.commit()
            conn.close()

    def get_active_accounts(self) -> List[Dict]:
        with self.lock:
            conn = self.get_connection()
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("SELECT * FROM accounts WHERE status = 'active'")
            rows = [dict(row) for row in cursor.fetchall()]
            conn.close()
            return rows

    # --- Target/Cursor Methods ---
    def get_target_cursor(self, username: str) -> Optional[str]:
        with self.lock:
            conn = self.get_connection()
            cursor = conn.execute("SELECT cursor FROM targets WHERE username = ?", (username,))
            result = cursor.fetchone()
            conn.close()
            return result[0] if result else None

    def update_target_cursor(self, username: str, cursor_value: str, count_increment: int = 0):
        with self.lock:
            conn = self.get_connection()
            conn.execute("""
                UPDATE targets 
                SET cursor = ?, total_parsed = total_parsed + ?, status = 'processing'
                WHERE username = ?
            """, (cursor_value, count_increment, username))
            conn.commit()
            conn.close()

    # --- Lead Methods ---
    def save_lead(self, lead_data: Dict):
        with self.lock:
            conn = self.get_connection()
            try:
                # Check if exists to preserve notes/status if not provided
                existing = conn.execute("SELECT notes, account_status FROM leads WHERE user_id = ?", (lead_data.get('pk'),)).fetchone()
                notes = existing[0] if existing else ""
                status = existing[1] if existing else "Active"

                conn.execute('''
                INSERT OR REPLACE INTO leads 
                (user_id, username, full_name, email, phone, category, biography, follower_count, is_private, source_target, collected_at, account_created_at, account_status, notes)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    lead_data.get('user_id') or lead_data.get('pk'),
                    lead_data.get('username'),
                    lead_data.get('full_name'),
                    lead_data.get('email') or lead_data.get('public_email'),
                    lead_data.get('phone') or lead_data.get('contact_phone_number'),
                    lead_data.get('category'),
                    lead_data.get('biography'),
                    lead_data.get('follower_count'),
                    lead_data.get('is_private'),
                    lead_data.get('source_target') or lead_data.get('source'),
                    datetime.now(),
                    lead_data.get('created_at', ''), # creation date
                    status,
                    notes
                ))
                conn.commit()
            except Exception as e:
                print(f"Save Lead Error: {e}")
            finally:
                conn.close()

    def update_lead_note(self, user_id, note):
        with self.lock:
            conn = self.get_connection()
            conn.execute("UPDATE leads SET notes = ? WHERE user_id = ?", (note, user_id))
            conn.commit()
            conn.close()
            
    def update_lead_status(self, user_id, status):
        with self.lock:
            conn = self.get_connection()
            conn.execute("UPDATE leads SET account_status = ? WHERE user_id = ?", (status, user_id))
            conn.commit()
            conn.close()

    def get_leads_count(self):
        with self.lock:
            conn = self.get_connection()
            cursor = conn.execute("SELECT COUNT(*) FROM leads")
            count = cursor.fetchone()[0]
            conn.close()
            return count

    def get_emails_count(self):
        with self.lock:
            conn = self.get_connection()
            cursor = conn.execute("SELECT COUNT(*) FROM leads WHERE email IS NOT NULL AND email != ''")
            count = cursor.fetchone()[0]
            conn.close()
            return count
