import unittest
from datetime import date, timedelta

from timetool.domain import (
    accumulate_month_balances,
    care_leave_days_used,
    format_duration,
    hours_to_minutes,
    parse_duration,
    summarize_day,
    summarize_period,
    vacation_days_used,
)
from timetool.holidays import austrian_holidays, easter_sunday


class TimeCalculationTests(unittest.TestCase):
    def test_overtime_uses_weekday_target_and_factor(self):
        summary = summarize_day(
            date(2026, 12, 7),
            {"start": "08:00", "end": "17:00", "lunch_minutes": 60},
            {"0": 7.0},
            holiday=False,
            overtime_factor=1.5,
        )
        self.assertEqual(summary.worked_minutes, 480)
        self.assertEqual(summary.target_minutes, 420)
        self.assertEqual(summary.overtime_minutes, 60)
        self.assertEqual(summary.credited_overtime_minutes, 90)

    def test_weekends_and_holidays_have_zero_target(self):
        record = {"start": "09:00", "end": "12:00", "lunch_minutes": 0}
        weekend = summarize_day(date(2026, 12, 6), record, {"6": 8}, False, 1)
        holiday = summarize_day(date(2026, 12, 25), record, {"4": 8}, True, 1)
        self.assertEqual(weekend.target_minutes, 0)
        self.assertEqual(weekend.overtime_minutes, 180)
        self.assertEqual(holiday.target_minutes, 0)
        self.assertEqual(holiday.overtime_minutes, 180)

    def test_blank_day_break_uses_default_lunch(self):
        summary = summarize_day(
            date(2026, 12, 7),
            {"start": "08:00", "end": "17:00", "lunch_minutes": None},
            {"0": 8.0},
            holiday=False,
            overtime_factor=1.0,
            default_lunch_minutes=60,
        )
        self.assertEqual(summary.worked_minutes, 480)
        self.assertEqual(summary.overtime_minutes, 0)

    def test_partial_time_entry_is_incomplete_until_both_cells_are_entered(self):
        day = date(2026, 12, 7)
        summary = summarize_period(
            [(day, {"start": "08:00"})],
            {"0": 8},
            set(),
            1.0,
            30,
        )
        self.assertEqual(summary.days[day].worked_minutes, 0)
        self.assertEqual(summary.days[day].target_minutes, 8 * 60)

    def test_austrian_movable_holidays(self):
        holidays = austrian_holidays(2026)
        self.assertEqual(easter_sunday(2026), date(2026, 4, 5))
        self.assertEqual(holidays[date(2026, 4, 6)], "Easter Monday")
        self.assertEqual(holidays[date(2026, 5, 14)], "Ascension Day")
        self.assertEqual(holidays[date(2026, 6, 4)], "Corpus Christi")
        self.assertEqual(austrian_holidays(2026, "de")[date(2026, 12, 8)], "Mariä Empfängnis")

    def test_duration_and_hour_validation(self):
        self.assertEqual(format_duration(95), "1:35")
        self.assertEqual(hours_to_minutes("6,5"), 390)
        self.assertEqual(parse_duration("+12:30"), 750)
        self.assertEqual(parse_duration("-1:15"), -75)
        with self.assertRaises(ValueError):
            hours_to_minutes("25")
        with self.assertRaises(ValueError):
            parse_duration("2:60")

    def test_week_surplus_and_deficit_offset_inside_the_week(self):
        days = [date(2026, 12, day) for day in range(7, 14)]
        hours = [6, 10, 8, 8, 8, 0, 0]
        entries = [
            (day, {"start": "08:00", "end": f"{8 + worked:02d}:00", "lunch_minutes": 0}
             if worked else None)
            for day, worked in zip(days, hours)
        ]
        result = summarize_period(entries, {str(i): 8 for i in range(5)}, set(), 1.5, 0)
        self.assertEqual(result.overtime_minutes, 0)
        self.assertEqual(result.credited_overtime_minutes, 0)

    def test_negative_period_balance_is_debited_with_negative_factor(self):
        days = [date(2026, 12, day) for day in range(7, 14)]
        hours = [8, 6, 8, 8, 8, 0, 0]
        entries = [
            (day, {"start": "08:00", "end": f"{8 + worked:02d}:00", "lunch_minutes": 0}
             if worked else None)
            for day, worked in zip(days, hours)
        ]
        fixed_factor = summarize_period(
            entries, {str(i): 8 for i in range(5)}, set(), 1.5, 0,
        )
        result = summarize_period(
            entries, {str(i): 8 for i in range(5)}, set(), 1.5, 0,
            negative_overtime_factor=1.5,
        )
        self.assertEqual(fixed_factor.account_adjustment_minutes, -120)
        self.assertEqual(result.net_difference_minutes, -120)
        self.assertEqual(result.overtime_minutes, 0)
        self.assertEqual(result.debit_overtime_minutes, 180)
        self.assertEqual(result.account_adjustment_minutes, -180)

    def test_weekly_overtime_and_day_specific_factors(self):
        days = [date(2026, 12, day) for day in range(7, 14)]
        worked_hours = [10, 10, 10, 10, 10, 0, 8]
        entries = []
        for day, worked in zip(days, worked_hours):
            record = None
            if worked:
                end_hour = 8 + worked
                record = {
                    "start": "08:00",
                    "end": f"{end_hour:02d}:00",
                    "lunch_minutes": 0,
                }
            if day.weekday() == 6:
                record = {
                    "start": "08:00",
                    "end": "16:00",
                    "lunch_minutes": 0,
                    "work_factor": 1.5,
                    "overtime_factor": 2.0,
                }
            entries.append((day, record))
        result = summarize_period(entries, {str(i): 8 for i in range(5)}, set(), 1.5, 0)
        self.assertEqual(result.overtime_minutes, 22 * 60)
        self.assertEqual(result.days[date(2026, 12, 13)].weighted_work_minutes, 12 * 60)
        self.assertEqual(result.days[date(2026, 12, 13)].credited_overtime_minutes, 24 * 60)

    def test_negative_week_deficit_reduces_prior_overtime_balance(self):
        period_adjustments = []
        for monday, hours_per_day in ((date(2026, 12, 7), 10), (date(2026, 12, 14), 6)):
            entries = []
            for offset in range(7):
                day = monday + timedelta(days=offset)
                record = None
                if day.weekday() < 5:
                    record = {
                        "start": "08:00",
                        "end": f"{8 + hours_per_day:02d}:00",
                        "lunch_minutes": 0,
                    }
                entries.append((day, record))
            summary = summarize_period(entries, {str(i): 8 for i in range(5)}, set(), 1.5, 0)
            period_adjustments.append(summary.account_adjustment_minutes)

        calculated, final = accumulate_month_balances(
            {"2026-12": sum(period_adjustments)}, "2026-12", "2026-12", {},
        )
        self.assertEqual(period_adjustments, [15 * 60, -10 * 60])
        self.assertEqual(calculated["2026-12"], 5 * 60)
        self.assertEqual(final["2026-12"], 5 * 60)

    def test_day_target_can_override_holiday_default(self):
        day = date(2026, 12, 25)
        result = summarize_period(
            [(day, {"start": "08:00", "end": "12:00", "lunch_minutes": 0,
                    "target_minutes_override": 120})],
            {"4": 8},
            {day},
            1.0,
            0,
        )
        self.assertEqual(result.days[day].target_minutes, 120)
        self.assertEqual(result.overtime_minutes, 120)

    def test_vacation_counts_as_a_neutral_standard_day_and_excluded_day_counts_as_zero(self):
        day = date(2026, 12, 8)
        vacation = summarize_day(
            day, {"day_status": "vacation"}, {"1": 6}, False, 1.0,
            standard_day_minutes=8 * 60,
        )
        excluded = summarize_day(
            day,
            {"day_status": "excluded", "start": "08:00", "end": "18:00"},
            {"1": 8},
            False,
            1.0,
        )
        self.assertEqual(vacation.worked_minutes, 8 * 60)
        self.assertEqual(vacation.target_minutes, 8 * 60)
        self.assertEqual(vacation.difference_minutes, 0)
        self.assertEqual(excluded.worked_minutes, 0)
        self.assertEqual(excluded.target_minutes, 0)
        self.assertEqual(excluded.difference_minutes, 0)

    def test_sick_leave_counts_as_a_standard_day_of_work_and_target(self):
        sick_day = date(2026, 12, 8)
        summary = summarize_day(
            sick_day,
            {"day_status": "sick"},
            {"1": 6},
            False,
            1.0,
            standard_day_minutes=7 * 60 + 30,
        )

        self.assertEqual(summary.worked_minutes, 7 * 60 + 30)
        self.assertEqual(summary.target_minutes, 7 * 60 + 30)
        self.assertEqual(summary.difference_minutes, 0)

    def test_care_leave_counts_as_a_standard_day_and_tracks_usage_by_year(self):
        care_leave_day = date(2026, 12, 8)
        summary = summarize_day(
            care_leave_day,
            {"day_status": "care_leave"},
            {"1": 6},
            False,
            1.0,
            standard_day_minutes=7 * 60 + 30,
        )
        records = {
            "2026-12-08": {"day_status": "care_leave"},
            "2027-01-01": {"day_status": "care_leave"},
            "2026-12-09": {"day_status": "vacation"},
        }

        self.assertEqual(summary.worked_minutes, 7 * 60 + 30)
        self.assertEqual(summary.target_minutes, 7 * 60 + 30)
        self.assertEqual(summary.difference_minutes, 0)
        self.assertEqual(care_leave_days_used(records, 2026), 1)

    def test_vacation_days_used_counts_only_marked_days_in_requested_year(self):
        records = {
            "2026-01-02": {"day_status": "vacation"},
            "2026-12-31": {"day_status": "vacation"},
            "2027-01-01": {"day_status": "vacation"},
            "2026-01-03": {"day_status": "excluded"},
        }
        self.assertEqual(vacation_days_used(records, 2026), 2)

    def test_manual_balance_replaces_calculated_balance_and_carries_forward(self):
        calculated, final = accumulate_month_balances(
            {"2026-09": 60, "2026-11": 120},
            "2026-09",
            "2026-11",
            {"2026-10": {"final_minutes": 500, "calculated_minutes": 60}},
        )
        self.assertEqual(calculated, {"2026-09": 60, "2026-10": 60, "2026-11": 620})
        self.assertEqual(final, {"2026-09": 60, "2026-10": 500, "2026-11": 620})

    def test_negative_period_adjustment_can_put_account_below_zero(self):
        calculated, final = accumulate_month_balances(
            {"2026-09": 60, "2026-10": -90},
            "2026-09",
            "2026-10",
            {},
        )
        self.assertEqual(calculated["2026-10"], -30)
        self.assertEqual(final["2026-10"], -30)


if __name__ == "__main__":
    unittest.main()
