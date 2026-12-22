# Copyright (c) 2026, RieckMedia and contributors
# See license.txt

from frappe.tests import IntegrationTestCase

from hr_addon.hr_addon.checkin_label import (
    build_checkin_label,
)


class TestCheckinLabel(
    IntegrationTestCase
):
    def test_label_contains_time_type_and_device(
        self,
    ):
        self.assertEqual(
            build_checkin_label(
                "2026-09-23 08:00:00",
                "in",
                "RM-KIOSK",
                0,
            ),
            "23.09.2026 08:00 · IN · RM-KIOSK",
        )

    def test_label_marks_ignored_checkin(
        self,
    ):
        self.assertEqual(
            build_checkin_label(
                "2026-09-23 17:00:00",
                "OUT",
                "RM-KIOSK",
                1,
            ),
            (
                "23.09.2026 17:00 · OUT · "
                "RM-KIOSK · [ignoriert]"
            ),
        )
