"""Booking service: preview and commit operations."""

from typing import Iterable, Optional

from src.core.allocation import auto_allocate, manual_allocate
from src.core.errors import CapacityExceeded, NotFound
from src.core.seat_utils import row_letter_to_index
from src.models.context import AppContext
from src.models.entities import Booking, Seat


class BookingService:
    """High-level booking operations."""

    def preview_auto(self, ctx: AppContext, k: int) -> Optional[list[Seat]]:
        """Return an auto-allocation preview for ``k`` seats.

        :param ctx: Application context.
        :type ctx: AppContext
        :param k: Number of seats requested.
        :type k: int
        :return: Proposed seats or ``None`` if not possible.
        :rtype: Optional[list[Seat]]
        :raises CapacityExceeded: If requested seats exceed availability.
        """
        if k > ctx.theater.available():
            raise CapacityExceeded(
                f"Sorry, there are only {ctx.theater.available()} seats available.\n"
            )
        return auto_allocate(ctx.theater, k)

    def preview_manual(
        self, ctx: AppContext, k: int, start: Seat
    ) -> Optional[list[Seat]]:
        """Return a manual allocation preview from *start*.

        :param ctx: Application context.
        :type ctx: AppContext
        :param k: Number of seats requested.
        :type k: int
        :param start: Starting seat.
        :type start: Seat
        :return: Proposed seats or ``None`` if not possible.
        :rtype: Optional[list[Seat]]
        :raises CapacityExceeded: If requested seats exceed availability.
        """
        if k > ctx.theater.available():
            raise CapacityExceeded(
                f"Sorry, there are only {ctx.theater.available()} seats available./n"
            )
        return manual_allocate(ctx.theater, k, start)

    # ----- commit & ids -----

    def new_provisional_id(self, ctx: AppContext) -> str:
        """Generate a new booking identifier without committing.

        :param ctx: Application context.
        :type ctx: AppContext
        :return: New booking ID like ``GIC0001``.
        :rtype: str
        """
        return ctx.generate_booking_id()

    def commit_booking(
        self, ctx: AppContext, booking_id: str, seats: Iterable[Seat]
    ) -> None:
        """Commit seats under *booking_id* and register the booking.

        :param ctx: Application context.
        :type ctx: AppContext
        :param booking_id: Booking identifier to use for ownership.
        :type booking_id: str
        :param seats: Seats to assign.
        :type seats: Iterable[Seat]
        """
        for s in seats:
            row_idx = row_letter_to_index(s.row)
            ctx.theater.grid[row_idx][s.col - 1] = booking_id
        ctx.bookings[booking_id] = Booking(booking_id=booking_id, seats=list(seats))

    # ----- queries -----

    def get_booking(self, ctx: AppContext, booking_id: str) -> Booking:
        """Return a booking by ID or raise :class:`NotFound`.

        :param ctx: Application context.
        :type ctx: AppContext
        :param booking_id: Booking identifier.
        :type booking_id: str
        :return: Booking object.
        :rtype: Booking
        :raises NotFound: If booking does not exist.
        """
        b = ctx.bookings.get(booking_id)
        if not b:
            raise NotFound(f"Booking '{booking_id}' not found.")
        return b

    def transfer_seats(
            self, ctx: AppContext, source_booking_id: str, target_booking_id: str, seats: Iterable[Seat]
    ) -> None:
        """Transfer seats between source and target booking.

        :param ctx: Application context.
        :type ctx: AppContext
        :param source_booking_id: Source booking ID.
        :type source_booking_id: str
        :param target_booking_id: Target booking ID.
        :type target_booking_id: str
        """
        if source_booking_id == target_booking_id:
            raise ValueError("Source and target booking IDs must be different.")

        if not ctx.bookings.get(source_booking_id):
            raise NotFound(f"Source booking '{source_booking_id}' not found.")

        if not ctx.bookings.get(target_booking_id):
            raise NotFound(f"Target booking '{target_booking_id}' not found.")

        if not all(s in ctx.bookings[source_booking_id].seats for s in seats):
            raise ValueError("One or more seats are not owned by the source booking.")
      
        for s in seats:
            if s in ctx.bookings[source_booking_id].seats:
                ctx.bookings[source_booking_id].seats.remove(s)
        ctx.bookings[target_booking_id].seats.extend(seats)

        # Update theater grid
        for s in seats:
            row_idx = row_letter_to_index(s.row)
            ctx.theater.grid[row_idx][s.col - 1] = target_booking_id

    def free_seats_in_booking(self, ctx: AppContext, booking_id: str) -> None:
        """Free all seats in a booking without deleting the booking.

        :param ctx: Application context.
        :type ctx: AppContext
        :param booking_id: Booking identifier.
        :type booking_id: str
        :raises NotFound: If booking ID does not exist.
        """
        booking = ctx.bookings.get(booking_id)
        if booking is None:
            raise ValueError(f"Booking ID {booking_id} not found.\n")
        
        for seat in booking.seats:
            row_idx = row_letter_to_index(seat.row)
            ctx.theater.grid[row_idx][seat.col - 1] = None  # Free the seat
        ctx.bookings[booking_id].seats.clear()

    def cancel_booking(self, ctx: AppContext, booking_id: str) -> None:
        """Cancel a booking, freeing all its seats and deleting the booking.

        :param ctx: Application context.
        :type ctx: AppContext.
        :param booking_id: Booking identifier.
        :type booking_id: str
        :raises NotFound: If booking ID does not exist.
        """
        booking = ctx.bookings.get(booking_id)
        if booking is None:
            raise ValueError(f"Booking ID {booking_id} not found.\n")

        for seat in booking.seats:
            row_idx = row_letter_to_index(seat.row)
            ctx.theater.grid[row_idx][seat.col - 1] = None  # Free the seat
        del ctx.bookings[booking_id]
