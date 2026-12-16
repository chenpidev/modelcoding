from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, time
from typing import Iterable


@dataclass(frozen=True)
class Booking:
    booking_id: int
    room: str
    start: datetime
    end: datetime
    title: str = ""


_OPEN_TIME = time(8, 0)
_CLOSE_TIME = time(20, 0)

_bookings: dict[int, Booking] = {}
_next_id: int = 1


def _validate_interval(start: datetime, end: datetime) -> None:
    if not isinstance(start, datetime) or not isinstance(end, datetime):
        raise TypeError("start and end must be datetime instances")
    if start >= end:
        raise ValueError("start must be earlier than end")
    if start.date() != end.date():
        raise ValueError("booking must be within a single day")
    if start.time() < _OPEN_TIME or end.time() > _CLOSE_TIME:
        raise ValueError(
            f"booking must be within open hours {_OPEN_TIME.strftime('%H:%M')}-{_CLOSE_TIME.strftime('%H:%M')}"
        )


def _overlaps(a_start: datetime, a_end: datetime, b_start: datetime, b_end: datetime) -> bool:
    return a_start < b_end and b_start < a_end


def book_room(room: str, start: datetime, end: datetime, title: str = "") -> Booking:
    """Book a room for the given interval. Returns the created Booking."""
    global _next_id
    if not isinstance(room, str) or not room.strip():
        raise ValueError("room must be a non-empty string")
    _validate_interval(start, end)

    for existing in _bookings.values():
        if existing.room == room and _overlaps(start, end, existing.start, existing.end):
            raise ValueError(
                f"room '{room}' is already booked from {existing.start.isoformat()} to {existing.end.isoformat()}"
            )

    booking = Booking(booking_id=_next_id, room=room, start=start, end=end, title=title)
    _bookings[_next_id] = booking
    _next_id += 1
    return booking


def cancel(booking_id: int) -> bool:
    """Cancel a booking by id. Returns True if cancelled, False if not found."""
    if not isinstance(booking_id, int):
        raise TypeError("booking_id must be an int")
    return _bookings.pop(booking_id, None) is not None


def list_bookings(room: str | None = None) -> list[Booking]:
    """List bookings, optionally filtered by room, sorted by start time."""
    items: Iterable[Booking] = _bookings.values()
    if room is not None:
        items = (b for b in items if b.room == room)
    return sorted(items, key=lambda b: (b.start, b.end, b.booking_id))