"""Tkinter user interface for the work time tracker."""

import calendar
import math
import tkinter as tk
from datetime import date, timedelta
from pathlib import Path
from tkinter import filedialog, messagebox, simpledialog, ttk

from .domain import (
    DaySummary,
    PeriodSummary,
    accumulate_month_balances,
    format_duration,
    hours_to_minutes,
    parse_duration,
    parse_clock,
    record_worked_minutes,
    summarize_day,
    summarize_period,
)
from .holidays import austrian_holidays
from .i18n import translate, translate_error
from .storage import JsonStore

APP_BG = "#e8edf1"
NAVY = "#263b50"
TEAL = "#356b73"


class TimeTrackerApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.store = JsonStore()
        self.language = self.store.data["language"]
        self._cell_editor = None
        self._cell_edit_details = None
        self._header_tooltip_window = None
        self._header_tooltip_column = None
        self._multi_cell_selection = []
        today = date.today()
        self.year, self.month = today.year, today.month
        self.selected_day = today
        self.root.title(self.t("window_title"))
        self.root.geometry("1260x790")
        self.root.minsize(1000, 650)
        self._configure_style()
        self._build_ui()
        self._sync_settings()
        self._refresh_month()
        self.root.protocol("WM_DELETE_WINDOW", self._close)

    def t(self, key: str, **values: object) -> str:
        return translate(self.language, key, **values)

    def _configure_style(self) -> None:
        style = ttk.Style(self.root)
        if "clam" in style.theme_names():
            style.theme_use("clam")
        self.root.configure(background=APP_BG)
        style.configure("TFrame", background=APP_BG)
        style.configure("TLabel", background=APP_BG, foreground="#283a4b", font=("Segoe UI", 9))
        style.configure("Title.TLabel", background=APP_BG, foreground=NAVY,
                        font=("Segoe UI", 20, "bold"))
        style.configure("Subtitle.TLabel", background=APP_BG, foreground="#627d98",
                        font=("Segoe UI", 9))
        style.configure("TButton", font=("Segoe UI", 9), padding=(10, 6))
        style.configure("Accent.TButton", background=TEAL, foreground="white",
                        font=("Segoe UI", 9, "bold"))
        style.map("Accent.TButton", background=[("active", "#28575f")])
        style.configure("TNotebook", background=APP_BG, borderwidth=0)
        style.configure("TNotebook.Tab", padding=(16, 9), font=("Segoe UI", 9, "bold"))
        style.map(
            "TNotebook.Tab",
            background=[("selected", TEAL), ("active", "#cbd7df")],
            foreground=[("selected", "white")],
        )
        style.configure("Treeview", background="#f7f8f9", fieldbackground="#f7f8f9",
                        foreground="#283a4b", rowheight=28, font=("Segoe UI", 9))
        style.configure("Treeview.Heading", background="#d2dbe3", foreground=NAVY,
                        font=("Segoe UI", 9, "bold"), padding=(5, 7))
        style.map("Treeview.Heading", background=[("active", "#c1cdd7")])
        style.configure(
            "AccountSummary.TLabel", background="#d8e1e7", foreground=NAVY,
            padding=(10, 8), font=("Segoe UI", 10, "bold"),
        )
        style.configure("TLabelframe", background=APP_BG, foreground=NAVY)
        style.configure("TLabelframe.Label", background=APP_BG, foreground=NAVY,
                        font=("Segoe UI", 10, "bold"))

    def _build_ui(self) -> None:
        self.root.title(self.t("window_title"))
        self._shell = ttk.Frame(self.root, padding=(18, 14))
        self._shell.pack(fill="both", expand=True)
        header = ttk.Frame(self._shell)
        header.pack(fill="x", pady=(0, 12))
        title_block = ttk.Frame(header)
        title_block.pack(side="left")
        ttk.Label(title_block, text="TimeTool", style="Title.TLabel").pack(anchor="w")
        ttk.Label(title_block, text=self.t("tagline"),
                  style="Subtitle.TLabel").pack(anchor="w")
        actions = ttk.Frame(header)
        actions.pack(side="right", anchor="e")
        ttk.Button(actions, text=self.t("open_file"), command=self._open_file).pack(side="left", padx=3)
        ttk.Button(actions, text=self.t("save"), command=self._save_file).pack(side="left", padx=3)
        ttk.Button(actions, text=self.t("save_as"), command=self._save_as).pack(side="left", padx=3)

        self.notebook = ttk.Notebook(self._shell)
        self.notebook.pack(fill="both", expand=True)
        self.log_tab = ttk.Frame(self.notebook, padding=12)
        self.settings_tab = ttk.Frame(self.notebook, padding=16)
        self.account_tab = ttk.Frame(self.notebook, padding=16)
        self.notebook.add(self.log_tab, text=self.t("time_log"))
        self.notebook.add(self.account_tab, text=self.t("account_tab"))
        self.notebook.add(self.settings_tab, text=self.t("defaults_tab"))
        self._build_log_tab()
        self._build_account_tab()
        self._build_settings_tab()
        self.file_label = ttk.Label(self._shell, style="Subtitle.TLabel", anchor="w")
        self.file_label.pack(fill="x", pady=(8, 0))
        self._update_file_label()

    def _build_log_tab(self) -> None:
        navigation = ttk.Frame(self.log_tab)
        navigation.pack(fill="x", pady=(0, 9))
        ttk.Button(navigation, text=self.t("previous"),
                   command=lambda: self._change_month(-1)).pack(side="left")
        self.month_label = ttk.Label(navigation, style="Title.TLabel", font=("Segoe UI", 15, "bold"))
        self.month_label.pack(side="left", expand=True)
        ttk.Button(navigation, text=self.t("next"),
                   command=lambda: self._change_month(1)).pack(side="right")

        columns = (
            "date", "day", "status", "start", "end", "break",
            "worked", "target", "work_factor", "overtime_factor",
            "difference", "overtime", "credited",
        )
        table_frame = ttk.Frame(self.log_tab)
        table_frame.pack(fill="both", expand=True)
        self.table = ttk.Treeview(
            table_frame, columns=columns, show="headings", height=17, selectmode="extended",
            xscrollcommand=lambda first, last: horizontal_scrollbar.set(first, last),
            yscrollcommand=lambda first, last: vertical_scrollbar.set(first, last),
        )
        heading_keys = {
            "date": "date", "day": "weekday", "status": "day_type", "start": "start",
            "end": "end", "break": "break", "worked": "worked", "target": "target",
            "work_factor": "work_factor", "overtime_factor": "overtime_factor",
            "difference": "difference", "overtime": "overtime", "credited": "credited",
        }
        widths = {
            "date": 110, "day": 95, "status": 155, "start": 92, "end": 92,
            "break": 92, "worked": 82, "target": 125, "work_factor": 100,
            "overtime_factor": 100, "difference": 100, "overtime": 82, "credited": 100,
        }
        for column in columns:
            self.table.heading(column, text=self.t(heading_keys[column]))
            self.table.column(column, width=widths[column], anchor="center")
        self.table.tag_configure("special", background="#eee7d9", foreground="#6c542c")
        self.table.tag_configure("today", background="#d0e4df", foreground="#28594f")
        self.table.tag_configure(
            "vacation", background="#c6e3cf", foreground="#244f38",
            font=("Segoe UI", 9, "bold"),
        )
        self.table.tag_configure("excluded", background="#e1e4e6", foreground="#66717b")
        vertical_scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.table.yview)
        horizontal_scrollbar = ttk.Scrollbar(table_frame, orient="horizontal", command=self.table.xview)
        self.table.grid(row=0, column=0, sticky="nsew")
        vertical_scrollbar.grid(row=0, column=1, sticky="ns")
        horizontal_scrollbar.grid(row=1, column=0, sticky="ew")
        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)
        self.table.bind("<<TreeviewSelect>>", self._on_select)
        self.table.bind("<Button-1>", self._on_table_click)
        self.edit_instructions = ttk.Label(
            self.log_tab,
            text=self.t("edit_instructions"),
            style="Subtitle.TLabel",
            wraplength=1100,
        )
        self.edit_instructions.pack(anchor="w", pady=(5, 0))
        self.table.bind("<Motion>", self._on_header_motion, add="+")
        self.table.bind("<Leave>", self._hide_header_tooltip, add="+")
        self.table.bind("<Button-3>", self._on_context_menu, add="+")
        self.table.bind("<Control-a>", self._select_all_days, add="+")
        self.table.bind("<Control-A>", self._select_all_days, add="+")
        self.table.bind("<Return>", self._batch_edit_selected_cells, add="+")
        self.table.bind("<Escape>", self._clear_multi_cell_selection, add="+")

        summary = ttk.Frame(self.log_tab, padding=(2, 10))
        summary.pack(fill="x")
        self.total_label = ttk.Label(summary, font=("Segoe UI", 10, "bold"))
        self.total_label.pack(side="left")
        self.balance_label = ttk.Label(summary, font=("Segoe UI", 11, "bold"), foreground=TEAL)
        self.balance_label.pack(side="right", padx=(8, 0))
        self.edit_month_button = ttk.Button(summary, text=self.t("edit_month"),
                                            command=self._edit_month_balance)
        self.edit_month_button.pack(side="right", padx=5)
        self.edited_label = ttk.Label(summary, text=self.t("edited"), foreground="#b45309",
                                      cursor="hand2", font=("Segoe UI", 9, "bold"))
        self.edited_label.pack(side="right", padx=5)
        self.edited_label.bind("<Button-1>", self._show_edit_info)
        self.reset_month_button = ttk.Button(summary, text=self.t("reset_edit"), command=self._reset_month_edit)
        self.reset_month_button.pack(side="right", padx=5)
        ttk.Button(summary, text=self.t("clear_day"), command=self._clear_day).pack(side="right", padx=5)

    def _build_account_tab(self) -> None:
        ttk.Label(
            self.account_tab,
            text=self.t("account_title"),
            style="Title.TLabel",
            font=("Segoe UI", 16, "bold"),
        ).pack(anchor="w", pady=(0, 4))
        ttk.Label(
            self.account_tab,
            text=self.t("account_intro"),
            style="Subtitle.TLabel",
            wraplength=1120,
            justify="left",
        ).pack(anchor="w", pady=(0, 10))
        self.account_balance_label = ttk.Label(
            self.account_tab, style="AccountSummary.TLabel", anchor="w",
        )
        self.account_balance_label.pack(fill="x", pady=(0, 10))

        columns = (
            "period", "target", "work", "delta", "running",
            "share", "factor", "effect", "balance",
        )
        table_frame = ttk.Frame(self.account_tab)
        table_frame.pack(fill="both", expand=True)
        self.account_table = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings",
            height=20,
            yscrollcommand=lambda first, last: vertical_scrollbar.set(first, last),
            xscrollcommand=lambda first, last: horizontal_scrollbar.set(first, last),
        )
        headings = {
            "period": "ledger_period",
            "target": "ledger_target",
            "work": "ledger_work",
            "delta": "ledger_delta",
            "running": "ledger_running",
            "share": "ledger_share",
            "factor": "ledger_factor",
            "effect": "ledger_effect",
            "balance": "ledger_balance",
        }
        widths = {
            "period": 220,
            "target": 85,
            "work": 115,
            "delta": 95,
            "running": 115,
            "share": 90,
            "factor": 90,
            "effect": 120,
            "balance": 125,
        }
        for column in columns:
            self.account_table.heading(column, text=self.t(headings[column]))
            self.account_table.column(column, width=widths[column], anchor="center")
        self.account_table.tag_configure(
            "period", background="#d6e0e7", foreground=NAVY, font=("Segoe UI", 9, "bold"),
        )
        self.account_table.tag_configure("positive", background="#e0ece7", foreground="#315e50")
        self.account_table.tag_configure("negative", background="#f0e2dc", foreground="#74443b")
        self.account_table.tag_configure(
            "credit", background="#cdded8", foreground="#244f43", font=("Segoe UI", 9, "bold"),
        )
        self.account_table.tag_configure(
            "debit", background="#ead5d0", foreground="#713b34", font=("Segoe UI", 9, "bold"),
        )
        self.account_table.tag_configure("outside_month", foreground="#778391")
        vertical_scrollbar = ttk.Scrollbar(
            table_frame, orient="vertical", command=self.account_table.yview,
        )
        horizontal_scrollbar = ttk.Scrollbar(
            table_frame, orient="horizontal", command=self.account_table.xview,
        )
        self.account_table.grid(row=0, column=0, sticky="nsew")
        vertical_scrollbar.grid(row=0, column=1, sticky="ns")
        horizontal_scrollbar.grid(row=1, column=0, sticky="ew")
        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)

    def _build_settings_tab(self) -> None:
        ttk.Label(self.settings_tab, text=self.t("expected_hours"),
                  font=("Segoe UI", 14, "bold"), foreground=NAVY).grid(
            row=0, column=0, columnspan=3, sticky="w", pady=(0, 10))
        self.hours_vars = {}
        for row, name in enumerate(self.t("weekday_names").split("|"), start=1):
            weekday = row - 1
            ttk.Label(self.settings_tab, text=name).grid(row=row, column=0, sticky="w", pady=4)
            value = self.store.data["weekly_hours"].get(str(weekday), 0)
            variable = tk.StringVar(value=str(value))
            self.hours_vars[str(weekday)] = variable
            ttk.Entry(self.settings_tab, textvariable=variable, width=10).grid(row=row, column=1, padx=10)
            if weekday >= 5:
                ttk.Label(self.settings_tab, text=self.t("weekend_note"),
                          style="Subtitle.TLabel").grid(row=row, column=2, sticky="w")

        row = 9
        ttk.Separator(self.settings_tab).grid(row=row, column=0, columnspan=3, sticky="ew", pady=14)
        ttk.Label(self.settings_tab, text=self.t("default_lunch")).grid(
            row=row + 1, column=0, sticky="w", pady=4)
        self.lunch_var = tk.StringVar()
        ttk.Entry(self.settings_tab, textvariable=self.lunch_var, width=10).grid(
            row=row + 1, column=1, padx=10)
        ttk.Label(self.settings_tab, text=self.t("standard_day")).grid(
            row=row + 2, column=0, sticky="w", pady=4)
        self.standard_day_var = tk.StringVar()
        ttk.Entry(self.settings_tab, textvariable=self.standard_day_var, width=10).grid(
            row=row + 2, column=1, padx=10)
        ttk.Label(self.settings_tab, text=self.t("default_factor")).grid(
            row=row + 3, column=0, sticky="w", pady=4)
        self.factor_var = tk.StringVar()
        ttk.Entry(self.settings_tab, textvariable=self.factor_var, width=10).grid(
            row=row + 3, column=1, padx=10)
        ttk.Label(self.settings_tab, text=self.t("negative_factor")).grid(
            row=row + 4, column=0, sticky="w", pady=4)
        self.negative_factor_var = tk.StringVar()
        self.negative_factor_entry = ttk.Entry(
            self.settings_tab, textvariable=self.negative_factor_var, width=10,
        )
        self.negative_factor_entry.grid(row=row + 4, column=1, padx=10)
        self.negative_factor_enabled_var = tk.BooleanVar()
        ttk.Checkbutton(
            self.settings_tab,
            text=self.t("negative_factor_toggle"),
            variable=self.negative_factor_enabled_var,
            command=self._update_negative_factor_state,
        ).grid(row=row + 4, column=2, sticky="w", padx=10)
        ttk.Label(self.settings_tab, text=self.t("period")).grid(
            row=row + 5, column=0, sticky="w", pady=4)
        self.period_var = tk.StringVar()
        self.period_combo = ttk.Combobox(
            self.settings_tab,
            textvariable=self.period_var,
            values=(self.t("calendar_week"), self.t("calendar_month")),
            state="readonly",
            width=28,
        )
        self.period_combo.grid(row=row + 5, column=1, columnspan=2, sticky="w", padx=10)
        ttk.Label(self.settings_tab, text=self.t("language")).grid(
            row=row + 6, column=0, sticky="w", pady=4)
        self.language_var = tk.StringVar()
        self.language_combo = ttk.Combobox(
            self.settings_tab,
            textvariable=self.language_var,
            values=(self.t("english"), self.t("german")),
            state="readonly",
            width=28,
        )
        self.language_combo.grid(row=row + 6, column=1, columnspan=2, sticky="w", padx=10)
        self.language_combo.bind("<<ComboboxSelected>>", self._change_language)
        ttk.Button(self.settings_tab, text=self.t("save_defaults"), style="Accent.TButton",
                   command=self._save_settings).grid(row=row + 7, column=0, sticky="w", pady=16)
        ttk.Label(
            self.settings_tab,
            text=self.t("settings_help"),
            wraplength=850,
            justify="left",
        ).grid(row=row + 8, column=0, columnspan=3, sticky="w", pady=(12, 0))
        self._update_negative_factor_state()

    def _sync_settings(self) -> None:
        for key, variable in self.hours_vars.items():
            variable.set(str(self.store.data["weekly_hours"].get(key, 0)))
        self.lunch_var.set(str(self.store.data["default_lunch_minutes"]))
        self.standard_day_var.set(str(self.store.data["standard_day_hours"]))
        self.factor_var.set(str(self.store.data["overtime_factor"]))
        self.negative_factor_var.set(str(self.store.data["negative_overtime_factor"]))
        self.negative_factor_enabled_var.set(self.store.data["use_negative_overtime_factor"])
        self._update_negative_factor_state()
        self.period_var.set(
            self.t("calendar_month") if self.store.data["overtime_period"] == "month"
            else self.t("calendar_week")
        )
        self.language_var.set(self.t("english") if self.language == "en" else self.t("german"))

    def _settings_form_values(self) -> dict:
        return {
            "weekly_hours": {key: value.get() for key, value in self.hours_vars.items()},
            "lunch": self.lunch_var.get(),
            "standard_day": self.standard_day_var.get(),
            "factor": self.factor_var.get(),
            "negative_factor": self.negative_factor_var.get(),
            "use_negative_factor": self.negative_factor_enabled_var.get(),
            "period": "month" if self.period_var.get() == self.t("calendar_month") else "week",
        }

    def _rebuild_ui(self, settings: dict | None = None) -> None:
        self._hide_header_tooltip()
        self._shell.destroy()
        self._build_ui()
        self._sync_settings()
        if settings is not None:
            for key, value in settings["weekly_hours"].items():
                self.hours_vars[key].set(value)
            self.lunch_var.set(settings["lunch"])
            self.standard_day_var.set(settings["standard_day"])
            self.factor_var.set(settings["factor"])
            self.negative_factor_var.set(settings["negative_factor"])
            self.negative_factor_enabled_var.set(settings["use_negative_factor"])
            self._update_negative_factor_state()
            self.period_var.set(
                self.t("calendar_month") if settings["period"] == "month"
                else self.t("calendar_week")
            )
        self._refresh_month()

    def _update_negative_factor_state(self) -> None:
        if self.negative_factor_enabled_var.get():
            self.negative_factor_entry.configure(state="normal")
        else:
            self.negative_factor_var.set("1.0")
            self.negative_factor_entry.configure(state="disabled")

    def _change_language(self, _event=None) -> None:
        new_language = "en" if self.language_var.get() == "English" else "de"
        if new_language == self.language:
            return
        if self._cell_editor is not None:
            self._finish_cell_edit()
        settings = self._settings_form_values()
        old_language = self.language
        self.language = new_language
        self.store.data["language"] = new_language
        try:
            self.store.save()
        except RuntimeError as exc:
            self.language = old_language
            self.store.data["language"] = old_language
            self.language_var.set(self.t("english") if old_language == "en" else self.t("german"))
            messagebox.showerror(
                self.t("save_file_error"), translate_error(self.language, str(exc)), parent=self.root,
            )
            return
        self._rebuild_ui(settings)

    def _on_header_motion(self, event) -> None:
        if self.table.identify_region(event.x, event.y) != "heading":
            self._hide_header_tooltip()
            return
        column_id = self.table.identify_column(event.x)
        column_number = int(column_id[1:]) - 1
        column = self.table["columns"][column_number]
        if column == self._header_tooltip_column:
            return
        self._hide_header_tooltip()
        tooltip_key = {
            "day": "weekday",
            "status": "day_type",
        }.get(column, column)
        popup = tk.Toplevel(self.root)
        popup.wm_overrideredirect(True)
        popup.geometry(f"+{event.x_root + 12}+{event.y_root + 16}")
        tk.Label(
            popup,
            text=self.t(f"tooltip_{tooltip_key}"),
            background=NAVY,
            foreground="white",
            justify="left",
            wraplength=320,
            padx=9,
            pady=6,
            font=("Segoe UI", 9),
        ).pack()
        self._header_tooltip_window = popup
        self._header_tooltip_column = column

    def _hide_header_tooltip(self, _event=None) -> None:
        if self._header_tooltip_window is not None:
            self._header_tooltip_window.destroy()
            self._header_tooltip_window = None
        self._header_tooltip_column = None

    def _month_range(self, year: int, month: int) -> tuple[date, date]:
        first = date(year, month, 1)
        last = date(year, month, calendar.monthrange(year, month)[1])
        return first, last

    def _period_summaries_for_month(
        self,
    ) -> tuple[
        dict[date, DaySummary],
        dict[str, int],
        dict[str, int],
        dict[date, tuple[date, date, PeriodSummary]],
    ]:
        first, last = self._month_range(self.year, self.month)
        all_dates = list(self.store.data["records"])
        all_months = list(self.store.data["month_overrides"])
        first_month = f"{self.year:04d}-{self.month:02d}"
        candidates = [first_month]
        for key in all_dates:
            if len(key) == 10:
                candidates.append(key[:7])
        candidates.extend(all_months)
        start_month = min(candidates)
        start_year, start_month_number = (int(part) for part in start_month.split("-"))
        start_date = date(start_year, start_month_number, 1)

        daily_summaries = {}
        month_adjustments = {}
        period_summaries = {}
        negative_factor = (
            self.store.data["negative_overtime_factor"]
            if self.store.data["use_negative_overtime_factor"] else 1.0
        )
        standard_day_minutes = round(self.store.data["standard_day_hours"] * 60)
        if self.store.data["overtime_period"] == "month":
            cursor = start_date
            while cursor <= last:
                period_first, period_last = self._month_range(cursor.year, cursor.month)
                entries = [(period_first + timedelta(days=n), None) for n in range((period_last - period_first).days + 1)]
                entries = [(day, self.store.data["records"].get(day.isoformat())) for day, _ in entries]
                holidays = set()
                for year in {day.year for day, _ in entries}:
                    holidays.update(austrian_holidays(year))
                summary = summarize_period(
                    entries,
                    self.store.data["weekly_hours"],
                    holidays,
                    self.store.data["overtime_factor"],
                    self.store.data["default_lunch_minutes"],
                    negative_factor,
                    standard_day_minutes,
                )
                daily_summaries.update(summary.days)
                period_summaries[period_first] = (period_first, period_last, summary)
                if period_last < date.today():
                    month_adjustments[period_first.strftime("%Y-%m")] = (
                        summary.account_adjustment_minutes
                    )
                cursor = date(cursor.year + (cursor.month == 12), 1 if cursor.month == 12 else cursor.month + 1, 1)
        else:
            first_monday = start_date - timedelta(days=start_date.weekday())
            week_start = first_monday
            while week_start + timedelta(days=6) <= last:
                entries = []
                holidays = set()
                for offset in range(7):
                    day = week_start + timedelta(days=offset)
                    entries.append((day, self.store.data["records"].get(day.isoformat())))
                    holidays.update(austrian_holidays(day.year))
                summary = summarize_period(
                    entries,
                    self.store.data["weekly_hours"],
                    holidays,
                    self.store.data["overtime_factor"],
                    self.store.data["default_lunch_minutes"],
                    negative_factor,
                    standard_day_minutes,
                )
                daily_summaries.update(summary.days)
                period_end = week_start + timedelta(days=6)
                period_summaries[week_start] = (week_start, period_end, summary)
                if period_end < date.today():
                    period_month = period_end.strftime("%Y-%m")
                    month_adjustments[period_month] = (
                        month_adjustments.get(period_month, 0) + summary.account_adjustment_minutes
                    )
                week_start += timedelta(days=7)

            visible_first_monday = first - timedelta(days=first.weekday())
            final_week_start = last - timedelta(days=last.weekday())
            week_start = visible_first_monday
            while week_start <= final_week_start:
                if week_start not in daily_summaries:
                    entries = []
                    holidays = set()
                    for offset in range(7):
                        day = week_start + timedelta(days=offset)
                        entries.append((day, self.store.data["records"].get(day.isoformat())))
                        holidays.update(austrian_holidays(day.year))
                    summary = summarize_period(
                        entries,
                        self.store.data["weekly_hours"],
                        holidays,
                        self.store.data["overtime_factor"],
                        self.store.data["default_lunch_minutes"],
                        negative_factor,
                        standard_day_minutes,
                    )
                    daily_summaries.update(summary.days)
                    period_end = week_start + timedelta(days=6)
                    period_summaries[week_start] = (week_start, period_end, summary)
                week_start += timedelta(days=7)

        calculated_balances, final_balances = accumulate_month_balances(
            month_adjustments,
            start_month,
            last.strftime("%Y-%m"),
            self.store.data["month_overrides"],
        )
        return daily_summaries, calculated_balances, final_balances, period_summaries

    def _refresh_month(self) -> None:
        self._multi_cell_selection.clear()
        self._update_cell_selection_label()
        month_name = self.t("month_names").split("|")[self.month - 1]
        weekday_names = self.t("weekday_names").split("|")
        self.month_label.configure(text=f"{month_name} {self.year}")
        for item in self.table.get_children():
            self.table.delete(item)
        _, last = self._month_range(self.year, self.month)
        holidays = austrian_holidays(self.year, self.language)
        daily_summaries, calculated, final, periods = self._period_summaries_for_month()
        month_worked = month_target = month_weighted = 0
        selected_iid = None
        for day_number in range(1, last.day + 1):
            current = date(self.year, self.month, day_number)
            key = current.isoformat()
            record = self.store.data["records"].get(key)
            holiday_name = holidays.get(current)
            weekend = current.weekday() >= 5
            day_status = record.get("day_status") if record else None
            if day_status == "excluded":
                status = self.t("excluded")
            elif day_status == "vacation":
                status = self.t("vacation_holiday", holiday=holiday_name) if holiday_name else self.t("vacation")
            else:
                status = holiday_name or (self.t("weekend") if weekend else self.t("workday"))
            summary = daily_summaries.get(current)
            if summary is None:
                summary = summarize_day(
                    current, record, self.store.data["weekly_hours"], bool(holiday_name),
                    self.store.data["overtime_factor"], self.store.data["default_lunch_minutes"],
                    standard_day_minutes=round(self.store.data["standard_day_hours"] * 60),
                )
            month_worked += summary.worked_minutes
            month_target += summary.target_minutes
            month_weighted += summary.weighted_work_minutes
            start = record.get("start", "") if record else ""
            end = record.get("end", "") if record else ""
            lunch = record.get("lunch_minutes") if record else None
            has_time_entry = bool(start or end)
            has_complete_interval = bool(start and end)
            lunch_label = (
                str(lunch if lunch is not None else self.store.data["default_lunch_minutes"])
                if record and has_time_entry else ""
            )
            values = (
                current.strftime("%d-%m-%Y"), weekday_names[current.weekday()], status,
                start, end, lunch_label,
                format_duration(summary.worked_minutes) if (
                    has_complete_interval or day_status in ("excluded", "vacation")
                ) else (
                    self.t("incomplete") if has_time_entry else format_duration(0)
                ),
                format_duration(summary.target_minutes),
                f"{float(record.get('work_factor', 1.0) if record else 1.0):g}",
                f"{float(record.get('overtime_factor', self.store.data['overtime_factor']) if record else self.store.data['overtime_factor']):g}",
                format_duration(summary.difference_minutes, signed=True),
                format_duration(summary.overtime_minutes),
                format_duration(summary.credited_overtime_minutes),
            )
            tags = []
            if day_status == "excluded":
                tags.append("excluded")
            elif day_status == "vacation":
                tags.append("vacation")
            elif weekend or holiday_name:
                tags.append("special")
            if current == date.today():
                tags.append("today")
            iid = self.table.insert("", "end", values=values, tags=tuple(tags))
            if current == self.selected_day:
                selected_iid = iid

        month_key = f"{self.year:04d}-{self.month:02d}"
        calculated_balance = calculated.get(month_key, 0)
        final_balance = final.get(month_key, calculated_balance)
        override = self.store.data["month_overrides"].get(month_key)
        self.total_label.configure(text=self.t(
            "this_month",
            worked=format_duration(month_worked),
            weighted=format_duration(month_weighted),
            target=format_duration(month_target),
        ))
        self.balance_label.configure(
            text=self.t("accumulated", value=format_duration(final_balance, signed=True))
        )
        self.edited_label.pack_forget()
        self.reset_month_button.pack_forget()
        if override:
            self.edited_label.pack(side="right", padx=5)
            self.reset_month_button.pack(side="right", padx=5)
        self.table.selection_remove(self.table.selection())
        if selected_iid:
            self.table.selection_set(selected_iid)
            self.table.see(selected_iid)
        self._current_calculated_balance = calculated_balance
        self._current_final_balance = final_balance
        self._refresh_account_ledger(periods, final)

    def _refresh_account_ledger(
        self,
        periods: dict[date, tuple[date, date, PeriodSummary]],
        final_balances: dict[str, int],
    ) -> None:
        for item in self.account_table.get_children():
            self.account_table.delete(item)

        first, last = self._month_range(self.year, self.month)
        month_key = first.strftime("%Y-%m")
        previous_month = (first - timedelta(days=1)).strftime("%Y-%m")
        opening = final_balances.get(previous_month, 0)
        closing = final_balances.get(month_key, opening)
        self.account_balance_label.configure(
            text=self.t(
                "account_month_status",
                opening=format_duration(opening, signed=True),
                closing=format_duration(closing, signed=True),
            )
        )
        self.account_table.insert(
            "",
            "end",
            values=(self.t("account_opening"), "", "", "", "", "", "", "", format_duration(opening, signed=True)),
            tags=("period",),
        )

        pending_periods = []
        account_balance = opening
        if self.store.data["overtime_period"] == "month":
            period = periods.get(first)
            if period:
                start, end, summary = period
                account_balance = self._append_period_ledger(
                    start, end, summary, account_balance, end < date.today(),
                )
        else:
            week_start = first - timedelta(days=first.weekday())
            final_week_start = last - timedelta(days=last.weekday())
            while week_start <= final_week_start:
                period = periods.get(week_start)
                if period:
                    start, end, summary = period
                    if end.strftime("%Y-%m") == month_key:
                        if end < date.today():
                            account_balance = self._append_period_ledger(
                                start, end, summary, account_balance, True,
                            )
                        else:
                            pending_periods.append(period)
                week_start += timedelta(days=7)

        override = self.store.data["month_overrides"].get(month_key)
        if override:
            adjusted_balance = override["final_minutes"]
            adjustment = adjusted_balance - account_balance
            self.account_table.insert(
                "",
                "end",
                values=(
                    self.t("manual_adjustment"), "", "", "", "", "", "",
                    format_duration(adjustment, signed=True),
                    format_duration(adjusted_balance, signed=True),
                ),
                tags=("credit" if adjustment > 0 else "debit" if adjustment < 0 else "period",),
            )
            account_balance = adjusted_balance

        for start, end, summary in pending_periods:
            self._append_period_ledger(start, end, summary, account_balance, False)

        if self.store.data["overtime_period"] == "week":
            visible_final_week_start = last - timedelta(days=last.weekday())
            period = periods.get(visible_final_week_start)
            if period and period[1].strftime("%Y-%m") != month_key:
                start, end, summary = period
                settled = end < date.today()
                self._append_period_ledger(start, end, summary, account_balance, settled)

    def _append_period_ledger(
        self,
        start: date,
        end: date,
        summary: PeriodSummary,
        account_balance: int,
        settled: bool,
    ) -> int:
        period_label = self._period_label(start, end)
        self.account_table.insert(
            "",
            "end",
            values=(period_label, "", "", "", "", "", "", "", format_duration(account_balance, signed=True)),
            tags=("period",),
        )
        running_period = 0
        weekday_names = self.t("weekday_names").split("|")
        current_month = (self.year, self.month)
        for day in sorted(summary.days):
            daily = summary.days[day]
            running_period += daily.difference_minutes
            record = self.store.data["records"].get(day.isoformat(), {})
            day_factor = float(record.get("overtime_factor", self.store.data["overtime_factor"]))
            factor_text = self.t("factor_value", value=f"{day_factor:g}") if daily.overtime_minutes else ""
            effect = (
                format_duration(daily.credited_overtime_minutes, signed=True)
                if daily.overtime_minutes else ""
            )
            day_tags = (
                "positive" if daily.difference_minutes > 0
                else "negative" if daily.difference_minutes < 0
                else "outside_month" if (day.year, day.month) != current_month
                else ""
            )
            if (day.year, day.month) != current_month and day_tags not in ("positive", "negative"):
                day_tags = "outside_month"
            self.account_table.insert(
                "",
                "end",
                values=(
                    f"{day.strftime('%d-%m-%Y')} · {weekday_names[day.weekday()]}",
                    format_duration(daily.target_minutes),
                    format_duration(daily.weighted_work_minutes),
                    format_duration(daily.difference_minutes, signed=True),
                    format_duration(running_period, signed=True),
                    format_duration(daily.overtime_minutes),
                    factor_text,
                    effect,
                    "",
                ),
                tags=(day_tags,) if day_tags else (),
            )

        if settled:
            if summary.net_difference_minutes > 0:
                factor = self.t("factor_daily")
                adjustment = summary.credited_overtime_minutes
                tag = "credit" if adjustment > 0 else "period"
            elif summary.net_difference_minutes < 0:
                negative_factor = (
                    self.store.data["negative_overtime_factor"]
                    if self.store.data["use_negative_overtime_factor"] else 1.0
                )
                factor = self.t("factor_negative", value=f"{negative_factor:g}")
                adjustment = summary.account_adjustment_minutes
                tag = "debit" if adjustment < 0 else "period"
            else:
                factor = self.t("factor_neutral")
                adjustment = 0
                tag = "period"
            account_balance += adjustment
            event = self.t("period_close", period=period_label)
            effect = format_duration(adjustment, signed=True)
        else:
            negative_factor = (
                self.store.data["negative_overtime_factor"]
                if self.store.data["use_negative_overtime_factor"] else 1.0
            )
            factor = (
                self.t("factor_daily") if summary.net_difference_minutes > 0
                else self.t("factor_negative", value=f"{negative_factor:g}")
                if summary.net_difference_minutes < 0 else self.t("factor_neutral")
            )
            event = self.t("pending_close", date=end.strftime("%d-%m-%Y"))
            effect = self.t(
                "provisional",
                value=format_duration(summary.account_adjustment_minutes, signed=True),
            )
            tag = "period"

        self.account_table.insert(
            "",
            "end",
            values=(
                event,
                format_duration(sum(day.target_minutes for day in summary.days.values())),
                format_duration(sum(day.weighted_work_minutes for day in summary.days.values())),
                format_duration(summary.net_difference_minutes, signed=True),
                format_duration(summary.net_difference_minutes, signed=True),
                format_duration(summary.overtime_minutes),
                factor,
                effect,
                format_duration(account_balance, signed=True),
            ),
            tags=(tag,),
        )
        return account_balance

    def _period_label(self, start: date, end: date) -> str:
        if self.store.data["overtime_period"] == "month":
            month_name = self.t("month_names").split("|")[start.month - 1]
            return self.t("month_period", month=month_name, year=start.year)
        return self.t(
            "week_period",
            week=start.isocalendar()[1],
            start=start.strftime("%d-%m-%Y"),
            end=end.strftime("%d-%m-%Y"),
        )

    def _change_month(self, offset: int) -> None:
        index = self.year * 12 + self.month - 1 + offset
        self.year, month_index = divmod(index, 12)
        self.month = month_index + 1
        self.selected_day = date(self.year, self.month, 1)
        self._refresh_month()

    def _on_select(self, _event=None) -> None:
        selection = self.table.selection()
        if not selection:
            return
        row_date = self.table.item(selection[0], "values")[0]
        day, month, year = (int(part) for part in row_date.split("-"))
        self.selected_day = date(year, month, day)

    def _on_table_click(self, event) -> str | None:
        if self._cell_editor is not None:
            self._finish_cell_edit()
            self.root.after_idle(
                lambda: self._handle_table_click(event.x, event.y, event.state),
            )
            return "break"
        return self._handle_table_click(event.x, event.y, event.state)

    def _handle_table_click(self, x: int, y: int, state: int = 0) -> str | None:
        if self.table.identify_region(x, y) != "cell":
            return None
        iid = self.table.identify_row(y)
        if not iid:
            return None
        column = self.table.identify_column(x)
        editable = column in {"#4", "#5", "#6", "#8", "#9", "#10"}
        if state & 0x0004 and editable:
            self._toggle_cell_selection(iid, column)
            return "break"
        if state & (0x0001 | 0x0004):
            self._clear_multi_cell_selection()
            self.root.after_idle(self._on_select)
            return None
        self._clear_multi_cell_selection()
        self.table.selection_set(iid)
        self._on_select()
        if not editable:
            return None
        self._begin_cell_edit(iid, column)
        return "break"

    def _field_for_column(self, column: str) -> str:
        field_number = int(column[1:]) - 1
        field_name = self.table["columns"][field_number]
        return "lunch_minutes" if field_name == "break" else field_name

    def _toggle_cell_selection(self, iid: str, column: str) -> None:
        field_name = self._field_for_column(column)
        if self._multi_cell_selection and self._multi_cell_selection[0][1] != field_name:
            self._multi_cell_selection.clear()
        date_text = self.table.item(iid, "values")[0]
        cell = (date_text, field_name)
        if cell in self._multi_cell_selection:
            self._multi_cell_selection.remove(cell)
        else:
            self._multi_cell_selection.append(cell)
        self.table.selection_add(iid)
        self.table.focus(iid)
        self._on_select()
        self._update_cell_selection_label()

    def _update_cell_selection_label(self) -> None:
        if not self._multi_cell_selection:
            self.edit_instructions.configure(text=self.t("edit_instructions"))
            return
        field_name = self._multi_cell_selection[0][1]
        label_key = {
            "start": "start",
            "end": "end",
            "lunch_minutes": "break",
            "target": "target",
            "work_factor": "work_factor",
            "overtime_factor": "overtime_factor",
        }[field_name]
        self.edit_instructions.configure(
            text=self.t(
                "cells_selected",
                count=len(self._multi_cell_selection),
                column=self.t(label_key),
            )
        )

    def _clear_multi_cell_selection(self, _event=None) -> str:
        self._multi_cell_selection.clear()
        self._update_cell_selection_label()
        return "break"

    def _select_all_days(self, _event=None) -> str:
        self._clear_multi_cell_selection()
        self.table.selection_set(self.table.get_children())
        self._on_select()
        return "break"

    def _batch_edit_selected_cells(self, _event=None) -> str | None:
        if not self._multi_cell_selection:
            return None
        cells = list(self._multi_cell_selection)
        field_name = cells[0][1]
        label_key = {
            "start": "start",
            "end": "end",
            "lunch_minutes": "break",
            "target": "target",
            "work_factor": "work_factor",
            "overtime_factor": "overtime_factor",
        }[field_name]
        column_label = self.t(label_key)
        first_text = cells[0][0]
        day, month, year = (int(part) for part in first_text.split("-"))
        first_record = self.store.data["records"].get(date(year, month, day).isoformat(), {})
        current_value = first_record.get(field_name, "")
        if field_name == "target" and current_value:
            current_value = format_duration(current_value)
        answer = simpledialog.askstring(
            self.t("batch_edit_title"),
            self.t("batch_edit_prompt", count=len(cells), column=column_label),
            initialvalue=str(current_value),
            parent=self.root,
        )
        if answer is None:
            return "break"

        old_records = {}
        changes = {}
        try:
            for date_text, cell_field in cells:
                day, month, year = (int(part) for part in date_text.split("-"))
                key = date(year, month, day).isoformat()
                old_records[key] = self.store.data["records"].get(key)
                record = dict(old_records[key] or {})
                self._apply_cell_value(record, cell_field, answer.strip())
                for optional in (
                    "start", "end", "lunch_minutes", "target_minutes_override",
                    "work_factor", "overtime_factor",
                ):
                    if record.get(optional) in (None, ""):
                        record.pop(optional, None)
                changes[key] = record or None
            for key, record in changes.items():
                if record is None:
                    self.store.data["records"].pop(key, None)
                else:
                    self.store.data["records"][key] = record
            try:
                self.store.save()
            except RuntimeError:
                for key, record in old_records.items():
                    if record is None:
                        self.store.data["records"].pop(key, None)
                    else:
                        self.store.data["records"][key] = record
                raise
        except (ValueError, RuntimeError) as exc:
            messagebox.showerror(
                self.t("batch_edit_error"), translate_error(self.language, str(exc)), parent=self.root,
            )
            return "break"
        self._refresh_month()
        return "break"

    def _on_context_menu(self, event) -> str:
        iid = self.table.identify_row(event.y)
        if not iid:
            return "break"
        if iid not in self.table.selection():
            self.table.selection_set(iid)
        self._on_select()
        menu = tk.Menu(self.root, tearoff=False)
        menu.add_command(
            label=self.t("exclude_day"),
            command=lambda: self._set_selected_day_status("excluded"),
        )
        menu.add_command(
            label=self.t("mark_vacation"),
            command=lambda: self._set_selected_day_status("vacation"),
        )
        menu.add_separator()
        menu.add_command(
            label=self.t("count_day"),
            command=lambda: self._set_selected_day_status(None),
        )
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()
            menu.destroy()
        return "break"

    def _set_selected_day_status(self, status: str | None) -> None:
        selected = self.table.selection()
        if not selected:
            return
        changes = {}
        old_records = {}
        for iid in selected:
            date_text = self.table.item(iid, "values")[0]
            day, month, year = (int(part) for part in date_text.split("-"))
            key = date(year, month, day).isoformat()
            old_records[key] = self.store.data["records"].get(key)
            record = dict(old_records[key] or {})
            if status is None:
                record.pop("day_status", None)
            else:
                record["day_status"] = status
            changes[key] = record or None

        for key, record in changes.items():
            if record is None:
                self.store.data["records"].pop(key, None)
            else:
                self.store.data["records"][key] = record
        try:
            self.store.save()
        except RuntimeError as exc:
            for key, record in old_records.items():
                if record is None:
                    self.store.data["records"].pop(key, None)
                else:
                    self.store.data["records"][key] = record
            messagebox.showerror(
                self.t("status_save_error"), translate_error(self.language, str(exc)), parent=self.root,
            )
            return
        self._clear_multi_cell_selection()
        self._refresh_month()

    def _begin_cell_edit(self, iid: str, column: str) -> None:
        bounds = self.table.bbox(iid, column)
        if not bounds:
            return
        x, y, width, height = bounds
        values = self.table.item(iid, "values")
        date_text = values[0]
        field_number = int(column[1:]) - 1
        field_name = self.table["columns"][field_number]
        if field_name == "break":
            field_name = "lunch_minutes"
        entry = ttk.Entry(self.table, justify="center")
        entry.insert(0, values[field_number])
        entry.place(x=x + 1, y=y + 1, width=max(10, width - 2), height=max(10, height - 2))
        entry.select_range(0, "end")
        entry.focus_set()
        self._cell_editor = entry
        self._cell_edit_details = (date_text, field_name)
        entry.bind("<Return>", self._commit_cell_edit)
        entry.bind("<KP_Enter>", self._commit_cell_edit)
        entry.bind("<Escape>", self._cancel_cell_edit)
        entry.bind("<FocusOut>", self._commit_cell_edit)

    def _commit_cell_edit(self, _event=None) -> str:
        self._finish_cell_edit()
        return "break"

    def _cancel_cell_edit(self, _event=None) -> str:
        if self._cell_editor is not None:
            self._cell_editor.destroy()
        self._cell_editor = None
        self._cell_edit_details = None
        return "break"

    def _finish_cell_edit(self) -> None:
        if self._cell_editor is None or self._cell_edit_details is None:
            return
        entry = self._cell_editor
        date_text, field_name = self._cell_edit_details
        value = entry.get().strip()
        self._cell_editor = None
        self._cell_edit_details = None
        entry.destroy()

        try:
            day, month, year = (int(part) for part in date_text.split("-"))
            day_key = date(year, month, day).isoformat()
            record = dict(self.store.data["records"].get(day_key, {}))
            self._apply_cell_value(record, field_name, value)
            for optional in ("start", "end", "lunch_minutes", "target_minutes_override",
                             "work_factor", "overtime_factor"):
                if record.get(optional) in (None, ""):
                    record.pop(optional, None)
            if record:
                self.store.data["records"][day_key] = record
            else:
                self.store.data["records"].pop(day_key, None)
            self.store.save()
            self._refresh_month()
        except (ValueError, RuntimeError) as exc:
            messagebox.showerror(
                self.t("save_value_error"), translate_error(self.language, str(exc)), parent=self.root,
            )
            self._refresh_month()

    def _apply_cell_value(self, record: dict, field_name: str, value: str) -> None:
        if field_name in ("start", "end"):
            if value:
                parse_clock(value)
            record[field_name] = value
            if record.get("start") and record.get("end"):
                record_worked_minutes(record, self.store.data["default_lunch_minutes"])
            return
        if field_name == "lunch_minutes":
            if not value:
                record["lunch_minutes"] = None
            else:
                try:
                    lunch = int(value)
                except ValueError as exc:
                    raise ValueError("Break must be a whole number of minutes.") from exc
                if not 0 <= lunch <= 1440:
                    raise ValueError("Break must be between 0 and 1440 minutes.")
                record["lunch_minutes"] = lunch
            if record.get("start") and record.get("end"):
                record_worked_minutes(record, self.store.data["default_lunch_minutes"])
            return
        if field_name == "target":
            if not value:
                record.pop("target_minutes_override", None)
                return
            target = parse_duration(value) if ":" in value else hours_to_minutes(value)
            if not 0 <= target <= 1440:
                raise ValueError("Target must be between 0 and 24 hours.")
            record["target_minutes_override"] = target
            return
        if field_name == "work_factor":
            if not value:
                record.pop("work_factor", None)
            else:
                record["work_factor"] = self._parse_factor(value, "Worked-hours factor")
            return
        if field_name == "overtime_factor":
            if not value:
                record.pop("overtime_factor", None)
            else:
                record["overtime_factor"] = self._parse_factor(value, "Overtime factor")

    @staticmethod
    def _parse_factor(value: str, label: str) -> float:
        try:
            factor = float(value.strip().replace(",", "."))
        except ValueError as exc:
            raise ValueError(f"{label} must be a number.") from exc
        if not math.isfinite(factor) or not 0 <= factor <= 10:
            raise ValueError(f"{label} must be between 0 and 10.")
        return factor

    def _clear_day(self) -> None:
        selected = self.table.selection()
        day_keys = []
        if selected:
            for iid in selected:
                date_text = self.table.item(iid, "values")[0]
                day, month, year = (int(part) for part in date_text.split("-"))
                day_keys.append(date(year, month, day).isoformat())
        else:
            day_keys.append(self.selected_day.isoformat())
        old_records = {key: self.store.data["records"].get(key) for key in day_keys}
        for key in day_keys:
            self.store.data["records"].pop(key, None)
        try:
            self.store.save()
        except RuntimeError as exc:
            for key, record in old_records.items():
                if record is not None:
                    self.store.data["records"][key] = record
            messagebox.showerror(self.t("save_error"), translate_error(self.language, str(exc)), parent=self.root)
            return
        self._refresh_month()

    def _save_settings(self) -> None:
        try:
            weekly = {key: hours_to_minutes(variable.get()) / 60 for key, variable in self.hours_vars.items()}
            lunch = int(self.lunch_var.get().strip())
            standard_day = hours_to_minutes(self.standard_day_var.get()) / 60
            factor = self._parse_factor(self.factor_var.get(), "Overtime factor")
            use_negative_factor = self.negative_factor_enabled_var.get()
            negative_factor = self._parse_factor(
                self.negative_factor_var.get() if use_negative_factor else "1.0",
                "Negative overtime factor",
            )
            if not 0 <= lunch <= 1440:
                raise ValueError("Default break must be between 0 and 1440 minutes.")
            self.store.data["weekly_hours"] = weekly
            self.store.data["default_lunch_minutes"] = lunch
            self.store.data["standard_day_hours"] = standard_day
            self.store.data["overtime_factor"] = factor
            self.store.data["negative_overtime_factor"] = negative_factor
            self.store.data["use_negative_overtime_factor"] = use_negative_factor
            self.store.data["overtime_period"] = (
                "month" if self.period_var.get() == self.t("calendar_month") else "week"
            )
            self.store.save()
            self._refresh_month()
            messagebox.showinfo(
                self.t("defaults_saved"), self.t("defaults_saved_message"), parent=self.root,
            )
        except (ValueError, RuntimeError) as exc:
            messagebox.showerror(
                self.t("save_defaults_error"), translate_error(self.language, str(exc)), parent=self.root,
            )

    def _edit_month_balance(self) -> None:
        month_key = f"{self.year:04d}-{self.month:02d}"
        current = self.store.data["month_overrides"].get(month_key, {})
        current_value = current.get("final_minutes", self._current_calculated_balance)
        answer = simpledialog.askstring(
            self.t("edit_overtime_title"),
            self.t("edit_overtime_prompt"),
            initialvalue=format_duration(current_value, signed=True),
            parent=self.root,
        )
        if answer is None:
            return
        try:
            final_minutes = parse_duration(answer)
            self.store.data["month_overrides"][month_key] = {
                "final_minutes": final_minutes,
                "calculated_minutes": self._current_calculated_balance,
            }
            self.store.save()
            self._refresh_month()
        except (ValueError, RuntimeError) as exc:
            messagebox.showerror(
                self.t("edit_overtime_error"), translate_error(self.language, str(exc)), parent=self.root,
            )

    def _show_edit_info(self, _event=None) -> None:
        month_key = f"{self.year:04d}-{self.month:02d}"
        override = self.store.data["month_overrides"].get(month_key)
        if not override:
            return
        messagebox.showinfo(
            self.t("edit_info_title"),
            self.t(
                "calculated_when_edited",
                value=format_duration(override["calculated_minutes"], signed=True),
            )
            + "\n"
            + self.t("edited_balance", value=format_duration(override["final_minutes"], signed=True)),
            parent=self.root,
        )

    def _reset_month_edit(self) -> None:
        month_key = f"{self.year:04d}-{self.month:02d}"
        self.store.data["month_overrides"].pop(month_key, None)
        try:
            self.store.save()
            self._refresh_month()
        except RuntimeError as exc:
            messagebox.showerror(
                self.t("reset_error"), translate_error(self.language, str(exc)), parent=self.root,
            )

    def _open_file(self) -> None:
        filename = filedialog.askopenfilename(
            title=self.t("open_data_title"),
            filetypes=((self.t("json_files"), "*.json"), (self.t("all_files"), "*.*")),
            parent=self.root,
        )
        if not filename:
            return
        try:
            self.store = JsonStore(Path(filename))
            self.language = self.store.data["language"]
            self._rebuild_ui()
        except RuntimeError as exc:
            messagebox.showerror(
                self.t("open_error"), translate_error(self.language, str(exc)), parent=self.root,
            )

    def _save_file(self) -> None:
        try:
            self.store.save()
            self._update_file_label()
        except RuntimeError as exc:
            messagebox.showerror(
                self.t("save_file_error"), translate_error(self.language, str(exc)), parent=self.root,
            )

    def _save_as(self) -> None:
        filename = filedialog.asksaveasfilename(
            title=self.t("save_data_title"),
            defaultextension=".json",
            filetypes=((self.t("json_files"), "*.json"), (self.t("all_files"), "*.*")),
            initialfile=self.store.path.name,
            parent=self.root,
        )
        if not filename:
            return
        previous_path = self.store.path
        self.store.path = Path(filename)
        try:
            self.store.save()
            self._update_file_label()
        except RuntimeError as exc:
            self.store.path = previous_path
            messagebox.showerror(
                self.t("save_file_error"), translate_error(self.language, str(exc)), parent=self.root,
            )

    def _update_file_label(self) -> None:
        self.file_label.configure(text=self.t("data_file", path=self.store.path))

    def _close(self) -> None:
        self.root.destroy()


def main() -> None:
    root = tk.Tk()
    try:
        TimeTrackerApp(root)
    except RuntimeError as exc:
        messagebox.showerror(translate("en", "startup_error"), str(exc), parent=root)
        root.destroy()
        return
    root.mainloop()
