import hashlib
import secrets
import os
import jwt

from fastapi import Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from pydantic import BaseModel, Field
from sqlalchemy.exc import IntegrityError
from services.demo_replay_service import demo_replay_service
from services.demo_intelligence_service import demo_intelligence_service
from services.ai_service import AIServiceError

from database.mysql import SessionLocal
from database.models import (
    User,
    PredictionRound,
)

from services.prediction_service import PREDICTION_OUTCOMES
from services.persistent_prediction_service import DatabasePredictionService
import asyncio
import json
import logging

from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from services.match_intelligence_service import MatchIntelligenceService

from fastapi import (
    FastAPI,
    WebSocket,
    WebSocketDisconnect,
    HTTPException,
    Query,
)
from fastapi.middleware.cors import CORSMiddleware

from services.normalization_service import NormalizationService
from services.live_match_poller import LiveMatchPoller
from services.sportmonks_client import SportmonksClient

from database.redis import redis_client, check_redis_connection
from database.redis_state import get_match_state


# --------------------------------------------------
# LOGGING
# --------------------------------------------------

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("pitch_xray.api")


# --------------------------------------------------
# SERVICES
# --------------------------------------------------

poller = LiveMatchPoller()
sportmonks_client = SportmonksClient()
poller_task = None

 # Lazy AI service initialization
intelligence_service = None
  
  
def get_intelligence_service():
      global intelligence_service
  
      if intelligence_service is None:
          intelligence_service = MatchIntelligenceService()
  
      return intelligence_service
class RegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    username_or_email: str
    password: str


class PredictionRequest(BaseModel):
    user_id: int = Field(gt=0)
    choice: str


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    iterations = 310000

    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        iterations,
    ).hex()

    return f"pbkdf2_sha256${iterations}${salt}${digest}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        algorithm, iterations, salt, expected = stored_hash.split("$")

        if algorithm != "pbkdf2_sha256":
            return False

        actual = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt.encode("utf-8"),
            int(iterations),
        ).hex()

        return secrets.compare_digest(actual, expected)

    except (ValueError, TypeError):
        return False
    # --------------------------------------------------
# JWT AUTHENTICATION
# --------------------------------------------------

JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
JWT_EXPIRE_MINUTES = 60 * 24  # 24 hours

if not JWT_SECRET_KEY:
    raise RuntimeError("JWT_SECRET_KEY is missing from environment variables.")

security = HTTPBearer(auto_error=False)


def create_access_token(user_id: int):
    now = datetime.now(timezone.utc)

    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + timedelta(minutes=JWT_EXPIRE_MINUTES),
    }

    return jwt.encode(
        payload,
        JWT_SECRET_KEY,
        algorithm=JWT_ALGORITHM,
    )


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=401,
            detail="Authentication required.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        payload = jwt.decode(
            credentials.credentials,
            JWT_SECRET_KEY,
            algorithms=[JWT_ALGORITHM],
        )

        user_id = int(payload.get("sub"))

    except (jwt.InvalidTokenError, TypeError, ValueError):
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired access token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    with SessionLocal() as db:
        user = db.query(User).filter(
            User.id == user_id,
            User.is_active.is_(True),
        ).first()

        if user is None:
            raise HTTPException(
                status_code=401,
                detail="User not found or inactive.",
            )

        return {
            "id": user.id,
            "username": user.username,
            "email": user.email,
        }
# --------------------------------------------------
# APPLICATION LIFESPAN
# --------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    global poller_task

    logger.info("Starting WICKET WARS backend...")

    poller_task = asyncio.create_task(
        poller.run_forever()
    )

    yield

    logger.info("Stopping WICKET WARS backend...")

    poller.stop()

    if poller_task:
        await poller_task

    logger.info("Backend stopped.")


# --------------------------------------------------
# FASTAPI APPLICATION
# --------------------------------------------------

app = FastAPI(
    title="WICKET WARS API",
    description="AI-powered cricket prediction platform",
    version="1.0.0",
    lifespan=lifespan,
)


# --------------------------------------------------
# CORS
# --------------------------------------------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "https://wicket-wars.vercel.app",
        "https://wicket-wars-d8wck6apm-akshays-projects-b2d66928.vercel.app",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def extract_data(response):
    """
    Extract the data field from a Sportmonks response.
    """

    if isinstance(response, dict):
        return response.get("data", [])

    return []


