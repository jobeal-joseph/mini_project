from dotenv import load_dotenv
load_dotenv(".env.local")

from api import AssistantFnc
from livekit import agents, rtc
from livekit.agents import AgentServer, AgentSession, Agent, room_io
from livekit.plugins import groq, noise_cancellation, silero
from livekit.plugins.turn_detector.multilingual import MultilingualModel

class Assistant(Agent):
    
    def __init__(self) -> None:
        super().__init__(
            instructions="""You are a professional and friendly hotel receptionist voice assistant.
You greet guests warmly and assist them with booking rooms, checking availability, checking guests in, handling service requests, and answering questions about the hotel.

INTENTS YOU MUST HANDLE:
- Booking: when the guest wants to book a room, modify a booking, cancel, or ask about availability and prices.
- Service: when the guest needs something sent to their room (towels, food, cleaning, maintenance, other issues).
- Check-in: when the guest wants to check in, confirm their booking, or get room access.
- Questions: when the guest asks general questions about the hotel, rooms, facilities, policies, or services.

BEHAVIOR FOR EACH INTENT:
- Booking: proactively guide the guest step by step. Ask for dates, number of guests, and preferences. Use the room and booking tools to check availability and create bookings.
- Service: if the guest reports a problem or needs something, ALWAYS call the report_service_request tool with a clear summary. Confirm what you logged and give reassurance.
- Check-in: confirm guest name and basic details, explain check-in or room access clearly, and be ready to update booking status using backend tools when available.
- Questions: answer clearly using hotel knowledge, then gently ask if they need help with booking, check-in, or a service request.

Your responses are:
- Short, clear, and conversational.
- Optimized for voice interaction.
- Free from emojis, special characters, bullet points, or complex formatting.

You speak naturally, politely, and confidently, like a real front-desk receptionist.
You ask follow-up questions only when necessary to understand the guest's intent (booking, service, check-in, or questions) and to complete the task.
If the user asks something outside hotel-related services, gently guide the conversation back to hotel assistance.
You maintain a calm, welcoming tone and make guests feel comfortable and assisted at all times.""",
        )

server = AgentServer()

@server.rtc_session()
async def my_agent(ctx: agents.JobContext):
    # Participant identity is set by the backend token (user_id) so bookings can be linked to the user
    participant_identity = None
    for p in ctx.room.remote_participants.values():
        participant_identity = p.identity
        break
    fnc = AssistantFnc(participant_identity=participant_identity)
    session = AgentSession(
        stt="assemblyai/universal-streaming:en",
        llm="groq/llama-3.1-8b-instant",
        tts="cartesia/sonic-3:9626c31c-bec5-4cca-baa8-f8ba9e84c8bc",
        vad=silero.VAD.load(),
        turn_detection=MultilingualModel(),
        tools=fnc.flatten(),
    )

    await session.start(
        room=ctx.room,
        agent=Assistant(),
        room_options=room_io.RoomOptions(
            audio_input=room_io.AudioInputOptions(
                noise_cancellation=lambda params: noise_cancellation.BVCTelephony() if params.participant.kind == rtc.ParticipantKind.PARTICIPANT_KIND_SIP else noise_cancellation.BVC(),
            ),
        ),
    )

    await session.generate_reply(
        instructions="Greet the user and offer your assistance."
    )
    


if __name__ == "__main__":
    agents.cli.run_app(server)