"""
Backend API for the hotel frontend: auth, LiveKit token, and My Bookings.
Run with: python server.py
Requires: flask, and .env.local with LIVEKIT_URL, LIVEKIT_API_KEY, LIVEKIT_API_SECRET.
"""
print("SERVER FILE LOADED")
import hashlib
import os
import secrets
from functools import wraps

from dotenv import load_dotenv
from flask import Flask, jsonify, request
from flask_cors import CORS

from hotel_db import HotelDatabase
from livekit.api import AccessToken, VideoGrants

load_dotenv(".env.local")

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("FLASK_SECRET_KEY", secrets.token_hex(32))



CORS(app,
    resources={r"/api/*": {"origins": "http://localhost:5173"}},
    supports_credentials=True)

DB = HotelDatabase()

LIVEKIT_URL = os.environ.get("LIVEKIT_URL", "")
LIVEKIT_API_KEY = os.environ.get("LIVEKIT_API_KEY", "")
LIVEKIT_API_SECRET = os.environ.get("LIVEKIT_API_SECRET", "")


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


def verify_password(password: str, password_hash: str) -> bool:
    return hash_password(password) == password_hash


# Simple in-memory store for auth tokens -> user_id (use Redis/DB in production)
_auth_tokens: dict[str, int] = {}


def generate_auth_token(user_id: int) -> str:
    t = secrets.token_urlsafe(32)
    _auth_tokens[t] = user_id
    return t


def get_user_id_from_token(token: str) -> int | None:
    return _auth_tokens.get(token)


def require_auth(f):
    @wraps(f)
    def wrapped(*args, **kwargs):
        auth = request.headers.get("Authorization")
        if not auth or not auth.startswith("Bearer "):
            return jsonify({"error": "Missing or invalid Authorization header"}), 401
        token = auth[7:].strip()
        user_id = get_user_id_from_token(token)
        if user_id is None:
            return jsonify({"error": "Invalid or expired token"}), 401
        return f(user_id=user_id, *args, **kwargs)
    return wrapped


@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"})


@app.route("/api/auth/signup", methods=["POST"])
def signup():
    data = request.get_json() or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    name = (data.get("name") or "").strip()
    if not email or not password or not name:
        return jsonify({"error": "email, password, and name are required"}), 400
    if len(password) < 6:
        return jsonify({"error": "password must be at least 6 characters"}), 400
    existing = DB.get_user_by_email(email)
    if existing:
        return jsonify({"error": "Email already registered"}), 409
    try:
        user = DB.create_user(email=email, password_hash=hash_password(password), name=name)
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    token = generate_auth_token(user.user_id)
    return jsonify({
        "user": {"user_id": user.user_id, "email": user.email, "name": user.name},
        "token": token,
    })


@app.route("/api/auth/login", methods=["POST"])
def login():
    data = request.get_json() or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    if not email or not password:
        return jsonify({"error": "email and password are required"}), 400
    user = DB.get_user_by_email(email)
    if not user or not verify_password(password, user.password_hash):
        return jsonify({"error": "Invalid email or password"}), 401
    token = generate_auth_token(user.user_id)
    return jsonify({
        "user": {"user_id": user.user_id, "email": user.email, "name": user.name},
        "token": token,
    })


@app.route("/api/token", methods=["GET"])
@require_auth
def get_livekit_token(user_id: int):
    """Return a LiveKit access token so the frontend can join a room. Identity = user_id for agent to link bookings."""
    room_name = request.args.get("room") or "hotel-voice"
    identity = request.args.get("identity") or str(user_id)
    name = request.args.get("name") or f"Guest_{user_id}"
    if not LIVEKIT_API_KEY or not LIVEKIT_API_SECRET:
        return jsonify({"error": "LiveKit API key/secret not configured"}), 500
    try:
        token = AccessToken(LIVEKIT_API_KEY, LIVEKIT_API_SECRET)
        token.with_identity(identity)
        token.with_name(name)
        token.with_grants(VideoGrants(room_join=True, room=room_name))
        jwt_token = token.to_jwt()
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    return jsonify({"token": jwt_token, "url": LIVEKIT_URL, "room": room_name})


@app.route("/api/bookings", methods=["GET"])
@require_auth
def get_my_bookings(user_id: int):
    """Return bookings for the logged-in user, with room type from DB."""
    bookings = DB.get_bookings_by_user_id(user_id)
    out = []
    for b in bookings:
        room = DB.get_room_by_id(b.room_id)
        out.append({
            "booking_id": b.booking_id,
            "guest_name": b.guest_name,
            "room_id": b.room_id,
            "room_type": room.room_type if room else "Unknown",
            "check_in": b.check_in,
            "check_out": b.check_out,
            "status": b.status,
            "created_at": b.created_at,
        })
    return jsonify({"bookings": out})


@app.route("/api/admin/dashboard", methods=["GET"])
@require_auth
def get_admin_dashboard(user_id: int):
    """Return dashboard metrics and revenue analytics."""
    bookings = DB.get_all_bookings()
    requests = DB.get_all_service_requests()
    rooms = DB.get_all_rooms()
    revenue_series = DB.get_revenue_by_date()

    active_bookings = sum(1 for b in bookings if b.status in ('confirmed', 'active', 'checked_in'))
    active_guests = active_bookings  # basic estimation
    available_rooms = sum(1 for r in rooms if r.room_status == 'available')
    open_requests = sum(1 for r in requests if r.request_status == 'pending')
    total_revenue = sum(b.total_price for b in bookings if b.status in ('confirmed', 'checked_in', 'completed'))

    return jsonify({
        "total_bookings": len(bookings),
        "active_guests": active_guests,
        "available_rooms": available_rooms,
        "open_requests": open_requests,
        "total_revenue": total_revenue,
        "revenue_series": revenue_series,
    })