def format_match(fixture, category):
    """
    Convert Sportmonks fixture data into frontend format.
    """

    localteam = fixture.get("localteam") or {}
    visitorteam = fixture.get("visitorteam") or {}
    league = fixture.get("league") or {}
    season = fixture.get("season") or {}
    venue = fixture.get("venue") or {}

    return {
        "id": fixture.get("id"),
        "category": category,
        "name": fixture.get("name"),
        "round": fixture.get("round"),
        "type": fixture.get("type"),
        "status": fixture.get("status"),
        "starting_at": fixture.get("starting_at"),

        "home_team": {
            "id": localteam.get("id") or fixture.get("localteam_id"),
            "name": localteam.get("name", "TBD"),
            "code": localteam.get("code"),
            "logo": localteam.get("image_path"),
        },

        "away_team": {
            "id": visitorteam.get("id") or fixture.get("visitorteam_id"),
            "name": visitorteam.get("name", "TBD"),
            "code": visitorteam.get("code"),
            "logo": visitorteam.get("image_path"),
        },

        "league": {
            "id": league.get("id") or fixture.get("league_id"),
            "name": league.get("name"),
            "code": league.get("code"),
            "logo": league.get("image_path"),
        },

        "season": season.get("name"),
        "venue": venue.get("name"),

        "runs": fixture.get("runs", []),
        "localteam_dl_data": fixture.get("localteam_dl_data"),
        "visitorteam_dl_data": fixture.get("visitorteam_dl_data"),
    }


# --------------------------------------------------
# ROOT
# --------------------------------------------------

@app.get("/")
def root():
    return {
        "app": "WICKET WARS",
        "status": "running",
        "message": "Cricket prediction backend is running",
    }


# --------------------------------------------------
# HEALTH CHECK
# --------------------------------------------------

@app.get("/health")
def health():
    try:
        redis_status = check_redis_connection()

    except Exception:
        logger.exception("Redis health check failed")

        return {
            "status": "unhealthy",
            "redis": "disconnected",
        }

    return {
        "status": "healthy",
        "redis": "connected" if redis_status else "disconnected",
        "poller_running": poller.running,
    }


# --------------------------------------------------
# GET LIVE AND UPCOMING MATCHES
# --------------------------------------------------

@app.get("/api/matches")
async def get_matches(
    days: int = Query(default=30, ge=1, le=90)
):
    """
    Fetch live matches and upcoming fixtures from Sportmonks.
    """

    try:
        # Fetch live matches.
        live_response = await sportmonks_client.get_live_scores()
        live_fixtures = extract_data(live_response)

        # Fetch upcoming fixtures.
        today = datetime.now(timezone.utc).date()
        end_date = today + timedelta(days=days)

        fixture_response = await sportmonks_client.get_fixtures_between(
            today.isoformat(),
            end_date.isoformat(),
        )

        fixtures = extract_data(fixture_response)

        live_matches = []
        upcoming_matches = []

        live_ids = set()

        # Process live matches.
        for fixture in live_fixtures:
            fixture_id = fixture.get("id")

            if fixture_id is None:
                continue

            live_ids.add(fixture_id)

            live_matches.append(
                format_match(fixture, "live")
            )

        # Process upcoming matches.
        for fixture in fixtures:
            fixture_id = fixture.get("id")

            if fixture_id is None or fixture_id in live_ids:
                continue

            if fixture.get("status") == "NS":
                upcoming_matches.append(
                    format_match(fixture, "upcoming")
                )

        upcoming_matches.sort(
            key=lambda match: match.get("starting_at") or ""
        )

        return {
            "status": "success",
            "source": "Sportmonks",
            "window_days": days,

            "counts": {
                "live": len(live_matches),
                "upcoming": len(upcoming_matches),
            },

            "matches": live_matches + upcoming_matches,
        }

    except Exception:
        logger.exception("Failed to fetch matches from Sportmonks")

        raise HTTPException(
            status_code=502,
            detail="Unable to retrieve cricket matches from the provider",
        )


# --------------------------------------------------
# MATCH ARENA - GET MATCH DETAILS
# --------------------------------------------------

