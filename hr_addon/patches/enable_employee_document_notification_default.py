# Copyright (c) 2026, RieckMedia and contributors
# For license information, please see license.txt

import frappe


def execute():
    """
    Enable the in-app hint for new employee documents by default.

    The e-mail hint remains disabled by default.
    """

    if not frappe.db.exists(
        "DocType",
        "HR Addon Settings",
    ):
        return

    meta = frappe.get_meta(
        "HR Addon Settings"
    )

    if not meta.has_field(
        "enable_employee_document_notification"
    ):
        return

    frappe.db.set_single_value(
        "HR Addon Settings",
        "enable_employee_document_notification",
        1,
    )
