"""Time tracking calculations, validation, and period overtime allocation."""

from dataclasses import dataclass
from datetime import date, datetime
import math

from collections.abc import Mapping, Sequence

WEEKDAYS = (
    ("Monday", 0),
    ("Tuesday", 1),
    ("Wednesday", 2),
    ("Thursday", 3),
    ("Friday", 4),
    ("Saturday", 5),
    ("Sunday", 6),
)


@dataclass(frozen=True)
class DaySummary:
    worked_minutes: int
    target_minutes: int
    overtime_minutes: int
    credited_overtime_minutes: int
    weighted_work_minutes: int = 0
    difference_minutes: int = 0


@dataclass(frozen=True)
class PeriodSummary:
    days: dict[date, DaySummary]
    overtime_minutes: int
    credited_overtime_minutes: int
    net_difference_minutes: int = 0
    debit_overtime_minutes: int = 0
    account_adjustment_minutes: int = 0


def parse_clock(value: str) -> int:
    """Parse an HH:MM value into minutes after midnight."""
    try:
        parsed = datetime.strptime(value.strip(), "%H:%M")
    except ValueError as exc:
        raise ValueError("Time must use 24-hour HH:MM format.") from exc
    if parsed.strftime("%H:%M") != value.strip():
        raise ValueError("Time must use 24-hour HH:MM format.")
    return parsed.hour * 60 + parsed.minute


def hours_to_minutes(value: str) -> int:
    try:
        hours = float(value.strip().replace(",", "."))
    except ValueError as exc:
        raise ValueError("Enter a number of hours.") from exc
    if not math.isfinite(hours) or hours < 0 or hours > 24:
        raise ValueError("Hours must be between 0 and 24.")
    minutes = round(hours * 60)
    if abs(hours * 60 - minutes) > 1e-8:
        raise ValueError("Hours must be in whole-minute increments.")
    return minutes


def record_worked_minutes(record: dict, default_lunch_minutes: int = 0) -> int:
    start = parse_clock(record["start"])
    end = parse_clock(record["end"])
    if end < start:
        raise ValueError("End time must not be earlier than start time.")
    lunch = record.get("lunch_minutes")
    if lunch is None:
        lunch = default_lunch_minutes
    if not isinstance(lunch, int) or isinstance(lunch, bool) or lunch < 0 or lunch > 24 * 60:
        raise ValueError("Break must be a whole number of minutes.")
    worked = end - start - lunch
    if worked < 0:
        raise ValueError("Break cannot be longer than the time between start and end.")
    return worked


def _factor(value: object, label: str) -> float:
    try:
        factor = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{label} must be a number.") from exc
    if not math.isfinite(factor) or not 0 <= factor <= 10:
        raise ValueError(f"{label} must be between 0 and 10.")
    return factor


def target_minutes_for_day(
    day: date,
    record: Mapping | None,
    default_hours: Mapping[str, float],
    holiday: bool,
    standard_day_minutes: int = 8 * 60,
) -> int:
    day_status = record.get("day_status") if record else None
    if day_status == "excluded":
        return 0
    if day_status in ("vacation", "care_leave", "sick"):
        return standard_day_minutes
    if record and record.get("target_minutes_override") is not None:
        target = record["target_minutes_override"]
        if not isinstance(target, int) or isinstance(target, bool) or not 0 <= target <= 24 * 60:
            raise ValueError("A day-specific target must be whole minutes between 0 and 1440.")
        return target
    if holiday or day.weekday() >= 5:
        return 0
    return round(float(default_hours.get(str(day.weekday()), 0)) * 60)


def _worked_and_weighted_minutes(
    record: Mapping | None,
    default_lunch_minutes: int,
    work_factor: float,
    standard_day_minutes: int,
) -> tuple[int, int]:
    day_status = record.get("day_status") if record else None
    if day_status == "excluded":
        return 0, 0
    if day_status in ("vacation", "care_leave", "sick"):
        return standard_day_minutes, standard_day_minutes
    complete_interval = record and record.get("start") and record.get("end")
    worked = record_worked_minutes(record, default_lunch_minutes) if complete_interval else 0
    return worked, round(worked * work_factor)


