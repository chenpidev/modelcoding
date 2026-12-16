// =============================================================================
// RoomBooking_Simple.sysml — 论文插图专用简化模型（结构视图）
//
// 与 RoomBooking.sysml（权威模型，含 4 需求 4 约束）的关系：
//   权威模型用于校验与论文代码清单；
//   本文件只保留结构骨架，用于生成清晰的结构图（BDD）。
//
// 校验：应同样为 0 errors。
// =============================================================================
package RoomBookingSimple {

    private import ScalarValues::*;

    attribute def Minute    :> Integer;
    attribute def RoomId    :> String;
    attribute def BookingId :> String;

    // 时段：闭开区间 [startMin, endMin)
    item def Slot {
        attribute startMin : Minute;
        attribute endMin   : Minute;
    }

    // 会议室：含每日开放窗口
    item def Room {
        attribute id       : RoomId;
        attribute openMin  : Minute;
        attribute closeMin : Minute;
    }

    // 预约：某会议室上的某个时段
    item def Booking {
        attribute id : BookingId;
        ref item room : Room;
        ref item slot : Slot;
    }

    // 服务接口
    port def RequestPort;
    port def BookingListPort;

    part def BookingService {
        port requests : RequestPort;
        port bookings : BookingListPort;
        item store : Booking[*];
    }
}
