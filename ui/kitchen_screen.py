import tkinter as tk
from tkinter import ttk, messagebox

class KitchenScreen(tk.Toplevel):
    def __init__(self, master, db_manager):
        super().__init__(master)
        self.db = db_manager
        self.title("Kitchen Display System (KDS)")
        self.geometry("800x600")
        self.protocol("WM_DELETE_WINDOW", self.on_close) 
        self.is_open = True
        
        self.create_widgets()
        self.load_open_orders()
        # Refresh every 3 seconds to show new orders
        self.after(3000, self.update_orders_periodically) 

    def create_widgets(self):
        self.title_label = ttk.Label(self, text="OPEN ORDERS FOR KITCHEN", font=('Arial', 18, 'bold'))
        self.title_label.pack(pady=10)

        self.order_tree = ttk.Treeview(self, columns=('Table', 'Item', 'Qty', 'Order ID'), show='headings')
        self.order_tree.heading('Table', text='Table')
        self.order_tree.heading('Item', text='Item')
        self.order_tree.heading('Qty', text='Qty')
        self.order_tree.heading('Order ID', text='Order ID')
        
        self.order_tree.column('Table', width=100, anchor='center')
        self.order_tree.column('Item', width=300)
        self.order_tree.column('Qty', width=80, anchor='center')
        self.order_tree.column('Order ID', width=80, anchor='center')
        self.order_tree.pack(fill='both', expand=True, padx=10, pady=10)

        self.serve_btn = ttk.Button(self, text="Mark Item as Prepared/Served", command=self.mark_as_served, style='Accent.TButton')
        self.serve_btn.pack(pady=10)

    def load_open_orders(self):
        """Loads items from all orders that are not yet marked as served."""
        for item in self.order_tree.get_children():
            self.order_tree.delete(item)

        query = """
        SELECT
            t.name, oi.item_name, oi.quantity, o.order_id, oi.item_entry_id
        FROM order_items oi
        JOIN orders o ON oi.order_id = o.order_id
        JOIN tables t ON o.table_id = t.table_id
        WHERE o.order_status IN ('Open', 'Kitchen') AND oi.is_served = 0
        ORDER BY o.order_id, t.name
        """
        items = self.db.fetch_data(query)

        for table_name, item_name, quantity, order_id, entry_id in items:
            self.order_tree.insert('', 'end', iid=entry_id, values=(table_name, item_name, quantity, order_id))

    def mark_as_served(self):
        """Marks the selected item entry as served/prepared in the database."""
        selected_item = self.order_tree.focus()
        if not selected_item:
            messagebox.showwarning("Warning", "Select an item to mark as served.")
            return

        item_entry_id = selected_item
        
        # Update the database entry
        self.db.execute_query("UPDATE order_items SET is_served = 1 WHERE item_entry_id = ?", (item_entry_id,))
        
        # Update the display
        self.load_open_orders()
        messagebox.showinfo("Success", f"Item marked as prepared.")

    def update_orders_periodically(self):
        """Refreshes the order list every 3 seconds if the window is open."""
        if self.is_open:
            self.load_open_orders()
            self.after(3000, self.update_orders_periodically)

    def on_close(self):
        """Sets the flag to stop periodic updates."""
        self.is_open = False
        self.destroy()
