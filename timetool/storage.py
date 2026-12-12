"""JSON-backed local settings and day records."""

import json
import math
import os
from datetime import date
from pathlib import Path

from .domain import parse_clock, record_worked_minutes

DEFAULT_DATA = {
    "version": 2,
    "weekly_hours": {
        "0": 8.0,
        "1": 8.0,
        "2": 8.0,
        "3": 8.0,
        "4": 8.0,
        "5": 0.0,
        "6": 0.0,
    },
    "default_lunch_minutes": 30,
    "standard_day_hours": 8.0,
    "overtime_factor": 1.0,
    "negative_overtime_factor": 1.0,
    "use_negative_overtime_factor": False,
    "overtime_period": "week",
    "language": "en",
    "records": {},
    "month_overrides": {},
    "vacation_entitlements": {},
    "care_leave_entitlements": {},
}


def data_path() -> Path:
    app_data = os.environ.get("APPDATA")
    root = Path(app_data) if app_data else Path.home() / ".local" / "share"
    return root / "TimeTool" / "time_data.json"


class JsonStore:
    def __init__(self, path: Path | None = None):
        self.path = path or data_path()
        self.data = self._load()

    def _load(self) -> dict:
        if not self.path.exists():
            return json.loads(json.dumps(DEFAULT_DATA))
        try:
            with self.path.open("r", encoding="utf-8") as file:
                loaded = json.load(file)
        except (OSError, json.JSONDecodeError) as exc:
            raise RuntimeError(f"Could not read time-tracker data at {self.path}: {exc}") from exc
        if not isinstance(loaded, dict) or loaded.get("version") not in (1, 2):
            raise RuntimeError(f"Unsupported or invalid data file: {self.path}")
        data = json.loads(json.dumps(DEFAULT_DATA))
        data.update(loaded)
        data["version"] = 2
        weekly_hours = loaded.get("weekly_hours", {})
        if not isinstance(weekly_hours, dict):
            raise RuntimeError(f"Invalid weekly schedule in data file: {self.path}")
        data["weekly_hours"] = {**DEFAULT_DATA["weekly_hours"], **weekly_hours}
        data["records"] = loaded.get("records", {})
        data["month_overrides"] = loaded.get("month_overrides", {})
        data["vacation_entitlements"] = loaded.get("vacation_entitlements", {})
        data["care_leave_entitlements"] = loaded.get("care_leave_entitlements", {})
        if (
            not isinstance(data["records"], dict)
            or not isinstance(data["month_overrides"], dict)
            or not isinstance(data["vacation_entitlements"], dict)
            or not isinstance(data["care_leave_entitlements"], dict)
        ):
            raise RuntimeError(
                f"Invalid records, month overrides, or leave entitlements in data file: {self.path}"
            )
        if data.get("overtime_period") not in ("week", "month"):
            raise RuntimeError(f"Invalid overtime period in data file: {self.path}")
        if data.get("language") not in ("en", "de"):
            raise RuntimeError(f"Invalid language setting in data file: {self.path}")
        if not isinstance(data.get("use_negative_overtime_factor"), bool):
            raise RuntimeError(f"Invalid negative overtime factor setting in data file: {self.path}")
        self._validate_data(data)
        return data

    def _validate_data(self, data: dict) -> None:
        for weekday, hours in data["weekly_hours"].items():
            try:
                value = float(hours)
            except (TypeError, ValueError) as exc:
                raise RuntimeError(f"Invalid scheduled hours for weekday {weekday}.") from exc
            if weekday not in {str(n) for n in range(7)} or not math.isfinite(value) or not 0 <= value <= 24:
                raise RuntimeError(f"Invalid scheduled hours for weekday {weekday}.")
            data["weekly_hours"][weekday] = value
        for key in ("default_lunch_minutes",):
            value = data[key]
            if not isinstance(value, int) or isinstance(value, bool) or not 0 <= value <= 1440:
                raise RuntimeError(f"Invalid {key} in data file: {self.path}")
        try:
            standard_day_hours = float(data["standard_day_hours"])
        except (TypeError, ValueError) as exc:
            raise RuntimeError("Invalid standard day hours in data file.") from exc
        if (
            not math.isfinite(standard_day_hours)
            or not 0 <= standard_day_hours <= 24
            or abs(standard_day_hours * 60 - round(standard_day_hours * 60)) > 1e-8
        ):
            raise RuntimeError("Standard day hours must be between 0 and 24 in whole-minute increments.")
        data["standard_day_hours"] = standard_day_hours
        self._validate_factor(data["overtime_factor"], "Default overtime factor")
        self._validate_factor(data["negative_overtime_factor"], "Negative overtime factor")
        for day_key, record in data["records"].items():
            if not isinstance(record, dict):
                raise RuntimeError(f"Invalid day record for {day_key}.")
            if record.get("day_status") not in (None, "excluded", "vacation", "care_leave", "sick"):
                raise RuntimeError(f"Invalid day status for {day_key}.")
            try:
                if date.fromisoformat(day_key).isoformat() != day_key:
                    raise ValueError
            except (TypeError, ValueError) as exc:
                raise RuntimeError(f"Invalid date key in day records: {day_key}") from exc
            start, end = record.get("start"), record.get("end")
            if any(value is not None and not isinstance(value, str) for value in (start, end)):
                raise RuntimeError(f"Invalid start/end time for {day_key}.")
            lunch = record.get("lunch_minutes")
            if lunch is not None and (
                not isinstance(lunch, int) or isinstance(lunch, bool) or not 0 <= lunch <= 1440
            ):
                raise RuntimeError(f"Invalid break duration for {day_key}.")
            target = record.get("target_minutes_override")
            if target is not None and (
                not isinstance(target, int) or isinstance(target, bool) or not 0 <= target <= 1440
            ):
                raise RuntimeError(f"Invalid target override for {day_key}.")
            if "work_factor" in record:
                self._validate_factor(record["work_factor"], f"Worked-hours factor for {day_key}")
            if "overtime_factor" in record:
                self._validate_factor(record["overtime_factor"], f"Overtime factor for {day_key}")
            if start or end:
                try:
                    if start:
                        parse_clock(start)
                    if end:
                        parse_clock(end)
                    if start and end:
                        record_worked_minutes(record, data["default_lunch_minutes"])
                except (KeyError, ValueError) as exc:
                    raise RuntimeError(f"Invalid working-time entry for {day_key}: {exc}") from exc
        for month_key, override in data["month_overrides"].items():
            try:
                year, month = (int(part) for part in month_key.split("-"))
                if len(month_key) != 7 or not 1 <= month <= 12 or year < 1:
                    raise ValueError
            except (AttributeError, ValueError) as exc:
                raise RuntimeError(f"Invalid month override key: {month_key}") from exc
            if not isinstance(override, dict) or not isinstance(override.get("final_minutes"), int) or isinstance(
                override.get("final_minutes"), bool
            ):
                raise RuntimeError(f"Invalid month-end override for {month_key}.")
            if not isinstance(override.get("calculated_minutes"), int) or isinstance(
                override.get("calculated_minutes"), bool
            ):
                raise RuntimeError(f"Invalid calculated month balance for {month_key}.")
        for year_key, entitlement in data["vacation_entitlements"].items():
            try:
                year = int(year_key)
                if len(year_key) != 4 or year < 1:
                    raise ValueError
            except (TypeError, ValueError) as exc:
                raise RuntimeError(f"Invalid vacation entitlement year: {year_key}") from exc
            if not isinstance(entitlement, dict):
                raise RuntimeError(f"Invalid vacation entitlement for {year_key}.")
            for key in ("annual_days", "carryover_days"):
                value = entitlement.get(key)
                if not isinstance(value, int) or isinstance(value, bool) or value < 0:
                    raise RuntimeError(f"Invalid {key} for vacation entitlement {year_key}.")
        for year_key, entitlement in data["care_leave_entitlements"].items():
            try:
                year = int(year_key)
                if len(year_key) != 4 or year < 1:
                    raise ValueError
            except (TypeError, ValueError) as exc:
                raise RuntimeError(f"Invalid care-leave entitlement year: {year_key}") from exc
            if not isinstance(entitlement, dict):
                raise RuntimeError(f"Invalid care-leave entitlement for {year_key}.")
            value = entitlement.get("annual_days")
            if not isinstance(value, int) or isinstance(value, bool) or value < 0:
                raise RuntimeError(f"Invalid annual_days for care-leave entitlement {year_key}.")

    def _validate_factor(self, value: object, label: str) -> None:
        try:
            factor = float(value)
        except (TypeError, ValueError) as exc:
            raise RuntimeError(f"{label} must be a number.") from exc
        if not math.isfinite(factor) or not 0 <= factor <= 10:
            raise RuntimeError(f"{label} must be between 0 and 10.")

    def save(self) -> None:
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temporary = self.path.with_suffix(".tmp")
            with temporary.open("w", encoding="utf-8") as file:
                json.dump(self.data, file, indent=2, ensure_ascii=False)
                file.write("\n")
            temporary.replace(self.path)
        except OSError as exc:
            raise RuntimeError(f"Could not save time-tracker data at {self.path}: {exc}") from exc
