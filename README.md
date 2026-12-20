# TimeTool

TimeTool is a local-first Python desktop app for recording work hours and
tracking overtime. It uses Tkinter and JSON, so it needs no third-party
packages.

## Run the app

Use Python 3.10 or later with Tkinter available. From this folder:

```powershell
python main.py
```

On Linux, install the operating system's `python3-tk` package if Tkinter is
missing. On Windows, use a Python installer that includes Tcl/Tk.

## Try the pre-filled example

In the app, choose **Open file…** and select `example_time_data.json` from this
folder. It contains weekday entries from January 1 through December 8, 2026,
vacation and sick-leave days, plus weekend work, per-day factors, and a custom
holiday target. Use **Save as…** before editing if you want to keep the example
unchanged.

## Record working time

1. In **Defaults & overtime**, enter expected weekday hours, the default lunch
   duration, standard-day hours for leave, annual vacation entitlement and
   carryover (then click **Save vacation days**), annual care-leave entitlement
   without a carryover option (then click **Save care-leave days**), the positive overtime factor,
   and whether periods are evaluated by calendar week (Monday to Sunday) or
   calendar month. Negative periods are always deducted from the account at
   period close; use the optional negative factor or leave it fixed at `1.0`.
   Choose **English** or **Deutsch** in the **Language** setting to switch the
   interface; the choice is saved with the current data file.
2. In **Time log**, switch between **Week**, **Month**, and **Year**. Use
   **Today**/**Heute** in any view to jump to the current date; in Month view it
   also scrolls the day list to today. The week view shows one Monday–Sunday
   week. The month view is a continuous,
   vertically scrollable day list that extends across month boundaries. The
   year view shows all twelve months; click a date to see its time entry,
   worked time, target, difference, and overtime below the calendar. Edit
   **Start**, **End**, and **Break** in the fields at the bottom. Double-click
   a date to open it in Month view. Its color legend distinguishes recorded
   days, vacation, care leave, sick leave, missed workdays, holidays, weekends, and excluded
   days. The selected date has a red outline.
3. In the day list, click a date cell under **Start**, **End**, **Break**,
   **Target**, **Hours ×**, or **OT ×** and edit it in place. Press **Enter** to
   save or **Esc** to cancel. Start and end can be entered separately; the
   worked-time cell shows **Incomplete** until both are valid.
4. Enter start/end in 24-hour `HH:MM` format. Break is whole minutes. Target
   accepts hours such as `6.5` or a duration such as `06:30`; entering `0`
   sets no target. Clear a target cell to restore the normal schedule.
5. **Hours ×** is the day-specific work multiplier; **OT ×** overrides the
   overtime credit factor for that date. Clear either cell to use its default.
   For example, a work factor of `1.5` makes one worked hour count as 1.5 hours
   in the period comparison. Use **Clear selected day(s)** to remove entries
   and overrides for the selected dates.

Hover over any column heading for a description of that value.

Use **Ctrl**/**Shift** to select multiple days and **Ctrl+A** to select all
days currently displayed in the list. Right-click a selected day to edit its
start/end/break times, exclude it from the calculation, mark it as vacation,
care leave, or sick leave; restore normal counting with the final menu action. In
Year view, Ctrl-click dates to select multiple days and right-click to apply
those same status actions to the selection. An excluded day contributes neither
target nor worked time. Vacation, care leave, and sick leave contribute the configured standard-day hours as
both target and work, so none creates overtime or a shortfall by itself.
Those standard-day hours appear in
the **Worked** and **Target** columns, while start and end times remain blank.
Vacation days are light blue, care-leave days are light green, and sick days are pale brown. Past, ordinary
weekdays with no worked time are pale red. In **Defaults & overtime**, enter the current
year's vacation entitlement and any carryover from the previous year, plus the
care-leave entitlement without carryover; the settings show used and remaining
days for both.
Vacation usage is counted by calendar year.
To apply one value to several cells, Ctrl-click cells in the same editable
column, then press **Enter**.
An unentered scheduled day counts as zero worked hours and is highlighted in
pale red after its date has passed. If it was not a working day, exclude it or
mark it as vacation or sick leave.

The daily **OT share** and **OT credited** columns show the overtime
calculation. The accumulated account balance is shown below the day list.
Positive hours use the applicable per-day overtime factors; a negative period
result is multiplied by the negative-hours factor (or `1.0`) and deducted.
Open periods remain provisional until they end, and the account can go below
zero.

The date format in the log is `DD.MM.YYYY`. Week view displays the date range
as `DD.MM.YYYY - DD.MM.YYYY`. Weekends and nationwide Austrian
public holidays have no default target; a date-specific target can override
that. Regional/state-specific holidays are not included.

## Overtime rules

- Each calendar period compares the sum of its targets with its weighted work
  time (worked time multiplied by the per-day work factor).
- Short days and long days offset each other **inside** a week/month. Thus, six
  hours on Monday and ten on Tuesday against two eight-hour targets produces no
  overtime for that period.
- A positive period surplus is credited using each day's OT factor (or the
  default factor). A negative net period result is multiplied by the configured
  negative factor, or by `1.0` if that option is disabled, then deducted from
  the accumulated account. The account may become negative.
- Period surplus is attributed to the latest days with positive differences
  first. Each day's attributed overtime share is multiplied by that day's OT
  factor (or the default) to calculate credited overtime.
