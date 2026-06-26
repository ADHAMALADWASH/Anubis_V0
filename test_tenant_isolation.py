"""
tests/test_tenant_isolation.py
───────────────────────────────
Test tenant isolation: confirm that club A's query never returns club B's data
"""
import pytest
from app.models.match import Match
from app.core.database import set_active_club_id, SessionFactory

def test_tenant_isolation_strict(db_session):
    """
    Test tenant isolation: confirm that club A's query never returns club B's data.
    
    Takes: pytest fixture for db_session.
    Returns: None.
    Raises: AssertionError if isolation fails.
    """
    # Create Match for Club 1
    set_active_club_id(None) # disable scope to insert
    m1 = Match(club_id=1, home_team="Team A", away_team="Team B")
    m2 = Match(club_id=2, home_team="Team C", away_team="Team D")
    db_session.add_all([m1, m2])
    db_session.commit()
    
    # Act as Club 1
    set_active_club_id(1)
    matches_c1 = db_session.query(Match).all()
    assert len(matches_c1) == 1
    assert matches_c1[0].club_id == 1
    
    # Act as Club 2
    set_active_club_id(2)
    matches_c2 = db_session.query(Match).all()
    assert len(matches_c2) == 1
    assert matches_c2[0].club_id == 2