def summarize_period(
    entries: Sequence[tuple[date, Mapping | None]],
    default_hours: Mapping[str, float],
    holidays: set[date],
    overtime_factor: float,
    default_lunch_minutes: int,
    negative_overtime_factor: float = 1.0,
    standard_day_minutes: int = 8 * 60,
) -> PeriodSummary:
    """Evaluate one week/month and calculate its signed overtime-account change."""
    default_factor = _factor(overtime_factor, "Overtime factor")
    negative_factor = _factor(negative_overtime_factor, "Negative overtime factor")
    daily_values: dict[date, tuple[int, int, int, float]] = {}
    differences: dict[date, int] = {}
    for day, record in entries:
        work_factor = _factor(record.get("work_factor", 1) if record else 1, "Worked-hours factor")
        day_overtime_factor = _factor(
            record.get("overtime_factor", default_factor) if record else default_factor,
            "Overtime factor",
        )
        worked, weighted_work = _worked_and_weighted_minutes(
            record, default_lunch_minutes, work_factor, standard_day_minutes,
        )
        target = target_minutes_for_day(
            day, record, default_hours, day in holidays, standard_day_minutes,
        )
        difference = weighted_work - target
        daily_values[day] = (worked, weighted_work, target, day_overtime_factor)
        differences[day] = difference

    net_difference = sum(differences.values())
    overtime_minutes = max(0, net_difference)
    allocations = {day: 0 for day in differences}
    remaining = overtime_minutes
    for day in sorted(differences, reverse=True):
        allocations[day] = min(max(0, differences[day]), remaining)
        remaining -= allocations[day]
        if remaining == 0:
            break

    summaries = {}
    for day, (worked, weighted, target, day_factor) in daily_values.items():
        summaries[day] = DaySummary(
            worked_minutes=worked,
            target_minutes=target,
            overtime_minutes=allocations[day],
            credited_overtime_minutes=round(allocations[day] * day_factor),
            weighted_work_minutes=weighted,
            difference_minutes=differences[day],
        )
    credited = sum(summary.credited_overtime_minutes for summary in summaries.values())
    debit = round(-net_difference * negative_factor) if net_difference < 0 else 0
    adjustment = credited if net_difference >= 0 else -debit
    return PeriodSummary(
        summaries,
        overtime_minutes,
        credited,
        net_difference,
        debit,
        adjustment,
    )


def accumulate_month_balances(
    month_adjustments: Mapping[str, int],
    first_month: str,
    last_month: str,
    month_overrides: Mapping[str, Mapping[str, int]],
) -> tuple[dict[str, int], dict[str, int]]:
    """Carry signed period adjustments forward, applying saved month-end edits."""
    year, month = (int(part) for part in first_month.split("-"))
    end_year, end_month = (int(part) for part in last_month.split("-"))
    cursor = date(year, month, 1)
    end = date(end_year, end_month, 1)
    calculated_balances = {}
    final_balances = {}
    balance = 0
    while cursor <= end:
        key = cursor.strftime("%Y-%m")
        calculated = balance + month_adjustments.get(key, 0)
        override = month_overrides.get(key)
        final = override.get("final_minutes", calculated) if override else calculated
        if not isinstance(final, int) or isinstance(final, bool):
            raise ValueError(f"Month-end balance for {key} must be whole minutes.")
        calculated_balances[key] = calculated
        final_balances[key] = final
        balance = final
        cursor = date(cursor.year + (cursor.month == 12), 1 if cursor.month == 12 else cursor.month + 1, 1)
    return calculated_balances, final_balances


def summarize_day(
    day: date,
    record: dict | None,
    default_hours: dict[str, float],
    holiday: bool,
    overtime_factor: float,
    default_lunch_minutes: int = 0,
    target_override_minutes: int | None = None,
    work_factor: float = 1.0,
    day_overtime_factor: float | None = None,
    standard_day_minutes: int = 8 * 60,
) -> DaySummary:
    weighted_factor = _factor(work_factor, "Worked-hours factor")
    worked, weighted = _worked_and_weighted_minutes(
        record, default_lunch_minutes, weighted_factor, standard_day_minutes,
    )
    record_with_override = dict(record or {})
    if target_override_minutes is not None:
        record_with_override["target_minutes_override"] = target_override_minutes
    target = target_minutes_for_day(
        day, record_with_override, default_hours, holiday, standard_day_minutes,
    )
    difference = weighted - target
    day_factor = _factor(
        overtime_factor if day_overtime_factor is None else day_overtime_factor,
        "Overtime factor",
    )
    overtime = max(0, difference)
    return DaySummary(
        worked,
        target,
        overtime,
        round(overtime * day_factor),
        weighted,
        difference,
    )


def format_duration(minutes: int, signed: bool = False) -> str:
    sign = "+" if signed and minutes > 0 else "-" if minutes < 0 else ""
    hours, remainder = divmod(abs(minutes), 60)
    return f"{sign}{hours}:{remainder:02d}"


def vacation_days_used(records: Mapping[str, Mapping], year: int) -> int:
    """Count vacation-marked calendar days in a year."""
    return sum(
        1
        for day_key, record in records.items()
        if date.fromisoformat(day_key).year == year and record.get("day_status") == "vacation"
    )


def care_leave_days_used(records: Mapping[str, Mapping], year: int) -> int:
    """Count care-leave-marked calendar days in a year."""
    return sum(
        1
        for day_key, record in records.items()
        if date.fromisoformat(day_key).year == year and record.get("day_status") == "care_leave"
    )


def parse_duration(value: str) -> int:
    """Parse a signed H:MM duration into minutes."""
    text = value.strip()
    sign = -1 if text.startswith("-") else 1
    if text[:1] in ("+", "-"):
        text = text[1:]
    parts = text.split(":")
    if len(parts) != 2 or not parts[0].isdigit() or not parts[1].isdigit():
        raise ValueError("Enter a duration as H:MM, for example 12:30 or -1:15.")
    hours, minutes = int(parts[0]), int(parts[1])
    if minutes >= 60:
        raise ValueError("The minutes part must be between 00 and 59.")
    return sign * (hours * 60 + minutes)
