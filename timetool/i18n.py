"""English and German interface strings."""

STRINGS = {
    "en": {
        "window_title": "TimeTool | Work time",
        "tagline": "Your work hours, clearly in balance",
        "open_file": "Open file…",
        "save": "Save",
        "cancel": "Cancel",
        "save_as": "Save as…",
        "time_log": "Time log",
        "defaults_tab": "Defaults & overtime",
        "previous": "‹ Previous",
        "next": "Next ›",
        "today": "Today",
        "view_week": "Week",
        "view_month": "Month",
        "view_year": "Year",
        "week_title": "Week {week} · {start}–{end}",
        "year_title": "{year}",
        "date": "Date (DD-MM-YYYY)",
        "weekday": "Weekday",
        "day_type": "Day type",
        "start": "Start",
        "end": "End",
        "break": "Break",
        "worked": "Worked",
        "target": "Target",
        "work_factor": "Hours ×",
        "overtime_factor": "OT ×",
        "difference": "Period diff",
        "overtime": "OT share",
        "credited": "OT credited",
        "edit_instructions": (
            "Click an editable cell to change it (Enter saves, Esc cancels). "
            "Ctrl/Shift select days; Ctrl+A selects all. "
            "Ctrl-click cells in one editable column, then press Enter to apply one value to all."
        ),
        "this_month": "This month · Worked {worked} · Weighted {weighted} · Target {target}",
        "period_totals": "{period} · Worked {worked} · Weighted {weighted} · Target {target}",
        "year_day_summary": (
            "{date} · {status}   |   Worked {worked} · Target {target}"
            " · Difference {difference} · OT {overtime}"
        ),
        "year_instructions": (
            "Click a day to select it; Ctrl-click to select multiple days. "
            "Double-click to open that date in Month view. Edit times below; "
            "right-click for day status actions."
        ),
        "edit_work_times": "Edit work times…",
        "legend_entry": "Entry",
        "legend_vacation": "Vacation",
        "legend_care_leave": "Care leave",
        "legend_sick": "Sick leave",
        "legend_missed": "Missed workday",
        "legend_holiday": "Public holiday",
        "legend_weekend": "Weekend",
        "legend_excluded": "Excluded",
        "accumulated": "Accumulated overtime {value}",
        "edit_month": "Edit month balance…",
        "edited": "Edited ⓘ",
        "reset_edit": "Reset edit",
        "clear_day": "Clear selected day(s)",
        "expected_hours": "Expected hours by weekday",
        "weekend_note": "No default target on weekends",
        "default_lunch": "Default lunch break (minutes)",
        "standard_day": "Standard day (hours)",
        "default_factor": "Default positive overtime factor",
        "negative_factor": "Negative-hours factor",
        "negative_factor_toggle": "Use a separate factor for period deficits (otherwise always 1.0)",
        "period": "Overtime evaluation period",
        "language": "Language",
        "english": "English",
        "german": "Deutsch",
        "calendar_week": "Calendar week (Monday–Sunday)",
        "calendar_month": "Calendar month",
        "save_defaults": "Save defaults",
        "settings_help": (
            "Hours count as: per-day multiplier applied before comparing work with targets. "
            "Positive overtime is credited using each day's OT factor (or the default). "
            "A net period deficit is deducted from the account using the negative-hours factor, "
            "or 1.0 when the separate-factor option is off. Open periods are provisional until they close. "
            "Deficits can take the account below zero. "
            "Shortfall and extra hours offset each other inside a calendar period. "
            "Nationwide Austrian holidays and weekends have no default target, but a day "
            "target can be set manually. Days can be excluded or marked as vacation, care leave, or sick leave; "
            "both count as the configured standard-day hours."
        ),
        "account_tab": "Account flow",
        "account_title": "How each evaluation period changes your overtime account",
        "account_intro": (
            "Daily differences build the running period total. At period close, positive overtime "
            "is credited after the applicable day factors; a net deficit is multiplied by the "
            "negative-hours factor (or 1.0) and deducted. Open periods are provisional until they close. "
            "The account may go below zero."
        ),
        "ledger_period": "Date / period",
        "ledger_target": "Target",
        "ledger_work": "Weighted work",
        "ledger_delta": "Day Δ",
        "ledger_running": "Period total",
        "ledger_share": "OT share",
        "ledger_factor": "Factor",
        "ledger_effect": "Account change",
        "ledger_balance": "Account balance",
        "account_opening": "Opening account balance",
        "vacation_balance_title": "Vacation days",
        "vacation_year": "Year {year}",
        "annual_vacation": "Annual entitlement",
        "vacation_carryover": "Carried over",
        "vacation_used_remaining": "Used {used} · Remaining {remaining}",
        "save_vacation": "Save vacation days",
        "vacation_saved": "Vacation days saved",
        "vacation_saved_message": "Vacation entitlement and carryover have been saved.",
        "vacation_save_error": "Could not save vacation days",
        "care_leave_balance_title": "Care-leave days",
        "annual_care_leave": "Annual entitlement",
        "save_care_leave": "Save care-leave days",
        "care_leave_saved": "Care-leave days saved",
        "care_leave_saved_message": "Care-leave entitlement has been saved.",
        "care_leave_save_error": "Could not save care-leave days",
        "period_close": "Period settled: {period}",
        "manual_adjustment": "Manual month-end adjustment",
        "pending_close": "Not included in this month's balance; settles on {date}",
        "account_month_status": "Opening {opening} · Closing {closing}",
        "week_period": "Week {week} · {start}–{end}",
        "month_period": "{month} {year}",
        "factor_daily": "day factors",
        "factor_value": "{value}×",
        "factor_negative": "negative ×{value}",
        "factor_neutral": "—",
        "provisional": "Provisional {value}",
        "exclude_day": "Do not count selected days",
        "mark_vacation": "Mark selected days as vacation",
        "mark_care_leave": "Mark selected days as care leave",
        "mark_sick": "Mark selected days as sick leave",
        "count_day": "Count selected days normally",
        "cells_selected": "{count} cells selected in {column}. Press Enter to apply one value to all.",
        "batch_edit_title": "Set selected cells",
        "batch_edit_prompt": "Enter the value for {count} selected {column} cells:",
        "batch_edit_error": "Could not update selected cells",
        "status_save_error": "Could not update selected days",
        "excluded": "Does not count",
        "vacation": "Vacation",
        "care_leave": "Care leave",
        "sick": "Sick leave",
        "vacation_holiday": "Vacation · {holiday}",
        "care_leave_holiday": "Care leave · {holiday}",
        "incomplete": "Incomplete",
        "workday": "Workday",
        "weekend": "Weekend",
        "duration_target": "Target for {date} (hours or H:MM, 0 means no target):",
        "save_value_error": "Could not save value",
        "save_error": "Could not save",
        "defaults_saved": "Defaults saved",
        "defaults_saved_message": "Your defaults have been saved.",
        "save_defaults_error": "Could not save defaults",
        "edit_overtime_title": "Edit accumulated overtime",
        "edit_overtime_prompt": "Enter the final accumulated overtime as H:MM. Negative balances are allowed.",
        "edit_overtime_error": "Could not edit month balance",
        "edit_info_title": "Manual month-balance edit",
        "calculated_when_edited": "Calculated overtime when edited: {value}",
        "edited_balance": "Edited accumulated balance: {value}",
        "reset_error": "Could not reset month edit",
        "open_data_title": "Open TimeTool data",
        "json_files": "TimeTool JSON files",
        "all_files": "All files",
        "open_error": "Could not open file",
        "save_data_title": "Save TimeTool data as",
        "save_file_error": "Could not save file",
        "data_file": "Data file: {path}",
        "startup_error": "TimeTool could not start",
        "tooltip_date": "Calendar date, shown as day-month-year.",
        "tooltip_weekday": "Day of the week for this date.",
        "tooltip_day_type": "Shows whether the date is a workday, weekend, or Austrian nationwide holiday.",
        "tooltip_start": "Start time in 24-hour HH:MM format. Click to edit.",
        "tooltip_end": "End time in 24-hour HH:MM format. Click to edit.",
        "tooltip_break": "Break duration in whole minutes; blank uses the default. Click to edit.",
        "tooltip_worked": "Time between start and end minus the break. Incomplete until both times are entered.",
        "tooltip_target": "Expected hours for this date. Click to override; clear the value to use the weekday default.",
        "tooltip_work_factor": "Multiplier applied to this day's worked time before period overtime is calculated.",
        "tooltip_overtime_factor": "Multiplier applied to this day's overtime share; blank uses the default factor.",
        "tooltip_difference": "This day's weighted worked time minus its target. The whole period is netted for overtime.",
        "tooltip_overtime": "This date's share of the net overtime for its week or month, before its overtime factor.",
        "tooltip_credited": "Overtime share after applying the date's overtime factor.",
        "weekday_names": "Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday",
        "weekday_short": "M|T|W|T|F|S|S",
        "month_names": "January|February|March|April|May|June|July|August|September|October|November|December",
    },
    "de": {
        "window_title": "TimeTool | Arbeitszeit",
        "tagline": "Arbeitszeit einfach im Blick",
        "open_file": "Datei öffnen…",
        "save": "Speichern",
        "cancel": "Abbrechen",
        "save_as": "Speichern unter…",
        "time_log": "Zeiterfassung",
        "defaults_tab": "Vorgaben & Überstunden",
        "previous": "‹ Zurück",
        "next": "Weiter ›",
        "view_week": "Woche",
        "view_month": "Monat",
        "view_year": "Jahr",
        "today": "Heute",
        "week_title": "KW {week} · {start}–{end}",
        "year_title": "{year}",
        "date": "Datum (TT-MM-JJJJ)",
        "weekday": "Wochentag",
        "day_type": "Tagestyp",
        "start": "Beginn",
        "end": "Ende",
        "break": "Pause",
        "worked": "Gearbeitet",
        "target": "Soll",
        "work_factor": "Arbeitsfaktor",
        "overtime_factor": "ÜS-Faktor",
        "difference": "Perioden-Diff.",
        "overtime": "ÜS-Anteil",
        "credited": "Angerechnete ÜS",
        "edit_instructions": (
            "Bearbeitbare Zelle anklicken (Eingabe speichert, Esc bricht ab). "
            "Tage mit Strg/Umschalt markieren; Strg+A markiert alle. "
            "Mit Strg Zellen derselben Spalte markieren und Eingabe drücken, um überall denselben Wert einzutragen."
        ),
        "this_month": "Dieser Monat · Gearbeitet {worked} · Gewichtet {weighted} · Soll {target}",
        "period_totals": "{period} · Gearbeitet {worked} · Gewichtet {weighted} · Soll {target}",
        "year_day_summary": (
            "{date} · {status}   |   Gearbeitet {worked} · Soll {target}"
            " · Differenz {difference} · ÜS {overtime}"
        ),
        "year_instructions": (
            "Klick markiert einen Tag; Strg-Klick markiert mehrere Tage. "
            "Doppelklick öffnet das Datum in der Monatsansicht. Zeiten unten bearbeiten; "
            "Rechtsklick zeigt Tagesstatus-Aktionen."
        ),
        "edit_work_times": "Arbeitszeiten bearbeiten…",
        "legend_entry": "Eintrag",
        "legend_vacation": "Urlaub",
        "legend_care_leave": "Pflegeurlaub",
        "legend_sick": "Krankenstand",
        "legend_missed": "Versäumter Arbeitstag",
        "legend_holiday": "Feiertag",
        "legend_weekend": "Wochenende",
        "legend_excluded": "Ausgeschlossen",
        "accumulated": "Gesammelte Überstunden {value}",
        "edit_month": "Monatsstand bearbeiten…",
        "edited": "Bearbeitet ⓘ",
        "reset_edit": "Änderung zurücksetzen",
        "clear_day": "Ausgewählte Tage leeren",
        "expected_hours": "Geplante Stunden pro Wochentag",
        "weekend_note": "Am Wochenende kein Standard-Soll",
        "default_lunch": "Standard-Pausendauer (Minuten)",
        "standard_day": "Standardtag (Stunden)",
        "default_factor": "ÜS-Faktor für Plusstunden",
        "negative_factor": "ÜS-Faktor für Minusstunden",
        "negative_factor_toggle": "Eigenen Faktor für Minusstunden verwenden (sonst immer 1,0)",
        "period": "Abrechnungszeitraum für Überstunden",
        "language": "Sprache",
        "english": "English",
        "german": "Deutsch",
        "calendar_week": "Kalenderwoche (Montag–Sonntag)",
        "calendar_month": "Kalendermonat",
        "save_defaults": "Vorgaben speichern",
        "settings_help": (
            "Arbeitsfaktor: Tagesmultiplikator vor dem Vergleich mit dem Soll. "
            "Plusstunden werden mit dem Tages-ÜS-Faktor (oder dem Standard) gutgeschrieben. "
            "Ein negatives Periodenergebnis wird mit dem Minusstundenfaktor vom Konto abgezogen; "
            "ist die Option deaktiviert, gilt dafür immer Faktor 1,0. Das Konto kann ins Minus fallen. "
            "Offene Zeiträume sind bis zum Abschluss vorläufig. Minder- und Mehrstunden gleichen "
            "sich innerhalb eines Zeitraums aus. "
            "Wochenenden und österreichweite Feiertage haben standardmäßig kein Soll; "
            "ein Tagessoll kann manuell gesetzt werden. Tage lassen sich ausschließen oder als Urlaub, "
            "Pflegeurlaub oder Krankenstand markieren; diese zählen mit den eingestellten Standardstunden."
        ),
        "account_tab": "ÜS-Kontoverlauf",
        "account_title": "So verändert jeder Zeitraum dein Überstundenkonto",
        "account_intro": (
            "Die Tagesabweichungen summieren sich zum laufenden Zeitraumsergebnis. "
            "Beim Abschluss werden Plusstunden mit den jeweiligen Tagesfaktoren gutgeschrieben; "
            "ein negatives Ergebnis wird mit dem Minusstundenfaktor (oder 1,0) multipliziert "
            "und abgezogen. Offene Zeiträume sind bis zum Abschluss vorläufig. Das Konto kann ins Minus fallen."
        ),
        "ledger_period": "Datum / Abschluss",
        "ledger_target": "Soll",
        "ledger_work": "Gewichtete Arbeit",
        "ledger_delta": "Tages-Δ",
        "ledger_running": "Zeitraum gesamt",
        "ledger_share": "ÜS-Anteil",
        "ledger_factor": "Faktor",
        "ledger_effect": "Kontoänderung",
        "ledger_balance": "Kontostand",
        "account_opening": "Anfangsstand",
        "vacation_balance_title": "Urlaubstage",
        "vacation_year": "Jahr {year}",
        "annual_vacation": "Jahresurlaub",
        "vacation_carryover": "Übertrag aus Vorjahr",
        "vacation_used_remaining": "Verbraucht {used} · Verbleibend {remaining}",
        "save_vacation": "Urlaub speichern",
        "vacation_saved": "Urlaubstage gespeichert",
        "vacation_saved_message": "Jahresurlaub und Vorjahresübertrag wurden gespeichert.",
        "vacation_save_error": "Urlaubstage konnten nicht gespeichert werden",
        "care_leave_balance_title": "Pflegeurlaubstage",
        "annual_care_leave": "Jahresanspruch",
        "save_care_leave": "Pflegeurlaub speichern",
        "care_leave_saved": "Pflegeurlaub gespeichert",
        "care_leave_saved_message": "Der Pflegeurlaubsanspruch wurde gespeichert.",
        "care_leave_save_error": "Pflegeurlaub konnte nicht gespeichert werden",
        "period_close": "Abschluss: {period}",
        "manual_adjustment": "Manuelle Monatskorrektur",
        "pending_close": "Noch nicht in diesem Monat verbucht; Abschluss am {date}",
        "account_month_status": "Start {opening} · Ende {closing}",
        "week_period": "KW {week} · {start}–{end}",
        "month_period": "{month} {year}",
        "factor_daily": "Tagesfaktoren",
        "factor_value": "{value}×",
        "factor_negative": "Minus ×{value}",
        "factor_neutral": "—",
        "provisional": "Vorläufig {value}",
        "exclude_day": "Ausgewählte Tage nicht mitzählen",
        "mark_vacation": "Ausgewählte Tage als Urlaub markieren",
        "mark_care_leave": "Ausgewählte Tage als Pflegeurlaub markieren",
        "mark_sick": "Ausgewählte Tage als Krankenstand markieren",
        "count_day": "Ausgewählte Tage normal zählen",
        "cells_selected": "{count} Zellen in „{column}“ markiert. Eingabe übernimmt denselben Wert für alle.",
        "batch_edit_title": "Markierte Zellen bearbeiten",
        "batch_edit_prompt": "Wert für {count} markierte Zellen in „{column}“ eingeben:",
        "batch_edit_error": "Markierte Zellen konnten nicht aktualisiert werden",
        "status_save_error": "Ausgewählte Tage konnten nicht aktualisiert werden",
        "excluded": "Nicht mitzählen",
        "vacation": "Urlaub",
        "care_leave": "Pflegeurlaub",
        "sick": "Krankenstand",
        "vacation_holiday": "Urlaub · {holiday}",
        "care_leave_holiday": "Pflegeurlaub · {holiday}",
        "incomplete": "Unvollständig",
        "workday": "Arbeitstag",
        "weekend": "Wochenende",
        "duration_target": "Sollstunden für {date} (Stunden oder H:MM, 0 = kein Soll):",
        "save_value_error": "Wert konnte nicht gespeichert werden",
        "save_error": "Speichern fehlgeschlagen",
        "defaults_saved": "Vorgaben gespeichert",
        "defaults_saved_message": "Die Vorgaben wurden gespeichert.",
        "save_defaults_error": "Vorgaben konnten nicht gespeichert werden",
        "edit_overtime_title": "Gesammelte Überstunden bearbeiten",
        "edit_overtime_prompt": "Endstand als H:MM eingeben. Negative Stände sind möglich.",
        "edit_overtime_error": "Monatsstand konnte nicht bearbeitet werden",
        "edit_info_title": "Manuelle Änderung des Monatsstands",
        "calculated_when_edited": "Berechnete Überstunden zum Zeitpunkt der Änderung: {value}",
        "edited_balance": "Geänderter Überstundenstand: {value}",
        "reset_error": "Monatsänderung konnte nicht zurückgesetzt werden",
        "open_data_title": "TimeTool-Datei öffnen",
        "json_files": "TimeTool-JSON-Dateien",
        "all_files": "Alle Dateien",
        "open_error": "Datei konnte nicht geöffnet werden",
        "save_data_title": "TimeTool-Datei speichern unter",
        "save_file_error": "Datei konnte nicht gespeichert werden",
        "data_file": "Datendatei: {path}",
        "startup_error": "TimeTool konnte nicht gestartet werden",
        "tooltip_date": "Kalenderdatum im Format Tag-Monat-Jahr.",
        "tooltip_weekday": "Wochentag dieses Datums.",
        "tooltip_day_type": "Zeigt Arbeitstag, Wochenende oder österreichweiten Feiertag an.",
        "tooltip_start": "Beginn im 24-Stunden-Format HH:MM. Zum Bearbeiten klicken.",
        "tooltip_end": "Ende im 24-Stunden-Format HH:MM. Zum Bearbeiten klicken.",
        "tooltip_break": "Pausendauer in ganzen Minuten; leer verwendet den Standard. Zum Bearbeiten klicken.",
        "tooltip_worked": "Zeit zwischen Beginn und Ende abzüglich Pause. Unvollständig, bis beide Zeiten eingetragen sind.",
        "tooltip_target": "Sollstunden für diesen Tag. Klicken zum Überschreiben; leeren stellt den Wochentagswert wieder her.",
        "tooltip_work_factor": "Multiplikator für die Arbeitszeit dieses Tages vor der Überstundenberechnung.",
        "tooltip_overtime_factor": "Multiplikator für den Überstundenanteil dieses Tages; leer verwendet den Standardfaktor.",
        "tooltip_difference": "Gewichtete Arbeitszeit dieses Tages minus Soll. Für Überstunden wird der ganze Zeitraum verrechnet.",
        "tooltip_overtime": "Anteil dieses Tages an den Netto-Überstunden der Woche/des Monats, vor dem Überstundenfaktor.",
        "tooltip_credited": "Überstundenanteil nach Anwendung des Tagesfaktors.",
        "weekday_names": "Montag|Dienstag|Mittwoch|Donnerstag|Freitag|Samstag|Sonntag",
        "weekday_short": "Mo|Di|Mi|Do|Fr|Sa|So",
        "month_names": "Jänner|Februar|März|April|Mai|Juni|Juli|August|September|Oktober|November|Dezember",
    },
}

