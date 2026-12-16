from __future__ import annotations

ROOMS: dict[str, dict] = {"R1": {"id": "R1", "openMin": 480, "closeMin": 1080}}

_bookings: dict[str, dict] = {}
_next_id: int = 1


def _new_id() -> str:
    global _next_id
    bid = f"B{_next_id}"
    _next_id += 1
    return bid


def book_room(room_id: str, start_min: int, end_min: int) -> str:
    if room_id not in ROOMS:
        raise ValueError(f"unknown room: {room_id}")
    if not isinstance(start_min, int) or not isinstance(end_min, int):
        raise ValueError("start_min and end_min must be integers")
    if start_min >= end_min:
        raise ValueError("startMin must be < endMin (non-empty slot)")
    if end_min - start_min < 15:
        raise ValueError("booking must be at least 15 minutes")
    room = ROOMS[room_id]
    if start_min < room["openMin"] or end_min > room["closeMin"]:
        raise ValueError("slot must be within room open hours")
    for b in _bookings.values():
        if b["room"] != room_id:
            continue
        if start_min < b["endMin"] and b["startMin"] < end_min:
            raise ValueError("slot overlaps existing booking")
    bid = _new_id()
    _bookings[bid] = {
        "id": bid,
        "room": room_id,
        "startMin": start_min,
        "endMin": end_min,
    }
    return bid


def cancel(booking_id: str) -> bool:
    if booking_id in _bookings:
        _bookings[booking_id]["cancelled"] = True   # 缺陷：未释放时段
        return True
    return False


def list_bookings(room_id: str) -> list[dict]:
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