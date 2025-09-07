"""Edit booking command."""

from dataclasses import dataclass, field

from src.cli.command import Command, CommandMeta, IO
from src.core.renderers.base import Renderer
from src.core.services.booking import BookingService
from src.core.validators import parse_booking_id, validate_start_seat
from src.models.context import AppContext
from src.core.seat_utils import parse_seat_code, parse_seat_list, format_seat_code, row_letter_to_index
from src.models.entities import Seat


@dataclass(slots=True)
class EditContext:
    """Ephemeral state for the edit-booking flow.

    """
    booking_id: str = ""
    preview_seats: list[Seat] = field(default_factory=list)


class EditCommand(Command):
    """Edit an existing booking."""

    meta = CommandMeta(
        key="5",
        label="Edit booking",
        help="Edit an existing booking.",
    )

    def __init__(self, renderer: Renderer, service: BookingService) -> None:
        """Create the command with injected dependencies.

        :param renderer: Seat map renderer.
        :type renderer: Renderer
        :param service: Booking service for preview/commit.
        :type service: BookingService
        """
        self._r = renderer
        self._svc = service

    def display_label(self, ctx: AppContext) -> str:
        """Return a dynamic menu label including availability.

        :param ctx: Application context.
        :type ctx: AppContext
        :return: Menu label with title and available seats.
        :rtype: str
        """
        return f"[{self.meta.key}] {self.meta.label}"

    def run(self, ctx: AppContext, io: IO) -> None:
        """Run the transfer flow.

        Steps
        -----
        1. Ask for booking ID.
        2. Ask for list of seats to edit.
        3. Confirm edit.
        """
        flow = EditContext()

        while True:
            raw = io.prompt(
                "Enter booking ID, or enter blank to go back to main menu:\n> "
            ).strip()
            if raw == "":
                return
            try:
                flow.booking_id = parse_booking_id(raw)
            except ValueError as exc:
                io.write(str(exc))
                continue

            # Preview current booking and theater state
            try:
                booking = self._svc.get_booking(ctx, flow.booking_id)
                current_codes = [format_seat_code(s.row, s.col) for s in booking.seats]
                io.write(
                    f"Current seats for booking {flow.booking_id}: {', '.join(current_codes)}"
                )
                io.write("Current theater seating:")
                io.write(self._r.seat_map(ctx.theater, current_booking_id=flow.booking_id))
                confirmation = io.prompt(
                    f"Confirm edit of seats {', '.join(current_codes)} for booking {flow.booking_id}? (y/n)\n> "
                ).strip().lower()
            except Exception as exc:
                io.write(str(exc))
                continue

            if confirmation != "y":
                io.write("Edit cancelled.")
                continue

            try:
                self._svc.free_seats_in_booking(ctx, flow.booking_id)
                io.write("Freed seats in booking.")
            except Exception as exc:
                io.write(str(exc))
                continue

            try:
                preview = self._svc.preview_auto(ctx, len(current_codes))
            except Exception as exc:
                io.write(str(exc))
                continue

            if not preview:
                io.write("Unable to allocate seats. Please try a smaller number.")
                continue

            flow.preview_seats = preview
            io.write("Edited seats:")
            io.write(self._r.seat_map(ctx.theater, preview_seats=flow.preview_seats))

            # Manual reseat loop
            while True:
                raw_pos = io.prompt(
                    "Enter blank to accept seat selection, or enter new seating position:\n> "
                ).strip()
                if raw_pos == "":
                    self._svc.commit_booking(
                        ctx, flow.booking_id, flow.preview_seats
                    )
                    io.write(f"Booking id: {flow.booking_id} updated.")
                    return

                try:
                    start_seat = parse_seat_code(raw_pos)
                    validate_start_seat(ctx.theater, start_seat)
                except ValueError as exc:
                    io.write(str(exc))
                    continue

                mpreview = self._svc.preview_manual(
                    ctx, len(current_codes), start_seat
                )
                if not mpreview:
                    io.write("Unable to allocate seats from that position. Please try again.")
                    continue

                flow.preview_seats = mpreview
                io.write("Edited seats:")
                io.write(self._r.seat_map(ctx.theater, preview_seats=flow.preview_seats))
