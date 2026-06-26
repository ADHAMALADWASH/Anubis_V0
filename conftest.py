"""
tests/conftest.py
──────────────────
Shared pytest fixtures for all event engine tests.
All fixtures use synthetic pitch-coordinate sequences — no real video.
"""
import pytest
from app.events.base import (
    BallSnapshot, MatchState, PlayerSnapshot, PossessionState
)


def make_player(
    track_id: int,
    team_id: int,
    x: float,
    y: float,
    team_flag: str = "MY_TEAM",
    name: str = "Player",
    speed: float = 0.0,
) -> PlayerSnapshot:
    return PlayerSnapshot(
        track_id=track_id,
        team_id=team_id,
        team_flag=team_flag,
        pitch_x=x,
        pitch_y=y,
        speed_ms=speed,
        display_name=name,
    )


def make_ball(x: float, y: float, frame: int = 0, dx: float = 0.0, dy: float = 0.0) -> BallSnapshot:
    return BallSnapshot(
        pitch_x=x, pitch_y=y, frame_idx=frame,
        trajectory_dx=dx, trajectory_dy=dy,
    )


def make_state(
    frame_idx: int,
    players: list,
    ball: BallSnapshot = None,
    possession: PossessionState = None,
    fps: float = 25.0,
) -> MatchState:
    return MatchState(
        frame_idx=frame_idx,
        timestamp_s=frame_idx / fps,
        fps=fps,
        players=players,
        ball=ball or make_ball(52.5, 34.0),
        possession=possession or PossessionState(),
    )


def possession_with_holder(
    holder_id: int,
    holder_team: int,
    x: float,
    y: float,
    frame: int,
    prev_id: int = None,
    prev_team: int = None,
    prev_x: float = None,
    prev_y: float = None,
) -> PossessionState:
    p = PossessionState()
    p.holder_track_id = holder_id
    p.holder_team_id = holder_team
    p.holder_pitch_x = x
    p.holder_pitch_y = y
    p.held_since_frame = frame
    p.is_loose = False
    p.prev_holder_track_id = prev_id
    p.prev_holder_team_id = prev_team
    p.prev_holder_pitch_x = prev_x
    p.prev_holder_pitch_y = prev_y
    return p


def loose_possession(
    since_frame: int,
    prev_id: int = None,
    prev_team: int = None,
    prev_x: float = None,
    prev_y: float = None,
) -> PossessionState:
    p = PossessionState()
    p.is_loose = True
    p.loose_since_frame = since_frame
    p.holder_track_id = None
    p.holder_team_id = None
    p.prev_holder_track_id = prev_id
    p.prev_holder_team_id = prev_team
    p.prev_holder_pitch_x = prev_x
    p.prev_holder_pitch_y = prev_y
    return p


@pytest.fixture
def db_session():
    """Provides a clean database session for testing."""
    from app.core.database import SessionFactory, engine
    from app.models.base import Base
    import app.models  # Register all models
    
    Base.metadata.create_all(bind=engine)
    
    session = SessionFactory()
    from app.core.database import set_active_club_id
    set_active_club_id(None)
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)

