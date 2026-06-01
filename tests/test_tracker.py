from pipeline.tracker import SessionTracker


def test_get_or_create():
    tracker = SessionTracker()

    state = tracker.get_or_create(1)

    assert state.visitor_id == "VIS_000001"
    assert state.session_id == "SES_000001"


def test_get_or_create_returns_same_object():
    tracker = SessionTracker()

    state1 = tracker.get_or_create(1)
    state2 = tracker.get_or_create(1)

    assert state1 is state2


def test_next_seq():
    tracker = SessionTracker()

    state = tracker.get_or_create(1)

    assert tracker.next_seq(state) == 1
    assert tracker.next_seq(state) == 2
    assert tracker.next_seq(state) == 3