import sqlite3

def migrate():
    conn = sqlite3.connect("hotel_db.sqlite")
    cursor = conn.cursor()
    
    # Migrate rooms
    cursor.execute("PRAGMA table_info(rooms)")
    cols = {row[1] for row in cursor.fetchall()}
    if "room_number" not in cols: cursor.execute("ALTER TABLE rooms ADD COLUMN room_number TEXT DEFAULT ''")
    if "floor_number" not in cols: cursor.execute("ALTER TABLE rooms ADD COLUMN floor_number INTEGER DEFAULT 1")
    if "bed_type" not in cols: cursor.execute("ALTER TABLE rooms ADD COLUMN bed_type TEXT DEFAULT 'Queen'")
    if "room_status" not in cols: cursor.execute("ALTER TABLE rooms ADD COLUMN room_status TEXT DEFAULT 'available'")
    if "room_image_urls" not in cols: cursor.execute("ALTER TABLE rooms ADD COLUMN room_image_urls TEXT DEFAULT ''")
    
    # Migrate bookings
    cursor.execute("PRAGMA table_info(bookings)")
    cols = {row[1] for row in cursor.fetchall()}
    if "payment_status" not in cols: cursor.execute("ALTER TABLE bookings ADD COLUMN payment_status TEXT DEFAULT 'pending'")
    if "total_price" not in cols: cursor.execute("ALTER TABLE bookings ADD COLUMN total_price REAL DEFAULT 0.0")

    # Guests
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS guests (
            guest_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            name TEXT NOT NULL,
            email TEXT,
            phone TEXT,
            address TEXT,
            identity_document TEXT,
            FOREIGN KEY (user_id) REFERENCES users(user_id)
        )
    """)

    # Service requests
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS service_requests (
            request_id INTEGER PRIMARY KEY AUTOINCREMENT,
            room_number TEXT,
            guest_name TEXT,
            request_type TEXT,
            request_message TEXT,
            request_status TEXT NOT NULL DEFAULT 'pending',
            request_time TEXT
        )
    """)
    
    conn.commit()
    conn.close()

if __name__ == "__main__":
    migrate()
    print("Database schema migrated.")
