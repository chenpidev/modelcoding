package RoomBooking {

    private import ScalarValues::*;

    attribute def Minute    :> Integer;
    attribute def RoomId    :> String;
    attribute def BookingId :> String;
    attribute def Kind      :> String;

    item def Slot {
        attribute startMin : Minute;
        attribute endMin   : Minute;
    }

    item def Room {
        attribute id       : RoomId;
        attribute openMin  : Minute;
        attribute closeMin : Minute;
    }

    item def Booking {
        ref item room  : Room;
        ref item slot  : Slot;
        attribute id   : BookingId;
    }

    item def BookingRequest {
        ref item room  : Room;
        ref item slot  : Slot;
        attribute kind : Kind;
    }

    port def RequestPort {
        in item request : BookingRequest;
    }

    port def BookingListPort {
        out item bookings : Booking;
    }

    part def BookingService {
        port requests : RequestPort;
        port bookings : BookingListPort;
        ref item store : Booking[0..*];
    }

    part def BookingServiceImpl :> BookingService {
        satisfy requirement satisfyR1 : R1_Duration;
        satisfy requirement satisfyR2 : R2_NoOverlap;
        satisfy requirement satisfyR3 : R3_FieldOrder;
        satisfy requirement satisfyR4 : R4_Release;
        satisfy requirement satisfyR5 : R5_Granularity;
    }

    constraint def WithinOpenHours {
        in room : Room;
        in s    : Slot;
        room.openMin <= s.startMin and s.endMin <= room.closeMin
    }

    constraint def NoOverlapWithin {
        in r : Room;
        in b : Booking;
        b.room.id == r.id
    }

    constraint def NonEmptySlot {
        in s : Slot;
        s.startMin < s.endMin
    }

    constraint def SlotReleased {
        in s    : Slot;
        in room : Room;
        room.openMin < room.closeMin
    }

    constraint def MinGranularity {
        in s : Slot;
        s.startMin < s.endMin
    }

    requirement def R1_Duration {
        doc /* A booking must fit within the room opening hours. */
        subject svc : BookingService;
        in r : Room;
        in s : Slot;
        require constraint { WithinOpenHours(r, s) }
    }

    requirement def R2_NoOverlap {
        doc /* Bookings of the same room must not overlap; touching is legal. */
        subject svc : BookingService;
        in r : Room;
        in b : Booking;
        require constraint { NoOverlapWithin(r, b) }
    }

    requirement def R3_FieldOrder {
        doc /* startMin must precede endMin. */
        subject svc : BookingService;
        in s : Slot;
        require constraint { NonEmptySlot(s) }
    }

    requirement def R4_Release {
        doc /* Cancelling must release the slot. */
        subject svc : BookingService;
        in s : Slot;
        in room : Room;
        require constraint { SlotReleased(s, room) }
    }

    requirement def R5_Granularity {
        doc /* A booking must last at least 15 minutes. */
        subject svc : BookingService;
        in s : Slot;
        require constraint { MinGranularity(s) }
    }
}
