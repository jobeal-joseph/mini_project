import enum
import logging
from livekit.agents import function_tool
from livekit.agents.llm import ToolContext
from hotel_db import HotelDatabase

logger = logging.getLogger("hotel-assistant")
logger.setLevel(logging.INFO)

DB = HotelDatabase()


class BookingDetails(enum.Enum):
    GuestName = "guest_name"
    RoomID = "room_id"
    RoomType = "room_type"
    CheckIn = "check_in"
    CheckOut = "check_out"


class AssistantFnc(ToolContext):
    def __init__(self, participant_identity: str | None = None):
        self._participant_identity = participant_identity  # user_id from LiveKit token
        self._booking_details = {
            BookingDetails.GuestName: "",
            BookingDetails.RoomID: None,
            BookingDetails.RoomType: "",
            BookingDetails.CheckIn: "",
            BookingDetails.CheckOut: ""
        }
        super().__init__(tools=[])

    # ---------------- TOOLS ----------------

    @function_tool()
    async def check_room_availability(self) -> str:
        """Check which rooms are currently available. Returns a list of room IDs, types, and prices."""
        logger.info("checking room availability")

        rooms = DB.get_available_rooms()
        if not rooms:
            return "Sorry, there are no rooms available at the moment."

        response = "Available rooms are:\n"
        for room in rooms:
            response += (
                f"Room {room.room_id}, "
                f"{room.room_type}, "
                f"price {room.price_per_night} per night.\n"
            )
        return response

    @function_tool()
    async def select_room(self, room_id: int) -> str:
        """Select a room by its ID for the current booking. Call this after checking availability.
        Args:
            room_id: The room ID number to select.
        """
        rooms = DB.get_available_rooms()
        room = next((r for r in rooms if r.room_id == room_id), None)

        if not room:
            return "That room is not available."

        self._booking_details[BookingDetails.RoomID] = room.room_id
        self._booking_details[BookingDetails.RoomType] = room.room_type

        return f"You selected the {room.room_type} room."

    @function_tool()
    async def create_booking(self, guest_name: str, check_in: str, check_out: str) -> str:
        """Create a booking for the selected room. A room must be selected first.
        Args:
            guest_name: Full name of the guest.
            check_in: Check-in date (e.g. YYYY-MM-DD).
            check_out: Check-out date (e.g. YYYY-MM-DD).
        """
        room_id = self._booking_details[BookingDetails.RoomID]
        if room_id is None:
            return "Please select a room before booking."

        user_id = None
        if self._participant_identity and self._participant_identity.isdigit():
            user_id = int(self._participant_identity)

        DB.create_booking(
            guest_name=guest_name,
            room_id=room_id,
            check_in=check_in,
            check_out=check_out,
            user_id=user_id,
        )

        self._booking_details.update({
            BookingDetails.GuestName: guest_name,
            BookingDetails.CheckIn: check_in,
            BookingDetails.CheckOut: check_out,
        })

        return "Your booking is confirmed."

    @function_tool()
    async def get_booking_details(self) -> str:
        """Get the current booking details (guest name, room, check-in/out) for the session."""
        return str(self._booking_details)

    @function_tool()
    async def report_service_request(self, guest_name: str, request_type: str, request_message: str) -> str:
        """Report a service request (e.g., food, housekeeping, maintenance).
        Args:
            guest_name: Full name of the guest requesting service.
            request_type: The type of request (e.g., food, housekeeping, maintenance, other).
            request_message: Description of the request.
        """
        room_id = self._booking_details.get(BookingDetails.RoomID)
        room_number = "Unknown"
        if room_id:
            room = DB.get_room_by_id(room_id)
            if room:
                room_number = room.room_number

        DB.create_service_request(
            room_number=room_number,
            guest_name=guest_name,
            request_type=request_type,
            request_message=request_message
        )

        return "I have submitted your service request to the hotel owner. They will attend to it shortly."

    @function_tool()
    async def smart_room_recommendation(
        self,
        check_in: str,
        check_out: str,
        guests: int,
        max_price_per_night: float | None = None,
    ) -> str:
        """Recommend the best rooms based on dates, number of guests, and optional budget.
        Args:
            check_in: Check-in date (YYYY-MM-DD).
            check_out: Check-out date (YYYY-MM-DD).
            guests: Number of guests.
            max_price_per_night: Optional maximum budget per night.
        """
        logger.info("smart room recommendation")
        rooms = DB.get_rooms_available_for_dates(check_in, check_out)
        if not rooms:
            return "There are no rooms available for those dates."

        filtered = []
        for r in rooms:
            if r.capacity < guests:
                continue
            if max_price_per_night is not None and r.price_per_night > max_price_per_night:
                continue
            filtered.append(r)

        if not filtered:
            return "No rooms match that capacity and budget. You can try adjusting your dates or price range."

        # sort by price, then capacity (cheapest suitable room first)
        filtered.sort(key=lambda r: (r.price_per_night, r.capacity))
        top = filtered[:3]

        response_lines = [
            "Here are some good options for your stay:",
        ]
        for r in top:
            response_lines.append(
                f"Room ID {r.room_id}: {r.room_type}, for up to {r.capacity} guests, at {r.price_per_night} per night."
            )

        return " ".join(response_lines)

