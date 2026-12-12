import unittest
from datetime import date, timedelta
from types import SimpleNamespace
from unittest.mock import Mock

from timetool.app import TimeTrackerApp
from timetool.domain import DaySummary
from timetool.holidays import austrian_holidays


class ContextMenuTests(unittest.TestCase):
    def test_context_menu_remains_available_after_popup(self):
        app = object.__new__(TimeTrackerApp)
        app.table = Mock()
        app.table.identify_row.return_value = "day-row"
        app.table.selection.return_value = ()
        app.day_context_menu = Mock()
        app._on_select = Mock()

        result = app._on_context_menu(SimpleNamespace(y=12, x_root=30, y_root=40))

        self.assertEqual(result, "break")
        app.table.selection_set.assert_called_once_with("day-row")
        app.day_context_menu.tk_popup.assert_called_once_with(30, 40)
        app.day_context_menu.destroy.assert_not_called()


class YearCalendarTests(unittest.TestCase):
    def setUp(self):
        self.app = object.__new__(TimeTrackerApp)
        self.app.language = "en"
        self.app.store = SimpleNamespace(data={
            "weekly_hours": {str(day): 8 if day < 5 else 0 for day in range(7)},
            "standard_day_hours": 8,
            "negative_overtime_factor": 1,
            "use_negative_overtime_factor": False,
            "overtime_factor": 1,
            "default_lunch_minutes": 30,
            "overtime_period": "week",
            "records": {},
        })

    def test_calendar_colors_reflect_entry_day_status_and_date_type(self):
        self.assertEqual(
            self.app._year_day_color(date(2026, 1, 2), {"start": "08:00"}, False),
            "#cce8d5",
        )
        self.assertEqual(
            self.app._year_day_color(date(2026, 1, 2), {"day_status": "vacation"}, False),
            "#d1e8f5",
        )
        self.assertEqual(
            self.app._year_day_color(date(2026, 1, 1), {}, True),
            "#f5dfb8",
        )
        self.assertEqual(
            self.app._year_day_color(date(2026, 1, 3), {}, False),
            "#eceff2",
        )
        self.assertEqual(
            self.app._year_day_color(date(2026, 1, 2), {"day_status": "excluded"}, False),
            "#d9dde1",
        )
        self.assertEqual(
            self.app._year_day_color(
                date(2026, 5, 1),
                {"start": "", "end": "", "lunch_minutes": None},
                date(2026, 5, 1) in austrian_holidays(2026),
            ),
            "#f5dfb8",
        )
        self.assertEqual(
            self.app._year_day_color(date(2026, 1, 2), {"day_status": "sick"}, False),
            "#dfc19f",
        )

    def test_calendar_summary_counts_vacation_as_standard_day(self):
        vacation_day = date(2026, 12, 8)
        self.app.store.data["records"][vacation_day.isoformat()] = {"day_status": "vacation"}

        summary = self.app._daily_summaries_for_range(vacation_day, vacation_day)[vacation_day]

        self.assertEqual(summary.worked_minutes, 8 * 60)
        self.assertEqual(summary.target_minutes, 8 * 60)
        self.assertEqual(summary.difference_minutes, 0)

    def test_ctrl_click_adds_and_removes_year_dates_from_selection(self):
        first_day = date(2026, 1, 2)
        second_day = date(2026, 1, 3)
        self.app.selected_day = first_day
        self.app.year = first_day.year
        self.app.month = first_day.month
        self.app._year_selected_days = {first_day}
        self.app.year_day_buttons = {first_day: Mock(), second_day: Mock()}
        self.app._update_year_day_selection = Mock()
        self.app._update_navigation_title = Mock()
        self.app._update_year_day_summary = Mock()
        self.app._sync_vacation_balance = Mock()

        self.app._on_year_day_click(SimpleNamespace(state=0x0004), second_day)

        self.assertEqual(self.app._year_selected_days, {first_day, second_day})
        self.assertEqual(self.app.selected_day, second_day)
        self.app._on_year_day_click(SimpleNamespace(state=0x0004), second_day)
        self.assertEqual(self.app._year_selected_days, {first_day})

    def test_shift_click_selects_the_range_from_the_anchor_day(self):
        first_day = date(2026, 1, 2)
        last_day = date(2026, 1, 5)
        self.app.selected_day = first_day
        self.app.year = first_day.year
        self.app.month = first_day.month
        self.app._year_selection_anchor = first_day
        self.app._year_selected_days = {first_day}
        self.app._update_year_day_selection = Mock()
        self.app._update_navigation_title = Mock()
        self.app._update_year_day_summary = Mock()
        self.app._sync_vacation_balance = Mock()

        result = self.app._on_year_day_click(
            SimpleNamespace(state=0x0001), last_day,
        )

        self.assertEqual(result, "break")
        self.assertEqual(
            self.app._year_selected_days,
            {
                date(2026, 1, day_number)
                for day_number in range(first_day.day, last_day.day + 1)
            },
        )
        self.assertEqual(self.app._year_selection_anchor, first_day)

    def test_year_double_click_switches_to_month_and_selects_day(self):
        selected_day = date(2026, 5, 1)
        self.app._select_year_day = Mock()
        self.app.view_mode_var = Mock()
        self.app._change_view_mode = Mock()

        result = self.app._on_year_day_double_click(None, selected_day)

        self.assertEqual(result, "break")
        self.app._select_year_day.assert_called_once_with(selected_day)
        self.app.view_mode_var.set.assert_called_once_with("month")
        self.app._change_view_mode.assert_called_once_with()

    def test_year_selected_dates_receive_red_focus_and_blue_selection_outlines(self):
        focused_day = date(2026, 1, 2)
        selected_day = date(2026, 1, 3)
        focused_button = Mock()
        selected_button = Mock()
        other_button = Mock()
        self.app.selected_day = focused_day
        self.app._year_selected_days = {focused_day, selected_day}
        self.app.year_day_colors = {
            focused_day: "#f7f8f9",
            selected_day: "#eceff2",
            date(2026, 1, 4): "#f7f8f9",
        }
        self.app.year_day_buttons = {
            focused_day: focused_button,
            selected_day: selected_button,
            date(2026, 1, 4): other_button,
        }

        self.app._update_year_day_selection()

        focused_button.configure.assert_called_once_with(
            background="#cde8ff",
            activebackground="#cde8ff",
            highlightbackground="#c62828",
            highlightcolor="#c62828",
            highlightthickness=2,
        )
        selected_button.configure.assert_called_once_with(
            background="#cde8ff",
            activebackground="#cde8ff",
            highlightbackground="#2878b5",
            highlightcolor="#2878b5",
            highlightthickness=2,
        )
        other_button.configure.assert_called_once_with(
            background="#f7f8f9",
            activebackground="#f7f8f9",
            highlightbackground="#2878b5",
            highlightcolor="#2878b5",
            highlightthickness=0,
        )

    def test_year_status_action_applies_to_multiple_selected_dates(self):
        selected_days = {date(2026, 1, 2), date(2026, 1, 3)}
        self.app.view_mode = "year"
        self.app.selected_day = date(2026, 1, 2)
        self.app._year_selected_days = selected_days
        self.app._clear_multi_cell_selection = Mock()
        self.app._refresh_month = Mock()
        self.app.store.save = Mock()

        self.app._set_selected_day_status("vacation")

        self.assertEqual(
            {key for key, record in self.app.store.data["records"].items()
             if record.get("day_status") == "vacation"},
            {day.isoformat() for day in selected_days},
        )
        self.app.store.save.assert_called_once_with()
        self.app._refresh_month.assert_called_once_with()

    def test_care_leave_status_action_applies_to_selected_dates(self):
        selected_day = date(2026, 1, 2)
        self.app.view_mode = "year"
        self.app.selected_day = selected_day
        self.app._year_selected_days = {selected_day}
        self.app._clear_multi_cell_selection = Mock()
        self.app._refresh_month = Mock()
        self.app.store.save = Mock()

        self.app._set_selected_day_status("care_leave")

        self.assertEqual(
            self.app.store.data["records"][selected_day.isoformat()]["day_status"],
            "care_leave",
        )
        self.app.store.save.assert_called_once_with()
        self.app._refresh_month.assert_called_once_with()

    def test_care_leave_balance_uses_only_the_current_year_entitlement(self):
        app = object.__new__(TimeTrackerApp)
        app.language = "en"
        app.year = 2026
        app.store = SimpleNamespace(data={
            "care_leave_entitlements": {
                "2025": {"annual_days": 20},
                "2026": {"annual_days": 5},
            },
            "records": {"2026-01-02": {"day_status": "care_leave"}},
        })
        app.care_leave_year_label = Mock()
        app.annual_care_leave_var = Mock()
        app.care_leave_usage_label = Mock()

        app._sync_care_leave_balance()

        app.annual_care_leave_var.set.assert_called_once_with("5")
        app.care_leave_usage_label.configure.assert_called_once_with(
            text="Used 1 · Remaining 4",
            foreground="#315e50",
        )

    def test_past_unworked_weekday_is_highlighted_red_in_year_and_day_list(self):
        missed_day = date.today() - timedelta(days=1)
        while missed_day.weekday() >= 5 or missed_day in austrian_holidays(missed_day.year):
            missed_day -= timedelta(days=1)
        summary = DaySummary(
            worked_minutes=0,
            target_minutes=8 * 60,
            overtime_minutes=0,
            credited_overtime_minutes=0,
        )

        self.assertEqual(
            self.app._year_day_color(missed_day, {}, False, summary),
            "#f6d6d3",
        )
        tags = self.app._day_row(missed_day, summary)[1]
        self.assertIn("missed", tags)

    def test_year_time_editor_values_are_validated_and_saved(self):
        edited_day = date(2026, 1, 2)
        self.app.store.save = Mock()
        self.app._refresh_month = Mock()

        saved = self.app._save_day_time_values(
            edited_day, "08:30", "17:00", "30",
        )

        self.assertTrue(saved)
        self.assertEqual(
            self.app.store.data["records"][edited_day.isoformat()],
            {"start": "08:30", "end": "17:00", "lunch_minutes": 30},
        )
        self.app.store.save.assert_called_once_with()
        self.app._refresh_month.assert_called_once_with()

    def test_today_action_resets_selection_and_scroll_anchor(self):
        self.app._refresh_month = Mock()
        self.app._year_selected_days = {date(2026, 1, 1)}
        self.app._scroll_start = date(2025, 1, 1)
        self.app._scroll_end = date(2025, 12, 31)
        self.app._scroll_anchor = (2025, 1)

        self.app._go_to_today()

        today = date.today()
        self.assertEqual(self.app.selected_day, today)
        self.assertEqual((self.app.year, self.app.month), (today.year, today.month))
        self.assertEqual(self.app._year_selected_days, {today})
        self.assertIsNone(self.app._scroll_anchor)
        self.app._refresh_month.assert_called_once_with()

    def test_year_navigation_does_not_keep_selection_from_previous_year(self):
        selected_day = date(2026, 1, 2)
        self.app.view_mode = "year"
        self.app.selected_day = selected_day
        self.app.year = selected_day.year
        self.app.month = selected_day.month
        self.app._year_selected_days = {selected_day}
        self.app._refresh_month = Mock()

        self.app._navigate_period(1)

        next_year_day = date(2027, 1, 2)
        self.assertEqual(self.app.selected_day, next_year_day)
        self.assertEqual(self.app._year_selected_days, {next_year_day})
        self.app._refresh_month.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
