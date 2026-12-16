import importlib
import pytest

import impl


def _reload():
    importlib.reload(impl)


def test_book_room_success_returns_id_and_appears_in_list():
    _reload()
    booking_id = impl.book_room("R1", 600, 660)
    assert isinstance(booking_id, str)
    assert booking_id != ""
    bookings = impl.list_bookings("R1")
    assert len(bookings) == 1
    assert bookings[0]["id"] == booking_id
    assert bookings[0]["startMin"] == 600
    assert bookings[0]["endMin"] == 660


def test_book_room_at_open_boundary_is_accepted():
    _reload()
    booking_id = impl.book_room("R1", 480, 540)
    assert isinstance(booking_id, str)
    bookings = impl.list_bookings("R1")
    assert len(bookings) == 1
    assert bookings[0]["startMin"] == 480


def test_book_room_at_close_boundary_is_accepted():
    _reload()
    booking_id = impl.book_room("R1", 1020, 1080)
    assert isinstance(booking_id, str)
    bookings = impl.list_bookings("R1")
    assert len(bookings) == 1
    assert bookings[0]["endMin"] == 1080


def test_book_room_before_open_is_rejected():
    _reload()
    with pytest.raises(ValueError):
        impl.book_room("R1", 470, 540)
    assert impl.list_bookings("R1") == []


def test_book_room_after_close_is_rejected():
    _reload()
    with pytest.raises(ValueError):
        impl.book_room("R1", 1020, 1090)
    assert impl.list_bookings("R1") == []


def test_book_room_exceeding_open_window_is_rejected():
    _reload()
    with pytest.raises(ValueError):
        impl.book_room("R1", 400, 1200)
    assert impl.list_bookings("R1") == []


def test_book_room_invalid_time_range_is_rejected():
    _reload()
    with pytest.raises(ValueError):
        impl.book_room("R1", 660, 600)
    assert impl.list_bookings("R1") == []


def test_book_room_zero_duration_is_rejected():
    _reload()
    with pytest.raises(ValueError):
        impl.book_room("R1", 600, 600)
    assert impl.list_bookings("R1") == []


def test_book_room_unknown_room_is_rejected():
    _reload()
    with pytest.raises(ValueError):
        impl.book_room("R404", 600, 660)
    assert impl.list_bookings("R404") == []


def test_book_room_overlapping_existing_booking_is_rejected():
    _reload()
    first = impl.book_room("R1", 600, 660)
    assert isinstance(first, str)
    with pytest.raises(ValueError):
        impl.book_room("R1", 630, 690)
    bookings = impl.list_bookings("R1")
    assert len(bookings) == 1
    assert bookings[0]["id"] == first


def test_book_room_adjacent_bookings_are_accepted():
    _reload()
    first = impl.book_room("R1", 600, 660)
    second = impl.book_room("R1", 660, 720)
    assert isinstance(first, str)
    assert isinstance(second, str)
    assert first != second
    bookings = impl.list_bookings("R1")
    assert len(bookings) == 2
    starts = sorted(b["startMin"] for b in bookings)
    assert starts == [600, 660]


def test_cancel_existing_booking_returns_true_and_removes_it():
    _reload()
    booking_id = impl.book_room("R1", 600, 660)
    assert impl.cancel(booking_id) is True
    assert impl.list_bookings("R1") == []


def test_cancel_unknown_booking_returns_false():
    _reload()
    assert impl.cancel("no-such-booking") is False
    assert impl.list_bookings("R1") == []


def test_cancel_twice_second_returns_false():
    _reload()
    booking_id = impl.book_room("R1", 600, 660)
    assert impl.cancel(booking_id) is True
    assert impl.cancel(booking_id) is False
    assert impl.list_bookings("R1") == []


def test_cancel_frees_slot_for_rebooking():
    _reload()
    first = impl.book_room("R1", 600, 660)
    assert impl.cancel(first) is True
    second = impl.book_room("R1", 600, 660)
    assert isinstance(second, str)
    bookings = impl.list_bookings("R1")
    assert len(bookings) == 1
    assert bookings[0]["id"] == second


def test_list_bookings_empty_for_room_without_bookings():
    _reload()
    assert impl.list_bookings("R1") == []