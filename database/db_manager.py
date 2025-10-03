import sqlite3
import os
import sys
import time
from tkinter import messagebox

# --- Configuration Constants ---
TAX_RATE = 0.05

def get_db_path():
    """Determines the permanent path for the SQLite database (in Documents folder)."""
    
    # --- DEBUG: Print the intended permanent path ---
    print("--- DB Path Debugging ---")
    
    try:
        # Determine the user's home directory
        # Use APPDATA for better stability if Documents fails, but sticking to Documents as per requirement.
        home_dir = os.path.expanduser("~")
            
        # Define the permanent application folder path inside Documents
        APP_DATA_DIR = os.path.join(home_dir, "Documents", "Restaurant_POS_Data")
        
        # Create the directory if it doesn't exist
        # Using exist_ok=True makes it more robust against race conditions or existing folders
        if not os.path.exists(APP_DATA_DIR):
            os.makedirs(APP_DATA_DIR, exist_ok=True)
            print(f"Attempted to create directory: {APP_DATA_DIR}")
        
        # Define the final database file path
        DB_PATH = os.path.join(APP_DATA_DIR, 'pos_data.db')
        print(f"Final DB Path selected: {DB_PATH}")
        print("---------------------------")
        return DB_PATH

    except Exception as e:
        # If any step fails, use the fallback path and show a message
        error_msg = f"Failed to create permanent data path: {e}. Falling back to temporary path."
        print(f"ERROR: {error_msg}")
        messagebox.showerror("Data Path Error", error_msg)
        return 'pos_data_temp.db' # Fallback path

class DatabaseManager:
    def __init__(self, db_path):
        self.db_path = db_path
        self._setup_db()

    def _get_conn(self):
        return sqlite3.connect(self.db_path)

    def _setup_db(self):
        """Creates the necessary tables and seeds initial data."""
        conn = self._get_conn()
        cursor = conn.cursor()

        # Table creation queries (as seen in the original single file)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS tables (
                table_id INTEGER PRIMARY KEY,
                name TEXT UNIQUE,
                status TEXT
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS menu (
                item_id INTEGER PRIMARY KEY,
                name TEXT UNIQUE,
                category TEXT,
                price REAL
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                order_id INTEGER PRIMARY KEY,
                table_id INTEGER,
                order_status TEXT,
                timestamp TEXT,
                subtotal REAL,
                tax REAL,
                total REAL
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS order_items (
                item_entry_id INTEGER PRIMARY KEY,
                order_id INTEGER,
                item_name TEXT,
                price REAL,
                quantity INTEGER,
                subtotal REAL,
                is_served BOOLEAN
            )
        """)

        self._seed_data(cursor)
        
        conn.commit()
        conn.close()

    def _seed_data(self, cursor):
        """Populates initial data for testing."""
        cursor.execute("SELECT COUNT(*) FROM tables")
        if cursor.fetchone()[0] == 0:
            for i in range(1, 11):
                cursor.execute("INSERT INTO tables (name, status) VALUES (?, ?)", (f"Table {i}", "Available"))
        
        cursor.execute("SELECT COUNT(*) FROM menu")
        if cursor.fetchone()[0] == 0:
            menu_items = [
                ("Chicken Biryani", "Main Course", 250.00),
                ("Mutton Curry", "Main Course", 350.00),
                ("Veg Pulao", "Main Course", 180.00),
                ("Naan", "Bread", 40.00),
                ("Filter Coffee", "Beverages", 50.00),
                ("Gulab Jamun", "Dessert", 80.00),
            ]
            cursor.executemany("INSERT INTO menu (name, category, price) VALUES (?, ?, ?)", menu_items)
            
    def fetch_data(self, query, params=()):
        """Executes a SELECT query and returns data."""
        conn = self._get_conn()
        cursor = conn.cursor()
        cursor.execute(query, params)
        data = cursor.fetchall()
        conn.close()
        return data

    def execute_query(self, query, params=()):
        """Executes an INSERT, UPDATE, or DELETE query and returns the last row ID."""
        conn = self._get_conn()
        cursor = conn.cursor()
        cursor.execute(query, params)
        conn.commit()
        conn.close()
        return cursor.lastrowid
