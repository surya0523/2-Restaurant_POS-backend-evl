import tkinter as tk
from tkinter import ttk, messagebox
import time
from database.db_manager import DatabaseManager, TAX_RATE
from ui.kitchen_screen import KitchenScreen

class RestaurantPOS(tk.Tk):
    def __init__(self, db_manager):
        super().__init__()
        self.db: DatabaseManager = db_manager
        self.title("Restaurant Point of Sale System")
        self.geometry("1200x800")
        self.configure(bg='#f0f0f0')

        self.current_table_id = tk.StringVar(value='1')
        self.current_order_id = None
        self.current_order_items = {} # {item_name: {'price': X, 'qty': Y, 'subtotal': Z}}
        self.kitchen_window = None
        self.menu_items = self._load_menu_data()

        self._create_main_layout()
        self.load_tables_display()
        self.load_menu_display()
        self._bind_events()
        
        # Initialize with the first table
        self.switch_table(1, "Table 1")

    def _load_menu_data(self):
        """Loads menu data into a dictionary for easy access."""
        items = self.db.fetch_data("SELECT name, price, category FROM menu")
        menu = {}
        for name, price, category in items:
            menu[name] = {'price': price, 'category': category}
        return menu

    def _create_main_layout(self):
        # Configure Grid Layout
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)  # Tables
        self.grid_columnconfigure(1, weight=3)  # Menu
        self.grid_columnconfigure(2, weight=3)  # Order & Bill

        # --- Frame 0: Table Management (Left) ---
        self.table_frame = ttk.Frame(self, padding="10", style='Card.TFrame')
        self.table_frame.grid(row=0, column=0, sticky="nsew", padx=5, pady=5)
        ttk.Label(self.table_frame, text="TABLE MANAGEMENT", font=('Arial', 14, 'bold')).pack(pady=5)
        
        self.tables_canvas = tk.Canvas(self.table_frame, bg='#ffffff')
        self.tables_canvas.pack(fill='both', expand=True)
        self.tables_frame_inner = ttk.Frame(self.tables_canvas)
        self.tables_canvas.create_window((0, 0), window=self.tables_frame_inner, anchor='nw')

        # --- Frame 1: Menu Display (Center) ---
        self.menu_frame = ttk.Frame(self, padding="10", style='Card.TFrame')
        self.menu_frame.grid(row=0, column=1, sticky="nsew", padx=5, pady=5)
        ttk.Label(self.menu_frame, text="MENU ITEMS", font=('Arial', 14, 'bold')).pack(pady=5)
        
        self.menu_notebook = ttk.Notebook(self.menu_frame)
        self.menu_notebook.pack(fill='both', expand=True)

        # --- Frame 2: Order Entry and Billing (Right) ---
        self.order_frame = ttk.Frame(self, padding="10", style='Card.TFrame')
        self.order_frame.grid(row=0, column=2, sticky="nsew", padx=5, pady=5)
        
        self.order_frame.grid_rowconfigure(3, weight=1) # Treeview
        self.order_frame.grid_columnconfigure(0, weight=1)
        
        # 2a: Selected Table Display
        ttk.Label(self.order_frame, text="Current Table:", font=('Arial', 12)).grid(row=0, column=0, sticky='w')
        self.table_display = ttk.Label(self.order_frame, textvariable=self.current_table_id, font=('Arial', 16, 'bold'), foreground='#0077b6')
        self.table_display.grid(row=1, column=0, sticky='w')

        # 2b: Order Items Treeview
        ttk.Label(self.order_frame, text="ORDER DETAILS", font=('Arial', 12, 'bold')).grid(row=2, column=0, sticky='nw', pady=(10, 0))
        self.order_tree = ttk.Treeview(self.order_frame, columns=('Item', 'Qty', 'Price', 'Subtotal'), show='headings')
        self.order_tree.heading('Item', text='Item')
        self.order_tree.heading('Qty', text='Qty')
        self.order_tree.heading('Price', text='Price (₹)', anchor='e')
        self.order_tree.heading('Subtotal', text='Subtotal (₹)', anchor='e')
        self.order_tree.column('Qty', width=50, anchor='center')
        self.order_tree.column('Price', width=80, anchor='e')
        self.order_tree.column('Subtotal', width=100, anchor='e')
        self.order_tree.grid(row=3, column=0, sticky='nsew', pady=5)
        
        # 2c: Total Calculation Section
        self.total_frame = ttk.Frame(self.order_frame, padding=5)
        self.total_frame.grid(row=4, column=0, sticky='sew', pady=(10, 0))
        self.total_frame.grid_columnconfigure(0, weight=1)
        
        self.subtotal_var = tk.DoubleVar(value=0.0)
        self.tax_var = tk.DoubleVar(value=0.0)
        self.grand_total_var = tk.DoubleVar(value=0.0)

        ttk.Label(self.total_frame, text="Subtotal:").grid(row=0, column=0, sticky='w')
        ttk.Label(self.total_frame, textvariable=self._format_currency(self.subtotal_var), font=('Arial', 10, 'bold')).grid(row=0, column=1, sticky='e')
        ttk.Label(self.total_frame, text=f"Tax ({int(TAX_RATE*100)}%):").grid(row=1, column=0, sticky='w')
        ttk.Label(self.total_frame, textvariable=self._format_currency(self.tax_var), font=('Arial', 10, 'bold')).grid(row=1, column=1, sticky='e')
        ttk.Separator(self.total_frame, orient='horizontal').grid(row=2, column=0, columnspan=2, sticky='ew', pady=5)
        ttk.Label(self.total_frame, text="GRAND TOTAL:").grid(row=3, column=0, sticky='w', padx=5)
        ttk.Label(self.total_frame, textvariable=self._format_currency(self.grand_total_var), font=('Arial', 14, 'bold'), foreground='#d62828').grid(row=3, column=1, sticky='e', padx=5)

        # 2d: Action Buttons
        self.action_frame = ttk.Frame(self.order_frame)
        self.action_frame.grid(row=5, column=0, sticky='ew', pady=10)
        self.action_frame.grid_columnconfigure((0, 1, 2), weight=1)
        
        ttk.Button(self.action_frame, text="Update Order", command=self.update_order_db, style='Accent.TButton').grid(row=0, column=0, padx=5)
        ttk.Button(self.action_frame, text="Kitchen View", command=self.open_kitchen_screen).grid(row=0, column=1, padx=5)
        ttk.Button(self.action_frame, text="Generate Bill (Print)", command=self.generate_bill, style='Accent.TButton').grid(row=0, column=2, padx=5)
        
    def _format_currency(self, var):
        """Formats the currency variable display."""
        return tk.StringVar(value=f"₹{var.get():.2f}")

    # --- Table Management Functions ---
    def load_tables_display(self):
        """Loads and displays all tables as buttons."""
        for widget in self.tables_frame_inner.winfo_children():
            widget.destroy()

        tables = self.db.fetch_data("SELECT table_id, name, status FROM tables")
        
        col_count = 2
        for i, (table_id, name, status) in enumerate(tables):
            row = i // col_count
            col = i % col_count
            
            color = {'Available': 'green', 'Occupied': 'red', 'Billing': 'blue'}.get(status, 'gray')
            style_name = f'{color}.TButton'
            
            btn = ttk.Button(self.tables_frame_inner, text=f"{name}\n({status})", 
                             command=lambda t_id=table_id, t_name=name: self.switch_table(t_id, t_name),
                             width=15, style=style_name)
            btn.grid(row=row, column=col, padx=5, pady=5, sticky='ew')
            
        self.tables_frame_inner.update_idletasks()
        self.tables_canvas.config(scrollregion=self.tables_canvas.bbox("all"))

    def switch_table(self, table_id, table_name):
        """Switches the context to a new table."""
        self.current_table_id.set(f"{table_name} (ID: {table_id})")
        self.current_table_id_int = table_id
        
        self._load_order_for_table(table_id)
        self.calculate_total()
        self.load_tables_display() 

    # --- Menu/Order Entry Functions ---
    def load_menu_display(self):
        """Organizes menu items by category and displays them with buttons."""
        categories = self.db.fetch_data("SELECT DISTINCT category FROM menu ORDER BY category")
        
        for tab_name, in categories:
            tab = ttk.Frame(self.menu_notebook, padding=10)
            self.menu_notebook.add(tab, text=tab_name)
            
            menu_items = self.db.fetch_data("SELECT name, price FROM menu WHERE category = ?", (tab_name,))
            
            col_count = 3
            for i, (item_name, price) in enumerate(menu_items):
                row = i // col_count
                col = i % col_count
                
                btn = ttk.Button(tab, text=f"{item_name}\n(₹{price:.2f})", 
                                 command=lambda name=item_name, price=price: self.add_item_to_order(name, price), 
                                 width=25, style='Menu.TButton')
                btn.grid(row=row, column=col, padx=5, pady=5, sticky='ew')

    def add_item_to_order(self, item_name, price):
        """Adds or updates an item in the current order dictionary."""
        
        if item_name in self.current_order_items:
            self.current_order_items[item_name]['qty'] += 1
        else:
            self.current_order_items[item_name] = {'price': price, 'qty': 1}
        
        self.calculate_total()
        self.refresh_order_tree()
        
        if self.current_order_id is None:
             self.db.execute_query("UPDATE tables SET status = 'Occupied' WHERE table_id = ?", (self.current_table_id_int,))
             self.load_tables_display() 

    def refresh_order_tree(self):
        """Clears and repopulates the order Treeview."""
        for item in self.order_tree.get_children():
            self.order_tree.delete(item)

        for item_name, data in self.current_order_items.items():
            subtotal = data['price'] * data['qty']
            data['subtotal'] = subtotal
            
            self.order_tree.insert('', 'end', values=(
                item_name, 
                data['qty'], 
                f"{data['price']:.2f}", 
                f"{subtotal:.2f}"
            ))

    # --- Billing and Calculation Functions ---
    def calculate_total(self):
        """Calculates subtotal, tax, and grand total."""
        subtotal = sum(item['price'] * item['qty'] for item in self.current_order_items.values())
        tax = subtotal * TAX_RATE
        grand_total = subtotal + tax
        
        self.subtotal_var.set(subtotal)
        self.tax_var.set(tax)
        self.grand_total_var.set(grand_total)

    def _load_order_for_table(self, table_id):
        """Checks for an open order for the given table and loads it."""
        
        order_header = self.db.fetch_data(
            "SELECT order_id FROM orders WHERE table_id = ? AND order_status IN ('Open', 'Kitchen')", (table_id,))
            
        if order_header:
            self.current_order_id = order_header[0][0]
            items_data = self.db.fetch_data(
                "SELECT item_name, price, quantity FROM order_items WHERE order_id = ?", (self.current_order_id,))
                
            self.current_order_items = {}
            for item_name, price, quantity in items_data:
                self.current_order_items[item_name] = {'price': price, 'qty': quantity}
        else:
            self.current_order_id = None
            self.current_order_items = {}
            
        self.refresh_order_tree()
        self.calculate_total()

    def update_order_db(self):
        """Saves or updates the current order and items to the database."""
        if not self.current_order_items:
            messagebox.showwarning("Warning", "Order is empty. Cannot save an empty order.")
            return

        # Calculate final totals
        subtotal = self.subtotal_var.get()
        tax = self.tax_var.get()
        total = self.grand_total_var.get()
        timestamp = time.strftime('%Y-%m-%d %H:%M:%S')

        # 1. Create/Update Order Header
        order_status = 'Open'
        if self.current_order_id is None:
            # New order
            query = "INSERT INTO orders (table_id, order_status, timestamp, subtotal, tax, total) VALUES (?, ?, ?, ?, ?, ?)"
            self.current_order_id = self.db.execute_query(query, 
                (self.current_table_id_int, order_status, timestamp, subtotal, tax, total))
            self.db.execute_query("UPDATE tables SET status = 'Occupied' WHERE table_id = ?", (self.current_table_id_int,))
            
            messagebox.showinfo("Success", f"New Order ID {self.current_order_id} created.")
        else:
            # Existing order, update totals and status
            order_status = 'Kitchen' # Mark as Kitchen for re-submission
            query = "UPDATE orders SET subtotal = ?, tax = ?, total = ?, order_status = ? WHERE order_id = ?"
            self.db.execute_query(query, (subtotal, tax, total, order_status, self.current_order_id))
            messagebox.showinfo("Success", f"Order ID {self.current_order_id} updated and sent to Kitchen.")
            
        # 2. Re-write items for the order (simplifies tracking changes)
        self.db.execute_query("DELETE FROM order_items WHERE order_id = ?", (self.current_order_id,))
        
        for item_name, data in self.current_order_items.items():
            item_subtotal = data['price'] * data['qty']
            self.db.execute_query(
                "INSERT INTO order_items (order_id, item_name, price, quantity, subtotal, is_served) VALUES (?, ?, ?, ?, ?, ?)",
                (self.current_order_id, item_name, data['price'], data['qty'], item_subtotal, 0)
            )
            
        self.load_tables_display()
        if self.kitchen_window and self.kitchen_window.is_open:
            self.kitchen_window.load_open_orders()


    def generate_bill(self):
        """Completes the order, generates the bill, and frees the table."""
        if self.current_order_id is None or not self.current_order_items:
            messagebox.showwarning("Warning", "No active order to generate bill.")
            return

        # 1. Mark order as 'Paid'
        self.db.execute_query("UPDATE orders SET order_status = 'Paid' WHERE order_id = ?", (self.current_order_id,))
        
        # 2. Free up the table
        self.db.execute_query("UPDATE tables SET status = 'Available' WHERE table_id = ?", (self.current_table_id_int,))
        
        # 3. Generate Receipt Content (Simulated Print)
        table_name = self.current_table_id.get().split(' ')[0]
        subtotal = self.subtotal_var.get()
        tax = self.tax_var.get()
        total = self.grand_total_var.get()
        timestamp = time.strftime('%Y-%m-%d %H:%M:%S')

        receipt = f"""
        ========================================
             RESTAURANT CASHIER RECEIPT
        ========================================
        ORDER ID: {self.current_order_id}
        TABLE:    {table_name}
        DATE:     {timestamp}
        ----------------------------------------
        """
        for item_name, data in self.current_order_items.items():
            receipt += f"{item_name[:15]:<15}\t {data['qty']}\t {data['price']:.2f}\t {data['subtotal']:.2f}\n"

        receipt += f"""
        ----------------------------------------
        Subtotal: \t\t\t ₹{subtotal:.2f}
        Tax ({int(TAX_RATE*100)}%): \t\t\t ₹{tax:.2f}
        ----------------------------------------
        GRAND TOTAL: \t\t\t ₹{total:.2f}
        ========================================
        THANK YOU! VISIT AGAIN!
        """
        
        messagebox.showinfo("Bill Generated (Simulated Print)", receipt)

        # 4. Clear current state
        self.current_order_id = None
        self.current_order_items = {}
        self.switch_table(self.current_table_id_int, table_name) # Switch to the now free table
        self.load_tables_display()


    # --- Other Utility Functions ---
    def open_kitchen_screen(self):
        """Opens the Kitchen Display System (KDS) window."""
        if self.kitchen_window is None or not self.kitchen_window.winfo_exists():
            self.kitchen_window = KitchenScreen(self, self.db)
        else:
            self.kitchen_window.lift() 

    def _bind_events(self):
        """Binds events for responsive layout and interaction."""
        self.tables_frame_inner.bind("<Configure>", 
            lambda event: self.tables_canvas.config(scrollregion=self.tables_canvas.bbox("all"))
        )
        self.order_tree.bind('<Double-1>', self._remove_item_from_order)

    def _remove_item_from_order(self, event):
        """Removes the selected item from the current order list."""
        selected_item = self.order_tree.focus()
        if not selected_item:
            return

        item_name = self.order_tree.item(selected_item, 'values')[0]
        
        if item_name in self.current_order_items:
            if messagebox.askyesno("Remove Item", f"Do you want to remove all units of {item_name} from the order?"):
                del self.current_order_items[item_name]
                self.refresh_order_tree()
                self.calculate_total()
