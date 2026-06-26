"""
database/models.py
──────────────────
SQLAlchemy models for ANUBIS core tables.
Enforces the six core entities: Club, Player, Match, KitColourProfile, PlayerMatchStat, FootballEvent.
"""

from __future__ import annotations

import datetime
import enum
from typing import Any, Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

# ── Base Classes & Mixins ─────────────────────────────────────────────────────

class Base(DeclarativeBase):
    """Root declarative base for all models."""
    type_annotation_map: dict[Any, Any] = {}


class TimestampMixin:
    """Adds created_at / updated_at to any model."""
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


class ClubScopedMixin:
    """
    Mixin that declares club_id on a model.
    The ORM middleware (db.py -> _apply_club_scope) filters by this column.
    """
    club_id: Mapped[int]
    club_id: Any = None


# ── Enums ─────────────────────────────────────────────────────────────────────

class Position(str, enum.Enum):
    GK = "GK"
    CB = "CB"
    LB = "LB"
    RB = "RB"
    CDM = "CDM"
    CM = "CM"
    CAM = "CAM"
    LW = "LW"
    RW = "RW"
    ST = "ST"
    UNKNOWN = "UNKNOWN"


class MatchStatus(str, enum.Enum):
    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    TEAM_LOCK_REQUIRED = "TEAM_LOCK_REQUIRED"
    EVENTS_RUNNING = "EVENTS_RUNNING"
    ANALYTICS_RUNNING = "ANALYTICS_RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class KitType(str, enum.Enum):
    HOME = "HOME"
    AWAY = "AWAY"
    THIRD = "THIRD"


class LightingVariant(str, enum.Enum):
    NEUTRAL = "NEUTRAL"
    BRIGHT = "BRIGHT"
    DARK = "DARK"


class EventType(str, enum.Enum):
    PASS = "PASS"
    TACKLE = "TACKLE"
    INTERCEPTION = "INTERCEPTION"
    DRIBBLE = "DRIBBLE"
    DEFENSIVE_DUEL = "DEFENSIVE_DUEL"
    CLEARANCE = "CLEARANCE"
    BALL_RECOVERY = "BALL_RECOVERY"
    SHOT = "SHOT"


class ShotOutcome(str, enum.Enum):
    ON_TARGET = "ON_TARGET"
    OFF_TARGET = "OFF_TARGET"
    BLOCKED = "BLOCKED"
    GOAL = "GOAL"


class PassDirection(str, enum.Enum):
    FORWARD = "FORWARD"
    BACKWARD = "BACKWARD"
    LATERAL = "LATERAL"


# ── Models ────────────────────────────────────────────────────────────────────

