# Copyright (c) 2026, RieckMedia and contributors
# For license information, please see license.txt

"""Jahresurlaubsübersicht.

Read-only overview for the leave type "Urlaub" only.

Sources (no own entitlement assumptions):
- Leave Allocation: new_leaves_allocated, unused_leaves (only when
  carry_forward is enabled), docstatus 1, allocation start in the year.
- Leave Application: stored total_leave_days for approved past/future
  applications and open applications (docstatus 0, status Open).
"""

import json
from collections import defaultdict
from datetime import date

import frappe
from frappe import _
from frappe.utils import cint, flt, getdate, today


LEAVE_TYPE = "Urlaub"


def _normalize_multi_filter(value):
    """Accept MultiSelectList values as list or JSON array."""
    if value is None or value == "" or value == []:
        return []

    if isinstance(value, str):
        value = value.strip()
        if not value:
            return []

        if value.startswith("["):
            try:
                value = json.loads(value)
            except ValueError:
                frappe.throw(_("Invalid selection filter."))
        else:
            value = [value]

    if not isinstance(value, list):
        frappe.throw(_("Invalid selection filter."))

    result = []

    for item in value:
        if isinstance(item, dict):
            item = item.get("value")

        if not isinstance(item, str) or not item.strip():
            frappe.throw(_("Invalid selection filter."))

        item = item.strip()

        if item not in result:
            result.append(item)

    return result


def _check_permission():
    if (
        frappe.session.user != "Administrator"
        and not (
            {"HR Manager", "System Manager"}
            & set(frappe.get_roles())
        )
    ):
        frappe.throw(
            _("HR administration permission required."),
            frappe.PermissionError,
        )


def _normalize_year(value):
    if value in (None, ""):
        return date.today().year

    try:
        year = int(value)
    except (TypeError, ValueError):
        frappe.throw(_("Invalid calendar year."))

    if year < 2000 or year > 2100:
        frappe.throw(_("Calendar year out of range."))

    return year


def _empty_application_values():
    return {
        "genommen": 0.0,
        "geplant": 0.0,
        "offen": 0.0,
    }


