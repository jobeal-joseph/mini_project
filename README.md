# Hotel AI Assistant

Hotel web app with sign-in, voice assistant (LiveKit), and My Bookings. Users sign in or sign up, chat with the voice agent to book rooms, and view bookings from the database.

## Prerequisites

- Python 3.13+ (voice-agent and backend)
- Node.js 18+ (frontend)
- LiveKit Cloud project: [cloud.livekit.io](https://cloud.livekit.io) with `LIVEKIT_URL`, `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET` in `voice-agent/.env.local`

## Quick start

### 1. Backend API (auth + LiveKit token + bookings)

```bash
cd voice-agent
uv sync   # or: pip install -e ".[server]" if you add server deps
# Ensure .env.local has: LIVEKIT_URL, LIVEKIT_API_KEY, LIVEKIT_API_SECRET
python server.py
```

Runs at `http://localhost:5000`. CORS is set for `http://localhost:5173`.

### 2. Voice agent (LiveKit agent)

In a second terminal:

```bash
cd voice-agent
.venv\Scripts\Activate.ps1   # Windows
# or: source .venv/bin/activate  # macOS/Linux
uv run python agent.py dev
```

The agent connects to LiveKit Cloud and joins rooms when users connect from the frontend. Room name used by the frontend is `hotel-voice`.

### 3. Frontend

```bash
cd frontend
npm install
# Optional: copy .env.example to .env and set VITE_API_URL=http://localhost:5000
npm run dev
```

Open `http://localhost:5173`. Sign up or sign in, then use **Start voice chat** to talk to the assistant and book a room. **My Bookings** shows bookings from the database (linked to your user via LiveKit token identity).

## Token (LiveKit)

The backend issues a **LiveKit access token** for the frontend using `LIVEKIT_API_KEY` and `LIVEKIT_API_SECRET`. The token identity is set to the logged-in user's ID so the voice agent can attach bookings to that user. See [LiveKit token docs](https://docs.livekit.io/home/server/generating-tokens/).

## Project layout

- **frontend/** – React (Vite) app: login/signup, home (voice chat), My Bookings
- **voice-agent/** – LiveKit voice agent (`agent.py`), Flask API (`server.py`), DB (`hotel_db.py`, `api.py`)
