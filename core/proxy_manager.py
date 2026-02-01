from typing import List, Dict
from database.db import Database

PROXY_LIST_RAW = """
nasokchen01:VxpIHwCe9Y@179.60.183.80:50101
nasokchen01:VxpIHwCe9Y@94.131.51.34:50101
nasokchen01:VxpIHwCe9Y@74.124.220.173:50101
nasokchen01:VxpIHwCe9Y@94.229.214.231:50101
nasokchen01:VxpIHwCe9Y@94.229.214.232:50101
avchao1:CEA4spjzog@146.103.51.120:50101
avchao1:CEA4spjzog@14.102.232.10:50101
avchao1:CEA4spjzog@94.131.56.152:50101
avchao1:CEA4spjzog@66.93.165.101:50101
avchao1:CEA4spjzog@74.0.96.109:50101
kenviet1988:D6dn7oT8cL@64.226.156.1:50101
phamtruong8986:jpBRPbgXF2@66.93.7.201:50101
phamtruong8986:jpBRPbgXF2@72.244.46.37:50101
phamtruong8986:jpBRPbgXF2@181.215.185.198:50101
kenviet1988:D6dn7oT8cL@64.226.156.1:50101
phamtruong8986:jpBRPbgXF2@66.93.7.201:50101
phamtruong8986:jpBRPbgXF2@72.244.46.37:50101
phamtruong8986:jpBRPbgXF2@181.215.185.198:50101
chanpangfee:55VvwbmHgD@68.67.198.242:49156
chanpangfee:55VvwbmHgD@104.219.170.75:49156
phamtruong8986:jpBRPbgXF2@66.93.51.0:50101
phamtruong8986:jpBRPbgXF2@66.93.6.63:50101
"""

class ProxyManager:
    def __init__(self, db: Database):
        self.db = db

    def parse_and_save_proxies(self):
        """Parses raw proxy list and saves to DB (or just returns formatted list for now)"""
        # Note: We don't have a 'proxies' table yet, so we'll just return them 
        # or assign them to accounts. For now, let's just parse them.
        proxies = []
        raw_lines = [line.strip() for line in PROXY_LIST_RAW.split('\n') if line.strip() and ':' in line]
        
        for line in raw_lines:
            # Handle potential "Proxy Soxy..." lines
            if "Proxy Soxy" in line or "[" in line:
                continue
                
            try:
                # Format: user:pass@ip:port
                # Instagrapi expects: http://user:pass@ip:port
                if '@' in line:
                    # Already has @, assume user:pass@ip:port
                    proxy_url = f"http://{line}"
                else:
                    # Might be ip:port:user:pass or other formats? 
                    # User input looks strictly user:pass@ip:port
                    proxy_url = f"http://{line}"
                
                proxies.append(proxy_url)
            except Exception:
                continue
                
        return list(set(proxies)) # Remove duplicates

    def get_next_proxy(self):
        proxies = self.parse_and_save_proxies()
        if not proxies:
            return None
        return proxies[0] # Simple round robin or random in future
