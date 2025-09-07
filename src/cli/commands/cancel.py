"""Cancel booking command."""

from dataclasses import dataclass, field

from src.cli.command import Command, CommandMeta, IO
from src.core.renderers.base import Renderer
from src.core.services.booking import BookingService
from src.core.validators import parse_booking_id, validate_start_seat
from src.models.context import AppContext
from src.core.seat_utils import parse_seat_code, parse_seat_list, format_seat_code, row_letter_to_index
from src.models.entities import Seat


@dataclass(slots=True)
class CancelContext:
    """Ephemeral state for the cancel-booking flow.

    """
    booking_id: str = ""
    preview_seats: list[Seat] = field(default_factory=list)


class CancelCommand(Command):
    """Cancel an existing booking."""

    meta = CommandMeta(
        key="6",
        label="Cancel booking",
        help="Cancel an existing booking.",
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
        """Run the cancel flow.

        Steps
        -----
        1. Ask for booking ID.
        2. Confirm cancel.
        """
        flow = CancelContext()

        while True:
            raw = io.prompt(
                "Enter booking ID, or enter blank to go back to main menu:\n> "
            ).strip()
            if raw == "":
                return
            try:
                flow.booking_id = parse_booking_id(raw)
                confirmation = io.prompt(f"Confirm cancel of booking: {flow.booking_id}? (y/n)\n> ").strip().lower()
            except ValueError as exc:
                io.write(str(exc))
                continue

            if confirmation != "y":
                io.write("Cancel aborted, returning to main menu.\n")
                return
            
            try:
                self._svc.cancel_booking(ctx, flow.booking_id)
                io.write(f"Booking {flow.booking_id} successfully cancelled.\n")
            except Exception as exc:
                io.write(str(exc))
