import flet as ft
from database.db import Database
from core.assets_updater import AssetsManager
from ui.theme import AppleCard, AppleButton, APPLE_GRAY
from core.exporter import export_leads_to_excel, export_leads_to_csv, export_leads_to_pdf
from core.utils import get_proxy_region
import threading

# Fallback for theme constant if not imported
try:
    from ui.theme import AppleCard, AppleButton, APPLE_GRAY, APPLE_BLUE
except ImportError:
    from ui.theme import AppleCard, AppleButton, APPLE_GRAY
    APPLE_BLUE = "#007AFF"

def get_results_view(db: Database, page: ft.Page):
    # Data Table
    # Pagination state
    page_num = [1]
    items_per_page = 50
    total_items = [0]

    def on_sort(e):
        try:
            # Map index to DB column
            # 0:Username, 1:Full Name, 2:Category, 3:Followers, 4:Email, 5:Phone, 6:Source, 7:Status, 8:Notes
            cols_map = {
                0: 'username', 1: 'full_name', 2: 'category', 3: 'follower_count', 
                4: 'email', 5: 'phone', 6: 'source_target', 7: 'account_status', 8: 'notes'
            }
            col_name = cols_map.get(e.column_index, 'username')
            
            order = "ASC" if e.ascending else "DESC"
            load_data(order_by=col_name, direction=order)
            
            dt.sort_column_index = e.column_index
            dt.sort_ascending = e.ascending
            page.update()
        except Exception as ex:
            print(f"Sort error: {ex}")

    dt = ft.DataTable(
        columns=[
            ft.DataColumn(ft.Text("Username"), on_sort=on_sort),
            ft.DataColumn(ft.Text("Full Name"), on_sort=on_sort),
            ft.DataColumn(ft.Text("Category"), on_sort=on_sort),
            ft.DataColumn(ft.Text("Followers"), numeric=True, on_sort=on_sort),
            ft.DataColumn(ft.Text("Email"), on_sort=on_sort),
            ft.DataColumn(ft.Text("Phone"), on_sort=on_sort),
            ft.DataColumn(ft.Text("Source"), on_sort=on_sort),
            ft.DataColumn(ft.Text("Status"), on_sort=on_sort),
            ft.DataColumn(ft.Text("Notes"), on_sort=on_sort),
            ft.DataColumn(ft.Text("Actions")),
        ],
        rows=[],
        border=ft.border.all(1, APPLE_GRAY),
        vertical_lines=ft.border.BorderSide(1, APPLE_GRAY),
        horizontal_lines=ft.border.BorderSide(1, APPLE_GRAY),
        heading_row_color=ft.colors.with_opacity(0.1, "white"),
        width=float("inf"),
        sort_column_index=0,
        sort_ascending=True,
        column_spacing=20
    )

    # Wrap in Row for horizontal scroll, then Column/ListView for vertical
    # Actually, putting DataTable in a Row with scroll=ALWAYS allows horizontal scrolling
    table_scroll = ft.Row([dt], scroll=ft.ScrollMode.ALWAYS, expand=True)
    table_container = ft.Column([table_scroll], scroll=ft.ScrollMode.AUTO, expand=True)

    # Filter/Search
    search_input = ft.TextField(
        hint_text="Search...", 
        prefix_icon=ft.icons.SEARCH,
        width=250,
        height=40,
        content_padding=10,
        on_submit=lambda e: load_data(search_query=e.control.value, reset_page=True)
    )

    # Pagination Controls
    page_info = ft.Text("Page 1 of 1")
    
    def change_page(delta):
        new_page = page_num[0] + delta
        if new_page < 1: return
        # Check max page
        import math
        max_page = math.ceil(total_items[0] / items_per_page)
        if max_page == 0: max_page = 1
        if new_page > max_page: return
        
        page_num[0] = new_page
        load_data()

    prev_btn = ft.IconButton(ft.icons.CHEVRON_LEFT, on_click=lambda e: change_page(-1))
    next_btn = ft.IconButton(ft.icons.CHEVRON_RIGHT, on_click=lambda e: change_page(1))

    def load_data(search_query=None, order_by="collected_at", direction="DESC", reset_page=False):
        if search_query is None: search_query = search_input.value or ""
        if reset_page: page_num[0] = 1
        
        try:
            conn = db.get_connection()
            offset = (page_num[0] - 1) * items_per_page
            
            # Count total
            count_query = f"SELECT COUNT(*) FROM leads WHERE (username LIKE ? OR email LIKE ? OR category LIKE ?)"
            like_q = f"%{search_query}%"
            total_items[0] = conn.execute(count_query, (like_q, like_q, like_q)).fetchone()[0]
            
            # Fetch data
            query = f"""
                SELECT user_id, username, full_name, category, follower_count, email, phone, source_target, account_status, notes 
                FROM leads 
                WHERE (username LIKE ? OR email LIKE ? OR category LIKE ?)
                ORDER BY {order_by} {direction} 
                LIMIT ? OFFSET ?
            """
            rows = conn.execute(query, (like_q, like_q, like_q, items_per_page, offset)).fetchall()
            conn.close()
            
            dt.rows.clear()
            if not rows:
                 dt.rows.append(ft.DataRow(cells=[ft.DataCell(ft.Text("No results"))] + [ft.DataCell(ft.Text(""))]*9))
            
            for r in rows:
                user_id = r[0]
                # Format follower count
                fc = r[4]
                if fc and isinstance(fc, int) and fc > 1000:
                    fc = f"{fc/1000:.1f}k"
                
                dt.rows.append(ft.DataRow(cells=[
                    ft.DataCell(ft.Text(r[1] or "", weight="bold")), # Username
                    ft.DataCell(ft.Text(r[2] or "", size=12, width=100, overflow=ft.TextOverflow.ELLIPSIS)), # Full Name
                    ft.DataCell(ft.Text(r[3] or "", size=12)), # Category
                    ft.DataCell(ft.Text(str(fc or "0"))), # Followers
                    ft.DataCell(ft.Text(r[5] or "", size=12)), # Email
                    ft.DataCell(ft.Text(r[6] or "", size=12)), # Phone
                    ft.DataCell(ft.Text(r[7] or "", size=12)), # Source
                    ft.DataCell(ft.Text(r[8] or "Active", color="green" if r[8]=="Active" else "red")), # Status
                    ft.DataCell(ft.Text(r[9] or "", width=100, overflow=ft.TextOverflow.ELLIPSIS, italic=True)), # Notes
                    ft.DataCell(ft.IconButton(ft.icons.EDIT_NOTE, icon_size=18, tooltip="Edit Note", on_click=lambda e, uid=user_id, n=r[9]: open_edit_note(uid, n)))
                ]))
            
            import math
            max_p = math.ceil(total_items[0] / items_per_page)
            if max_p == 0: max_p = 1
            page_info.value = f"Page {page_num[0]} of {max_p} (Total: {total_items[0]})"
            page.update()
            
        except Exception as e:
            print(f"Error loading results: {e}")

    # Edit Note Dialog
    note_input = ft.TextField(multiline=True)
    current_note_uid = [None]
    
    def save_note(e):
        if current_note_uid[0]:
            db.update_lead_note(current_note_uid[0], note_input.value)
            page.dialog.open = False
            page.show_snack_bar(ft.SnackBar(content=ft.Text("Note updated")))
            load_data()
            
    note_dialog = ft.AlertDialog(
        title=ft.Text("Edit Note"),
        content=note_input,
        actions=[ft.TextButton("Save", on_click=save_note)]
    )
    
    def open_edit_note(uid, note):
        current_note_uid[0] = uid
        note_input.value = note or ""
        page.dialog = note_dialog
        note_dialog.open = True
        page.update()

    # Refresh button
    refresh_btn = ft.IconButton(ft.icons.REFRESH, on_click=lambda e: load_data())
    
    # Export Actions
    def export_action(fmt):
        if fmt == "excel":
            def on_pass_submit(e):
                pw = pass_input.value
                page.dialog.open = False
                res = export_leads_to_excel("ig_parser.db", "exports/leads_protected.xlsx", password=pw)
                msg = "Exported to exports/leads_protected.xlsx" if res else "Export Failed"
                page.show_snack_bar(ft.SnackBar(content=ft.Text(msg)))
                page.update()
                
            pass_input = ft.TextField(label="Set Password (Optional)", password=True)
            pass_dialog = ft.AlertDialog(
                title=ft.Text("Export to Excel"),
                content=pass_input,
                actions=[ft.TextButton("Export", on_click=on_pass_submit)]
            )
            page.dialog = pass_dialog
            pass_dialog.open = True
            page.update()
            
        elif fmt == "csv":
            res = export_leads_to_csv("ig_parser.db", "exports/leads.csv")
            msg = "Exported to exports/leads.csv" if res else "Export Failed"
            page.show_snack_bar(ft.SnackBar(content=ft.Text(msg)))
        elif fmt == "pdf":
            res = export_leads_to_pdf("ig_parser.db", "exports/leads.pdf")
            msg = "Exported to exports/leads.pdf" if res else "Export Failed (ReportLab needed)"
            page.show_snack_bar(ft.SnackBar(content=ft.Text(msg)))

    # Initial load
    load_data()
    
    return ft.Column([
        ft.Row([
            ft.Text("Results", size=28, weight="bold"),
            search_input,
            ft.Container(expand=True),
            ft.PopupMenuButton(
                icon=ft.icons.DOWNLOAD,
                tooltip="Export Data",
                items=[
                    ft.PopupMenuItem(text="Excel (Protected + Charts)", on_click=lambda e: export_action("excel")),
                    ft.PopupMenuItem(text="CSV", on_click=lambda e: export_action("csv")),
                    ft.PopupMenuItem(text="PDF", on_click=lambda e: export_action("pdf")),
                ]
            ),
            refresh_btn
        ]),
        ft.Container(
            content=table_scroll, # Use table_scroll directly
            expand=True,
            padding=10,
            border=ft.border.all(1, APPLE_GRAY),
            border_radius=10,
            bgcolor=ft.colors.with_opacity(0.05, "black") 
        ),
        ft.Row([
            prev_btn,
            page_info,
            next_btn
        ], alignment=ft.MainAxisAlignment.CENTER)
    ], expand=True)

