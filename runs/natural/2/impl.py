from __future__ import annotations

from typing import Any

ROOMS: dict[str, dict] = {
    "R1": {"id": "R1", "openMin": 480, "closeMin": 1080},
}

_bookings: dict[str, dict] = {}
_seq: int = 0


def _next_id() -> str:
    global _seq
    _seq += 1
    return f"B{_seq}"


def book_room(room_id: str, start_min: int, end_min: int) -> str:
    if room_id not in ROOMS:
        raise ValueError(f"unknown room: {room_id}")
    if not isinstance(start_min, int) or not isinstance(end_min, int):
        raise ValueError("start_min and end_min must be integers")
    if start_min >= end_min:
        raise ValueError("start_min must be less than end_min")

    room = ROOMS[room_id]
    open_min = room["openMin"]
    close_min = room["closeMin"]

    if start_min < open_min or end_min > close_min:
        raise ValueError(
            f"booking [{start_min}, {end_min}) outside open window "
            f"[{open_min}, {close_min})"
        )

    for b in _bookings.values():
        if b["room"] != room_id:
            continue
        if start_min < b["endMin"] and b["startMin"] < end_min:
            raise ValueError(
                f"overlap with booking {b['id']} "
                f"[{b['startMin']}, {b['endMin']})"
            )

    bid = _next_id()
    _bookings[bid] = {
        "id": bid,
        "room": room_id,
        "startMin": start_min,
        "endMin": end_min,
    }
    return bid


def cancel(booking_id: str) -> bool:
    if booking_id in _bookings:
        del _bookings[booking_id]
        return True
    return False


def list_bookings(room_id: str) -> list[dict]:
    if room_id not in ROOMS:
        raise ValueError(f"unknown room: {room_id}")
    result = [
        {
            "id": b["id"],
            "room": b["room"],
            "startMin": b["startMin"],
            "endMin": b["endMin"],
        }
        for b in _bookings.values()
        if b["room"] == room_id
    ]
    result.sort(key=lambda x: (x["startMin"], x["endMin"], x["id"]))
    return result


MANIFEST: dict[str, list[str]] = {
    "book_room": [
        "RoomBooking::R1_Duration",
        "RoomBooking::R2_NoOverlap",
    ],
    "cancel": [
        "RoomBooking::R4_Release",
    ],
    "list_bookings": [
        "RoomBooking::R3_FieldOrder",
    ],
}