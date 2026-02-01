import sys
import os

# 1. Setup Path
if getattr(sys, 'frozen', False):
    # Running as compiled EXE
    base_path = sys._MEIPASS
else:
    # Running as script
    base_path = os.path.dirname(os.path.abspath(__file__))

# Insert base_path at the BEGINNING of sys.path
sys.path.insert(0, base_path)

# 2. Force Imports for PyInstaller
# This ensures PyInstaller finds these modules and bundles them, 
# and also ensures they are importable at runtime.
try:
    import database.db
    import core.engine
    import core.utils
    import core.exporter
    import core.assets_updater
    import ui.theme
    import ui.views
except ImportError as e:
    print(f"Error importing modules: {e}")

import flet as ft
from ui.main import main_window

if __name__ == "__main__":
    ft.app(target=main_window)
