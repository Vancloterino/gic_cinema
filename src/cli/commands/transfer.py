"""Transfer booking command."""

from dataclasses import dataclass

from src.cli.command import Command, CommandMeta, IO
from src.core.renderers.base import Renderer
from src.core.services.booking import BookingService
from src.core.validators import parse_booking_id
from src.models.context import AppContext
from src.core.seat_utils import parse_seat_list, format_seat_code


@dataclass(slots=True)
class TransferContext:
    """Ephemeral state for the transfer-tickets flow.

    :param source_booking_id: Source booking identifier.
    :type source_booking_id: str
    :param target_booking_id: Target booking identifier.
    :type target_booking_id: str
    """
    source_booking_id: str = ""
    target_booking_id: str = ""


class TransferCommand(Command):
    """Reserve seats via auto-allocation with optional manual reseating."""

    meta = CommandMeta(
        key="4",
        label="Transfer seats",
        help="Transfer seats between bookings.",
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
        1. Ask for source booking ID.
        2. Ask for target booking ID.
        3. Ask for list of seats to transfer.
        4. Confirm transfer.
        """
        flow = TransferContext()

        while True:
            raw = io.prompt(
                "Enter source booking ID, or enter blank to go back to main menu:\n> "
            ).strip()
            if raw == "":
                return
            try:
                flow.source_booking_id = parse_booking_id(raw)
            except ValueError as exc:
                io.write(str(exc))
                continue

        
            raw = io.prompt(
                "Enter target booking ID, or enter blank to go back to main menu:\n> "
            ).strip()
            if raw == "":
                return
            try:
                flow.target_booking_id = parse_booking_id(raw)
            except ValueError as exc:
                io.write(str(exc))
                continue

            raw = io.prompt(
                "Enter list of seats to transfer (e.g. A1,B2,C3), or enter blank to go back to main menu:\n> "
            ).strip()
            if raw == "":
                return
            try:
                seats = parse_seat_list(raw)
                codes = [format_seat_code(s.row, s.col) for s in seats]
                confirmation = io.prompt(
                    f"Confirm transfer of seats {', '.join(codes)} from booking {flow.source_booking_id} to {flow.target_booking_id}? (y/n)\n> "
                ).strip().lower()
            except ValueError as exc:
                io.write(str(exc))
                continue

            if confirmation != "y":
                io.write("Transfer cancelled.")
                continue

            try:
                self._svc.transfer_seats(
                    ctx, flow.source_booking_id, flow.target_booking_id, seats
                )
                io.write("Transfer completed successfully.")
                return
            except Exception as exc:
                io.write(str(exc))
