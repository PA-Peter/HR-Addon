# Copyright (c) 2026, RieckMedia and contributors
# For license information, please see license.txt

import frappe


RECIPIENT = "peter.rieck@rieckmedia.com"


def execute():
    if not frappe.db.exists(
        "DocType",
        "HR Addon Settings",
    ):
        return

    meta = frappe.get_meta(
        "HR Addon Settings"
    )

    if not meta.has_field(
        "datev_notification_recipient"
    ):
        return

    current = frappe.db.get_single_value(
        "HR Addon Settings",
        "datev_notification_recipient",
    )

    if not current:
        frappe.db.set_single_value(
            "HR Addon Settings",
            "datev_notification_recipient",
            RECIPIENT,
        )
