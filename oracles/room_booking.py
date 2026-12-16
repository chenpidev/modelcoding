# -*- coding: utf-8 -*-
"""由 models/RoomBooking.sysml 机械生成的判据。请勿手改。"""

class M(dict):
    """允许 a.b 读取字典键，使模型表达式可逐字落到 Python。"""
    def __getattr__(self, k):
        try:
            return self[k]
        except KeyError:
            raise AttributeError(k)


ORACLES = {}

MODEL_ELEMENT_R1_Duration = 'RoomBooking::R1_Duration'
CONSTRAINT_R1_Duration = 'WithinOpenHours'

def oracle_R1_Duration(room, s):
    """R1_Duration ← WithinOpenHours  [RoomBooking::R1_Duration]"""
    return room.openMin <= s.startMin and s.endMin <= room.closeMin

ORACLES['RoomBooking::R1_Duration'] = oracle_R1_Duration

MODEL_ELEMENT_R2_NoOverlap = 'RoomBooking::R2_NoOverlap'
CONSTRAINT_R2_NoOverlap = 'NoOverlapWithin'

def oracle_R2_NoOverlap(room, booked):
    """R2_NoOverlap ← NoOverlapWithin  [RoomBooking::R2_NoOverlap]"""
    return all(all((b1 == b2) or (b1.room.id != room.id) or (b1.slot.endMin <= b2.slot.startMin) or (b2.slot.endMin <= b1.slot.startMin) for b2 in booked) for b1 in booked)

ORACLES['RoomBooking::R2_NoOverlap'] = oracle_R2_NoOverlap

MODEL_ELEMENT_R3_FieldOrder = 'RoomBooking::R3_FieldOrder'
CONSTRAINT_R3_FieldOrder = 'NonEmptySlot'

def oracle_R3_FieldOrder(s):
    """R3_FieldOrder ← NonEmptySlot  [RoomBooking::R3_FieldOrder]"""
    return s.startMin < s.endMin

ORACLES['RoomBooking::R3_FieldOrder'] = oracle_R3_FieldOrder

MODEL_ELEMENT_R4_Release = 'RoomBooking::R4_Release'
CONSTRAINT_R4_Release = 'SlotReleased'

def oracle_R4_Release(s, room, remain):
    """R4_Release ← SlotReleased  [RoomBooking::R4_Release]"""
    return all((b.room.id != room.id) or (b.slot.endMin <= s.startMin) or (s.endMin <= b.slot.startMin) for b in remain)

ORACLES['RoomBooking::R4_Release'] = oracle_R4_Release

MODEL_ELEMENT_R5_Granularity = 'RoomBooking::R5_Granularity'
CONSTRAINT_R5_Granularity = 'MinGranularity'

def oracle_R5_Granularity(s):
    """R5_Granularity ← MinGranularity  [RoomBooking::R5_Granularity]"""
    return s.endMin - s.startMin >= 15

ORACLES['RoomBooking::R5_Granularity'] = oracle_R5_Granularity
