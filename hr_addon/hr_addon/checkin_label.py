# Copyright (c) 2026, RieckMedia and contributors
# For license information, please see license.txt

import frappe

from frappe.utils import cint, get_datetime


LABEL_FIELD = "checkin_label"


def build_checkin_label(
    time,
    log_type=None,
    device_id=None,
    skip_auto_attendance=0,
):
    if not time:
        return ""

    parts = [
        get_datetime(time).strftime(
            "%d.%m.%Y %H:%M"
        )
    ]

    log_type = str(log_type or "").strip().upper()

    if log_type:
        parts.append(log_type)

    device_id = str(device_id or "").strip()

    if device_id:
        parts.append(device_id)

    if cint(skip_auto_attendance):
        parts.append("[ignoriert]")

    return " · ".join(parts)


def set_checkin_label(doc, method=None):
    """
    Keep the descriptive link label in sync on every save.

    The label is used as the title field of Employee Checkin so
    correction dropdowns show time, direction and device instead
    of the technical document name.
    """

    if not getattr(doc, "time", None):
        return

    doc.checkin_label = build_checkin_label(
        doc.time,
        doc.log_type,
        doc.device_id,
        doc.skip_auto_attendance,
    )
