
from datetime import datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from database.mysql import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    email: Mapped[str | None] = mapped_column(String(255), unique=True, nullable=True)
    password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class Match(Base):
    __tablename__ = "matches"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    fixture_id: Mapped[int] = mapped_column(BigInteger, unique=True, nullable=False)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="scheduled")
    data_mode: Mapped[str] = mapped_column(String(20), nullable=False, default="historical")
    home_team_id: Mapped[int | None] = mapped_column(BigInteger)
    away_team_id: Mapped[int | None] = mapped_column(BigInteger)
    home_team_name: Mapped[str | None] = mapped_column(String(100))
    away_team_name: Mapped[str | None] = mapped_column(String(100))
    venue: Mapped[str | None] = mapped_column(String(255))
    league: Mapped[str | None] = mapped_column(String(150))
    starting_at: Mapped[datetime | None] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )


class Innings(Base):
    __tablename__ = "innings"
    __table_args__ = (
        UniqueConstraint("match_id", "innings_number", name="uq_match_innings"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    match_id: Mapped[int] = mapped_column(ForeignKey("matches.id", ondelete="CASCADE"))
    innings_number: Mapped[int] = mapped_column(Integer, nullable=False)
    team_id: Mapped[int | None] = mapped_column(BigInteger)
    team_name: Mapped[str | None] = mapped_column(String(100))
    runs: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    wickets: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    legal_balls: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )


class Delivery(Base):
    __tablename__ = "deliveries"
    __table_args__ = (
        UniqueConstraint(
            "match_id", "provider_delivery_id", name="uq_match_provider_delivery"
        ),
        Index("ix_delivery_match_innings", "match_id", "innings_number"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    match_id: Mapped[int] = mapped_column(ForeignKey("matches.id", ondelete="CASCADE"))
    innings_id: Mapped[int | None] = mapped_column(
        ForeignKey("innings.id", ondelete="SET NULL")
    )
    provider_delivery_id: Mapped[str] = mapped_column(String(100), nullable=False)
    innings_number: Mapped[int] = mapped_column(Integer, nullable=False)
    scoreboard: Mapped[str | None] = mapped_column(String(30))
    over_ball: Mapped[str | None] = mapped_column(String(20))
    batter_id: Mapped[int | None] = mapped_column(BigInteger)
    bowler_id: Mapped[int | None] = mapped_column(BigInteger)
    batter_name: Mapped[str | None] = mapped_column(String(100))
    bowler_name: Mapped[str | None] = mapped_column(String(100))
    runs_raw: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    byes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    leg_byes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_runs: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_legal: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_wicket: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_four: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_six: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    dismissal_type: Mapped[str | None] = mapped_column(String(80))
    raw_data: Mapped[dict | None] = mapped_column(JSON)
    recorded_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class PredictionRound(Base):
    __tablename__ = "prediction_rounds"
    __table_args__ = (
        UniqueConstraint(
            "match_id",
            "innings_number",
            "target_legal_ball",
            name="uq_match_innings_target_ball",
        ),
        CheckConstraint(
            "target_legal_ball > 0", name="ck_round_target_ball_positive"
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    round_uuid: Mapped[str] = mapped_column(String(36), unique=True, nullable=False)
    match_id: Mapped[int] = mapped_column(ForeignKey("matches.id", ondelete="CASCADE"))
    innings_number: Mapped[int] = mapped_column(Integer, nullable=False)
    target_legal_ball: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="OPEN", nullable=False)
    actual_outcome: Mapped[str | None] = mapped_column(String(20))
    settled_delivery_id: Mapped[int | None] = mapped_column(
        ForeignKey("deliveries.id", ondelete="SET NULL")
    )
    opened_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    cutoff_at: Mapped[datetime | None] = mapped_column(DateTime)
    settled_at: Mapped[datetime | None] = mapped_column(DateTime)


class Prediction(Base):
    __tablename__ = "predictions"
    __table_args__ = (
        UniqueConstraint("round_id", "user_id", name="uq_round_user_prediction"),
        Index("ix_prediction_user", "user_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    round_id: Mapped[int] = mapped_column(
        ForeignKey("prediction_rounds.id", ondelete="CASCADE")
    )
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    choice: Mapped[str] = mapped_column(String(20), nullable=False)
    is_correct: Mapped[bool | None] = mapped_column(Boolean)
    points_awarded: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    submitted_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    locked_at: Mapped[datetime | None] = mapped_column(DateTime)


class ScoreLedger(Base):
    __tablename__ = "score_ledger"
    __table_args__ = (
        UniqueConstraint(
            "user_id", "round_id", "reason", name="uq_user_round_score_reason"
        ),
        Index("ix_score_user_created", "user_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    round_id: Mapped[int] = mapped_column(
        ForeignKey("prediction_rounds.id", ondelete="CASCADE")
    )
    points_delta: Mapped[int] = mapped_column(Integer, nullable=False)
    reason: Mapped[str] = mapped_column(String(50), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class Clue(Base):
    __tablename__ = "clues"
    __table_args__ = (
        Index("ix_clue_match_state", "match_id", "state_version"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    match_id: Mapped[int] = mapped_column(ForeignKey("matches.id", ondelete="CASCADE"))
    round_id: Mapped[int | None] = mapped_column(
        ForeignKey("prediction_rounds.id", ondelete="SET NULL")
    )
    state_version: Mapped[str] = mapped_column(String(100), nullable=False)
    clue_text: Mapped[str] = mapped_column(Text, nullable=False)
    evidence: Mapped[dict | None] = mapped_column(JSON)
    model_name: Mapped[str | None] = mapped_column(String(100))
    generated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime)

class DemoPrediction(Base):
    __tablename__ = "demo_predictions"
    __table_args__ = (
        UniqueConstraint(
            "session_id",
            "provider_delivery_id",
            "user_id",
            name="uq_demo_session_delivery_user",
        ),
        Index("ix_demo_prediction_user", "user_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(String(100), nullable=False)
    fixture_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    provider_delivery_id: Mapped[str] = mapped_column(String(100), nullable=False)
    innings_number: Mapped[int] = mapped_column(Integer, nullable=False)
    over_ball: Mapped[str | None] = mapped_column(String(20))
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    choice: Mapped[str] = mapped_column(String(20), nullable=False)
    actual_outcome: Mapped[str | None] = mapped_column(String(20))
    is_correct: Mapped[bool | None] = mapped_column(Boolean)
    points_awarded: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="PENDING", nullable=False)
    submitted_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    settled_at: Mapped[datetime | None] = mapped_column(DateTime)


class DemoScoreLedger(Base):
    __tablename__ = "demo_score_ledger"
    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "session_id",
            "provider_delivery_id",
            "reason",
            name="uq_demo_score_user_session_delivery",
        ),
        Index("ix_demo_score_user_created", "user_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    session_id: Mapped[str] = mapped_column(String(100), nullable=False)
    fixture_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    provider_delivery_id: Mapped[str] = mapped_column(String(100), nullable=False)
    points_delta: Mapped[int] = mapped_column(Integer, nullable=False)
    reason: Mapped[str] = mapped_column(String(50), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