class Club(Base, TimestampMixin):
    __tablename__ = "clubs"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False, unique=True)
    short_code: Mapped[str] = mapped_column(String(10), nullable=False, unique=True)
    logo_path: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    primary_colour: Mapped[Optional[str]] = mapped_column(String(7), nullable=True)  # hex code
    secondary_colour: Mapped[Optional[str]] = mapped_column(String(7), nullable=True)
    city: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    country: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False)

    # Relationships
    players: Mapped[list[Player]] = relationship(
        "Player", back_populates="club", cascade="all, delete-orphan"
    )
    matches: Mapped[list[Match]] = relationship(
        "Match", back_populates="club", cascade="all, delete-orphan"
    )
    kit_profiles: Mapped[list[KitColourProfile]] = relationship(
        "KitColourProfile", back_populates="club", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Club id={self.id} name={self.name!r}>"


class Player(Base, ClubScopedMixin, TimestampMixin):
    __tablename__ = "players"
    __table_args__ = (
        UniqueConstraint("club_id", "jersey_number", name="uq_club_jersey"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    club_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("clubs.id", ondelete="CASCADE"), nullable=False, index=True
    )

    display_name: Mapped[str] = mapped_column(String(100), nullable=False)
    jersey_number: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    position: Mapped[Position] = mapped_column(
        Enum(Position), default=Position.UNKNOWN, nullable=False
    )

    track_id_home: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    track_id_away: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    height_cm: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    weight_kg: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    age: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    nationality: Mapped[Optional[str]] = mapped_column(String(60), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Relationships
    club: Mapped[Club] = relationship("Club", back_populates="players")
    match_stats: Mapped[list[PlayerMatchStat]] = relationship(
        "PlayerMatchStat", back_populates="player", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Player id={self.id} name={self.display_name!r} #{self.jersey_number}>"


class Match(Base, ClubScopedMixin, TimestampMixin):
    __tablename__ = "matches"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    club_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("clubs.id", ondelete="CASCADE"), nullable=False, index=True
    )

    home_team: Mapped[str] = mapped_column(String(100), nullable=False)
    away_team: Mapped[str] = mapped_column(String(100), nullable=False)
    match_date: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    venue: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    competition: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    match_week: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    video_path: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    video_duration_s: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    fps: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    total_frames: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    status: Mapped[MatchStatus] = mapped_column(
        Enum(MatchStatus), default=MatchStatus.PENDING, nullable=False
    )
    celery_task_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    progress_pct: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    home_score: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    away_score: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    # Relationships
    club: Mapped[Club] = relationship("Club", back_populates="matches")
    player_stats: Mapped[list[PlayerMatchStat]] = relationship(
        "PlayerMatchStat", back_populates="match", cascade="all, delete-orphan"
    )
    events: Mapped[list[FootballEvent]] = relationship(
        "FootballEvent", back_populates="match", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Match id={self.id} {self.home_team} vs {self.away_team}>"


class KitColourProfile(Base, ClubScopedMixin, TimestampMixin):
    __tablename__ = "kit_colour_profiles"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    club_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("clubs.id", ondelete="CASCADE"), nullable=False, index=True
    )
    kit_type: Mapped[KitType] = mapped_column(Enum(KitType), nullable=False)
    lighting_variant: Mapped[LightingVariant] = mapped_column(
        Enum(LightingVariant), nullable=False
    )

    # HSV lower bounds
    hue_low: Mapped[float] = mapped_column(Float, nullable=False)
    saturation_low: Mapped[float] = mapped_column(Float, nullable=False)
    value_low: Mapped[float] = mapped_column(Float, nullable=False)

    # HSV upper bounds
    hue_high: Mapped[float] = mapped_column(Float, nullable=False)
    saturation_high: Mapped[float] = mapped_column(Float, nullable=False)
    value_high: Mapped[float] = mapped_column(Float, nullable=False)

    secondary_json: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    club: Mapped[Club] = relationship("Club", back_populates="kit_profiles")

    def to_hsv_range(self) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
        """Return (lower, upper) HSV tuples."""
        return (
            (self.hue_low, self.saturation_low, self.value_low),
            (self.hue_high, self.saturation_high, self.value_high),
        )


class PlayerMatchStat(Base, ClubScopedMixin, TimestampMixin):
    __tablename__ = "player_match_stats"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    club_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("clubs.id", ondelete="CASCADE"), nullable=False, index=True
    )
    match_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("matches.id", ondelete="CASCADE"), nullable=False, index=True
    )
    player_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("players.id", ondelete="SET NULL"), nullable=True, index=True
    )

    team_flag: Mapped[str] = mapped_column(String(10), default="MY_TEAM", nullable=False)
    track_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    display_name: Mapped[str] = mapped_column(String(100), default="Unknown")

    # Raw event counts
    goals: Mapped[int] = mapped_column(Integer, default=0)
    assists: Mapped[int] = mapped_column(Integer, default=0)
    shots_total: Mapped[int] = mapped_column(Integer, default=0)
    shots_on_target: Mapped[int] = mapped_column(Integer, default=0)
    passes_total: Mapped[int] = mapped_column(Integer, default=0)
    passes_completed: Mapped[int] = mapped_column(Integer, default=0)
    key_passes: Mapped[int] = mapped_column(Integer, default=0)
    tackles_total: Mapped[int] = mapped_column(Integer, default=0)
    tackles_won: Mapped[int] = mapped_column(Integer, default=0)
    interceptions: Mapped[int] = mapped_column(Integer, default=0)
    dribbles_attempted: Mapped[int] = mapped_column(Integer, default=0)
    dribbles_completed: Mapped[int] = mapped_column(Integer, default=0)
    defensive_duels: Mapped[int] = mapped_column(Integer, default=0)
    defensive_duels_won: Mapped[int] = mapped_column(Integer, default=0)
    clearances: Mapped[int] = mapped_column(Integer, default=0)
    ball_recoveries: Mapped[int] = mapped_column(Integer, default=0)
    aerial_duels_won: Mapped[int] = mapped_column(Integer, default=0)

    # Physical metrics
    distance_km: Mapped[float] = mapped_column(Float, default=0.0)
    sprint_count: Mapped[int] = mapped_column(Integer, default=0)
    top_speed_ms: Mapped[float] = mapped_column(Float, default=0.0)
    avg_speed_ms: Mapped[float] = mapped_column(Float, default=0.0)
    sprint_speed_first_15_ms: Mapped[float] = mapped_column(Float, default=0.0)
    sprint_speed_last_15_ms: Mapped[float] = mapped_column(Float, default=0.0)

    # Computed scores
    offensive_impact_score: Mapped[float] = mapped_column(Float, default=0.0)
    fatigue_index: Mapped[float] = mapped_column(Float, default=0.0)

    # JSON blobs
    radar_data: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    heatmap_data: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)

    # Relationships
    match: Mapped[Match] = relationship("Match", back_populates="player_stats")
    player: Mapped[Optional[Player]] = relationship(
        "Player", back_populates="match_stats"
    )

    def __repr__(self) -> str:
        return (
            f"<PlayerMatchStat match={self.match_id} "
            f"player={self.display_name} flag={self.team_flag}>"
        )


