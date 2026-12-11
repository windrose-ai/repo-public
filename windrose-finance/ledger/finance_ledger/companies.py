"""Odoo company booking policy.

Writable companies receive postings. Frozen companies stay readable and receive
none. Companies 14 and 15 never receive a posting.
"""

from __future__ import annotations

WRITABLE_COMPANIES: tuple[int, ...] = (1, 2, 4, 9, 10, 11, 12, 16, 17, 18, 19)
NEVER_BOOK_COMPANIES: tuple[int, ...] = (14, 15)
FROZEN_COMPANIES: tuple[int, ...] = (5, 6, 7, 8, 13)

_ALL = WRITABLE_COMPANIES + NEVER_BOOK_COMPANIES + FROZEN_COMPANIES
if len(_ALL) != len(set(_ALL)):
    raise RuntimeError("company booking sets overlap")


class BookingRefused(Exception):
    pass


def booking_policy(company_id: int) -> str:
    if company_id in WRITABLE_COMPANIES:
        return "writable"
    if company_id in FROZEN_COMPANIES:
        return "frozen"
    if company_id in NEVER_BOOK_COMPANIES:
        return "never"
    return "unspecified"


def assert_bookable(company_id: int) -> None:
    policy = booking_policy(company_id)
    if policy == "never":
        raise BookingRefused(
            f"company {company_id} is never booked; companies 14 and 15 stay unposted"
        )
    if policy == "frozen":
        raise BookingRefused(
            f"company {company_id} is frozen; companies 5, 6, 7, 8, and 13 stay unposted"
        )
    if policy != "writable":
        raise BookingRefused(
            f"company {company_id} is outside the writable set "
            "1, 2, 4, 9-12, 16-19"
        )
