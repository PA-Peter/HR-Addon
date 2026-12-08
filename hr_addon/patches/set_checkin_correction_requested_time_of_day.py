# Copyright (c) 2026, RieckMedia and contributors
# For license information, please see license.txt

import frappe


def execute():
    """
    Populate the new Time field from the legacy Datetime field.

    The legacy field is kept as the technical storage field, so the
    conversion is additive and does not alter the existing column.
    """

    if not frappe.db.has_column(
        "Checkin Correction Request",
        "requested_time_of_day",
    ):
        return

    mismatch = frappe.db.sql(
        """
        SELECT
            COUNT(*)
        FROM
            `tabCheckin Correction Request`
        WHERE
            requested_time IS NOT NULL
            AND DATE(requested_time) <> correction_date
        """
    )[0][0]

    if mismatch:
        frappe.log_error(
            title=(
                "Checkin Correction Requested Time "
                "Migration"
            ),
            message=(
                f"{mismatch} request(s) have a "
                "requested_time date that differs "
                "from correction_date. The time "
                "component was still migrated."
            ),
        )

    frappe.db.sql(
        """
        UPDATE
            `tabCheckin Correction Request`
        SET
            requested_time_of_day = TIME(requested_time)
        WHERE
            requested_time IS NOT NULL
            AND requested_time_of_day IS NULL
        """
    )
