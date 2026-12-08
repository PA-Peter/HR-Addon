# Copyright (c) 2026, RieckMedia and contributors
# For license information, please see license.txt

import frappe


RETENTION_DAYS = 60


def execute():
    """
    Register Notification Log in Log Settings so the daily cleanup
    removes entries older than 60 days.

    Notification Log already provides clear_old_logs(days).
    """

    if not frappe.db.exists("DocType", "Log Settings"):
        return

    settings = frappe.get_single("Log Settings")

    settings.register_doctype(
        "Notification Log",
        RETENTION_DAYS,
    )

    settings.save(
        ignore_permissions=True,
    )
