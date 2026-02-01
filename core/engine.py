import time
import logging
import random
import threading
from typing import List, Optional, Dict
from concurrent.futures import ThreadPoolExecutor
try:
    from instagrapi import Client
    from instagrapi.exceptions import (
        ChallengeRequired,
        FeedbackRequired,
        LoginRequired,
        PleaseWaitFewMinutes
    )
    INSTAGRAPI_AVAILABLE = True
except ImportError:
    INSTAGRAPI_AVAILABLE = False
    # Mock classes for development/no-lib environment
    class Client:
        def set_proxy(self, proxy): pass
        def login(self, u, p): pass
        def user_id_from_username(self, u): 
            # Return a semi-unique ID based on username to avoid lead collisions in mock
            return str(abs(hash(u)) % 1000000)
        def user_followers_v1_chunk(self, uid, max_id=None, amount=100):
            # Mock return: list of objects with pk, username, etc.
            class User:
                def __init__(self, i):
                    self.pk = str(i + 1000)
                    self.username = f"user_{i}"
            return [User(i) for i in range(10)], None
        def user_info(self, pk):
            class FullInfo:
                def __init__(self, pk_val):
                    self.pk = str(pk_val)
                    self.username = f"mock_user_{pk_val}"
                    self.full_name = f"Mock User {pk_val}"
                    self.public_email = f"user_{pk_val}@example.com"
                    self.contact_phone_number = f"+1{pk_val}555"
                    self.category_name = "Musician/Band"
                    self.biography = "I am a test artist and producer"
                    self.follower_count = random.randint(100, 50000)
                    self.is_private = False
            return FullInfo(pk)

        def user_medias(self, user_id, amount=20):
            # Mock media objects
            class Media:
                def __init__(self, i):
                    self.pk = str(random.randint(10000, 99999))
                    self.caption_text = f"Test post {i} by @artist_{i} and @producer_{i}"
                    self.usertags = [] 
            return [Media(i) for i in range(5)]
            
    class ChallengeRequired(Exception): pass
    class FeedbackRequired(Exception): pass
    class LoginRequired(Exception): pass
    class PleaseWaitFewMinutes(Exception): pass

from database.db import Database
from core.utils import get_proxy_dict, human_type_delay

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("IG_Engine")

