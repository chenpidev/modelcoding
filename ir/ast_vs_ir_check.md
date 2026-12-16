# AST ↔ IR 结构对账

- 模型：`models/RoomBooking.sysml`（Pilot 校验 0 错 0 警告）
- AST 侧：官方 Pilot 0.63.1 + `ir/DumpStruct.java`
- IR 侧：`tools/build_oracles.py` 生成的 `ir/room_booking.ir.json`
- 结论：**一致 ✅**

| 项 | Pilot AST | IR | 结果 |
|---|---|---|---|
| 需求集合 | 5 条 | 5 条 | ✅ |
| 约束集合 | 5 条 | 5 条 | ✅ |
| R1_Duration | WithinOpenHours(r,s) | WithinOpenHours(r,s) | ✅ |
| R2_NoOverlap | NoOverlapWithin(booked,r) | NoOverlapWithin(booked,r) | ✅ |
| R3_FieldOrder | NonEmptySlot(s) | NonEmptySlot(s) | ✅ |
| R4_Release | SlotReleased(r,remain,s) | SlotReleased(r,remain,s) | ✅ |
| R5_Granularity | MinGranularity(s) | MinGranularity(s) | ✅ |
| MinGranularity | (s:Slot) | (s:Slot) | ✅ |
| NoOverlapWithin | (room:Room,booked:Booking) | (room:Room,booked:Booking) | ✅ |
| NonEmptySlot | (s:Slot) | (s:Slot) | ✅ |
| SlotReleased | (s:Slot,room:Room,remain:Booking) | (s:Slot,room:Room,remain:Booking) | ✅ |
| WithinOpenHours | (room:Room,s:Slot) | (room:Room,s:Slot) | ✅ |
| satisfy 关系 | 5 条 | 5 条 | ✅ |
