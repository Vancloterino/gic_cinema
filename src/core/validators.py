"""Input validators and parsers for the CLI."""

import re
from typing import Tuple

from src.models.entities import Seat, Theater
from src.core.seat_utils import row_letter_to_index, seat_in_bounds, seat_is_free, parse_seat_code


def parse_init_line(line: str) -> Tuple[str, int, int]:
    """Parse the initialization line ``[Title] [Rows] [SeatsPerRow]``.

    The final two whitespace-delimited tokens must be integers. All preceding
    tokens compose the title (which may contain spaces).

    :param line: Raw input line.
    :type line: str
    :return: Tuple ``(title, rows, cols)``.
    :rtype: Tuple[str, int, int]
    :raises ValueError: On malformed input or out-of-bounds values.
    """
    if not line or not line.strip():
        raise ValueError("Initialization input cannot be empty.")

    parts = line.strip().split()
    if len(parts) < 3:
        raise ValueError("Provide: [Title] [Rows] [SeatsPerRow].")

    try:
        rows = int(parts[-2])
        cols = int(parts[-1])
    except ValueError as exc:
        raise ValueError("Rows and SeatsPerRow must be integers.") from exc

    title = " ".join(parts[:-2]).strip()
    if not title:
        raise ValueError("Title cannot be empty.")

    if not (1 <= rows <= 26):
        raise ValueError("Rows must be between 1 and 26 (A–Z).")
    if not (1 <= cols <= 50):
        raise ValueError("SeatsPerRow must be between 1 and 50.")

    return title, rows, cols


def parse_ticket_count(text: str) -> int:
    """Parse a positive integer ticket count.

    :param text: Input string for ticket count.
    :type text: str
    :return: Positive integer count.
    :rtype: int
    :raises ValueError: If not a positive integer.
    """
    value = text.strip()
    if not value.isdigit():
        raise ValueError("Please enter a positive integer.")
    count = int(value)
    if count <= 0:
        raise ValueError("Ticket count must be greater than zero.")
    return count


_BOOKING_ID_RE = re.compile(r"^GIC\d{4}$")


def parse_booking_id(text: str) -> str:
    """Validate and normalize a booking ID of the form ``GIC0001``.

    :param text: Raw booking ID.
    :type text: str
    :return: Normalized booking ID (uppercased).
    :rtype: str
    :raises ValueError: If the pattern does not match ``GIC####``.
    """
    bid = text.strip().upper()
    if not _BOOKING_ID_RE.match(bid):
        raise ValueError("Booking ID must match pattern GIC#### (e.g., GIC0001).")
    return bid


def validate_start_seat(theater: Theater, seat: Seat) -> None:
    """Validate a proposed starting seat for manual allocation.

    The seat must be in bounds and currently free.

    :param theater: Theater descriptor.
    :type theater: Theater
    :param seat: Proposed starting seat.
    :type seat: Seat
    :raises ValueError: If the seat is out of bounds or already taken.
    """
    if not seat_in_bounds(theater, seat):
        raise ValueError("Seat is out of bounds for this theater.")
    if not seat_is_free(theater, seat):
        raise ValueError("Seat is already occupied.")


def validate_explicit_seat_list(theater: Theater, seats: list[Seat], expected_count: int) -> None:
    """Validate a list of explicitly chosen seats for booking.

    Each seat must be in bounds and currently free.

    :param theater: Theater descriptor.
    :type theater: Theater
    :param seats: List of proposed seats.
    :type seats: list[Seat]
    :raises ValueError: If any seat is out of bounds or already taken.
    """
    if len(seats) != expected_count:
        raise ValueError(f"Expected {expected_count} seats, but got {len(seats)}.")

    for seat in seats:
        if not seat_in_bounds(theater, seat):
            raise ValueError(f"Seat {seat.code()} is out of bounds for this theater.")
        if not seat_is_free(theater, seat):
            raise ValueError(f"Seat {seat.code()} is already occupied.")


def validate_no_seat_isolation(theater: Theater, selected_seats: list[Seat]) -> None:
    """Validate that booking these seats does not isolate any single free seats.

    A single free seat is considered isolated if it has occupied seats (or
    theater boundaries) on both immediate left and right sides in the same row.

    :param theater: Theater descriptor.
    :type theater: Theater
    :param selected_seats: List of proposed seats.
    :type selected_seats: list[Seat]
    :raises ValueError: If any seat would isolate a single free seat.
    """

    for s in selected_seats:
        left_col = s.col - 1
        right_col = s.col + 1
        row_idx = row_letter_to_index(s.row)

        for row in range(theater.rows):
            for col in range(2, theater.cols):
                if col == s.col and row == row_idx:
                    left_seat_code = f"{s.row}{left_col:02d}"
                    if seat_in_bounds(theater, parse_seat_code(left_seat_code)):
                        if theater.grid[row][left_col - 1] is None:
                            left = "."
                        else: 
                            left = "B"
                    else:
                        left = "B"

                    right_seat_code = f"{s.row}{right_col:02d}"
                    if seat_in_bounds(theater, parse_seat_code(right_seat_code)):
                        if theater.grid[row][right_col - 1] is None:
                            right = "."
                        else:
                            right = "B"
                    else:
                        right = "B"
                if left == "." and right == ".":
                    return True
    return False