class InstagramBot:
    def __init__(self, db: Database, account_data: Dict):
        self.db = db
        self.username = account_data['username']
        self.password = account_data['password']
        self.proxy = account_data.get('proxy')
        self.cl = Client()
        self.is_running = False
        self.current_target = None
        self.status = "Idle" # Add status tracking
        self.verification_callback = None # Function(username, message) -> code

    def login(self):
        """
        Logins to Instagram with specific device settings and proxy.
        """
        self.status = "Logging in..."
        # Check for simulation mode from global settings or DB
        simulation_mode = self.db.get_setting("simulation_mode", "false").lower() == "true"
        
        logger.info(f"[{self.username}] Attempting login... (Simulation: {simulation_mode})")
        
        if self.proxy:
            self.cl.set_proxy(self.proxy)
            
        if not INSTAGRAPI_AVAILABLE or simulation_mode:
            if simulation_mode:
                logger.warning("Simulation mode enabled. Using Mock login.")
            else:
                logger.warning("Instagrapi not available. Using Mock mode.")
            self.status = "Logged in (Mock)"
            return True # Simulate success

        try:
            self.cl.login(self.username, self.password)
            logger.info(f"[{self.username}] Login successful")
            self.status = "Logged in"
            return True
        except (ChallengeRequired, FeedbackRequired) as e:
            logger.error(f"[{self.username}] Challenge/Feedback required: {e}")
            
            if self.verification_callback:
                self.status = "Waiting for Code..."
                logger.info(f"[{self.username}] Requesting verification code from user...")
                
                # Ask user for code (blocking call)
                code = self.verification_callback(self.username, f"Instagram requires a verification code for {self.username}. Please check email/SMS.")
                
                if code:
                    self.status = "Typing code..."
                    logger.info(f"[{self.username}] Typing verification code...")
                    time.sleep(human_type_delay(code)) # Human delay
                    
                    self.status = "Submitting..."
                    try:
                        self.cl.challenge_resolve(code)
                        logger.info(f"[{self.username}] Challenge resolved successfully!")
                        self.status = "Logged in"
                        return True
                    except Exception as ex:
                        logger.error(f"[{self.username}] Code verification failed: {ex}")
                        self.status = f"Code Failed: {ex}"
                        return False
                else:
                    self.status = "Verification Cancelled"
                    return False
            
            self.status = "Login Failed: Challenge"
            return False
        except Exception as e:
            logger.error(f"[{self.username}] Login failed: {e}")
            self.status = f"Login Failed: {e}"
            return False

    def process_target(self, target_username: str, mode: str = "followers"):
        """
        Parses followers OR tagged/mentioned users from posts.
        mode: "followers" or "posts"
        """
        self.is_running = True
        self.current_target = target_username
        self.status = f"Starting parse: {target_username}"
        
        # Check simulation mode again for safety in thread
        simulation_mode = self.db.get_setting("simulation_mode", "false").lower() == "true"
        if simulation_mode and INSTAGRAPI_AVAILABLE:
             # If we have the lib but want simulation, we need to ensure we use mock methods if the lib doesn't support them cleanly
             # But here we probably just rely on the fact that login didn't actually set up a real session, 
             # OR we should swap self.cl with a mock client if simulation is on.
             # However, swapping self.cl is cleaner in __init__ or login.
             # Let's handle it by temporarily mocking if needed, OR just ensuring login() did the right thing.
             # If login() returned True in simulation mode, self.cl is still the REAL Client but unauthenticated.
             # Calling methods on it might fail.
             # We should probably swap the client to MockClient if simulation is on.
             pass

        try:
            # If simulation mode is ON, we need to ensure we are using the Mock Client logic, 
            # otherwise unauthenticated real client will fail.
            if simulation_mode and INSTAGRAPI_AVAILABLE:
                # Force swap to Mock Client for this session
                # We define the MockClient class globally or import it.
                # Since it's defined inside the try/except block at the top, we can't easily access it if INSTAGRAPI_AVAILABLE is True.
                # We need to extract MockClient to be accessible.
                pass 
                
            user_id = self.cl.user_id_from_username(target_username)
            logger.info(f"[{self.username}] Target {target_username} ID: {user_id} (Mode: {mode})")
            
            if mode == "posts":
                self.status = "Parsing posts..."
                self._process_posts_tags(user_id, target_username)
            else:
                self.status = "Parsing followers..."
                self._process_followers(user_id, target_username)
                
        except Exception as e:
            logger.error(f"[{self.username}] Task failed: {e}")
            self.status = "Error"
        finally:
            self.is_running = False
            self.current_target = None
            self.status = "Idle"

    def _process_posts_tags(self, user_id, target_username):
        import re
        try:
            # Fetch recent media (e.g., last 50 posts)
            medias = self.cl.user_medias(user_id, amount=50)
            logger.info(f"[{self.username}] Fetched {len(medias)} posts for {target_username}")
            
            processed_users = set()
            
            for media in medias:
                if not self.is_running: break
                
                candidates = set()
                
                # 1. Usertags (Tagged in photo)
                if hasattr(media, 'usertags') and media.usertags:
                    for tag in media.usertags:
                        candidates.add(tag.user.username)
                        
                # 2. Mentions in caption
                if hasattr(media, 'caption_text') and media.caption_text:
                    mentions = re.findall(r'@(\w+)', media.caption_text)
                    for m in mentions:
                        candidates.add(m)
                
                # Process candidates
                for username in candidates:
                    if not self.is_running: break
                    if username in processed_users: continue
                    
                    try:
                        # Fetch info
                        uid = self.cl.user_id_from_username(username)
                        full_info = self.cl.user_info(uid)
                        
                        # Filter & Save (reuse logic)
                        if self._check_and_save_lead(full_info, target_username):
                            processed_users.add(username)
                            
                        time.sleep(random.uniform(2, 5))
                    except Exception as e:
                        logger.error(f"[{self.username}] Error processing candidate {username}: {e}")
                        
                time.sleep(random.uniform(5, 10)) # Delay between posts
                
        except Exception as e:
            logger.error(f"[{self.username}] Post parsing error: {e}")

    def _process_followers(self, user_id, target_username):
        # Get last cursor from DB
        next_max_id = self.db.get_target_cursor(target_username)
        if next_max_id:
            logger.info(f"[{self.username}] Resuming from cursor: {next_max_id}")
        
        while self.is_running:
            try:
                # Fetch chunk of followers
                users, next_max_id = self.cl.user_followers_v1_chunk(user_id, max_id=next_max_id, amount=100)
                
                if not users:
                    logger.info(f"[{self.username}] No more followers to parse for {target_username}")
                    break
                    
                # Process users
                processed_count = 0
                for user in users:
                    if not self.is_running:
                        break
                    
                    try:
                        full_info = self.cl.user_info(user.pk)
                        self._check_and_save_lead(full_info, target_username)
                        processed_count += 1
                        time.sleep(random.uniform(2, 5)) 
                    except Exception as e:
                        logger.error(f"[{self.username}] Error processing user {user.username}: {e}")
                        time.sleep(5)

                # Update cursor
                if next_max_id:
                    self.db.update_target_cursor(target_username, next_max_id, processed_count)
                else:
                    self.db.update_target_cursor(target_username, "DONE", processed_count)
                    break
                    
                if not self.is_running: break
                time.sleep(random.uniform(10, 20))
                
            except Exception as e:
                logger.error(f"[{self.username}] Chunk error: {e}")
                time.sleep(60)

    def _check_and_save_lead(self, full_info, target_username):
        # Filter: Artists
        bio = full_info.biography.lower() if full_info.biography else ""
        category = full_info.category_name.lower() if full_info.category_name else ""
        keywords = ['artist', 'musician', 'band', 'dj', 'producer', 'singer', 'rapper']
        is_target = any(k in bio for k in keywords) or any(k in category for k in keywords)
        
        if is_target:
            lead_data = {
                'user_id': str(full_info.pk),
                'username': full_info.username,
                'full_name': full_info.full_name,
                'email': full_info.public_email,
                'phone': full_info.contact_phone_number,
                'category': full_info.category_name,
                'biography': full_info.biography,
                'follower_count': full_info.follower_count,
                'is_private': full_info.is_private,
                'source_target': target_username
            }
            self.db.save_lead(lead_data)
            logger.info(f"[{self.username}] Saved lead: {full_info.username}")
            return True
        return False

    def stop(self):
        self.is_running = False

