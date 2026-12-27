
import sqlite3

DATABASE_NAME = "twiggy.db"


def get_connection():
    connection = sqlite3.connect(DATABASE_NAME)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def create_tables():
    connection = get_connection()
    cursor = connection.cursor()

    # 1. Existing starter restaurants table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS restaurants (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            location TEXT,
            cuisine TEXT,
            is_open INTEGER DEFAULT 1
        )
    """)

    # 2. Existing starter menu items table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS menu_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            restaurant_id INTEGER,
            name TEXT NOT NULL,
            description TEXT,
            price REAL NOT NULL,
            is_vegetarian INTEGER DEFAULT 0,
            is_spicy INTEGER DEFAULT 0,
            FOREIGN KEY (restaurant_id)
            REFERENCES restaurants(id)
        )
    """)

    # 3. Existing orders table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            total REAL NOT NULL,
            status TEXT DEFAULT 'placed'
        )
    """)

    # 4. Official dataset restaurants table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS dataset_restaurants (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            city TEXT,
            cuisine TEXT,
            description TEXT,
            lat REAL,
            lng REAL,
            rating REAL,
            open_hours TEXT,
            is_open INTEGER,
            price_band INTEGER
        )
    """)

    # 5. Official dataset dishes table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS dataset_dishes (
            id TEXT PRIMARY KEY,
            restaurant_id TEXT NOT NULL,
            name TEXT NOT NULL,
            veg_type TEXT,
            jain_friendly INTEGER,
            spice_level INTEGER,
            allergens TEXT,
            price REAL,
            prep_minutes INTEGER,
            rating REAL,
            FOREIGN KEY (restaurant_id)
            REFERENCES dataset_restaurants(id)
        )
    """)

    # 6. Shopping carts table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS carts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            status TEXT DEFAULT 'active'
        )
    """)

    # 7. Cart items table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS cart_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            cart_id INTEGER NOT NULL,
            dish_id TEXT NOT NULL,
            quantity INTEGER NOT NULL DEFAULT 1,
            FOREIGN KEY (cart_id)
            REFERENCES carts(id),
            FOREIGN KEY (dish_id)
            REFERENCES dataset_dishes(id)
        )
    """)

    # 8. User profiles table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            address TEXT,
            diet TEXT DEFAULT 'non-veg',
            allergens TEXT DEFAULT '',
            budget REAL DEFAULT 1000
        )
    """)

    # 9. Order previews table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS order_previews (
            confirmation_id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            cart_id INTEGER NOT NULL,
            total REAL NOT NULL,
            expires_at TEXT NOT NULL,
            status TEXT DEFAULT 'pending'
        )
    """)

    connection.commit()
    connection.close()


if __name__ == "__main__":
    create_tables()
    print("Twiggy database tables created successfully!")