def get_assets_view(db: Database, page: ft.Page):
    am = AssetsManager(db)
    
    # --- UI Component Refs for dynamic update ---
    # Set expand=True for lists so they fill the card vertical space
    proxy_list_col = ft.Column(spacing=5, scroll=ft.ScrollMode.AUTO, expand=True)
    ua_list_col = ft.Column(spacing=5, scroll=ft.ScrollMode.AUTO, expand=True)
    fp_list_col = ft.Column(spacing=5, scroll=ft.ScrollMode.AUTO, expand=True)

    # --- Render Helpers (Optimized for large lists) ---
    # We define render functions but DO NOT call page.update() inside them initially
    # to avoid "page not added" errors.
    
    def render_proxies(update=True):
        proxies = db.get_connection().execute("SELECT * FROM proxies").fetchall()
        proxy_list_col.controls.clear()
        limit = 50
        for p in proxies[:limit]:
            url, status, region = p[0], p[1], p[2]
            proxy_list_col.controls.append(
                ft.Row([
                    ft.Text(url[:30]+"...", size=12, width=200, tooltip=url),
                    ft.Text(region or "Unknown", size=10, color="blue"),
                    ft.IconButton(ft.icons.DELETE_OUTLINE, icon_color="red", icon_size=16, 
                        on_click=lambda e, u=url: delete_proxy_click(u))
                ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN)
            )
        if len(proxies) > limit:
             proxy_list_col.controls.append(ft.Text(f"... and {len(proxies) - limit} more", size=10, color=APPLE_GRAY))
        if update: page.update()

    def render_uas(update=True):
        uas = db.get_user_agents()
        ua_list_col.controls.clear()
        for u in uas:
            ua_string = u[0]
            ua_list_col.controls.append(
                ft.Row([
                    ft.Text(ua_string[:30]+"...", size=12, width=200, tooltip=ua_string),
                    ft.IconButton(ft.icons.DELETE_OUTLINE, icon_color="red", icon_size=16,
                        on_click=lambda e, u=ua_string: delete_ua_click(u))
                ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN)
            )
        if update: page.update()

    def render_fps(update=True):
        fingerprints = db.get_fingerprints()
        fp_list_col.controls.clear()
        for f in fingerprints:
            fp_id, name = f[0], f[1]
            fp_list_col.controls.append(
                ft.Row([
                    ft.Text(f"{name}", size=12, width=200),
                    ft.IconButton(ft.icons.DELETE_OUTLINE, icon_color="red", icon_size=16,
                        on_click=lambda e, i=fp_id: delete_fp_click(i))
                ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN)
            )
        if update: page.update()

    # --- Actions ---
    def delete_proxy_click(url):
        db.delete_proxy(url)
        render_proxies()

    def delete_ua_click(ua):
        db.delete_user_agent(ua)
        render_uas()

    def delete_fp_click(fp_id):
        db.delete_fingerprint(fp_id)
        render_fps()

    # 1. Proxies Dialog
    proxy_input = ft.TextField(multiline=True, min_lines=5, hint_text="user:pass@ip:port", expand=True)
    protocol_group = ft.RadioGroup(content=ft.Row([
        ft.Radio(value="http", label="HTTP"),
        ft.Radio(value="socks5", label="SOCKS5"),
    ]), value="http")

    def save_proxies(e):
        raw = proxy_input.value
        protocol = protocol_group.value
        if not raw: return
        count = 0
        for line in raw.split("\n"):
            line = line.strip()
            if line:
                if "://" not in line: line = f"{protocol}://{line}"
                if db.add_proxy(line): count += 1
        page.show_snack_bar(ft.SnackBar(content=ft.Text(f"Added {count} proxies")))
        proxy_input.value = ""
        page.dialog.open = False
        render_proxies()
        page.update()
    
    proxy_dialog = ft.AlertDialog(
        title=ft.Text("Add Proxies"),
        content=ft.Column([ft.Text("Select Protocol:"), protocol_group, proxy_input], height=300),
        actions=[ft.TextButton("Save", on_click=save_proxies)]
    )

    def open_proxy_dialog(e):
        page.dialog = proxy_dialog
        page.overlay.append(proxy_dialog)
        proxy_dialog.open = True
        page.update()

    def check_proxies_click(e):
        page.show_snack_bar(ft.SnackBar(content=ft.Text("Checking all proxies... This may take a while.")))
        log_to_dashboard("Starting proxy check...")
        
        def run_check():
            proxies = db.get_all_proxies(limit=1000)
            log_to_dashboard(f"Found {len(proxies)} proxies to check.")
            updated_count = 0
            for proxy in proxies:
                log_to_dashboard(f"Checking proxy: {proxy}")
                region = get_proxy_region(proxy)
                log_to_dashboard(f"Result for {proxy}: {region}")
                db.update_proxy_region(proxy, region)
                updated_count += 1
            
            log_to_dashboard(f"Finished checking {updated_count} proxies.")
            # Refresh UI on main thread
            render_proxies()
            page.show_snack_bar(ft.SnackBar(content=ft.Text(f"Checked {updated_count} proxies.")))
            page.update()

        # Run in background thread to not freeze UI
        threading.Thread(target=run_check, daemon=True).start()

    # 2. User Agents
    ua_amount_input = ft.TextField(label="Count", value="5", width=80, text_align=ft.TextAlign.RIGHT, height=40)
    
    def update_uas(e):
        try: count_req = int(ua_amount_input.value)
        except: count_req = 5
        count = am.fetch_user_agents(limit=count_req)
        page.show_snack_bar(ft.SnackBar(content=ft.Text(f"Fetched {count} User Agents")))
        render_uas()

    # 3. Fingerprints
    fp_amount_input = ft.TextField(label="Count", value="5", width=80, text_align=ft.TextAlign.RIGHT, height=40)

    def gen_fingerprints(e):
        try: count_req = int(fp_amount_input.value)
        except: count_req = 5
        count = am.generate_fingerprints(count_req)
        page.show_snack_bar(ft.SnackBar(content=ft.Text(f"Generated {count} Fingerprints")))
        render_fps()

    # Initial Population (No update)
    def populate_lists():
        render_proxies(update=False)
        render_uas(update=False)
        render_fps(update=False)

    populate_lists()

    # Debug Info
    p_count = len(db.get_all_proxies(limit=10000))
    u_count = len(db.get_user_agents(limit=10000))
    f_count = len(db.get_fingerprints(limit=10000))
    
    debug_row = ft.Row([
        ft.Text(f"DB Status: Proxies={p_count}, UAs={u_count}, FPs={f_count}", color="yellow", size=12),
        ft.ElevatedButton("Force Refresh UI", on_click=lambda e: (populate_lists(), page.update()), height=30)
    ])

    return ft.Column([
        ft.Row([
            ft.Text("Assets Management", size=28, weight="bold"),
            debug_row
        ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
        ft.Row([
            ft.Container(
                content=AppleCard(ft.Column([
                    ft.Row([
                        ft.Text("Proxies", weight="bold"), 
                        ft.Row([
                            ft.IconButton(ft.icons.MAP, tooltip="Check Regions", on_click=check_proxies_click),
                            ft.IconButton(ft.icons.ADD, on_click=open_proxy_dialog)
                        ])
                    ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                    ft.Divider(),
                    proxy_list_col
                ], expand=True), expand=True), # AppleCard expands
                expand=1,
            ),
            ft.Container(
                content=AppleCard(ft.Column([
                    ft.Row([
                        ft.Text("User Agents", weight="bold"), 
                        ft.Row([
                            ua_amount_input,
                            ft.IconButton(ft.icons.REFRESH, tooltip="Fetch New", on_click=update_uas)
                        ], spacing=5)
                    ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                    ft.Divider(),
                    ua_list_col
                ], expand=True), expand=True),
                expand=1, 
            ),
            ft.Container(
                content=AppleCard(ft.Column([
                    ft.Row([
                        ft.Text("Fingerprints", weight="bold"), 
                        ft.Row([
                            fp_amount_input,
                            ft.IconButton(ft.icons.ADD_MODERATOR, tooltip="Generate", on_click=gen_fingerprints)
                        ], spacing=5)
                    ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                    ft.Divider(),
                    fp_list_col
                ], expand=True), expand=True),
                expand=1,
            )
        ], expand=True, spacing=10) # Row expands to fill vertical space
    ], expand=True) # Main Column expands

def get_accounts_view(db: Database, page: ft.Page):
    accounts = db.get_active_accounts()
    
    # Table Ref
    dt = ft.DataTable(
        columns=[
            ft.DataColumn(ft.Text("Username")),
            ft.DataColumn(ft.Text("Status")),
            ft.DataColumn(ft.Text("Proxy")),
            ft.DataColumn(ft.Text("Last Used")),
            ft.DataColumn(ft.Text("Actions")), # New column
        ],
        rows=[],
        width=float("inf")
    )

    def delete_account(username):
        db.delete_account(username)
        render_accounts()
        page.show_snack_bar(ft.SnackBar(content=ft.Text(f"Account {username} deleted")))
        page.update()

    def edit_account(acc_data):
        # Use username_field from the outer scope if defined, or better, pass it or re-instantiate dialog
        # The issue is username_field is defined inside open_add_account, so it's not visible here.
        # We should call open_add_account with the data.
        open_add_account(None, account_to_edit=acc_data)

    def render_accounts():
        accs = db.get_active_accounts()
        dt.rows.clear()
        for acc in accs:
            username = acc['username']
            dt.rows.append(
                ft.DataRow(cells=[
                    ft.DataCell(ft.Text(username)),
                    ft.DataCell(ft.Text(acc['status'])),
                    ft.DataCell(ft.Text(acc['proxy'] or "None")),
                    ft.DataCell(ft.Text(str(acc['last_used']))),
                    ft.DataCell(ft.Row([
                        ft.IconButton(ft.icons.EDIT, icon_color="blue", on_click=lambda e, a=acc: edit_account(a)),
                        ft.IconButton(ft.icons.DELETE, icon_color="red", on_click=lambda e, u=username: delete_account(u))
                    ])),
                ])
            )
        page.update()

    def open_add_account(e, account_to_edit=None):
        # --- Add Account Dialog (Re-created on open to fetch latest assets) ---
        username_field = ft.TextField(label="Username")
        password_field = ft.TextField(label="Password", password=True, can_reveal_password=True)
        
        # Load assets for dropdowns
        proxies_list = db.get_all_proxies(limit=1000)
        ua_list = [r[0] for r in db.get_user_agents()]
        fp_list = [r[1] for r in db.get_fingerprints()] 
        fp_full_list = db.get_fingerprints()

        proxy_options = ["None", "Custom"] + proxies_list
        ua_options = ["Default", "Custom"] + ua_list
        fp_options = ["Default"] + fp_list

        # --- Custom Selection Logic ---
        proxy_custom = ft.TextField(label="Custom Proxy URL", visible=False)
        ua_custom = ft.TextField(label="Custom User Agent", visible=False)

        def open_selector(title, options, value_holder, display_text_control, custom_field=None):
            def on_select(e):
                val = e.control.data
                value_holder['value'] = val
                display_text_control.value = val
                if custom_field:
                    custom_field.visible = (val == "Custom")
                page.close_bottom_sheet()
                page.update()

            # Use Column with scroll=ALWAYS to ensure scrollbar is visible ("slider")
            item_list = ft.Column(expand=True, spacing=0, scroll=ft.ScrollMode.ALWAYS)
            for opt in options:
                item_list.controls.append(
                    ft.ListTile(title=ft.Text(str(opt), size=14), data=str(opt), on_click=on_select)
                )
            
            bs = ft.BottomSheet(
                ft.Container(
                    ft.Column([
                        ft.Text(title, weight="bold", size=16),
                        ft.Divider(),
                        ft.Container(
                            content=item_list,
                            height=300 
                        )
                    ], tight=True),
                    padding=20
                ),
                on_dismiss=lambda e: None
            )
            page.show_bottom_sheet(bs)

        def create_selector_field(label, options, value_holder, custom_field=None):
            # Holder for the text control to update it later
            text_control = ft.Text(
                value=value_holder['value'], 
                size=14, 
                no_wrap=True, 
                overflow=ft.TextOverflow.ELLIPSIS, 
                expand=True
            )
            
            return ft.Container(
                content=ft.Column([
                    ft.Text(label, size=12, color=APPLE_GRAY),
                    ft.Row([
                        text_control,
                        ft.Icon(ft.icons.ARROW_DROP_DOWN, size=20, color=APPLE_GRAY)
                    ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN)
                ], spacing=2),
                padding=10,
                border=ft.border.all(1, APPLE_GRAY),
                border_radius=5,
                on_click=lambda e: open_selector(f"Select {label}", options, value_holder, text_control, custom_field),
                ink=True
            )

        # Value holders (mutable dicts to pass by reference)
        proxy_val = {'value': "None"}
        ua_val = {'value': "Default"}
        fp_val = {'value': "Default"}

        # Pre-fill if editing
        if account_to_edit:
            username_field.value = account_to_edit['username']
            # Allow editing username (will delete old account and create new one)
            username_field.read_only = False 
            password_field.value = account_to_edit['password']
            
            if account_to_edit['proxy']:
                proxy_val['value'] = account_to_edit['proxy']
                if account_to_edit['proxy'] not in proxies_list:
                    proxy_val['value'] = "Custom"
                    proxy_custom.value = account_to_edit['proxy']
                    proxy_custom.visible = True
            
            if account_to_edit['user_agent']:
                ua_val['value'] = account_to_edit['user_agent']
                if account_to_edit['user_agent'] not in ua_list:
                    ua_val['value'] = "Custom"
                    ua_custom.value = account_to_edit['user_agent']
                    ua_custom.visible = True

            # Fingerprint matching is harder as we store JSON but show Name.
            # Simplified: Default for now or try to match device name from json.
            # (Skipping complex JSON matching for MVP edit)

        # Fields
        proxy_selector = create_selector_field("Proxy Strategy", proxy_options, proxy_val, proxy_custom)
        ua_selector = create_selector_field("User Agent", ua_options, ua_val, ua_custom)
        fp_selector = create_selector_field("Fingerprint", fp_options, fp_val)

        def save_new_account(e):
            if not username_field.value or not password_field.value:
                page.show_snack_bar(ft.SnackBar(content=ft.Text("Username and Password required!"), bgcolor="red"))
                return
                
            # Resolve Proxy
            final_proxy = None
            if proxy_val['value'] == "Custom":
                final_proxy = proxy_custom.value
            elif proxy_val['value'] != "None":
                final_proxy = proxy_val['value']
                
            # Resolve UA
            final_ua = None
            if ua_val['value'] == "Custom":
                final_ua = ua_custom.value
            elif ua_val['value'] != "Default":
                final_ua = ua_val['value']

            # Resolve FP
            final_fp = None
            if fp_val['value'] != "Default":
                # Find json for device name
                for f in fp_full_list:
                    if f[1] == fp_val['value']:
                        final_fp = f[2] # json
                        break

            try:
                # If editing and username changed, delete the old one first
                if account_to_edit and account_to_edit['username'] != username_field.value:
                    db.delete_account(account_to_edit['username'])
                
                db.add_account(username_field.value, password_field.value, final_proxy, final_ua, final_fp)
                page.show_snack_bar(ft.SnackBar(content=ft.Text("Account Saved!"), bgcolor="green"))
                page.dialog.open = False
                render_accounts()
            except Exception as ex:
                page.show_snack_bar(ft.SnackBar(content=ft.Text(f"Error: {ex}"), bgcolor="red"))
            page.update()

        add_acc_dialog = ft.AlertDialog(
            title=ft.Text("Edit Account" if account_to_edit else "Add Instagram Account (v2)"),
            content=ft.Container( # Wrap in Container to constrain width
                ft.Column([
                    username_field, 
                    password_field, 
                    ft.Text("Network & Device", weight="bold"),
                    proxy_selector, proxy_custom,
                    ua_selector, ua_custom,
                    fp_selector
                ], height=400, scroll=ft.ScrollMode.AUTO),
                width=400 # Constrain width to avoid overflow
            ),
            actions=[ft.TextButton("Save", on_click=save_new_account)]
        )
        
        page.dialog = add_acc_dialog
        add_acc_dialog.open = True
        page.update()

    render_accounts()
    
    return ft.Column([
        ft.Row([
            ft.Text("Accounts", size=28, weight="bold"),
            ft.Container(expand=True),
            ft.ElevatedButton("Add Account", icon=ft.icons.ADD, on_click=open_add_account)
        ]),
        AppleCard(dt)
    ])

# Global Log Callback (Simple Event Bus)
LOG_CALLBACK = None
LOG_HISTORY = [] # Persistent log storage

def log_to_dashboard(message):
    import datetime
    timestamp = datetime.datetime.now().strftime("%H:%M:%S")
    # Check if message already has timestamp (from logger)
    if message.startswith("[") and "]" in message[:10]:
         formatted_msg = message
    else:
         formatted_msg = f"[{timestamp}] {message}"
    
    print(formatted_msg) # Console
    LOG_HISTORY.append(formatted_msg) # Save to history
    
    if LOG_CALLBACK:
        try:
            LOG_CALLBACK(formatted_msg)
        except:
            pass # Ignore if callback fails (e.g. page detached)

def get_dashboard_view(page: ft.Page, manager, app_state=None):
    global LOG_CALLBACK
    # Stats
    stats = ft.Row([
        AppleCard(ft.Column([ft.Text("Total Parsed", color=APPLE_GRAY), ft.Text("12,450", size=24, weight="bold")]), expand=True),
        AppleCard(ft.Column([ft.Text("Active Threads", color=APPLE_GRAY), ft.Text("5", size=24, weight="bold")]), expand=True),
    ])

    # Export Logic
    filter_artists = ft.Checkbox(label="Artists", value=True)
    filter_producers = ft.Checkbox(label="Producers", value=True)
    filter_blogs = ft.Checkbox(label="IG Blogs/Pages", value=True)
    
    def confirm_export(e):
        filters = {'categories': []}
        if filter_artists.value: filters['categories'].extend(['artist', 'musician', 'singer', 'band', 'rapper'])
        if filter_producers.value: filters['categories'].extend(['producer', 'beatmaker', 'studio'])
        if filter_blogs.value: filters['categories'].extend(['blog', 'page', 'magazine', 'media'])
        
        if export_leads_to_excel("ig_parser.db", "exports/leads_filtered.xlsx", filters):
            page.show_snack_bar(ft.SnackBar(content=ft.Text("Exported to exports/leads_filtered.xlsx")))
        else:
            page.show_snack_bar(ft.SnackBar(content=ft.Text("Export failed")))
        page.dialog.open = False
        page.update()

    export_dialog = ft.AlertDialog(
        title=ft.Text("Export Filters"),
        content=ft.Column([
            ft.Text("Select categories to export:"),
            filter_artists,
            filter_producers,
            filter_blogs
        ], height=150),
        actions=[ft.TextButton("Export", on_click=confirm_export)]
    )

    def open_export(e):
        page.dialog = export_dialog
        export_dialog.open = True
        page.update()

    # New Task Area
    
    def on_target_change(e):
        if app_state:
            app_state.dashboard_targets = e.control.value

    def save_targets_manual(e):
        if app_state:
            app_state.dashboard_targets = target_input.value
        page.show_snack_bar(ft.SnackBar(content=ft.Text("Targets List Saved!")))

    target_input = ft.TextField(
        label="Targets (one per line)", 
        multiline=True, 
        border_color=ft.colors.TRANSPARENT,
        value=app_state.dashboard_targets if app_state else "",
        on_change=on_target_change,
        min_lines=10, 
        text_size=14
    )
    
    target_container = ft.Container(
        content=ft.Column(
            [target_input], 
            scroll=ft.ScrollMode.ALWAYS,
            auto_scroll=False 
        ),
        height=300, 
        border=ft.border.all(1, ft.colors.with_opacity(0.3, APPLE_GRAY)),
        border_radius=10,
        bgcolor=ft.colors.with_opacity(0.05, "white"),
        padding=5
    )

    keywords_input = ft.TextField(label="Keywords (comma separated)", value="artist, producer, singer")
    
    parse_options = ft.Row([
        ft.Checkbox(label="Followers", value=True),
        ft.Checkbox(label="Following"),
        ft.Checkbox(label="Posts (Tagged/Mentions)"),
    ])
    
    # Scheduler
    schedule_switch = ft.Switch(label="Schedule for later")
    time_picker = ft.TimePicker(confirm_text="Set Time", error_invalid_text="Time invalid")
    
    def start_task(e):
        # Run in a separate thread to prevent UI freezing during blocking login/verification
        def _run_start():
            # Refresh bots to ensure latest accounts are loaded
            manager.load_accounts()
            
            # Since we are in a thread, we cannot call page.update() or show_snack_bar() directly immediately
            # We must wrap UI calls in page.run_task or just accept that page.update might work if thread-safe enough,
            # but Flet isn't always thread safe for updates from other threads without locks.
            # However, for simple snackbars it usually works. 
            # The error "assert self.__uid is not None" suggests we are trying to update a control that hasn't been added to the page yet 
            # or is being added in a weird way.
            
            if not manager.bots:
                # We can't update UI safely here if controls aren't ready.
                print("Error: No active accounts found!")
                return

            targets = target_input.value.split('\n')
            mode = "followers"
            if parse_options.controls[2].value:
                mode = "posts"
            
            started_count = 0
            
            for t in targets:
                if t.strip():
                    # We are in a thread, so start_parsing (which might block on login if we didn't fix it) 
                    # is okay to take time, BUT start_parsing calls login() which might be blocking.
                    # We need to make sure start_parsing doesn't block the UI thread.
                    # Actually start_parsing submits to executor, so it's fast.
                    result = manager.start_parsing(t.strip(), mode=mode)
                    if result is True:
                        started_count += 1
                    else:
                        log_to_dashboard(f"Task {t.strip()}: {result}")
            
            # Signal UI update on main thread
            # We can't easily jump back to main thread in standard Python without a mechanism.
            # But Flet's page.update() is generally thread-safe-ish for existing controls.
            # The crash happened because we called page.update() while controls were being built/modified.
            
            # Let's try to just update the active tasks list carefully
            # We will rely on the polling loop to update the UI for tasks!
            # So we DO NOT call update_active_tasks() here.
            # We just let the poll_tasks loop handle it.
            
            pass

        threading.Thread(target=_run_start, daemon=True).start()

    # Active Tasks
    active_tasks_list = ft.Column()
    
    def update_active_tasks():
        active_tasks_list.controls.clear()
        
        # Iterate over all tracked tasks
        if not manager.tasks_status:
             active_tasks_list.controls.append(ft.Text("No active tasks", color=APPLE_GRAY, italic=True))
             page.update()
             return

        for target, info in manager.tasks_status.items():
            status = info['status']
            mode = info['mode']
            
            # Find which bot is running this (if running)
            bot_info = ""
            progress_bar = ft.Container() # Empty by default
            
            if status == 'Running':
                running_bot = next((b for b in manager.bots if b.current_target == target), None)
                if running_bot:
                    # Use the bot's detailed status (e.g. "Logging in...", "Parsing...") instead of generic "Running"
                    display_status = running_bot.status
                    bot_info = f"| Bot: {running_bot.username}"
                    
                    # Add progress bar for running tasks
                    progress_bar = ft.Stack([
                        ft.ProgressBar(value=None, width=100, color="blue", bgcolor=APPLE_GRAY),
                    ], width=100)
                else:
                    display_status = status
            else:
                display_status = status
            
            # Buttons Logic
            # Stop Button: Enabled if Running or Queued
            can_stop = status in ['Running', 'Queued']
            stop_btn = ft.IconButton(
                ft.icons.PAUSE_CIRCLE_OUTLINE, 
                icon_color="orange" if can_stop else "grey",
                tooltip="Stop/Pause Task",
                disabled=not can_stop,
                on_click=lambda e, t=target: stop_task_click(t)
            )
            
            # Delete Button: Always enabled (removes from list)
            delete_btn = ft.IconButton(
                ft.icons.DELETE_OUTLINE, 
                icon_color="red", 
                tooltip="Delete Task",
                on_click=lambda e, t=target: delete_task_click(t)
            )

            # Icon based on status
            status_icon = ft.icons.CIRCLE
            status_color = "grey"
            if 'Logging in' in display_status:
                status_icon = ft.icons.LOGIN
                status_color = "yellow"
            elif 'Parsing' in display_status: 
                status_icon = ft.icons.PLAY_CIRCLE_FILL
                status_color = "green"
            elif status == 'Queued':
                status_icon = ft.icons.HOURGLASS_EMPTY
                status_color = "blue"
            elif status == 'Stopped':
                status_icon = ft.icons.PAUSE_CIRCLE_FILLED
                status_color = "orange"
            elif status == 'Completed':
                status_icon = ft.icons.CHECK_CIRCLE
                status_color = "green"
            elif 'Error' in status or 'Failed' in display_status:
                status_icon = ft.icons.ERROR
                status_color = "red"

            active_tasks_list.controls.append(
                AppleCard(ft.Row([
                    ft.Icon(status_icon, color=status_color, tooltip=display_status),
                    ft.Column([
                        ft.Text(f"Target: @{target} ({mode})", weight="bold"),
                        ft.Text(f"{display_status} {bot_info}", size=12, color=APPLE_GRAY)
                    ], spacing=2, expand=True),
                    progress_bar,
                    ft.Row([stop_btn, delete_btn], spacing=0)
                ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN))
            )
        page.update()

    def stop_task_click(target):
        if manager.stop_parsing(target):
             log_to_dashboard(f"Stopped task for {target}")
             # Wait a bit then refresh
             import threading
             def refresh_later():
                 import time
                 time.sleep(0.5)
                 update_active_tasks()
             threading.Thread(target=refresh_later).start()
        else:
             page.show_snack_bar(ft.SnackBar(content=ft.Text(f"Could not stop {target} (maybe already stopped)")))
             update_active_tasks()

    def delete_task_click(target):
        if manager.delete_task(target):
             log_to_dashboard(f"Deleted task for {target}")
             update_active_tasks()

    # Initial load
    update_active_tasks()

    # Initial load
    update_active_tasks()
    
    # Refresh active tasks periodically (simple polling)
    def poll_tasks():
        import time
        while True:
            time.sleep(2)
            try:
                update_active_tasks()
            except:
                break
    threading.Thread(target=poll_tasks, daemon=True).start()

    new_task_card = AppleCard(ft.Column([
        ft.Row([
            ft.Text("New Task", weight="bold", size=18),
            ft.IconButton(ft.icons.SAVE, tooltip="Save List", on_click=save_targets_manual)
        ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
        target_container,
        ft.Divider(),
        ft.Text("Active Tasks", weight="bold"),
        active_tasks_list,
        ft.Divider(),
        keywords_input,
        ft.Text("Parse Mode:"),
        parse_options,
        ft.Row([
            schedule_switch,
            ft.TextButton("Pick Time", on_click=lambda _: page.open(time_picker))
        ]),
        ft.Row([
            ft.ElevatedButton("Start Parsing", on_click=start_task, bgcolor=APPLE_BLUE, color="white", expand=True),
            ft.ElevatedButton("Continue", on_click=start_task, bgcolor=ft.colors.GREEN_700, color="white", tooltip="Continue/Resume Parsing"),
        ], spacing=10)
    ]))

    # Live Logs
    log_list = ft.ListView(expand=True, spacing=2, auto_scroll=True)
    
    # Populate history
    for msg in LOG_HISTORY:
        log_list.controls.append(ft.Text(msg, size=12, font_family="Consolas"))

    def add_log(formatted_message):
        log_list.controls.append(ft.Text(formatted_message, size=12, font_family="Consolas"))
        try:
            page.update()
        except:
            pass
    
    # Register callback
    LOG_CALLBACK = add_log
    
    # --- Dashboard Layout Components ---
    
    # Stats Row (Top)
    stats_row = ft.Row([
        AppleCard(ft.Column([ft.Text("Total Parsed", color=APPLE_GRAY), ft.Text("12,450", size=24, weight="bold")]), expand=True),
        AppleCard(ft.Column([ft.Text("Active Threads", color=APPLE_GRAY), ft.Text("5", size=24, weight="bold")]), expand=True),
    ], spacing=20)

    # Main Content Row (Bottom)
    # Left: New Task (includes Active Tasks)
    # Right: Live Logs
    
    live_logs_card = AppleCard(ft.Column([
                ft.Text("Live Logs", weight="bold"),
                ft.Divider(),
                log_list
            ], expand=True), expand=True)

    content_row = ft.Row([
        ft.Container(new_task_card, expand=1),
        ft.Container(live_logs_card, expand=1)
    ], expand=True, spacing=20)

    return ft.Column([
        ft.Row([
            ft.Text("Dashboard", size=28, weight="bold"),
            ft.Container(expand=True),
            ft.ElevatedButton("Smart Export", icon=ft.icons.FILE_DOWNLOAD, on_click=open_export, bgcolor=ft.colors.GREEN_700, color="white")
        ]),
        stats_row,
        content_row
    ], expand=True, scroll=ft.ScrollMode.AUTO, spacing=20)

def get_settings_view(page: ft.Page, db: Database, on_theme_change=None):
    # Load settings
    limit_req = db.get_setting("limit_req", "20")
    limit_cooldown = db.get_setting("limit_cooldown", "30")
    
    def save_settings(e):
        db.set_setting("limit_req", str(int(req_slider.value)))
        db.set_setting("limit_cooldown", str(int(cd_slider.value)))
        db.set_setting("simulation_mode", str(simulation_switch.value).lower())
        page.show_snack_bar(ft.SnackBar(content=ft.Text("Settings Saved!")))

    req_slider = ft.Slider(min=1, max=60, divisions=60, label="Requests per minute: {value}", value=float(limit_req))
    cd_slider = ft.Slider(min=1, max=120, divisions=120, label="Cooldown (sec): {value}", value=float(limit_cooldown))
    
    simulation_mode = db.get_setting("simulation_mode", "false").lower() == "true"
    simulation_switch = ft.Switch(label="Simulation Mode (Use Mock Data - For Testing)", value=simulation_mode)

    return ft.Column([
        ft.Text("Settings", size=28, weight="bold"),
        AppleCard(ft.Column([
            ft.Text("Safety Limits", weight="bold"),
            
            ft.Text("Requests per minute (Limit how many requests the bot makes)", size=12, color=APPLE_GRAY),
            req_slider,
            
            ft.Text("Cooldown (Seconds to wait between actions)", size=12, color=APPLE_GRAY),
            cd_slider,
            
            ft.Divider(),
            simulation_switch,
            ft.Text("Enable this if you don't have valid accounts and want to test the UI flow.", size=12, color=APPLE_GRAY),
            
            ft.Divider(),
            ft.Switch(label="Dark Mode", value=page.theme_mode == ft.ThemeMode.DARK, on_change=on_theme_change),
            ft.ElevatedButton("Save Settings", on_click=save_settings)
        ]))
    ])