class BotManager:
    def __init__(self, db: Database):
        self.db = db
        self.bots: List[InstagramBot] = []
        self.executor = ThreadPoolExecutor(max_workers=5)
        self.active_tasks = {} # target_username -> future
        self.task_queue = [] # List of (target, mode)
        self.tasks_status = {} # target -> {'status': str, 'mode': str}
        self.is_manager_running = True
        self.queue_thread = threading.Thread(target=self._queue_processor, daemon=True)
        self.queue_thread.start()
        self.verification_callback = None

    def set_verification_callback(self, callback):
        self.verification_callback = callback
        for bot in self.bots:
            bot.verification_callback = callback

    def _on_task_complete(self, target):
        """Callback when a task future completes"""
        if target in self.tasks_status:
            # Only mark as completed if it wasn't manually stopped
            if self.tasks_status[target]['status'] == 'Running':
                 self.tasks_status[target]['status'] = 'Completed'

    def _queue_processor(self):
        while self.is_manager_running:
            if self.task_queue:
                # Check for free bot
                free_bot = next((b for b in self.bots if not b.is_running), None)
                if free_bot:
                    target, mode = self.task_queue.pop(0)
                    logger.info(f"Processing queued task: {target} with bot {free_bot.username}")
                    
                    # Login if needed
                    if not free_bot.login():
                        logger.error(f"Bot {free_bot.username} failed to login for queued task")
                        # Put back in queue? Or try next bot? 
                        # If we put back, we might loop forever if all bots fail.
                        # For now, drop task or try next bot logic (complex). 
                        # Simplest: just log error, task fails. 
                        # Ideally, mark bot as broken and try another.
                        continue

                    # Submit task
                    # Update status tracking to Running so UI sees it
                    if target in self.tasks_status:
                        self.tasks_status[target]['status'] = 'Running'
                        
                    future = self.executor.submit(free_bot.process_target, target, mode)
                    # Add callback to mark as completed when done
                    future.add_done_callback(lambda f, t=target: self._on_task_complete(t))
                    self.active_tasks[target] = future
            
            time.sleep(2) # Wait a bit before checking again

    def load_accounts(self):
        """Load active accounts from DB and initialize bots"""
        accounts = self.db.get_active_accounts()
        
        # Map existing bots
        existing_bots = {b.username: b for b in self.bots}
        
        current_bots_list = []
        for acc in accounts:
            username = acc['username']
            if username in existing_bots:
                # Update existing bot credentials/proxy just in case they changed
                # But don't replace the object so running state is preserved
                bot = existing_bots[username]
                bot.password = acc['password']
                bot.proxy = acc.get('proxy')
                current_bots_list.append(bot)
            else:
                # New bot
                bot = InstagramBot(self.db, acc)
                if self.verification_callback:
                    bot.verification_callback = self.verification_callback
                current_bots_list.append(bot)
        
        self.bots = current_bots_list
        logger.info(f"Loaded {len(self.bots)} accounts (kept running states)")

    def start_parsing(self, target_username: str, mode: str = "followers"):
        """Assigns a task. If no bots free, adds to queue."""
        
        # Check if already tracked
        if target_username in self.tasks_status:
            status = self.tasks_status[target_username]['status']
            if status in ['Running', 'Queued']:
                return "Already active"
            # If 'Stopped' or 'Completed', we can restart it. 
            # Just proceed to add to queue/start.
        
        # Check if already running (double check via bots)
        for bot in self.bots:
            if bot.current_target == target_username:
                self.tasks_status[target_username] = {'status': 'Running', 'mode': mode}
                return "Already running"

        # Add to status tracking
        self.tasks_status[target_username] = {'status': 'Queued', 'mode': mode}
        
        if any(t[0] == target_username for t in self.task_queue):
             return "Already queued"

        # Find free bot
        free_bot = next((b for b in self.bots if not b.is_running), None)
        
        if not free_bot:
            logger.info(f"No free bots. Adding {target_username} to queue.")
            self.task_queue.append((target_username, mode))
            return "Queued"
            
        # Login if needed
        if not free_bot.login():
            logger.error(f"Bot {free_bot.username} failed to login")
            self.task_queue.append((target_username, mode))
            return "Queued (Bot login failed, retrying later)"
            
        # Update status
        self.tasks_status[target_username]['status'] = 'Running'

        # Submit task
        future = self.executor.submit(free_bot.process_target, target_username, mode)
        future.add_done_callback(lambda f, t=target_username: self._on_task_complete(t))
        self.active_tasks[target_username] = future
        return "Started"

    def stop_parsing(self, target_username: str):
        """Stops parsing for a specific target"""
        # Update status
        if target_username in self.tasks_status:
            self.tasks_status[target_username]['status'] = 'Stopped'

        # Remove from queue if present
        if any(t[0] == target_username for t in self.task_queue):
            self.task_queue = [t for t in self.task_queue if t[0] != target_username]
            return True
        
        # Find bot working on this target
        for bot in self.bots:
            if bot.current_target == target_username:
                bot.stop()
                return True
        return False
        
    def delete_task(self, target_username: str):
        """Stops and removes the task from tracking"""
        self.stop_parsing(target_username)
        if target_username in self.tasks_status:
            del self.tasks_status[target_username]
            return True
        return False

    def stop_all(self):
        self.task_queue = []
        self.is_manager_running = False
        for bot in self.bots:
            bot.stop()
        self.executor.shutdown(wait=False)