@app.route("/api/admin/bookings", methods=["GET"])
@require_auth
def get_all_bookings(user_id: int):
    """Return all bookings across all users for the owner dashboard."""
    bookings = DB.get_all_bookings()
    out = []
    for b in bookings:
        room = DB.get_room_by_id(b.room_id)
        out.append({
            "booking_id": b.booking_id,
            "guest_name": b.guest_name,
            "room_id": b.room_id,
            "room_number": room.room_number if room else "Unknown",
            "room_type": room.room_type if room else "Unknown",
            "check_in": b.check_in,
            "check_out": b.check_out,
            "status": b.status,
            "total_price": b.total_price,
            "created_at": b.created_at,
        })
    return jsonify({"bookings": out})


@app.route("/api/checkin/qr", methods=["GET"])
@require_auth
def get_checkin_qr(user_id: int):
    """Return a short-lived token that can be encoded as a QR code for check-in."""
    booking_id_raw = request.args.get("booking_id")
    if not booking_id_raw or not booking_id_raw.isdigit():
        return jsonify({"error": "booking_id is required"}), 400
    booking_id = int(booking_id_raw)

    booking = DB.get_booking_for_user(booking_id=booking_id, user_id=user_id)
    if not booking:
        return jsonify({"error": "Booking not found for this user"}), 404

    secret = app.config["SECRET_KEY"]
    payload = f"{booking.booking_id}:{booking.guest_name}:{booking.check_in}:{booking.check_out}"
    token = hashlib.sha256((payload + secret).encode("utf-8")).hexdigest()[:24]

    qr_data = {
        "booking_id": booking.booking_id,
        "guest_name": booking.guest_name,
        "room_id": booking.room_id,
        "check_in": booking.check_in,
        "check_out": booking.check_out,
        "token": token,
    }
    return jsonify({"qr": qr_data})

@app.route("/api/admin/bookings/<int:booking_id>/status", methods=["PUT"])
@require_auth
def update_booking_status(user_id: int, booking_id: int):
    data = request.get_json() or {}
    status = data.get("status")
    if not status:
        return jsonify({"error": "status is required"}), 400
    
    success = DB.update_booking_status(booking_id, status)
    if not success:
        return jsonify({"error": "Booking not found"}), 404
        
    return jsonify({"success": True, "status": status})

@app.route("/api/admin/requests", methods=["GET"])
@require_auth
def get_all_requests(user_id: int):
    """Return all service requests for the owner dashboard."""
    reqs = DB.get_all_service_requests()
    out = []
    for r in reqs:
        out.append({
            "request_id": r.request_id,
            "room_number": r.room_number,
            "guest_name": r.guest_name,
            "request_type": r.request_type,
            "request_message": r.request_message,
            "status": r.request_status,
            "created_at": r.request_time,
        })
    return jsonify({"requests": out})

@app.route("/api/admin/requests/<int:request_id>/status", methods=["PUT"])
@require_auth
def update_request_status(user_id: int, request_id: int):
    """Update request status (e.g. pending -> completed)."""
    data = request.get_json() or {}
    status = data.get("status")
    if not status:
        return jsonify({"error": "status is required"}), 400
    
    success = DB.update_request_status(request_id, status)
    if not success:
        return jsonify({"error": "Request not found"}), 404
        
    return jsonify({"success": True, "status": status})

@app.route("/api/admin/rooms", methods=["GET", "POST"])
@require_auth
def admin_rooms(user_id: int):
    if request.method == "GET":
        rooms = DB.get_all_rooms()
        out = []
        for r in rooms:
            out.append({
                "room_id": r.room_id,
                "room_number": r.room_number,
                "room_type": r.room_type,
                "floor_number": r.floor_number,
                "price_per_night": r.price_per_night,
                "capacity": r.capacity,
                "bed_type": r.bed_type,
                "amenities": r.amenities,
                "description": r.description,
                "room_status": r.room_status,
                "room_image_urls": r.room_image_urls,
            })
        return jsonify({"rooms": out})
    else:
        data = request.get_json() or {}
        try:
            room = DB.add_room(
                room_number=data.get("room_number", ""),
                room_type=data.get("room_type", "Standard"),
                floor_number=int(data.get("floor_number", 1)),
                price=float(data.get("price_per_night", 100.0)),
                capacity=int(data.get("capacity", 2)),
                bed_type=data.get("bed_type", "Queen"),
                amenities=data.get("amenities", ""),
                description=data.get("description", ""),
                image_urls=data.get("room_image_urls", "")
            )
            return jsonify({"success": True, "room_id": room.room_id})
        except Exception as e:
            return jsonify({"error": str(e)}), 400


@app.route("/api/admin/room-types", methods=["GET"])
@require_auth
def get_room_types(user_id: int):
    """Return available room types and their default settings."""
    types = DB.get_all_room_types()
    out = []
    for t in types:
        out.append({
            "room_type_id": t.room_type_id,
            "name": t.name,
            "base_price": t.base_price,
            "default_capacity": t.default_capacity,
            "default_bed_type": t.default_bed_type,
            "default_amenities": t.default_amenities,
            "description": t.description,
        })
    return jsonify({"room_types": out})

@app.route("/api/admin/rooms/<int:room_id>", methods=["PUT"])
@require_auth
def update_room(user_id: int, room_id: int):
    data = request.get_json() or {}
    success = DB.update_room(room_id, **data)
    if not success:
        return jsonify({"error": "Room not found or update failed"}), 404
    return jsonify({"success": True})

print("REGISTERED ROUTES:")
for rule in app.url_map.iter_rules():
    print(rule)
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)