ERROR_TRANSLATIONS = {
    "Time must use 24-hour HH:MM format.": "Die Zeit muss im 24-Stunden-Format HH:MM angegeben werden.",
    "End time must not be earlier than start time.": "Die Endzeit darf nicht vor der Startzeit liegen.",
    "Break must be a whole number of minutes.": "Die Pause muss in ganzen Minuten angegeben werden.",
    "Break must be between 0 and 1440 minutes.": "Die Pause muss zwischen 0 und 1440 Minuten liegen.",
    "Break cannot be longer than the time between start and end.": (
        "Die Pause darf nicht länger als die Zeit zwischen Beginn und Ende sein."
    ),
    "Hours must be between 0 and 24.": "Die Stunden müssen zwischen 0 und 24 liegen.",
    "Hours must be in whole-minute increments.": "Die Stunden müssen minutengenau angegeben werden.",
    "Enter a number of hours.": "Bitte eine Stundenzahl eingeben.",
    "Enter a duration as H:MM, for example 12:30 or -1:15.": (
        "Dauer als H:MM eingeben, zum Beispiel 12:30 oder -1:15."
    ),
    "The minutes part must be between 00 and 59.": "Der Minutenanteil muss zwischen 00 und 59 liegen.",
    "Vacation days must be whole non-negative numbers.": (
        "Urlaubstage müssen ganze Zahlen größer oder gleich null sein."
    ),
    "Care-leave days must be a whole non-negative number.": (
        "Pflegetage müssen eine ganze Zahl größer oder gleich null sein."
    ),
    "Target must be between 0 and 24 hours.": "Das Soll muss zwischen 0 und 24 Stunden liegen.",
    "Worked-hours factor must be a number.": "Der Arbeitsfaktor muss eine Zahl sein.",
    "Worked-hours factor must be between 0 and 10.": "Der Arbeitsfaktor muss zwischen 0 und 10 liegen.",
    "Overtime factor must be a number.": "Der Überstundenfaktor muss eine Zahl sein.",
    "Overtime factor must be between 0 and 10.": "Der Überstundenfaktor muss zwischen 0 und 10 liegen.",
    "Negative overtime factor must be a number.": "Der Minusstundenfaktor muss eine Zahl sein.",
    "Negative overtime factor must be between 0 and 10.": "Der Minusstundenfaktor muss zwischen 0 und 10 liegen.",
    "Standard day hours must be between 0 and 24 in whole-minute increments.": (
        "Die Standardstunden müssen zwischen 0 und 24 liegen und minutengenau sein."
    ),
    "Invalid standard day hours in data file.": "Ungültige Standardstunden in der Datendatei.",
    "Invalid negative overtime factor setting in data file:": (
        "Ungültige Einstellung des Minusstundenfaktors in der Datendatei:"
    ),
    "Invalid day status for": "Ungültiger Tagesstatus für",
    "Could not read time-tracker data at": "Zeitdatei konnte nicht gelesen werden:",
    "Could not save time-tracker data at": "Zeitdatei konnte nicht gespeichert werden:",
    "Invalid language setting in data file:": "Ungültige Spracheinstellung in der Datendatei:",
    "Invalid overtime period in data file:": "Ungültiger Überstundenzeitraum in der Datendatei:",
}


def translate(language: str, key: str, **values: object) -> str:
    text = STRINGS.get(language, STRINGS["en"])[key]
    return text.format(**values) if values else text


def translate_error(language: str, message: str) -> str:
    if language != "de":
        return message
    for english, german in ERROR_TRANSLATIONS.items():
        if message == english or message.startswith(english):
            return german + message[len(english):]
    return message
