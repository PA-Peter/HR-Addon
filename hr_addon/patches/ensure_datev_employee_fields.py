# Copyright (c) 2026, RieckMedia and contributors
# For license information, please see license.txt

import frappe


def execute():
    """
    Add the per-employee DATEV payroll relevance flag.

    The DATEV personnel number itself is maintained as a custom
    field on Employee; this flag prevents false missing-payroll
    alerts for employees without a DATEV payroll run.
    """

    fieldname = "custom_datev_payroll_relevant"

    if frappe.db.exists(
        "Custom Field",
        f"Employee-{fieldname}",
    ):
        return

    meta = frappe.get_meta("Employee")

    insert_after = (
        "custom_datev_personal_nr"
        if meta.has_field(
            "custom_datev_personal_nr"
        )
        else "employee_number"
    )

    frappe.get_doc(
        {
            "doctype": "Custom Field",
            "dt": "Employee",
            "fieldname": fieldname,
            "label": (
                "DATEV Lohnabrechnung relevant"
            ),
            "fieldtype": "Check",
            "default": "1",
            "insert_after": insert_after,
            "in_standard_filter": 1,
            "module": "HR Addon",
            "description": (
                "Steuert, ob für diesen Mitarbeiter "
                "DATEV-Lohnabrechnungen erwartet werden."
            ),
        }
    ).insert(ignore_permissions=True)