def execute(filters=None):
    _check_permission()

    filters = frappe._dict(filters or {})
    year = _normalize_year(filters.get("year"))
    start = date(year, 1, 1)
    end = date(year, 12, 31)
    today_date = getdate(today())

    employee_filter = _normalize_multi_filter(
        filters.get("employee")
    )

    columns = [
        {
            "fieldname": "employee",
            "label": _("Mitarbeiter-ID"),
            "fieldtype": "Link",
            "options": "Employee",
            "width": 140,
        },
        {
            "fieldname": "mitarbeiter",
            "label": _("Mitarbeiter"),
            "fieldtype": "Data",
            "width": 190,
        },
        {
            "fieldname": "austritt",
            "label": _("Austritt"),
            "fieldtype": "Date",
            "width": 95,
        },
        {
            "fieldname": "anspruch_jahr",
            "label": _("Anspruch dieses Jahr"),
            "fieldtype": "Float",
            "precision": 2,
            "width": 140,
        },
        {
            "fieldname": "uebertrag_vorjahr",
            "label": _("Aus Vorjahr mitgenommen"),
            "fieldtype": "Float",
            "precision": 2,
            "width": 165,
        },
        {
            "fieldname": "anspruch_gesamt",
            "label": _("Anspruch gesamt"),
            "fieldtype": "Float",
            "precision": 2,
            "width": 125,
        },
        {
            "fieldname": "genommen",
            "label": _("Genommen"),
            "fieldtype": "Float",
            "precision": 2,
            "width": 90,
        },
        {
            "fieldname": "geplant",
            "label": _("Geplant"),
            "fieldtype": "Float",
            "precision": 2,
            "width": 90,
        },
        {
            "fieldname": "offen",
            "label": _("Offen"),
            "fieldtype": "Float",
            "precision": 2,
            "width": 80,
        },
        {
            "fieldname": "verfuegbar",
            "label": _("Verfügbar"),
            "fieldtype": "Float",
            "precision": 2,
            "width": 95,
        },
        {
            "fieldname": "hinweis",
            "label": _("Hinweis"),
            "fieldtype": "Data",
            "width": 230,
        },
    ]

    allocations = frappe.get_all(
        "Leave Allocation",
        filters={
            "leave_type": LEAVE_TYPE,
            "docstatus": 1,
            "from_date": ["between", [start, end]],
        },
        fields=[
            "name",
            "employee",
            "from_date",
            "to_date",
            "new_leaves_allocated",
            "unused_leaves",
            "carry_forward",
        ],
        limit_page_length=0,
    )

    allocations_by_employee = defaultdict(
        lambda: {
            "has_allocation": False,
            "current": 0.0,
            "carry": 0.0,
        }
    )

    for allocation in allocations:
        values = allocations_by_employee[allocation.employee]
        values["has_allocation"] = True
        values["current"] += flt(
            allocation.new_leaves_allocated
        )

        if cint(allocation.carry_forward):
            values["carry"] += flt(
                allocation.unused_leaves
            )

    any_allocation_employees = set(
        frappe.get_all(
            "Leave Allocation",
            filters={
                "leave_type": LEAVE_TYPE,
                "docstatus": 1,
            },
            pluck="employee",
            limit_page_length=0,
        )
    )

    applications = frappe.get_all(
        "Leave Application",
        filters={
            "leave_type": LEAVE_TYPE,
            "docstatus": ["in", [0, 1]],
            "from_date": ["<=", end],
            "to_date": [">=", start],
        },
        fields=[
            "name",
            "employee",
            "from_date",
            "to_date",
            "total_leave_days",
            "status",
            "docstatus",
        ],
        limit_page_length=0,
    )

    applications_by_employee = defaultdict(
        _empty_application_values
    )

    for application in applications:
        if not application.employee:
            continue

        values = applications_by_employee[application.employee]
        days = flt(application.total_leave_days)

        if (
            cint(application.docstatus) == 1
            and application.status == "Approved"
        ):
            if getdate(application.to_date) < today_date:
                values["genommen"] += days
            else:
                values["geplant"] += days
        elif (
            cint(application.docstatus) == 0
            and application.status == "Open"
        ):
            values["offen"] += days

    all_employees = frappe.get_all(
        "Employee",
        fields=[
            "name",
            "employee_name",
            "status",
            "relieving_date",
        ],
        order_by="employee_name asc",
        limit_page_length=0,
    )

    activity_employees = (
        set(allocations_by_employee)
        | set(applications_by_employee)
    )

    selected_employees = set(employee_filter)

    employees = []

    for employee in all_employees:
        if selected_employees:
            if employee.name not in selected_employees:
                continue
        else:
            relieving_date = (
                getdate(employee.relieving_date)
                if employee.relieving_date
                else None
            )

            is_in_year = bool(
                relieving_date
                and start <= relieving_date <= end
            )

            if (
                employee.status != "Active"
                and employee.name not in activity_employees
                and not is_in_year
            ):
                continue

        employees.append(employee)

    rows = []

    for employee in employees:
        allocation = allocations_by_employee.get(
            employee.name
        )
        application = applications_by_employee.get(
            employee.name,
            _empty_application_values(),
        )

        taken = flt(application["genommen"])
        planned = flt(application["geplant"])
        open_days = flt(application["offen"])

        if allocation and allocation["has_allocation"]:
            current = flt(allocation["current"])
            carry = flt(allocation["carry"])
            total = current + carry
            available = total - taken - planned - open_days
            hint = ""
        else:
            current = None
            carry = None
            total = None
            available = None

            if employee.name in any_allocation_employees:
                hint = (
                    f"Keine Urlaubsallocation für {year} "
                    "hinterlegt"
                )
            else:
                hint = "Kein Urlaubszeitkonto"

        rows.append(
            {
                "employee": employee.name,
                "mitarbeiter": employee.employee_name,
                "austritt": (
                    str(employee.relieving_date)
                    if employee.relieving_date
                    else ""
                ),
                "anspruch_jahr": (
                    flt(current, 2)
                    if current is not None
                    else None
                ),
                "uebertrag_vorjahr": (
                    flt(carry, 2)
                    if carry is not None
                    else None
                ),
                "anspruch_gesamt": (
                    flt(total, 2)
                    if total is not None
                    else None
                ),
                "genommen": flt(taken, 2),
                "geplant": flt(planned, 2),
                "offen": flt(open_days, 2),
                "verfuegbar": (
                    flt(available, 2)
                    if available is not None
                    else None
                ),
                "hinweis": hint,
            }
        )

    return columns, rows