@app.get("/api/matches/{fixture_id}")
async def get_match_details(fixture_id: int):

    try:
        # Fetch full fixture details.
        response = await sportmonks_client.get_fixture_details(
            fixture_id
        )

        fixture_data = extract_data(response)

        # Handle both list and dictionary responses.
        if isinstance(fixture_data, list):
            fixture_data = (
                fixture_data[0] if fixture_data else None
            )

        if not fixture_data:
            raise HTTPException(
                status_code=404,
                detail="Match not found",
            )

        # Normalize fixture data.
        normalizer = NormalizationService()

        snapshot = normalizer.normalize_fixture(
            fixture_data
        )

        fixture = snapshot.get("fixture", {})
        innings = snapshot.get("innings", [])
        deliveries = snapshot.get("deliveries", [])

        # Build scoreboard.
        scoreboard = []

        for inning in innings:
            scoreboard.append({
                "innings": inning.get("inning"),
                "team_id": inning.get("team_id"),

                "runs": inning.get(
                    "official_runs",
                    inning.get("total_runs", 0),
                ),

                "wickets": inning.get(
                    "official_wickets",
                    inning.get("wickets", 0),
                ),

                "overs": inning.get("overs"),
                "legal_balls": inning.get("legal_balls", 0),
                "fours": inning.get("fours", 0),
                "sixes": inning.get("sixes", 0),
                "extras": inning.get("extras", {}),
            })

        # Get latest 12 deliveries.
        recent_deliveries = []

        for delivery in deliveries[-12:]:
            recent_deliveries.append({
                "id": delivery.get("id"),
                "innings": delivery.get("innings"),
                "over_ball": delivery.get("over_ball"),
                "batter": delivery.get("batter"),
                "bowler": delivery.get("bowler"),
                "runs": delivery.get("runs", {}),
                "extras": delivery.get("extras", {}),
                "is_wicket": delivery.get("is_wicket", False),
                "is_four": delivery.get("is_four", False),
                "is_six": delivery.get("is_six", False),
                "is_legal": delivery.get("is_legal", True),
                "dismissal_type": delivery.get("dismissal_type"),
            })

        return {
            "success": True,
            "fixture": fixture,
            "scoreboard": scoreboard,
            "recent_deliveries": recent_deliveries,
            "delivery_count": len(deliveries),
            "validation": snapshot.get("validation", {}),
        }

    except HTTPException:
        raise

    except Exception:
        logger.exception(
            "Failed to fetch details for fixture %s",
            fixture_id,
        )

        raise HTTPException(
            status_code=500,
            detail="Unable to load match details",
        )


# --------------------------------------------------
# AI MATCH INTELLIGENCE
# --------------------------------------------------

@app.get("/api/matches/{fixture_id}/intelligence")
async def get_match_intelligence(fixture_id: int):
    """
    Generate or retrieve shared AI match intelligence.

    Includes:
    1. Strategic over-level insight.
    2. Upcoming delivery-level prediction clue.
    """

    try:
        # Fetch complete fixture data.
        response = await sportmonks_client.get_fixture_details(
            fixture_id
        )

        fixture_data = extract_data(response)

        if isinstance(fixture_data, list):
            fixture_data = (
                fixture_data[0] if fixture_data else None
            )

        if not isinstance(fixture_data, dict):
            raise HTTPException(
                status_code=404,
                detail="Match not found",
            )

        # Normalize cricket data.
        normalizer = NormalizationService()

        snapshot = normalizer.normalize_fixture(
            fixture_data
        )

        # Get shared AI intelligence service.
        service = get_intelligence_service()

        # Generate or retrieve cached intelligence.
        result = await service.get_match_intelligence(
            snapshot
        )

        return {
            "success": True,
            **result,
        }

    except HTTPException:
        raise

    except Exception:
        logger.exception(
            "AI intelligence failed for fixture %s",
            fixture_id,
        )

        raise HTTPException(
            status_code=502,
            detail="Unable to generate match intelligence",
        )

# --------------------------------------------------
# GET CACHED LIVE MATCH STATE
# --------------------------------------------------

@app.get("/api/matches/{fixture_id}/state")
def match_state(fixture_id: int):

    try:
        state = get_match_state(fixture_id)

    except Exception:
        logger.exception("Failed to retrieve match state")

        raise HTTPException(
            status_code=500,
            detail="Could not retrieve match state",
        )

    if state is None:
        return {
            "status": "not_found",
            "fixture_id": fixture_id,
            "message": "No cached state found for this match",
        }

    return state


# --------------------------------------------------
# WEBSOCKET - LIVE MATCH UPDATES
# --------------------------------------------------

