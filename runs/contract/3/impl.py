from __future__ import annotations

from typing import TypedDict

ROOMS: dict[str, dict] = {
    "R1": {"id": "R1", "openMin": 480, "closeMin": 1080},
}


class Booking(TypedDict):
    id: str
    room: str
    startMin: int
    endMin: int


_bookings: dict[str, Booking] = {}
_next_id: int = 1


def _new_id() -> str:
    global _next_id
    bid = f"B{_next_id}"
    _next_id += 1
    return bid


def book_room(room_id: str, start_min: int, end_min: int) -> str:
    """成功返回新预约 id；违反任一约束时抛 ValueError。"""
    if room_id not in ROOMS:
        raise ValueError(f"unknown room: {room_id!r}")

    if not isinstance(start_min, int) or not isinstance(end_min, int):
        raise ValueError("start_min and end_min must be integers (Minute)")

    # R3_FieldOrder / NonEmptySlot: startMin < endMin
    if start_min >= end_min:
        raise ValueError("startMin must be strictly less than endMin (non-empty slot)")

    # R5_Granularity: at least 15 minutes
    if end_min - start_min < 15:
        raise ValueError("booking duration must be at least 15 minutes")

    room = ROOMS[room_id]
    open_min = room["openMin"]
    close_min = room["closeMin"]

    # WithinOpenHours: inclusive endpoints
    if start_min < open_min or end_min > close_min:
        raise ValueError(
            f"slot [{start_min}, {end_min}] outside open hours "
            f"[{open_min}, {close_min}]"
        )

    # NoOverlapWithin: half-open intervals [start, end); touching is allowed
    for b in _bookings.values():
        if b["room"] != room_id:
            continue
        if start_min < b["endMin"] and b["startMin"] < end_min:
            raise ValueError(
                f"slot [{start_min}, {end_min}] overlaps existing booking {b['id']}"
            )

    bid = _new_id()
    _bookings[bid] = {
        "id": bid,
        "room": room_id,
        "startMin": start_min,
        "endMin": end_min,
    }
    return bid


def cancel(booking_id: str) -> bool:
    """成功取消返回 True，不存在返回 False。"""
    if booking_id in _bookings:
        del _bookings[booking_id]
        return True
    return False


def list_bookings(room_id: str) -> list[dict]:
    """返回 [{"id": str, "room": str, "startMin": int, "endMin": int}]。"""
    result: list[dict] = [
        {
            "id": b["id"],
            "room": b["room"],
            "startMin": b["startMin"],
            "endMin": b["endMin"],
        }
        for b in _bookings.values()
        if b["room"] == room_id
    ]
    result.sort(key=lambda x: (x["startMin"], x["endMin"]))
    return result


MANIFEST: dict[str, list[str]] = {
    "book_room": [
        "RoomBooking::Minute",
        "RoomBooking::Slot",
        "RoomBooking::WithinOpenHours",
        "RoomBooking::NoOverlapWithin",
        "RoomBooking::NonEmptySlot",
        "RoomBooking::MinGranularity",
    ],
    "cancel": [
        "RoomBooking::SlotReleased",
    ],
    "list_bookings": [
        "RoomBooking::Slot",
    ],
}