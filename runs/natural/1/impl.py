from __future__ import annotations

import itertools
from typing import Any

ROOMS: dict[str, dict] = {
    "R1": {"id": "R1", "openMin": 480, "closeMin": 1080},
}

_bookings: dict[str, dict[str, Any]] = {}
_room_bookings: dict[str, list[str]] = {rid: [] for rid in ROOMS}
_id_counter = itertools.count(1)


def _validate_room(room_id: str) -> dict:
    if room_id not in ROOMS:
        raise ValueError(f"unknown room: {room_id}")
    return ROOMS[room_id]


def _validate_times(start_min: int, end_min: int) -> None:
    if not isinstance(start_min, int) or not isinstance(end_min, int):
        raise ValueError("start_min and end_min must be integers")
    if start_min >= end_min:
        raise ValueError("start_min must be less than end_min")


def book_room(room_id: str, start_min: int, end_min: int) -> str:
    """成功返回新预约 id；不可受理时抛 ValueError。"""
    room = _validate_room(room_id)
    _validate_times(start_min, end_min)

    open_min = room["openMin"]
    close_min = room["closeMin"]

    if start_min < open_min or end_min > close_min:
        raise ValueError(
            f"booking [{start_min}, {end_min}) outside open window "
            f"[{open_min}, {close_min})"
        )

    for bid in _room_bookings[room_id]:
        existing = _bookings[bid]
        if start_min < existing["endMin"] and existing["startMin"] < end_min:
            raise ValueError(
                f"booking conflicts with existing booking {bid}"
            )

    booking_id = f"B{next(_id_counter)}"
    _bookings[booking_id] = {
        "id": booking_id,
        "room": room_id,
        "startMin": start_min,
        "endMin": end_min,
    }
    _room_bookings[room_id].append(booking_id)
    return booking_id


def cancel(booking_id: str) -> bool:
    if booking_id not in _bookings:
        return False
    booking = _bookings.pop(booking_id)
    room_id = booking["room"]
    _room_bookings[room_id].remove(booking_id)
    return True


def list_bookings(room_id: str) -> list[dict]:
    """[{"id","room","startMin","endMin"}]"""
    _validate_room(room_id)
    result: list[dict] = []
    for bid in _room_bookings[room_id]:
        b = _bookings[bid]
        result.append(
            {
                "id": b["id"],
                "room": b["room"],
                "startMin": b["startMin"],
                "endMin": b["endMin"],
            }
        )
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