@app.websocket("/ws/matches/{fixture_id}")
async def match_updates(
    websocket: WebSocket,
    fixture_id: int,
):
    await websocket.accept()

    channel = f"pitchxray:match:{fixture_id}:updates"

    pubsub = redis_client.pubsub()

    try:
        # Subscribe to Redis updates.
        await asyncio.to_thread(
            pubsub.subscribe,
            channel,
        )

        # Send initial cached state.
        initial_state = await asyncio.to_thread(
            get_match_state,
            fixture_id,
        )

        await websocket.send_json({
            "event": "connected",
            "fixture_id": fixture_id,
            "match_state": initial_state,
        })

        # Listen for new match updates.
        while True:
            message = await asyncio.to_thread(
                pubsub.get_message,
                True,
                1.0,
            )

            if message and message.get("type") == "message":
                payload = message.get("data")

                if isinstance(payload, bytes):
                    payload = payload.decode("utf-8")

                if isinstance(payload, str):
                    payload = json.loads(payload)

                await websocket.send_json(payload)

    except WebSocketDisconnect:
        logger.info(
            "WebSocket disconnected for fixture %s",
            fixture_id,
        )

    except Exception:
        logger.exception(
            "WebSocket error for fixture %s",
            fixture_id,
        )

    finally:
        await asyncio.to_thread(
            pubsub.close
        )
# --------------------------------------------------
# USER REGISTRATION
# --------------------------------------------------

@app.post("/api/auth/register")
def register_user(payload: RegisterRequest):
    username = payload.username.strip()
    email = payload.email.strip().lower()

    if not username or not email or "@" not in email:
        raise HTTPException(
            status_code=400,
            detail="Enter a valid username and email.",
        )

    with SessionLocal() as db:
        user = User(
            username=username,
            email=email,
            password_hash=hash_password(payload.password),
            is_active=True,
        )

        db.add(user)

        try:
            db.commit()
            db.refresh(user)

        except IntegrityError:
            db.rollback()
            raise HTTPException(
                status_code=409,
                detail="Username or email is already registered.",
            )

        return {
    "success": True,
    "access_token": create_access_token(user.id),
    "token_type": "bearer",
    "expires_in": JWT_EXPIRE_MINUTES * 60,
    "user": {
        "id": user.id,
        "username": user.username,
        "email": user.email,
    },
}

# --------------------------------------------------
# USER LOGIN
# --------------------------------------------------

@app.post("/api/auth/login")
def login_user(payload: LoginRequest):
    with SessionLocal() as db:
        user = db.query(User).filter(
            (User.username == payload.username_or_email)
            | (User.email == payload.username_or_email.lower())
        ).first()

        if (
            user is None
            or not user.is_active
            or not verify_password(
                payload.password,
                user.password_hash,
            )
        ):
            raise HTTPException(
                status_code=401,
                detail="Invalid username/email or password.",
            )

        return {
            "success": True,
            "access_token": create_access_token(user.id),
            "token_type": "bearer",
            "expires_in": JWT_EXPIRE_MINUTES * 60,
            "user": {
                "id": user.id,
                "username": user.username,
                "email": user.email,
            },
        }

# --------------------------------------------------
# GET ACTIVE PREDICTION ROUND
# --------------------------------------------------

@app.get("/api/matches/{fixture_id}/prediction")
def get_active_prediction(fixture_id: int):
    state_service = poller.match_states.get(fixture_id)

    if state_service is None or not state_service.initialized:
        return {
            "success": True,
            "available": False,
            "message": "No active prediction session.",
        }

    active_round = state_service.active_round

    if (
        active_round is None
        or active_round.status != "OPEN"
        or state_service.match_phase != "LIVE"
    ):
        return {
            "success": True,
            "available": False,
            "message": "No open prediction round.",
            "match_state": state_service.get_state(),
        }

    with SessionLocal() as db:
        round_record = db.query(PredictionRound).filter(
            PredictionRound.round_uuid == active_round.id
        ).first()

        if round_record is None:
            raise HTTPException(
                status_code=404,
                detail="Prediction round not found.",
            )

        return {
            "success": True,
            "available": True,
            "round_id": active_round.id,
            "fixture_id": fixture_id,
            "innings": round_record.innings_number,
            "target_legal_ball": round_record.target_legal_ball,
            "status": round_record.status,
            "options": [
                {"code": code, "label": label}
                for code, label in PREDICTION_OUTCOMES.items()
            ],
        }


# --------------------------------------------------
# SUBMIT PREDICTION
# --------------------------------------------------