class FootballEvent(Base, ClubScopedMixin, TimestampMixin):
    __tablename__ = "football_events"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    club_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("clubs.id", ondelete="CASCADE"), nullable=False, index=True
    )
    match_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("matches.id", ondelete="CASCADE"), nullable=False, index=True
    )

    event_type: Mapped[EventType] = mapped_column(Enum(EventType), nullable=False, index=True)
    team_flag: Mapped[str] = mapped_column(String(10), default="MY_TEAM", nullable=False, index=True)

    player_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("players.id", ondelete="SET NULL"), nullable=True
    )
    player_track_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    player_display_name: Mapped[str] = mapped_column(String(100), default="Unknown")

    secondary_player_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("players.id", ondelete="SET NULL"), nullable=True
    )
    secondary_track_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    secondary_display_name: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    frame_start: Mapped[int] = mapped_column(Integer, nullable=False)
    frame_end: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    timestamp_s: Mapped[float] = mapped_column(Float, nullable=False)

    origin_x: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    origin_y: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    destination_x: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    destination_y: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    outcome: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    shot_outcome: Mapped[Optional[ShotOutcome]] = mapped_column(
        Enum(ShotOutcome), nullable=True
    )
    pass_direction: Mapped[Optional[PassDirection]] = mapped_column(
        Enum(PassDirection), nullable=True
    )
    is_key_pass: Mapped[bool] = mapped_column(default=False)
    is_assist: Mapped[bool] = mapped_column(default=False)
    confidence: Mapped[float] = mapped_column(Float, default=1.0)

    raw_data: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    # Relationships
    match: Mapped[Match] = relationship("Match", back_populates="events")

    def __repr__(self) -> str:
        return (
            f"<FootballEvent id={self.id} type={self.event_type} "
            f"frame={self.frame_start} flag={self.team_flag}>"
        )
