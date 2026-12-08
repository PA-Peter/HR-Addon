# Copyright (c) 2026, RieckMedia and contributors
# See license.txt

import frappe

from unittest.mock import patch

from frappe.tests import IntegrationTestCase

from hr_addon.hr_addon.doctype.employee_document.employee_document_notifications import (
    notify_new_employee_document,
)


MODULE = (
    "hr_addon.hr_addon.doctype."
    "employee_document."
    "employee_document_notifications"
)


class TestEmployeeDocumentNotifications(
    IntegrationTestCase
):
    def setUp(self):
        super().setUp()

        self.doc = frappe._dict(
            employee="HR-EMP-NOTIFY",
            name="EDOC-NOTIFY",
        )

        self.employee = frappe._dict(
            employee_name="Notify Test",
            user_id="notify@example.com",
            personal_email="private@example.com",
            company_email="company@example.com",
        )

    def _settings(
        self,
        in_app=1,
        email=0,
    ):
        return frappe._dict(
            enable_employee_document_notification=(
                in_app
            ),
            enable_employee_document_email=(
                email
            ),
        )

    def _run(
        self,
        settings,
        employee=None,
        get_doc_side_effect=None,
    ):
        with (
            patch(
                f"{MODULE}._get_settings",
                return_value=settings,
            ),
            patch(
                f"{MODULE}.frappe.db.get_value",
                return_value=(
                    employee
                    if employee is not None
                    else self.employee
                ),
            ),
            patch(
                f"{MODULE}.frappe.db.exists",
                return_value=False,
            ),
            patch(
                f"{MODULE}.frappe.get_doc"
            ) as get_doc,
            patch(
                f"{MODULE}.frappe.sendmail"
            ) as sendmail,
            patch(
                f"{MODULE}.frappe.log_error"
            ) as log_error,
        ):
            if get_doc_side_effect:
                get_doc.side_effect = (
                    get_doc_side_effect
                )
            else:
                get_doc.return_value.insert.return_value = (
                    None
                )

            notify_new_employee_document(
                self.doc
            )

        return (
            get_doc,
            sendmail,
            log_error,
        )

    def test_creates_in_app_notification(
        self,
    ):
        get_doc, sendmail, _ = self._run(
            self._settings(
                in_app=1,
                email=0,
            )
        )

        self.assertEqual(
            get_doc.call_count,
            1,
        )
        self.assertFalse(
            sendmail.called
        )

        values = get_doc.call_args.args[0]

        self.assertEqual(
            values["for_user"],
            "notify@example.com",
        )
        self.assertEqual(
            values["document_name"],
            "EDOC-NOTIFY",
        )

    def test_sends_email_hint_without_attachment(
        self,
    ):
        get_doc, sendmail, _ = self._run(
            self._settings(
                in_app=0,
                email=1,
            )
        )

        self.assertFalse(
            get_doc.called
        )
        sendmail.assert_called_once()

        kwargs = sendmail.call_args.kwargs

        self.assertEqual(
            kwargs["recipients"],
            ["private@example.com"],
        )
        self.assertNotIn(
            "attachments",
            kwargs,
        )
        self.assertNotIn(
            "http",
            kwargs["message"],
        )

    def test_company_email_is_fallback(
        self,
    ):
        employee = frappe._dict(
            self.employee,
            personal_email=None,
        )

        _, sendmail, _ = self._run(
            self._settings(
                in_app=0,
                email=1,
            ),
            employee=employee,
        )

        self.assertEqual(
            sendmail.call_args.kwargs[
                "recipients"
            ],
            ["company@example.com"],
        )

    def test_missing_user_skips_in_app_notification(
        self,
    ):
        employee = frappe._dict(
            self.employee,
            user_id=None,
        )

        get_doc, sendmail, _ = self._run(
            self._settings(
                in_app=1,
                email=0,
            ),
            employee=employee,
        )

        self.assertFalse(
            get_doc.called
        )
        self.assertFalse(
            sendmail.called
        )

    def test_disabled_settings_do_nothing(
        self,
    ):
        get_doc, sendmail, _ = self._run(
            self._settings(
                in_app=0,
                email=0,
            )
        )

        self.assertFalse(
            get_doc.called
        )
        self.assertFalse(
            sendmail.called
        )

    def test_notification_error_does_not_raise(
        self,
    ):
        get_doc, _, log_error = self._run(
            self._settings(
                in_app=1,
                email=0,
            ),
            get_doc_side_effect=Exception(
                "notification failed"
            ),
        )

        self.assertTrue(
            get_doc.called
        )
        self.assertTrue(
            log_error.called
        )
