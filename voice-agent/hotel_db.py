import sqlite3
from datetime import datetime
from typing import Optional, List
from dataclasses import dataclass
from contextlib import contextmanager

# ------------------ Data Models ------------------

@dataclass
class RoomType:
    room_type_id: int
    name: str
    base_price: float
    default_capacity: int
    default_bed_type: str
    default_amenities: str
    description: str


@dataclass
class Room:
    room_id: int
    room_number: str
    room_type: str
    floor_number: int
    price_per_night: float
    is_available: bool
    capacity: int = 2
    bed_type: str = "Queen"
    amenities: str = ""
    description: str = ""
    room_status: str = "available"
    room_image_urls: str = ""

@dataclass
class User:
    user_id: int
    email: str
    password_hash: str
    name: str
    created_at: Optional[str] = None

@dataclass
class Guest:
    guest_id: int
    user_id: Optional[int]
    name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    identity_document: Optional[str] = None

@dataclass
class Booking:
    booking_id: int
    guest_name: str
    room_id: int
    check_in: str
    check_out: str
    guest_email: Optional[str] = None
    guest_phone: Optional[str] = None
    status: str = "confirmed"
    payment_status: str = "pending"
    total_price: float = 0.0
    created_at: Optional[str] = None
    user_id: Optional[int] = None

@dataclass
class ServiceRequest:
    request_id: int
    room_number: str
    guest_name: str
    request_type: str
    request_message: str
    request_status: str = "pending"
    request_time: Optional[str] = None

# ------------------ Database Driver ------------------

