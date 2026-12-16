import importlib
import pytest

import impl


def _reload():
    importlib.reload(impl)


def test_r1_start_at_open_min_is_valid():
    _reload()
    bid = impl.book_room("R1", 480, 540)
    assert isinstance(bid, str) and bid
    bookings = impl.list_bookings("R1")
    assert len(bookings) == 1
    assert bookings[0]["startMin"] == 480
    assert bookings[0]["endMin"] == 540


def test_r1_end_at_close_min_is_valid():
    _reload()
    bid = impl.book_room("R1", 1020, 1080)
    assert isinstance(bid, str) and bid
    bookings = impl.list_bookings("R1")
    assert len(bookings) == 1
    assert bookings[0]["endMin"] == 1080


def test_r1_outside_open_window_rejected():
    _reload()
    with pytest.raises(ValueError):
        impl.book_room("R1", 470, 540)
    with pytest.raises(ValueError):
        impl.book_room("R1", 1020, 1090)
    assert impl.list_bookings("R1") == []


def test_r2_overlap_rejected():
    _reload()
    impl.book_room("R1", 480, 540)
    with pytest.raises(ValueError):
        impl.book_room("R1", 500, 560)
    assert len(impl.list_bookings("R1")) == 1


def test_r2_adjacent_bookings_allowed():
    _reload()
    b1 = impl.book_room("R1", 480, 540)
    b2 = impl.book_room("R1", 540, 600)
    assert b1 != b2
    bookings = impl.list_bookings("R1")
    assert len(bookings) == 2
    starts = sorted(b["startMin"] for b in bookings)
    assert starts == [480, 540]


def test_r3_zero_length_rejected():
    _reload()
    with pytest.raises(ValueError):
        impl.book_room("R1", 600, 600)
    assert impl.list_bookings("R1") == []


def test_r3_start_after_end_rejected():
    _reload()
    with pytest.raises(ValueError):
        impl.book_room("R1", 600, 540)
    assert impl.list_bookings("R1") == []


def test_r4_cancel_then_rebook_succeeds():
    _reload()
    bid = impl.book_room("R1", 600, 660)
    assert impl.cancel(bid) is True
    assert impl.list_bookings("R1") == []
    bid2 = impl.book_room("R1", 600, 660)
    assert isinstance(bid2, str) and bid2
    bookings = impl.list_bookings("R1")
    assert len(bookings) == 1
    assert bookings[0]["startMin"] == 600
    assert bookings[0]["endMin"] == 660


def test_r5_exactly_15_minutes_allowed():
    _reload()
    bid = impl.book_room("R1", 600, 615)
    assert isinstance(bid, str) and bid
    bookings = impl.list_bookings("R1")
    assert len(bookings) == 1
    assert bookings[0]["endMin"] - bookings[0]["startMin"] == 15


def test_r5_14_minutes_rejected():
    _reload()
    with pytest.raises(ValueError):
        impl.book_room("R1", 600, 614)
    assert impl.list_bookings("R1") == []


def test_cancel_unknown_booking_returns_false():
    _reload()
    assert impl.cancel("no-such-id") is False


def test_list_bookings_unknown_room_returns_empty():
    _reload()
    assert impl.list_bookings("R404") == []