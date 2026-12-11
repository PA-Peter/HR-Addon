# Copyright (c) 2026, RieckMedia and contributors
# For license information, please see license.txt

import frappe


def execute():
    """
    Existing Employee Documents were visible to their employees
    before the visibility flag existed. Keep them visible.
    """

    if not frappe.db.has_column(
        "Employee Document",
        "employee_visible",
    ):
        return

    frappe.db.sql(
        """
        UPDATE
            `tabEmployee Document`
        SET
            employee_visible = 1
        WHERE
            employee_visible IS NULL
            OR employee_visible = 0
        """
    )
