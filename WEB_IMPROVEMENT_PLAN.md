# TimeTool web improvement plan

## Status

Implementation changes are present. Browser/manual validation and some
file-flow edge cases remain; keep this file until those checks are complete.

Current follow-up fixes:
- Cloud new-file upload is no longer started from an inner `runAction()` call.
- Local new-file saving uses the browser save-file picker where supported.
- Credited-overtime metrics are omitted instead of rendered as zero on non-period-end days.

## 1. Faster edit-dialog save

- Keep `saveDayDialog()` as the dialog save path.
- Avoid an unnecessary full-state save/re-render cycle where the dialog close is
  delayed by busy-state and Drive work.
- Close the dialog immediately after the local mutation is accepted, then save
  in the existing auto-save/persistence flow (or explicitly persist and close
  promptly when required).
- Preserve error handling: do not close/signal success if mutation or persistence
  fails.
- Check the result against the current `mutateData()` and `runAction()` flow.

## 2. File workflow

Replace the current mixed Save/Load/Drive selector strip with three primary actions:

- **New file**
  - Ask the user for a file name.
  - Offer Cloud (Google Drive) or Local.
  - Cloud creates/uploads a new Drive JSON file.
  - Local creates a fresh local in-memory document and offers download/save.
- **Select existing file**
  - Offer Cloud or Local.
  - Cloud uses the existing Drive file selector/open flow.
  - Local opens the existing JSON file picker.
- **Save progress**
  - Saves to the currently selected destination/file.
  - Auto-save remains optional and suppresses the need to press this manually.

The selected-file area should always show:

- Selected file name and destination (Cloud/Local).
- A refresh/reload button next to the selected file.
- Unsaved-change state.

Local file identity cannot be reliably refreshed after a download unless the
browser exposes it again through the File System Access API. A fallback should
reload through the local file picker and/or download a copy; do not claim
unsupported refresh capability.

Relevant areas: `web/index.html`, `web/app.js`, `web/styles.css`, translations,
and README/web documentation.

## 3. Weekday and overtime credit display

- Show full or abbreviated weekdays in day cards/rows in week and month views,
  for desktop and mobile.
- Remove the mobile rule that hides `.date-button span`.
- Year calendar weekday headers remain unchanged.
- Credit overtime only on the final day of the configured overtime period
  (`week` or `month`), rather than showing credited overtime on every day.
- On period-end rows, show the period credit/debit adjustment that belongs to
  that period.
- For week mode, period end is Sunday; for month mode, period end is the final
  calendar day.
- Check month and week views even when the visible view differs from the
  configured overtime period.

## 4. Validation

- Run available web/static checks and Python tests.
- Exercise edit-dialog save and close behavior.
- Exercise new/select/refresh/save local and cloud flows.
- Check mobile and desktop week/month weekday visibility.
- Check credited overtime is shown only on configured period-end dates,
  including negative periods.

## Continuation notes

- Read the existing `mutateData`, `persistData`, `uploadNewDataFile`,
  `readDataFile`, and `saveDayDialog` implementations before editing.
- Preserve the existing merge/conflict behavior.
- Keep changes scoped to the web app unless documentation or tests require more.
