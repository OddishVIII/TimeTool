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
    care_leave_days_used,
    format_duration,
    hours_to_minutes,
    parse_duration,
    parse_clock,
    record_worked_minutes,
    summarize_day,
    summarize_period,
    vacation_days_used,
)
from .holidays import austrian_holidays
from .i18n import translate, translate_error
from .storage import JsonStore

APP_BG = "#f3f6f7"
NAVY = "#263b40"
TEAL = "#287c73"
SELECTED_BG = "#b8c0c3"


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
        self._year_selected_days = set()
        self._year_selection_anchor = None
        self.view_mode = "month"
        self._table_refreshing = False
        self._extending_month_days = False
        self._month_extension_scheduled = False
        self._user_scrolling = False
        self._scroll_start = None
        self._scroll_end = None
        self._visible_day_summaries = {}
        today = date.today()
        self.year, self.month = today.year, today.month
        self.selected_day = today
        self._year_selection_anchor = today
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
        style.configure("TLabel", background=APP_BG, foreground="#34484e", font=("Segoe UI", 9))
        style.configure("Title.TLabel", background=APP_BG, foreground=NAVY,
                        font=("Segoe UI", 20, "bold"))
        style.configure("Subtitle.TLabel", background=APP_BG, foreground="#78888e",
                        font=("Segoe UI", 9))
        style.configure("TButton", font=("Segoe UI", 9), padding=(10, 6),
                        background="#ffffff", foreground="#465a60")
        style.map("TButton", background=[("active", "#f0f5f4")])
        style.configure("Accent.TButton", background=TEAL, foreground="white",
                        font=("Segoe UI", 9, "bold"))
        style.map("Accent.TButton", background=[("active", "#21685f")])
        style.configure("Link.TButton", background="#ffffff", foreground=TEAL,
                        padding=(0, 4), font=("Segoe UI", 9, "bold"), borderwidth=0)
        style.map("Link.TButton", foreground=[("active", "#21685f")])
        style.configure("TNotebook", background=APP_BG, borderwidth=0)
        style.configure("TNotebook.Tab", padding=(16, 9), font=("Segoe UI", 9, "bold"))
        style.map(
            "TNotebook.Tab",
            background=[("selected", TEAL), ("active", "#cbd7df")],
            foreground=[("selected", "white")],
        )
        style.configure("Treeview", background="#ffffff", fieldbackground="#ffffff",
                        foreground="#34484e", rowheight=34, font=("Segoe UI", 9))
        style.map(
            "Treeview",
            background=[("selected", SELECTED_BG)],
            foreground=[("selected", NAVY)],
        )
        style.configure("Treeview.Heading", background="#f3f7f7", foreground="#708086",
                        font=("Segoe UI", 9, "bold"), padding=(5, 8), relief="flat")
        style.map("Treeview.Heading", background=[("active", "#e7efef")])
        style.configure(
            "DaySummary.TLabel", background="#f4f8f7", foreground=NAVY,
            padding=(10, 8), font=("Segoe UI", 10, "bold"),
        )
        style.configure("TLabelframe", background=APP_BG, foreground=NAVY)
        style.configure("TLabelframe.Label", background=APP_BG, foreground=NAVY,
                        font=("Segoe UI", 10, "bold"))
        style.configure(
            "Segmented.TRadiobutton",
            background="#ffffff",
            foreground="#65767c",
            indicatoron=False,
            padding=(11, 6),
            font=("Segoe UI", 9),
        )
        style.map(
            "Segmented.TRadiobutton",
            background=[("selected", TEAL), ("active", "#f0f5f4")],
            foreground=[("selected", "#ffffff")],
        )
        style.configure(
            "Vacation.Horizontal.TProgressbar",
            background="#5a9ccd",
            troughcolor="#e9eff0",
            bordercolor="#ffffff",
            thickness=7,
        )

    def _build_ui(self) -> None:
        self.root.title(self.t("window_title"))
        self._shell = ttk.Frame(self.root, padding=(18, 14))
        self._shell.pack(fill="both", expand=True)
        header = ttk.Frame(self._shell)
        header.pack(fill="x", pady=(0, 12))
        title_block = ttk.Frame(header)
        title_block.pack(side="left")
        ttk.Label(title_block, text="TimeTool", style="Title.TLabel").pack(anchor="w")
        actions = ttk.Frame(header)
        actions.pack(side="right", anchor="e")
        ttk.Button(actions, text=self.t("open_file"), command=self._open_file).pack(side="left", padx=3)
        ttk.Button(actions, text=self.t("save"), command=self._save_file).pack(side="left", padx=3)
        ttk.Button(actions, text=self.t("save_as"), command=self._save_as).pack(side="left", padx=3)

        self.notebook = ttk.Notebook(self._shell)
        self.notebook.pack(fill="both", expand=True)
        self.log_tab = ttk.Frame(self.notebook, padding=14)
        self.settings_tab = ttk.Frame(self.notebook, padding=16)
        self.notebook.add(self.log_tab, text=self.t("time_log"))
        self.notebook.add(self.settings_tab, text=self.t("defaults_tab"))
        self._build_log_tab()
        self._build_settings_tab()
        self.file_label = ttk.Label(self._shell, style="Subtitle.TLabel", anchor="w")
        self.file_label.pack(fill="x", pady=(8, 0))
        self._update_file_label()

    def _build_log_tab(self) -> None:
        navigation = ttk.Frame(self.log_tab)
        navigation.pack(fill="x", pady=(0, 9))
        ttk.Button(navigation, text=self.t("previous"),
                   command=lambda: self._navigate_period(-1)).pack(side="left")
        self.month_label = ttk.Label(
            navigation, style="Title.TLabel", font=("Segoe UI", 15, "bold"), anchor="center",
        )
        self.month_label.pack(side="left", expand=True, padx=10)
        view_modes = ttk.Frame(navigation)
        view_modes.pack(side="left", padx=(0, 6))
        self.view_mode_var = tk.StringVar(value=self.view_mode)
        for mode in ("week", "month", "year"):
            ttk.Radiobutton(
                view_modes,
                text=self.t(f"view_{mode}"),
                value=mode,
                variable=self.view_mode_var,
                command=self._change_view_mode,
                style="Segmented.TRadiobutton",
            ).pack(side="left")
        ttk.Button(
            navigation, text=self.t("today"), command=self._go_to_today,
        ).pack(side="left", padx=3)
        ttk.Button(navigation, text=self.t("next"),
                   command=lambda: self._navigate_period(1)).pack(side="right")

        self.log_content = ttk.Frame(self.log_tab)
        self.log_content.pack(fill="both", expand=True)
        self.log_content.columnconfigure(0, weight=1)
        self.log_content.rowconfigure(0, weight=1)
        self.log_left = ttk.Frame(self.log_content)
        self.log_left.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        self.log_sidebar = ttk.Frame(self.log_content, width=270)
        self.log_sidebar.grid(row=0, column=1, sticky="ns")
        self.log_sidebar.grid_propagate(False)
        self._build_log_sidebar()

        columns = (
            "date", "day", "status", "start", "end", "break",
            "worked", "target", "work_factor", "overtime_factor",
            "difference", "overtime", "credited",
        )
        self.table_frame = ttk.Frame(self.log_left)
        self.table_frame.pack(fill="both", expand=True)
        self.table = ttk.Treeview(
            self.table_frame, columns=columns, show="headings", height=17, selectmode="extended",
            xscrollcommand=lambda first, last: horizontal_scrollbar.set(first, last),
            yscrollcommand=self._on_day_table_yview,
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
        self.table.tag_configure("special", background="#f6f7f5", foreground="#68777b")
        self.table.tag_configure("today", background="#eef7f4", foreground="#28594f")
        self.table.tag_configure(
            "vacation", background="#d1e8f5", foreground="#244f63",
            font=("Segoe UI", 9, "bold"),
        )
        self.table.tag_configure(
            "care_leave", background="#d8e8d5", foreground="#365d3c",
            font=("Segoe UI", 9, "bold"),
        )
        self.table.tag_configure(
            "sick", background="#dfc19f", foreground="#684a38",
            font=("Segoe UI", 9, "bold"),
        )
        self.table.tag_configure("excluded", background="#e1e4e6", foreground="#66717b")
        self.table.tag_configure(
            "missed", background="#fcf0ef", foreground="#8f3028",
        )
        vertical_scrollbar = ttk.Scrollbar(
            self.table_frame, orient="vertical", command=self._scroll_day_table,
        )
        horizontal_scrollbar = ttk.Scrollbar(
            self.table_frame, orient="horizontal", command=self.table.xview,
        )
        self.vertical_scrollbar = vertical_scrollbar
        self.table.grid(row=0, column=0, sticky="nsew")
        vertical_scrollbar.grid(row=0, column=1, sticky="ns")
        horizontal_scrollbar.grid(row=1, column=0, sticky="ew")
        self.table_frame.rowconfigure(0, weight=1)
        self.table_frame.columnconfigure(0, weight=1)
        self.table.bind("<<TreeviewSelect>>", self._on_select)
        self.table.bind("<Button-1>", self._on_table_click)
        self.day_context_menu = tk.Menu(self.root, tearoff=False)
        self.day_context_menu.add_command(
            label=self.t("edit_work_times"),
            command=self._edit_selected_day_times,
        )
        self.day_context_menu.add_separator()
        self.day_context_menu.add_command(
            label=self.t("exclude_day"),
            command=lambda: self._set_selected_day_status("excluded"),
        )
        self.day_context_menu.add_command(
            label=self.t("mark_vacation"),
            command=lambda: self._set_selected_day_status("vacation"),
        )
        self.day_context_menu.add_command(
            label=self.t("mark_care_leave"),
            command=lambda: self._set_selected_day_status("care_leave"),
        )
        self.day_context_menu.add_command(
            label=self.t("mark_sick"),
            command=lambda: self._set_selected_day_status("sick"),
        )
        self.day_context_menu.add_separator()
        self.day_context_menu.add_command(
            label=self.t("count_day"),
            command=lambda: self._set_selected_day_status(None),
        )
        self.edit_instructions = ttk.Label(
            self.log_left,
            text=self.t("edit_instructions"),
            style="Subtitle.TLabel",
            wraplength=900,
        )
        self.edit_instructions.pack(anchor="w", pady=(5, 0))
        self.table.bind("<Motion>", self._on_header_motion, add="+")
        self.table.bind("<Leave>", self._hide_header_tooltip, add="+")
        self.table.bind("<Button-3>", self._on_context_menu, add="+")
        self.table.bind("<Control-a>", self._select_all_days, add="+")
        self.table.bind("<Control-A>", self._select_all_days, add="+")
        self.table.bind("<Return>", self._batch_edit_selected_cells, add="+")
        self.table.bind("<Escape>", self._clear_multi_cell_selection, add="+")
        self.table.bind("<MouseWheel>", self._on_mousewheel, add="+")

        self.year_view_frame = ttk.Frame(self.log_left)
        self.year_calendar_frame = ttk.Frame(self.year_view_frame)
        self.year_calendar_frame.pack(fill="both", expand=True)
        self.year_instructions = ttk.Label(
            self.year_view_frame,
            text=self.t("year_instructions"),
            style="Subtitle.TLabel",
        )
        self.year_instructions.pack(anchor="w", pady=(5, 0))
        self.year_legend_frame = ttk.Frame(self.year_view_frame)
        self.year_legend_frame.pack(anchor="w", pady=(5, 0))
        for key, color in (
            ("legend_entry", "#cce8d5"),
            ("legend_vacation", "#d1e8f5"),
            ("legend_care_leave", "#d8e8d5"),
            ("legend_sick", "#dfc19f"),
            ("legend_missed", "#f6d6d3"),
            ("legend_holiday", "#f5dfb8"),
            ("legend_weekend", "#eceff2"),
            ("legend_excluded", "#d9dde1"),
        ):
            item = ttk.Frame(self.year_legend_frame)
            item.pack(side="left", padx=(0, 10))
            tk.Label(item, text=" ", background=color, width=2).pack(side="left", padx=(0, 4))
            ttk.Label(item, text=self.t(key), font=("Segoe UI", 8)).pack(side="left")
        self.year_summary_label = ttk.Label(
            self.year_view_frame,
            style="DaySummary.TLabel",
            anchor="w",
            justify="left",
            wraplength=1100,
        )
        self.year_summary_label.pack(fill="x", pady=(10, 0))
        year_time_editor = ttk.Frame(self.year_view_frame)
        year_time_editor.pack(fill="x", pady=(5, 0))
        self.year_time_vars = {}
        self.year_time_entries = {}
        for field_name, label_key, width in (
            ("start", "start", 8),
            ("end", "end", 8),
            ("lunch_minutes", "break", 6),
        ):
            ttk.Label(year_time_editor, text=f"{self.t(label_key)}:").pack(
                side="left", padx=(0, 4),
            )
            variable = tk.StringVar()
            self.year_time_vars[field_name] = variable
            entry = ttk.Entry(year_time_editor, textvariable=variable, width=width)
            entry.pack(side="left", padx=(0, 12))
            self.year_time_entries[field_name] = entry
        self.year_time_save_button = ttk.Button(
            year_time_editor,
            text=self.t("save"),
            command=self._save_year_day_times,
            style="Accent.TButton",
        )
        self.year_time_save_button.pack(side="right")
        self.year_day_buttons = {}
        self.year_day_colors = {}

        summary = ttk.Frame(self.log_left, padding=(2, 10))
        self.period_summary_frame = summary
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

    def _build_log_sidebar(self) -> None:
        self.overtime_card = tk.Frame(
            self.log_sidebar, background=TEAL, padx=20, pady=17,
        )
        self.overtime_card.pack(fill="x", pady=(0, 14))
        tk.Label(
            self.overtime_card,
            text=self.t("sidebar_overtime_title"),
            background=TEAL,
            foreground="#d2eae5",
            font=("Segoe UI", 9, "bold"),
            anchor="w",
        ).pack(fill="x")
        self.overtime_value_label = tk.Label(
            self.overtime_card,
            text="—",
            background=TEAL,
            foreground="#ffffff",
            font=("Segoe UI", 29, "bold"),
            anchor="w",
        )
        self.overtime_value_label.pack(fill="x", pady=(12, 0))
        self.overtime_note_label = tk.Label(
            self.overtime_card,
            text="",
            background=TEAL,
            foreground="#d2eae5",
            font=("Segoe UI", 9),
            anchor="w",
        )
        self.overtime_note_label.pack(fill="x", pady=(3, 0))

        self.month_card = tk.Frame(
            self.log_sidebar,
            background="#ffffff",
            highlightbackground="#e4eaeb",
            highlightthickness=1,
            padx=20,
            pady=16,
        )
        self.month_card.pack(fill="x", pady=(0, 14))
        tk.Label(
            self.month_card,
            text=self.t("sidebar_month_title"),
            background="#ffffff",
            foreground=NAVY,
            font=("Segoe UI", 12, "bold"),
            anchor="w",
        ).pack(fill="x", pady=(0, 12))
        self.sidebar_worked_label = self._add_sidebar_value_row(
            self.month_card, "sidebar_worked",
        )
        self.sidebar_target_label = self._add_sidebar_value_row(
            self.month_card, "sidebar_target",
        )
        self.sidebar_change_label = self._add_sidebar_value_row(
            self.month_card, "sidebar_balance_change", color=TEAL, bold=True,
        )

        self.vacation_card = tk.Frame(
            self.log_sidebar,
            background="#ffffff",
            highlightbackground="#e4eaeb",
            highlightthickness=1,
            padx=20,
            pady=16,
        )
        self.vacation_card.pack(fill="x")
        tk.Label(
            self.vacation_card,
            text=self.t("sidebar_time_off"),
            background="#ffffff",
            foreground=NAVY,
            font=("Segoe UI", 12, "bold"),
            anchor="w",
        ).pack(fill="x", pady=(0, 13))
        vacation_values = tk.Frame(self.vacation_card, background="#ffffff")
        vacation_values.pack(fill="x")
        self.sidebar_vacation_title = tk.Label(
            vacation_values,
            text=self.t("sidebar_vacation_remaining"),
            background="#ffffff",
            foreground="#819095",
            font=("Segoe UI", 9),
            anchor="w",
        )
        self.sidebar_vacation_title.pack(side="left")
        self.sidebar_vacation_value = tk.Label(
            vacation_values,
            text="—",
            background="#ffffff",
            foreground=NAVY,
            font=("Segoe UI", 11, "bold"),
            anchor="e",
        )
        self.sidebar_vacation_value.pack(side="right")
        self.vacation_progress = ttk.Progressbar(
            self.vacation_card,
            mode="determinate",
            maximum=1,
            value=0,
            style="Vacation.Horizontal.TProgressbar",
        )
        self.vacation_progress.pack(fill="x", pady=(12, 7))
        self.sidebar_vacation_usage = tk.Label(
            self.vacation_card,
            text="",
            background="#ffffff",
            foreground="#819095",
            font=("Segoe UI", 9),
            anchor="w",
        )
        self.sidebar_vacation_usage.pack(fill="x")
        ttk.Button(
            self.vacation_card,
            text=self.t("sidebar_settings"),
            style="Link.TButton",
            command=lambda: self.notebook.select(self.settings_tab),
        ).pack(anchor="w", pady=(10, 0))

    def _add_sidebar_value_row(
        self,
        parent: tk.Frame,
        label_key: str,
        color: str = "#34484e",
        bold: bool = False,
    ) -> tk.Label:
        row = tk.Frame(parent, background="#ffffff")
        row.pack(fill="x", pady=5)
        tk.Label(
            row,
            text=self.t(label_key),
            background="#ffffff",
            foreground="#819095",
            font=("Segoe UI", 9),
            anchor="w",
        ).pack(side="left")
        value = tk.Label(
            row,
            text="—",
            background="#ffffff",
            foreground=color,
            font=("Segoe UI", 9, "bold" if bold else "normal"),
            anchor="e",
        )
        value.pack(side="right")
        return value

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
        vacation_frame = ttk.LabelFrame(
            self.account_tab, text=self.t("vacation_balance_title"), padding=(10, 6),
        )
        vacation_frame.pack(fill="x", pady=(0, 10))
        self.vacation_year_label = ttk.Label(vacation_frame, font=("Segoe UI", 9, "bold"))
        self.vacation_year_label.grid(row=0, column=0, rowspan=2, sticky="w", padx=(0, 16))
        ttk.Label(vacation_frame, text=self.t("annual_vacation")).grid(
            row=0, column=1, sticky="w",
        )
        self.annual_vacation_var = tk.StringVar()
        ttk.Entry(vacation_frame, textvariable=self.annual_vacation_var, width=7).grid(
            row=0, column=2, padx=(6, 14),
        )
        ttk.Label(vacation_frame, text=self.t("vacation_carryover")).grid(
            row=0, column=3, sticky="w",
        )
        self.vacation_carryover_var = tk.StringVar()
        ttk.Entry(vacation_frame, textvariable=self.vacation_carryover_var, width=7).grid(
            row=0, column=4, padx=(6, 14),
        )
        ttk.Button(
            vacation_frame,
            text=self.t("save_vacation"),
            command=self._save_vacation_entitlement,
        ).grid(row=0, column=5, padx=(0, 14))
        self.vacation_usage_label = ttk.Label(vacation_frame, font=("Segoe UI", 9, "bold"))
        self.vacation_usage_label.grid(row=1, column=1, columnspan=5, sticky="w", pady=(4, 0))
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
        self.account_table.tag_configure(
            "period_close_positive", background="#b8d7c8", foreground="#214f3f",
            font=("Segoe UI", 9, "bold"),
        )
        self.account_table.tag_configure(
            "period_close_negative", background="#e4c2b9", foreground="#71372f",
            font=("Segoe UI", 9, "bold"),
        )
        self.account_table.tag_configure(
            "period_close_neutral", background="#d6e0e7", foreground=NAVY,
            font=("Segoe UI", 9, "bold"),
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
            ttk.Label(self.settings_tab, text=name).grid(row=row, column=0, sticky="w", pady=1)
            value = self.store.data["weekly_hours"].get(str(weekday), 0)
            variable = tk.StringVar(value=str(value))
            self.hours_vars[str(weekday)] = variable
            ttk.Entry(self.settings_tab, textvariable=variable, width=10).grid(row=row, column=1, padx=10)
            if weekday >= 5:
                ttk.Label(self.settings_tab, text=self.t("weekend_note"),
                          style="Subtitle.TLabel").grid(row=row, column=2, sticky="w")

        row = 9
        ttk.Separator(self.settings_tab).grid(row=row, column=0, columnspan=3, sticky="ew", pady=7)
        ttk.Label(self.settings_tab, text=self.t("default_lunch")).grid(
            row=row + 1, column=0, sticky="w", pady=1)
        self.lunch_var = tk.StringVar()
        ttk.Entry(self.settings_tab, textvariable=self.lunch_var, width=10).grid(
            row=row + 1, column=1, padx=10)
        ttk.Label(self.settings_tab, text=self.t("standard_day")).grid(
            row=row + 2, column=0, sticky="w", pady=1)
        self.standard_day_var = tk.StringVar()
        ttk.Entry(self.settings_tab, textvariable=self.standard_day_var, width=10).grid(
            row=row + 2, column=1, padx=10)
        ttk.Label(self.settings_tab, text=self.t("default_factor")).grid(
            row=row + 3, column=0, sticky="w", pady=1)
        self.factor_var = tk.StringVar()
        ttk.Entry(self.settings_tab, textvariable=self.factor_var, width=10).grid(
            row=row + 3, column=1, padx=10)
        ttk.Label(self.settings_tab, text=self.t("negative_factor")).grid(
            row=row + 4, column=0, sticky="w", pady=1)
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
            row=row + 5, column=0, sticky="w", pady=1)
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
            row=row + 6, column=0, sticky="w", pady=1)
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
                   command=self._save_settings).grid(row=row + 7, column=0, sticky="w", pady=8)
        vacation_frame = ttk.LabelFrame(
            self.settings_tab, text=self.t("vacation_balance_title"), padding=(10, 6),
        )
        vacation_frame.grid(
            row=row + 8, column=0, columnspan=3, sticky="ew", pady=(4, 8),
        )
        self.vacation_year_label = ttk.Label(vacation_frame, font=("Segoe UI", 9, "bold"))
        self.vacation_year_label.grid(row=0, column=0, rowspan=2, sticky="w", padx=(0, 16))
        ttk.Label(vacation_frame, text=self.t("annual_vacation")).grid(
            row=0, column=1, sticky="w",
        )
        self.annual_vacation_var = tk.StringVar()
        ttk.Entry(vacation_frame, textvariable=self.annual_vacation_var, width=7).grid(
            row=0, column=2, padx=(6, 14),
        )
        ttk.Label(vacation_frame, text=self.t("vacation_carryover")).grid(
            row=0, column=3, sticky="w",
        )
        self.vacation_carryover_var = tk.StringVar()
        ttk.Entry(vacation_frame, textvariable=self.vacation_carryover_var, width=7).grid(
            row=0, column=4, padx=(6, 14),
        )
        ttk.Button(
            vacation_frame,
            text=self.t("save_vacation"),
            command=self._save_vacation_entitlement,
        ).grid(row=0, column=5, padx=(0, 14))
        self.vacation_usage_label = ttk.Label(vacation_frame, font=("Segoe UI", 9, "bold"))
        self.vacation_usage_label.grid(row=1, column=1, columnspan=5, sticky="w", pady=(4, 0))
        care_leave_frame = ttk.LabelFrame(
            self.settings_tab, text=self.t("care_leave_balance_title"), padding=(10, 6),
        )
        care_leave_frame.grid(
            row=row + 9, column=0, columnspan=3, sticky="ew", pady=(0, 8),
        )
        self.care_leave_year_label = ttk.Label(care_leave_frame, font=("Segoe UI", 9, "bold"))
        self.care_leave_year_label.grid(row=0, column=0, rowspan=2, sticky="w", padx=(0, 16))
        ttk.Label(care_leave_frame, text=self.t("annual_care_leave")).grid(
            row=0, column=1, sticky="w",
        )
        self.annual_care_leave_var = tk.StringVar()
        ttk.Entry(care_leave_frame, textvariable=self.annual_care_leave_var, width=7).grid(
            row=0, column=2, padx=(6, 14),
        )
        ttk.Button(
            care_leave_frame,
            text=self.t("save_care_leave"),
            command=self._save_care_leave_entitlement,
        ).grid(row=0, column=3, padx=(0, 14))
        self.care_leave_usage_label = ttk.Label(care_leave_frame, font=("Segoe UI", 9, "bold"))
        self.care_leave_usage_label.grid(row=1, column=1, columnspan=3, sticky="w", pady=(4, 0))
        ttk.Label(
            self.settings_tab,
            text=self.t("settings_help"),
            wraplength=850,
            justify="left",
        ).grid(row=row + 10, column=0, columnspan=3, sticky="w", pady=(4, 0))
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
        self._sync_vacation_balance()

    def _settings_form_values(self) -> dict:
        return {
            "weekly_hours": {key: value.get() for key, value in self.hours_vars.items()},
            "lunch": self.lunch_var.get(),
            "standard_day": self.standard_day_var.get(),
            "factor": self.factor_var.get(),
            "negative_factor": self.negative_factor_var.get(),
            "use_negative_factor": self.negative_factor_enabled_var.get(),
            "period": "month" if self.period_var.get() == self.t("calendar_month") else "week",
            "annual_vacation": self.annual_vacation_var.get(),
            "vacation_carryover": self.vacation_carryover_var.get(),
            "annual_care_leave": self.annual_care_leave_var.get(),
        }

    def _rebuild_ui(self, settings: dict | None = None) -> None:
        self._hide_header_tooltip()
        if hasattr(self, "day_context_menu"):
            self.day_context_menu.destroy()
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
            self.annual_vacation_var.set(settings["annual_vacation"])
            self.vacation_carryover_var.set(settings["vacation_carryover"])
            self.annual_care_leave_var.set(settings["annual_care_leave"])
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

    def _daily_summaries_for_range(self, first: date, last: date) -> dict[date, DaySummary]:
        summaries = {}
        standard_day = round(self.store.data["standard_day_hours"] * 60)
        negative_factor = (
            self.store.data["negative_overtime_factor"]
            if self.store.data["use_negative_overtime_factor"] else 1.0
        )
        if self.store.data["overtime_period"] == "month":
            cursor = date(first.year, first.month, 1)
            while cursor <= last:
                period_first, period_last = self._month_range(cursor.year, cursor.month)
                entries = [
                    (period_first + timedelta(days=offset), None)
                    for offset in range((period_last - period_first).days + 1)
                ]
                entries = [
                    (day, self.store.data["records"].get(day.isoformat()))
                    for day, _ in entries
                ]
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
                    standard_day,
                )
                summaries.update(summary.days)
                cursor = date(
                    cursor.year + (cursor.month == 12),
                    1 if cursor.month == 12 else cursor.month + 1,
                    1,
                )
        else:
            cursor = first - timedelta(days=first.weekday())
            while cursor <= last:
                entries = []
                holidays = set()
                for offset in range(7):
                    day = cursor + timedelta(days=offset)
                    entries.append((day, self.store.data["records"].get(day.isoformat())))
                    holidays.update(austrian_holidays(day.year))
                summary = summarize_period(
                    entries,
                    self.store.data["weekly_hours"],
                    holidays,
                    self.store.data["overtime_factor"],
                    self.store.data["default_lunch_minutes"],
                    negative_factor,
                    standard_day,
                )
                summaries.update(summary.days)
                cursor += timedelta(days=7)
        return summaries

    def _day_row(self, day: date, summary: DaySummary) -> tuple[tuple, tuple[str, ...]]:
        key = day.isoformat()
        record = self.store.data["records"].get(key)
        holiday_name = austrian_holidays(day.year, self.language).get(day)
        weekend = day.weekday() >= 5
        day_status = record.get("day_status") if record else None
        if day_status == "excluded":
            status = self.t("excluded")
        elif day_status == "vacation":
            status = self.t("vacation_holiday", holiday=holiday_name) if holiday_name else self.t("vacation")
        elif day_status == "care_leave":
            status = (
                self.t("care_leave_holiday", holiday=holiday_name)
                if holiday_name else self.t("care_leave")
            )
        elif day_status == "sick":
            status = self.t("sick")
        else:
            status = holiday_name or (self.t("weekend") if weekend else self.t("workday"))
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
            day.strftime("%d.%m.%Y"),
            self.t("weekday_names").split("|")[day.weekday()],
            status,
            start,
            end,
            lunch_label,
            format_duration(summary.worked_minutes) if (
                has_complete_interval or day_status in ("excluded", "vacation", "care_leave", "sick")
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
        if self._is_missed_past_workday(day, record or {}, summary, bool(holiday_name)):
            tags.append("missed")
        elif day_status == "excluded":
            tags.append("excluded")
        elif day_status == "vacation":
            tags.append("vacation")
        elif day_status == "care_leave":
            tags.append("care_leave")
        elif day_status == "sick":
            tags.append("sick")
        elif weekend or holiday_name:
            tags.append("special")
        if day == date.today():
            tags.append("today")
        return values, tuple(tags)

    def _insert_day_row(self, day: date, summary: DaySummary, index="end") -> None:
        values, tags = self._day_row(day, summary)
        self.table.insert("", index, iid=day.isoformat(), values=values, tags=tags)

    def _on_day_table_yview(self, first: str, last: str) -> None:
        self.vertical_scrollbar.set(first, last)
        if (
            self.view_mode != "month"
            or self._table_refreshing
            or self._extending_month_days
            or self._month_extension_scheduled
            or not self._user_scrolling
        ):
            return
        self._schedule_month_extension(first, last)

    def _schedule_month_extension(self, first: float, last: float) -> None:
        if self.view_mode != "month" or self._month_extension_scheduled:
            return
        if float(first) <= 0.01:
            direction = -1
        elif float(last) >= 0.99:
            direction = 1
        else:
            return
        self._month_extension_scheduled = True
        self.root.after_idle(lambda: self._extend_month_days(direction))

    def _scroll_day_table(self, *args) -> None:
        self._user_scrolling = True
        try:
            self.table.yview(*args)
            self._schedule_month_extension(*self.table.yview())
        finally:
            self._user_scrolling = False

    def _on_mousewheel(self, event) -> str:
        self._user_scrolling = True
        try:
            self.table.yview_scroll(int(-event.delta / 120), "units")
            self._schedule_month_extension(*self.table.yview())
        finally:
            self._user_scrolling = False
        return "break"

    def _extend_month_days(self, direction: int) -> None:
        self._month_extension_scheduled = False
        if self.view_mode != "month":
            return
        self._extending_month_days = True
        try:
            if direction < 0:
                first_month = self._add_months(self._scroll_start, -1)
                first_month = date(first_month.year, first_month.month, 1)
                previous_last = self._scroll_start - timedelta(days=1)
                days = [
                    first_month + timedelta(days=offset)
                    for offset in range((previous_last - first_month).days + 1)
                ]
                summaries = self._daily_summaries_for_range(days[0], days[-1])
                self._visible_day_summaries.update(summaries)
                for day in reversed(days):
                    self._insert_day_row(day, summaries[day], 0)
                self._scroll_start = first_month
                self.table.yview_scroll(len(days), "units")
            else:
                next_month = self._add_months(self._scroll_end, 1)
                next_month = date(next_month.year, next_month.month, 1)
                _, next_last = self._month_range(next_month.year, next_month.month)
                days = [
                    next_month + timedelta(days=offset)
                    for offset in range((next_last - next_month).days + 1)
                ]
                summaries = self._daily_summaries_for_range(days[0], days[-1])
                self._visible_day_summaries.update(summaries)
                for day in days:
                    self._insert_day_row(day, summaries[day])
                self._scroll_end = next_last
        finally:
            self._extending_month_days = False

    def _add_months(self, day: date, offset: int) -> date:
        index = day.year * 12 + day.month - 1 + offset
        year, month_index = divmod(index, 12)
        month = month_index + 1
        return date(year, month, min(day.day, calendar.monthrange(year, month)[1]))

    def _refresh_month(self) -> None:
        self._multi_cell_selection.clear()
        self._update_cell_selection_label()
        if self.view_mode == "year":
            self.table_frame.pack_forget()
            self.edit_instructions.pack_forget()
            self.period_summary_frame.pack_forget()
            self.year_view_frame.pack(fill="both", expand=True)
            self._refresh_year_calendar()
            self._update_period_summary()
            self._sync_vacation_balance()
            return

        self.year_view_frame.pack_forget()
        self.table_frame.pack_forget()
        self.edit_instructions.pack_forget()
        self.period_summary_frame.pack_forget()
        self.table_frame.pack(fill="both", expand=True)
        self.edit_instructions.pack(anchor="w", pady=(5, 0))
        self.period_summary_frame.pack(fill="x")

        if self.view_mode == "week":
            first = self.selected_day - timedelta(days=self.selected_day.weekday())
            last = first + timedelta(days=6)
            days = [
                first + timedelta(days=offset)
                for offset in range(7)
            ]
        else:
            first, last = self._month_range(self.year, self.month)
            anchor = (first.year, first.month)
            if getattr(self, "_scroll_anchor", None) != anchor:
                start = self._add_months(first, -2)
                self._scroll_start = date(start.year, start.month, 1)
                end = self._add_months(first, 2)
                _, self._scroll_end = self._month_range(end.year, end.month)
                self._scroll_anchor = anchor
            first, last = self._scroll_start, self._scroll_end
            days = [
                first + timedelta(days=offset)
                for offset in range((last - first).days + 1)
            ]
        self._update_navigation_title()
        self._visible_day_summaries = self._daily_summaries_for_range(first, last)
        self._table_refreshing = True
        try:
            for item in self.table.get_children():
                self.table.delete(item)
            for day in days:
                self._insert_day_row(day, self._visible_day_summaries[day])
        finally:
            self._table_refreshing = False
        selected_iid = self.selected_day.isoformat()
        self.table.selection_remove(self.table.selection())
        if self.table.exists(selected_iid):
            self.table.selection_set(selected_iid)
            self.table.see(selected_iid)
        self._update_period_summary()
        self._sync_vacation_balance()

    def _refresh_year_calendar(self) -> None:
        self._update_navigation_title()
        for child in self.year_calendar_frame.winfo_children():
            child.destroy()
        self.year_day_buttons.clear()
        self.year_day_colors.clear()
        first = date(self.year, 1, 1)
        last = date(self.year, 12, 31)
        summaries = self._daily_summaries_for_range(first, last)
        weekday_short = self.t("weekday_short").split("|")
        for column in range(3):
            self.year_calendar_frame.columnconfigure(column, weight=1, uniform="year_month")
        for row in range(4):
            self.year_calendar_frame.rowconfigure(row, weight=1, uniform="year_month")
        self._year_selected_days = {
            day for day in self._year_selected_days if day.year == self.year
        } or {self.selected_day}
        if (
            self._year_selection_anchor is None
            or self._year_selection_anchor.year != self.year
        ):
            self._year_selection_anchor = self.selected_day
        for month in range(1, 13):
            month_frame = ttk.Frame(self.year_calendar_frame, padding=(6, 4))
            month_frame.grid(
                row=(month - 1) // 3,
                column=(month - 1) % 3,
                sticky="nsew",
                padx=3,
                pady=2,
            )
            for column in range(7):
                month_frame.columnconfigure(column, weight=1, uniform=f"month_{month}")
            for row in range(2, 8):
                month_frame.rowconfigure(row, weight=1, uniform=f"month_days_{month}")
            ttk.Label(
                month_frame,
                text=self.t("month_names").split("|")[month - 1],
                font=("Segoe UI", 10, "bold"),
                foreground=NAVY,
            ).grid(row=0, column=0, columnspan=7, pady=(0, 2))
            for weekday, name in enumerate(weekday_short):
                ttk.Label(
                    month_frame, text=name, anchor="center",
                    font=("Segoe UI", 9, "bold"),
                ).grid(row=1, column=weekday, sticky="nsew", pady=(0, 2))
            first_day, last_day = self._month_range(self.year, month)
            for day_number in range(1, last_day.day + 1):
                current = date(self.year, month, day_number)
                record = self.store.data["records"].get(current.isoformat(), {})
                holiday = current in austrian_holidays(self.year, self.language)
                background = self._year_day_color(
                    current, record, holiday, summaries[current],
                )
                self.year_day_colors[current] = background
                button = tk.Button(
                    month_frame,
                    text=str(day_number),
                    padx=0,
                    pady=0,
                    background=background,
                    activebackground=background,
                    foreground=NAVY,
                    relief="flat",
                    borderwidth=0,
                    font=("Segoe UI", 9),
                    command=lambda day=current: self._select_year_day(day),
                )
                button.grid(
                    row=2 + (first_day.weekday() + day_number - 1) // 7,
                    column=(first_day.weekday() + day_number - 1) % 7,
                    sticky="nsew",
                    padx=1,
                    pady=0,
                )
                self.year_day_buttons[current] = button
                button.bind(
                    "<Control-Button-1>",
                    lambda event, day=current: self._on_year_day_click(event, day),
                )
                button.bind(
                    "<Shift-Button-1>",
                    lambda event, day=current: self._on_year_day_click(event, day),
                )
                button.bind(
                    "<Control-Shift-Button-1>",
                    lambda event, day=current: self._on_year_day_click(event, day),
                )
                button.bind(
                    "<Double-Button-1>",
                    lambda event, day=current: self._on_year_day_double_click(event, day),
                )
                button.bind(
                    "<Button-3>",
                    lambda event, day=current: self._on_year_context_menu(event, day),
                )
        self._visible_day_summaries = summaries
        self._update_year_day_selection()
        self._update_year_day_summary()

    def _year_day_color(
        self,
        day: date,
        record: dict,
        holiday: bool,
        summary: DaySummary | None = None,
    ) -> str:
        status = record.get("day_status")
        if status == "vacation":
            return "#d1e8f5"
        if status == "care_leave":
            return "#d8e8d5"
        if status == "excluded":
            return "#d9dde1"
        if status == "sick":
            return "#dfc19f"
        if summary and self._is_missed_past_workday(day, record, summary, holiday):
            return "#f6d6d3"
        has_work_entry = bool(record.get("start") or record.get("end"))
        if holiday and not has_work_entry:
            return "#f5dfb8"
        if any(value not in (None, "") for value in record.values()):
            return "#cce8d5"
        if holiday:
            return "#f5dfb8"
        if day.weekday() >= 5:
            return "#eceff2"
        return "#f7f8f9"

    @staticmethod
    def _is_missed_past_workday(
        day: date,
        record: dict,
        summary: DaySummary,
        holiday: bool,
    ) -> bool:
        status = record.get("day_status")
        has_incomplete_time = bool(record.get("start")) != bool(record.get("end"))
        return (
            day < date.today()
            and day.weekday() < 5
            and not holiday
            and status not in ("excluded", "vacation", "care_leave", "sick")
            and summary.target_minutes > 0
            and summary.worked_minutes == 0
            and not has_incomplete_time
        )

    def _select_year_day(self, day: date) -> None:
        self.selected_day = day
        self.year, self.month = day.year, day.month
        self._year_selected_days = {day}
        self._year_selection_anchor = day
        self._update_year_day_selection()
        self._update_navigation_title()
        self._update_year_day_summary()
        self._sync_vacation_balance()

    def _on_year_day_click(self, event, day: date) -> str:
        control_held = bool(event.state & 0x0004)
        shift_held = bool(event.state & 0x0001)
        if shift_held:
            anchor = self._year_selection_anchor or self.selected_day
            if anchor.year != day.year:
                anchor = day
                self._year_selection_anchor = day
            first = min(anchor, day)
            last = max(anchor, day)
            date_range = {
                first + timedelta(days=offset)
                for offset in range((last - first).days + 1)
            }
            if control_held:
                self._year_selected_days.update(date_range)
            else:
                self._year_selected_days = date_range
            self.selected_day = day
            self.year, self.month = day.year, day.month
            self._update_year_day_selection()
            self._update_navigation_title()
            self._update_year_day_summary()
            self._sync_vacation_balance()
        elif control_held:
            had_selection = bool(self._year_selected_days)
            if day in self._year_selected_days:
                self._year_selected_days.remove(day)
            else:
                self._year_selected_days.add(day)
            if not had_selection:
                self._year_selection_anchor = day
            self.selected_day = day
            self.year, self.month = day.year, day.month
            self._update_year_day_selection()
            self._update_navigation_title()
            self._update_year_day_summary()
            self._sync_vacation_balance()
        else:
            self._select_year_day(day)
        return "break"

    def _on_year_day_double_click(self, _event, day: date) -> str:
        self._select_year_day(day)
        self.view_mode_var.set("month")
        self._change_view_mode()
        return "break"

    def _on_year_context_menu(self, event, day: date) -> str:
        if day not in self._year_selected_days:
            self._year_selected_days = {day}
            self._year_selection_anchor = day
        self.selected_day = day
        self.year, self.month = day.year, day.month
        self._update_year_day_selection()
        self._update_navigation_title()
        self._update_year_day_summary()
        self._sync_vacation_balance()
        self.day_context_menu.tk_popup(event.x_root, event.y_root)
        return "break"

    def _update_year_day_selection(self, days: set[date] | None = None) -> None:
        days_to_update = self.year_day_buttons if days is None else days
        for day in days_to_update:
            button = self.year_day_buttons.get(day)
            if button is None:
                continue
            is_focus = day == self.selected_day
            is_selected = day in self._year_selected_days
            color = "#c62828" if is_focus else "#2878b5"
            background = SELECTED_BG if is_selected else self.year_day_colors[day]
            button.configure(
                background=background,
                activebackground=background,
                highlightbackground=color,
                highlightcolor=color,
                highlightthickness=2 if is_focus or is_selected else 0,
            )

    def _update_year_day_summary(self) -> None:
        day = self.selected_day
        record = self.store.data["records"].get(day.isoformat(), {})
        holiday = austrian_holidays(day.year, self.language).get(day)
        status = (
            self.t("vacation_holiday", holiday=holiday) if record.get("day_status") == "vacation" and holiday
            else self.t("vacation") if record.get("day_status") == "vacation"
            else self.t("care_leave_holiday", holiday=holiday) if record.get("day_status") == "care_leave" and holiday
            else self.t("care_leave") if record.get("day_status") == "care_leave"
            else self.t("sick") if record.get("day_status") == "sick"
            else self.t("excluded") if record.get("day_status") == "excluded"
            else holiday or (self.t("weekend") if day.weekday() >= 5 else self.t("workday"))
        )
        summary = self._visible_day_summaries.get(day)
        if summary is None:
            summary = self._daily_summaries_for_range(day, day)[day]
        self.year_summary_label.configure(text=self.t(
            "year_day_summary",
            date=day.strftime("%d.%m.%Y"),
            status=status,
            worked=format_duration(summary.worked_minutes),
            target=format_duration(summary.target_minutes),
            difference=format_duration(summary.difference_minutes, signed=True),
            overtime=format_duration(summary.overtime_minutes),
        ))
        self.year_time_vars["start"].set(record.get("start") or "")
        self.year_time_vars["end"].set(record.get("end") or "")
        lunch = record.get("lunch_minutes")
        if lunch is None and (record.get("start") or record.get("end")):
            lunch = self.store.data["default_lunch_minutes"]
        self.year_time_vars["lunch_minutes"].set("" if lunch is None else str(lunch))
        editor_state = "normal" if len(self._year_selected_days) <= 1 else "disabled"
        for entry in self.year_time_entries.values():
            entry.configure(state=editor_state)
        self.year_time_save_button.configure(state=editor_state)

    def _save_year_day_times(self) -> None:
        if len(self._year_selected_days) > 1:
            return
        self._save_day_time_values(
            self.selected_day,
            self.year_time_vars["start"].get().strip(),
            self.year_time_vars["end"].get().strip(),
            self.year_time_vars["lunch_minutes"].get().strip(),
        )

    def _update_navigation_title(self) -> None:
        if self.view_mode == "week":
            start = self.selected_day - timedelta(days=self.selected_day.weekday())
            end = start + timedelta(days=6)
            text = self.t(
                "week_title",
                start=start.strftime("%d.%m.%Y"),
                end=end.strftime("%d.%m.%Y"),
            )
        elif self.view_mode == "year":
            text = self.t("year_title", year=self.year)
        else:
            text = f"{self.t('month_names').split('|')[self.month - 1]} {self.year}"
        self.month_label.configure(text=text)

    def _update_period_summary(self) -> None:
        if self.view_mode == "week":
            first = self.selected_day - timedelta(days=self.selected_day.weekday())
            last = first + timedelta(days=6)
            period_name = self.t(
                "week_title",
                start=first.strftime("%d.%m.%Y"),
                end=last.strftime("%d.%m.%Y"),
            )
            days = [first + timedelta(days=offset) for offset in range(7)]
        else:
            first, last = self._month_range(self.year, self.month)
            period_name = f"{self.t('month_names').split('|')[self.month - 1]} {self.year}"
            days = [first + timedelta(days=offset) for offset in range((last - first).days + 1)]
        selected_summaries = [
            self._visible_day_summaries[day]
            for day in days if day in self._visible_day_summaries
        ]
        self.total_label.configure(text=self.t(
            "period_totals",
            period=period_name,
            worked=format_duration(sum(value.worked_minutes for value in selected_summaries)),
            weighted=format_duration(sum(value.weighted_work_minutes for value in selected_summaries)),
            target=format_duration(sum(value.target_minutes for value in selected_summaries)),
        ))
        _, calculated, final, _ = self._period_summaries_for_month()
        month_key = f"{self.year:04d}-{self.month:02d}"
        calculated_balance = calculated.get(month_key, 0)
        final_balance = final.get(month_key, calculated_balance)
        previous_month = self._add_months(date(self.year, self.month, 1), -1)
        previous_key = previous_month.strftime("%Y-%m")
        balance_change = final_balance - final.get(previous_key, 0)
        month_first, month_last = self._month_range(self.year, self.month)
        month_summaries = self._daily_summaries_for_range(month_first, month_last).values()
        month_worked = sum(value.worked_minutes for value in month_summaries)
        month_target = sum(value.target_minutes for value in month_summaries)
        self.sidebar_worked_label.configure(text=format_duration(month_worked))
        self.sidebar_target_label.configure(text=format_duration(month_target))
        self.sidebar_change_label.configure(
            text=format_duration(balance_change, signed=True),
        )
        self.overtime_value_label.configure(
            text=format_duration(final_balance, signed=True),
            foreground="#ffc4b8" if final_balance < 0 else "#ffffff",
        )
        self.overtime_note_label.configure(
            text=self.t(
                "sidebar_overtime_note",
                value=format_duration(balance_change, signed=True),
            ),
        )
        override = self.store.data["month_overrides"].get(month_key)
        self.balance_label.configure(
            text=self.t("accumulated", value=format_duration(final_balance, signed=True))
        )
        self.edited_label.pack_forget()
        self.reset_month_button.pack_forget()
        if override:
            self.edited_label.pack(side="right", padx=5)
            self.reset_month_button.pack(side="right", padx=5)
        self._current_calculated_balance = calculated_balance
        self._current_final_balance = final_balance

    def _change_view_mode(self) -> None:
        self.view_mode = self.view_mode_var.get()
        if self.view_mode == "year":
            self._year_selected_days = {self.selected_day}
            self._year_selection_anchor = self.selected_day
        self._scroll_start = None
        self._scroll_end = None
        self._scroll_anchor = None
        self._refresh_month()

    def _go_to_today(self) -> None:
        self.selected_day = date.today()
        self.year, self.month = self.selected_day.year, self.selected_day.month
        self._year_selected_days = {self.selected_day}
        self._year_selection_anchor = self.selected_day
        self._scroll_start = None
        self._scroll_end = None
        self._scroll_anchor = None
        self._refresh_month()

    def _navigate_period(self, offset: int) -> None:
        if self.view_mode == "week":
            self.selected_day += timedelta(days=7 * offset)
        elif self.view_mode == "year":
            self.selected_day = self._add_months(self.selected_day, 12 * offset)
        else:
            self.selected_day = self._add_months(self.selected_day, offset)
        self.year, self.month = self.selected_day.year, self.selected_day.month
        self._year_selected_days = {self.selected_day}
        self._year_selection_anchor = self.selected_day
        self._scroll_anchor = None
        self._refresh_month()

    def _sync_vacation_balance(self) -> None:
        year_key = str(self.year)
        entitlement = self.store.data["vacation_entitlements"].get(
            year_key, {"annual_days": 0, "carryover_days": 0},
        )
        used = vacation_days_used(self.store.data["records"], self.year)
        remaining = entitlement["annual_days"] + entitlement["carryover_days"] - used
        self.vacation_year_label.configure(text=self.t("vacation_year", year=self.year))
        self.annual_vacation_var.set(str(entitlement["annual_days"]))
        self.vacation_carryover_var.set(str(entitlement["carryover_days"]))
        self.vacation_usage_label.configure(
            text=self.t("vacation_used_remaining", used=used, remaining=remaining),
            foreground="#9b3b32" if remaining < 0 else "#315e50",
        )
        self.sidebar_vacation_value.configure(
            text=self.t(
                "sidebar_day_count_singular" if remaining == 1 else "sidebar_day_count_plural",
                count=remaining,
            ),
            foreground="#9b3b32" if remaining < 0 else NAVY,
        )
        total = entitlement["annual_days"] + entitlement["carryover_days"]
        self.sidebar_vacation_usage.configure(
            text=self.t("sidebar_vacation_used", used=used, total=total),
        )
        self.vacation_progress.configure(
            maximum=max(total, 1),
            value=min(max(used, 0), max(total, 1)),
        )
        self._sync_care_leave_balance()

    def _sync_care_leave_balance(self) -> None:
        year_key = str(self.year)
        entitlement = self.store.data["care_leave_entitlements"].get(
            year_key, {"annual_days": 0},
        )
        used = care_leave_days_used(self.store.data["records"], self.year)
        remaining = entitlement["annual_days"] - used
        self.care_leave_year_label.configure(text=self.t("vacation_year", year=self.year))
        self.annual_care_leave_var.set(str(entitlement["annual_days"]))
        self.care_leave_usage_label.configure(
            text=self.t("vacation_used_remaining", used=used, remaining=remaining),
            foreground="#9b3b32" if remaining < 0 else "#315e50",
        )

    def _save_vacation_entitlement(self) -> None:
        try:
            annual_days = int(self.annual_vacation_var.get().strip())
            carryover_days = int(self.vacation_carryover_var.get().strip())
            if annual_days < 0 or carryover_days < 0:
                raise ValueError
        except ValueError:
            messagebox.showerror(
                self.t("vacation_save_error"),
                translate_error(self.language, "Vacation days must be whole non-negative numbers."),
                parent=self.root,
            )
            return

        year_key = str(self.year)
        previous = self.store.data["vacation_entitlements"].get(year_key)
        self.store.data["vacation_entitlements"][year_key] = {
            "annual_days": annual_days,
            "carryover_days": carryover_days,
        }
        try:
            self.store.save()
            self._refresh_month()
            messagebox.showinfo(
                self.t("vacation_saved"), self.t("vacation_saved_message"), parent=self.root,
            )
        except RuntimeError as exc:
            if previous is None:
                self.store.data["vacation_entitlements"].pop(year_key, None)
            else:
                self.store.data["vacation_entitlements"][year_key] = previous
            messagebox.showerror(
                self.t("vacation_save_error"), translate_error(self.language, str(exc)),
                parent=self.root,
            )

    def _save_care_leave_entitlement(self) -> None:
        try:
            annual_days = int(self.annual_care_leave_var.get().strip())
            if annual_days < 0:
                raise ValueError
        except ValueError:
            messagebox.showerror(
                self.t("care_leave_save_error"),
                translate_error(self.language, "Care-leave days must be a whole non-negative number."),
                parent=self.root,
            )
            return

        year_key = str(self.year)
        previous = self.store.data["care_leave_entitlements"].get(year_key)
        self.store.data["care_leave_entitlements"][year_key] = {"annual_days": annual_days}
        try:
            self.store.save()
            self._refresh_month()
            messagebox.showinfo(
                self.t("care_leave_saved"),
                self.t("care_leave_saved_message"),
                parent=self.root,
            )
        except RuntimeError as exc:
            if previous is None:
                self.store.data["care_leave_entitlements"].pop(year_key, None)
            else:
                self.store.data["care_leave_entitlements"][year_key] = previous
            messagebox.showerror(
                self.t("care_leave_save_error"), translate_error(self.language, str(exc)),
                parent=self.root,
            )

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
                    f"{day.strftime('%d.%m.%Y')} · {weekday_names[day.weekday()]}",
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
            tag = (
                "period_close_positive" if adjustment > 0
                else "period_close_negative" if adjustment < 0
                else "period_close_neutral"
            )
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
            event = self.t("pending_close", date=end.strftime("%d.%m.%Y"))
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
            start=start.strftime("%d.%m.%Y"),
            end=end.strftime("%d.%m.%Y"),
        )

    def _on_select(self, _event=None) -> None:
        selection = self.table.selection()
        if not selection:
            return
        row_date = self.table.item(selection[0], "values")[0]
        day, month, year = (int(part) for part in row_date.split("."))
        selected = date(year, month, day)
        if selected == self.selected_day:
            return
        previous_year, previous_month = self.year, self.month
        self.selected_day = selected
        self.year, self.month = selected.year, selected.month
        self._update_navigation_title()
        if (previous_year, previous_month) != (self.year, self.month):
            self._update_period_summary()
            self._sync_vacation_balance()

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
        day, month, year = (int(part) for part in first_text.split("."))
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
                day, month, year = (int(part) for part in date_text.split("."))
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
        self.table.focus(iid)
        self._on_select()
        self.day_context_menu.tk_popup(event.x_root, event.y_root)
        return "break"

    def _edit_selected_day_times(self) -> None:
        day = self.selected_day
        if self.view_mode != "year":
            focused = self.table.focus()
            selection = self.table.selection()
            iid = focused if focused in selection else selection[0] if selection else None
            if iid:
                date_text = self.table.item(iid, "values")[0]
                day_number, month_number, year_number = (
                    int(part) for part in date_text.split(".")
                )
                day = date(year_number, month_number, day_number)

        day_key = day.isoformat()
        original_record = self.store.data["records"].get(day_key)
        record = original_record or {}
        dialog = tk.Toplevel(self.root)
        dialog.title(self.t("edit_work_times"))
        dialog.transient(self.root)
        dialog.resizable(False, False)
        ttk.Label(
            dialog,
            text=day.strftime("%d.%m.%Y"),
            font=("Segoe UI", 10, "bold"),
        ).grid(row=0, column=0, columnspan=2, padx=14, pady=(12, 6), sticky="w")
        variables = {}
        for row, field_name, label_key in (
            (1, "start", "start"),
            (2, "end", "end"),
            (3, "lunch_minutes", "break"),
        ):
            ttk.Label(dialog, text=self.t(label_key)).grid(
                row=row, column=0, padx=(14, 8), pady=4, sticky="w",
            )
            value = record.get(field_name)
            if field_name == "lunch_minutes" and value is None and (
                record.get("start") or record.get("end")
            ):
                value = self.store.data["default_lunch_minutes"]
            variable = tk.StringVar(value="" if value is None else str(value))
            variables[field_name] = variable
            entry = ttk.Entry(dialog, textvariable=variable, width=14)
            entry.grid(row=row, column=1, padx=(0, 14), pady=4)
            if row == 1:
                first_entry = entry

        def save_times() -> None:
            if self._save_day_time_values(
                day,
                variables["start"].get().strip(),
                variables["end"].get().strip(),
                variables["lunch_minutes"].get().strip(),
                error_parent=dialog,
            ):
                dialog.destroy()

        buttons = ttk.Frame(dialog)
        buttons.grid(row=4, column=0, columnspan=2, padx=14, pady=(8, 12), sticky="e")
        ttk.Button(buttons, text=self.t("cancel"), command=dialog.destroy).pack(
            side="right",
        )
        ttk.Button(
            buttons, text=self.t("save"), command=save_times, style="Accent.TButton",
        ).pack(side="right", padx=(0, 6))
        dialog.bind("<Return>", lambda _event: save_times())
        dialog.bind("<Escape>", lambda _event: dialog.destroy())
        dialog.grab_set()
        first_entry.focus_set()
        dialog.wait_window()

    def _save_day_time_values(
        self,
        day: date,
        start_value: str,
        end_value: str,
        lunch_value: str,
        error_parent=None,
    ) -> bool:
        day_key = day.isoformat()
        original_record = self.store.data["records"].get(day_key)
        updated = dict(original_record or {})
        try:
            if start_value:
                parse_clock(start_value)
            if end_value:
                parse_clock(end_value)
            updated["start"] = start_value
            updated["end"] = end_value
            self._apply_cell_value(updated, "lunch_minutes", lunch_value)
            for optional in (
                "start", "end", "lunch_minutes", "target_minutes_override",
                "work_factor", "overtime_factor",
            ):
                if updated.get(optional) in (None, ""):
                    updated.pop(optional, None)
            if updated.get("start") and updated.get("end"):
                record_worked_minutes(
                    updated, self.store.data["default_lunch_minutes"],
                )
            if updated:
                self.store.data["records"][day_key] = updated
            else:
                self.store.data["records"].pop(day_key, None)
            try:
                self.store.save()
            except RuntimeError:
                if original_record is None:
                    self.store.data["records"].pop(day_key, None)
                else:
                    self.store.data["records"][day_key] = original_record
                raise
        except (ValueError, RuntimeError) as exc:
            messagebox.showerror(
                self.t("save_value_error"),
                translate_error(self.language, str(exc)),
                parent=error_parent or self.root,
            )
            return False
        self._refresh_month()
        return True

    def _set_selected_day_status(self, status: str | None) -> None:
        day_keys = [day.isoformat() for day in self._selected_calendar_days()]
        if not day_keys:
            return
        changes = {}
        old_records = {}
        for key in day_keys:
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
        if self.view_mode == "year":
            self._update_year_day_statuses(
                [date.fromisoformat(key) for key in day_keys],
            )
        else:
            self._refresh_month()

    def _update_year_day_statuses(self, changed_days: list[date]) -> None:
        affected_periods = set()
        for day in changed_days:
            if self.store.data["overtime_period"] == "month":
                affected_periods.add(self._month_range(day.year, day.month))
            else:
                start = day - timedelta(days=day.weekday())
                affected_periods.add((start, start + timedelta(days=6)))

        updated_days = set()
        for first, last in affected_periods:
            summaries = self._daily_summaries_for_range(first, last)
            self._visible_day_summaries.update(summaries)
            for day, summary in summaries.items():
                if day not in self.year_day_buttons:
                    continue
                record = self.store.data["records"].get(day.isoformat(), {})
                holiday = day in austrian_holidays(day.year, self.language)
                self.year_day_colors[day] = self._year_day_color(
                    day, record, holiday, summary,
                )
                updated_days.add(day)

        self._update_year_day_selection(updated_days)
        self._update_year_day_summary()
        self._update_period_summary()
        self._sync_vacation_balance()

    def _selected_calendar_days(self) -> list[date]:
        if self.view_mode == "year":
            selected = self._year_selected_days or {self.selected_day}
            return sorted(selected)
        selected = self.table.selection()
        days = []
        for iid in selected:
            date_text = self.table.item(iid, "values")[0]
            day_number, month_number, year_number = (
                int(part) for part in date_text.split(".")
            )
            days.append(date(year_number, month_number, day_number))
        return days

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
            day, month, year = (int(part) for part in date_text.split("."))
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
        day_keys = [
            day.isoformat() for day in self._selected_calendar_days()
        ] or [self.selected_day.isoformat()]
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
