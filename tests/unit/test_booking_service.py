import pytest

from src.core.services.booking import BookingService
from src.core.errors import CapacityExceeded, NotFound
from src.models.entities import Seat, Theater
from src.models.context import AppContext


def test_preview_auto_and_commit() -> None:
    t = Theater("Film", rows=2, cols=3)
    ctx = AppContext(theater=t)
    svc = BookingService()

    preview = svc.preview_auto(ctx, 2)
    assert preview is not None and len(preview) == 2

    bid = svc.new_provisional_id(ctx)
    svc.commit_booking(ctx, bid, preview)

    # Grid should have exactly 2 occupied cells
    assert sum(1 for r in t.grid for c in r if c is not None) == 2
    assert bid in ctx.bookings
    assert len(ctx.bookings[bid].seats) == 2


def test_preview_manual_from_start() -> None:
    t = Theater("Film", rows=1, cols=4)
    ctx = AppContext(theater=t)
    svc = BookingService()

    preview = svc.preview_manual(ctx, 3, Seat("A", 2))
    # A2, A3, A4 should be chosen in this simple case
    assert preview and [s.code() for s in preview] == ["A02", "A03", "A04"]


def test_capacity_exceeded() -> None:
    t = Theater("Film", rows=1, cols=2)
    ctx = AppContext(theater=t)
    svc = BookingService()

    with pytest.raises(CapacityExceeded):
        svc.preview_auto(ctx, 3)


def test_get_booking_not_found() -> None:
    t = Theater("Film", rows=1, cols=2)
    ctx = AppContext(theater=t)
    svc = BookingService()

    with pytest.raises(NotFound):
        svc.get_booking(ctx, "GIC0001")


def test_transfer_seats() -> None:
    t = Theater("Film", rows=2, cols=3)
    ctx = AppContext(theater=t)
    svc = BookingService()

    # Initial booking
    preview1 = svc.preview_auto(ctx, 2)
    assert preview1 is not None and len(preview1) == 2
    bid1 = svc.new_provisional_id(ctx)
    svc.commit_booking(ctx, bid1, preview1)

    # Second booking
    preview2 = svc.preview_auto(ctx, 2)
    assert preview2 is not None and len(preview2) == 2
    bid2 = svc.new_provisional_id(ctx)
    svc.commit_booking(ctx, bid2, preview2)

    # Transfer one seat from first booking to second
    seat_to_transfer = [preview1[0]]
    svc.transfer_seats(ctx, bid1, bid2, seat_to_transfer)

    # Verify the transfer
    booking1 = svc.get_booking(ctx, bid1)
    booking2 = svc.get_booking(ctx, bid2)

    assert len(booking1.seats) == 1  # One seat should remain in the first booking
    assert len(booking2.seats) == 3  # Three seats should be in the second booking
    assert seat_to_transfer[0] in booking2.seats  # Transferred seat should be in the second booking


def test_free_seats_in_booking() -> None:
    t = Theater("Film", rows=2, cols=3)
    ctx = AppContext(theater=t)
    svc = BookingService()

    # Initial booking
    preview = svc.preview_auto(ctx, 2)
    assert preview is not None and len(preview) == 2
    bid = svc.new_provisional_id(ctx)
    svc.commit_booking(ctx, bid, preview)

    # Free seats in the booking
    svc.free_seats_in_booking(ctx, bid)

    # Verify that the seats are freed
    booking = svc.get_booking(ctx, bid)
    assert len(booking.seats) == 0  # Booking should have no seats

    # Theater grid should have no occupied cells
    assert all(cell is None for row in t.grid for cell in row)


def test_cancel_booking() -> None:
    t = Theater("Film", rows=2, cols=3)
    ctx = AppContext(theater=t)
    svc = BookingService()

    # Initial booking
    preview = svc.preview_auto(ctx, 2)
    assert preview is not None and len(preview) == 2
    bid = svc.new_provisional_id(ctx)
    svc.commit_booking(ctx, bid, preview)

    # Cancel the booking
    svc.cancel_booking(ctx, bid)

    # Verify that the booking is removed
    with pytest.raises(NotFound):
        svc.get_booking(ctx, bid)

    # Theater grid should have no occupied cells
    assert all(cell is None for row in t.grid for cell in row)

def test_book_manual_list_of_seats() -> None:
    t = Theater("Film", rows=3, cols=5)
    ctx = AppContext(theater=t)
    svc = BookingService()

    # Book specific seats
    seats_to_book = [Seat("A", 1), Seat("A", 2), Seat("B", 3)]
    bid = svc.new_provisional_id(ctx)
    svc.commit_booking(ctx, bid, seats_to_book)

    # Verify the booking
    booking = svc.get_booking(ctx, bid)
    assert len(booking.seats) == 3
    assert all(seat in booking.seats for seat in seats_to_book)

    # Verify the theater grid
    assert t.grid[0][0] == bid  # A1
    assert t.grid[0][1] == bid  # A2
    assert t.grid[1][2] == bid  # B3
