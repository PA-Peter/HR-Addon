# Copyright (c) 2026, RieckMedia and contributors
# For license information, please see license.txt

import frappe

from frappe import _
from frappe.utils import cint, split_emails, validate_email_address


SETTINGS_DOCTYPE = "HR Addon Settings"
IN_APP_FIELD = "enable_employee_document_notification"
EMAIL_FIELD = "enable_employee_document_email"

NOTIFICATION_TITLE = "Neue Dokumente in deinem Arbeitsplatz"
NOTIFICATION_MESSAGE = (
    "Es liegen neue Dokumente für dich vor. "
    "Bitte melde dich im HR-Portal an."
)


def _get_settings():
    try:
        return frappe.get_cached_doc(SETTINGS_DOCTYPE)
    except frappe.DoesNotExistError:
        frappe.clear_last_message()
        return None


def _is_enabled(settings, fieldname, default=False):
    if settings is None:
        return default

    value = getattr(settings, fieldname, None)

    if value is None:
        return default

    return bool(cint(value))


def _get_employee_contact(employee):
    if not employee:
        return None

    return frappe.db.get_value(
        "Employee",
        employee,
        [
            "employee_name",
            "user_id",
            "personal_email",
            "company_email",
        ],
        as_dict=True,
    )


def _get_email_address(employee):
    """
    Return exactly one valid recipient address.

    The personal address is preferred. The company address is
    only a fallback for employees without a personal address.
    """

    if not employee:
        return None

    for value in (
        employee.personal_email,
        employee.company_email,
    ):
        value = (value or "").strip()

        if not value:
            continue

        try:
            validated = validate_email_address(
                value,
                throw=True,
            )
        except Exception:
            continue

        recipients = split_emails(validated)

        if len(recipients) == 1:
            return recipients[0]

    return None


def _notification_exists(employee, document_name):
    return bool(
        frappe.db.exists(
            "Notification Log",
            {
                "for_user": employee.user_id,
                "type": "Alert",
                "document_type": "Employee Document",
                "document_name": document_name,
                "title": NOTIFICATION_TITLE,
            },
        )
    )


def _create_in_app_notification(doc, employee):
    if not employee.user_id:
        return

    if _notification_exists(employee, doc.name):
        return

    frappe.get_doc(
        {
            "doctype": "Notification Log",
            "type": "Alert",
            "title": NOTIFICATION_TITLE,
            "description": NOTIFICATION_MESSAGE,
            "document_type": "Employee Document",
            "document_name": doc.name,
            "for_user": employee.user_id,
            "from_user": "Administrator",
            "read": 0,
        }
    ).insert(ignore_permissions=True)


def _send_email_hint(doc, employee):
    recipient = _get_email_address(employee)

    if not recipient:
        return

    frappe.sendmail(
        recipients=[recipient],
        subject=NOTIFICATION_TITLE,
        message=NOTIFICATION_MESSAGE,
        reference_doctype="Employee Document",
        reference_name=doc.name,
        delayed=True,
        add_unsubscribe_link=0,
        redact_message_after_send=True,
    )


def notify_new_employee_document(doc):
    """
    Inform an employee about a newly provided Employee Document.

    This is intentionally a short hint only:
    - no document link in the email (private mailboxes have no LAN/VPN access)
    - no PDF attachment
    - errors must never block the document publication
    """

    settings = _get_settings()

    in_app_enabled = _is_enabled(
        settings,
        IN_APP_FIELD,
        default=True,
    )
    email_enabled = _is_enabled(
        settings,
        EMAIL_FIELD,
        default=False,
    )

    if not in_app_enabled and not email_enabled:
        return

    employee = _get_employee_contact(doc.employee)

    if not employee:
        return

    if in_app_enabled:
        try:
            _create_in_app_notification(doc, employee)
        except Exception:
            frappe.log_error(
                title="Employee Document Notification",
                message=frappe.get_traceback(),
            )

    if email_enabled:
        try:
            _send_email_hint(doc, employee)
        except Exception:
            frappe.log_error(
                title="Employee Document Notification E-Mail",
                message=frappe.get_traceback(),
            )
