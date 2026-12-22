# Copyright (c) 2026, RieckMedia and contributors
# For license information, please see license.txt

import frappe


def _ensure_property_setter(
    doctype_or_field,
    doc_type,
    field_name,
    property_name,
    property_type,
    value,
):
    filters = {
        "doc_type": doc_type,
        "property": property_name,
    }

    if field_name:
        filters["field_name"] = field_name

    if frappe.db.exists("Property Setter", filters):
        return

    frappe.get_doc(
        {
            "doctype": "Property Setter",
            "doctype_or_field": doctype_or_field,
            "doc_type": doc_type,
            "field_name": field_name,
            "property": property_name,
            "property_type": property_type,
            "value": value,
            "module": "HR Addon",
        }
    ).insert(ignore_permissions=True)


def execute():
    if not frappe.db.exists(
        "DocType",
        "Employee Checkin",
    ):
        return

    if not frappe.db.exists(
        "Custom Field",
        "Employee Checkin-checkin_label",
    ):
        frappe.get_doc(
            {
                "doctype": "Custom Field",
                "dt": "Employee Checkin",
                "fieldname": "checkin_label",
                "label": "Checkin Label",
                "fieldtype": "Data",
                "insert_after": "time",
                "in_list_view": 1,
                "read_only": 1,
                "module": "HR Addon",
                "description": (
                    "Descriptive label for link dropdowns: "
                    "date/time, direction, device and ignored flag."
                ),
            }
        ).insert(ignore_permissions=True)

    _ensure_property_setter(
        "DocType",
        "Employee Checkin",
        None,
        "show_title_field_in_link",
        "Check",
        "1",
    )
    _ensure_property_setter(
        "DocType",
        "Employee Checkin",
        None,
        "title_field",
        "Data",
        "checkin_label",
    )
    _ensure_property_setter(
        "DocField",
        "Employee Checkin",
        "device_id",
        "in_list_view",
        "Check",
        "1",
    )

    if not frappe.db.has_column(
        "Employee Checkin",
        "checkin_label",
    ):
        return

    # Fill labels for all existing checkins, including ignored ones.
    frappe.db.sql(
        """
        UPDATE
            `tabEmployee Checkin`
        SET
            checkin_label = CONCAT(
                DATE_FORMAT(time, '%d.%m.%Y %H:%i'),
                CASE
                    WHEN log_type IS NULL OR log_type = ''
                    THEN ''
                    ELSE CONCAT(' · ', UPPER(log_type))
                END,
                CASE
                    WHEN device_id IS NULL OR device_id = ''
                    THEN ''
                    ELSE CONCAT(' · ', device_id)
                END,
                CASE
                    WHEN skip_auto_attendance = 1
                    THEN ' · [ignoriert]'
                    ELSE ''
                END
            )
        WHERE
            checkin_label IS NULL
            OR checkin_label = ''
        """
    )

    frappe.clear_cache(
        doctype="Employee Checkin"
    )
