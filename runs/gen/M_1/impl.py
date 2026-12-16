from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass(frozen=True)
class Slot:
    startMin: int
    endMin: int


@dataclass(frozen=True)
class Room:
    id: str
    openMin: int
    closeMin: int


@dataclass(frozen=True)
class Booking:
    room: Room
    slot: Slot
    id: str


@dataclass(frozen=True)
class BookingRequest:
    room: Room
    slot: Slot
    kind: str


class BookingError(Exception):
    pass


_rooms: dict[str, Room] = {}
_bookings: dict[str, Booking] = {}
_next_id: int = 1


def _register_room(room: Room) -> Room:
    existing = _rooms.get(room.id)
    if existing is None:
        _rooms[room.id] = room
        return room
    return existing


def _check_duration(room: Room, slot: Slot) -> None:
    if not (room.openMin <= slot.startMin and slot.endMin <= room.closeMin):
        raise BookingError(
            f"R1_Duration violated: slot {slot} outside room {room.id} "
            f"open hours [{room.openMin}, {room.closeMin}]"
        )


def _check_field_order(slot: Slot) -> None:
    if not (slot.startMin < slot.endMin):
        raise BookingError(
            f"R3_FieldOrder violated: startMin {slot.startMin} >= endMin {slot.endMin}"
        )


def _check_granularity(slot: Slot) -> None:
    if slot.endMin - slot.startMin < 15:
        raise BookingError(
            f"R5_Granularity violated: duration {slot.endMin - slot.startMin} < 15"
        )


def _overlaps(a: Slot, b: Slot) -> bool:
    return not (a.endMin <= b.startMin or b.endMin <= a.startMin)


def _check_no_overlap(room: Room, slot: Slot) -> None:
    for b in _bookings.values():
        if b.room.id != room.id:
            continue
        if _overlaps(b.slot, slot):
            raise BookingError(
                f"R2_NoOverlap violated: slot {slot} overlaps booking {b.id} "
                f"({b.slot}) in room {room.id}"
            )


def _check_release(room: Room, slot: Slot) -> None:
    for b in _bookings.values():
        if b.room.id != room.id:
            continue
        if _overlaps(b.slot, slot):
            raise BookingError(
                f"R4_Release violated: slot {slot} not released from booking {b.id} "
                f"({b.slot}) in room {room.id}"
            )


def book_room(request: BookingRequest) -> Booking:
    global _next_id
    room = _register_room(request.room)
    slot = request.slot

    _check_field_order(slot)
    _check_granularity(slot)
    _check_duration(room, slot)
    _check_no_overlap(room, slot)

    booking_id = f"B{_next_id}"
    _next_id += 1
    booking = Booking(room=room, slot=slot, id=booking_id)
    _bookings[booking_id] = booking
    return booking


def cancel(booking_id: str) -> Booking:
    booking = _bookings.get(booking_id)
    if booking is None:
        raise BookingError(f"Booking {booking_id} not found")
    _check_release(booking.room, booking.slot)
    del _bookings[booking_id]
    return booking


def list_bookings(room_id: str) -> list[Booking]:
    result = [b for b in _bookings.values() if b.room.id == room_id]
    result.sort(key=lambda b: (b.slot.startMin, b.slot.endMin))
    return result