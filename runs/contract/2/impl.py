from __future__ import annotations

import itertools
from typing import Any

ROOMS: dict[str, dict] = {
    "R1": {"id": "R1", "openMin": 480, "closeMin": 1080},
}

# 内存存储
_bookings: dict[str, dict] = {}
_id_counter = itertools.count(1)


def _next_id() -> str:
    return f"B{next(_id_counter)}"


def book_room(room_id: str, start_min: int, end_min: int) -> str:
    """成功返回新预约 id；违反任一约束时抛 ValueError。"""
    # 房间必须存在
    if room_id not in ROOMS:
        raise ValueError(f"unknown room: {room_id}")

    # 类型检查（整数分钟）
    if not isinstance(start_min, int) or isinstance(start_min, bool):
        raise ValueError("startMin must be an int")
    if not isinstance(end_min, int) or isinstance(end_min, bool):
        raise ValueError("endMin must be an int")

    # R3_FieldOrder / NonEmptySlot: startMin < endMin
    if start_min >= end_min:
        raise ValueError("startMin must be strictly less than endMin")

    # R5_Granularity: 至少 15 分钟
    if end_min - start_min < 15:
        raise ValueError("booking duration must be at least 15 minutes")

    room = ROOMS[room_id]
    open_min = room["openMin"]
    close_min = room["closeMin"]

    # WithinOpenHours: 含端点
    if start_min < open_min or end_min > close_min:
        raise ValueError(
            f"slot [{start_min}, {end_min}] outside open hours "
            f"[{open_min}, {close_min}]"
        )

    # NoOverlapWithin: 闭开区间 [start, end)，首尾相接合法
    for b in _bookings.values():
        if b["room"] != room_id:
            continue
        if start_min < b["endMin"] and b["startMin"] < end_min:
            raise ValueError(
                f"slot [{start_min}, {end_min}] overlaps booking {b['id']} "
                f"[{b['startMin']}, {b['endMin']})"
            )

    booking_id = _next_id()
    _bookings[booking_id] = {
        "id": booking_id,
        "room": room_id,
        "startMin": start_min,
        "endMin": end_min,
    }
    return booking_id


def cancel(booking_id: str) -> bool:
    """成功取消返回 True，不存在返回 False。"""
    if booking_id in _bookings:
        del _bookings[booking_id]
        return True
    return False


def list_bookings(room_id: str) -> list[dict]:
    """返回 [{"id": str, "room": str, "startMin": int, "endMin": int}]。"""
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