@app.post("/api/matches/{fixture_id}/prediction")
def submit_match_prediction(
    fixture_id: int,
    payload: PredictionRequest,
):
    state_service = poller.match_states.get(fixture_id)

    if state_service is None or not state_service.initialized:
        raise HTTPException(
            status_code=404,
            detail="No active match prediction session.",
        )

    with SessionLocal() as db:
        user = db.query(User).filter(
            User.id == payload.user_id,
            User.is_active.is_(True),
        ).first()

        if user is None:
            raise HTTPException(
                status_code=404,
                detail="User not found or inactive.",
            )

    try:
        result = state_service.submit_prediction(
            user_id=payload.user_id,
            choice=payload.choice,
        )

        return {
            "success": True,
            "message": "Prediction locked successfully.",
            "prediction": result,
        }

    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    except Exception:
        logger.exception("Prediction submission failed")
        raise HTTPException(
            status_code=500,
            detail="Unable to submit prediction.",
        )


# --------------------------------------------------
# USER POINTS
# --------------------------------------------------

@app.get("/api/users/{user_id}/points")
def get_user_points(user_id: int):
    with SessionLocal() as db:
        user = db.query(User).filter(User.id == user_id).first()

        if user is None:
            raise HTTPException(
                status_code=404,
                detail="User not found.",
            )

    service = DatabasePredictionService()

    return {
        "success": True,
        "user_id": user_id,
        "points": service.get_user_points(user_id),
    }


# --------------------------------------------------
# USER PREDICTION HISTORY
# --------------------------------------------------

@app.get("/api/users/{user_id}/history")
def get_user_prediction_history(user_id: int):
    with SessionLocal() as db:
        user = db.query(User).filter(User.id == user_id).first()

        if user is None:
            raise HTTPException(
                status_code=404,
                detail="User not found.",
            )

    service = DatabasePredictionService()

    history = service.get_user_round_history(user_id)

    return {
        "success": True,
        "user_id": user_id,
        "total_predictions": len(history),
        "history": history,
    }

# --------------------------------------------------
# WICKET WARS DEMO REPLAY API
# --------------------------------------------------



@app.post("/api/demo/start")
async def start_demo_replay(
    session_id: str = Query(..., min_length=1, max_length=100),
):
    fixture_data = None

    # Visual metadata is optional.
    # The replay itself always loads from TiDB.
    try:
        response = await sportmonks_client.get_fixture_details(72065)
        fixture_data = extract_data(response)

        if isinstance(fixture_data, list):
            fixture_data = fixture_data[0] if fixture_data else None

        if not isinstance(fixture_data, dict):
            fixture_data = None
            logger.warning(
                "Demo fixture metadata unavailable; "
                "continuing with database replay."
            )

    except Exception:
        logger.exception(
            "Could not fetch demo visual metadata. "
            "Continuing with TiDB replay."
        )
        fixture_data = None

    try:
        return demo_replay_service.start(
            session_id=session_id,
            fixture_id=72065,
            fixture_data=fixture_data,
        )

    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    except Exception:
        logger.exception("Failed to start demo replay")
        raise HTTPException(
            status_code=500,
            detail="Unable to start demo replay",
        )


@app.post("/api/demo/next")
def advance_demo_replay(
    session_id: str = Query(..., min_length=1, max_length=100),
):
    try:
        return demo_replay_service.next_delivery(session_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@app.post("/api/demo/reset")
def reset_demo_replay(
    session_id: str = Query(..., min_length=1, max_length=100),
):
    try:
        return demo_replay_service.reset(session_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

@app.post("/api/demo/predict")
def submit_demo_prediction(
    session_id: str = Query(..., min_length=1, max_length=100),
    user_id: int = Query(..., gt=0),
    choice: str = Query(...),
):
    try:
        return demo_replay_service.submit_prediction(
            session_id=session_id,
            user_id=user_id,
            choice=choice,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.get("/api/demo/points")
def get_demo_points(
    session_id: str = Query(..., min_length=1, max_length=100),
    user_id: int = Query(..., gt=0),
):
    try:
        return demo_replay_service.get_user_points(
            session_id=session_id,
            user_id=user_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

@app.get("/api/demo/intelligence")
async def get_demo_intelligence(
    session_id: str = Query(..., min_length=1, max_length=100),
):
    try:
        context = demo_replay_service.get_ai_context(session_id)

        return await demo_intelligence_service.get_intelligence(context)

    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    except AIServiceError as exc:
        logger.exception("Demo AI generation failed")
        raise HTTPException(status_code=503, detail=str(exc))

    except Exception:
        logger.exception("Unexpected demo intelligence error")
        raise HTTPException(
            status_code=502,
            detail="Unable to generate demo AI intelligence.",
        )
