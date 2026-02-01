import flet as ft
from ui.theme import get_theme, AppleButton, APPLE_BG_DARK, APPLE_GRAY
from database.db import Database
from core.engine import BotManager
from ui.views import get_dashboard_view, get_accounts_view, get_assets_view, get_settings_view, get_results_view

def main_window(page: ft.Page):
    page.title = "IG Parser Pro v1.3.3"
    page.theme_mode = ft.ThemeMode.DARK
    page.theme = get_theme("dark")
    page.window_width = 1200
    page.window_height = 800
    page.window_resizable = True
    page.padding = 0
    page.bgcolor = APPLE_BG_DARK

    # Initialize Backend
    db = Database()
    manager = BotManager(db)
    
    # Seeding Dummy Data if empty (for demonstration)
    print("DEBUG: Checking if seeding is needed...")
    if not db.get_all_proxies():
        print("DEBUG: Seeding proxies...")
        db.add_proxy("http://user:pass@192.168.1.1:8080")
        db.add_proxy("socks5://user:pass@10.0.0.1:1080")
    
    if not db.get_user_agents():
        print("DEBUG: Seeding User Agents...")
        db.add_user_agent("Instagram 269.0.0.18.75 Android (26/8.0.0; 480dpi; 1080x1920; samsung; SM-G960F; hero2lte; samsungexynos9810; en_US; 437637823)")
        db.add_user_agent("Instagram 270.0.0.13.84 Android (29/10; 420dpi; 1080x2260; samsung; SM-G991B; o1s; samsungexynos2100; en_US; 445673823)")

    if not db.get_fingerprints():
        print("DEBUG: Seeding Fingerprints...")
        db.add_fingerprint("Samsung S21", '{"model": "SM-G991B", "version": "10"}')
        db.add_fingerprint("Pixel 6", '{"model": "Pixel 6", "version": "12"}')

    manager.load_accounts()

    # --- State Management ---
    class AppState:
        def __init__(self, db: Database):
            self.db = db
            self._dashboard_targets = self.db.get_setting("dashboard_targets", "")
            
        @property
        def dashboard_targets(self):
            return self._dashboard_targets
            
        @dashboard_targets.setter
        def dashboard_targets(self, value):
            self._dashboard_targets = value
            self.db.set_setting("dashboard_targets", value)
    
    app_state = AppState(db)

    # --- Theme Logic ---
    def theme_changed(e):
        is_dark = e.control.value
        page.theme_mode = ft.ThemeMode.DARK if is_dark else ft.ThemeMode.LIGHT
        page.bgcolor = APPLE_BG_DARK if is_dark else "#F5F5F7"
        page.theme = get_theme("dark" if is_dark else "light")
        db.set_setting("theme_mode", "dark" if is_dark else "light")
        page.update()

    # Load initial theme
    saved_theme = db.get_setting("theme_mode", "dark")
    page.theme_mode = ft.ThemeMode.DARK if saved_theme == "dark" else ft.ThemeMode.LIGHT
    page.bgcolor = APPLE_BG_DARK if saved_theme == "dark" else "#F5F5F7"
    page.theme = get_theme(saved_theme)

    # --- Verification Callback Logic ---
    import threading
    def verification_handler(username, message):
        print(f"DEBUG: Verification requested for {username}")
        code_result = [None]
        event = threading.Event()
        
        def on_submit(e):
            code_result[0] = code_input.value
            page.dialog.open = False
            page.update()
            event.set()
            
        def on_cancel(e):
            page.dialog.open = False
            page.update()
            event.set()
            
        code_input = ft.TextField(label="Verification Code", autofocus=True)
        
        dlg = ft.AlertDialog(
            title=ft.Text(f"Verification Needed for {username}"),
            content=ft.Column([
                ft.Text(message),
                code_input
            ], height=120),
            actions=[
                ft.TextButton("Cancel", on_click=on_cancel),
                ft.ElevatedButton("Submit", on_click=on_submit)
            ],
            modal=True,
            on_dismiss=lambda e: event.set() # Handle outside click
        )
        
        # Open Dialog
        page.dialog = dlg
        dlg.open = True
        page.update()
        
        # Block bot thread until user responds
        event.wait()
        
        return code_result[0]

    manager.set_verification_callback(verification_handler)

    # --- Content Area ---
    content_area = ft.Container(expand=True, padding=30)

    # --- View Switcher ---
    def switch_view(view_name):
        content_area.content = None # Clear previous
        
        try:
            if view_name == "dashboard":
                content_area.content = get_dashboard_view(page, manager, app_state)
            elif view_name == "accounts":
                content_area.content = get_accounts_view(db, page)
            elif view_name == "results":
                content_area.content = get_results_view(db, page)
            elif view_name == "assets":
                content_area.content = get_assets_view(db, page)
            elif view_name == "settings":
                content_area.content = get_settings_view(page, db, theme_changed)
        except Exception as e:
            content_area.content = ft.Column([
                ft.Text(f"Error loading view '{view_name}':", color="red", size=20),
                ft.Text(str(e), color="red"),
                ft.ElevatedButton("Retry", on_click=lambda _: switch_view(view_name))
            ])
            print(f"Error switching to {view_name}: {e}")
        
        page.update()

    # --- Sidebar ---
    sidebar = ft.Container(
        width=250,
        bgcolor="#151515", # Solid color, no opacity/blur for performance
        # blur=ft.Blur(20, 20), # REMOVED: High CPU Usage
        padding=20,
        content=ft.Column(
            controls=[
                ft.Container(
                    content=ft.Row([
                        ft.Icon(ft.icons.BOLT_ROUNDED, color=ft.colors.BLUE, size=30),
                        ft.Text("IG Parser", size=24, weight=ft.FontWeight.BOLD, color="white")
                    ], alignment=ft.MainAxisAlignment.START),
                    margin=ft.margin.only(bottom=40)
                ),
                AppleButton("Dashboard", icon=ft.icons.DASHBOARD_ROUNDED, primary=False, on_click=lambda e: switch_view("dashboard")),
                ft.Container(height=10),
                AppleButton("Accounts", icon=ft.icons.PEOPLE_ROUNDED, primary=False, on_click=lambda e: switch_view("accounts")),
                ft.Container(height=10),
                AppleButton("Results", icon=ft.icons.TABLE_CHART_ROUNDED, primary=False, on_click=lambda e: switch_view("results")),
                ft.Container(height=10),
                AppleButton("Assets", icon=ft.icons.FOLDER_SPECIAL, primary=False, on_click=lambda e: switch_view("assets")),
                ft.Container(height=10),
                AppleButton("Settings", icon=ft.icons.SETTINGS_ROUNDED, primary=False, on_click=lambda e: switch_view("settings")),
                
                ft.Container(expand=True),
                ft.Text("v1.3.3 Beta", color=APPLE_GRAY, size=12)
            ]
        )
    )

    # Layout
    page.add(
        ft.Row(
            controls=[sidebar, content_area],
            expand=True,
            spacing=0
        )
    )

    # Initial View
    switch_view("dashboard")

if __name__ == "__main__":
    ft.app(target=main_window, view=ft.WEB_BROWSER, port=8550)