- The displayed accumulated balance carries signed period changes forward.
  For the weekly setting, a week is added to the month in which its Sunday
  falls. Periods still in progress are provisional and not yet included.
- **Edit month balance…** replaces the displayed accumulated balance for that
  month. The app keeps the calculated balance from the time of the edit, marks
  the month as edited, and shows the saved calculated value when you click
  **Edited**. The adjusted balance carries into following months. **Reset edit**
  removes the manual value.

## Open, save, and share files

The app starts with a local data file:

- Windows: `%APPDATA%\TimeTool\time_data.json`
- Other platforms: `~/.local/share/TimeTool/time_data.json`

Use **Save** to write to the current file, **Save as…** to make a separate
person's file or backup, and **Open file…** to switch to another JSON data file.
The file contains settings, day records, period selection, and month-end
adjustments; it can be copied to another computer or user. The app does not send
data anywhere. Version 1 files are upgraded when opened and saved.

## Web app setup

The installable web app in `web/` is a responsive companion to the desktop app.
it is a static site: GitHub Pages hosts the app, while Google Drive stores the
visible JSON data file. It includes week/month/year views on desktop and mobile;
daily time, target,
work-factor, and overtime-factor editing; day statuses; multi-day status and
batch edits; the year calendar; weekly or monthly overtime calculations and
account history; manual month-end balance adjustments; annual vacation and
care-leave balances; English and German; and JSON import/export. The same
versioned JSON format is used by the desktop and web apps.

On phones, the week log uses compact day cards, and the year calendar uses a
single-column layout on narrow screens. In the year view, click or tap a date
to select it, double-click (or double-tap) to edit it, and press and hold to
open it in the week view. The web app remembers the last Drive file opened in
this browser and reopens it after you connect; if it is no longer available,
the most recently modified file is used. Google Drive's modification time is
used for this fallback.
The web app can be installed from the browser menu as a PWA. Concurrent Drive
changes are merged by field; if the same field changed on both devices, the
current edit takes precedence. The **Auto-save changes** option is enabled by
default and saves edits to the selected Drive file.
Turn it off to stage changes locally and use **Save progress**
for the selected file when ready. Saving from the day-edit dialog closes the
dialog promptly and continues auto-save in the background when enabled. On desktop, start,
end, break, and day-type values in week/month rows are directly editable;
calculated values are display-only. Use **Edit** for target and factor
overrides. On mobile, use the **Edit** button; day cards use a compact layout.
Times use 24-hour `HH:MM` from `00:00` through `24:00`. Entering just an hour,
such as `08`, means `08:00`; times later than `24:00` are capped at `24:00`.
Inline time edits are accepted with Enter or when leaving the field. An end
time earlier than its start is reported as an invalid time entry.

The web file toolbar provides **New file**, **Select existing file**, and
**Save progress** actions. New/existing files can be chosen from Google Drive
or the local device, and the selected file name, storage location, and refresh
action remain visible in the file strip. Local refresh uses the browser file
picker because browsers cannot reliably retain write access to arbitrary local
files.

To publish it:

1. In the GitHub repository, open **Settings → Pages** and set the source to
   **GitHub Actions**.
2. Push a change to `main` that includes `web/` and
   `.github/workflows/pages.yml`, or run the **Deploy TimeTool web app** workflow
   manually. The site URL will be `https://oddishviii.github.io/TimeTool/`.
3. In Google Cloud Console, create a project, enable the Google Drive API, and
   configure an OAuth consent screen. Add your Google account as a test user.
   Create a **Web application** OAuth client and add
   `https://oddishviii.github.io` as an authorized JavaScript origin. The Drive
   scope used by the app is `drive.file`.
4. Put the OAuth client ID in `web/config.js` as the value of
   `googleClientId`, then push that change to deploy the configured site.

The client ID is public configuration, not a password. Do not put a client
secret, access token, or personal time data in the repository. The web app
creates a JSON file in Drive and checks its revision before saving. Use the
Drive file selector and **Load from Google Drive** to switch files, and
**Save to Google Drive** to explicitly save the current file. When auto-save is
disabled, pending inline changes can be saved with that button. **Load local
JSON file** replaces the current Drive data after confirmation; **Save local
JSON file** downloads a JSON copy to the device. Drive access requires an
internet connection.

The current OAuth scope is `drive.file`: the app can list and open files it
created, but it does not browse a user's whole Drive. Each Google account gets
its own app-created file list. Sharing one data file with a second Google
account requires adding a Google Picker flow so that account can explicitly
select the shared file; that is not part of this version. Do not share Google
account passwords as a workaround.

## Project layout

```text
main.py                    Application entry point
example_time_data.json     Filled example data for trying the app
web/                       Installable web app and Google Drive client
timetool/
  app.py                   Tkinter interface and file workflows
  domain.py                Time validation and period/overtime calculations
  holidays.py              Nationwide Austrian public holidays
  i18n.py                  English and German interface text and tooltips
  storage.py               Versioned JSON persistence and validation
tests/
  test_domain.py           Overtime credits/debits, holidays, leave, and balance tests
  test_storage.py          Persistence, migration, and day-status tests
```

Run the test suite from this folder:

```powershell
python -m unittest discover -s tests -v
```

## Prototype limitations

- One start/end interval per day; overnight and multiple shifts are not
  supported.
- Only nationwide Austrian public holidays are included, not regional holidays.
- The calculations are for personal tracking, not payroll or legal compliance.
