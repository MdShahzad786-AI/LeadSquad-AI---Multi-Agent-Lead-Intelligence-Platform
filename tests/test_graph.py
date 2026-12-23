"""
Unit tests for SCOUT Multi-Agent State Machine Graph Orchestrator.
"""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from database.db import Base
from workflows.states import ScoutGraphState
from workflows.scout_graph import ScoutGraphOrchestrator


@pytest.fixture
def db_session():
    test_engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        echo=False
    )
    Base.metadata.create_all(bind=test_engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


def test_graph_state_machine_execution(db_session):
    orchestrator = ScoutGraphOrchestrator()
    initial_state = ScoutGraphState(
        location="Dubai, UAE",
        agency_service="Website Design & Development",
        categories=["Restaurants"],
        total_limit=3
    )

    steps_recorded = []

    def record_progress(msg: str, pct: float):
        steps_recorded.append((msg, pct))

    final_state = orchestrator.run_graph(
        db=db_session,
        initial_state=initial_state,
        progress_callback=record_progress
    )

    assert final_state.is_completed is True
    assert final_state.current_node == "COMPLETED"
    assert len(final_state.errors) == 0
    assert final_state.total_discovered > 0
    assert len(final_state.discovered_business_ids) == final_state.total_discovered
    assert len(final_state.scored_lead_ids) == final_state.total_discovered
    assert len(final_state.draft_ids) == final_state.total_discovered
    assert len(steps_recorded) > 0
