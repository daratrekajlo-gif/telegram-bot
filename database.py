import sqlite3

DB_PATH = "catalog.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,
            name TEXT NOT NULL,
            description TEXT,
            price REAL,
            stock INTEGER DEFAULT 0,
            photo_file_id TEXT,
            orderable INTEGER DEFAULT 1
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            username TEXT,
            phone TEXT,
            items TEXT,
            total REAL,
            comment TEXT,
            city TEXT,
            delivery_method TEXT,
            address TEXT,
            receipt_file_id TEXT,
            status TEXT DEFAULT 'awaiting_payment',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()

def get_products_by_category(category):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.execute("SELECT * FROM products WHERE category=? ORDER BY name", (category,))
    rows = cur.fetchall()
    conn.close()
    return rows

def get_product(pid):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    row = conn.execute("SELECT * FROM products WHERE id=?", (pid,)).fetchone()
    conn.close()
    return row

def add_product(category, name, description, price, stock, photo_file_id=None, orderable=1):
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """INSERT INTO products
           (category, name, description, price, stock, photo_file_id, orderable)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (category, name, description, price, stock, photo_file_id, orderable),
    )
    conn.commit()
    conn.close()

def delete_product(pid):
    conn = sqlite3.connect(DB_PATH)
    conn.execute("DELETE FROM products WHERE id=?", (pid,))
    conn.commit()
    conn.close()

def create_order(user_id, username, phone, items_json, total,
                 comment, city, delivery_method, address):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.execute(
        """INSERT INTO orders
           (user_id, username, phone, items, total, comment, city, delivery_method, address)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (user_id, username, phone, items_json, total, comment, city, delivery_method, address),
    )
    conn.commit()
    oid = cur.lastrowid
    conn.close()
    return oid

def attach_receipt(order_id, file_id):
    conn = sqlite3.connect(DB_PATH)
    conn.execute("UPDATE orders SET receipt_file_id=?, status='paid' WHERE id=?", (file_id, order_id))
    conn.commit()
    conn.close()

def set_order_status(order_id, status):
    conn = sqlite3.connect(DB_PATH)
    conn.execute("UPDATE orders SET status=? WHERE id=?", (status, order_id))
    conn.commit()
    conn.close()

def get_order(order_id):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    row = conn.execute("SELECT * FROM orders WHERE id=?", (order_id,)).fetchone()
    conn.close()
    return row

def update_stock(pid, qty_bought):
    conn = sqlite3.connect(DB_PATH)
    conn.execute("UPDATE products SET stock = stock - ? WHERE id = ?", (qty_bought, pid))
    conn.commit()
    conn.close()
