import sys
import tkinter as tk
from ui.main_window import RestaurantPOS
from database.db_manager import DatabaseManager, get_db_path

# --- Configuration ---
DB_PATH = get_db_path()

# PyInstaller trick to prevent console window when packaged with --onefile
if getattr(sys, 'frozen', False):
    # Running as a PyInstaller executable, no console needed
    pass 

def setup_styling():
    """Custom styling for a modern POS interface."""
    style = tk.ttk.Style()
    style.theme_use('clam')
    
    # Define custom colors
    PRIMARY = '#0077b6'
    ACCENT = '#d62828'
    BG_CARD = '#ffffff'
    
    # Configure main styles
    style.configure('TFrame', background='#f0f0f0')
    style.configure('Card.TFrame', background=BG_CARD, borderwidth=1, relief="solid")

    # Configure specific button styles for different statuses
    style.configure('TButton', font=('Arial', 10), padding=10, background=PRIMARY, foreground=BG_CARD)
    style.map('TButton', background=[('active', '#0096c7')])
    style.configure('Accent.TButton', background=ACCENT, foreground=BG_CARD)
    style.map('Accent.TButton', background=[('active', '#e63946')])
    
    style.configure('green.TButton', background='#70e000', foreground='black', font=('Arial', 10, 'bold'))
    style.configure('red.TButton', background='#ef476f', foreground=BG_CARD, font=('Arial', 10, 'bold'))
    style.configure('blue.TButton', background='#00b4d8', foreground=BG_CARD, font=('Arial', 10, 'bold'))
    
    style.configure('Menu.TButton', background='#adb5bd', foreground='black', font=('Arial', 10))
    style.map('Menu.TButton', background=[('active', '#ced4da')])
    
    style.configure("Treeview.Heading", font=('Arial', 10, 'bold'), background=PRIMARY, foreground=BG_CARD)
    style.configure("Treeview", rowheight=25)


if __name__ == '__main__':
    setup_styling()
    
    # Initialize Database Manager (will create tables/seed data if needed)
    db_manager = DatabaseManager(DB_PATH)
    
    # Start the main application
    app = RestaurantPOS(db_manager)
    app.mainloop()