class HotelDatabase:
    def __init__(self, db_path: str = "hotel_db.sqlite"):
        self.db_path = db_path
        self._init_db()

    @contextmanager
    def _get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()

    def _init_db(self) -> None:
        with self._get_connection() as conn:
            cursor = conn.cursor()

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    email TEXT NOT NULL UNIQUE,
                    password_hash TEXT NOT NULL,
                    name TEXT NOT NULL,
                    created_at TEXT
                )
            """)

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

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS rooms (
                    room_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    room_number TEXT DEFAULT '',
                    room_type TEXT NOT NULL,
                    floor_number INTEGER DEFAULT 1,
                    price_per_night REAL NOT NULL,
                    is_available INTEGER NOT NULL DEFAULT 1,
                    capacity INTEGER NOT NULL DEFAULT 2,
                    bed_type TEXT DEFAULT 'Queen',
                    amenities TEXT DEFAULT '',
                    description TEXT DEFAULT '',
                    room_status TEXT DEFAULT 'available',
                    room_image_urls TEXT DEFAULT ''
                )
            """)

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS bookings (
                    booking_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    guest_name TEXT NOT NULL,
                    guest_email TEXT,
                    guest_phone TEXT,
                    room_id INTEGER NOT NULL,
                    check_in TEXT NOT NULL,
                    check_out TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'confirmed',
                    payment_status TEXT NOT NULL DEFAULT 'pending',
                    total_price REAL DEFAULT 0.0,
                    created_at TEXT,
                    user_id INTEGER,
                    FOREIGN KEY (room_id) REFERENCES rooms(room_id),
                    FOREIGN KEY (user_id) REFERENCES users(user_id)
                )
            """)

            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_bookings_room_id ON bookings(room_id)
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_bookings_guest_name ON bookings(guest_name)
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_bookings_dates ON bookings(check_in, check_out)
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_rooms_available ON rooms(is_available)
            """)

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

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_users_email ON users(email)")
            conn.commit()
            
            self._migrate_rooms_schema(conn)
            self._migrate_bookings_schema(conn)
            self._init_room_types(conn)
            self._seed_rooms_if_empty(conn)

    def _migrate_rooms_schema(self, conn: sqlite3.Connection) -> None:
        cursor = conn.cursor()
        cursor.execute("PRAGMA table_info(rooms)")
        columns = {row[1] for row in cursor.fetchall()}
        if "capacity" not in columns: cursor.execute("ALTER TABLE rooms ADD COLUMN capacity INTEGER NOT NULL DEFAULT 2")
        if "amenities" not in columns: cursor.execute("ALTER TABLE rooms ADD COLUMN amenities TEXT DEFAULT ''")
        if "description" not in columns: cursor.execute("ALTER TABLE rooms ADD COLUMN description TEXT DEFAULT ''")
        if "room_number" not in columns: cursor.execute("ALTER TABLE rooms ADD COLUMN room_number TEXT DEFAULT ''")
        if "floor_number" not in columns: cursor.execute("ALTER TABLE rooms ADD COLUMN floor_number INTEGER DEFAULT 1")
        if "bed_type" not in columns: cursor.execute("ALTER TABLE rooms ADD COLUMN bed_type TEXT DEFAULT 'Queen'")
        if "room_status" not in columns: cursor.execute("ALTER TABLE rooms ADD COLUMN room_status TEXT DEFAULT 'available'")
        if "room_image_urls" not in columns: cursor.execute("ALTER TABLE rooms ADD COLUMN room_image_urls TEXT DEFAULT ''")
        conn.commit()

    def _migrate_bookings_schema(self, conn: sqlite3.Connection) -> None:
        cursor = conn.cursor()
        cursor.execute("PRAGMA table_info(bookings)")
        columns = {row[1] for row in cursor.fetchall()}
        if "guest_email" not in columns: cursor.execute("ALTER TABLE bookings ADD COLUMN guest_email TEXT")
        if "guest_phone" not in columns: cursor.execute("ALTER TABLE bookings ADD COLUMN guest_phone TEXT")
        if "status" not in columns: cursor.execute("ALTER TABLE bookings ADD COLUMN status TEXT NOT NULL DEFAULT 'confirmed'")
        if "created_at" not in columns: cursor.execute("ALTER TABLE bookings ADD COLUMN created_at TEXT")
        if "user_id" not in columns: cursor.execute("ALTER TABLE bookings ADD COLUMN user_id INTEGER REFERENCES users(user_id)")
        if "payment_status" not in columns: cursor.execute("ALTER TABLE bookings ADD COLUMN payment_status TEXT DEFAULT 'pending'")
        if "total_price" not in columns: cursor.execute("ALTER TABLE bookings ADD COLUMN total_price REAL DEFAULT 0.0")
        conn.commit()

    def _init_room_types(self, conn: sqlite3.Connection) -> None:
        """Create and seed the room_types lookup table used for default pricing and amenities."""
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS room_types (
                room_type_id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                base_price REAL NOT NULL,
                default_capacity INTEGER NOT NULL,
                default_bed_type TEXT NOT NULL,
                default_amenities TEXT DEFAULT '',
                description TEXT DEFAULT ''
            )
        """)
        conn.commit()

        cursor.execute("SELECT COUNT(*) FROM room_types")
        if cursor.fetchone()[0] > 0:
            return

        defaults = [
            ("Standard", 99.0, 2, "Queen", "WiFi, TV, Coffee maker", "Comfortable standard room ideal for short stays."),
            ("Deluxe", 149.0, 3, "King", "WiFi, TV, Mini-bar, Safe", "Spacious deluxe room with extra seating and city views."),
            ("Suite", 249.0, 4, "King", "WiFi, TV, Mini-bar, Safe, Sofa, Bathtub", "Premium suite with separate living area."),
            ("Family", 179.0, 4, "2 Queen", "WiFi, TV, Extra beds, Coffee maker", "Larger room designed for families."),
        ]
        cursor.executemany(
            """
            INSERT INTO room_types (name, base_price, default_capacity, default_bed_type, default_amenities, description)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            defaults,
        )
        conn.commit()

    def _seed_rooms_if_empty(self, conn: sqlite3.Connection) -> None:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM rooms")
        if cursor.fetchone()[0] > 0:
            return
        default_rooms = [
            ("101", "Standard", 1, 99.00, 2, "Queen", "WiFi, TV, Coffee maker", "Comfortable room with queen bed."),
            ("102", "Deluxe", 1, 149.00, 3, "King", "WiFi, TV, Mini-bar, Safe", "Spacious room with king bed and city view."),
            ("201", "Suite", 2, 249.00, 4, "King", "WiFi, TV, Mini-bar, Safe, Sofa, Bathtub", "Premium suite with separate living area."),
            ("202", "Family", 2, 179.00, 5, "2 Queen", "WiFi, TV, Extra beds, Coffee maker", "Ideal for families, two queen beds."),
        ]
        cursor.executemany(
            """INSERT INTO rooms (room_number, room_type, floor_number, price_per_night, is_available, capacity, bed_type, amenities, description, room_status)
               VALUES (?, ?, ?, ?, 1, ?, ?, ?, ?, 'available')""",
            default_rooms,
        )
        conn.commit()

    # ------------------ User Operations ------------------
    def create_user(self, email: str, password_hash: str, name: str) -> User:
        created_at = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO users (email, password_hash, name, created_at) VALUES (?, ?, ?, ?)",
                (email, password_hash, name, created_at),
            )
            conn.commit()
            user_id = cursor.lastrowid
            return User(user_id=user_id, email=email, password_hash=password_hash, name=name, created_at=created_at)

    def get_user_by_email(self, email: str) -> Optional[User]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT user_id, email, password_hash, name, created_at FROM users WHERE email = ?", (email,))
            row = cursor.fetchone()
            return self._row_to_user(row) if row else None

    def get_user_by_id(self, user_id: int) -> Optional[User]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT user_id, email, password_hash, name, created_at FROM users WHERE user_id = ?", (user_id,))
            row = cursor.fetchone()
            return self._row_to_user(row) if row else None

    def _row_to_user(self, row: sqlite3.Row) -> User:
        return User(
            user_id=row["user_id"],
            email=row["email"],
            password_hash=row["password_hash"],
            name=row["name"],
            created_at=row["created_at"],
        )

    # ------------------ Room Operations ------------------
    def get_all_room_types(self) -> List[RoomType]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM room_types ORDER BY base_price")
            rows = cursor.fetchall()
            return [
                RoomType(
                    room_type_id=row["room_type_id"],
                    name=row["name"],
                    base_price=row["base_price"],
                    default_capacity=row["default_capacity"],
                    default_bed_type=row["default_bed_type"],
                    default_amenities=row["default_amenities"],
                    description=row["description"],
                )
                for row in rows
            ]

    def get_room_type_by_name(self, name: str) -> Optional[RoomType]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM room_types WHERE name = ?", (name,))
            row = cursor.fetchone()
            if not row:
                return None
            return RoomType(
                room_type_id=row["room_type_id"],
                name=row["name"],
                base_price=row["base_price"],
                default_capacity=row["default_capacity"],
                default_bed_type=row["default_bed_type"],
                default_amenities=row["default_amenities"],
                description=row["description"],
            )

    def add_room(self, room_number: str, room_type: str, floor_number: int, price: float, capacity: int = 2, bed_type: str = "Queen", amenities: str = "", description: str = "", image_urls: str = "") -> Room:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """INSERT INTO rooms (room_number, room_type, floor_number, price_per_night, is_available, capacity, bed_type, amenities, description, room_status, room_image_urls)
                   VALUES (?, ?, ?, ?, 1, ?, ?, ?, ?, 'available', ?)""",
                (room_number, room_type, floor_number, price, capacity, bed_type, amenities, description, image_urls),
            )
            conn.commit()
            room_id = cursor.lastrowid
            return self.get_room_by_id(room_id)

    def update_room(self, room_id: int, **kwargs) -> bool:
        allowed_fields = ["room_number", "room_type", "floor_number", "price_per_night", "capacity", "bed_type", "amenities", "description", "room_status", "room_image_urls"]
        updates = []
        values = []
        for k, v in kwargs.items():
            if k in allowed_fields:
                updates.append(f"{k} = ?")
                values.append(v)
        if "room_status" in kwargs:
            is_avail = 1 if kwargs["room_status"] == "available" else 0
            updates.append("is_available = ?")
            values.append(is_avail)
            
        if not updates:
            return False
            
        values.append(room_id)
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(f"UPDATE rooms SET {', '.join(updates)} WHERE room_id = ?", tuple(values))
            conn.commit()
            return cursor.rowcount > 0

    def get_available_rooms(self) -> List[Room]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM rooms WHERE is_available = 1")
            return [self._row_to_room(row) for row in cursor.fetchall()]

    def get_room_by_id(self, room_id: int) -> Optional[Room]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM rooms WHERE room_id = ?", (room_id,))
            row = cursor.fetchone()
            return self._row_to_room(row) if row else None
            
    def get_room_by_number(self, room_number: str) -> Optional[Room]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM rooms WHERE room_number = ?", (room_number,))
            row = cursor.fetchone()
            return self._row_to_room(row) if row else None

    def get_all_rooms(self) -> List[Room]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM rooms ORDER BY room_id")
            return [self._row_to_room(row) for row in cursor.fetchall()]

    def get_rooms_available_for_dates(self, check_in: str, check_out: str) -> List[Room]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """SELECT r.*
                   FROM rooms r
                   WHERE r.room_id NOT IN (
                       SELECT room_id FROM bookings
                       WHERE status IN ('confirmed', 'checked_in')
                       AND check_in < ? AND check_out > ?
                   ) AND r.room_status = 'available'
                   ORDER BY r.price_per_night""",
                (check_out, check_in),
            )
            return [self._row_to_room(row) for row in cursor.fetchall()]

    def _row_to_room(self, row: sqlite3.Row) -> Room:
        keys = row.keys()
        return Room(
            room_id=row["room_id"],
            room_number=row["room_number"] if "room_number" in keys else "",
            room_type=row["room_type"],
            floor_number=row["floor_number"] if "floor_number" in keys else 1,
            price_per_night=row["price_per_night"],
            is_available=bool(row["is_available"]),
            capacity=row["capacity"] if "capacity" in keys else 2,
            bed_type=row["bed_type"] if "bed_type" in keys else "Queen",
            amenities=row["amenities"] if "amenities" in keys else "",
            description=row["description"] if "description" in keys else "",
            room_status=row["room_status"] if "room_status" in keys else "available",
            room_image_urls=row["room_image_urls"] if "room_image_urls" in keys else "",
        )

    # ------------------ Booking Operations ------------------
    def create_booking(self, guest_name: str, room_id: int, check_in: str, check_out: str, guest_email: Optional[str] = None, guest_phone: Optional[str] = None, user_id: Optional[int] = None, total_price: float = 0.0) -> Booking:
        created_at = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """INSERT INTO bookings (guest_name, guest_email, guest_phone, room_id, check_in, check_out, status, payment_status, total_price, created_at, user_id)
                   VALUES (?, ?, ?, ?, ?, ?, 'confirmed', 'pending', ?, ?, ?)""",
                (guest_name, guest_email, guest_phone, room_id, check_in, check_out, total_price, created_at, user_id),
            )
            cursor.execute("UPDATE rooms SET room_status = 'booked', is_available = 0 WHERE room_id = ?", (room_id,))
            conn.commit()
            booking_id = cursor.lastrowid
            return self.get_booking_by_id(booking_id)

    def update_booking_status(self, booking_id: int, status: str) -> bool:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT room_id FROM bookings WHERE booking_id = ?", (booking_id,))
            row = cursor.fetchone()
            if not row:
                return False
            room_id = row["room_id"]
            cursor.execute("UPDATE bookings SET status = ? WHERE booking_id = ?", (status, booking_id))
            if status in ('cancelled', 'completed'):
                cursor.execute("UPDATE rooms SET room_status = 'available', is_available = 1 WHERE room_id = ?", (room_id,))
            elif status == 'checked_in':
                cursor.execute("UPDATE rooms SET room_status = 'occupied', is_available = 0 WHERE room_id = ?", (room_id,))
            conn.commit()
            return True

    def get_bookings_by_user_id(self, user_id: int) -> List[Booking]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM bookings WHERE user_id = ? ORDER BY created_at DESC", (user_id,))
            return [self._row_to_booking(row) for row in cursor.fetchall()]

    def get_booking_by_id(self, booking_id: int) -> Optional[Booking]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM bookings WHERE booking_id = ?", (booking_id,))
            row = cursor.fetchone()
            return self._row_to_booking(row) if row else None

    def get_all_bookings(self) -> List[Booking]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM bookings ORDER BY created_at DESC")
            return [self._row_to_booking(row) for row in cursor.fetchall()]

    def get_booking_for_user(self, booking_id: int, user_id: int) -> Optional[Booking]:
        """Return a single booking only if it belongs to the given user."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM bookings WHERE booking_id = ? AND user_id = ?", (booking_id, user_id))
            row = cursor.fetchone()
            return self._row_to_booking(row) if row else None

    def get_revenue_by_date(self) -> list[dict]:
        """Aggregate total revenue per check-in date for analytics."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT check_in as date, SUM(total_price) as revenue, COUNT(*) as bookings
                FROM bookings
                WHERE status IN ('confirmed', 'checked_in', 'completed')
                GROUP BY check_in
                ORDER BY check_in
                """
            )
            rows = cursor.fetchall()
            return [
                {"date": row["date"], "revenue": row["revenue"] or 0.0, "bookings": row["bookings"]}
                for row in rows
            ]

    def _row_to_booking(self, row: sqlite3.Row) -> Booking:
        keys = row.keys()
        return Booking(
            booking_id=row["booking_id"],
            guest_name=row["guest_name"],
            room_id=row["room_id"],
            check_in=row["check_in"],
            check_out=row["check_out"],
            guest_email=row["guest_email"] if "guest_email" in keys else None,
            guest_phone=row["guest_phone"] if "guest_phone" in keys else None,
            status=row["status"],
            payment_status=row["payment_status"] if "payment_status" in keys else "pending",
            total_price=row["total_price"] if "total_price" in keys else 0.0,
            created_at=row["created_at"],
            user_id=row["user_id"] if "user_id" in keys and row["user_id"] is not None else None,
        )

    # ------------------ Service Request Operations ------------------
    def create_service_request(self, room_number: str, guest_name: str, request_type: str, request_message: str) -> ServiceRequest:
        created_at = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """INSERT INTO service_requests (room_number, guest_name, request_type, request_message, request_status, request_time)
                   VALUES (?, ?, ?, ?, 'pending', ?)""",
                (room_number, guest_name, request_type, request_message, created_at),
            )
            conn.commit()
            request_id = cursor.lastrowid
            return ServiceRequest(
                request_id=request_id,
                room_number=room_number,
                guest_name=guest_name,
                request_type=request_type,
                request_message=request_message,
                request_status="pending",
                request_time=created_at,
            )

    def get_all_service_requests(self) -> List[ServiceRequest]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM service_requests ORDER BY request_time DESC")
            return [self._row_to_request(row) for row in cursor.fetchall()]
            
    def update_request_status(self, request_id: int, status: str) -> bool:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("UPDATE service_requests SET request_status = ? WHERE request_id = ?", (status, request_id))
            conn.commit()
            return cursor.rowcount > 0

    def _row_to_request(self, row: sqlite3.Row) -> ServiceRequest:
        return ServiceRequest(
            request_id=row["request_id"],
            room_number=row["room_number"],
            guest_name=row["guest_name"],
            request_type=row["request_type"],
            request_message=row["request_message"],
            request_status=row["request_status"],
            request_time=row["request_time"]
        )

