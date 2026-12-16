// =============================================================================
// RoomBooking.sysml — running example for the SEAI paper
//
// Compatibility profile: "conservative + renderable".
// Every construct below (a) validates cleanly against the OMG reference
// implementation (Pilot 0.63.1) and (b) renders into a readable diagram.
//
// Render note (measured, not guessed):
//   Requirement parameters declared as `ref item` are drawn as separate
//   toolbox nodes, one per occurrence, which turns the requirement diagram
//   into a hairball (SVG 118,974 bytes for this model). Declaring them as
//   `in` keeps the same semantics but renders each parameter once, inline
//   (SVG 19,103 bytes, seven nodes). Hence `in` below.
//
// What this file deliberately AVOIDS, and why:
//   * `requirement req : R { subject = self; }` + `satisfy req;`
//       -> type-narrowing warning in Pilot, "text update failed" in
//          Visual Paradigm. Replaced by `satisfy requirement : R;`
//   * `verification def ... { objective { verify svc.reqX; } }`
//       -> the least portably supported construct; dropped. The satisfy
//          relations alone carry the trace backbone this paper needs.
//   * `end`, `after`, `action`, `case` as identifiers (reserved keywords).
//   * `attribute` for item-to-item relations (must be `ref item`).
// =============================================================================

package RoomBooking {

    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;
    private import ControlFunctions::forAll;

    // -------------------------------------------------------------------------
    // U1. The unit decision, as a model element.
    //
    // "Minute" is defined here, in the model, so the generator never gets to
    // choose between minutes and hours. This is exactly the kind of implicit
    // convention a one-sentence requirement leaves open, and that
    // generator-written tests then encode inconsistently.
    // -------------------------------------------------------------------------
    attribute def Minute    :> Integer;   // integer count of minutes
    attribute def RoomId    :> String;
    attribute def BookingId :> String;
    attribute def Kind      :> String;    // book / cancel / list

    // -------------------------------------------------------------------------
    // 1. Structural model — the interface the implementation must honour
    // -------------------------------------------------------------------------

    // U2 + U3. A slot is a closed-open interval [startMin, endMin).
    item def Slot {
        doc /* A half-open time interval [startMin, endMin) in whole minutes. */
        attribute startMin : Minute;
        attribute endMin   : Minute;

        assert constraint { startMin < endMin }
    }

    item def Room {
        doc /* A bookable room with its daily opening window. */
        attribute id       : RoomId;
        attribute openMin  : Minute;   // minutes since midnight
        attribute closeMin : Minute;   // minutes since midnight

        assert constraint { openMin < closeMin }
    }

    // Item-to-item relations use `ref item` (not `attribute`, which SysML v2
    // reserves for value properties typed by attribute definitions).
    item def Booking {
        ref item room  : Room;
        ref item slot  : Slot;
        attribute id   : BookingId;
    }

    item def BookingRequest {
        ref item room  : Room;
        ref item slot  : Slot;
        attribute kind : Kind;         // book / cancel / list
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

        ref item store : Booking[0..*];   // the store the service mutates
    }

    // -------------------------------------------------------------------------
    // 2. Constraint definitions — the acceptance criteria
    //
    // Each is a pure Boolean predicate over model data. These are exactly what
    // the oracle compiler consumes, and each carries its own identifier for
    // trace-based attribution.
    // -------------------------------------------------------------------------

    // R1: a slot lies inside the room's opening window.
    // Both comparisons inclusive: that IS the boundary decision.
    constraint def WithinOpenHours {
        in room : Room;
        in s    : Slot;
        room.openMin <= s.startMin and s.endMin <= room.closeMin
    }

    // R2: closed-open interval semantics. Two slots of the same room may touch
    // end-to-start but must not overlap. The <= on the touching case IS U3.
    constraint def NoOverlapWithin {
        in room   : Room;
        in booked : Booking[0..*];
        booked->forAll { in b1 : Booking;
            booked->forAll { in b2 : Booking;
                (b1 == b2)
                    or (b1.room.id != room.id)
                    or (b1.slot.endMin <= b2.slot.startMin)
                    or (b2.slot.endMin <= b1.slot.startMin)
            }
        }
    }

    // R3: field order — a slot is non-empty (U2).
    constraint def NonEmptySlot {
        in s : Slot;
        s.startMin < s.endMin
    }

    // R4: cancellation releases the slot (U4). After cancelling `s` in `room`,
    // no surviving booking may occupy the released interval.
    constraint def SlotReleased {
        in s      : Slot;
        in room   : Room;
        in remain : Booking[0..*];
        remain->forAll { in b : Booking;
            (b.room.id != room.id)
                or (b.slot.endMin <= s.startMin)
                or (s.endMin <= b.slot.startMin)
        }
    }

    // R5: minimum booking granularity (U5). A non-default decision: nothing in the
    // one-sentence requirement hints at it, and no generator default would produce it.
    constraint def MinGranularity {
        in s : Slot;
        s.endMin - s.startMin >= 15
    }

    // -------------------------------------------------------------------------
    // 3. Requirements — the problem space, formally
    //
    // One requirement per defect mechanism in the paper's Table II. Each
    // `require constraint` is what the oracle compiler turns into an
    // executable check; each `doc` is for humans only and is NOT compiled.
    //
    // Parameters are declared `in` (not `ref item`) so that the renderer
    // emits one node per parameter instead of one per occurrence.
    // -------------------------------------------------------------------------

    requirement def R1_Duration {
        doc /* A booking must fit within the room's opening hours. */
        subject svc : BookingService;
        in r : Room;
        in s : Slot;
        assume  constraint { r.openMin < r.closeMin }
        require constraint { WithinOpenHours(r, s) }
    }

    requirement def R2_NoOverlap {
        doc /* Bookings of the same room must not overlap. Because intervals
               are closed-open, two bookings that merely touch are legal. */
        subject svc : BookingService;
        in r      : Room;
        in booked : Booking[0..*];
        require constraint { NoOverlapWithin(r, booked) }
    }

    requirement def R3_FieldOrder {
        doc /* startMin must precede endMin; zero-length and inverted slots
               are rejected. */
        subject svc : BookingService;
        in s : Slot;
        require constraint { NonEmptySlot(s) }
    }

    requirement def R4_Release {
        doc /* Cancelling a booking must release its slot: no surviving
               booking may occupy the released interval. */
        subject svc : BookingService;
        in r      : Room;
        in s      : Slot;
        in remain : Booking[0..*];
        require constraint { SlotReleased(s, r, remain) }
    }

    requirement def R5_Granularity {
        doc /* A booking must last at least 15 minutes; shorter requests are rejected. */
        subject svc : BookingService;
        in s : Slot;
        require constraint { MinGranularity(s) }
    }

    // -------------------------------------------------------------------------
    // 4. Trace relations — the backbone for attribution and repair
    //
    // `satisfy` binds the implementation to each requirement. This single
    // relation kind is enough for a failing oracle to walk back from the
    // judged artifact to the model element, and from there to the stage at
    // fault; the `verify` side is deliberately left to the acceptance harness.
    // -------------------------------------------------------------------------

    part def BookingServiceImpl :> BookingService {
        satisfy requirement satisfyR1 : R1_Duration;
        satisfy requirement satisfyR2 : R2_NoOverlap;
        satisfy requirement satisfyR3 : R3_FieldOrder;
        satisfy requirement satisfyR4 : R4_Release;
        satisfy requirement satisfyR5 : R5_Granularity;
    }
}
